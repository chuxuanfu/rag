"""
Microsoft Word document parser (.docx).
Extracts text from Word documents with basic formatting preserved.
"""
from typing import Dict, Any
from pathlib import Path
from loguru import logger

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    logger.warning("python-docx not available")


class DocxParser:
    """Parser for Microsoft Word documents."""
    
    def __init__(self):
        """Initialize DOCX parser."""
        if not DOCX_AVAILABLE:
            raise RuntimeError("python-docx is not installed. Install with: pip install python-docx")
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """Parse DOCX file.
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            Dictionary with text content and metadata
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if file_path.suffix.lower() not in ['.docx', '.doc']:
            raise ValueError(f"Not a Word document: {file_path}")
        
        try:
            return self._parse_docx(file_path)
        except Exception as e:
            logger.error(f"Failed to parse DOCX {file_path}: {e}")
            raise
    
    def _parse_docx(self, file_path: Path) -> Dict[str, Any]:
        """Parse DOCX file.
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            Parsed content and metadata
        """
        doc = Document(file_path)
        
        # Extract text from paragraphs
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)
        
        # Extract text from tables
        tables_text = []
        for table in doc.tables:
            table_data = []
            for row in table.rows:
                row_data = [cell.text.strip() for cell in row.cells]
                if any(row_data):  # Only add non-empty rows
                    table_data.append(" | ".join(row_data))
            if table_data:
                tables_text.append("\n".join(table_data))
        
        # Combine all text
        full_text = "\n\n".join(paragraphs)
        if tables_text:
            full_text += "\n\n" + "\n\n".join(tables_text)
        
        # Extract metadata
        metadata = {
            'source': file_path.name,
            'file_type': file_path.suffix,
            'file_path': str(file_path),
            'has_tables': len(doc.tables) > 0,
            'num_paragraphs': len(paragraphs),
            'num_tables': len(doc.tables),
        }
        
        # Try to get document properties
        try:
            core_properties = doc.core_properties
            if core_properties.title:
                metadata['title'] = core_properties.title
            if core_properties.author:
                metadata['author'] = core_properties.author
            if core_properties.created:
                metadata['created_date'] = str(core_properties.created)
        except Exception as e:
            logger.debug(f"Could not extract document properties: {e}")
        
        return {
            'text': full_text.strip(),
            'metadata': metadata
        }


def parse_docx_file(file_path: str) -> Dict[str, Any]:
    """Convenience function to parse DOCX file.
    
    Args:
        file_path: Path to DOCX file
        
    Returns:
        Parsed content and metadata
    """
    parser = DocxParser()
    return parser.parse(file_path)
