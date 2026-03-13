# GoaLT Skill

## Description

GoaLT (Greatest of All Linear Time) is a goal defining library that uses rules and measurements to define and track goals with progress calculation.

## Capabilities

- Define goals with target values and units
- Track measurements over time
- Calculate progress automatically
- Status tracking (draft, active, achieved, failed, abandoned)
- CLI for goal management

## Usage

### Python API

```python
from goalt import Goal, GoalDefinition, Measurement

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
definition.add_measurement(Measurement(name="distance", value=5.0, unit="km"))

# Check progress
print(f"Progress: {goal.progress:.1f}%")
```

### CLI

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

## Dependencies

- Python 3.12+
- Click (CLI framework)
- Metrologic (optional, for statistics)
- Owl (optional, for ML)
- MindOT (optional, for decisions)

## Environment

Use `tuh` environment for development:
```bash
source ~/ENVs/tuh/bin/activate
```
