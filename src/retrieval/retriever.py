"""
Hybrid retrieval system combining vector similarity and keyword search.
Implements BM25 keyword search + vector similarity with configurable weights.
"""
from typing import List, Dict, Any, Optional
from loguru import logger
from rank_bm25 import BM25Okapi

from src.config import get_settings
from src.storage.vector_store import get_vector_store


class HybridRetriever:
    """Hybrid retriever combining vector and keyword search."""
    
    def __init__(self):
        """Initialize hybrid retriever."""
        self.settings = get_settings()
        self.vector_store = get_vector_store()
        
        self.hybrid_enabled = self.settings.get('retrieval.hybrid_search', True)
        self.vector_weight = self.settings.get('retrieval.hybrid_weights.vector', 0.7)
        self.keyword_weight = self.settings.get('retrieval.hybrid_weights.keyword', 0.3)
        self.top_k = self.settings.get('retrieval.top_k', 5)
        
        # BM25 index (built on demand)
        self.bm25 = None
        self.bm25_docs = None
        self.bm25_metadatas = None
    
    def _build_bm25_index(self):
        """Build BM25 index from all documents in vector store."""
        try:
            # Get all documents from vector store
            all_docs = self.vector_store.collection.get(include=['documents', 'metadatas'])
            
            if not all_docs['documents']:
                logger.warning("No documents in vector store for BM25 indexing")
                return
            
            # Tokenize documents for BM25
            tokenized_docs = [doc.lower().split() for doc in all_docs['documents']]
            
            # Build BM25 index
            self.bm25 = BM25Okapi(tokenized_docs)
            self.bm25_docs = all_docs['documents']
            self.bm25_metadatas = all_docs['metadatas']
            
            logger.info(f"Built BM25 index with {len(tokenized_docs)} documents")
            
        except Exception as e:
            logger.error(f"Failed to build BM25 index: {e}")
            self.bm25 = None
    
    def retrieve(
        self,
        query: str,
        top_k: int = None,
        filter_dict: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant documents using hybrid search.
        
        Args:
            query: Search query
            top_k: Number of results to return
            filter_dict: Optional metadata filter
            
        Returns:
            List of retrieved documents with scores
        """
        top_k = top_k or self.top_k
        
        if not self.hybrid_enabled:
            # Use pure vector search
            return self._vector_search(query, top_k, filter_dict)
        
        # Perform hybrid search
        return self._hybrid_search(query, top_k, filter_dict)
    
    def _vector_search(
        self,
        query: str,
        top_k: int,
        filter_dict: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """Perform vector similarity search.
        
        Args:
            query: Search query
            top_k: Number of results
            filter_dict: Optional metadata filter
            
        Returns:
            List of results
        """
        results = self.vector_store.search(query, top_k, filter_dict)
        
        # Convert distance to similarity score (cosine: 1 - distance)
        for result in results:
            result['score'] = 1 - result.get('distance', 0)
            result['source'] = 'vector'
        
        return results
    
    def _keyword_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """Perform BM25 keyword search.
        
        Args:
            query: Search query
            top_k: Number of results
            
        Returns:
            List of results
        """
        # Build index if not already built
        if self.bm25 is None:
            self._build_bm25_index()
        
        if self.bm25 is None:
            logger.warning("BM25 index unavailable, skipping keyword search")
            return []
        
        # Tokenize query
        tokenized_query = query.lower().split()
        
        # Get BM25 scores
        scores = self.bm25.get_scores(tokenized_query)
        
        # Get top k indices
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        
        # Format results
        results = []
        for idx in top_indices:
            if scores[idx] > 0:  # Only include non-zero scores
                results.append({
                    'text': self.bm25_docs[idx],
                    'metadata': self.bm25_metadatas[idx] if self.bm25_metadatas else {},
                    'score': float(scores[idx]),
                    'source': 'keyword'
                })
        
        return results
    
    def _hybrid_search(
        self,
        query: str,
        top_k: int,
        filter_dict: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """Perform hybrid search combining vector and keyword search.
        
        Args:
            query: Search query
            top_k: Number of results
            filter_dict: Optional metadata filter
            
        Returns:
            Combined and reranked results
        """
        # Get results from both methods
        vector_results = self._vector_search(query, top_k * 2, filter_dict)
        keyword_results = self._keyword_search(query, top_k * 2)
        
        # Combine and rerank
        combined = self._combine_results(vector_results, keyword_results)
        
        # Sort by combined score and return top k
        combined.sort(key=lambda x: x['score'], reverse=True)
        return combined[:top_k]
    
    def _combine_results(
        self,
        vector_results: List[Dict],
        keyword_results: List[Dict]
    ) -> List[Dict[str, Any]]:
        """Combine and rerank results from vector and keyword search.
        
        Args:
            vector_results: Results from vector search
            keyword_results: Results from keyword search
            
        Returns:
            Combined results with hybrid scores
        """
        # Normalize scores to 0-1 range
        def normalize_scores(results):
            if not results:
                return results
            max_score = max(r['score'] for r in results)
            min_score = min(r['score'] for r in results)
            if max_score == min_score:
                return results
            for r in results:
                r['normalized_score'] = (r['score'] - min_score) / (max_score - min_score)
            return results
        
        vector_results = normalize_scores(vector_results)
        keyword_results = normalize_scores(keyword_results)
        
        # Create a map of text -> combined result
        result_map = {}
        
        # Add vector results
        for result in vector_results:
            text = result['text']
            result_map[text] = {
                'text': text,
                'metadata': result['metadata'],
                'vector_score': result.get('normalized_score', result['score']),
                'keyword_score': 0.0,
                'sources': ['vector']
            }
        
        # Add/update with keyword results
        for result in keyword_results:
            text = result['text']
            if text in result_map:
                result_map[text]['keyword_score'] = result.get('normalized_score', result['score'])
                result_map[text]['sources'].append('keyword')
            else:
                result_map[text] = {
                    'text': text,
                    'metadata': result['metadata'],
                    'vector_score': 0.0,
                    'keyword_score': result.get('normalized_score', result['score']),
                    'sources': ['keyword']
                }
        
        # Calculate combined scores
        combined_results = []
        for text, data in result_map.items():
            combined_score = (
                self.vector_weight * data['vector_score'] +
                self.keyword_weight * data['keyword_score']
            )
            combined_results.append({
                'text': data['text'],
                'metadata': data['metadata'],
                'score': combined_score,
                'vector_score': data['vector_score'],
                'keyword_score': data['keyword_score'],
                'sources': data['sources']
            })
        
        return combined_results
    
    def rebuild_bm25_index(self):
        """Rebuild BM25 index (call after adding new documents)."""
        logger.info("Rebuilding BM25 index...")
        self._build_bm25_index()


# Global retriever instance
_retriever = None


def get_retriever() -> HybridRetriever:
    """Get or create global retriever instance.
    
    Returns:
        HybridRetriever instance
    """
    global _retriever
    if _retriever is None:
        _retriever = HybridRetriever()
    return _retriever
