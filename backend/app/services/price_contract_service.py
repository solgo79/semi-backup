from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import TYPE_CHECKING

from fastapi import HTTPException
from sqlalchemy import and_, exists, func, inspect, select
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.models import AuctionPrice, Client, InventoryLot, PriceContract, PriceContractLine, Product, Setting
from app.schemas.price_contract import ContractChange, ContractDetail, ContractHeader, ContractItem, ContractLine, ContractStatus, UserContract
from app.services.price_service import price_averages

if TYPE_CHECKING:
    from app.models.price_forecast import PriceForecast

CONTRACT_CYCLE_DAYS = 14


def current_contract_period(contract_start: date, base_date: date) -> tuple[date, date]:
    if base_date < contract_start:
        raise HTTPException(
            503,
            detail={"code": "SETTING_UNAVAILABLE", "message": "기준 날짜가 계약 주기 시작일보다 빠릅니다"},
        )
    elapsed = (base_date - contract_start).days
    start = contract_start + timedelta(days=elapsed // CONTRACT_CYCLE_DAYS * CONTRACT_CYCLE_DAYS)
    return start, start + timedelta(days=CONTRACT_CYCLE_DAYS - 1)


def add_initial_contract(db: Session, client: Client, contract_start: date) -> PriceContract:
    _, end = current_contract_period(contract_start, client.created_date)
    contract = PriceContract(
        contract_id=f"CT-{client.created_date:%Y%m%d}-{client.client_id.replace('-', '')}",
        client_id=client.client_id,
        start_date=client.created_date,
        end_date=end,
        status="초안",
    )
    db.add(contract)
    return contract


class RecommendationError(ValueError):
    """A missing dependency or invalid input prevents a recommendation."""

    def __init__(self, code: str, product_key: tuple[str, str] | None = None):
        self.code = code
        self.product_key = product_key
        super().__init__(code, product_key)


@dataclass(frozen=True)
class PriceCalculation:
    p7: Decimal
    p2: Decimal
    applied_margin: Decimal
    raw_base_cost: Decimal
    average_option: Decimal
    floor_option: Decimal
    recent_price: int
    pred_price: int | None
    buffer_rate: Decimal
    base_cost: int
    suggested_price: int
    use_model: int
    volatile: int

    @property
    def unit_price(self) -> int:
        return self.suggested_price


@dataclass(frozen=True)
class ProductRecommendation:
    item_code: str
    kind_code: str
    price: PriceCalculation


def _finite(value: Decimal | int) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (Decimal, int)):
        raise RecommendationError("INVALID_CALCULATION_INPUT")
    result = Decimal(value)
    if not result.is_finite():
        raise RecommendationError("INVALID_CALCULATION_INPUT")
    return result


def _stored_price(value: Decimal, step: int = 1) -> int:
    rounded = (value / step).to_integral_value(rounding=ROUND_HALF_UP) * step
    if not 1 <= rounded <= 2_147_483_647:
        raise RecommendationError("PRICE_OUT_OF_RANGE")
    return int(rounded)


def calculate_recommended_price(
    *, p7: Decimal, pred_price: int, buffer_rate: Decimal, use_model: int, volatile: int,
    base_margin: Decimal, margin_adj: Decimal, min_margin: Decimal,
) -> PriceCalculation:
    if type(use_model) is not int or use_model not in (0, 1) or type(volatile) is not int or volatile not in (0, 1):
        raise RecommendationError("INVALID_FORECAST")
    if type(pred_price) is not int or not 1 <= pred_price <= 2_147_483_647:
        raise RecommendationError("INVALID_FORECAST")
    buffer = _finite(buffer_rate)
    if not 0 <= buffer <= 1:
        raise RecommendationError("INVALID_FORECAST")
    p7 = _finite(p7)
    if not 0 < p7 <= 2_147_483_647:
        raise RecommendationError("PRICE_OUT_OF_RANGE")
    p2 = Decimal(pred_price) if use_model else p7
    margin = _finite(base_margin) + _finite(margin_adj)
    cost = (p7 + p2) / 2
    average = (p7 + p2 * (1 + buffer)) / 2 * (1 + margin)
    floor = max(p7, p2) * (1 + _finite(min_margin))
    return PriceCalculation(
        p7=p7, p2=p2, applied_margin=margin, raw_base_cost=cost, average_option=average,
        floor_option=floor, recent_price=_stored_price(p7), pred_price=pred_price if use_model else None,
        buffer_rate=buffer, base_cost=_stored_price(cost), suggested_price=_stored_price(max(average, floor), 10),
        use_model=use_model, volatile=volatile,
    )


