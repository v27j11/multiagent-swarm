# llm.py - LLM client wrapper

import requests
from config import HF_API_KEY, LLM_MODEL, LLM_TEMPERATURE, LLM_MAX_TOKENS
import logging

logger = logging.getLogger(__name__)

class LLMClient:
    """Wrapper for HuggingFace Inference API"""
    
    def __init__(self):
        self.api_url = "https://router.huggingface.co/v1/chat/completions"
        self.model = LLM_MODEL
        self.headers = {
            "Authorization": f"Bearer {HF_API_KEY}",
            "Content-Type": "application/json"
        }
    
    def call(self, prompt: str, max_tokens: int = None) -> str:
        """Call LLM with prompt"""
        
        if max_tokens is None:
            max_tokens = LLM_MAX_TOKENS
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a helpful Python developer assistant."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": max_tokens,
            "temperature": LLM_TEMPERATURE,
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=self.headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code != 200:
                logger.error(f"LLM API error: {response.status_code} - {response.text}")
                raise RuntimeError(f"LLM API error: {response.text}")
            
            result = response.json()
            
            # Handle chat completions response
            if "choices" in result and len(result["choices"]) > 0:
                return result["choices"][0]["message"]["content"].strip()
            else:
                return str(result).strip()
        
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            raise

# Global client instance
llm_client = LLMClient()

def call_llm(prompt: str, max_tokens: int = None) -> str:
    """Helper function to call LLM"""
    return llm_client.call(prompt, max_tokens)