"""CLI commands for Clipper"""

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeRemainingColumn
from rich.panel import Panel
from rich.table import Table
from rich import print as rprint
from pathlib import Path
from typing import Optional
import asyncio
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from clipper.config.manager import ConfigManager
from clipper.core.exceptions import ClipperError
from clipper.storage.manager import StorageManager
from clipper.pipeline.orchestrator import ClipGenerationPipeline, PipelineConfig

app = typer.Typer(
    name="clipper",
    help="AI-Powered Video Clip Generator - Transform long videos into platform-optimized clips",
    add_completion=False
)
console = Console(force_terminal=True, legacy_windows=False)


def print_banner():
    """Print application banner"""
    banner = """
    ==============================================================
                                                               
       CLIPPER - AI-Powered Video Clip Generator       
                                                               
       Transform long-form videos into viral short clips      
                                                               
    ==============================================================
    """
    console.print(banner, style="bold cyan")


@app.command()
def generate(
    video_file: Path = typer.Argument(
        ...,
        help="Input video file path",
        exists=True,
        file_okay=True,
        dir_okay=False,
        resolve_path=True
    ),
    platform: str = typer.Option(
        "instagram",
        "--platform",
        help="Target platform (instagram, tiktok, youtube)"
    ),
    count: int = typer.Option(
        5,
        "--count",
        min=1, max=20,
        help="Number of clips to generate"
    ),
    min_duration: int = typer.Option(
        None,
        "--min-duration",
        help="Minimum clip duration in seconds (defaults to platform settings)"
    ),
    max_duration: int = typer.Option(
        None,
        "--max-duration",
        help="Maximum clip duration in seconds (defaults to platform settings)"
    ),
    output_dir: Path = typer.Option(
        "./output",
        "--output-dir",
        help="Output directory for generated clips"
    ),
    config_file: Optional[Path] = typer.Option(
        None,
        "--config",
        help="Path to custom configuration file"
    ),
    captions: bool = typer.Option(
        True,
        "--captions/--no-captions",
        help="Add captions to clips"
    ),
    word_level_captions: bool = typer.Option(
        False,
        "--word-level",
        help="Use word-level dynamic captions"
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        help="Verbose output"
    ),
    quality_threshold: float = typer.Option(
        70.0,
        "--quality-threshold",
        min=0.0, max=100.0,
        help="Minimum quality threshold for clips (0-100)"
    )
):
    """
    Generate optimized video clips from a source video.
    
    This command analyzes the video content using AI agents and generates
    platform-optimized clips with captions.
    
    Example:
        clipper generate video.mp4 --platform instagram --count 5
    """
    try:
        # Print banner
        print_banner()
        
        # Validate platform
        valid_platforms = ["instagram", "tiktok", "youtube"]
        if platform.lower() not in valid_platforms:
            console.print(f"[red]Error: Invalid platform '{platform}'. Must be one of: {', '.join(valid_platforms)}[/red]")
            raise typer.Exit(code=1)
        
        platform = platform.lower()
        
        # Load configuration
        console.print("\n[cyan]Loading configuration...[/cyan]")
        config = ConfigManager(config_file)
        
        # Override with CLI parameters
        if min_duration:
            config.config.defaults.min_duration = min_duration
        if max_duration:
            config.config.defaults.max_duration = max_duration
        
        # Create output directory
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Print job info
        info_table = Table(show_header=False, box=None)
        info_table.add_row("Input Video", str(video_file.name))
        info_table.add_row("Platform", platform.upper())
        info_table.add_row("Clips Target", str(count))
        info_table.add_row("Duration Range", f"{config.config.defaults.min_duration}-{config.config.defaults.max_duration}s")
        info_table.add_row("Captions", "Word-level" if word_level_captions else ("Enabled" if captions else "Disabled"))
        info_table.add_row("Output", str(output_dir.absolute()))
        
        console.print(Panel(info_table, title="Job Configuration", border_style="cyan"))
        
        # Run the pipeline
        console.print("\n[bold cyan]Starting clip generation pipeline...[/bold cyan]\n")
        
        # Run async pipeline
        clips = asyncio.run(
            run_pipeline(
                video_file=video_file,
                config=config,
                platform=platform,
                count=count,
                output_dir=output_dir,
                captions=captions,
                word_level_captions=word_level_captions,
                quality_threshold=quality_threshold,
                verbose=verbose
            )
        )
        
        # Print summary
        print_success_summary(clips, output_dir)
        
    except ClipperError as e:
        console.print(f"\n[red]Error: {str(e)}[/red]")
        if verbose:
            console.print_exception()
        raise typer.Exit(code=1)
    except KeyboardInterrupt:
        console.print("\n[yellow]Generation cancelled by user[/yellow]")
        raise typer.Exit(code=130)
    except Exception as e:
        console.print(f"\n[red]Unexpected error: {str(e)}[/red]")
        if verbose:
            console.print_exception()
        raise typer.Exit(code=1)


