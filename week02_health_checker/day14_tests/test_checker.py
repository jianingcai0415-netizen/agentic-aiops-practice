from week02_health_checker.day14_app.checker import generate_report


def test_generate_report() -> None:
    results = [
        {
            "url": "https://example.com",
            "status": "OK",
            "status_code": 200,
            "response_time": 0.1,
            "error": None,
        },
        {
            "url": "https://bad.example",
            "status": "FAILED",
            "status_code": None,
            "response_time": None,
            "error": "connection failed",
        },
        {
            "url": "https://dead2.com",
            "status": "FAILED",
            "status_code": None,
            "response_time": None,
            "error": "SSL error",
        },
    ]
    report = generate_report(results)
    assert report["total_count"] == 3
    assert report["success_count"] == 1
    assert report["failed_count"] == 2
