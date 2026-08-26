import os


def count_log(file_path: str) -> dict[str, int]:
    level_counts = {"INFO": 0, "WARN": 0, "ERROR": 0}
    with open(file_path, "r", encoding="utf-8") as f1:
        for line in f1:
            if "INFO" in line:
                level_counts["INFO"] = level_counts["INFO"] + 1
            elif "WARN" in line:
                level_counts["WARN"] = level_counts["WARN"] + 1
            elif "ERROR" in line:
                level_counts["ERROR"] = level_counts["ERROR"] + 1
    return level_counts


if __name__ == "__main__":
    current_dir = os.path.dirname(__file__)
    target_log_path = os.path.join(current_dir, "sample.log")
    result = count_log(target_log_path)
    print("result：")
    for key, value in result.items():
        print(f"{key}：{value}")
