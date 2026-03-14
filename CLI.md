# GoaLT CLI Reference

## Installation

```bash
pip install goalt
```

## Usage

```bash
# Create a new goal
goalt create "Run Marathon" -d "Complete a marathon" -t 42.195 -u "km"

# Record measurements
goalt measure "Run Marathon" -v 10.0 -u "km"

# Check status
goalt status "Run Marathon"

# List all goals
goalt list-goals
```

## Examples

### Creating a Weight Loss Goal

```bash
goalt create "Lose Weight" -d "Lose 20 pounds" -t 20 -u "lbs"
goalt measure "Lose Weight" -v 5 -u "lbs"
goalt status "Lose Weight"
```

### Creating a Savings Goal

```bash
goalt create "Emergency Fund" -d "Build $10k emergency fund" -t 10000 -u "USD"
goalt measure "Emergency Fund" -v 2500 -u "USD"
goalt list-goals
```

### Creating a Reading Goal

```bash
goalt create "Read Books" -d "Read 12 books this year" -t 12 -u "books"
goalt measure "Read Books" -v 3 -u "books"
goalt status "Read Books"
```

## Commands

### goalt create

Create a new goal definition.

```bash
goalt create "Run Marathon" -d "Complete a marathon in under 4 hours" -t 42.195 -u "km"
```

**Arguments:**
- `name` (positional): Goal name

**Options:**
- `-d, --description TEXT`: Goal description
- `-t, --target FLOAT`: Target value (required)
- `-u, --unit TEXT`: Measurement unit

---

### goalt measure

Record a measurement for a goal.

```bash
goalt measure "Run Marathon" -v 10.0 -u "km"
```

**Arguments:**
- `goal_name` (positional): Name of the goal

**Options:**
- `-v, --value FLOAT`: Measurement value (required)
- `-u, --unit TEXT`: Measurement unit

---

### goalt status

Show status of a specific goal.

```bash
goalt status "Run Marathon"
```

**Arguments:**
- `goal_name` (positional): Name of the goal

---

### goalt list-goals

List all goals.

```bash
goalt list-goals
```

---

## Python API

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

# Check progress
print(f"Progress: {goal.progress:.1f}%")
```
