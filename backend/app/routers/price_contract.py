from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Security
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session, sessionmaker

from app.database import get_db
from app.routers.auth import get_rtr_session_factory
from app.routers.inbound import bearer_scheme, require_admin
from app.schemas.price_contract import ContractChange, ContractDetail, ContractHeader, ContractLine, ContractStatus, UserContract
from app.schemas.user import Account
from app.services import auth_service, price_contract_service as service

router = APIRouter(prefix="/api/user", tags=["user-contract"])
admin_router = APIRouter(prefix="/api/admin/contracts", tags=["admin-contracts"], dependencies=[Depends(require_admin)])


def require_user(
    db: Annotated[Session, Depends(get_db)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer_scheme)],
) -> Account:
    return auth_service.authenticate_token(db, credentials.credentials if credentials else None, required_role="user")


@router.get("/contract")
def get_user_contract(
    db: Annotated[Session, Depends(get_db)], account: Annotated[Account, Depends(require_user)],
) -> UserContract:
    return service.get_user_contract(db, account.client_id)


@admin_router.get("")
def list_contracts(
    db: Annotated[Session, Depends(get_db)],
    client_id: str | None = None,
    status: ContractStatus | None = None,
    on_date: Annotated[date | None, Query(alias="date")] = None,
) -> list[ContractHeader]:
    return service.list_contracts(db, client_id=client_id, status=status, on_date=on_date)


@admin_router.get("/{contract_id}")
def get_contract_detail(contract_id: str, db: Annotated[Session, Depends(get_db)]) -> ContractDetail:
    return service.get_contract_detail(db, contract_id)


@admin_router.post("/{contract_id}/changes")
def change_contract(
    contract_id: str, request: ContractChange,
    sessions: Annotated[sessionmaker, Depends(get_rtr_session_factory)],
    account: Annotated[Account, Depends(require_admin)],
) -> ContractLine:
    return service.change_contract(sessions, contract_id, request, account.account_id)
