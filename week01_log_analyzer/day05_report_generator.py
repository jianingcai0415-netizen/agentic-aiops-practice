import os
import json


def analyze_log_pipeline(file_path: str) -> dict:
    total_lines = 0
    level_count = {"INFO": 0, "WARN": 0, "ERROR": 0}
    error_raw_counts = {}

    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            clean_line = line.strip()
            if clean_line != "":
                total_lines = total_lines + 1
            if "INFO" in clean_line:
                level_count["INFO"] += 1
            elif "WARN" in clean_line:
                level_count["WARN"] += 1
            elif "ERROR" in clean_line:
                level_count["ERROR"] += 1
                try:
                    message = clean_line.split("ERROR", 1)[1].strip()
                    if message != "":
                        error_raw_counts[message] = error_raw_counts.get(message, 0) + 1
                except IndexError:
                    continue
    sorted_errors = sorted(error_raw_counts.items(), key=lambda x: x[1], reverse=True)

    top_error_list = []
    for msg, count in sorted_errors:
        error_node = {"message": msg, "count": count}
        top_error_list.append(error_node)
    final_report = {
        "total_lines": total_lines,
        "level_count": level_count,
        "top_errors": top_error_list,
    }
    return final_report


def generate_json_report(report_data: dict, output_path: str):
    with open(output_path, "w", encoding="utf-8") as f_json:
        """dump()直接写入文件，dumps（）返回json字符串"""
        json.dump(report_data, f_json, ensure_ascii=True, indent=4)
        """四个参数分别对应:数据源，目标文件，不乱码，缩进美化"""


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    target_log_path = os.path.join(current_dir, "sample.log")
    output_json_path = os.path.join(current_dir, "report.json")
    report_idct = analyze_log_pipeline(target_log_path)
    generate_json_report = generate_json_report(report_idct, output_json_path)
