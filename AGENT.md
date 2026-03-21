# Goalt Agent Guide

## Purpose
goalt is a Hierarchical Task Network (HTN) planning system with GOAP (Goal-Oriented Action Planning) capabilities.

## Core Concepts
- **Goal**: A state to achieve
- **Antigoal**: A state to avoid
- **Domain**: Defines actions, predicates, and planning problem
- **Planner**: HTN/GOAP hybrid planner

## Key Files
- `goalt/core.py` - Main entry point
- `goalt/planning/` - HTN, GOAP, PDDL planners
- `goalt/planning/executor.py` - Action execution
- `goalt/planning/domain.py` - Domain definition

## Development
```bash
# Run tests
pytest tests/ -v

# Run linter
ruff check goalt/

# Type check
pyright goalt/
```

## Adding New Features
1. Add models to appropriate module
2. Add CLI integration in `goalt/cli.py`
3. Add tests in `tests/`
4. Update CHANGELOG.md
