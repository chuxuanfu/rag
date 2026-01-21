"""
CLI interface for RAG Knowledge System.
Provides commands for document ingestion and querying.
"""
import click
from rich.console import Console
from rich.table import Table
from rich.markdown import Markdown
from pathlib import Path
from loguru import logger
import sys

from src.config import get_settings
from src.ingestion.document_loader import get_document_loader
from src.retrieval.query_engine import get_query_engine
from src.storage.vector_store import get_vector_store

console = Console()


@click.group()
@click.option('--config', type=str, help='Path to config file')
def cli(config):
    """RAG Knowledge System - Local AI-powered document understanding."""
    # Setup logging
    settings = get_settings(config)
    logger.remove()
    
    if settings.get('logging.console', True):
        logger.add(sys.stderr, level=settings.log_level)
    
    if settings.get('logging.file'):
        logger.add(
            settings.log_file,
            level=settings.log_level,
            rotation="10 MB"
        )


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--recursive/--no-recursive', default=True, help='Search recursively in directories')
def ingest(path, recursive):
    """Ingest documents into the knowledge base."""
    console.print(f"[bold blue]Ingesting documents from:[/bold blue] {path}")
    
    loader = get_document_loader()
    path_obj = Path(path)
    
    try:
        if path_obj.is_file():
            result = loader.load_document(str(path))
            if result['success']:
                console.print(f"[green]✓[/green] Successfully ingested: {result['chunks_added']} chunks")
            else:
                console.print(f"[red]✗[/red] Failed: {result.get('error', 'Unknown error')}")
        else:
            result = loader.load_directory(str(path), recursive=recursive)
            
            # Display results table
            table = Table(title="Ingestion Results")
            table.add_column("Metric", style="cyan")
            table.add_column("Value", style="green")
            
            table.add_row("Total Files", str(result['total_files']))
            table.add_row("Successful", str(result['successful']))
            table.add_row("Failed", str(result['failed']))
            table.add_row("Total Chunks", str(result['total_chunks']))
            
            console.print(table)
            
            # Show failures if any
            failures = [r for r in result['results'] if not r['success']]
            if failures:
                console.print("\n[yellow]Failed files:[/yellow]")
                for fail in failures:
                    console.print(f"  • {fail['file']}: {fail.get('error', 'Unknown')}")
    
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        logger.error(f"Ingestion failed: {e}")


@cli.command()
@click.argument('question')
@click.option('--web/--no-web', default=None, help='Force web search on/off')
@click.option('--no-memory', is_flag=True, help='Disable conversational memory')
def query(question, web, no_memory):
    """Ask a question to the knowledge base."""
    query_engine = get_query_engine()
    
    console.print(f"\n[bold cyan]Question:[/bold cyan] {question}\n")
    
    try:
        result = query_engine.query(
            question,
            use_memory=not no_memory,
            force_web_search=web if web is not None else False
        )
        
        # Display answer
        console.print("[bold green]Answer:[/bold green]")
        console.print(Markdown(result['answer']))
        
        # Display sources
        if result['sources']:
            console.print(f"\n[bold blue]Sources ({len(result['sources'])}):[/bold blue]")
            for i, source in enumerate(result['sources'], 1):
                source_str = f"{i}. {source['source']}"
                if source.get('page'):
                    source_str += f" (page {source['page']})"
                source_str += f" - score: {source['score']:.3f}"
                console.print(f"  {source_str}")
        
        # Display web results if used
        if result.get('used_web_search') and result.get('web_results'):
            console.print(f"\n[bold yellow]Web Search Results:[/bold yellow]")
            for i, web_result in enumerate(result['web_results'], 1):
                console.print(f"  {i}. {web_result['title']}")
                console.print(f"     {web_result['url']}")
        
        # Display metadata
        console.print(f"\n[dim]Query type: {result['query_type']} | "
                     f"Retrieval score: {result['retrieval_score']:.3f}[/dim]")
    
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        logger.error(f"Query failed: {e}")


