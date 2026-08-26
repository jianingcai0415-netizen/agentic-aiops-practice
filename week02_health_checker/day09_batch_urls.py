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


def check_one_url(url: str) -> None:
    response = requests.get(url, timeout=3)
    print(f"{url},{response.status_code},{response.elapsed.total_seconds()}")


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    target_file_path = os.path.join(current_dir, "urls.txt")
    urls = load_urls(target_file_path)
    for url in urls:
        check_one_url(url)
