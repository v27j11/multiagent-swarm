# agents/tools.py - Tool definitions and implementations

import requests
from config import TAVILY_API_KEY
import logging

logger = logging.getLogger(__name__)

class DocumentationSearchTool:
    """Search for Python documentation and examples"""
    
    def __init__(self):
        self.tavily_api_key = TAVILY_API_KEY
    
    def search(self, query: str, max_results: int = 3) -> str:
        """Search for documentation using Tavily API
        
        Args:
            query: What to search for (e.g., "pandas DataFrame groupby")
            max_results: Maximum results to return
            
        Returns:
            Formatted search results as string
        """
        
        if not self.tavily_api_key:
            logger.warning("TAVILY_API_KEY not set, skipping documentation search")
            return "Documentation search unavailable (API key not configured)"
        
        try:
            url = "https://api.tavily.com/search"
            payload = {
                "api_key": self.tavily_api_key,
                "query": query,
                "max_results": max_results,
                "include_raw_content": True
            }
            
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code != 200:
                logger.error(f"Search API error: {response.status_code}")
                return f"Search failed: {response.status_code}"
            
            results = response.json().get("results", [])
            
            if not results:
                return f"No results found for: {query}"
            
            # Format results
            formatted = f"Documentation search results for '{query}':\n\n"
            for i, result in enumerate(results, 1):
                formatted += f"{i}. {result.get('title', 'Untitled')}\n"
                formatted += f"   URL: {result.get('url', 'N/A')}\n"
                formatted += f"   Summary: {result.get('content', 'No content')[:200]}...\n\n"
            
            return formatted
        
        except Exception as e:
            logger.error(f"Documentation search error: {e}")
            return f"Search error: {str(e)}"

class ErrorDebuggerTool:
    """Parse and explain error messages"""
    
    def analyze_error(self, error_message: str) -> str:
        """Analyze error and suggest fixes
        
        Args:
            error_message: The error traceback
            
        Returns:
            Analysis and suggestions
        """
        
        analysis = f"""
Error Analysis:
{error_message}

Common fixes to try:
1. Check variable names and spelling
2. Ensure all imports are correct
3. Verify function arguments and their types
4. Check indentation and syntax
5. Make sure required libraries are installed
"""
        return analysis

# Tool instances
doc_search = DocumentationSearchTool()
error_debugger = ErrorDebuggerTool()

def get_available_tools() -> dict:
    """Get all available tools for agents"""
    return {
        "search_documentation": {
            "func": doc_search.search,
            "description": "Search for Python documentation and library examples"
        },
        "analyze_error": {
            "func": error_debugger.analyze_error,
            "description": "Analyze error messages and suggest fixes"
        }
    }