@cli.command()
def list_docs():
    """List all documents in the knowledge base."""
    vector_store = get_vector_store()
    
    try:
        sources = vector_store.get_all_sources()
        
        if not sources:
            console.print("[yellow]No documents in knowledge base[/yellow]")
            return
        
        table = Table(title="Documents in Knowledge Base")
        table.add_column("#", style="cyan")
        table.add_column("Document", style="green")
        
        for i, source in enumerate(sources, 1):
            table.add_row(str(i), source)
        
        console.print(table)
        console.print(f"\n[bold]Total:[/bold] {len(sources)} documents")
    
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")


@cli.command()
def stats():
    """Show knowledge base statistics."""
    vector_store = get_vector_store()
    
    try:
        stats = vector_store.get_stats()
        
        table = Table(title="Knowledge Base Statistics")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")
        
        table.add_row("Total Chunks", str(stats.get('total_chunks', 0)))
        table.add_row("Unique Sources", str(stats.get('unique_sources', 0)))
        table.add_row("Collection Name", stats.get('collection_name', 'N/A'))
        
        console.print(table)
        
        # Show per-source stats
        if stats.get('sources'):
            console.print("\n[bold]Chunks per Source:[/bold]")
            for source, count in sorted(stats['sources'].items(), key=lambda x: x[1], reverse=True):
                console.print(f"  • {source}: {count} chunks")
    
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")


@cli.command()
@click.argument('source')
@click.confirmation_option(prompt='Are you sure you want to delete this document?')
def delete(source):
    """Delete a document from the knowledge base."""
    vector_store = get_vector_store()
    
    try:
        count = vector_store.delete_by_source(source)
        
        if count > 0:
            console.print(f"[green]✓[/green] Deleted {count} chunks from: {source}")
        else:
            console.print(f"[yellow]No document found with source: {source}[/yellow]")
    
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")


@cli.command()
@click.confirmation_option(prompt='Are you sure you want to clear the entire knowledge base?')
def clear():
    """Clear all documents from the knowledge base."""
    vector_store = get_vector_store()
    
    try:
        if vector_store.clear_all():
            console.print("[green]✓[/green] Knowledge base cleared successfully")
        else:
            console.print("[red]Failed to clear knowledge base[/red]")
    
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")


@cli.command()
def interactive():
    """Start interactive query session."""
    query_engine = get_query_engine()
    
    console.print("[bold green]RAG Knowledge System - Interactive Mode[/bold green]")
    console.print("Type 'exit' or 'quit' to end the session")
    console.print("Type 'clear' to clear conversation history\n")
    
    while True:
        try:
            question = console.input("[bold cyan]Question:[/bold cyan] ")
            
            if question.lower() in ['exit', 'quit']:
                console.print("[yellow]Goodbye![/yellow]")
                break
            
            if question.lower() == 'clear':
                query_engine.clear_memory()
                console.print("[green]Conversation history cleared[/green]\n")
                continue
            
            if not question.strip():
                continue
            
            result = query_engine.query(question)
            
            console.print(f"\n[bold green]Answer:[/bold green]")
            console.print(Markdown(result['answer']))
            
            if result['sources']:
                console.print(f"\n[dim]Sources: {', '.join(s['source'] for s in result['sources'][:3])}[/dim]")
            
            console.print()
        
        except KeyboardInterrupt:
            console.print("\n[yellow]Goodbye![/yellow]")
            break
        except Exception as e:
            console.print(f"[red]Error:[/red] {e}\n")


@cli.command()
@click.option('--key', type=str, help='Config key to show/set (dot notation)')
@click.option('--value', type=str, help='Value to set')
def config(key, value):
    """View or modify configuration."""
    settings = get_settings()
    
    if not key:
        # Show all config
        console.print("[bold]Current Configuration:[/bold]")
        console.print(settings.config)
        return
    
    if value is None:
        # Show specific value
        val = settings.get(key)
        console.print(f"{key} = {val}")
    else:
        # Set value
        settings.set(key, value)
        settings.save()
        console.print(f"[green]✓[/green] Set {key} = {value}")


if __name__ == '__main__':
    cli()
