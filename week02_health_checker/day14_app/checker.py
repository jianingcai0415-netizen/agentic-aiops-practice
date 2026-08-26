import json
import requests


def load_urls(file_path: str) -> list[str]:
    urls = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            clean_line = line.strip()
            if clean_line != "":
                urls.append(clean_line)
    return urls


def check_url(url: str, timeout: 3) -> dict:
    try:
        response = requests.get(url, timeout=timeout)
        return {
            "url": url,
            "status": "OK" if response.status_code < 400 else "Failed",
            "status_code": response.status_code,
            "response_time": round(response.elapsed.total_seconds(), 3),
            "error": None,
        }
    except requests.RequestException as e:
        return {
            "url": url,
            "status": "Failed",
            "status_code": None,
            "response_time": None,
            "error": str(e),
        }


def check_urls(urls: list[str], timeout: float = 3) -> list[dict]:
    results = []
    for url in urls:
        result = check_url(url, timeout)
        results.append(result)
    return results


def generate_report(results: list[dict]) -> dict:
    total_count = len(results)
    # success_count = 0
    # for item in results:
    # if item["status"] == "OK":
    # success_count += 1
    success_count = sum(1 for result in results if result["status"] == "OK")
    # 这里sum有一个就加一个，不同于sum([1 for item in results ...])这种列表推导
    return {
        "total_count": total_count,
        "success_count": success_count,
        "failed_count": total_count - success_count,
        "results": results,
    }


def save_report(report: dict, output_path: str) -> None:
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=4)
