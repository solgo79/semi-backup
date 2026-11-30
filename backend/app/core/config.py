# core/config.py

import os
from pathlib import Path
from dotenv import load_dotenv


# ==============================
# 환경변수 파일 불러오기
# ==============================

BASE_DIR = Path(__file__).resolve().parents[1]  # app 폴더 경로

load_dotenv(BASE_DIR / ".env")                  # .env 파일 불러오기


# ==============================
# JWT 인증 설정
# ==============================

# JWT 비밀키
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

# JWT 서명 알고리즘
JWT_ALGORITHM = os.getenv(
    "JWT_ALGORITHM", "HS256"
)

# Access Token 유효시간 (60분)
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "60")
)

# ==============================
# RTR 및 세션 설정
# ==============================

# Refresh Token 유효시간 (120분)
JWT_REFRESH_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("JWT_REFRESH_TOKEN_EXPIRE_MINUTES", "120")
)

# 로그인 세션 절대 최대 유효시간 (240분)
JWT_SESSION_MAX_MINUTES = int(
    os.getenv("JWT_SESSION_MAX_MINUTES", "240")
)

