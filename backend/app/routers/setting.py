from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, sessionmaker

from app.database import get_db
from app.routers.auth import get_rtr_session_factory
from app.routers.inbound import require_admin
from app.schemas.setting import SettingResponse, SettingUpdate
from app.services import setting_service

router = APIRouter(
    prefix="/api/admin/settings", tags=["admin-settings"], dependencies=[Depends(require_admin)],
)


@router.get("")
def get_settings(db: Annotated[Session, Depends(get_db)]) -> SettingResponse:
    return setting_service.get_settings(db)


@router.patch("")
def update_settings(
    request: SettingUpdate,
    sessions: Annotated[sessionmaker, Depends(get_rtr_session_factory)],
) -> SettingResponse:
    return setting_service.update_settings(sessions, request)
