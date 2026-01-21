"""
Web search integration for external information retrieval.
Uses DuckDuckGo search by default (no API key required).
"""
from typing import List, Dict, Any
from loguru import logger

try:
    from duckduckgo_search import DDGS
    DDGS_AVAILABLE = True
except ImportError:
    DDGS_AVAILABLE = False
    logger.warning("duckduckgo-search not available")

from src.config import get_settings


class WebSearch:
    """Web search integration."""
    
    def __init__(self):
        """Initialize web search."""
        self.settings = get_settings()
        self.enabled = self.settings.get('web_search.enabled', True)
        self.provider = self.settings.get('web_search.provider', 'duckduckgo')
        self.max_results = self.settings.get('web_search.max_results', 3)
        
        if not DDGS_AVAILABLE and self.enabled:
            logger.warning(
                "DuckDuckGo search not available. "
                "Install with: pip install duckduckgo-search"
            )
            self.enabled = False
    
    def search(self, query: str, max_results: int = None) -> List[Dict[str, Any]]:
        """Search the web for information.
        
        Args:
            query: Search query
            max_results: Maximum number of results (uses config default if None)
            
        Returns:
            List of search results with title, snippet, and URL
        """
        if not self.enabled:
            logger.warning("Web search is disabled")
            return []
        
        max_results = max_results or self.max_results
        
        try:
            return self._search_duckduckgo(query, max_results)
        except Exception as e:
            logger.error(f"Web search failed: {e}")
            return []
    
    def _search_duckduckgo(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Search using DuckDuckGo.
        
        Args:
            query: Search query
            max_results: Maximum results to return
            
        Returns:
            List of search results
        """
        if not DDGS_AVAILABLE:
            return []
        
        results = []
        
        try:
            with DDGS() as ddgs:
                search_results = ddgs.text(query, max_results=max_results)
                
                for result in search_results:
                    results.append({
                        'title': result.get('title', ''),
                        'snippet': result.get('body', ''),
                        'url': result.get('href', ''),
                    })
            
            logger.info(f"Web search found {len(results)} results for: {query}")
            return results
            
        except Exception as e:
            logger.error(f"DuckDuckGo search error: {e}")
            return []
    
    def should_trigger_search(self, query: str, retrieval_score: float = None) -> bool:
        """Determine if web search should be triggered.
        
        Args:
            query: User query
            retrieval_score: Similarity score from vector retrieval
            
        Returns:
            True if web search should be performed
        """
        if not self.enabled:
            return False
        
        # Temporal keywords that suggest need for current information
        temporal_keywords = [
            'latest', 'recent', 'current', 'today', 'now', 'new',
            'this year', 'this month', 'update', '2024', '2025', '2026'
        ]
        
        query_lower = query.lower()
        has_temporal = any(keyword in query_lower for keyword in temporal_keywords)
        
        # Trigger if query seems temporal
        if has_temporal and self.settings.get('query_classification.auto_web_search_for_temporal', True):
            logger.info("Triggering web search due to temporal keywords")
            return True
        
        # Trigger if retrieval score is low
        if retrieval_score is not None:
            threshold = self.settings.get('web_search.confidence_threshold', 0.6)
            trigger_on_low = self.settings.get('web_search.trigger_on_low_confidence', True)
            
            if trigger_on_low and retrieval_score < threshold:
                logger.info(f"Triggering web search due to low confidence: {retrieval_score:.2f}")
                return True
        
        return False


# Global web search instance
_web_search = None


def get_web_search() -> WebSearch:
    """Get or create global web search instance.
    
    Returns:
        WebSearch instance
    """
    global _web_search
    if _web_search is None:
        _web_search = WebSearch()
    return _web_search
