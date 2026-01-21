"""
Query engine with RAG, conversational memory, and web search.
Main interface for answering user queries using the knowledge base.
"""
from typing import List, Dict, Any, Optional
from collections import deque
from loguru import logger

from src.config import get_settings
from src.retrieval.retriever import get_retriever
from src.llm import get_ollama_client, PromptTemplates
from src.search.web_search import get_web_search


class QueryEngine:
    """Main query engine for RAG system."""
    
    def __init__(self):
        """Initialize query engine."""
        self.settings = get_settings()
        self.retriever = get_retriever()
        self.llm = get_ollama_client()
        self.web_search = get_web_search()
        
        # Conversational memory
        self.memory_enabled = self.settings.get('conversational_memory.enabled', True)
        self.max_exchanges = self.settings.get('conversational_memory.max_exchanges', 10)
        self.conversation_history = deque(maxlen=self.max_exchanges)
        
        # Query classification
        self.classify_queries = self.settings.get('query_classification.enabled', True)
    
    def query(
        self,
        question: str,
        use_memory: bool = True,
        force_web_search: bool = False
    ) -> Dict[str, Any]:
        """Answer a question using RAG.
        
        Args:
            question: User's question
            use_memory: Whether to use conversational memory
            force_web_search: Force web search even if not auto-triggered
            
        Returns:
            Dictionary with answer, sources, and metadata
        """
        logger.info(f"Processing query: {question}")
        
        # Retrieve relevant context
        retrieved_docs = self.retriever.retrieve(question)
        
        # Calculate average retrieval score
        avg_score = (
            sum(doc.get('score', 0) for doc in retrieved_docs) / len(retrieved_docs)
            if retrieved_docs else 0
        )
        
        # Classify query type if enabled
        query_type = 'default'
        if self.classify_queries:
            query_type = self._classify_query(question)
        
        # Determine if web search needed
        web_results = []
        if force_web_search or self.web_search.should_trigger_search(question, avg_score):
            logger.info("Performing web search")
            web_results = self.web_search.search(question)
        
        # Get conversation history if enabled
        history = []
        if use_memory and self.memory_enabled:
            history = list(self.conversation_history)
        
        # Generate response
        system_msg, prompt = PromptTemplates.get_prompt(
            question=question,
            context_chunks=retrieved_docs,
            conversation_history=history,
            web_results=web_results,
            query_type=query_type
        )
        
        try:
            answer = self.llm.chat(
                prompt=prompt,
                system_message=system_msg
            )
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            answer = f"I encountered an error while generating a response: {e}"
        
        # Store in conversation history
        if use_memory and self.memory_enabled:
            self.conversation_history.append({
                'question': question,
                'answer': answer
            })
        
        # Prepare response
        response = {
            'answer': answer,
            'sources': self._format_sources(retrieved_docs),
            'web_results': web_results if web_results else None,
            'query_type': query_type,
            'retrieval_score': avg_score,
            'num_sources': len(retrieved_docs),
            'used_web_search': bool(web_results)
        }
        
        logger.info(f"Query completed. Used {len(retrieved_docs)} sources, web_search={bool(web_results)}")
        
        return response
    
    def _classify_query(self, question: str) -> str:
        """Classify the type of query.
        
        Args:
            question: User's question
            
        Returns:
            Query type: 'factual', 'analytical', 'comparison', 'temporal', or 'default'
        """
        question_lower = question.lower()
        
        # Comparison indicators
        comparison_words = ['compare', 'difference', 'versus', 'vs', 'better', 'contrast']
        if any(word in question_lower for word in comparison_words):
            return 'comparison'
        
        # Analytical indicators
        analytical_words = ['why', 'how', 'explain', 'analyze', 'relationship', 'impact']
        if any(word in question_lower for word in analytical_words):
            return 'analytical'
        
        # Temporal indicators
        temporal_words = ['latest', 'recent', 'current', 'today', 'now', 'update']
        if any(word in question_lower for word in temporal_words):
            return 'temporal'
        
        # Factual (what, when, where, who)
        factual_words = ['what is', 'when', 'where', 'who']
        if any(word in question_lower for word in factual_words):
            return 'factual'
        
        return 'default'
    
    def _format_sources(self, retrieved_docs: List[Dict]) -> List[Dict[str, Any]]:
        """Format retrieved documents into source citations.
        
        Args:
            retrieved_docs: Retrieved documents
            
        Returns:
            List of formatted source citations
        """
        sources = []
        seen_sources = set()
        
        for doc in retrieved_docs:
            metadata = doc.get('metadata', {})
            source_name = metadata.get('source', 'Unknown')
            
            # Avoid duplicate sources
            source_key = f"{source_name}_{metadata.get('page_number', '')}"
            if source_key in seen_sources:
                continue
            seen_sources.add(source_key)
            
            source_info = {
                'source': source_name,
                'score': round(doc.get('score', 0), 3)
            }
            
            if metadata.get('page_number'):
                source_info['page'] = metadata['page_number']
            if metadata.get('title'):
                source_info['title'] = metadata['title']
            
            sources.append(source_info)
        
        return sources
    
    def clear_memory(self):
        """Clear conversation history."""
        self.conversation_history.clear()
        logger.info("Conversation memory cleared")
    
    def get_memory(self) -> List[Dict]:
        """Get current conversation history.
        
        Returns:
            List of conversation exchanges
        """
        return list(self.conversation_history)
    
    def set_memory(self, history: List[Dict]):
        """Set conversation history.
        
        Args:
            history: List of conversation exchanges
        """
        self.conversation_history = deque(history, maxlen=self.max_exchanges)


# Global query engine instance
_query_engine = None


def get_query_engine() -> QueryEngine:
    """Get or create global query engine instance.
    
    Returns:
        QueryEngine instance
    """
    global _query_engine
    if _query_engine is None:
        _query_engine = QueryEngine()
    return _query_engine
