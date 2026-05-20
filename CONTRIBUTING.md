# Contributing to adr-tracker

Thank you for taking the time to contribute. This document describes how to get set up,
the conventions we follow, and the process for submitting changes.

---

## Getting Started

1. Fork the repository and clone your fork:
   ```bash
   git clone https://github.com/<your-username>/adr-tracker.git
   cd adr-tracker
   ```

2. Create a virtual environment and install development dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -e ".[dev]"
   ```

3. Verify the setup by running the CLI:
   ```bash
   adr --help
   ```

---

## Project Structure

```
adr/cli.py         - All Click commands. New commands go here.
templates/         - Jinja2 templates for ADR generation and HTML export.
docs/adr/          - Sample ADRs. These are the showcase content.
```

The codebase is intentionally small. The CLI is a single file. Keep it that way unless
there is a strong reason to split it.

---

## Conventions

- **No em dashes** in any file, comment, or docstring. Use a regular hyphen (-) instead.
- **Type hints** on all function signatures.
- **Docstrings** on all public functions and classes.
- **Click help text** should be accurate and example-driven.
- Format code with `black` before committing.
- All new commands should follow the pattern of reading `--dir` to override the ADR directory.

---

## Submitting Changes

1. Create a branch for your change:
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. Make your changes and write tests if applicable.

3. Run the formatter:
   ```bash
   black adr/
   ```

4. Open a pull request against `main`. Include:
   - A clear description of what changed and why.
   - Any relevant context that would help a reviewer understand the decision.
   - If you are adding a command, update the README usage table and command reference.

---

## Reporting Issues

Open an issue on GitHub. Include:

- The command you ran.
- The full error output.
- Your Python version (`python --version`) and OS.

---

## Philosophy

`adr-tracker` is a tool for practitioners who think carefully about architecture. The
sample ADRs should reflect that standard. If you are contributing new sample ADRs,
write them as if you were the senior engineer who made the actual decision - with
real context, real alternatives, and honest consequences.
