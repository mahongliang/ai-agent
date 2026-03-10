"""
Tool definitions and executor
"""

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional
from enum import Enum

from pydantic import BaseModel


class ToolType(str, Enum):
    FUNCTION = "function"


@dataclass
class Tool:
    """Tool/Function definition"""

    name: str
    description: str = ""
    parameters: Dict[str, Any] = field(default_factory=dict)
    handler: Optional[Callable] = None

    def to_openai_format(self) -> Dict[str, Any]:
        """Convert to OpenAI function format"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            }
        }


class ToolRegistry:
    """Registry for available tools"""

    def __init__(self):
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """Register a tool"""
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[Tool]:
        """Get a tool by name"""
        return self._tools.get(name)

    def list_tools(self) -> List[Tool]:
        """List all registered tools"""
        return list(self._tools.values())

    def to_openai_tools(self) -> List[Dict[str, Any]]:
        """Convert all tools to OpenAI format"""
        return [tool.to_openai_format() for tool in self._tools.values()]


# Example tools
def get_weather(location: str, unit: str = "celsius") -> Dict[str, Any]:
    """Get weather for a location (mock)"""
    return {
        "location": location,
        "temperature": 22,
        "unit": unit,
        "condition": "sunny",
    }


def get_current_time(timezone: str = "UTC") -> Dict[str, Any]:
    """Get current time (mock)"""
    from datetime import datetime
    return {
        "time": datetime.utcnow().isoformat(),
        "timezone": timezone,
    }


# Default tool registry
default_registry = ToolRegistry()
default_registry.register(Tool(
    name="get_weather",
    description="Get the current weather for a location",
    parameters={
        "type": "object",
        "properties": {
            "location": {
                "type": "string",
                "description": "The city and country, e.g., 'Beijing, China'",
            },
            "unit": {
                "type": "string",
                "enum": ["celsius", "fahrenheit"],
                "description": "Temperature unit",
            },
        },
        "required": ["location"],
    },
    handler=get_weather,
))
default_registry.register(Tool(
    name="get_current_time",
    description="Get the current time in a timezone",
    parameters={
        "type": "object",
        "properties": {
            "timezone": {
                "type": "string",
                "description": "The timezone, e.g., 'Asia/Shanghai'",
            },
        },
    },
    handler=get_current_time,
))