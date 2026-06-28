"""
CareerOS - CLI Interface
Sprint 1.1: Command Line Tool (Improved)

Commands:
  careeros fetch    - Fetch jobs from all sources
  careeros rank     - Show ranked jobs
  careeros export   - Export jobs to JSON
  careeros status   - Show storage status
"""

import argparse
import sys
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from backend.core.engine import CareerEngine
from backend.config.config import Config

console = Console()

VALID_COMMANDS = ["fetch", "rank", "export", "status"]

BANNER = "[bold cyan]CareerOS[/bold cyan] [dim]— AI-Powered Career Operating System (Sprint 1)[/dim]"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="careeros",
        description="CareerOS — AI-Powered Career Operating System (Sprint 1)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
commands:
  fetch     Fetch jobs from all configured sources
  rank      Display ranked job listings
  export    Export jobs to a JSON file
  status    Show storage statistics

examples:
  python main.py fetch
  python main.py fetch --skill Python "Node.js" --location Mumbai
  python main.py fetch --remote --source internshala
  python main.py rank --limit 10 --min-stipend 10000
  python main.py export --output my_jobs.json
  python main.py status
        """
    )
    subparsers = parser.add_subparsers(dest="command")

    # fetch
    fetch_p = subparsers.add_parser(
        "fetch",
        help="Fetch jobs from all sources",
        description="Fetch and store jobs from Internshala, RemoteOK, and Wellfound."
    )
    fetch_p.add_argument(
        "--source", type=str,
        choices=["internshala", "remoteok", "wellfound"],
        help="Fetch from a single source only"
    )
    fetch_p.add_argument("--location", type=str, help="Filter by location (e.g. Mumbai)")
    fetch_p.add_argument("--skill", type=str, nargs="+", metavar="SKILL", help="Filter by skills (e.g. Python 'Node.js')")
    fetch_p.add_argument("--remote", action="store_true", help="Remote jobs only")

    # rank
    rank_p = subparsers.add_parser(
        "rank",
        help="Show ranked jobs",
        description="Display stored jobs sorted by relevance score."
    )
    rank_p.add_argument("--limit", type=int, default=20, metavar="N", help="Number of results to show (default: 20)")
    rank_p.add_argument("--location", type=str, help="Filter by location")
    rank_p.add_argument("--skill", type=str, metavar="SKILL", help="Filter by skill keyword")
    rank_p.add_argument("--remote", action="store_true", help="Show remote jobs only")
    rank_p.add_argument("--min-stipend", type=float, metavar="AMOUNT", help="Minimum stipend in INR")

    # export
    export_p = subparsers.add_parser(
        "export",
        help="Export jobs to JSON",
        description="Export all stored jobs to a JSON file."
    )
    export_p.add_argument(
        "--output", type=str,
        default="careeros_export.json",
        metavar="FILE",
        help="Output file path (default: careeros_export.json)"
    )

    # status
    subparsers.add_parser(
        "status",
        help="Show storage status",
        description="Show how many jobs are stored and when they were last updated."
    )

    return parser


def cmd_fetch(args, engine: CareerEngine):
    console.print(Panel(BANNER, box=box.ROUNDED))
    console.print("[bold]Fetching jobs...[/bold]\n")

    result = engine.fetch(
        skills=args.skill,
        location=args.location,
        remote_only=args.remote,
        source_filter=args.source,
    )

    console.print(f"[green]✅ Fetch Complete[/green]")
    console.print(f"   Fetched  : [cyan]{result['fetched']}[/cyan] jobs")
    console.print(f"   New      : [green]+{result['added']}[/green]")
    console.print(f"   Updated  : [yellow]~{result['updated']}[/yellow]")
    console.print(f"   Total    : [bold]{result['total_stored']}[/bold] stored")
    console.print(f"\n[dim]Run 'python main.py rank' to view results.[/dim]\n")


def cmd_rank(args, engine: CareerEngine):
    filters = {}
    if args.remote:
        filters["remote"] = True
    if args.location:
        filters["location"] = args.location
    if args.skill:
        filters["skill"] = args.skill
    if hasattr(args, "min_stipend") and args.min_stipend:
        filters["min_stipend"] = args.min_stipend

    jobs = engine.get_ranked_jobs(filters=filters, limit=args.limit)

    if not jobs:
        console.print(Panel(
            "[yellow]No jobs found.[/yellow]\n\n"
            "Try running: [bold]python main.py fetch[/bold]\n"
            "Or relax your filters (remove --remote, --location, etc.)",
            title="📭 No Results",
            box=box.ROUNDED
        ))
        return

    table = Table(
        title=f"🏆 Top {len(jobs)} Jobs",
        box=box.ROUNDED,
        show_lines=True,
        header_style="bold cyan"
    )
    table.add_column("Score", style="bold green", width=7)
    table.add_column("Title", style="bold white", width=30)
    table.add_column("Company", style="cyan", width=20)
    table.add_column("Location", style="yellow", width=15)
    table.add_column("Stipend", style="magenta", width=12)
    table.add_column("Source", style="dim", width=12)
    table.add_column("Remote", width=7)

    for job in jobs:
        stipend = f"Rs.{int(job.stipend):,}" if job.stipend else "N/A"
        remote = "Yes" if job.remote else "No"
        table.add_row(
            f"{job.score:.0f}",
            job.title[:28],
            job.company[:18],
            job.location[:13],
            stipend,
            job.source,
            remote,
        )

    console.print(table)
    console.print(f"\n[dim]Showing {len(jobs)} results. Use --limit N to show more.[/dim]\n")


def cmd_export(args, engine: CareerEngine):
    console.print(f"[bold]Exporting jobs to {args.output}...[/bold]")
    success = engine.export(args.output)
    if success:
        console.print(f"[green]✅ Exported successfully → {args.output}[/green]")
    else:
        console.print(f"[red]❌ Export failed. Check logs for details.[/red]")
        sys.exit(1)


def cmd_status(engine: CareerEngine):
    status = engine.get_status()
    total = status.get("total", 0)
    last_updated = status.get("last_updated", "Never")

    console.print(Panel(
        f"[bold]Total Jobs Stored:[/bold]  {total}\n"
        f"[bold]Last Updated:[/bold]       {last_updated}\n\n"
        f"[dim]Run 'python main.py fetch' to refresh.[/dim]",
        title="[bold cyan]📊 CareerOS Status[/bold cyan]",
        box=box.ROUNDED
    ))


def show_banner_help():
    """Show banner + help when no command is given."""
    console.print(Panel(BANNER, box=box.ROUNDED))
    console.print("[yellow]No command specified.[/yellow]\n")
    console.print("Available commands:")
    for cmd in VALID_COMMANDS:
        console.print(f"  [cyan]python main.py {cmd}[/cyan]")
    console.print("\nFor help on a command: [dim]python main.py <command> --help[/dim]\n")


def main():
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        show_banner_help()
        sys.exit(0)

    # Guard: unknown command (shouldn't reach here with argparse, but just in case)
    if args.command not in VALID_COMMANDS:
        console.print(f"[red]❌ Unknown command: '{args.command}'[/red]")
        console.print(f"Valid commands: {', '.join(VALID_COMMANDS)}")
        sys.exit(1)

    try:
        config = Config()
        engine = CareerEngine(config)
    except FileNotFoundError as e:
        console.print(f"[red]❌ Config file not found: {e}[/red]")
        console.print("[dim]Hint: Copy .env.example to .env[/dim]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]❌ Startup error: {e}[/red]")
        console.print("[dim]Check logs/ folder for details.[/dim]")
        sys.exit(1)

    if args.command == "fetch":
        cmd_fetch(args, engine)
    elif args.command == "rank":
        cmd_rank(args, engine)
    elif args.command == "export":
        cmd_export(args, engine)
    elif args.command == "status":
        cmd_status(engine)


if __name__ == "__main__":
    main()
