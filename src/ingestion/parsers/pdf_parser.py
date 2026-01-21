"""
PDF parser with layout preservation.
Supports text extraction from PDF files.
"""
from typing import Dict, Any, List
from pathlib import Path
from loguru import logger

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False
    logger.warning("pdfplumber not available, falling back to PyPDF2")

try:
    import PyPDF2
    PYPDF2_AVAILABLE = True
except ImportError:
    PYPDF2_AVAILABLE = False


class PDFParser:
    """Parser for PDF files."""
    
    def __init__(self):
        """Initialize PDF parser."""
        if not PDFPLUMBER_AVAILABLE and not PYPDF2_AVAILABLE:
            raise RuntimeError("No PDF parsing library available. Install pdfplumber or PyPDF2.")
    
    def parse(self, file_path: str) -> Dict[str, Any]:
        """Parse PDF file.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Dictionary with text content and metadata
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if not file_path.suffix.lower() == '.pdf':
            raise ValueError(f"Not a PDF file: {file_path}")
        
        try:
            if PDFPLUMBER_AVAILABLE:
                return self._parse_with_pdfplumber(file_path)
            else:
                return self._parse_with_pypdf2(file_path)
        except Exception as e:
            logger.error(f"Failed to parse PDF {file_path}: {e}")
            raise
    
    def _parse_with_pdfplumber(self, file_path: Path) -> Dict[str, Any]:
        """Parse PDF using pdfplumber (preferred method).
        
        Args:
            file_path: Path to PDF
            
        Returns:
            Parsed content and metadata
        """
        full_text = ""
        pages_content = []
        
        with pdfplumber.open(file_path) as pdf:
            metadata = {
                'source': file_path.name,
                'file_type': '.pdf',
                'file_path': str(file_path),
                'total_pages': len(pdf.pages),
            }
            
            # Extract PDF metadata if available
            if pdf.metadata:
                if pdf.metadata.get('Title'):
                    metadata['title'] = pdf.metadata['Title']
                if pdf.metadata.get('Author'):
                    metadata['author'] = pdf.metadata['Author']
            
            for i, page in enumerate(pdf.pages, 1):
                try:
                    text = page.extract_text()
                    if text:
                        pages_content.append({
                            'page_number': i,
                            'text': text
                        })
                        full_text += f"\n\n--- Page {i} ---\n\n{text}"
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {i}: {e}")
        
        return {
            'text': full_text.strip(),
            'metadata': metadata,
            'pages': pages_content
        }
    
    def _parse_with_pypdf2(self, file_path: Path) -> Dict[str, Any]:
        """Parse PDF using PyPDF2 (fallback method).
        
        Args:
            file_path: Path to PDF
            
        Returns:
            Parsed content and metadata
        """
        full_text = ""
        pages_content = []
        
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            metadata = {
                'source': file_path.name,
                'file_type': '.pdf',
                'file_path': str(file_path),
                'total_pages': len(pdf_reader.pages),
            }
            
            # Extract PDF metadata
            if pdf_reader.metadata:
                if pdf_reader.metadata.get('/Title'):
                    metadata['title'] = pdf_reader.metadata['/Title']
                if pdf_reader.metadata.get('/Author'):
                    metadata['author'] = pdf_reader.metadata['/Author']
            
            for i, page in enumerate(pdf_reader.pages, 1):
                try:
                    text = page.extract_text()
                    if text:
                        pages_content.append({
                            'page_number': i,
                            'text': text
                        })
                        full_text += f"\n\n--- Page {i} ---\n\n{text}"
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {i}: {e}")
        
        return {
            'text': full_text.strip(),
            'metadata': metadata,
            'pages': pages_content
        }
    
    def parse_by_pages(self, file_path: str) -> List[Dict[str, Any]]:
        """Parse PDF and return content organized by pages.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            List of page dictionaries
        """
        result = self.parse(file_path)
        base_metadata = result['metadata']
        
        pages_with_metadata = []
        for page_content in result.get('pages', []):
            page_metadata = base_metadata.copy()
            page_metadata['page_number'] = page_content['page_number']
            
            pages_with_metadata.append({
                'text': page_content['text'],
                'metadata': page_metadata
            })
        
        return pages_with_metadata


def parse_pdf_file(file_path: str) -> Dict[str, Any]:
    """Convenience function to parse PDF file.
    
    Args:
        file_path: Path to PDF file
        
    Returns:
        Parsed content and metadata
    """
    parser = PDFParser()
    return parser.parse(file_path)
