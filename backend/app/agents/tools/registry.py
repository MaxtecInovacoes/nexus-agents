from typing import Dict, Any, Callable
import logging

logger = logging.getLogger(__name__)


class ToolRegistry:
    """
    Registry for agent tools.
    Provides a way to register and manage custom tools.
    """

    def __init__(self):
        self._tools: Dict[str, Callable] = {}
        self._metadata: Dict[str, Dict[str, Any]] = {}

    def register(
        self,
        name: str,
        func: Callable,
        description: str = "",
        parameters: Dict[str, Any] = None,
    ):
        """Register a tool function"""
        self._tools[name] = func
        self._metadata[name] = {
            "description": description,
            "parameters": parameters or {},
        }
        logger.info(f"Registered tool: {name}")

    def get(self, name: str) -> Callable:
        """Get a tool by name"""
        return self._tools.get(name)

    def list_tools(self) -> Dict[str, Dict[str, Any]]:
        """List all registered tools"""
        return self._metadata.copy()

    def has_tool(self, name: str) -> bool:
        """Check if tool exists"""
        return name in self._tools

    def unregister(self, name: str):
        """Unregister a tool"""
        if name in self._tools:
            del self._tools[name]
            del self._metadata[name]


# Global tool registry
tool_registry = ToolRegistry()


# Built-in tools

def search_web(query: str) -> str:
    """Search the web for information"""
    # This would integrate with a search API
    return f"Search results for: {query}"


def calculate(expression: str) -> str:
    """Calculate a mathematical expression"""
    try:
        result = eval(expression)  # Note: Use safe evaluation in production
        return str(result)
    except Exception as e:
        return f"Error: {e}"


def get_current_time() -> str:
    """Get current date and time"""
    from datetime import datetime
    return datetime.utcnow().isoformat()


def translate_text(text: str, target_lang: str = "en") -> str:
    """Translate text to target language"""
    # Would integrate with translation API
    return f"Translated to {target_lang}: {text}"


def summarize_text(text: str, max_length: int = 200) -> str:
    """Summarize long text"""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."


# Register built-in tools
tool_registry.register(
    "websearch",
    search_web,
    "Search the web for information",
    {"query": {"type": "string", "description": "Search query"}}
)

tool_registry.register(
    "calculator",
    calculate,
    "Calculate a mathematical expression",
    {"expression": {"type": "string", "description": "Mathematical expression"}}
)

tool_registry.register(
    "current_time",
    get_current_time,
    "Get current date and time",
    {}
)

tool_registry.register(
    "translate",
    translate_text,
    "Translate text to another language",
    {"text": {"type": "string"}, "target_lang": {"type": "string"}}
)

tool_registry.register(
    "summarize",
    summarize_text,
    "Summarize long text",
    {"text": {"type": "string"}, "max_length": {"type": "number"}}
)
