# Contributing to GoaLT

## Development Setup

```bash
# Clone the repository
git clone https://github.com/orin-ai/goalt.git
cd goalt

# Install in development mode
pip install -e ".[dev]"

# Run tests
pytest tests/ -v
```

## Code Style

- Follow PEP 8 with 100 character line length
- Use type hints where practical
- Run ruff and pylint before committing

```bash
ruff check .
pylint goalt/
```

## Testing

Run the full test suite:

```bash
pytest tests/ -v --cov=goalt
```

## Submitting Changes

1. Create a branch from `orin-ws`
2. Make your changes
3. Add tests for new functionality
4. Ensure all checks pass
5. Push and create a PR

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
