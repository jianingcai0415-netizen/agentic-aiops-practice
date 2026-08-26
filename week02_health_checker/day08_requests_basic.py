import requests

url = "https://example.com"
response = requests.get(url, timeout=3)
print(f"url: {url}")
print(f"status_code:, {response.status_code}")
print(f"response_time: {response.elapsed.total_seconds()}")
