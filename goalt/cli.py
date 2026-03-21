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


# === Rubric Module Commands ===
@main.group()
def rubric():
    """Rubric module commands."""
    pass


@rubric.command()
def load():
    """Load a rubric from a YAML file."""
    from goalt.rubric_cli import load
    from click import Path as ClickPath
    import click
    path = click.prompt("Path to rubric YAML file", type=ClickPath(exists=True))
    load.callback(path=click.Path(path), save=False)


@rubric.command()
def list():
    """List available rubrics."""
    from goalt.rubric.manager import RubricManager
    manager = RubricManager()
    all_rubrics = manager.list_all_rubrics()
    click.echo("User rubrics:")
    for name in all_rubrics["user"]:
        click.echo(f"  - {name}")
    click.echo("Installed rubrics:")
    for name in all_rubrics["installed"]:
        click.echo(f"  - {name}")


@rubric.command()
def template():
    """Generate a rubric template."""
    from goalt.rubric.models import Rubric
    click.echo(Rubric.template())


@rubric.command()
@click.argument("file", type=click.Path(exists=True))
def validate(file):
    """Validate a rubric YAML file."""
    from goalt.rubric.manager import RubricManager
    manager = RubricManager()
    is_valid, errors = manager.validate_yaml(file)
    if is_valid:
        click.secho("✓ Rubric is valid", fg="green")
    else:
        click.secho("✗ Rubric has errors:", fg="red")
        for error in errors:
            click.echo(f"  - {error}")


@rubric.command()
@click.argument("rubric_name")
@click.option("--interactive", "-i", is_flag=True, help="Interactive scoring mode")
def score(rubric_name, interactive):
    """Score against a rubric."""
    from goalt.rubric_cli import score
    score.callback(rubric_name=rubric_name, goal_id=None, antigoal_id=None, interactive=interactive)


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


# === Loader Module Commands ===
@main.group()
def loader():
    """Loader module commands."""
    pass


@loader.command()
@click.argument("path", type=click.Path(exists=True))
def load(path: str):
    """Load goals from a YAML file or directory."""
    from goalt.loader import load_goal_from_yaml, load_goals_from_directory
    from pathlib import Path
    
    p = Path(path)
    if p.is_dir():
        goals = load_goals_from_directory(p)
        click.echo(f"Loaded {len(goals)} goals from {path}")
    else:
        goal = load_goal_from_yaml(p)
        click.echo(f"Loaded goal: {goal.definition.name}")


# === Sources Module Commands ===
@main.group()
def sources():
    """Sources module commands."""
    pass


@sources.command()
def list():
    """List available data sources."""
    from goalt.sources import MEASUREMENT_SOURCES
    click.echo("Available sources:")
    for src in MEASUREMENT_SOURCES.keys():
        click.echo(f"  - {src}")


@sources.command()
@click.argument("source_type")
def info(source_type: str):
    """Show information about a data source."""
    from goalt.sources import MEASUREMENT_SOURCES
    
    if source_type in MEASUREMENT_SOURCES:
        click.echo(f"Source: {source_type}")
        if source_type == "axn":
            click.echo("  - Reads AXN task files from workspace")
            click.echo("  - Metrics: completion_rate, completed_count, total_count")
    else:
        click.echo(f"Unknown source: {source_type}")


# === Evaluator Module Commands ===
@main.group()
def evaluator():
    """Evaluator module commands."""
    pass


@evaluator.command()
@click.argument("goal_path", type=click.Path(exists=True))
def eval(goal_path: str):
    """Evaluate a goal and generate a report."""
    from goalt.loader import load_goal_from_yaml
    from goalt.evaluator import generate_report
    
    goal = load_goal_from_yaml(goal_path)
    report = generate_report([goal])
    
    click.echo(report.to_markdown())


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
