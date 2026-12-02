from typing import Annotated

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
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.order_detail import OrderDetailResponse
from app.services import auth_service, order_detail_service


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