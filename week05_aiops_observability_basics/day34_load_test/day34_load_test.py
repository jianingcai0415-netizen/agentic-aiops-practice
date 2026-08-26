import argparse
import statistics

# staristics不依赖 NumPy，专门用于计算平均值、中位数、方差、标准差等基本统计量，适合处理小规模数据
import time
from collections import Counter

# Counter 是 Python 内置的专用字典子类。它的唯一使命就是统计可迭代对象中每个元素出现的次数
from concurrent.futures import ThreadPoolExecutor, as_completed

# concurrent.futures 是 Python 标准库中专门用于“管理并发任务”的高级抽象层
# ThreadPoolExecutor（线程池执行器）：专门管理 “线程（Thread）
# ProcessPoolExecutor（进程池执行器）：专门管理 “进程（Process）
# ThreadPoolExecutor 引入了并发执行（Concurrent），as_completed 引入的是事件驱动（Event-driven），谁先跑完，谁先出声，完全不受任务提交顺序的束缚。
from uuid import uuid4

import requests

DEFAULT_TARGET_URL = "http://127.0.0.1:8000/api/order"
DEFAULT_CONCURRENCY = 5
DEFAULT_TOTAL_REQUESTS = 100
DEFAULT_TIMEOUT_SECONDS = 6.0


def make_request(req_id: int, target_url: str, timeout_seconds: float) -> dict:
    """
    发送一次订单请求。

    返回 dict，而不是直接修改全局变量。
    这样可以避免多线程同时写 success_count / fail_count 时产生竞态问题。
    """
    trace_id = str(uuid4())
    start_time = time.perf_counter()

    try:
        response = requests.get(
            target_url,
            headers={"X-Trace-Id": trace_id},
            timeout=timeout_seconds,
        )

        duration_seconds = time.perf_counter() - start_time

        try:
            response_json = response.json()
        except ValueError:
            response_json = {}

        order_status = response_json.get("order_status")

        is_success = response.status_code == 200 and order_status == "success"

        if is_success:
            result_type = "success"
            reason = "ok"
        else:
            result_type = "failed"
            reason = response_json.get(
                "reason", "business_or_http_failed"
            )  # dict.get(key, default)

        print(
            f"[Req {req_id:03d}] "
            f"{result_type.upper()} | "  # .upper() 方法，作用是将字符串中的所有小写字母转换为大写字母
            f"http={response.status_code} | "
            f"order_status={order_status} | "
            f"latency={duration_seconds:.3f}s | "
            f"trace_id={trace_id}"
        )

        return {
            "req_id": req_id,
            "trace_id": trace_id,
            "success": is_success,
            "result_type": result_type,
            "reason": reason,
            "http_status": response.status_code,
            "latency_seconds": duration_seconds,
        }

    except requests.Timeout as exc:
        duration_seconds = time.perf_counter() - start_time

        print(
            f"[Req {req_id:03d}] TIMEOUT | "
            f"latency={duration_seconds:.3f}s | "
            f"trace_id={trace_id}"
        )

        return {
            "req_id": req_id,
            "trace_id": trace_id,
            "success": False,
            "result_type": "timeout",
            "reason": str(exc),
            "http_status": None,
            "latency_seconds": duration_seconds,
        }

    except requests.RequestException as exc:
        duration_seconds = time.perf_counter() - start_time

        print(
            f"[Req {req_id:03d}] REQUEST_ERROR | "
            f"error={type(exc).__name__} | "
            f"latency={duration_seconds:.3f}s | "
            f"trace_id={trace_id}"
        )

        return {
            "req_id": req_id,
            "trace_id": trace_id,
            "success": False,
            "result_type": "request_error",
            "reason": str(exc),
            "http_status": None,
            "latency_seconds": duration_seconds,
        }


def percentile(values: list[float], percent: float) -> float:
    """
    计算简单百分位数。

    percent=95 表示 P95。
    AIOps 中 P95 / P99 延迟比平均值更重要，因为它更能反映尾部慢请求。
    """
    if not values:
        return 0.0

    sorted_values = sorted(values)
    index = int(
        (percent / 100) * (len(sorted_values) - 1)
    )  # “百分比”转换成了“列表索引（下标）”
    return sorted_values[index]


