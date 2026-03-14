#!/usr/bin/env python3
"""
Demo script showing how to use GoaLT to load YAML goals and generate reports.

Usage:
    python -m goalt.examples.run_evaluation
    
    # Or from command line:
    goalt-eval examples/goals/
"""

import logging
import sys
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from goalt.loader import load_goals_from_directory
from goalt.evaluator import generate_report, GoalEvaluator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Run evaluation on example goals."""
    
    # Path to example goals
    examples_dir = Path(__file__).parent / "goals"
    
    logger.info("=" * 60)
    logger.info("GoaLT - Goal Evaluation Demo")
    logger.info("=" * 60)
    logger.info("")
    
    # Load all goals from YAML files
    logger.info(f"Loading goals from: {examples_dir}")
    goals = load_goals_from_directory(examples_dir)
    logger.info(f"Loaded {len(goals)} goals")
    logger.info("")
    
    if not goals:
        logger.info("No goals found!")
        return
    
    # Generate report
    report = generate_report(goals)
    
    # Print summary
    logger.info("-" * 60)
    logger.info("SUMMARY")
    logger.info("-" * 60)
    logger.info(f"Total Goals: {report.summary['total_goals']}")
    logger.info(f"Passed:      {report.summary['passed']}")
    logger.info(f"Failed:      {report.summary['failed']}")
    logger.info(f"Pending:     {report.summary['pending']}")
    logger.info(f"Success Rate: {report.summary['success_rate']:.1f}%")
    logger.info("")
    
    # Print detailed markdown report
    logger.info("-" * 60)
    logger.info("DETAILED REPORT (Markdown)")
    logger.info("-" * 60)
    logger.info("")
    logger.info(report.to_markdown())
    
    # Also save JSON report
    json_path = examples_dir.parent / "reports" / "evaluation_report.json"
    json_path.parent.mkdir(exist_ok=True)
    with open(json_path, 'w') as f:
        f.write(report.to_json())
    logger.info(f"\nJSON report saved to: {json_path}")
    
    # Save markdown report
    md_path = examples_dir.parent / "reports" / "evaluation_report.md"
    with open(md_path, 'w') as f:
        f.write(report.to_markdown())
    logger.info(f"Markdown report saved to: {md_path}")


if __name__ == "__main__":
    main()