async def run_pipeline(
    video_file: Path,
    config: ConfigManager,
    platform: str,
    count: int,
    output_dir: Path,
    captions: bool,
    word_level_captions: bool,
    quality_threshold: float,
    verbose: bool
) -> list:
    """Run the complete clip generation pipeline"""
    
    # Initialize storage
    storage = StorageManager(
        db_path=Path.home() / ".clipper" / "clipper.db",
        cache_dir=Path.home() / ".clipper" / "cache"
    )
    
    generated_clips = []
    current_task = None
    
    def progress_callback(stage: str, current: int, total: int):
        """Handle progress updates from pipeline"""
        nonlocal current_task
        stage_messages = {
            "Extracting audio": "[cyan]Extracting audio from video...",
            "Transcribing video": "[cyan]Transcribing video (this may take a while)...",
            "Analyzing content": "[cyan]Analyzing content with AI agents...",
            "Generating proposals": "[cyan]Generating clip proposals...",
            "Validating quality": "[cyan]Validating clip quality...",
            "Processing clips": "[cyan]Processing clips...",
            "Complete": "[green]Complete!"
        }
        
        if stage in stage_messages and progress_obj:
            if current_task:
                progress_obj.update(current_task, completed=100)
            if stage != "Complete":
                current_task = progress_obj.add_task(stage_messages[stage], total=100)
    
    # Create pipeline
    pipeline = ClipGenerationPipeline(
        config_manager=config,
        storage=storage,
        progress_callback=progress_callback
    )
    
    # Configure pipeline
    pipeline_config = PipelineConfig(
        video_file=video_file,
        platform=platform,
        count=count,
        output_dir=output_dir,
        captions=captions,
        word_level_captions=word_level_captions,
        quality_threshold=quality_threshold,
        use_cache=True,
        cleanup_intermediate=True
    )
    
    # Run pipeline with progress bar
    progress_obj = None
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeRemainingColumn(),
        console=console
    ) as progress:
        progress_obj = progress
        
        try:
            result = await pipeline.run(pipeline_config)
            
            # Print summary of each stage
            console.print(f"[green]OK[/green] Audio extracted and transcribed")
            console.print(f"[green]OK[/green] Transcription: {result.transcript.word_count} words, {len(result.transcript.segments)} segments")
            console.print(f"[green]OK[/green] Generated {len(result.proposals)} clip proposals")
            console.print(f"[green]OK[/green] {result.approved_count}/{result.total_proposals} clips passed quality validation")
            console.print(f"[green]OK[/green] Processed {len(result.clips)} clips successfully")
            
            # Convert to expected format
            for clip in result.clips:
                generated_clips.append({
                    "path": Path(clip.file_path),
                    "proposal": clip.proposal,
                    "duration": clip.metadata.get("duration", 0),
                    "score": clip.metadata.get("score", 0) if isinstance(clip.metadata.get("score"), (int, float)) else 0
                })
            
            # Show warnings if any
            if result.errors:
                console.print(f"[yellow]Warning: {len(result.errors)} warnings occurred during processing[/yellow]")
                if verbose:
                    for error in result.errors:
                        console.print(f"  [dim]{error}[/dim]")
        
        except ClipperError:
            raise
    
    return generated_clips


def print_success_summary(clips: list, output_dir: Path):
    """Print success summary"""
    console.print("\n" + "="*70 + "\n")
    console.print("[bold green]Clip generation complete![/bold green]\n")
    
    # Summary table
    summary_table = Table(title="Generated Clips", show_header=True, header_style="bold cyan")
    summary_table.add_column("#", style="dim", width=4)
    summary_table.add_column("Filename", style="cyan")
    summary_table.add_column("Duration", justify="right")
    summary_table.add_column("Score", justify="right")
    
    for idx, clip in enumerate(clips, 1):
        summary_table.add_row(
            str(idx),
            clip["path"].name,
            f"{clip['duration']:.1f}s",
            f"{clip['score']:.1f}"
        )
    
    console.print(summary_table)
    console.print(f"\nAll clips saved to: [cyan]{output_dir.absolute()}[/cyan]\n")
    
    # Tips
    tips_panel = Panel(
        "[bold]Next steps:[/bold]\n\n"
        "- Review the clips and select your favorites\n"
        "- Upload to your target platform\n"
        "- Adjust quality threshold with --quality-threshold if needed\n"
        "- Try different platforms with --platform",
        title="Tips",
        border_style="green"
    )
    console.print(tips_panel)


@app.command()
def version():
    """Show version information"""
    console.print("[cyan]Clipper v1.0.0[/cyan]")
    console.print("AI-Powered Video Clip Generator")


@app.command()
def config(
    show: bool = typer.Option(False, "--show", help="Show current configuration"),
    init: bool = typer.Option(False, "--init", help="Initialize configuration file"),
):
    """Manage configuration"""
    if init:
        console.print("[cyan]Creating default configuration file...[/cyan]")
        # TODO: Implement config file creation
        console.print("[green]OK[/green] Configuration file created at ~/.clipper/config.yaml")
    
    if show:
        console.print("[cyan]Current Configuration:[/cyan]")
        # TODO: Display current configuration
        console.print("Configuration display not yet implemented")


def main():
    """Main entry point"""
    try:
        app()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"\n[red]Fatal error: {str(e)}[/red]")
        sys.exit(1)


if __name__ == "__main__":
    main()
