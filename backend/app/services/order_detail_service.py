from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import and_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import (
    Client,
    CustomerOrder,
    OrderLine,
    Product,
    Setting,
)
from app.schemas.order_detail import (
    OrderDetailResponse,
    OrderLineResponse,
)


def get_my_order_detail(
    db: Session,
    order_id: str,
    client_id: str,
) -> OrderDetailResponse:
    try:
        # 1. 거래처 활성 상태 확인
        active = db.scalar(
            select(Client.active)
            .where(Client.client_id == client_id)
        )

        if active != 1:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "ACCOUNT_INACTIVE",
                    "message": "사용 중지된 거래처입니다",
                },
            )

        # 2. 업무 기준 날짜 조회
        base_date = db.scalar(
            select(Setting.base_date)
            .where(Setting.id == 1)
        )

        if base_date is None:
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "SETTING_UNAVAILABLE",
                    "message": "기준 날짜가 설정되지 않았습니다",
                },
            )

        # 3. 로그인한 거래처의 기준일 이하 주문만 조회
        order = db.execute(
            select(
                CustomerOrder.order_id,
                CustomerOrder.contract_id,
                CustomerOrder.order_date,
                CustomerOrder.status,
                CustomerOrder.shipped_date,
            )
            .where(
                CustomerOrder.order_id == order_id,
                CustomerOrder.client_id == client_id,
                CustomerOrder.order_date <= base_date,
            )
        ).mappings().one_or_none()

        # 없는 주문, 다른 거래처 주문, 기준일 이후 주문은 동일하게 처리
        if order is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "NOT_FOUND",
                    "message": "주문을 찾을 수 없습니다.",
                },
            )

        # 4. 주문 줄과 품목·품종 이름 조회
        rows = db.execute(
            select(
                OrderLine.line_no,
                OrderLine.item_code,
                OrderLine.kind_code,
                Product.item_name,
                Product.kind_name,
                OrderLine.qty,
                OrderLine.unit_price,
                OrderLine.amount,
            )
            .select_from(OrderLine)
            .outerjoin(
                Product,
                and_(
                    Product.item_code == OrderLine.item_code,
                    Product.kind_code == OrderLine.kind_code,
                ),
            )
            .where(OrderLine.order_id == order["order_id"])
            .order_by(OrderLine.line_no)
        ).mappings().all()

        # 5. 조회 결과를 응답 스키마로 검증
        lines = [
            OrderLineResponse.model_validate(row)
            for row in rows
        ]

        # 현재 계약가로 재계산하지 않고 주문 당시 저장된 금액을 합산
        total_amount = sum(line.amount for line in lines)

        return OrderDetailResponse(
            **order,
            total_amount=total_amount,
            lines=lines,
        )

    except ValidationError:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "ORDER_DATA_INVALID",
                "message": (
                    "주문 데이터가 올바르지 않습니다. "
                    "관리자에게 문의해 주세요."
                ),
            },
        ) from None

    except SQLAlchemyError:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "ORDER_DETAIL_UNAVAILABLE",
                "message": (
                    "주문 상세를 조회할 수 없습니다. "
                    "잠시 후 다시 시도해 주세요."
                ),
            },
        ) from None
    