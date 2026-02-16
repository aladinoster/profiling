"""Read Scalene JSON output and print comparison tables with Rich."""

import json
import re
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="Summarize and compare Scalene profiling results.")
console = Console()


def load_results(path: Path) -> dict:
    return json.loads(path.read_text())


def _script_label(script_path: str) -> str:
    return Path(script_path).name


def _detect_threads(data: dict) -> int:
    """Detect thread count from Scalene's profiled source lines.

    Looks for threading.Thread construction patterns in the source code
    captured by Scalene (e.g. ``range(N)`` in list comprehensions that
    create Thread objects, or explicit Thread() constructor calls).
    Falls back to counting ``.start()`` calls when the range pattern
    isn't found.
    """
    thread_create_lines: list[str] = []
    start_calls = 0

    for fdata in data.get("files", {}).values():
        for ln in fdata.get("lines", []):
            src = ln.get("line", "").strip()
            if "threading.Thread" in src:
                thread_create_lines.append(src)
            if src.endswith(".start()"):
                start_calls += 1

    # Try to extract count from ``range(N)`` in Thread-creation lines
    for src in thread_create_lines:
        match = re.search(r"range\((\d+)\)", src)
        if match:
            return int(match.group(1))

    # Count explicit Thread() constructor calls (without a loop)
    if thread_create_lines:
        return len(thread_create_lines)

    # Fall back to .start() calls observed by Scalene
    if start_calls:
        return start_calls

    return 1  # main thread only


@app.command()
def show(
    input_file: Annotated[
        str,
        typer.Option("--input", "-i", help="Path to combined JSON output"),
    ] = "results/profile_results.json",
    top_lines: Annotated[
        int,
        typer.Option("--top", "-t", help="Number of top hotspot lines to show per script"),
    ] = 5,
) -> None:
    """Print profiling summary tables to the terminal."""
    path = Path(input_file)
    if not path.exists():
        console.print(f"[red]File not found:[/red] {path}")
        raise typer.Exit(code=1)

    results = load_results(path)

    # --- Overview table ---
    overview = Table(title="Profile Overview", show_lines=True)
    overview.add_column("Metric", style="bold")
    for script in results:
        overview.add_column(_script_label(script), justify="right")

    rows: list[tuple[str, ...]] = []
    rows.append(("Elapsed time (s)",) + tuple(
        f"{r['elapsed_time_sec']:.2f}" for r in results.values()
    ))
    rows.append(("Max memory footprint (MB)",) + tuple(
        f"{r['max_footprint_mb']:.1f}" for r in results.values()
    ))
    rows.append(("Memory growth rate (%)",) + tuple(
        f"{r['growth_rate']:.2f}" for r in results.values()
    ))
    rows.append(("Alloc samples",) + tuple(
        str(r["alloc_samples"]) for r in results.values()
    ))
    rows.append(("CPU samples",) + tuple(
        str(len(r.get("samples", []))) for r in results.values()
    ))
    rows.append(("Threads spawned",) + tuple(
        str(_detect_threads(r)) for r in results.values()
    ))

    for row in rows:
        overview.add_row(*row)
    console.print(overview)
    console.print()

    # --- Per-script function table ---
    func_table = Table(title="Function-Level Summary", show_lines=True)
    func_table.add_column("Script", style="bold")
    func_table.add_column("Function")
    func_table.add_column("Line", justify="right")
    func_table.add_column("CPU Python %", justify="right")
    func_table.add_column("CPU C %", justify="right")
    func_table.add_column("Sys %", justify="right")
    func_table.add_column("Core Util", justify="right")
    func_table.add_column("Avg MB", justify="right")
    func_table.add_column("Peak MB", justify="right")
    func_table.add_column("Copy MB/s", justify="right")

    for script, data in results.items():
        label = _script_label(script)
        for fname, fdata in data.get("files", {}).items():
            for fn in fdata.get("functions", []):
                func_table.add_row(
                    label,
                    fn["line"],
                    str(fn["lineno"]),
                    f"{fn['n_cpu_percent_python']:.1f}",
                    f"{fn['n_cpu_percent_c']:.1f}",
                    f"{fn['n_sys_percent']:.1f}",
                    f"{fn['n_core_utilization']:.3f}",
                    f"{fn['n_avg_mb']:.1f}",
                    f"{fn['n_peak_mb']:.1f}",
                    f"{fn['n_copy_mb_s']:.1f}",
                )

    console.print(func_table)
    console.print()

    # --- Top hotspot lines per script ---
    for script, data in results.items():
        label = _script_label(script)
        hotspot_table = Table(title=f"Top {top_lines} CPU Hotspots — {label}", show_lines=True)
        hotspot_table.add_column("Line #", justify="right")
        hotspot_table.add_column("CPU Python %", justify="right")
        hotspot_table.add_column("CPU C %", justify="right")
        hotspot_table.add_column("Sys %", justify="right")
        hotspot_table.add_column("Avg MB", justify="right")
        hotspot_table.add_column("Growth MB", justify="right")
        hotspot_table.add_column("Source", max_width=60)

        all_lines = []
        for fname, fdata in data.get("files", {}).items():
            for ln in fdata.get("lines", []):
                total_cpu = ln.get("n_cpu_percent_python", 0) + ln.get("n_cpu_percent_c", 0)
                if total_cpu > 0:
                    all_lines.append(ln)

        all_lines.sort(
            key=lambda x: x.get("n_cpu_percent_python", 0) + x.get("n_cpu_percent_c", 0),
            reverse=True,
        )

        for ln in all_lines[:top_lines]:
            hotspot_table.add_row(
                str(ln["lineno"]),
                f"{ln['n_cpu_percent_python']:.1f}",
                f"{ln['n_cpu_percent_c']:.1f}",
                f"{ln['n_sys_percent']:.1f}",
                f"{ln['n_avg_mb']:.1f}",
                f"{ln['n_growth_mb']:.1f}",
                ln.get("line", "").rstrip(),
            )

        console.print(hotspot_table)
        console.print()


if __name__ == "__main__":
    app()
