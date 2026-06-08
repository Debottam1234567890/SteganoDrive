import os
import time
from rich.console import Console
from rich.theme import Theme
from rich.panel import Panel
from rich.align import Align
from rich.prompt import Prompt
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn, TimeRemainingColumn
from rich import box

custom_theme = Theme({
    "info": "bright_blue",
    "warning": "yellow",
    "danger": "bold red",
    "success": "bold bright_green",
    "highlight": "bright_magenta",
    "neon": "bright_cyan"
})

console = Console(theme=custom_theme)

def print_banner(title="STEGANO-DRIVE", subtitle="v1.0 // LOSSLESS VIDEO CORE // SECURE KERNEL"):
    os.system('cls' if os.name == 'nt' else 'clear')
    banner = Panel(
        Align.center(f"[bold bright_magenta]{title}[/bold bright_magenta]\n[bright_blue]{subtitle}[/bright_blue]"),
        border_style="bright_cyan",
        padding=(1, 4),
        box=box.DOUBLE
    )
    console.print(banner)
    
    boot_table = Table(show_header=False, box=None, padding=(0, 2))
    boot_table.add_column("Module", style="bright_blue", justify="right")
    boot_table.add_column("Status", style="bright_green")
    
    boot_table.add_row("SECURE BOOT:", "INITIALIZED")
    boot_table.add_row("ENCRYPTION CORE:", "AES-GCM / ONLINE")
    boot_table.add_row("PRNG ENTROPY:", "MAXIMUM")
    boot_table.add_row("MEMORY ALLOC:", "OPTIMAL")
    
    boot_panel = Panel(
        Align.center(boot_table),
        title="[bright_cyan]SYSTEM STATUS[/bright_cyan]",
        border_style="bright_blue",
        box=box.SQUARE
    )
    
    console.print(boot_panel)
    console.print()
    time.sleep(0.5)

def get_input(prompt_text, is_password=False):
    if is_password:
        return Prompt.ask(f"[bold bright_magenta]>[/bold bright_magenta] [bright_cyan]{prompt_text} (input will be hidden)[/bright_cyan]", password=True)
    return Prompt.ask(f"[bold bright_blue]>[/bold bright_blue] [bright_cyan]{prompt_text}[/bright_cyan]")

def display_stats_table(target_payload, cover_video, max_capacity):
    table = Table(title="[bold bright_magenta]PAYLOAD INJECTION METRICS[/bold bright_magenta]", box=box.HEAVY_EDGE, border_style="bright_blue")
    
    table.add_column("Metric", style="bright_cyan", justify="left")
    table.add_column("Value", style="bright_green", justify="right")
    
    table.add_row("Target Payload", f"{target_payload}")
    table.add_row("Cover Media", f"{cover_video}")
    table.add_row("Frame Capacity", f"{max_capacity:,} bits")
    
    console.print(Align.center(table))
    console.print()

def log_info(message):
    console.print(f"[bright_blue][*][/bright_blue] [bright_cyan]{message}[/bright_cyan]")

def log_success(message):
    console.print(f"\n[bold bright_green][+][/bold bright_green] [bright_green]{message}[/bright_green]")

def log_warning(message):
    console.print(f"\n[bold yellow][!][/bold yellow] [yellow]{message}[/yellow]")

def log_error(message):
    console.print(f"\n[bold red][X][/bold red] [red]{message}[/red]")

def create_progress_bar():
    return Progress(
        SpinnerColumn(spinner_name="bouncingBar", style="bright_magenta"),
        TextColumn("[bright_cyan]{task.description}"),
        BarColumn(bar_width=40, style="grey37", complete_style="bright_blue"),
        "[progress.percentage]{task.percentage:>3.0f}%",
        "•",
        TimeElapsedColumn(),
        "•",
        TimeRemainingColumn(),
        console=console,
        expand=False
    )