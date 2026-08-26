import argparse
import subprocess
import sys
from argparse import Namespace
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
WEEK_DIR = BASE_DIR.parent
DAY55_SCRIPT = WEEK_DIR / "day55_context_compression" / "summarize_with_evidence.py"
EXAMPLES_DIR = BASE_DIR / "examples"
REPORTS_DIR = BASE_DIR / "reports"


def build_command(case_dir: Path, output_path: Path, args: Namespace) -> list[str]:
    command = [
        sys.executable,
        str(DAY55_SCRIPT),
        "--alert",
        str(case_dir / "alert.json"),
        "--metrics",
        str(case_dir / "metrics_summary.json"),
        "--log-evidence",
        str(case_dir / "compressed_log_evidence.json"),
        "--provider",
        args.provider,
        "--output",
        str(output_path),
    ]

    if args.provider == "openai-compatible":
        command.extend(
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

        if args.disable_json_mode:
            command.append("--disable-json-mode")

    return command


def run_case(case_dir: Path, args: Namespace) -> None:
    output_path = REPORTS_DIR / f"{case_dir.name}_report.json"
    command = build_command(case_dir, output_path, args)

    subprocess.run(command, check=True)
    # 来自 Python 的内置标准库 subprocess，在当前 Python 脚本中，启动一个新的“子进程”（外部程序），运行命令，并等待其执行完毕。
    # check=True 的含义是：subprocess.run 会检查这个退出码。
    # 一旦发现非 0 退出码，它就会立刻抛出一个 CalledProcessError 异常，强行中断当前的主程序，并把错误信息直接甩在你的脸上
    print(f"[OK] {case_dir.name} -> {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Week08 LLM AIOps demo cases.")
    parser.add_argument(
        "--provider", choices=["mock", "openai-compatible"], default="mock"
    )
    parser.add_argument("--api-key-env", default="LLM_API_KEY")
    parser.add_argument("--base-url", default="https://api.openai.com/v1")
    parser.add_argument("--model")
    parser.add_argument("--max-tokens", type=int, default=2500)
    parser.add_argument("--disable-json-mode", action="store_true")
    args = parser.parse_args()

    if args.provider == "openai-compatible" and not args.model:
        parser.error("--model is required when --provider openai-compatible")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    for case_dir in sorted(
        EXAMPLES_DIR.iterdir()
    ):  # iterdir() 是 pathlib.Path 对象的方法，它返回一个迭代器，用来遍历该目录下的所有子项
        if (
            case_dir.is_dir()
        ):  # .is_dir() 是 Path 对象的方法，用来判断当前路径是否指向一个文件夹（目录）
            run_case(case_dir, args)


if __name__ == "__main__":
    main()
