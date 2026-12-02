from typing import Annotated
import argparse
import csv
import re
import sys
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Security,
)
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy import insert, select, tuple_
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db
from app.schemas.order_detail import OrderDetailResponse
from app.services import auth_service, order_detail_service
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
DATA = Path(__file__).resolve().parent
ROOT = DATA.parent

sys.path.insert(0, str(ROOT / "backend"))

from app.database import engine
from app.models import Client, CustomerOrder, OrderLine, PriceContract, Product

router = APIRouter(
    prefix="/api/user/orders",
    tags=["user-orders"],
)

bearer_scheme = HTTPBearer(auto_error=False)


def require_user_client_id(
    db: Annotated[Session, Depends(get_db)],
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Security(bearer_scheme),
    ],
) -> str:
    token = (
        credentials.credentials
        if credentials is not None
        else None
    )

    # 기존 인증 함수가 JWT, RTR 세션, 계정 및 거래처 상태를 검사
    account = auth_service.authenticate_token(
        db,
        token,
        required_role="user",
    )

    if account.client_id is None:
        raise HTTPException(
            status_code=403,
            detail={
                "code": "FORBIDDEN",
                "message": "접근 권한이 없습니다",
            },
        )

    return account.client_id


@router.get(
    "/{order_id}",
    response_model=OrderDetailResponse,
)
def get_order_detail(
    order_id: Annotated[
        str,
        Path(min_length=1, max_length=20),
    ],
    db: Annotated[Session, Depends(get_db)],
    client_id: Annotated[
        str,
        Depends(require_user_client_id),
    ],
) -> OrderDetailResponse:
    return order_detail_service.get_my_order_detail(
        db=db,
        order_id=order_id,
        client_id=client_id,
    )
def require(condition, message):
    if not condition:
        raise ValueError(message)


def csv_rows(name, required):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        headers = reader.fieldnames or []
        require(len(headers) == len(set(headers)), f"{name}: 헤더 중복")
        require(set(required) <= set(headers), f"{name}: 필수 컬럼 누락")
        for number, raw in enumerate(reader, 2):
            location = f"{name}:{number}"
            require(None not in raw and all(v is not None for v in raw.values()),
                    f"{location}: 컬럼 수 불일치")
            if not any(v.strip() for v in raw.values()):
                continue
            row = {k: v.strip() for k, v in raw.items()}
            require(all(row[k] for k in required if k != "shipped_date"),
                    f"{location}: 필수 값 누락")
            yield location, row


def iso_date(value):
    parsed = date.fromisoformat(value)
    require(parsed.isoformat() == value and parsed.year >= 1000,
            f"날짜 형식 오류: {value}")
    return parsed


def integer(value, upper):
    require(re.fullmatch(r"[0-9]+", value) is not None,
            "수량·단가·금액·줄번호는 정수여야 합니다")
    number = int(value)
    require(1 <= number <= upper, "정수 값이 허용 범위를 벗어났습니다")
    return number


def put_unique(target, key, row, location):
    require(key not in target, f"{location}: 중복 키 {key}")
    target[key] = row


def check_lengths(table, rows):
    for row in rows:
        for column in table.columns:
            value = row.get(column.name)
            limit = getattr(column.type, "length", None)
            if isinstance(value, str) and limit:
                require(len(value) <= limit,
                        f"{table.name}.{column.name}: 최대 {limit}자 초과")


