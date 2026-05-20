# adr-tracker

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

A CLI tool for creating, managing, and exporting Architecture Decision Records. Built on top of
Click and Rich, it goes beyond the basic `adr-tools` shell scripts with structured metadata,
status tracking, relationship links between ADRs, and a polished HTML export.

---

## Why ADRs?

Code explains how. ADRs explain why.

Every codebase accumulates decisions: why PostgreSQL and not MongoDB, why REST and not GraphQL,
why hexagonal architecture instead of layered MVC. Without documentation, that context lives
only in the heads of the engineers who were in the room - and it leaves with them.

An Architecture Decision Record (ADR) is a short document that captures a single significant
architectural choice, the context that drove it, and the consequences (good and bad) of making it.
First described by Michael Nygard in 2011, ADRs have become an industry standard for maintaining
institutional memory in engineering teams.

ADRs are particularly valuable when:

- A new engineer asks "why is this built this way?" - the ADR is the answer.
- The team is revisiting a past decision - the ADR explains what was known at the time and what
  the tradeoffs were.
- A decision needs to be superseded - the ADR chain shows the evolution of thinking over time.

The original `adr-tools` covers the basics. `adr-tracker` adds:

| Feature | adr-tools | adr-tracker |
|---|---|---|
| Create ADRs from template | Yes | Yes |
| Status tracking | Limited | Full (proposed/accepted/deprecated/superseded) |
| Supersede relationships | Yes | Yes, with bidirectional linking |
| Custom relationship types | No | Yes (causes, enables, caused-by, enabled-by) |
| Rich terminal output | No | Yes (Rich tables, panels) |
| HTML export | No | Yes (self-contained, dark-themed, sidebar nav) |
| YAML frontmatter | No | Yes |
| Installable CLI | Shell scripts | pip-installable Python package |

---

## Installation

```bash
pip install adr-tracker
```

Or install from source for development:

```bash
git clone https://github.com/njseeber1/adr-tracker.git
cd adr-tracker
pip install -e ".[dev]"
```

---

## Quick Start

```bash
# Create your first ADR
adr new "Use PostgreSQL as primary database"

# List all ADRs
adr list

# Mark it as accepted
adr status 1 --set accepted

# Create a second ADR and establish a supersede relationship
adr new "Migrate from REST to GraphQL for internal APIs"
adr supersede 3 6

# Link two ADRs with a relationship
adr link 4 --links 5 --type enables

# Export everything to a single HTML page
adr export --html
```

---

## Commands

### `adr new`

Creates a new ADR from the Jinja2 template, auto-incrementing the number.

```
adr new "Decision title" [--status proposed|accepted|deprecated|superseded]
```

Creates `docs/adr/ADR-XXXX.md` in the current project (searches up from cwd for an
existing `docs/adr/` directory, or creates one).

---

### `adr list`

Displays all ADRs in a Rich-formatted table with number, title, status, date,
and any supersede relationships.

```
adr list [--status proposed|accepted|deprecated|superseded]
```

---

### `adr status`

Updates the status field in an ADR's YAML frontmatter.

```
adr status <number> --set proposed|accepted|deprecated|superseded
```

---

### `adr supersede`

Links two ADRs in a supersede relationship. Updates both files: sets the old ADR's
status to `superseded` and adds `superseded_by`, and adds `supersedes` to the new ADR.

```
adr supersede <old-number> <new-number>
```

---

### `adr link`

Adds a typed directional relationship between two ADRs.

```
adr link <number> --links <other-number> --type causes|caused-by|enables|enabled-by
```

Link types are from the perspective of `<number>`. For example, if ADR-0004 (hexagonal
architecture) enables ADR-0005 (Redis caching), you would run:

```
adr link 4 --links 5 --type enables
```

---

### `adr export`

Generates a self-contained `docs/adr/index.html` with:

- A sidebar navigation listing all ADRs with status badges
- Summary statistics (total, accepted, proposed, superseded)
- Full rendered content for each ADR
- Supersede and link relationships rendered as clickable cross-references

```
adr export --html [--output path/to/output.html]
```

---

## ADR Structure

Each ADR is a Markdown file with YAML frontmatter:

```markdown
---
number: 1
title: "Use PostgreSQL as primary database"
date: 2024-01-15
status: accepted
supersedes: null
superseded_by: null
links: []
---

# ADR-0001: Use PostgreSQL as primary database

## Context
...

## Decision
...

## Alternatives Considered
...

## Consequences

### Positive
...

### Negative
...

### Neutral
...
```

The frontmatter is machine-readable (used by `adr list`, `adr status`, `adr export`).
The Markdown body is human-readable and version-control-friendly.

---

## Sample ADRs

The `docs/adr/` directory contains six example ADRs that demonstrate realistic architectural
thinking for a modern web platform:

| # | Title | Status |
|---|---|---|
| 0001 | Use PostgreSQL as primary database | Accepted |
| 0002 | Adopt React for frontend framework | Accepted |
| 0003 | Use REST over GraphQL for public API | Superseded by 0006 |
| 0004 | Implement hexagonal architecture | Accepted |
| 0005 | Use Redis for caching layer | Accepted |
| 0006 | Migrate from REST to GraphQL for internal APIs | Proposed |

These are substantive enough to serve as reference examples for teams starting their own
ADR practice.

---

## Project Layout

```
adr-tracker/
  adr/
    __init__.py
    cli.py           # All Click commands
  templates/
    adr.md.j2        # ADR markdown template
    index.html.j2    # HTML export template
  docs/
    adr/
      ADR-0001.md    # Sample ADRs
      ...
      index.html     # Generated by adr export --html
  pyproject.toml
  requirements.txt
  README.md
```

---

## Development

```bash
pip install -e ".[dev]"

# Run the CLI locally
adr --help

# Run tests
pytest

# Format
black adr/
```

---

## License

MIT. See [LICENSE](LICENSE).
