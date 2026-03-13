# GoaLT - Developer Documentation

## Overview

GoaLT (Greatest of All Linear Time) is a goal defining library using rules and measurements to define and measure goals.

## Features

- Define goals with target values and units
- Track measurements over time
- Calculate progress automatically
- Status tracking (draft, active, achieved, failed, abandoned)
- Integration with Metrologic for statistics
- Integration with Owl for ML aggregation
- Integration with MindOT for decision making

## Architecture

### Core Modules

| Module | Purpose |
|--------|---------|
| `goalt/core.py` | Goal classes, definitions, measurements |
| `goalt/cli.py` | Click-based CLI entry point |

### Key Classes

#### GoalStatus
- `DRAFT`: Initial state
- `ACTIVE`: Goal is in progress
- `ACHIEVED`: Goal completed successfully
- `FAILED`: Goal not achieved
- `ABANDONED`: Goal abandoned

#### Measurement
Represents a single measurement with:
- `name`: Measurement identifier
- `value`: Numeric value
- `unit`: Unit of measurement
- `timestamp`: When measured
- `metadata`: Additional data

#### GoalDefinition
The template for a goal:
- `name`, `description`: Goal metadata
- `target_value`, `unit`: Target to achieve
- `rules`: Optional rules for validation
- `measurements`: List of recorded measurements

#### Goal
Active goal instance with:
- `definition`: The GoalDefinition
- `status`: Current GoalStatus
- `achieved_at`: Timestamp when achieved

## Integration Points

### Metrologic (Statistics)
Used for statistical analysis of goal progress.

### Owl (ML Aggregation)
Used for ML-based predictions and trend analysis.

### MindOT (Decision Making)
Used for complex goal-related decisions.

## Development

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run with coverage
pytest --cov=goalt tests/
```
