"""The `mb` command line."""

import subprocess
import sys
from typing import Annotated

import typer

from mbtools import REPO, fixtures, spec

app = typer.Typer(help="Morning Brief development tools.", no_args_is_help=True)
spec_app = typer.Typer(help="Validate spec/.", no_args_is_help=True)
app.add_typer(spec_app, name="spec")


@spec_app.command("check")
def spec_check() -> None:
    """Validate spec/: YAML, the feature registry, generated test cases."""
    errors = spec.check()
    for e in errors:
        typer.echo(f"spec: {e}", err=True)
    if errors:
        raise typer.Exit(1)
    typer.echo("spec: ok")


@app.command("fixtures")
def write_fixtures() -> None:
    """Regenerate the generated test cases in spec/fixtures."""
    path = fixtures.write_rng()
    typer.echo(f"wrote {path.relative_to(REPO)}")


@app.command()
def codegen(
    check_only: Annotated[
        bool, typer.Option("--check", help="Fail if anything would change.")
    ] = False,
) -> None:
    """Generate Swift and Kotlin files from spec/ (constants, flags, strings)."""
    # Generators arrive in milestone 1; until then there is nothing to generate.
    typer.echo("codegen: nothing to generate yet")


@app.command()
def check() -> None:
    """Everything CI runs for tools/ and spec/: lint, format, types, tests, spec."""
    steps = [
        ["ruff", "check", "."],
        ["ruff", "format", "--check", "."],
        ["pyright"],
        ["pytest", "-q"],
        ["mb", "spec", "check"],
        ["mb", "codegen", "--check"],
    ]
    failed: list[str] = []
    for cmd in steps:
        typer.echo(f"$ {' '.join(cmd)}")
        if subprocess.run(cmd, check=False).returncode != 0:
            failed.append(cmd[0] if cmd[0] != "mb" else " ".join(cmd[:2]))
    if failed:
        typer.echo(f"failed: {', '.join(failed)}", err=True)
        sys.exit(1)
    typer.echo("all checks passed")
