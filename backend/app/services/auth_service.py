from typing import Literal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import JWT_ACCESS_TOKEN_EXPIRE_MINUTES
from app.core.security import create_access_token, decode_access_token, verify_password
from app.models import Account, Client, Setting
from app.schemas.user import Account as AccountResponse
from app.schemas.user import AccountMe, LoginRequest, LoginResponse


def _account_response(account: Account, client: Client | None) -> AccountResponse:
    response = AccountResponse.model_validate(account)
    if client is not None:
        response.client_name = client.name
    return response


def login(db: Session, request: LoginRequest) -> LoginResponse:
    result = db.execute(
        select(Account, Client)
        .outerjoin(Client, Account.client_id == Client.client_id)
        .where(Account.login_id == request.login_id)
    ).one_or_none()
    invalid_credentials = HTTPException(
        status_code=401,
        detail={
            "code": "INVALID_CREDENTIALS",
            "message": "아이디 또는 비밀번호가 맞지 않습니다",
        },
    )
    if result is None:
        raise invalid_credentials

    account, client = result
    if not verify_password(request.password, account.password_hash):
        raise invalid_credentials

    claims = {"sub": account.account_id, "role": account.role}
    if account.role == "user":
        if client is None or client.active != 1:
            raise invalid_credentials
        claims["client_id"] = client.client_id

    return LoginResponse(
        access_token=create_access_token(claims),
        expires_in=JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        account=_account_response(account, client),
    )


def authenticate_token(
    db: Session,
    token: str | None,
    required_role: Literal["admin", "user"] | None = None,
) -> AccountResponse:
    unauthorized = HTTPException(
        status_code=401,
        detail={"code": "UNAUTHORIZED", "message": "인증이 만료되었거나 유효하지 않습니다. 다시 로그인해 주세요."},
        headers={"WWW-Authenticate": "Bearer"},
    )
    claims = decode_access_token(token) if token else None
    if claims is None or not isinstance(claims.get("sub"), str) or not claims["sub"]:
        raise unauthorized

    result = db.execute(
        select(Account, Client)
        .outerjoin(Client, Account.client_id == Client.client_id)
        .where(Account.account_id == claims["sub"])
    ).one_or_none()
    if result is None:
        raise unauthorized

    account, client = result
    if claims.get("role") != account.role or claims.get("client_id") != account.client_id:
        raise unauthorized

    if account.role == "user" and (client is None or client.active != 1):
        raise HTTPException(
            status_code=403,
            detail={"code": "ACCOUNT_INACTIVE", "message": "사용 중지된 거래처입니다"},
        )
    if required_role is not None and account.role != required_role:
        raise HTTPException(
            status_code=403,
            detail={"code": "FORBIDDEN", "message": "접근 권한이 없습니다"},
        )

    return _account_response(account, client)


def get_account_me(db: Session, token: str | None) -> AccountMe:
    account = authenticate_token(db, token)
    base_date = db.scalar(select(Setting.base_date).where(Setting.id == 1))
    if base_date is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "SETTING_UNAVAILABLE", "message": "기준 날짜가 설정되지 않았습니다"},
        )

    return AccountMe(**account.model_dump(), base_date=base_date)
