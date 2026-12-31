"""The `mb` command line."""

import subprocess
import sys
from typing import Annotated

import typer

from mbtools import REPO, fixtures, servers, spec
from mbtools import codegen as generator

app = typer.Typer(help="Morning Brief development tools.", no_args_is_help=True)
spec_app = typer.Typer(help="Validate spec/.", no_args_is_help=True)
app.add_typer(spec_app, name="spec")
servers_app = typer.Typer(help="Docker test servers with made-up content.", no_args_is_help=True)
app.add_typer(servers_app, name="servers")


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
    for path in fixtures.write():
        typer.echo(f"updated: {path.relative_to(REPO)}")
    typer.echo("fixtures: up to date")


@servers_app.command("up")
def servers_up() -> None:
    """Start the servers from scratch and fill them."""
    try:
        servers.up()
    except servers.ServersError as e:
        typer.echo(f"servers: {e}", err=True)
        raise typer.Exit(1) from e
    typer.echo(f"servers: ready. User {servers.USER}, password {servers.PASSWORD}")
    for name, url in (
        ("News sites", servers.SITE),
        ("FreshRSS", servers.FRESHRSS),
        ("Miniflux", servers.MINIFLUX),
        ("Readeck", servers.READECK),
        ("Wallabag", servers.WALLABAG),
        ("Karakeep", servers.KARAKEEP),
    ):
        typer.echo(f"  {name}: {url}")


@servers_app.command("check")
def servers_check() -> None:
    """Read every server through its API and compare with the made-up content."""
    problems = servers.check()
    for problem in problems:
        typer.echo(f"servers: {problem}", err=True)
    if problems:
        raise typer.Exit(1)
    typer.echo("servers: ok")


@servers_app.command("down")
def servers_down() -> None:
    """Stop the servers and delete everything in them."""
    try:
        servers.down()
    except servers.ServersError as e:
        typer.echo(f"servers: {e}", err=True)
        raise typer.Exit(1) from e


@app.command()
def codegen(
    check_only: Annotated[
        bool, typer.Option("--check", help="Fail if anything would change.")
    ] = False,
) -> None:
    """Generate Swift and Kotlin files from spec/ (constants and flags)."""
    try:
        paths = generator.stale() if check_only else generator.write()
    except ValueError as e:
        typer.echo(f"codegen: {e}", err=True)
        raise typer.Exit(1) from e
    for path in paths:
        typer.echo(f"{'out of date' if check_only else 'updated'}: {path}", err=check_only)
    if check_only and paths:
        typer.echo("codegen: run `uv run mb codegen` in tools/ and commit the result", err=True)
        raise typer.Exit(1)
    typer.echo("codegen: up to date")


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
