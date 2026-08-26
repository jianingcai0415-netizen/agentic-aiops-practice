from fastapi import FastAPI
from pydantic import BaseModel
from .checker import (
    check_url,
    check_urls,
    generate_report,
    save_report,
)  # 这里.checker表示从当前目录里找

app = FastAPI()


class BatchCheckRequest(BaseModel):
    urls: list[str]
    timeout: float = 3


@app.get("/health")
def health() -> dict:
    return {"status": "OK"}


@app.get("/check")
def check(url: str, timeout: float = 3) -> dict:
    return check_url(url, timeout)


@app.post("/check/batch")
def check_batch(request: BatchCheckRequest) -> dict:
    results = check_urls(request.urls, request.timeout)
    report = generate_report(results)
    return report
