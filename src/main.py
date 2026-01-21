"""
RAG Knowledge System - Main entry point.
"""
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.cli.commands import cli

if __name__ == '__main__':
    cli()
