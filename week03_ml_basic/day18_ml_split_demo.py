import random


def print_ml_concepts() -> None:
    print("一、机器学习两大阵营")
    print("监督学习：数据同时包含特征 X 和标签 y。")
    print("无监督学习：数据只有特征 X，没有标签 y。")

    print("\n二、三类经典任务")
    print("分类：预测离散类别，例如正常 0 / 异常 1。")
    print("回归：预测连续数值，例如下一分钟 CPU 使用率。")
    print("聚类：没有标签，把相似样本自动分组。")

    print("\n三、为什么 AIOps 异常检测常用无监督学习")
    print("1. 真实故障样本很少，正常数据远多于异常数据。")
    print("2. 给每一秒监控数据打标签成本极高。")
    print("3. 新型故障和未知攻击没有历史标签。")
    print("4. 无监督学习可以先学习正常基线，再发现偏离基线的异常点。")


def manual_train_test_split(
    X: list,
    y: list,
    test_ratio: float = 0.2,
    seed: int = 42,
) -> tuple[list, list, list, list]:
    random.seed(seed)
    # 把特征和标签绑在一起，防止打乱时错位
    dataset = list(zip(X, y))

    # 打乱数据，避免原始顺序影响训练和测试
    random.shuffle(dataset)

    total_samples = len(dataset)
    test_size = int(total_samples * test_ratio)

    test_data = dataset[:test_size]  # 切片规则，取0~test_size-1
    train_data = dataset[test_size:]  # 切片规则，取test_size-1~末尾元素

    X_test = []
    y_test = []
    X_train = []
    y_train = []

    for features, label in test_data:
        X_test.append(features)
        y_test.append(label)

    for features, label in train_data:
        X_train.append(features)
        y_train.append(label)

    return X_train, X_test, y_train, y_test  # 必须遵守这个顺序


def supervised_classification_demo() -> None:
    print("\n========== 监督学习：分类任务 ==========")

    # 每个样本是一台服务器某一分钟的状态：
    # [cpu, memory, qps, latency, error_rate]
    X = [
        [20, 55, 120, 40, 0.001],
        [25, 58, 140, 45, 0.002],
        [30, 60, 160, 50, 0.003],
        [85, 70, 220, 180, 0.080],
        [22, 56, 130, 42, 0.001],
        [28, 59, 150, 48, 0.002],
        [90, 75, 240, 210, 0.120],
        [24, 57, 135, 43, 0.001],
        [26, 58, 145, 46, 0.002],
        [88, 73, 230, 190, 0.100],
    ]

    # 标签：0 表示正常，1 表示异常
    y = [0, 0, 0, 1, 0, 0, 1, 0, 0, 1]

    X_train, X_test, y_train, y_test = manual_train_test_split(
        X,
        y,
        test_ratio=0.3,
        seed=42,
    )

    print("总样本数:", len(X))
    print("训练集样本数:", len(X_train))
    print("测试集样本数:", len(X_test))

    print("\n训练集特征 X_train:")
    print(X_train)

    print("\n训练集标签 y_train:")
    print(y_train)

    print("\n测试集特征 X_test:")
    print(X_test)

    print("\n测试集标签 y_test:")
    print(y_test)


def regression_demo() -> None:
    print("\n========== 监督学习：回归任务 ==========")

    # 特征：当前 CPU 和 QPS
    X = [
        [20, 120],
        [30, 150],
        [40, 180],
        [50, 210],
        [60, 240],
    ]

    # 标签：下一分钟 latency
    y = [40.5, 55.2, 70.1, 90.8, 130.4]

    print("回归任务的标签不是类别，而是连续数值。")
    print("特征 X:", X)
    print("标签 y:", y)


def unsupervised_demo() -> None:
    print("\n========== 无监督学习：异常检测 / 聚类 ==========")

    # 无监督学习没有 y，只有 X
    X = [
        [20, 55, 120, 40, 0.001],
        [25, 58, 140, 45, 0.002],
        [30, 60, 160, 50, 0.003],
        [22, 56, 130, 42, 0.001],
        [90, 75, 240, 210, 0.120],
    ]

    print("无监督学习数据只有特征 X，没有标签 y。")
    print("模型需要自己发现哪些样本偏离正常分布。")
    print("样本 X:")
    print(X)

    print("\n在 AIOps 中，前 4 个样本看起来像正常系统状态。")
    print("最后 1 个样本 CPU、Latency、Error Rate 都很高，可能是异常点。")


def explain_train_test_split() -> None:
    print("\n========== 为什么要切分训练集和测试集 ==========")
    print("训练集：给模型学习规律，相当于教材。")
    print("测试集：检验模型是否真的学会，相当于考试。")
    print("如果用同一份数据既训练又测试，模型可能只是死记硬背。")
    print("这种现象叫过拟合。")


if __name__ == "__main__":
    print_ml_concepts()
    supervised_classification_demo()
    regression_demo()
    unsupervised_demo()
    explain_train_test_split()
