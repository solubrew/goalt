# GoaLT Coding Standards

This project follows the global CODING_STANDARDS.md defined in the workspace memory.

## Key Points

- **Environment**: Use `tuh` for development (`source ~/ENVs/tuh/bin/activate`)
- **Import Strategy**: Only optional packages in try/except blocks
- **Internal Projects**: Use Metrologic, Owl, and MindOT as available dependencies
- **CLI**: Use Click framework (not bash scripts)
- **Testing**: pytest with asyncio support

## Project-Specific Guidelines

### GoaLT Specifics
- Goal classes in `goalt/core.py`
- CLI commands in `goalt/cli.py`
- Internal project integration via direct import (not as package dependencies)

---

*Inherits from: `/home/solubrew/.orin/workspace/projects/titan/CODING_STANDARDS.md`*
