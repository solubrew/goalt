# GoaLT Example Goals - AXN Task Completion

This directory contains example goal YAML files that measure AXN task completion.

## Files

- `axn_success.yaml` - Example goal that PASSES (all tasks complete)
- `axn_failed.yaml` - Example goal that FAILS (tasks overdue/incomplete)

## Usage

```python
from goalt.loader import load_goal_from_yaml
from goalt.evaluation.evaluator import generate_report

# Load a goal
goal = load_goal_from_yaml('examples/goals/axn_success.yaml')

# Activate to collect initial measurements
goal.activate()

# Generate report
report = generate_report([goal])
print(report.to_markdown())
```

## Goal Configuration

The AXN source reads from: `/home/solubrew/.orin/workspace/axn/tasks`

Key configuration options:
- `base_path` - Override the default AXN tasks directory
- `filters.stream` - Filter by project name
- `filters.status` - Filter by status (complete, active, pending)
- `filters.priority` - Filter by priority (P1, P2, etc.)
- `metric` - What to measure:
  - `completion_rate` - Percentage of tasks complete (0-100)
  - `completed_count` - Number of completed tasks
  - `total_count` - Total number of tasks
  - `on_time_rate` - Percentage completed on time