def _missing_mysql_table(error: DBAPIError) -> bool:
    return getattr(error.orig, "args", ())[:1] == (1146,)


def sellable_product_keys(db: Session, base_date: date) -> list[tuple[str, str]]:
    stock = exists().where(
        InventoryLot.item_code == Product.item_code,
        InventoryLot.kind_code == Product.kind_code,
        InventoryLot.current_qty > 0,
        InventoryLot.auction_date <= base_date,
        InventoryLot.expire_date >= base_date,
    )
    start = base_date - timedelta(days=min(6, base_date.toordinal() - 1))
    recent_price = exists().where(
        AuctionPrice.item_code == Product.item_code,
        AuctionPrice.kind_code == Product.kind_code,
        AuctionPrice.price_date.between(start, base_date),
    )
    stmt = select(Product.item_code, Product.kind_code).where(
        stock | recent_price,
    ).order_by(Product.item_code, Product.kind_code)
    try:
        return [(item, kind) for item, kind in db.execute(stmt)]
    except DBAPIError as error:
        if _missing_mysql_table(error) and not inspect(db.connection()).has_table(InventoryLot.__tablename__):
            raise RecommendationError("INVENTORY_TABLE_UNAVAILABLE") from error
        raise


def get_price_forecast(db: Session, base_date: date, item_code: str, kind_code: str) -> "PriceForecast":
    # Keep forecast metadata out of unrelated imports until this query is used.
    from app.models.price_forecast import PriceForecast

    key = item_code, kind_code
    try:
        forecast = db.get(PriceForecast, (base_date, *key))
    except DBAPIError as error:
        if _missing_mysql_table(error):
            raise RecommendationError("FORECAST_TABLE_UNAVAILABLE", key) from error
        raise
    if forecast is None:
        raise RecommendationError("FORECAST_NOT_FOUND", key)
    return forecast


def recommend_product(
    db: Session, setting: Setting, client: Client, item_code: str, kind_code: str,
) -> ProductRecommendation:
    key = item_code, kind_code
    p7, _ = price_averages(db, *key, setting.base_date)
    if p7 is None:
        raise RecommendationError("AUCTION_PRICE_NOT_FOUND", key)
    forecast = get_price_forecast(db, setting.base_date, *key)
    try:
        price = calculate_recommended_price(
            p7=p7, pred_price=forecast.pred_price, buffer_rate=forecast.buffer_rate,
            use_model=forecast.use_model, volatile=forecast.volatile, base_margin=setting.base_margin,
            margin_adj=client.margin_adj, min_margin=setting.min_margin,
        )
    except RecommendationError as error:
        raise RecommendationError(error.code, key) from error
    return ProductRecommendation(*key, price)


def recommend_client_products(db: Session, setting: Setting, client: Client) -> list[ProductRecommendation]:
    recommendations = []
    for key in sellable_product_keys(db, setting.base_date):
        try:
            recommendations.append(recommend_product(db, setting, client, *key))
        except RecommendationError as error:
            if error.code != "AUCTION_PRICE_NOT_FOUND":
                raise
    return recommendations


def add_draft_contract_lines(db: Session, contract: PriceContract, setting: Setting, client: Client) -> None:
    recommendations = recommend_client_products(db, setting, client)
    if not recommendations:
        # Do not mistake an unavailable forecast table for an eligible empty draft.
        from app.models.price_forecast import PriceForecast

        if not inspect(db.connection()).has_table(PriceForecast.__tablename__):
            raise RecommendationError("FORECAST_TABLE_UNAVAILABLE")
    db.add_all(
        PriceContractLine(
            contract_id=contract.contract_id, item_code=row.item_code, kind_code=row.kind_code,
            valid_from=contract.start_date, recent_price=row.price.recent_price,
            pred_price=row.price.pred_price, buffer_rate=row.price.buffer_rate, base_cost=row.price.base_cost,
            suggested_price=row.price.suggested_price, unit_price=row.price.unit_price, volatile=row.price.volatile,
            is_active=1, reason=None, changed_by=None,
        )
        for row in recommendations
    )


