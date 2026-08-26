import os

# def error_log_line(file_path: str) -> list[str]:
#     error_line = []
#     with open(file_path, "r", encoding="utf-8") as f1:
#         for line in f1:
#             if "ERROR" in line:
#                 error_line.append(line)
#     return error_line


# if __name__ == "__main__":
#     current_dir = os.path.dirname(__file__)
#     target_log_path = os.path.join(current_dir, "sample.log")
#     errorlines = error_log_line(target_log_path)
#     for line in errorlines:
#         print(line, end="")
def read_log_lines(file_path: str) -> list[str]:
    all_lines = []
    with open(file_path, "r", encoding="utf-8") as f1:
        for line in f1:
            clean_line = line.strip()
            if clean_line != "":
                all_lines.append(clean_line)
    return all_lines


def filter_error_logs(lines: list[str]) -> list[str]:
    error_lines = []
    for line in lines:
        if "ERROR" in line:
            error_lines.append(line)
    return error_lines


if __name__ == "__main__":
    current_dir = os.path.dirname(__file__)
    target_log_path = os.path.join(current_dir, "sample.log")
    output_log_path = os.path.join(current_dir, "error_log.txt")
    all_lines = read_log_lines(target_log_path)
    error_lines = filter_error_logs(all_lines)
    with open(output_log_path, "w", encoding="utf-8") as f2:
        for line in error_lines:
            f2.write(line + "\n")
