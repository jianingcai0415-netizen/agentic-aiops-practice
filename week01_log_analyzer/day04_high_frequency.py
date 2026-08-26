import os


def extract_error_messages(file_path: str) -> list[str]:
    error_messages = []
    with open(file_path, "r", encoding="utf-8") as f1:
        for line in f1:
            if "ERROR" in line:
                # try:
                message = line.split("ERROR", 1)[1].strip()
                if message != "":
                    error_messages.append(message)
                # except IndexError:
                #     continue
    return error_messages


def count_and_sort_errors(message: list) -> list[tuple[str, int]]:
    error_count = {}
    for msg in message:
        error_count[msg] = error_count.get(msg, 0) + 1
        error_yuanzu = error_count.items()
        sorted_errors = sorted(error_yuanzu, key=lambda x: x[1], reverse=True)
    return sorted_errors


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    target_log_path = os.path.join(current_dir, "sample.log")
    message = extract_error_messages(target_log_path)
    sorted_result = count_and_sort_errors(message)
    for msg, count in sorted_result:
        print(f"错误类型：{msg:<30} | 发生次数:{count:>5} 次")
