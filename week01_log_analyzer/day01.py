import os


def read_and_print_log(file_path):
    with open(file_path, "r", encoding="utf-8") as f1:
        for line in f1:
            clean_line = line.strip()
            if clean_line != "":
                print(clean_line)


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    target_log_path = os.path.join(current_dir, "sample.log")
    print("start reading")
    read_and_print_log(target_log_path)
    print("end reading")