def _contract_error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": message})


def _contract_setting(db: Session, *, lock: bool = False) -> Setting:
    setting = db.get(Setting, 1, with_for_update=lock)
    if setting is None:
        raise _contract_error(503, "SETTING_UNAVAILABLE", "운영 설정이 없습니다")
    return setting


def _contract(db: Session, contract_id: str, *, lock: bool = False) -> PriceContract:
    contract = db.get(PriceContract, contract_id, with_for_update=lock)
    if contract is None:
        raise _contract_error(404, "NOT_FOUND", "계약을 찾을 수 없습니다")
    return contract


def _contract_lines(db: Session, contract_id: str, *, through: date | None = None):
    stmt = (
        select(PriceContractLine, Product)
        .join(Product, and_(Product.item_code == PriceContractLine.item_code,
                            Product.kind_code == PriceContractLine.kind_code))
        .where(PriceContractLine.contract_id == contract_id)
        .order_by(PriceContractLine.item_code, PriceContractLine.kind_code, PriceContractLine.valid_from)
    )
    if through is not None:
        stmt = stmt.where(PriceContractLine.valid_from <= through)
    return db.execute(stmt).all()


def _latest_by_product(rows, on_date: date):
    # The caller supplies rows in ascending valid_from order.
    return {(line.item_code, line.kind_code): (line, product)
            for line, product in rows if line.valid_from <= on_date}


def get_user_contract(db: Session, client_id: str | None) -> UserContract:
    today = _contract_setting(db).base_date
    contract = db.scalar(select(PriceContract).where(
        PriceContract.client_id == client_id, PriceContract.status == "확정",
        PriceContract.start_date <= today, PriceContract.end_date >= today,
    ).order_by(PriceContract.start_date.desc()).limit(1))
    if contract is None:
        return UserContract(contract_id=None, start_date=None, end_date=None, items=[])
    latest = _latest_by_product(_contract_lines(db, contract.contract_id, through=today), today)
    return UserContract(
        contract_id=contract.contract_id, start_date=contract.start_date, end_date=contract.end_date,
        items=[ContractItem(item_code=line.item_code, kind_code=line.kind_code, item_name=product.item_name,
                            kind_name=product.kind_name, category=product.category, unit_price=line.unit_price)
               for line, product in latest.values() if line.is_active],
    )


def _contract_header(contract: PriceContract, client: Client) -> ContractHeader:
    return ContractHeader(
        contract_id=contract.contract_id, client_id=client.client_id, client_name=client.name,
        start_date=contract.start_date, end_date=contract.end_date, status=contract.status,
        confirmed_by=contract.confirmed_by, confirmed_at=contract.confirmed_at,
    )


def list_contracts(
    db: Session, *, client_id: str | None, status: ContractStatus | None, on_date: date | None,
) -> list[ContractHeader]:
    stmt = select(PriceContract, Client).join(Client, Client.client_id == PriceContract.client_id)
    if client_id is not None:
        stmt = stmt.where(PriceContract.client_id == client_id)
    if status is not None:
        stmt = stmt.where(PriceContract.status == status)
    if on_date is not None:
        stmt = stmt.where(PriceContract.start_date <= on_date, PriceContract.end_date >= on_date)
    return [_contract_header(contract, client) for contract, client in db.execute(stmt)]


def _line_response(line: PriceContractLine, product: Product, *, current: bool) -> ContractLine:
    return ContractLine(
        item_code=line.item_code, kind_code=line.kind_code, item_name=product.item_name,
        kind_name=product.kind_name, valid_from=line.valid_from, recent_price=line.recent_price,
        pred_price=line.pred_price, buffer_rate=line.buffer_rate, base_cost=line.base_cost,
        suggested_price=line.suggested_price, unit_price=line.unit_price, volatile=line.volatile,
        is_active=line.is_active, reason=line.reason, changed_by=line.changed_by, current=current,
    )


