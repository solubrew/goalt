"""
CLI entry point for GoaLT.
"""

import click
import logging
from datetime import datetime
from pathlib import Path

from goalt.rubric import Rubric
from goalt.rubric.manager import RubricManager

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
@click.argument("path", type=click.Path(exists=True), required=False)
@click.option("--save", "-s", is_flag=True, help="Save to user rubrics directory")
@click.option("--name", "-n", default="", help="Name for saved rubric")
def load(path, save, name):
    """Load a rubric from a YAML file."""
    from pathlib import Path
    from goalt.rubric.manager import RubricManager

    if not path:
        path = click.prompt("Path to rubric YAML file", type=click.Path(exists=True))

    manager = RubricManager()

    try:
        rubric = manager.load(Path(path))
        click.secho(f"✓ Loaded rubric: {rubric.name}", fg="green")

        if save:
            save_path = None
            if name:
                save_path = manager.rubrics_dir / f"{name}.yaml"
            path = manager.save(rubric, save_path)
            click.secho(f"✓ Saved to: {path}", fg="green")

        # Show summary
        click.echo(f"\nRubric Summary:")
        click.echo(f"  Name: {rubric.name}")
        click.echo(f"  Version: {rubric.version}")
        click.echo(f"  Categories: {len(rubric.categories)}")
        for cat in rubric.categories:
            click.echo(f"    - {cat.name} (weight: {cat.weight})")
            for sub in cat.subcategories:
                click.echo(f"      - {sub.name} ({len(sub.criteria)} criteria)")

        total = rubric.total_points()
        click.echo(f"  Total points: {total}")

    except FileNotFoundError as e:
        click.secho(f"✗ Error: {e}", fg="red", err=True)
        raise click.Abort()
    except ValueError as e:
        click.secho(f"✗ Validation error: {e}", fg="red", err=True)
        raise click.Abort()
    except Exception as e:
        click.secho(f"✗ Error loading rubric: {e}", fg="red", err=True)
        raise click.Abort()


@rubric.command("list")
@click.option(
    "--all", "-a", "show_all", is_flag=True, help="Show all rubrics including installed"
)
@click.option("--user", "user_only", is_flag=True, help="Show only user rubrics")
@click.option(
    "--installed", "installed_only", is_flag=True, help="Show only installed rubrics"
)
def list_rubrics(show_all, user_only, installed_only):
    """List available rubrics."""
    from goalt.rubric.manager import RubricManager

    manager = RubricManager()

    if user_only or installed_only:
        # Show specific list
        if user_only:
            rubrics = manager.list_user_rubrics()
            if rubrics:
                click.echo("User rubrics:")
                for p in rubrics:
                    click.echo(f"  - {p.stem}")
            else:
                click.echo("No user rubrics found.")
                click.echo(f"  Rubrics directory: {manager.rubrics_dir}")
        if installed_only:
            rubrics = manager.list_installed_rubrics()
            if rubrics:
                click.echo("Installed rubrics:")
                for name in rubrics:
                    click.echo(f"  - {name}")
            else:
                click.echo("No installed rubrics found.")
    else:
        # Show both by default (or all if requested)
        all_rubrics = manager.list_all_rubrics()

        click.echo("User rubrics:")
        if all_rubrics["user"]:
            for p in all_rubrics["user"]:
                click.echo(f"  - {p}")
        else:
            click.echo("  (none)")

        click.echo("\nInstalled rubrics:")
        if all_rubrics["installed"]:
            for name in all_rubrics["installed"]:
                click.echo(f"  - {name}")
        else:
            click.echo("  (none)")

        if not all_rubrics["user"] and not all_rubrics["installed"]:
            click.echo("\nNo rubrics found.")
            click.echo(f"  User rubrics directory: {manager.rubrics_dir}")


@rubric.command()
@click.option("--output", "-o", type=click.Path(), help="Output file path")
def template(output):
    """Generate a rubric template YAML file."""
    from pathlib import Path
    from goalt.rubric import Rubric

    template_content = Rubric.template()

    if output:
        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(template_content)
        click.secho(f"✓ Template saved to: {output}", fg="green")
    else:
        click.echo(template_content)


@rubric.command()
@click.argument("file", type=click.Path(exists=True))
def validate(file):
    """Validate a rubric YAML file."""
    from pathlib import Path
    from goalt.rubric.manager import RubricManager

    manager = RubricManager()
    is_valid, errors = manager.validate_yaml(Path(file))

    if is_valid:
        click.secho("✓ Rubric is valid", fg="green")
    else:
        click.secho("✗ Rubric has errors:", fg="red", err=True)
        for error in errors:
            click.echo(f"  - {error}", err=True)
        raise click.Abort()


@rubric.command()
@click.argument("rubric_name")
@click.option("--goal", help="Goal ID to score")
@click.option("--antigoal", help="Antigoal ID to score")
@click.option("--interactive", "-i", is_flag=True, help="Interactive scoring mode")
def score(rubric_name, goal, antigoal, interactive):
    """Score a goal or antigoal against a rubric.

    Currently supports creating an interactive scoring session.
    Full goal/antigoal integration coming soon.
    """
    from goalt.rubric.manager import RubricManager

    manager = RubricManager()

    # Try to load the rubric
    rubric = manager.get_user_rubric(rubric_name)
    if not rubric:
        click.secho(f"✗ Rubric not found: {rubric_name}", fg="red", err=True)
        click.echo(f"\nAvailable rubrics:", err=True)
        for name in manager.list_all_rubrics()["user"]:
            click.echo(f"  - {name}", err=True)
        raise click.Abort()

    if interactive:
        # Interactive scoring
        from goalt.rubric.interactive import InteractiveScorer

        scorer = InteractiveScorer(rubric)
        result = scorer.run()

        click.echo("\n" + "=" * 50)
        click.secho("SCORE SUMMARY", fg="cyan", bold=True)
        click.echo("=" * 50)

        summary = result.summary()
        click.echo(f"Rubric: {summary['rubric']}")
        click.echo(f"Weighted Score: {summary['weighted_score']}%")
        click.echo(f"Total Points: {summary['total_points']}/{summary['max_points']}")

        click.echo("\nBy Category:")
        for cat in summary["categories"]:
            click.echo(
                f"  {cat['name']}: {cat['points']}/{cat['max']} (weighted: {cat['weighted']}%)"
            )

        if summary["notes"]:
            click.echo(f"\nNotes: {summary['notes']}")

    else:
        # Show rubric info
        click.echo(f"Rubric: {rubric.name}")
        click.echo(f"Version: {rubric.version}")
        click.echo(f"Total possible points: {rubric.total_points()}")

        if not goal and not antigoal:
            click.echo(
                "\nUse --interactive to start a scoring session, or provide --goal/--antigoal ID."
            )


@rubric.command()
@click.argument("name")
@click.option("--force", "-f", is_flag=True, help="Skip confirmation")
def delete(name, force):
    """Delete a user rubric."""
    from pathlib import Path
    from goalt.rubric.manager import RubricManager

    manager = RubricManager()

    # Check if rubric exists
    path = manager.rubrics_dir / f"{name}.yaml"
    if not path.exists():
        click.secho(f"✗ Rubric not found: {name}", fg="red", err=True)
        raise click.Abort()

    # Confirm unless force
    if not force:
        if not click.confirm(f"Delete rubric '{name}'?"):
            raise click.Abort()

    path.unlink()
    click.secho(f"✓ Deleted: {name}", fg="green")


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
