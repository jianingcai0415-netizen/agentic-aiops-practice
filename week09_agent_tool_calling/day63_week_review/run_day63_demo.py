import argparse
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
WEEK_DIR = BASE_DIR.parent
DAY62_AGENT = WEEK_DIR / "day62_fixed_workflow_agent" / "fixed_rca_agent.py"
EXAMPLES_DIR = BASE_DIR / "examples"
REPORTS_DIR = BASE_DIR / "reports"


def build_command(
    alert_path: Path, output_path: Path, args: argparse.Namespace
) -> list[str]:
    command = [
        sys.executable,
        str(DAY62_AGENT),
        "--alert",
        str(alert_path),
        "--output",
        str(output_path),
        "--provider",
        args.provider,
        "--max-candidate-services",
        str(args.max_candidate_services),
    ]

    if args.provider == "openai-compatible":
        command.extend(  # 追加参数，里面全是命令
            [
                "--api-key-env",
                args.api_key_env,
                "--base-url",
                args.base_url,
                "--model",
                args.model,
                "--max-tokens",
                str(args.max_tokens),
            ]
        )

    return command


def run_case(alert_path: Path, args: argparse.Namespace) -> None:
    output_path = REPORTS_DIR / f"{alert_path.stem}_report.json"
    command = build_command(alert_path, output_path, args)

    subprocess.run(command, check=True)
    print(f"[OK] {alert_path.name} -> {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Day63 Week09 Agent demo cases.")
    parser.add_argument(
        "--provider",
        choices=["template", "openai-compatible"],
        default="template",
    )
    parser.add_argument("--api-key-env", default="LLM_API_KEY")
    parser.add_argument("--base-url", default="https://api.openai.com/v1")
    parser.add_argument("--model")
    parser.add_argument("--max-tokens", type=int, default=2500)
    parser.add_argument("--max-candidate-services", type=int, default=3)

    args = parser.parse_args()

    if args.provider == "openai-compatible" and not args.model:
        parser.error("--model is required when --provider openai-compatible")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    for alert_path in sorted(
        EXAMPLES_DIR.glob("*.json")
    ):  # 遍历该文件夹下的所有项目，返回一个生成器；* 是通配符.json 是后缀名。
        run_case(alert_path, args)


if __name__ == "__main__":
    main()
