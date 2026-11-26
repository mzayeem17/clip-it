# Contributing to KlipForge

We welcome contributions from engineers, creators, and designers!

## How to Contribute
1. Fork the repository and create a feature branch (`feature/your-feature-name`).
2. Adhere to Python PEP 8 style conventions and strict typing (`mypy`).
3. Write automated unit and integration tests for every new feature.
4. Ensure no external telemetry, mandatory paid APIs, or proprietary lock-ins are added.
5. Submit a Pull Request with a clear description and reproduction/test evidence.

## Local Development Setup
```bash
git clone https://github.com/your-org/KlipForge.git
cd KlipForge
uv venv
source .venv/bin/activate
uv pip install -e .
python -m unittest discover tests
```
