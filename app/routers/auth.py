from typing import Annotated

from fastapi import APIRouter, Depends, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.user import AccountMe, LoginRequest, LoginResponse
from app.services import auth_service


router = APIRouter(prefix="/api/auth", tags=["auth"])
bearer_scheme = HTTPBearer(auto_error=False)


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    detail: ErrorDetail


class ValidationErrorDetail(ErrorDetail):
    fields: dict[str, str]


class ValidationErrorResponse(BaseModel):
    detail: ValidationErrorDetail


@router.post(
    "/login",
    responses={
        401: {"model": ErrorResponse, "description": "Invalid credentials"},
        422: {"model": ValidationErrorResponse, "description": "Invalid request"},
    },
)
def login(request: LoginRequest, db: Annotated[Session, Depends(get_db)]) -> LoginResponse:
    return auth_service.login(db, request)


@router.get(
    "/me",
    responses={
        401: {"model": ErrorResponse, "description": "Missing or invalid bearer token"},
        403: {"model": ErrorResponse, "description": "Inactive client"},
        503: {"model": ErrorResponse, "description": "Base date has not been configured"},
    },
)
def me(
    db: Annotated[Session, Depends(get_db)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer_scheme)],
) -> AccountMe:
    token = credentials.credentials if credentials is not None else None
    return auth_service.get_account_me(db, token)
