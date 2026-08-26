import pandas as pd


def create_dirty_data(
    input_path: str = "metrics.csv", output_path: str = "metrics_dirty.csv"
) -> None:
    df = pd.read_csv(input_path)
    # 制造缺失值
    df.loc[5, "cpu"] = None
    df.loc[10, "latency"] = None
    df.loc[15, "memory"] = None
    df.loc[18, "timestamp"] = None
    # 制造类型错误
    df["qps"] = df["qps"].astype("object")
    df["latency"] = df["latency"].astype("object")
    df.loc[20, "qps"] = "Null"
    df.loc[25, "latency"] = "bad_value"
    # 制造逻辑错误
    df.loc[30, "cpu"] = -5
    df.loc[35, "cpu"] = 999
    df.loc[40, "memory"] = 150
    df.loc[45, "error_rate"] = -0.1
    df.loc[50, "error_rate"] = 1.5
    # 制造极端离群值：模拟错误采集或脏数据噪声
    df.loc[55, "latency"] = 500000
    # 制造错误时间：模拟日志格式混乱
    df.loc[60, "timestamp"] = "wrong_time"
    df.to_csv(output_path, index=False)
    print(f"dirty data saved to {output_path}")


def inspect_data(file_path: str) -> None:
    df = pd.read_csv(file_path)

    print("\n一、前 10 行数据")
    print(df.head(10))

    print("\n二、字段类型")
    print(df.dtypes)

    print("\n三、缺失值数量")
    print(df.isna().sum())
    # isna()是Pandas 的检测方法，返回一个与 df 形状完全相同的布尔值（True/False）DataFrame
    # sum() 会将每一列的 True 加起来。结果：返回一个 Series，索引是列名，值是每列缺失值的总个数

    print("\n四、基础统计信息")
    print(df.describe(include="all"))
    # df.describe() 默认只统计数值列，忽略：字符串列、时间列，include="all"强制 describe() 把所有的列都拉进来统计


def clean_data(
    input_path: str = "metrics_dirty.csv",
    output_path: str = "metrics_clean.csv",
) -> None:
    df = pd.read_csv(input_path)

    print("\n开始清洗数据...")

    # 一、解析时间列
    # 解析失败的时间会变成 NaT；errors="raise"（默认）直接报错（抛出异常）；errors="ignore"放弃转换
    df["timestamp"] = pd.to_datetime(
        df["timestamp"], errors="coerce"
    )  # to_datetime将这些时间字符串转换为 Pandas 内部统一的 datetime64[ns] 类型

    # 时间都解析失败的行没有时间意义，直接删除
    df = df.dropna(subset=["timestamp"])
    # df.dropna()：删除 DataFrame 中包含空值（NaN 或 NaT）的行
    # subset=["timestamp"]：参数，只检查 timestamp 这一列

    # 二、把数值列转成真正的数字
    # "Null"、"bad_value" 会被转成 NaN
    numeric_columns = ["cpu", "memory", "qps", "latency", "error_rate"]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        )  # pd.to_numeric()：Pandas 内置的数字解析器，专门负责把各种格式变成数字

    # 三、处理物理上不可能的值
    # 这里不直接 clip，是先把明显错误值变成 NaN，再用时间序列方法修复
    df.loc[(df["cpu"] < 0) | (df["cpu"] > 100), "cpu"] = pd.NA
    df.loc[(df["memory"] < 0) | (df["memory"] > 100), "memory"] = pd.NA
    df.loc[df["qps"] < 0, "qps"] = pd.NA
    df.loc[df["latency"] < 0, "latency"] = pd.NA
    df.loc[(df["error_rate"] < 0) | (df["error_rate"] > 1), "error_rate"] = pd.NA

    # 四、处理极端离群值
    # 用 99% 分位数作为上限，避免 500000ms 这种错误值破坏基线
    latency_upper = df["latency"].quantile(
        0.99
    )  # quantile(0.99)：计算该列的 99% 分位数
    df.loc[df["latency"] > latency_upper, "latency"] = (
        pd.NA
    )  # 不直接删是为了保留时间结构

    # 五、按时间排序
    df = df.sort_values("timestamp")

    # 六、时间序列填充
    # 监控指标通常具有连续性，所以优先使用向前填充
    df[numeric_columns] = df[
        numeric_columns
    ].ffill()  # "forward fill"（向前填充），沿着行号从上往下看遇到空值就直接拿上面最近一行的非空值抄下来填进去
    # 需要先向上填充可以选择df[numeric_columns] = df[numeric_columns].bfill().ffill()

    # 如果开头几行就是空值，ffill 无法填充，再用中位数兜底
    for col in numeric_columns:
        df[col] = df[col].fillna(df[col].median())  # fillna只会填Na

    # 七、最终边界保护
    # 这一步是防御性处理，保证输出数据满足物理边界
    df["cpu"] = df["cpu"].clip(0, 100)
    df["memory"] = df["memory"].clip(0, 100)
    df["qps"] = df["qps"].clip(lower=0)
    df["latency"] = df["latency"].clip(lower=0)
    df["error_rate"] = df["error_rate"].clip(0, 1)
    # 这里0就是lower参数位置，1就是upper参数位置
    # 设置了 lower 和 upper，它会把小于 lower 的变成 lower，大于 upper 的变成 upper

    df.to_csv(output_path, index=False)

    print(f"clean data saved to {output_path}")

    print("\n清洗后字段类型：")
    print(df.dtypes)

    print("\n清洗后缺失值数量：")
    print(df.isna().sum())

    print("\n清洗后统计信息：")
    print(df.describe())


if __name__ == "__main__":
    create_dirty_data()

    print("\n========== 脏数据观察 ==========")
    inspect_data("metrics_dirty.csv")

    print("\n========== 数据清洗 ==========")
    clean_data()

    print("\n========== 清洗后数据观察 ==========")
    inspect_data("metrics_clean.csv")
