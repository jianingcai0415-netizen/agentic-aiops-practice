import json
import requests
import os


def load_urls(file_path: str) -> list[str]:
    urls = []
    with open(file_path, "r", encoding="utf-8") as f1:
        for line in f1:
            clean_line = line.strip()
            if clean_line != "":
                urls.append(clean_line)
    return urls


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


def generate_report(results: list[dict]) -> dict:
    total_count = len(results)
    success_count = 0
    failed_count = 0
    for item in results:
        if item["status"] == "OK":
            success_count += 1
        else:
            failed_count += 1
    return {
        "total_count": total_count,
        "success_count": success_count,
        "failed_count": failed_count,
        "results": results,
    }


def save_report(reprot: dict, output_path: str) -> None:
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(reprot, f, ensure_ascii=False, indent=4)


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    target_file_path = os.path.join(current_dir, "urls.txt")
    output_file_path = os.path.join(current_dir, "report.json")
    urls = load_urls(target_file_path)
    results = []
    for url in urls:
        result = check_url(url)
        results.append(result)
    report = generate_report(results)
    save_report(report, output_file_path)
