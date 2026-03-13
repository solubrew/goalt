# GoaLT - Greatest of All Linear Time

GoaLT is a goal defining library using rules and measurements to define and measure goals.

## Features

- Define goals with target values and units
- Track measurements over time
- Calculate progress automatically
- Status tracking (draft, active, achieved, failed, abandoned)
- Integration with Metrologic for statistics
- Integration with Owl for ML aggregation
- Integration with MindOT for decision making

## Installation

```bash
pip install goalt
```

## Quick Start

```python
from goalt import Goal, GoalDefinition, Measurement, GoalStatus

# Define a goal
definition = GoalDefinition(
    name="Run Marathon",
    description="Complete a marathon in under 4 hours",
    target_value=42.195,
    unit="km"
)

# Create goal instance
goal = Goal(definition=definition)
goal.activate()

# Add measurements
goal.definition.add_measurement(Measurement(name="distance", value=5.0, unit="km"))
goal.definition.add_measurement(Measurement(name="distance", value=10.0, unit="km"))

# Check progress
print(f"Progress: {goal.progress:.1f}%")  # Progress: 23.7%
```

## CLI Usage

```bash
# Create a new goal
goalt create "Run Marathon" -d "Complete a marathon" -t 42.195 -u "km"

# Record a measurement
goalt measure "Run Marathon" -v 10.0 -u "km"

# Check status
goalt status "Run Marathon"

# List all goals
goalt list-goals
```

## Development

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run with coverage
pytest --cov=goalt tests/
```

## License

MIT License - see LICENSE file for details.
