import requests
from fastapi import FastAPI

app = FastAPI()


def check_url(url: str, timeout: float = 3) -> dict:
    try:
        response = requests.get(url, timeout=timeout)
        return {
            "url": url,
            "status": "OK" if response.status_code < 400 else "FAILED",
            "status_code": response.status_code,
            "response_time": round(response.elapsed.total_seconds(), 3),
            # round()是四舍五入函数，3用来表示保留几位小数
            "error": None,
        }
    except requests.RequestException as e:
        return {
            "url": url,
            "status": "FAILED",
            "status_code": None,
            "response_time": None,
            "error": str(e),
        }


@app.get("/health")
def health() -> dict:
    return {"status": "OK"}


@app.get("/check")
def check(url: str, timeout: float = 3) -> dict:
    return check_url(url, timeout)