def print_report(results: list[dict], total_wall_time: float) -> None:
    total = len(results)
    success_count = sum(1 for item in results if item["success"])
    fail_count = total - success_count

    latencies = [item["latency_seconds"] for item in results]

    success_rate = (success_count / total * 100) if total > 0 else 0.0
    fail_rate = (fail_count / total * 100) if total > 0 else 0.0
    qps = (total / total_wall_time) if total_wall_time > 0 else 0.0

    avg_latency = statistics.mean(latencies) if latencies else 0.0
    min_latency = min(latencies) if latencies else 0.0
    max_latency = max(latencies) if latencies else 0.0
    p50_latency = percentile(latencies, 50)
    p95_latency = percentile(latencies, 95)

    result_type_counter = Counter(item["result_type"] for item in results)
    http_status_counter = Counter(item["http_status"] for item in results)
    reason_counter = Counter(item["reason"] for item in results if not item["success"])

    print("\n" + "=" * 60)
    print("Load Test Report")
    print("=" * 60)
    print(f"Total requests:      {total}")
    print(f"Success count:       {success_count}")
    print(f"Fail count:          {fail_count}")
    print(f"Success rate:        {success_rate:.2f}%")
    print(f"Fail rate:           {fail_rate:.2f}%")
    print(f"Total wall time:     {total_wall_time:.2f}s")
    print(f"Throughput QPS:      {qps:.2f} req/s")
    print("-" * 60)
    print(f"Avg latency:         {avg_latency:.4f}s")
    print(f"Min latency:         {min_latency:.4f}s")
    print(f"P50 latency:         {p50_latency:.4f}s")
    print(f"P95 latency:         {p95_latency:.4f}s")
    print(f"Max latency:         {max_latency:.4f}s")
    print("-" * 60)
    print("Result types:")
    for result_type, count in result_type_counter.items():
        print(f"  {result_type}: {count}")

    print("HTTP status:")
    for status_code, count in http_status_counter.items():
        print(f"  {status_code}: {count}")

    if reason_counter:
        print("Failure reasons:")
        for reason, count in reason_counter.most_common():
            print(f"  {reason}: {count}")

    print("=" * 60)


def run_load_test(
    target_url: str,
    concurrency: int,
    total_requests: int,
    timeout_seconds: float,
) -> None:
    print("=" * 60)
    print("Starting load test")
    print("=" * 60)
    print(f"Target URL:       {target_url}")
    print(f"Concurrency:      {concurrency}")
    print(f"Total requests:   {total_requests}")
    print(f"Timeout seconds:  {timeout_seconds}")
    print("=" * 60)

    start_time = time.perf_counter()
    results = []

    with ThreadPoolExecutor(
        max_workers=concurrency
    ) as executor:  # 准备好 concurrency 个线程
        futures = [
            executor.submit(
                make_request,
                req_id,
                target_url,
                timeout_seconds,
            )
            for req_id in range(1, total_requests + 1)
            # executor.submit(...)：把 make_request 函数和它的参数（req_id, target_url, timeout_seconds）打包成一个“任务包裹”，扔进线程池的内部等待队列
        ]

        for future in as_completed(
            futures
        ):  # as_completed 内部会阻塞主线程，直到有任何一个 Future 完成了
            results.append(future.result())

    total_wall_time = time.perf_counter() - start_time

    print_report(results, total_wall_time)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Day34 load test for Agentic AIOps microservice demo."
    )

    parser.add_argument(
        "--url",
        default=DEFAULT_TARGET_URL,
        help="Target API URL. Default: http://127.0.0.1:8000/api/order",
    )

    parser.add_argument(
        "--concurrency",
        type=int,
        default=DEFAULT_CONCURRENCY,
        help="Number of concurrent virtual users.",
    )

    parser.add_argument(
        "--requests",
        type=int,
        default=DEFAULT_TOTAL_REQUESTS,
        help="Total number of requests.",
    )

    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT_SECONDS,
        help="Request timeout in seconds.",
    )

    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()

    run_load_test(
        target_url=args.url,
        concurrency=args.concurrency,
        total_requests=args.requests,
        timeout_seconds=args.timeout,
    )
