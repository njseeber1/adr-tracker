"""
adr-tracker CLI - Architecture Decision Record management tool.

Commands:
  new        Create a new ADR
  list       List all ADRs in a Rich table
  status     Update the status of an ADR
  supersede  Mark one ADR as superseded by another
  link       Add a relationship link between two ADRs
  export     Export all ADRs to HTML
"""

import os
import re
import sys
from datetime import date
from pathlib import Path

import click
import yaml
from jinja2 import Environment, FileSystemLoader
from rich.console import Console
from rich.table import Table
from rich import box
from rich.panel import Panel
from rich.text import Text

console = Console()

# --- Constants ---

VALID_STATUSES = ["proposed", "accepted", "deprecated", "superseded"]
VALID_LINK_TYPES = ["causes", "caused-by", "enables", "enabled-by"]
STATUS_COLORS = {
    "proposed": "yellow",
    "accepted": "green",
    "deprecated": "red",
    "superseded": "dim",
}

# --- Helpers ---


def find_adr_dir() -> Path:
    """Walk up from cwd looking for a docs/adr directory, or default to cwd/docs/adr."""
    cwd = Path.cwd()
    for parent in [cwd, *cwd.parents]:
        candidate = parent / "docs" / "adr"
        if candidate.is_dir():
            return candidate
    # Default: create relative to cwd
    default = cwd / "docs" / "adr"
    default.mkdir(parents=True, exist_ok=True)
    return default


def find_templates_dir() -> Path:
    """Locate the templates directory bundled alongside this package."""
    # When installed: package root is adr/, templates is sibling
    pkg_dir = Path(__file__).parent
    candidates = [
        pkg_dir.parent / "templates",  # development layout
        pkg_dir / "templates",
    ]
    for c in candidates:
        if c.is_dir():
            return c
    raise click.ClickException(
        "Cannot locate templates/ directory. "
        "Ensure the package was installed correctly."
    )


