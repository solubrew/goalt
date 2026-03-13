# GoaLT - Planning Extensions

This document describes the planning capabilities added to GoaLT.

## Planning Approaches

### 1. HTN Planning (PyHop-style)
- **Hierarchical Task Networks**: Decompose high-level tasks into subtasks
- **Methods**: Preconditions + task network for task decomposition
- **Operators**: Low-level actions with preconditions/effects

### 2. PDDL Planning
- **Planning Domain Definition Language**: Formal planning standard
- **Domain Files**: Define predicates, actions, types
- **Problem Files**: Define objects, initial state, goal state
- **Plan Validation**: Verify plans achieve goals

### 3. GOAP (Goal-Oriented Action Planning)
- **Goal State**: Key-value pairs representing desired world state
- **Action Effects**: Changes to world state
- **A* Search**: Find cheapest path from current to goal state
- **Plan Execution**: Run and monitor plan execution

## Architecture

```
goalt/
├── core.py          # Goal definitions (existing)
├── cli.py           # CLI entry point (existing)
├── planning/
│   ├── __init__.py
│   ├── htn.py       # HTN planning (PyHop-style)
│   ├── pddl.py      # PDDL domain/problem parsing
│   ├── goap.py      # Goal-Oriented Action Planning
│   ├── domain.py    # Base domain definitions
│   └── executor.py  # Plan execution
└── planners/
    ├── __init__.py
    ├── pyhop_planner.py
    ├── pddl_planner.py
    └── goap_planner.py
```
