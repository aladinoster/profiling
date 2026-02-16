"""Sample workload: 3 threads doing CPU + memory work."""

import threading
import random
import string


def sorting_work():
    """Sort large random lists."""
    for _ in range(20):
        data = [random.randint(0, 1_000_000) for _ in range(50_000)]
        data.sort()


def string_work():
    """Build and process large strings."""
    chunks = []
    for _ in range(200):
        chunk = "".join(random.choices(string.ascii_letters, k=5000))
        chunks.append(chunk.upper().replace("A", "Z"))
    return "".join(chunks)


def memory_work():
    """Allocate nested data structures."""
    store = {}
    for i in range(500):
        store[i] = {
            "values": list(range(i * 100)),
            "label": f"entry-{i}",
        }
    return store


def worker(thread_id: int):
    print(f"[script_c] thread-{thread_id} starting")
    sorting_work()
    string_work()
    memory_work()
    print(f"[script_c] thread-{thread_id} done")


def main():
    threads = [threading.Thread(target=worker, args=(i,)) for i in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("[script_c] finished")


if __name__ == "__main__":
    main()
