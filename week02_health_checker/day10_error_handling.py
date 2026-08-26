import requests


def check_url(url: str, timeout: float = 3) -> dict:
    try:
        response = requests.get(url, timeout=timeout)
        return {
            "url": url,
            "status": "OK",
            "status_code": response.status_code,
            "response_time": response.elapsed.total_seconds(),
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


if __name__ == "__main__":
    urls = [
        "https://example.com",
        "https://not-exist-aiops-demo.invalid",
        "https://www.baidu.com",
    ]

    for url in urls:
        result = check_url(url)
        print(result)
