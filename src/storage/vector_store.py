"""
Vector store implementation using ChromaDB.
Handles document storage, retrieval, and deduplication.
"""
from typing import List, Dict, Any, Optional
import hashlib
import chromadb
from chromadb.config import Settings as ChromaSettings
from loguru import logger
from datetime import datetime
from src.config import get_settings
from src.llm import get_ollama_client


class VectorStore:
    """ChromaDB-based vector store for document embeddings."""
    
    def __init__(self):
        """Initialize vector store."""
        settings = get_settings()
        self.persist_directory = str(settings.vector_store_path)
        self.collection_name = settings.collection_name
        self.enable_deduplication = settings.get('vector_store.enable_deduplication', True)
        
        # Initialize ChromaDB
        self.client = chromadb.Client(ChromaSettings(
            chroma_db_impl="duckdb+parquet",
            persist_directory=self.persist_directory
        ))
        
        # Get or create collection
        try:
            self.collection = self.client.get_collection(name=self.collection_name)
            logger.info(f"Loaded existing collection: {self.collection_name}")
        except Exception:
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"Created new collection: {self.collection_name}")
        
        # Initialize Ollama client for embeddings
        self.ollama_client = get_ollama_client()
    
    def _generate_hash(self, text: str) -> str:
        """Generate hash for content deduplication.
        
        Args:
            text: Text content
            
        Returns:
            SHA256 hash of the text
        """
        return hashlib.sha256(text.encode('utf-8')).hexdigest()
    
    def add_documents(
        self,
        texts: List[str],
        metadatas: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> int:
        """Add documents to the vector store.
        
        Args:
            texts: List of text chunks
            metadatas: List of metadata dicts for each chunk
            ids: Optional list of IDs (auto-generated if not provided)
            
        Returns:
            Number of documents added
        """
        if not texts:
            logger.warning("No documents to add")
            return 0
        
        # Generate embeddings
        logger.info(f"Generating embeddings for {len(texts)} chunks...")
        embeddings = self.ollama_client.get_embeddings(texts)
        
        # Generate IDs if not provided
        if ids is None:
            ids = [f"doc_{i}_{self._generate_hash(text)[:8]}" for i, text in enumerate(texts)]
        
        # Add content hashes to metadata for deduplication
        if self.enable_deduplication:
            for i, (text, metadata) in enumerate(zip(texts, metadatas)):
                metadata['content_hash'] = self._generate_hash(text)
                metadata['ingestion_date'] = datetime.now().isoformat()
        
        # Check for duplicates if deduplication is enabled
        if self.enable_deduplication:
            texts, metadatas, embeddings, ids = self._filter_duplicates(
                texts, metadatas, embeddings, ids
            )
        
        if not texts:
            logger.info("All documents were duplicates, skipping")
            return 0
        
        # Add to collection
        try:
            self.collection.add(
                documents=texts,
                metadatas=metadatas,
                embeddings=embeddings,
                ids=ids
            )
            logger.info(f"Added {len(texts)} documents to vector store")
            return len(texts)
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            raise
    
    def _filter_duplicates(
        self,
        texts: List[str],
        metadatas: List[Dict],
        embeddings: List[List[float]],
        ids: List[str]
    ) -> tuple:
        """Filter out duplicate documents based on content hash.
        
        Args:
            texts: List of texts
            metadatas: List of metadata
            embeddings: List of embeddings
            ids: List of IDs
            
        Returns:
            Tuple of filtered (texts, metadatas, embeddings, ids)
        """
        # Get existing hashes from the collection
        try:
            all_docs = self.collection.get(include=['metadatas'])
            existing_hashes = {
                meta.get('content_hash') 
                for meta in all_docs.get('metadatas', []) 
                if meta.get('content_hash')
            }
        except Exception:
            existing_hashes = set()
        
        # Filter out duplicates
        filtered_texts = []
        filtered_metadatas = []
        filtered_embeddings = []
        filtered_ids = []
        
        duplicates_count = 0
        for text, metadata, embedding, doc_id in zip(texts, metadatas, embeddings, ids):
            content_hash = metadata.get('content_hash')
            if content_hash not in existing_hashes:
                filtered_texts.append(text)
                filtered_metadatas.append(metadata)
                filtered_embeddings.append(embedding)
                filtered_ids.append(doc_id)
                existing_hashes.add(content_hash)
            else:
                duplicates_count += 1
        
        if duplicates_count > 0:
            logger.info(f"Filtered out {duplicates_count} duplicate chunks")
        
        return filtered_texts, filtered_metadatas, filtered_embeddings, filtered_ids
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        filter_dict: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar documents.
        
        Args:
            query: Search query
            top_k: Number of results to return
            filter_dict: Optional metadata filter
            
        Returns:
            List of search results with text, metadata, and scores
        """
        # Generate query embedding
        query_embedding = self.ollama_client.get_embeddings([query])[0]
        
        # Search collection
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=filter_dict
            )
            
            # Format results
            formatted_results = []
            if results['documents'] and len(results['documents']) > 0:
                for i in range(len(results['documents'][0])):
                    formatted_results.append({
                        'text': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                        'distance': results['distances'][0][i] if results['distances'] else 0.0,
                        'id': results['ids'][0][i] if results['ids'] else None
                    })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    def delete_by_source(self, source: str) -> int:
        """Delete all documents from a specific source.
        
        Args:
            source: Source filename to delete
            
        Returns:
            Number of documents deleted
        """
        try:
            # Get all documents from this source
            results = self.collection.get(
                where={"source": source},
                include=['metadatas']
            )
            
            if not results['ids']:
                logger.info(f"No documents found for source: {source}")
                return 0
            
            # Delete the documents
            self.collection.delete(ids=results['ids'])
            count = len(results['ids'])
            logger.info(f"Deleted {count} chunks from source: {source}")
            return count
            
        except Exception as e:
            logger.error(f"Failed to delete documents: {e}")
            raise
    
    def delete_by_ids(self, ids: List[str]) -> int:
        """Delete documents by their IDs.
        
        Args:
            ids: List of document IDs to delete
            
        Returns:
            Number of documents deleted
        """
        try:
            self.collection.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} documents")
            return len(ids)
        except Exception as e:
            logger.error(f"Failed to delete documents: {e}")
            raise
    
    def get_all_sources(self) -> List[str]:
        """Get list of all unique document sources.
        
        Returns:
            List of source filenames
        """
        try:
            all_docs = self.collection.get(include=['metadatas'])
            sources = set()
            
            for metadata in all_docs.get('metadatas', []):
                if 'source' in metadata:
                    sources.add(metadata['source'])
            
            return sorted(list(sources))
            
        except Exception as e:
            logger.error(f"Failed to get sources: {e}")
            return []
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store.
        
        Returns:
            Dictionary with statistics
        """
        try:
            all_docs = self.collection.get(include=['metadatas'])
            total_docs = len(all_docs['ids']) if all_docs['ids'] else 0
            
            # Count documents per source
            sources = {}
            for metadata in all_docs.get('metadatas', []):
                source = metadata.get('source', 'Unknown')
                sources[source] = sources.get(source, 0) + 1
            
            return {
                'total_chunks': total_docs,
                'unique_sources': len(sources),
                'sources': sources,
                'collection_name': self.collection_name
            }
            
        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            return {}
    
    def clear_all(self) -> bool:
        """Clear all documents from the collection.
        
        Returns:
            True if successful
        """
        try:
            # Delete the collection and recreate it
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("Cleared all documents from vector store")
            return True
        except Exception as e:
            logger.error(f"Failed to clear collection: {e}")
            return False


# Global vector store instance
_vector_store = None


def get_vector_store() -> VectorStore:
    """Get or create global vector store instance.
    
    Returns:
        VectorStore instance
    """
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
