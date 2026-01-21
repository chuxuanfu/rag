"""
Text chunking strategies for document processing.
Implements structure-aware chunking with configurable sizes.
"""
from typing import List, Dict, Any
import re
import tiktoken
from loguru import logger
from src.config import get_settings


class TextChunker:
    """Text chunking with structure awareness."""
    
    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        """Initialize text chunker.
        
        Args:
            chunk_size: Size of chunks in tokens (uses config default if None)
            chunk_overlap: Overlap between chunks in tokens
        """
        settings = get_settings()
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap
        self.strategy = settings.get('chunking.strategy', 'structure_aware')
        
        # Initialize tokenizer for accurate token counting
        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        except Exception:
            logger.warning("Failed to load tiktoken, using approximate token counting")
            self.tokenizer = None
    
    def _count_tokens(self, text: str) -> int:
        """Count tokens in text.
        
        Args:
            text: Text to count
            
        Returns:
            Number of tokens
        """
        if self.tokenizer:
            return len(self.tokenizer.encode(text))
        else:
            # Approximate: 1 token ≈ 4 characters
            return len(text) // 4
    
    def _split_by_tokens(self, text: str, max_tokens: int) -> List[str]:
        """Split text to not exceed max tokens.
        
        Args:
            text: Text to split
            max_tokens: Maximum tokens per chunk
            
        Returns:
            List of text chunks
        """
        if self._count_tokens(text) <= max_tokens:
            return [text]
        
        # Split by sentences first
        sentences = re.split(r'([.!?]+\s+)', text)
        
        chunks = []
        current_chunk = ""
        
        for i in range(0, len(sentences), 2):
            sentence = sentences[i]
            separator = sentences[i + 1] if i + 1 < len(sentences) else ""
            full_sentence = sentence + separator
            
            # Check if adding this sentence exceeds the limit
            test_chunk = current_chunk + full_sentence
            if self._count_tokens(test_chunk) > max_tokens:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = full_sentence
            else:
                current_chunk = test_chunk
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def chunk_text(self, text: str, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Chunk text using the configured strategy.
        
        Args:
            text: Text to chunk
            metadata: Optional metadata to include with each chunk
            
        Returns:
            List of chunk dictionaries with text and metadata
        """
        if not text or not text.strip():
            return []
        
        metadata = metadata or {}
        
        if self.strategy == 'structure_aware':
            return self._structure_aware_chunking(text, metadata)
        elif self.strategy == 'recursive':
            return self._recursive_chunking(text, metadata)
        else:
            return self._fixed_size_chunking(text, metadata)
    
    def _structure_aware_chunking(self, text: str, metadata: Dict) -> List[Dict]:
        """Chunk text while respecting structure (headings, paragraphs, code blocks).
        
        Args:
            text: Text to chunk
            metadata: Metadata for chunks
            
        Returns:
            List of chunks
        """
        chunks = []
        
        # Detect and preserve code blocks
        code_block_pattern = r'```[\s\S]*?```|`[^`]+`'
        text_parts = []
        last_end = 0
        
        for match in re.finditer(code_block_pattern, text):
            # Add text before code block
            if match.start() > last_end:
                text_parts.append(('text', text[last_end:match.start()]))
            # Add code block
            text_parts.append(('code', match.group()))
            last_end = match.end()
        
        # Add remaining text
        if last_end < len(text):
            text_parts.append(('text', text[last_end:]))
        
        # Process each part
        current_chunk = ""
        current_tokens = 0
        
        for part_type, content in text_parts:
            content_tokens = self._count_tokens(content)
            
            if part_type == 'code':
                # Code blocks should be kept intact if possible
                if content_tokens > self.chunk_size:
                    # If code block is too large, split it
                    if current_chunk:
                        chunks.append({'text': current_chunk.strip(), 'metadata': metadata.copy()})
                        current_chunk = ""
                        current_tokens = 0
                    
                    # Split the large code block
                    code_chunks = self._split_by_tokens(content, self.chunk_size)
                    for code_chunk in code_chunks:
                        chunks.append({'text': code_chunk, 'metadata': {**metadata, 'contains_code': True}})
                else:
                    # Check if adding code block exceeds limit
                    if current_tokens + content_tokens > self.chunk_size and current_chunk:
                        chunks.append({'text': current_chunk.strip(), 'metadata': metadata.copy()})
                        current_chunk = content
                        current_tokens = content_tokens
                    else:
                        current_chunk += content
                        current_tokens += content_tokens
            else:
                # Regular text - split by paragraphs
                paragraphs = content.split('\n\n')
                
                for para in paragraphs:
                    if not para.strip():
                        continue
                    
                    para_tokens = self._count_tokens(para)
                    
                    # Check if paragraph itself is too large
                    if para_tokens > self.chunk_size:
                        if current_chunk:
                            chunks.append({'text': current_chunk.strip(), 'metadata': metadata.copy()})
                            current_chunk = ""
                            current_tokens = 0
                        
                        # Split large paragraph
                        para_chunks = self._split_by_tokens(para, self.chunk_size)
                        for para_chunk in para_chunks:
                            chunks.append({'text': para_chunk, 'metadata': metadata.copy()})
                    else:
                        # Try to add paragraph to current chunk
                        if current_tokens + para_tokens > self.chunk_size and current_chunk:
                            chunks.append({'text': current_chunk.strip(), 'metadata': metadata.copy()})
                            current_chunk = para + "\n\n"
                            current_tokens = para_tokens
                        else:
                            current_chunk += para + "\n\n"
                            current_tokens += para_tokens
        
        # Add any remaining content
        if current_chunk.strip():
            chunks.append({'text': current_chunk.strip(), 'metadata': metadata.copy()})
        
        # Add chunk IDs
        for i, chunk in enumerate(chunks):
            chunk['metadata']['chunk_id'] = i
            chunk['metadata']['total_chunks'] = len(chunks)
        
        return chunks
    
    def _recursive_chunking(self, text: str, metadata: Dict) -> List[Dict]:
        """Recursively chunk text by different separators.
        
        Args:
            text: Text to chunk
            metadata: Metadata for chunks
            
        Returns:
            List of chunks
        """
        separators = ['\n\n', '\n', '. ', ' ']
        return self._recursive_split(text, separators, metadata)
    
    def _recursive_split(self, text: str, separators: List[str], metadata: Dict) -> List[Dict]:
        """Recursively split text using different separators.
        
        Args:
            text: Text to split
            separators: List of separators to try
            metadata: Metadata for chunks
            
        Returns:
            List of chunks
        """
        if not separators or self._count_tokens(text) <= self.chunk_size:
            return [{'text': text, 'metadata': metadata.copy()}]
        
        separator = separators[0]
        remaining_separators = separators[1:]
        
        splits = text.split(separator)
        chunks = []
        current_chunk = ""
        
        for split in splits:
            test_chunk = current_chunk + separator + split if current_chunk else split
            
            if self._count_tokens(test_chunk) <= self.chunk_size:
                current_chunk = test_chunk
            else:
                if current_chunk:
                    chunks.append({'text': current_chunk, 'metadata': metadata.copy()})
                
                # If split is still too large, use next separator
                if self._count_tokens(split) > self.chunk_size:
                    sub_chunks = self._recursive_split(split, remaining_separators, metadata)
                    chunks.extend(sub_chunks)
                    current_chunk = ""
                else:
                    current_chunk = split
        
        if current_chunk:
            chunks.append({'text': current_chunk, 'metadata': metadata.copy()})
        
        return chunks
    
    def _fixed_size_chunking(self, text: str, metadata: Dict) -> List[Dict]:
        """Simple fixed-size chunking with overlap.
        
        Args:
            text: Text to chunk
            metadata: Metadata for chunks
            
        Returns:
            List of chunks
        """
        chunks = []
        words = text.split()
        
        # Approximate words per chunk (assuming 1 token ≈ 0.75 words)
        words_per_chunk = int(self.chunk_size * 0.75)
        overlap_words = int(self.chunk_overlap * 0.75)
        
        i = 0
        while i < len(words):
            chunk_words = words[i:i + words_per_chunk]
            chunk_text = ' '.join(chunk_words)
            chunks.append({'text': chunk_text, 'metadata': metadata.copy()})
            i += words_per_chunk - overlap_words
        
        return chunks


# Global chunker instance
_chunker = None


def get_chunker() -> TextChunker:
    """Get or create global text chunker instance.
    
    Returns:
        TextChunker instance
    """
    global _chunker
    if _chunker is None:
        _chunker = TextChunker()
    return _chunker
