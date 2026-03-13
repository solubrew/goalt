"""
CLI entry point for GoaLT.
"""

import click
from datetime import datetime


@click.group()
@click.version_option(version="0.1.0")
def main():
    """GoaLT - Greatest of All Linear Time
    
    A goal defining library using rules and measurements to define and measure goals.
    """
    pass


@main.command()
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


@main.command()
@click.argument("goal_name")
@click.option("--value", "-v", type=float, required=True, help="Measurement value")
@click.option("--unit", "-u", default="", help="Measurement unit")
def measure(goal_name: str, value: float, unit: str):
    """Record a measurement for a goal."""
    click.echo(f"Recording measurement for: {goal_name}")
    click.echo(f"  Value: {value} {unit}")
    click.echo(f"  Time: {datetime.now().isoformat()}")


@main.command()
@click.argument("goal_name")
def status(goal_name: str):
    """Show status of a goal."""
    click.echo(f"Goal: {goal_name}")
    click.echo(f"  Status: DRAFT")
    click.echo(f"  Progress: 0%")


@main.command()
def list_goals():
    """List all goals."""
    click.echo("No goals found. Create one with 'goalt create'.")


if __name__ == "__main__":
    main()