def parse_frontmatter(path: Path) -> dict:
    """Extract YAML frontmatter from an ADR markdown file."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        return {}
    try:
        return yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError:
        return {}


def write_frontmatter(path: Path, meta: dict) -> None:
    """Rewrite the YAML frontmatter block in an existing ADR file."""
    text = path.read_text(encoding="utf-8")
    body_match = re.match(r"^---\n.*?\n---\n(.*)", text, re.DOTALL)
    body = body_match.group(1) if body_match else text

    new_yaml = yaml.dump(meta, default_flow_style=False, sort_keys=False).strip()
    new_text = f"---\n{new_yaml}\n---\n{body}"
    path.write_text(new_text, encoding="utf-8")


def list_adrs(adr_dir: Path) -> list[dict]:
    """Return sorted list of ADR metadata dicts, one per file."""
    records = []
    for md_file in sorted(adr_dir.glob("ADR-*.md")):
        meta = parse_frontmatter(md_file)
        meta["_path"] = md_file
        meta["_filename"] = md_file.name
        records.append(meta)
    return records


def get_next_number(adr_dir: Path) -> int:
    """Determine the next sequential ADR number."""
    existing = sorted(adr_dir.glob("ADR-*.md"))
    if not existing:
        return 1
    numbers = []
    for f in existing:
        m = re.match(r"ADR-(\d+)", f.name)
        if m:
            numbers.append(int(m.group(1)))
    return max(numbers) + 1 if numbers else 1


def find_adr_by_number(adr_dir: Path, number: int) -> Path | None:
    """Find an ADR file by its zero-padded number."""
    pattern = f"ADR-{number:04d}.md"
    candidate = adr_dir / pattern
    if candidate.exists():
        return candidate
    # Fallback: glob in case of non-standard padding
    matches = list(adr_dir.glob(f"ADR-{number:04d}*.md"))
    return matches[0] if matches else None


def status_badge(status: str) -> Text:
    color = STATUS_COLORS.get(status, "white")
    return Text(status.upper(), style=f"bold {color}")


# --- CLI group ---


@click.group()
@click.version_option(package_name="adr-tracker")
def cli():
    """adr-tracker: Create and manage Architecture Decision Records.

    \b
    ADRs capture the context, decision, and consequences of significant
    architectural choices. Code tells you how; ADRs tell you why.

    \b
    Quick start:
      adr new "Use PostgreSQL as primary database"
      adr list
      adr status 1 --set accepted
      adr export --html
    """


# --- new ---


@cli.command()
@click.argument("title")
@click.option("--status", default="proposed", type=click.Choice(VALID_STATUSES), show_default=True)
@click.option("--dir", "adr_dir", default=None, help="Override ADR directory path.")
def new(title: str, status: str, adr_dir: str | None):
    """Create a new ADR with TITLE.

    \b
    Example:
      adr new "Use PostgreSQL as primary database"
      adr new "Adopt hexagonal architecture" --status accepted
    """
    adr_path = Path(adr_dir) if adr_dir else find_adr_dir()
    adr_path.mkdir(parents=True, exist_ok=True)

    number = get_next_number(adr_path)
    filename = f"ADR-{number:04d}.md"
    output_path = adr_path / filename

    templates_dir = find_templates_dir()
    env = Environment(loader=FileSystemLoader(str(templates_dir)), autoescape=False)
    template = env.get_template("adr.md.j2")

    content = template.render(
        number=number,
        title=title,
        status=status,
        date=date.today().isoformat(),
        supersedes=None,
        superseded_by=None,
        links=[],
    )
    output_path.write_text(content, encoding="utf-8")

    console.print(
        Panel(
            f"[bold green]Created[/bold green] [cyan]{filename}[/cyan]\n"
            f"Title:  {title}\n"
            f"Status: [bold yellow]{status}[/bold yellow]\n"
            f"Path:   {output_path}",
            title="[bold]New ADR[/bold]",
            border_style="green",
        )
    )


# --- list ---


@cli.command(name="list")
@click.option("--dir", "adr_dir", default=None, help="Override ADR directory path.")
@click.option("--status", "filter_status", default=None, type=click.Choice(VALID_STATUSES),
              help="Filter by status.")
def list_cmd(adr_dir: str | None, filter_status: str | None):
    """List all ADRs in a formatted table.

    \b
    Example:
      adr list
      adr list --status accepted
    """
    adr_path = Path(adr_dir) if adr_dir else find_adr_dir()
    records = list_adrs(adr_path)

    if filter_status:
        records = [r for r in records if r.get("status", "").lower() == filter_status]

    if not records:
        console.print("[yellow]No ADRs found.[/yellow]")
        return

    table = Table(
        title="Architecture Decision Records",
        box=box.ROUNDED,
        border_style="blue",
        header_style="bold cyan",
        show_lines=False,
    )
    table.add_column("Number", style="bold", width=8, justify="center")
    table.add_column("Title", min_width=30)
    table.add_column("Status", width=14, justify="center")
    table.add_column("Date", width=12, justify="center")
    table.add_column("Supersedes", width=12, justify="center")
    table.add_column("Superseded By", width=14, justify="center")

    for rec in records:
        number = rec.get("number", "?")
        title = rec.get("title", rec.get("_filename", "Unknown"))
        raw_status = rec.get("status", "unknown").lower()
        color = STATUS_COLORS.get(raw_status, "white")
        status_cell = f"[bold {color}]{raw_status.upper()}[/bold {color}]"
        dt = str(rec.get("date", ""))
        supersedes = str(rec.get("supersedes", "")) if rec.get("supersedes") else "-"
        superseded_by = str(rec.get("superseded_by", "")) if rec.get("superseded_by") else "-"

        table.add_row(
            f"ADR-{number:04d}" if isinstance(number, int) else str(number),
            title,
            status_cell,
            dt,
            supersedes,
            superseded_by,
        )

    console.print(table)
    console.print(f"\n[dim]{len(records)} record(s) found.[/dim]")


# --- status ---


@cli.command()
@click.argument("number", type=int)
@click.option("--set", "new_status", required=True, type=click.Choice(VALID_STATUSES),
              help="New status to assign.")
@click.option("--dir", "adr_dir", default=None, help="Override ADR directory path.")
def status(number: int, new_status: str, adr_dir: str | None):
    """Update the status of ADR NUMBER.

    \b
    Example:
      adr status 3 --set accepted
      adr status 5 --set deprecated
    """
    adr_path = Path(adr_dir) if adr_dir else find_adr_dir()
    adr_file = find_adr_by_number(adr_path, number)

    if not adr_file:
        raise click.ClickException(f"ADR-{number:04d} not found in {adr_path}")

    meta = parse_frontmatter(adr_file)
    old_status = meta.get("status", "unknown")
    meta["status"] = new_status
    write_frontmatter(adr_file, meta)

    console.print(
        f"[bold cyan]ADR-{number:04d}[/bold cyan] status updated: "
        f"[dim]{old_status}[/dim] -> [bold green]{new_status}[/bold green]"
    )


# --- supersede ---


@cli.command()
@click.argument("old_number", type=int)
@click.argument("new_number", type=int)
@click.option("--dir", "adr_dir", default=None, help="Override ADR directory path.")
def supersede(old_number: int, new_number: int, adr_dir: str | None):
    """Link ADR OLD_NUMBER as superseded by ADR NEW_NUMBER.

    Updates both files: adds 'superseded_by' to the old ADR and
    'supersedes' to the new ADR. Also sets the old ADR status to 'superseded'.

    \b
    Example:
      adr supersede 3 6
    """
    adr_path = Path(adr_dir) if adr_dir else find_adr_dir()

    old_file = find_adr_by_number(adr_path, old_number)
    new_file = find_adr_by_number(adr_path, new_number)

    if not old_file:
        raise click.ClickException(f"ADR-{old_number:04d} not found.")
    if not new_file:
        raise click.ClickException(f"ADR-{new_number:04d} not found.")

    # Update old ADR
    old_meta = parse_frontmatter(old_file)
    old_meta["status"] = "superseded"
    old_meta["superseded_by"] = new_number
    write_frontmatter(old_file, old_meta)

    # Update new ADR
    new_meta = parse_frontmatter(new_file)
    new_meta["supersedes"] = old_number
    write_frontmatter(new_file, new_meta)

    console.print(
        f"[bold cyan]ADR-{old_number:04d}[/bold cyan] is now superseded by "
        f"[bold cyan]ADR-{new_number:04d}[/bold cyan]."
    )
    console.print(f"  [dim]ADR-{old_number:04d}[/dim] status set to [bold red]superseded[/bold red].")
    console.print(f"  [dim]ADR-{new_number:04d}[/dim] supersedes field set to {old_number}.")


# --- link ---


@cli.command()
@click.argument("number", type=int)
@click.option("--links", "other_number", required=True, type=int, help="The other ADR number.")
@click.option("--type", "link_type", required=True, type=click.Choice(VALID_LINK_TYPES),
              help="Relationship type from NUMBER's perspective.")
@click.option("--dir", "adr_dir", default=None, help="Override ADR directory path.")
def link(number: int, other_number: int, link_type: str, adr_dir: str | None):
    """Add a directional link from ADR NUMBER to another ADR.

    \b
    Link types (from the perspective of NUMBER):
      causes      - this ADR causes the linked ADR
      caused-by   - this ADR is caused by the linked ADR
      enables     - this ADR enables the linked ADR
      enabled-by  - this ADR is enabled by the linked ADR

    \b
    Example:
      adr link 4 --links 5 --type enables
    """
    adr_path = Path(adr_dir) if adr_dir else find_adr_dir()
    adr_file = find_adr_by_number(adr_path, number)

    if not adr_file:
        raise click.ClickException(f"ADR-{number:04d} not found.")

    meta = parse_frontmatter(adr_file)
    links = meta.get("links") or []
    new_link = {"type": link_type, "adr": other_number}

    # Avoid duplicates
    if new_link not in links:
        links.append(new_link)
        meta["links"] = links
        write_frontmatter(adr_file, meta)
        console.print(
            f"[bold cyan]ADR-{number:04d}[/bold cyan] "
            f"[green]{link_type}[/green] "
            f"[bold cyan]ADR-{other_number:04d}[/bold cyan]"
        )
    else:
        console.print("[yellow]Link already exists.[/yellow]")


# --- export ---


@cli.command()
@click.option("--html", "export_html", is_flag=True, default=True,
              help="Export to HTML (default and only format).")
@click.option("--output", default=None, help="Output file path (default: docs/adr/index.html).")
@click.option("--dir", "adr_dir", default=None, help="Override ADR directory path.")
def export(export_html: bool, output: str | None, adr_dir: str | None):
    """Export all ADRs to a self-contained HTML page.

    \b
    Generates docs/adr/index.html with a sidebar for navigation
    and full rendered content for each ADR.

    \b
    Example:
      adr export --html
      adr export --output build/adr-index.html
    """
    import markdown as md_lib

    adr_path = Path(adr_dir) if adr_dir else find_adr_dir()
    records = list_adrs(adr_path)

    if not records:
        console.print("[yellow]No ADRs found to export.[/yellow]")
        return

    # Build rich record list for template
    adrs_for_template = []
    for rec in records:
        path: Path = rec["_path"]
        raw_text = path.read_text(encoding="utf-8")
        # Strip frontmatter for body
        body_match = re.match(r"^---\n.*?\n---\n(.*)", raw_text, re.DOTALL)
        body_md = body_match.group(1).strip() if body_match else raw_text.strip()
        rendered_html = md_lib.markdown(body_md, extensions=["fenced_code", "tables"])

        number = rec.get("number", 0)
        adrs_for_template.append({
            "number": number,
            "number_padded": f"{number:04d}" if isinstance(number, int) else str(number),
            "title": rec.get("title", path.stem),
            "status": rec.get("status", "unknown"),
            "date": str(rec.get("date", "")),
            "supersedes": rec.get("supersedes"),
            "superseded_by": rec.get("superseded_by"),
            "links": rec.get("links") or [],
            "body_html": rendered_html,
            "anchor": f"adr-{number:04d}" if isinstance(number, int) else str(number),
        })

    templates_dir = find_templates_dir()
    env = Environment(loader=FileSystemLoader(str(templates_dir)), autoescape=True)
    template = env.get_template("index.html.j2")

    html_content = template.render(
        adrs=adrs_for_template,
        generated_date=date.today().isoformat(),
        total=len(adrs_for_template),
    )

    if output:
        out_path = Path(output)
    else:
        out_path = adr_path / "index.html"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_content, encoding="utf-8")

    console.print(
        Panel(
            f"[bold green]HTML export complete[/bold green]\n"
            f"Records: [cyan]{len(adrs_for_template)}[/cyan]\n"
            f"Output:  [cyan]{out_path}[/cyan]",
            title="[bold]Export[/bold]",
            border_style="green",
        )
    )


if __name__ == "__main__":
    cli()
