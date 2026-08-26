import argparse
import json
from pathlib import Path
from typing import Any

DEFAULT_ALERT_PATH = Path(__file__).parent.parent / "day51_alert_schema" / "alert.json"
DEFAULT_METRICS_PATH = Path(__file__).with_name("metrics_summary.json")
DEFAULT_LOGS_PATH = Path(__file__).with_name("log_snippets.json")
DEFAULT_TEMPLATE_PATH = Path(__file__).with_name("prompt_template.txt")
DEFAULT_OUTPUT_PATH = Path(__file__).with_name("rendered_prompt.txt")


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def dump_json_for_prompt(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def validate_template(template: str) -> list[str]:
    required_placeholders = [
        "{alert_json}",
        "{metrics_summary}",
        "{log_snippets}",
    ]

    errors = []

    for placeholder in required_placeholders:
        if placeholder not in template:
            errors.append(f"missing placeholder: {placeholder}")

    required_output_fields = [
        '"summary"',
        '"severity"',
        '"suspected_service"',
        '"root_cause_hypothesis"',
        '"evidence"',
        '"next_steps"',
        '"confidence"',
        '"need_more_info"',
        '"safe_to_auto_recover"',
    ]

    for field in required_output_fields:
        if field not in template:
            errors.append(f"missing output field requirement: {field}")

    if "只能输出一个合法 JSON 对象" not in template:
        errors.append("template should strictly require JSON-only output")

    return errors


def build_prompt(
    template: str,
    alert: dict[str, Any],
    metrics: dict[str, Any],
    logs: dict[str, Any],
) -> str:
    prompt = template.replace(
        "{alert_json}",
        dump_json_for_prompt(alert),
    )
    prompt = prompt.replace(
        "{metrics_summary}",
        dump_json_for_prompt(metrics),
    )
    prompt = prompt.replace(
        "{log_snippets}",
        dump_json_for_prompt(logs),
    )
    return prompt


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def print_prompt_preview(prompt: str, max_chars: int = 1200) -> None:
    print("=" * 80)
    print("Prompt Preview")
    print("=" * 80)

    if len(prompt) <= max_chars:
        print(prompt)
        return

    print(prompt[:max_chars])
    print("\n... prompt preview truncated ...")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build an AIOps alert summarization prompt from alert, metrics and logs."
    )
    parser.add_argument(
        "--alert",
        type=Path,
        default=DEFAULT_ALERT_PATH,
        help="Path to Day51 alert.json.",
    )
    parser.add_argument(
        "--metrics",
        type=Path,
        default=DEFAULT_METRICS_PATH,
        help="Path to metrics_summary.json.",
    )
    parser.add_argument(
        "--logs",
        type=Path,
        default=DEFAULT_LOGS_PATH,
        help="Path to log_snippets.json.",
    )
    parser.add_argument(
        "--template",
        type=Path,
        default=DEFAULT_TEMPLATE_PATH,
        help="Path to prompt_template.txt.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Path to save rendered prompt.",
    )

    args = parser.parse_args()

    template = load_text(args.template)
    template_errors = validate_template(template)

    if template_errors:
        print("Prompt template validation failed:")
        for error in template_errors:
            print(f"- {error}")
        raise SystemExit(1)

    alert = load_json(args.alert)
    metrics = load_json(args.metrics)
    logs = load_json(args.logs)

    prompt = build_prompt(
        template=template,
        alert=alert,
        metrics=metrics,
        logs=logs,
    )

    args.output.write_text(prompt, encoding="utf-8")

    print_prompt_preview(prompt)
    print("\n" + "=" * 80)
    print("Prompt Build Result")
    print("=" * 80)
    print(f"alert file   : {args.alert}")
    print(f"metrics file : {args.metrics}")
    print(f"logs file    : {args.logs}")
    print(f"template file: {args.template}")
    print(f"output file  : {args.output}")
    print(f"prompt chars : {len(prompt)}")
    print(f"estimated tokens: {estimate_tokens(prompt)}")


if __name__ == "__main__":
    main()
