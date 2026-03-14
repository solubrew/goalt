#!/usr/bin/env python3
"""
Demo script showing how to use GoaLT to load YAML goals and generate reports.

Usage:
    python -m goalt.examples.run_evaluation
    
    # Or from command line:
    goalt-eval examples/goals/
"""

import sys
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from goalt.loader import load_goals_from_directory
from goalt.evaluator import generate_report, GoalEvaluator


def main():
    """Run evaluation on example goals."""
    
    # Path to example goals
    examples_dir = Path(__file__).parent / "goals"
    
    print("=" * 60)
    print("GoaLT - Goal Evaluation Demo")
    print("=" * 60)
    print()
    
    # Load all goals from YAML files
    print(f"Loading goals from: {examples_dir}")
    goals = load_goals_from_directory(examples_dir)
    print(f"Loaded {len(goals)} goals")
    print()
    
    if not goals:
        print("No goals found!")
        return
    
    # Generate report
    report = generate_report(goals)
    
    # Print summary
    print("-" * 60)
    print("SUMMARY")
    print("-" * 60)
    print(f"Total Goals: {report.summary['total_goals']}")
    print(f"Passed:      {report.summary['passed']}")
    print(f"Failed:      {report.summary['failed']}")
    print(f"Pending:     {report.summary['pending']}")
    print(f"Success Rate: {report.summary['success_rate']:.1f}%")
    print()
    
    # Print detailed markdown report
    print("-" * 60)
    print("DETAILED REPORT (Markdown)")
    print("-" * 60)
    print()
    print(report.to_markdown())
    
    # Also save JSON report
    json_path = examples_dir.parent / "reports" / "evaluation_report.json"
    json_path.parent.mkdir(exist_ok=True)
    with open(json_path, 'w') as f:
        f.write(report.to_json())
    print(f"\nJSON report saved to: {json_path}")
    
    # Save markdown report
    md_path = examples_dir.parent / "reports" / "evaluation_report.md"
    with open(md_path, 'w') as f:
        f.write(report.to_markdown())
    print(f"Markdown report saved to: {md_path}")


if __name__ == "__main__":
    main()
