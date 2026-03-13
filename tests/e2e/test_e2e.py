"""
End-to-end tests for goalt CLI workflows.
"""

import pytest
from click.testing import CliRunner
from goalt.cli import main

class TestGoalE2E:
    """End-to-end CLI tests."""

    def setup_method(self):
        """Set up CLI runner."""
        self.runner = CliRunner()

    def test_cli_help(self):
        """Test CLI help output."""
        result = self.runner.invoke(main, ['--help'])
        assert result.exit_code == 0
        assert 'GoaLT' in result.output

    def test_create_goal_command(self):
        """Test goal creation via CLI."""
        result = self.runner.invoke(main, [
            'create', 'Test Goal',
            '--description', 'Test description',
            '--target', '100',
            '--unit', 'km'
        ])
        assert result.exit_code == 0
        assert 'Test Goal' in result.output

    def test_measure_command(self):
        """Test measurement recording via CLI."""
        result = self.runner.invoke(main, [
            'measure', 'Test Goal',
            '--value', '50',
            '--unit', 'km'
        ])
        assert result.exit_code == 0
        assert 'Test Goal' in result.output

    def test_status_command(self):
        """Test status check via CLI."""
        result = self.runner.invoke(main, ['status', 'Test Goal'])
        assert result.exit_code == 0
        assert 'Test Goal' in result.output

    def test_list_goals_command(self):
        """Test listing goals."""
        result = self.runner.invoke(main, ['list-goals'])
        assert result.exit_code == 0

    @pytest.mark.skip(reason="Full persistence not implemented")
    def test_full_goal_workflow(self):
        """Test complete goal workflow end-to-end."""
        # Create -> Measure -> Check Status -> Achieve
        pass
