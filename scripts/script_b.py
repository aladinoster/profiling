"""Sample workload: 2 threads doing CPU + memory work."""

import threading


def cpu_work():
    """Matrix multiplication using nested lists."""
    size = 80
    a = [[i * j for j in range(size)] for i in range(size)]
    b = [[i + j for j in range(size)] for i in range(size)]
    result = [[0] * size for _ in range(size)]
    for i in range(size):
        for j in range(size):
            for k in range(size):
                result[i][j] += a[i][k] * b[k][j]
    return result


def memory_work():
    """Build and discard large lists to exercise memory allocation."""
    collections = []
    for i in range(50):
        collections.append(list(range(i * 1000)))
    return collections


def worker(thread_id: int):
    print(f"[script_b] thread-{thread_id} starting")
    cpu_work()
    memory_work()
    print(f"[script_b] thread-{thread_id} done")


def main():
    threads = [threading.Thread(target=worker, args=(i,)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("[script_b] finished")


if __name__ == "__main__":
    main()
