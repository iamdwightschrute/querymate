"""
Text-to-SQL CLI — Pick any database, ask questions in plain English.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax

from src.engine import TextToSQL

console = Console()
DATA_DIR = Path(__file__).parent.parent / "data"


def pick_database():
    """Let the user choose which database to query."""
    db_files = sorted(DATA_DIR.glob("*.db"))

    if not db_files:
        console.print("[red]No .db files found in data/ folder.[/red]")
        sys.exit(1)

    if len(db_files) == 1:
        console.print(f"[dim]Found database: {db_files[0].name}[/dim]")
        return db_files[0]

    console.print("\n[bold]Available databases:[/bold]")
    for i, db in enumerate(db_files, 1):
        # Show file size
        size_mb = db.stat().st_size / (1024 * 1024)
        console.print(f"  [green]{i}[/green]. {db.name}  [dim]({size_mb:.1f} MB)[/dim]")

    while True:
        choice = console.input("\n[bold]Pick a database (number):[/bold] ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(db_files):
            return db_files[int(choice) - 1]
        console.print("[red]Invalid choice. Try again.[/red]")


def print_banner(db_name):
    console.print()
    console.print(Panel.fit(
        f"[bold cyan]Text-to-SQL[/bold cyan]\n"
        f"[dim]Connected to:[/dim] [bold]{db_name}[/bold]\n\n"
        "[dim]Commands:[/dim]\n"
        "  [green]schema[/green]   — Show database tables & columns\n"
        "  [green]tables[/green]   — Quick list of tables\n"
        "  [green]history[/green]  — Show past queries this session\n"
        "  [green]switch[/green]   — Switch to a different database\n"
        "  [green]quit[/green]     — Exit",
        title="[bold]SQL Assistant[/bold]",
        border_style="cyan",
    ))
    console.print()


def display_result(result):
    """Pretty-print a query result."""
    if result["explanation"]:
        console.print(f"\n[bold blue]{result['explanation']}[/bold blue]")

    console.print()
    syntax = Syntax(result["sql"], "sql", theme="monokai", word_wrap=True)
    console.print(Panel(syntax, title="[bold]Generated SQL[/bold]", border_style="blue", expand=False))

    if result["error"]:
        console.print(f"\n[bold red]Error:[/bold red] {result['error']}")
        return

    rows = result["rows"]
    columns = result["columns"]

    if not rows:
        console.print("\n[yellow]No results returned.[/yellow]")
        return

    table = Table(show_header=True, header_style="bold magenta")
    for col in columns:
        table.add_column(col)

    for row in rows[:30]:
        table.add_row(*[str(v) if v is not None else "—" for v in row])

    console.print()
    console.print(table)

    if len(rows) > 30:
        console.print(f"[dim]... showing 30 of {len(rows)} rows[/dim]")
    else:
        console.print(f"[dim]{len(rows)} row{'s' if len(rows) != 1 else ''}[/dim]")


def show_tables(engine):
    """Quick list of tables with row counts."""
    import sqlite3
    conn = sqlite3.connect(engine.db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'sqlite_sequence' ORDER BY name")
    tables = [r[0] for r in cur.fetchall()]

    console.print("\n[bold]Tables:[/bold]")
    for t in tables:
        cur.execute(f"SELECT COUNT(*) FROM [{t}]")
        count = cur.fetchone()[0]
        console.print(f"  [green]{t}[/green] — {count:,} rows")
    conn.close()
    console.print()


def main():
    # Step 1: Pick a database
    db_path = pick_database()

    # Step 2: Start the engine
    console.print("[dim]Loading schema...[/dim]")
    engine = TextToSQL(db_path)

    print_banner(db_path.name)

    while True:
        try:
            question = console.input("[bold green]>[/bold green] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye![/dim]")
            break

        if not question:
            continue

        cmd = question.lower()

        if cmd in ("quit", "exit", "q"):
            console.print("[dim]Goodbye![/dim]")
            break
        elif cmd == "schema":
            console.print(Panel(engine.schema, title="[bold]Schema[/bold]", border_style="green", expand=False))
        elif cmd == "tables":
            show_tables(engine)
        elif cmd == "history":
            if not engine.history:
                console.print("[yellow]No queries yet.[/yellow]")
            else:
                for i, h in enumerate(engine.history, 1):
                    status = "[green]OK[/green]" if not h["error"] else "[red]FAIL[/red]"
                    console.print(f"  {status} [{i}] {h['question']}")
        elif cmd == "switch":
            db_path = pick_database()
            console.print("[dim]Loading schema...[/dim]")
            engine = TextToSQL(db_path)
            print_banner(db_path.name)
        elif cmd == "help":
            print_banner(db_path.name)
        else:
            with console.status("[cyan]Thinking...[/cyan]", spinner="dots"):
                result = engine.ask(question)
            display_result(result)
            console.print()


if __name__ == "__main__":
    main()