def load_data():
    clients, orders, lines, product_names = {}, {}, {}, {}
    client_fields = "client_id name manager phone address margin_adj active created_date".split()

    # 거래처 CSV를 client 테이블에 맞는 형태로 변환합니다.
    # login_id는 account 테이블의 값이므로 여기서는 저장하지 않습니다.
    for location, row in csv_rows("가상_거래처.csv", client_fields):
        item = {k: row[k] for k in "client_id name manager phone address".split()}
        margin = Decimal(row["margin_adj"])
        require(margin.is_finite() and abs(margin) <= Decimal("9.9999")
                and margin == margin.quantize(Decimal("0.0001")),
                f"{location}: margin_adj 범위·소수 자릿수 오류")
        require(row["active"] in {"0", "1"}, f"{location}: active는 0 또는 1")
        item.update(margin_adj=margin, active=int(row["active"]),
                    created_date=iso_date(row["created_date"]))
        put_unique(clients, item["client_id"], item, location)

    fields = ("client_id name order_id order_date status shipped_date line_no "
              "item_code kind_code item_name kind_name qty unit_price amount contract_id").split()
    order_products = set()

    # 한 CSV에 함께 있는 주문 기본 정보와 상세 정보를 분리합니다.
    for letter in "ABC":
        for location, row in csv_rows(f"거래처{letter}_주문내역.csv", fields):
            cid, oid = row["client_id"], row["order_id"]
            require(cid in clients, f"{location}: 거래처 CSV에 없는 거래처")
            require(row["name"] == clients[cid]["name"], f"{location}: 거래처명 불일치")
            status = row["status"]
            require(status in {"접수", "출고", "취소"}, f"{location}: 주문 상태 오류")
            ordered = iso_date(row["order_date"])
            shipped = iso_date(row["shipped_date"]) if row["shipped_date"] else None
            require(ordered >= clients[cid]["created_date"], f"{location}: 거래처 등록 전 주문")
            require((status == "출고" and shipped is not None and shipped >= ordered)
                    or (status != "출고" and shipped is None),
                    f"{location}: 주문 상태와 출고일 불일치")

            order = dict(order_id=oid, client_id=cid, contract_id=row["contract_id"],
                         order_date=ordered, status=status, shipped_date=shipped)
            require(oid not in orders or orders[oid] == order,
                    f"{location}: 같은 주문번호의 기본 정보 불일치")
            orders[oid] = order

            pkey = (row["item_code"], row["kind_code"])
            names = (row["item_name"], row["kind_name"])
            require(pkey not in product_names or product_names[pkey] == names,
                    f"{location}: 같은 품종의 이름 불일치")
            product_names[pkey] = names
            require((oid, *pkey) not in order_products, f"{location}: 주문 내 품종 중복")
            order_products.add((oid, *pkey))

            qty = integer(row["qty"], 2**31 - 1)
            price = integer(row["unit_price"], 2**31 - 1)
            amount = integer(row["amount"], 2**63 - 1)
            require(amount == qty * price, f"{location}: 수량 × 단가와 금액 불일치")
            line_no = integer(row["line_no"], 32767)

            line = dict(order_id=oid, line_no=line_no, item_code=pkey[0],
                        kind_code=pkey[1], qty=qty, unit_price=price, amount=amount)
            put_unique(lines, (oid, line_no), line, location)

    require(clients and orders and lines, "적재 대상 거래처 또는 주문이 없습니다")
    for model, items in [(Client, clients), (CustomerOrder, orders), (OrderLine, lines)]:
        check_lengths(model.__table__, items.values())
    return list(clients.values()), list(orders.values()), list(lines.values()), product_names


def batches(rows, size=500):
    for start in range(0, len(rows), size):
        yield rows[start:start + size]


def missing_rows(db, table, rows):
    """같은 기본키·값이면 건너뛰고, 다른 값이면 덮어쓰지 않고 중단합니다."""
    columns = tuple(table.primary_key.columns)
    missing = []
    for batch in batches(rows):
        expected = {tuple(row[c.name] for c in columns): row for row in batch}
        query = select(table).where(tuple_(*columns).in_(list(expected)))
        for existing in db.execute(query).mappings():
            key = tuple(existing[c.name] for c in columns)
            candidate = expected.pop(key)
            require(all(existing[k] == v for k, v in candidate.items()),
                    f"{table.name}: 기존 DB 값과 CSV 충돌 {key}")
        missing.extend(expected.values())
    return missing

