import os
import time
import uuid

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from workflow import run_ai_workflow


API_TOKEN_ENV = "COURSE_API_TOKEN"

app = FastAPI(title="Modern Software AI API", version="0.2.0")

# 跨域配置，兼容本地HTML页面访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8000", "http://localhost:8000", "null"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

# 请求体约束模型
class AskRequest(BaseModel):
    """请求体模型限制问题长度，避免无边界输入。"""
    question: str = Field(min_length=1, max_length=500)

# 统一响应模型
class AskResponse(BaseModel):
    """响应体模型标准化返回字段。"""
    answer: str
    sources: list[str]
    ok: bool
    request_id: str
    elapsed_ms: int

# 读取环境变量Token
def expected_token() -> str:
    token = os.getenv(API_TOKEN_ENV)
    if not token:
        raise HTTPException(status_code=500, detail=f"{API_TOKEN_ENV} is not configured")
    return token

# Token鉴权校验
def check_token(authorization: str | None) -> None:
    expected = f"Bearer {expected_token()}"
    if authorization != expected:
        raise HTTPException(status_code=401, detail="invalid token")

# 健康检查接口（无需鉴权）
@app.get("/health")
def health() -> dict:
    return {"status": "ok"}

# 核心AI问答接口
@app.post("/api/ask", response_model=AskResponse)
def ask(payload: AskRequest, request: Request, authorization: str | None = Header(default=None)) -> dict:
    check_token(authorization)
    start = time.perf_counter()
    result = run_ai_workflow(payload.question)
    elapsed_ms = int((time.perf_counter() - start) * 1000)
    return {
        **result,
        "request_id": request.headers.get("X-Request-ID", str(uuid.uuid4())),
        "elapsed_ms": elapsed_ms,
    }