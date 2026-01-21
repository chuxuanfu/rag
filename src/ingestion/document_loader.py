"""
Document loader with batch processing support.
Orchestrates document parsing, chunking, and ingestion into vector store.
"""
from typing import List, Dict, Any, Optional
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from loguru import logger
from tqdm import tqdm

from src.config import get_settings
from src.ingestion.parsers import (
    parse_text_file, parse_pdf_file, parse_docx_file, parse_image_file
)
from src.ingestion.chunker import get_chunker
from src.storage.vector_store import get_vector_store


class DocumentLoader:
    """Main document loader with batch processing."""
    
    # Supported file extensions mapped to parsers
    SUPPORTED_EXTENSIONS = {
        '.txt': parse_text_file,
        '.md': parse_text_file,
        '.pdf': parse_pdf_file,
        '.docx': parse_docx_file,
        '.doc': parse_docx_file,
        '.png': parse_image_file,
        '.jpg': parse_image_file,
        '.jpeg': parse_image_file,
    }
    
    def __init__(self):
        """Initialize document loader."""
        self.settings = get_settings()
        self.chunker = get_chunker()
        self.vector_store = get_vector_store()
        
        # Batch processing settings
        self.batch_enabled = self.settings.get('batch_processing.enabled', True)
        self.max_workers = self.settings.get('batch_processing.max_workers', 4)
        self.batch_size = self.settings.get('batch_processing.batch_size', 10)
    
    def load_document(self, file_path: str) -> Dict[str, Any]:
        """Load and process a single document.
        
        Args:
            file_path: Path to the document
            
        Returns:
            Processing result with statistics
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Check if file type is supported
        ext = file_path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type: {ext}. "
                f"Supported types: {list(self.SUPPORTED_EXTENSIONS.keys())}"
            )
        
        logger.info(f"Processing document: {file_path.name}")
        
        try:
            # Parse document
            parser = self.SUPPORTED_EXTENSIONS[ext]
            parsed = parser(str(file_path))
            
            # Check if document is empty
            if not parsed['text'] or not parsed['text'].strip():
                logger.warning(f"Document is empty: {file_path.name}")
                return {
                    'success': False,
                    'file': str(file_path),
                    'error': 'Empty document',
                    'chunks_added': 0
                }
            
            # Chunk text
            chunks = self.chunker.chunk_text(parsed['text'], parsed['metadata'])
            
            if not chunks:
                logger.warning(f"No chunks generated for: {file_path.name}")
                return {
                    'success': False,
                    'file': str(file_path),
                    'error': 'No chunks generated',
                    'chunks_added': 0
                }
            
            # Prepare for vector store
            texts = [chunk['text'] for chunk in chunks]
            metadatas = [chunk['metadata'] for chunk in chunks]
            
            # Add to vector store
            num_added = self.vector_store.add_documents(texts, metadatas)
            
            logger.info(f"Successfully processed {file_path.name}: {num_added} chunks added")
            
            return {
                'success': True,
                'file': str(file_path),
                'chunks_added': num_added,
                'total_chunks': len(chunks)
            }
            
        except Exception as e:
            logger.error(f"Failed to process {file_path.name}: {e}")
            return {
                'success': False,
                'file': str(file_path),
                'error': str(e),
                'chunks_added': 0
            }
    
    def load_directory(self, directory_path: str, recursive: bool = True) -> Dict[str, Any]:
        """Load all supported documents from a directory.
        
        Args:
            directory_path: Path to directory
            recursive: Whether to search recursively
            
        Returns:
            Processing summary with statistics
        """
        directory_path = Path(directory_path)
        
        if not directory_path.exists() or not directory_path.is_dir():
            raise ValueError(f"Invalid directory: {directory_path}")
        
        # Find all supported files
        files = []
        if recursive:
            for ext in self.SUPPORTED_EXTENSIONS.keys():
                files.extend(directory_path.rglob(f"*{ext}"))
        else:
            for ext in self.SUPPORTED_EXTENSIONS.keys():
                files.extend(directory_path.glob(f"*{ext}"))
        
        if not files:
            logger.warning(f"No supported documents found in {directory_path}")
            return {
                'total_files': 0,
                'successful': 0,
                'failed': 0,
                'total_chunks': 0,
                'results': []
            }
        
        logger.info(f"Found {len(files)} documents to process")
        
        # Process files
        if self.batch_enabled and len(files) > 1:
            results = self._batch_process_files(files)
        else:
            results = self._sequential_process_files(files)
        
        # Summarize results
        successful = sum(1 for r in results if r['success'])
        failed = sum(1 for r in results if not r['success'])
        total_chunks = sum(r.get('chunks_added', 0) for r in results)
        
        summary = {
            'total_files': len(files),
            'successful': successful,
            'failed': failed,
            'total_chunks': total_chunks,
            'results': results
        }
        
        logger.info(
            f"Processing complete: {successful}/{len(files)} successful, "
            f"{total_chunks} chunks added"
        )
        
        return summary
    
    def _sequential_process_files(self, files: List[Path]) -> List[Dict[str, Any]]:
        """Process files sequentially.
        
        Args:
            files: List of file paths
            
        Returns:
            List of processing results
        """
        results = []
        for file_path in tqdm(files, desc="Processing documents"):
            result = self.load_document(str(file_path))
            results.append(result)
        return results
    
    def _batch_process_files(self, files: List[Path]) -> List[Dict[str, Any]]:
        """Process files in parallel batches.
        
        Args:
            files: List of file paths
            
        Returns:
            List of processing results
        """
        results = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_file = {
                executor.submit(self.load_document, str(file_path)): file_path
                for file_path in files
            }
            
            # Collect results with progress bar
            with tqdm(total=len(files), desc="Processing documents") as pbar:
                for future in as_completed(future_to_file):
                    try:
                        result = future.result()
                        results.append(result)
                    except Exception as e:
                        file_path = future_to_file[future]
                        logger.error(f"Unexpected error processing {file_path}: {e}")
                        results.append({
                            'success': False,
                            'file': str(file_path),
                            'error': f"Unexpected error: {e}",
                            'chunks_added': 0
                        })
                    finally:
                        pbar.update(1)
        
        return results
    
    def load_files(self, file_paths: List[str]) -> Dict[str, Any]:
        """Load multiple specific files.
        
        Args:
            file_paths: List of file paths to process
            
        Returns:
            Processing summary
        """
        files = [Path(fp) for fp in file_paths if Path(fp).exists()]
        
        if not files:
            logger.warning("No valid files provided")
            return {
                'total_files': 0,
                'successful': 0,
                'failed': 0,
                'total_chunks': 0,
                'results': []
            }
        
        logger.info(f"Processing {len(files)} files")
        
        # Process files
        if self.batch_enabled and len(files) > 1:
            results = self._batch_process_files(files)
        else:
            results = self._sequential_process_files(files)
        
        # Summarize
        successful = sum(1 for r in results if r['success'])
        failed = sum(1 for r in results if not r['success'])
        total_chunks = sum(r.get('chunks_added', 0) for r in results)
        
        return {
            'total_files': len(files),
            'successful': successful,
            'failed': failed,
            'total_chunks': total_chunks,
            'results': results
        }
    
    @staticmethod
    def is_supported(file_path: str) -> bool:
        """Check if file type is supported.
        
        Args:
            file_path: Path to file
            
        Returns:
            True if supported, False otherwise
        """
        ext = Path(file_path).suffix.lower()
        return ext in DocumentLoader.SUPPORTED_EXTENSIONS
    
    @staticmethod
    def get_supported_extensions() -> List[str]:
        """Get list of supported file extensions.
        
        Returns:
            List of supported extensions
        """
        return list(DocumentLoader.SUPPORTED_EXTENSIONS.keys())


# Global document loader instance
_document_loader = None


def get_document_loader() -> DocumentLoader:
    """Get or create global document loader instance.
    
    Returns:
        DocumentLoader instance
    """
    global _document_loader
    if _document_loader is None:
        _document_loader = DocumentLoader()
    return _document_loader
