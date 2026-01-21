"""
Ollama client for LLM and embedding operations.
Provides interface to Ollama API for chat completion and embeddings.
"""
from typing import List, Dict, Any, Optional
import requests
from loguru import logger
from src.config import get_settings


class OllamaClient:
    """Client for interacting with Ollama API."""
    
    def __init__(self, base_url: str = None, chat_model: str = None, embedding_model: str = None):
        """Initialize Ollama client.
        
        Args:
            base_url: Ollama API base URL
            chat_model: Model name for chat completion
            embedding_model: Model name for embeddings
        """
        settings = get_settings()
        self.base_url = base_url or settings.ollama_base_url
        self.chat_model = chat_model or settings.chat_model
        self.embedding_model = embedding_model or settings.embedding_model
        self.temperature = settings.temperature
        
        # Validate connection
        self._validate_connection()
    
    def _validate_connection(self):
        """Validate connection to Ollama API."""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            response.raise_for_status()
            logger.info(f"Connected to Ollama at {self.base_url}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to connect to Ollama: {e}")
            raise RuntimeError(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Please ensure Ollama is running."
            )
    
    def chat(
        self, 
        prompt: str, 
        context: str = None,
        system_message: str = None,
        temperature: float = None,
        stream: bool = False
    ) -> str:
        """Generate chat completion.
        
        Args:
            prompt: User prompt/question
            context: Additional context to include
            system_message: System message for the model
            temperature: Temperature for generation (overrides default)
            stream: Whether to stream the response
            
        Returns:
            Generated response text
        """
        # Build the full prompt
        full_prompt = ""
        if system_message:
            full_prompt += f"System: {system_message}\n\n"
        if context:
            full_prompt += f"Context:\n{context}\n\n"
        full_prompt += f"Question: {prompt}\n\nAnswer:"
        
        payload = {
            "model": self.chat_model,
            "prompt": full_prompt,
            "temperature": temperature or self.temperature,
            "stream": stream
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=120
            )
            response.raise_for_status()
            
            if stream:
                # Handle streaming response
                return self._handle_stream(response)
            else:
                result = response.json()
                return result.get('response', '')
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Chat completion failed: {e}")
            raise RuntimeError(f"Failed to generate response: {e}")
    
    def _handle_stream(self, response) -> str:
        """Handle streaming response from Ollama.
        
        Args:
            response: Requests response object
            
        Returns:
            Complete response text
        """
        full_response = ""
        for line in response.iter_lines():
            if line:
                import json
                chunk = json.loads(line)
                if 'response' in chunk:
                    full_response += chunk['response']
        return full_response
    
    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for texts.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        embeddings = []
        
        for text in texts:
            try:
                payload = {
                    "model": self.embedding_model,
                    "prompt": text
                }
                
                response = requests.post(
                    f"{self.base_url}/api/embeddings",
                    json=payload,
                    timeout=30
                )
                response.raise_for_status()
                
                result = response.json()
                embedding = result.get('embedding', [])
                embeddings.append(embedding)
                
            except requests.exceptions.RequestException as e:
                logger.error(f"Failed to generate embedding for text: {e}")
                # Return zero vector as fallback
                embeddings.append([0.0] * 1024)  # Default embedding size
        
        return embeddings
    
    def list_models(self) -> List[Dict[str, Any]]:
        """List available Ollama models.
        
        Returns:
            List of model information
        """
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            response.raise_for_status()
            result = response.json()
            return result.get('models', [])
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to list models: {e}")
            return []
    
    def pull_model(self, model_name: str) -> bool:
        """Pull/download a model from Ollama library.
        
        Args:
            model_name: Name of the model to pull
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Pulling model: {model_name}")
            payload = {"name": model_name}
            
            response = requests.post(
                f"{self.base_url}/api/pull",
                json=payload,
                timeout=600  # 10 minutes for large models
            )
            response.raise_for_status()
            logger.info(f"Successfully pulled model: {model_name}")
            return True
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to pull model {model_name}: {e}")
            return False
    
    def check_model_exists(self, model_name: str) -> bool:
        """Check if a model exists locally.
        
        Args:
            model_name: Name of the model to check
            
        Returns:
            True if model exists, False otherwise
        """
        models = self.list_models()
        model_names = [m.get('name', '') for m in models]
        return model_name in model_names or f"{model_name}:latest" in model_names


# Global Ollama client instance
_ollama_client = None


def get_ollama_client() -> OllamaClient:
    """Get or create global Ollama client instance.
    
    Returns:
        OllamaClient instance
    """
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient()
    return _ollama_client
