import importlib.util
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
WEEK_DIR = BASE_DIR.parent
PROJECT_DIR = WEEK_DIR.parent


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    compress = load_module("compress_log_context", BASE_DIR / "compress_log_context.py")
    summarize = load_module("summarize_with_evidence", BASE_DIR / "summarize_with_evidence.py")
    parser = load_module(
        "parse_llm_output",
        WEEK_DIR / "day53_structured_output_parser" / "parse_llm_output.py",
    )

    alert = load_json(BASE_DIR / "day55_alert.json")
    records = compress.load_jsonl_logs(
        PROJECT_DIR
        / "week07_logs_traces_demo"
        / "day47_trace_log_correlation"
        / "logs"
    )

    compressed = compress.build_compressed_context(
        alert=alert,
        records=records,
        minutes_before=5,
        minutes_after=5,
        top_n=5,
    )
    assert compressed["top_errors"], "compressed context should contain log evidence"
    assert compressed["fallback_used"] is False, compressed
    assert compressed["scope_mode"] == "alert_time_window", compressed

    raw_output = summarize.mock_grounded_response(alert, compressed)
    parsed = parser.parse_llm_json(raw_output)
    assert parsed["status"] == "ok", parsed
    assert parsed["data"]["evidence"], "diagnosis should cite evidence"

    print("day55 alignment checks passed")


if __name__ == "__main__":
    main()
