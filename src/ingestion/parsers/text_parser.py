"""
Text file parser for .txt and .md files.
Handles plain text and markdown with structure awareness.
"""
from typing import Dict, Any
import re
from pathlib import Path
from loguru import logger
from src.config import get_settings


class TextParser:
    """Parser for plain text and markdown files."""
    
    def __init__(self):
        """Initialize text parser."""
        self.settings = get_settings()
        self.preprocessing = self.settings.get('preprocessing', {})
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """Parse text or markdown file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            Dictionary with text content and metadata
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            # Try with different encoding
            try:
                with open(file_path, 'r', encoding='latin-1') as f:
                    content = f.read()
                logger.warning(f"File {file_path} decoded with latin-1 encoding")
            except Exception as e:
                logger.error(f"Failed to read file {file_path}: {e}")
                raise
        
        # Apply preprocessing
        if self.preprocessing.get('detect_toc', True):
            content = self._remove_toc(content)
        
        if self.preprocessing.get('remove_headers_footers', True):
            content = self._remove_headers_footers(content)
        
        # Extract metadata
        metadata = {
            'source': file_path.name,
            'file_type': file_path.suffix,
            'file_path': str(file_path),
        }
        
        # Detect if markdown
        if file_path.suffix == '.md':
            metadata['is_markdown'] = True
            # Extract title from first heading
            title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
            if title_match:
                metadata['title'] = title_match.group(1)
        
        return {
            'text': content.strip(),
            'metadata': metadata
        }
    
    def _remove_toc(self, text: str) -> str:
        """Remove table of contents if detected.
        
        Args:
            text: Input text
            
        Returns:
            Text with TOC removed
        """
        # Simple TOC detection - look for multiple lines with page numbers or dots
        toc_pattern = r'(?:Table of Contents|Contents|TOC)\s*\n(?:[\s\S]*?\.{3,}.*?\d+\s*\n){3,}'
        text = re.sub(toc_pattern, '', text, flags=re.IGNORECASE)
        return text
    
    def _remove_headers_footers(self, text: str) -> str:
        """Remove repetitive headers/footers.
        
        Args:
            text: Input text
            
        Returns:
            Text with headers/footers removed
        """
        lines = text.split('\n')
        
        if len(lines) < 5:
            return text
        
        # Detect repetitive patterns at the top (headers) or bottom (footers)
        # This is a simple heuristic - could be improved
        
        # Remove common page number patterns
        text = re.sub(r'\n\s*Page \d+\s*\n', '\n', text)
        text = re.sub(r'\n\s*\d+\s*\n', '\n', text)
        
        return text


def parse_text_file(file_path: str) -> Dict[str, Any]:
    """Convenience function to parse text file.
    
    Args:
        file_path: Path to file
        
    Returns:
        Parsed content and metadata
    """
    parser = TextParser()
    return parser.parse(file_path)
