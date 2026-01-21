"""
Prompt templates for RAG system.
Defines system messages and prompt structures for different query types.
"""
from typing import List, Dict


class PromptTemplates:
    """Collection of prompt templates for RAG interactions."""
    
    # System message for the RAG assistant
    SYSTEM_MESSAGE = """You are a helpful AI assistant with access to a local knowledge base. 
Your role is to answer questions accurately based on the context provided from the knowledge base.

Guidelines:
- Always base your answers on the provided context
- If the context doesn't contain relevant information, clearly state that
- Cite your sources when possible by mentioning the document names
- Be concise but thorough
- If you're uncertain, express that uncertainty
- Never make up information that isn't in the context"""

    # Default RAG prompt template
    DEFAULT_TEMPLATE = """Context from knowledge base:
{context}

User Question: {question}

Based on the context provided above, please answer the question. If the context doesn't contain enough information to answer fully, say so clearly.

Answer:"""

    # Template when no context is found
    NO_CONTEXT_TEMPLATE = """I don't have any relevant information in my knowledge base to answer your question: "{question}"

Would you like me to:
1. Search the web for current information on this topic?
2. Try rephrasing your question?
3. Let you know what topics I do have information about?"""

    # Template with web search results
    WEB_SEARCH_TEMPLATE = """Context from knowledge base:
{context}

Additional information from web search:
{web_results}

User Question: {question}

Based on both the knowledge base context and web search results, please provide a comprehensive answer. Indicate which information comes from the local knowledge base versus web search.

Answer:"""

    # Template for conversational context
    CONVERSATIONAL_TEMPLATE = """Previous conversation:
{conversation_history}

Current context from knowledge base:
{context}

User Question: {question}

Taking into account our previous conversation and the current context, please answer the question.

Answer:"""

    # Template for analytical queries
    ANALYTICAL_TEMPLATE = """Context from multiple sources:
{context}

User Question: {question}

This appears to be an analytical question requiring synthesis across multiple sources. Please:
1. Analyze the information from different sources
2. Identify key patterns or insights
3. Provide a well-reasoned answer
4. Note any contradictions or gaps in the information

Answer:"""

    # Template for comparison queries
    COMPARISON_TEMPLATE = """Relevant information:
{context}

User Question: {question}

This is a comparison question. Please:
1. Identify the items being compared
2. List key similarities
3. List key differences
4. Provide a summary comparison
5. Cite sources for each point

Answer:"""

    @staticmethod
    def format_context(chunks: List[Dict], max_length: int = 4000) -> str:
        """Format retrieved chunks into context string.
        
        Args:
            chunks: List of retrieved document chunks with metadata
            max_length: Maximum context length in characters
            
        Returns:
            Formatted context string
        """
        if not chunks:
            return "No relevant context found."
        
        context_parts = []
        current_length = 0
        
        for i, chunk in enumerate(chunks, 1):
            text = chunk.get('text', '')
            source = chunk.get('metadata', {}).get('source', 'Unknown')
            page = chunk.get('metadata', {}).get('page_number', '')
            
            # Format chunk with source info
            if page:
                chunk_text = f"[Source {i}: {source}, Page {page}]\n{text}\n"
            else:
                chunk_text = f"[Source {i}: {source}]\n{text}\n"
            
            # Check if adding this chunk would exceed max length
            if current_length + len(chunk_text) > max_length:
                break
                
            context_parts.append(chunk_text)
            current_length += len(chunk_text)
        
        return "\n".join(context_parts)
    
    @staticmethod
    def format_conversation_history(history: List[Dict], max_exchanges: int = 10) -> str:
        """Format conversation history.
        
        Args:
            history: List of Q&A exchanges
            max_exchanges: Maximum number of exchanges to include
            
        Returns:
            Formatted conversation history
        """
        if not history:
            return ""
        
        recent_history = history[-max_exchanges:] if len(history) > max_exchanges else history
        
        formatted = []
        for exchange in recent_history:
            question = exchange.get('question', '')
            answer = exchange.get('answer', '')
            formatted.append(f"Q: {question}\nA: {answer}")
        
        return "\n\n".join(formatted)
    
    @staticmethod
    def format_web_results(results: List[Dict]) -> str:
        """Format web search results.
        
        Args:
            results: List of web search results
            
        Returns:
            Formatted web results string
        """
        if not results:
            return ""
        
        formatted = []
        for i, result in enumerate(results, 1):
            title = result.get('title', 'No title')
            snippet = result.get('snippet', '')
            url = result.get('url', '')
            
            formatted.append(f"[Web Result {i}: {title}]\n{snippet}\nSource: {url}")
        
        return "\n\n".join(formatted)
    
    @classmethod
    def get_prompt(
        cls,
        question: str,
        context_chunks: List[Dict] = None,
        conversation_history: List[Dict] = None,
        web_results: List[Dict] = None,
        query_type: str = 'default'
    ) -> tuple[str, str]:
        """Get formatted prompt for the given parameters.
        
        Args:
            question: User's question
            context_chunks: Retrieved context chunks
            conversation_history: Previous Q&A exchanges
            web_results: Web search results
            query_type: Type of query (default, analytical, comparison)
            
        Returns:
            Tuple of (system_message, prompt)
        """
        # Format context
        context = cls.format_context(context_chunks) if context_chunks else ""
        
        # Choose template based on query type and available data
        if not context and not web_results:
            prompt = cls.NO_CONTEXT_TEMPLATE.format(question=question)
        elif web_results and context:
            web_text = cls.format_web_results(web_results)
            prompt = cls.WEB_SEARCH_TEMPLATE.format(
                context=context,
                web_results=web_text,
                question=question
            )
        elif conversation_history:
            history_text = cls.format_conversation_history(conversation_history)
            prompt = cls.CONVERSATIONAL_TEMPLATE.format(
                conversation_history=history_text,
                context=context,
                question=question
            )
        elif query_type == 'analytical':
            prompt = cls.ANALYTICAL_TEMPLATE.format(
                context=context,
                question=question
            )
        elif query_type == 'comparison':
            prompt = cls.COMPARISON_TEMPLATE.format(
                context=context,
                question=question
            )
        else:
            prompt = cls.DEFAULT_TEMPLATE.format(
                context=context,
                question=question
            )
        
        return cls.SYSTEM_MESSAGE, prompt
