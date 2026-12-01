# main.py

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.database import engine
from app.routers.auth import router as auth_router
from app.routers.dashboard import router as dashboard_router
from app.routers.inbound import router as inbound_router
from app.routers.inventory import router as inventory_router
from app.routers.statistics import router as statistics_router


# ==============================
# FastAPI 서버 설정
# ==============================

app = FastAPI(
    title="청과물 재고·발주 관리 시스템",
    description="Backend API",
    version="0.1.0"
)
app.include_router(auth_router)
app.include_router(inbound_router)
app.include_router(inventory_router)
app.include_router(statistics_router)
app.include_router(dashboard_router)


@app.exception_handler(RequestValidationError)
async def request_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
    fields = {}
    for error in exc.errors():
        location = error["loc"]
        field = "request"
        if len(location) >= 2 and location[0] == "body" and location[1] in ("login_id", "password"):
            field = location[1]
        fields[field] = (
            "필수 입력값입니다" if error["type"] == "missing" else "입력 형식을 확인해 주세요"
        )

    return JSONResponse(
        status_code=422,
        content={
            "detail": {
                "code": "VALIDATION_ERROR",
                "message": "입력값을 확인해 주세요",
                "fields": fields,
            }
        },
    )


# ==============================
# 서버 작동 확인
# ==============================

@app.get("/")
def root():
    return{
        "message":"Backend API Server Running"
    }
    
# ==============================
# 서버 상태 확인
# ==============================    

@app.get("/health")
def health_check():
    return{
        "status":"healthy"
    }
    
# ==============================
# 데이터베이스 연결 확인
# ==============================

@app.get("/helth/db")
def database_health_check():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        
    return{
        "status": "healthy",
        "database": "connected"
    }
    
