"""CLI for rubric management."""

import sys
from pathlib import Path
from typing import Optional

import typer

from goalt.rubric import Rubric
from goalt.rubric.manager import RubricManager


app = typer.Typer(
    name="rubric",
    help="Manage and evaluate rubrics for goals and antigoals.",
    no_args_is_help=True,
)


def _get_manager() -> RubricManager:
    """Get the rubric manager instance."""
    return RubricManager()


@app.command()
def load(
    file: Path = typer.Argument(..., help="Path to the rubric YAML file"),
    save: bool = typer.Option(False, "--save", "-s", help="Save to user rubrics directory"),
    name: Optional[str] = typer.Option(None, "--name", "-n", help="Name for saved rubric"),
) -> None:
    """Load and validate a rubric from a YAML file."""
    manager = _get_manager()

    try:
        rubric = manager.load(file)
        typer.secho(f"✓ Loaded rubric: {rubric.name}", fg=typer.colors.GREEN)

        if save:
            save_path = None
            if name:
                save_path = manager.rubrics_dir / f"{name}.yaml"
            path = manager.save(rubric, save_path)
            typer.secho(f"✓ Saved to: {path}", fg=typer.colors.GREEN)

        # Show summary
        typer.echo(f"\nRubric Summary:")
        typer.echo(f"  Name: {rubric.name}")
        typer.echo(f"  Version: {rubric.version}")
        typer.echo(f"  Categories: {len(rubric.categories)}")
        for cat in rubric.categories:
            typer.echo(f"    - {cat.name} (weight: {cat.weight})")
            for sub in cat.subcategories:
                typer.echo(f"      - {sub.name} ({len(sub.criteria)} criteria)")

        total = rubric.total_points()
        typer.echo(f"  Total points: {total}")

    except FileNotFoundError as e:
        typer.secho(f"✗ Error: {e}", fg=typer.colors.RED)
        raise typer.Exit(1)
    except ValueError as e:
        typer.secho(f"✗ Validation error: {e}", fg=typer.colors.RED)
        raise typer.Exit(1)
    except Exception as e:
        typer.secho(f"✗ Error loading rubric: {e}", fg=typer.colors.RED)
        raise typer.Exit(1)


@app.command()
def list(
    all: bool = typer.Option(False, "--all", "-a", help="Show all rubrics including installed"),
    user_only: bool = typer.Option(False, "--user", help="Show only user rubrics"),
    installed_only: bool = typer.Option(False, "--installed", help="Show only installed rubrics"),
) -> None:
    """List available rubrics."""
    manager = _get_manager()

    if user_only or installed_only:
        # Show specific list
        if user_only:
            rubrics = manager.list_user_rubrics()
            if rubrics:
                typer.echo("User rubrics:")
                for p in rubrics:
                    typer.echo(f"  - {p.stem}")
            else:
                typer.echo("No user rubrics found.")
                typer.echo(f"  Rubrics directory: {manager.rubrics_dir}")
        if installed_only:
            rubrics = manager.list_installed_rubrics()
            if rubrics:
                typer.echo("Installed rubrics:")
                for name in rubrics:
                    typer.echo(f"  - {name}")
            else:
                typer.echo("No installed rubrics found.")
    else:
        # Show both by default (or all if requested)
        all_rubrics = manager.list_all_rubrics()

        typer.echo("User rubrics:")
        if all_rubrics["user"]:
            for p in all_rubrics["user"]:
                typer.echo(f"  - {p}")
        else:
            typer.echo("  (none)")

        typer.echo("\nInstalled rubrics:")
        if all_rubrics["installed"]:
            for name in all_rubrics["installed"]:
                typer.echo(f"  - {name}")
        else:
            typer.echo("  (none)")

        if not all_rubrics["user"] and not all_rubrics["installed"]:
            typer.echo("\nNo rubrics found.")
            typer.echo(f"  User rubrics directory: {manager.rubrics_dir}")


@app.command()
def template(
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output file path"),
) -> None:
    """Generate a rubric template YAML file."""
    template_content = Rubric.template()

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(template_content)
        typer.secho(f"✓ Template saved to: {output}", fg=typer.colors.GREEN)
    else:
        typer.echo(template_content)


@app.command()
def validate(
    file: Path = typer.Argument(..., help="Path to the rubric YAML file to validate"),
) -> None:
    """Validate a rubric YAML file."""
    manager = _get_manager()
    is_valid, errors = manager.validate_yaml(file)

    if is_valid:
        typer.secho("✓ Rubric is valid", fg=typer.colors.GREEN)
    else:
        typer.secho("✗ Rubric has errors:", fg=typer.colors.RED)
        for error in errors:
            typer.echo(f"  - {error}")
        raise typer.Exit(1)


@app.command()
def score(
    rubric_name: str = typer.Argument(..., help="Name of the rubric to use"),
    goal_id: Optional[str] = typer.Option(None, "--goal", help="Goal ID to score"),
    antigoal_id: Optional[str] = typer.Option(None, "--antigoal", help="Antigoal ID to score"),
    interactive: bool = typer.Option(False, "--interactive", "-i", help="Interactive scoring mode"),
) -> None:
    """
    Score a goal or antigoal against a rubric.

    Currently supports creating an interactive scoring session.
    Full goal/antigoal integration coming soon.
    """
    manager = _get_manager()

    # Try to load the rubric
    rubric = manager.get_user_rubric(rubric_name)
    if not rubric:
        typer.secho(f"✗ Rubric not found: {rubric_name}", fg=typer.colors.RED)
        typer.echo(f"\nAvailable rubrics:")
        for name in manager.list_all_rubrics()["user"]:
            typer.echo(f"  - {name}")
        raise typer.Exit(1)

    if interactive:
        # Interactive scoring
        from goalt.rubric.interactive import InteractiveScorer

        scorer = InteractiveScorer(rubric)
        result = scorer.run()

        typer.echo("\n" + "=" * 50)
        typer.secho("SCORE SUMMARY", fg=typer.colors.BOLD)
        typer.echo("=" * 50)

        summary = result.summary()
        typer.echo(f"Rubric: {summary['rubric']}")
        typer.echo(f"Weighted Score: {summary['weighted_score']}%")
        typer.echo(f"Total Points: {summary['total_points']}/{summary['max_points']}")

        typer.echo("\nBy Category:")
        for cat in summary["categories"]:
            typer.echo(f"  {cat['name']}: {cat['points']}/{cat['max']} (weighted: {cat['weighted']}%)")

        if summary["notes"]:
            typer.echo(f"\nNotes: {summary['notes']}")

    else:
        # Show rubric info
        typer.echo(f"Rubric: {rubric.name}")
        typer.echo(f"Version: {rubric.version}")
        typer.echo(f"Total possible points: {rubric.total_points()}")

        if not goal_id and not antigoal_id:
            typer.echo("\nUse --interactive to start a scoring session, or provide --goal/--antigoal ID.")


@app.command()
def delete(
    name: str = typer.Argument(..., help="Name of the rubric to delete"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation"),
) -> None:
    """Delete a user rubric."""
    manager = _get_manager()

    # Check if rubric exists
    path = manager.rubrics_dir / f"{name}.yaml"
    if not path.exists():
        typer.secho(f"✗ Rubric not found: {name}", fg=typer.colors.RED)
        raise typer.Exit(1)

    # Confirm unless force
    if not force:
        typer.confirm(f"Delete rubric '{name}'?", abort=True)

    path.unlink()
    typer.secho(f"✓ Deleted: {name}", fg=typer.colors.GREEN)


if __name__ == "__main__":
    app()
