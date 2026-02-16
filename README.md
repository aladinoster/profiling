# Profiling

Profile Python scripts with [Scalene](https://github.com/plasma-umass/scalene) and collect CPU, memory, and thread info into a single JSON output.

## Setup

```bash
uv sync
```

## Usage

Profile the default sample scripts:

```bash
uv run python main.py
```

Profile specific scripts:

```bash
uv run python main.py --scripts scripts/script_b.py --scripts scripts/script_c.py
```

Custom output path:

```bash
uv run python main.py --output results/custom.json
```

## Output

Results are written to `results/profile_results.json` by default. The JSON is keyed by script path, with each value containing the full Scalene profile (CPU usage, memory allocation, and thread information).

```json
{
  "scripts/script_b.py": { "...scalene output..." },
  "scripts/script_c.py": { "...scalene output..." }
}
```

## Summary

Print a Rich-formatted comparison of the profiling results to the terminal:

```bash
uv run python summary.py
```

Read from a custom JSON file:

```bash
uv run python summary.py --input results/custom.json
```

Show more hotspot lines per script (default is 5):

```bash
uv run python summary.py --top 10
```

The summary displays three tables:

- **Profile Overview** — side-by-side comparison of elapsed time, peak memory, growth rate, and sample counts
- **Function-Level Summary** — per-function CPU (Python/C), system time, core utilization, and memory metrics
- **Top CPU Hotspots** — the most expensive lines of code in each script, with source context

## Sample Scripts

- `scripts/script_b.py` — 2 threads: matrix multiplication + memory allocation
- `scripts/script_c.py` — 3 threads: sorting, string processing, nested data structures
