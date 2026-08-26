import json
import requests
import argparse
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


def main() -> None:
    parser = argparse.ArgumentParser()
    current_dir = os.path.dirname(os.path.abspath(__file__))
    target_file_path = os.path.join(current_dir, "urls.txt")
    output_file_path = os.path.join(current_dir, "report.json")
    parser.add_argument("--input", default=target_file_path)
    parser.add_argument("--output", default=output_file_path)
    parser.add_argument("--timeout", type=float, default=3)
    args = parser.parse_args()
    urls = load_urls(args.input)
    results = [check_url(url, args.timeout) for url in urls]
    """
    results=[]
    for url in urls:
        res=check_url(url,arg.timeout)
        results.append(res)
    """
    report = generate_report(results)
    save_report(report, args.output)
    print("总数:", report["total_count"])
    print("成功:", report["success_count"])
    print("失败:", report["failed_count"])


if __name__ == "__main__":
    main()
