from datetime import datetime
from app.database import Base, MYSQL_OPTIONS
from sqlalchemy import (
    BigInteger,
    CHAR,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

class RefreshToken(Base):
    __tablename__ = "refresh_token"

    token_id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, nullable=False,
    )
    account_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("account.account_id", name="fk_refresh_token_account", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False, comment="SHA-256 해시")
    family_id: Mapped[str] = mapped_column(CHAR(36), nullable=False, comment="로그인별 토큰 묶음 UUID")
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment="생성 시각 + 7일")
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(),
    )

    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_refresh_token_hash"),
        Index("idx_refresh_token_family", "family_id"),
        dict(MYSQL_OPTIONS),
    )

    def __str__(self):
        return (
            f"토큰번호: {self.token_id}\n계정: {self.account_id}\n"
            f"토큰 묶음: {self.family_id}\n만료: {self.expires_at}\n폐기: {self.revoked_at}"
        )