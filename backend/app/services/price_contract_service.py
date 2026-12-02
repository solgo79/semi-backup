from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import TYPE_CHECKING

from fastapi import HTTPException
from sqlalchemy import exists, inspect, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.models import AuctionPrice, Client, InventoryLot, PriceContract, PriceContractLine, Product, Setting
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
