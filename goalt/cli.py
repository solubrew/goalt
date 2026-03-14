"""
CLI entry point for GoaLT.
"""

import click
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


@click.group()
@click.version_option(version="0.1.0")
def main():
    """GoaLT - Greatest of All Linear Time
    
    A goal defining library using rules and measurements to define and measure goals.
    """
    pass


# === CLI Module Commands ===
@main.group()
def cli():
    """CLI module commands."""
    pass


@cli.command()
def info():
    """Show CLI information."""
    click.echo("GoaLT CLI v0.1.0")


# === Core Module Commands ===
@main.group()
def core():
    """Core module commands."""
    pass


@core.command()
def info():
    """Show core module information."""
    from goalt import __version__
    click.echo(f"GoaLT Core v{__version__}")


# === Planners Module Commands ===
@main.group()
def planners():
    """Planners module commands."""
    pass


@planners.command()
def list():
    """List available planners."""
    from goalt.planners import __all__ as planners_list
    click.echo("Available planners:")
    for p in planners_list:
        click.echo(f"  - {p}")


# === Planning Module Commands ===
@main.group()
def planning():
    """Planning module commands."""
    pass


@planning.command()
def info():
    """Show planning module information."""
    click.echo("GoaLT Planning Module")
    click.echo("  - GOAP (Goal-Oriented Action Planning)")
    click.echo("  - HTN (Hierarchical Task Network)")


# === Original Goal Commands ===
@main.command("create")
@click.argument("name")
@click.option("--description", "-d", default="", help="Goal description")
@click.option("--target", "-t", type=float, required=True, help="Target value")
@click.option("--unit", "-u", default="", help="Measurement unit")
def create(name: str, description: str, target: float, unit: str):
    """Create a new goal."""
    click.echo(f"Creating goal: {name}")
    click.echo(f"  Description: {description}")
    click.echo(f"  Target: {target} {unit}")
    click.echo(f"  Created: {datetime.now().isoformat()}")


@main.command("measure")
@click.argument("goal_name")
@click.option("--value", "-v", type=float, required=True, help="Measurement value")
@click.option("--unit", "-u", default="", help="Measurement unit")
def measure(goal_name: str, value: float, unit: str):
    """Record a measurement for a goal."""
    click.echo(f"Recording measurement for: {goal_name}")
    click.echo(f"  Value: {value} {unit}")
    click.echo(f"  Time: {datetime.now().isoformat()}")


@main.command("status")
@click.argument("goal_name")
def status(goal_name: str):
    """Show status of a goal."""
    click.echo(f"Goal: {goal_name}")
    click.echo(f"  Status: DRAFT")
    click.echo(f"  Progress: 0%")


@main.command("list-goals")
def list_goals():
    """List all goals."""
    click.echo("No goals found. Create one with 'goalt create'.")


if __name__ == "__main__":
    main()
