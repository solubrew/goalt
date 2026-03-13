# GoaLT Changelog

All notable changes to this project will be documented in this file.

## [0.1.0] - 2026-03-13

### Added
- Initial project structure from GitVein
- Core classes: Goal, GoalDefinition, Measurement, GoalStatus
- Basic CLI commands: create, measure, status, list-goals
- Unit tests for core functionality
- README.md with quick start guide
- CODING_STANDARDS.md (inherits from titan)
- pyproject.toml with Click CLI entry point
- pytest configuration with asyncio support

### Planned
- Metrologic integration for statistics
- Owl integration for ML aggregation
- MindOT integration for decision making
- Persistent goal storage
- Full CLI functionality with data backend

## [0.2.0] - 2026-03-13

### Added
- Full planning module with HTN, PDDL, and GOAP support
- **HTN Planning**: Hierarchical Task Network planner (SHOP/PyHOP-style)
- **PDDL Support**: Planning Domain Definition Language parsing and generation
- **GOAP Planning**: Goal-Oriented Action Planning
- Core planning classes: Domain, Action, Task, Method, Precondition, Effect
- Plan execution and validation
- State management: WorldState, StateDelta
- Executor with execution results tracking
- Example robot navigation domain
- PDDL file generation (domain.pddl, problem.pddl)

---

*Format based on Keep a Changelog*