def get_contract_detail(db: Session, contract_id: str) -> ContractDetail:
    contract = _contract(db, contract_id)
    setting = _contract_setting(db)
    today = setting.base_date
    client = db.get(Client, contract.client_id)
    rows = _contract_lines(db, contract_id)
    as_of = max(today, contract.start_date) if contract.status == "초안" else today
    latest = _latest_by_product(rows, as_of) if contract.start_date <= as_of <= contract.end_date else {}
    current_keys = {line for line, _ in latest.values()}
    return ContractDetail(
        **_contract_header(contract, client).model_dump(),
        margin=setting.base_margin + client.margin_adj,
        lines=[_line_response(line, product, current=line in current_keys) for line, product in rows],
    )


def _new_item_recommendation(db: Session, setting: Setting, client: Client, key: tuple[str, str]) -> PriceCalculation:
    if key not in sellable_product_keys(db, setting.base_date):
        raise _contract_error(400, "NOT_IN_CONTRACT", "판매 가능한 품종이 아닙니다")
    try:
        return recommend_product(db, setting, client, *key).price
    except RecommendationError as exc:
        if exc.code == "AUCTION_PRICE_NOT_FOUND":
            raise _contract_error(400, "NOT_IN_CONTRACT", "추천가를 계산할 경락가가 없습니다") from None
        raise


def change_contract(
    sessions: sessionmaker, contract_id: str, request: ContractChange, admin_id: str,
) -> ContractLine:
    try:
        with sessions.begin() as db:
            setting = _contract_setting(db, lock=True)
            contract = _contract(db, contract_id, lock=True)
            today = setting.base_date
            if contract.status != "확정" or not contract.start_date <= today <= contract.end_date:
                raise _contract_error(409, "CONTRACT_STATE", "계약 기간 내 확정 계약만 변경할 수 있습니다")
            key = request.item_code, request.kind_code
            product = db.get(Product, key)
            if product is None:
                raise _contract_error(404, "NOT_FOUND", "품종을 찾을 수 없습니다")
            stop = request.is_active == 0
            if stop and request.unit_price is not None:
                raise _contract_error(400, "BAD_REQUEST", "판매 중단과 가격 변경을 함께 요청할 수 없습니다")
            rows = _contract_lines(db, contract_id)
            previous = _latest_by_product(rows, today).get(key)
            if previous is None:
                if stop:
                    raise _contract_error(400, "NOT_IN_CONTRACT", "계약에 포함된 품종만 판매를 중단할 수 있습니다")
                if any((line.item_code, line.kind_code) == key for line, _ in rows):
                    raise _contract_error(409, "CONTRACT_STATE", "미래 적용 줄이 있는 품종은 추가할 수 없습니다")
                basis = _new_item_recommendation(db, setting, db.get(Client, contract.client_id), key)
                unit_price = request.unit_price if request.unit_price is not None else basis.unit_price
            else:
                basis, _ = previous
                if not basis.is_active and not stop:
                    raise _contract_error(409, "CONTRACT_STATE", "판매 중단 품종은 가격을 변경하거나 재추가할 수 없습니다")
                if not stop and request.unit_price is None:
                    raise _contract_error(400, "BAD_REQUEST", "가격 변경에는 계약가가 필요합니다")
                unit_price = basis.unit_price if stop else request.unit_price
            if previous is not None and basis.valid_from == today:
                line = basis
            else:
                line = PriceContractLine(
                    contract_id=contract_id, item_code=key[0], kind_code=key[1], valid_from=today,
                    recent_price=basis.recent_price, pred_price=basis.pred_price, buffer_rate=basis.buffer_rate,
                    base_cost=basis.base_cost, suggested_price=basis.suggested_price, volatile=basis.volatile,
                )
                db.add(line)
            line.unit_price = unit_price
            line.is_active = int(not stop)
            line.reason = request.reason
            line.changed_by = admin_id
            line.changed_at = func.now()
            db.flush()
            result = _line_response(line, product, current=True)
        return result
    except RecommendationError as exc:
        if exc.code in {"INVENTORY_TABLE_UNAVAILABLE", "FORECAST_TABLE_UNAVAILABLE", "FORECAST_NOT_FOUND"}:
            raise _contract_error(503, "CONTRACT_RECOMMENDATION_UNAVAILABLE", "계약 추천가를 생성할 수 없습니다") from None
        raise _contract_error(500, "CONTRACT_WRITE_FAILED", "계약 변경을 저장하지 못했습니다") from None
    except SQLAlchemyError:
        raise _contract_error(500, "CONTRACT_WRITE_FAILED", "계약 변경을 저장하지 못했습니다") from None
