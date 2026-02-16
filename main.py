"""Typer CLI that profiles Python scripts with Scalene and collects JSON results."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Annotated, Optional

import typer

app = typer.Typer(help="Profile Python scripts using Scalene.")

DEFAULT_SCRIPTS = [
    "scripts/script_b.py",
    "scripts/script_c.py",
]
DEFAULT_OUTPUT = "results/profile_results.json"


@app.command()
def profile(
    scripts: Annotated[
        Optional[list[str]],
        typer.Option(help="Script paths to profile"),
    ] = None,
    output: Annotated[
        str,
        typer.Option(help="Path for combined JSON output"),
    ] = DEFAULT_OUTPUT,
) -> None:
    """Run Scalene on the given scripts and merge results into a single JSON file."""
    script_paths = [Path(s) for s in (scripts or DEFAULT_SCRIPTS)]

    for p in script_paths:
        if not p.exists():
            typer.echo(f"Error: script not found: {p}", err=True)
            raise typer.Exit(code=1)

    combined: dict[str, object] = {}

    for script in script_paths:
        typer.echo(f"Profiling {script} ...")
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
            tmp_path = tmp.name

        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "scalene",
                "run",
                "--cli",
                "--json",
                "--outfile",
                tmp_path,
                str(script),
            ],
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            typer.echo(f"Scalene failed for {script}:\n{result.stderr}", err=True)
            raise typer.Exit(code=1)

        tmp_file = Path(tmp_path)
        try:
            data = json.loads(tmp_file.read_text())
        except (json.JSONDecodeError, FileNotFoundError) as exc:
            typer.echo(f"Failed to read Scalene output for {script}: {exc}", err=True)
            raise typer.Exit(code=1)
        finally:
            tmp_file.unlink(missing_ok=True)

        combined[str(script)] = data
        typer.echo(f"  done.")

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(combined, indent=2))

    typer.echo(f"\nResults written to {output_path}")
    typer.echo(f"Scripts profiled: {len(combined)}")
    for name in combined:
        typer.echo(f"  - {name}")


if __name__ == "__main__":
    app()
