"""Rubric manager for loading, saving, and managing rubrics."""

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
"""
---
<(META)>:
	docid:
	name:
	description: >
	version: 0.0.0.0.0.0
	authority: filesystem
	security: seclvl2
	<(WT)>: -32
"""
# -*- coding: utf-8 -*
# ======================================Standard Library Modules======================================================||
from os.path import abspath, dirname, join
import datetime as dt
from pathlib import Path
from typing import Optional
import importlib.resources

# ======================================3rd Party Library Modules=====================================================||

# ======================================Solutions Brewer Library Modules==============================================||
from kahndor import kahndor
from kahndor.logma import Logma
from goalt.rubrics.models import Rubric

# ====================================================================================================================||
here = join(dirname(__file__), "")  # ||
log = True
logma = Logma(__name__)

# ====================================================================================================================||
pxcfg = join(here, "_data_", ".yaml")


class RubricManager:
    """Manages rubrics loading, validation, and storage."""

    def __init__(self, rubrics_dir: Optional[Path] = None):
        """
        Initialize the rubrics manager.

        Args:
            rubrics_dir: Optional custom directory for user rubrics.
                        Defaults to ~/.goalt/rubrics/
        """
        self.rubrics_dir = rubrics_dir or self._get_default_rubrics_dir()
        self._ensure_rubrics_dir()

    def _get_default_rubrics_dir(self) -> Path:
        """Get the default rubrics directory."""
        home = Path.home()
        return home / ".goalt" / "rubrics"

    def _ensure_rubrics_dir(self) -> None:
        """Ensure the rubrics directory exists."""
        self.rubrics_dir.mkdir(parents=True, exist_ok=True)

    def load(self, path: Path | str) -> Rubric:
        """
        Load a rubrics from a YAML file.

        Args:
            path: Path to the YAML rubrics file

        Returns:
            Loaded Rubric object

        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the YAML is invalid
        """
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Rubric file not found: {path}")

        rubric = Rubric.from_yaml(path)
        errors = rubric.validate()
        if errors:
            raise ValueError(f"Invalid rubrics: {', '.join(errors)}")

        return rubric

    def save(self, rubric: Rubric, path: Optional[Path | str] = None) -> Path:
        """
        Save a rubrics to a YAML file.

        Args:
            rubric: The Rubric object to save
            path: Optional path. If None, uses rubrics_dir/<name>.yaml

        Returns:
            Path where the rubrics was saved
        """
        if path is None:
            # Create safe filename from rubrics name
            safe_name = rubric.name.lower().replace(" ", "_")
            path = self.rubrics_dir / f"{safe_name}.yaml"
        else:
            path = Path(path)

        # Ensure parent directory exists
        path.parent.mkdir(parents=True, exist_ok=True)

        rubric.to_yaml(path)
        return path

    def list_user_rubrics(self) -> list[Path]:
        """List all user-defined rubrics."""
        if not self.rubrics_dir.exists():
            return []
        return sorted(self.rubrics_dir.glob("*.yaml"))

    def list_installed_rubrics(self) -> list[str]:
        """List rubrics bundled with the package."""
        try:
            rubrics = []
            # Check templates directory
            templates_path = importlib.resources.files("goalt.rubrics.templates")
            if templates_path.is_dir():
                for f in templates_path.iterdir():
                    if f.suffix == ".yaml":
                        rubrics.append(f.stem)
            return sorted(rubrics)
        except Exception:
            return []

    def list_all_rubrics(self) -> dict[str, list[str]]:
        """List all available rubrics (both user and installed)."""
        return {
            "user": [p.stem for p in self.list_user_rubrics()],
            "installed": self.list_installed_rubrics(),
        }

    def get_user_rubric(self, name: str) -> Optional[Rubric]:
        """
        Get a user rubrics by name (without extension).

        Args:
            name: Rubric name

        Returns:
            Rubric object or None if not found
        """
        path = self.rubrics_dir / f"{name}.yaml"
        if path.exists():
            return self.load(path)
        return None

    def delete_user_rubric(self, name: str) -> bool:
        """
        Delete a user rubrics by name.

        Args:
            name: Rubric name

        Returns:
            True if deleted, False if not found
        """
        path = self.rubrics_dir / f"{name}.yaml"
        if path.exists():
            path.unlink()
            return True
        return False

    def validate_yaml(self, path: Path | str) -> tuple[bool, list[str]]:
        """
        Validate a YAML rubrics file.

        Args:
            path: Path to the YAML file

        Returns:
            Tuple of (is_valid, list of errors)
        """
        path = Path(path)
        if not path.exists():
            return False, [f"File not found: {path}"]

        try:
            rubric = Rubric.from_yaml(path)
            errors = rubric.validate()
            return len(errors) == 0, errors
        except yaml.YAMLError as e:
            return False, [f"YAML parse error: {e}"]
        except Exception as e:
            return False, [str(e)]


# ====================================================================================================================||

# @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@||
