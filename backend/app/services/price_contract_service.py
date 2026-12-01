from datetime import date, timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Client, PriceContract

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
