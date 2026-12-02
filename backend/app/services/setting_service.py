from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.models import Setting
from app.schemas.setting import SettingResponse, SettingUpdate
from app.services.price_contract_service import CONTRACT_CYCLE_DAYS


def _get_setting(db: Session, *, lock: bool = False) -> Setting:
    setting = db.get(Setting, 1, with_for_update=lock)
    if setting is None:
        raise HTTPException(503, detail={"code": "SETTING_UNAVAILABLE", "message": "운영 설정이 없습니다"})
    return setting


def _response(setting: Setting) -> SettingResponse:
    return SettingResponse(
        base_margin=setting.base_margin,
        min_margin=setting.min_margin,
        safety_rate=setting.safety_rate,
        contract_start=setting.contract_start,
        contract_cycle_days=CONTRACT_CYCLE_DAYS,
        base_date=setting.base_date,
    )


def get_settings(db: Session) -> SettingResponse:
    return _response(_get_setting(db))


def update_settings(sessions: sessionmaker, request: SettingUpdate) -> SettingResponse:
    changes = request.model_dump(exclude_unset=True)
    try:
        with sessions.begin() as db:
            setting = _get_setting(db, lock=True)
            for name, value in changes.items():
                setattr(setting, name, value)
            result = _response(setting)
        return result
    except SQLAlchemyError:
        raise HTTPException(
            500,
            detail={"code": "SETTING_WRITE_FAILED", "message": "운영 설정을 저장하지 못했습니다"},
        ) from None
