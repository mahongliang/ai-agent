"""
Tool definitions example for Realtime API
"""

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Tool:
    """Tool definition for Realtime API"""

    name: str
    description: str
    parameters: Dict[str, Any]
    handler: Optional[Callable] = None

    def to_openai_format(self) -> Dict[str, Any]:
        """Convert to OpenAI function format"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


# Example tools

def get_weather(location: str, unit: str = "celsius") -> Dict[str, Any]:
    """
    Get the current weather for a location.

    Args:
        location: The city and country, e.g., 'Beijing, China'
        unit: Temperature unit ('celsius' or 'fahrenheit')

    Returns:
        Weather information
    """
    # Mock implementation - replace with actual API call
    return {
        "location": location,
        "temperature": 22 if unit == "celsius" else 72,
        "unit": unit,
        "condition": "sunny",
        "humidity": 65,
        "wind_speed": 10,
    }


def get_current_time(timezone: str = "UTC") -> Dict[str, Any]:
    """
    Get the current time in a timezone.

    Args:
        timezone: The timezone, e.g., 'Asia/Shanghai'

    Returns:
        Current time information
    """
    from datetime import datetime

    return {
        "time": datetime.utcnow().strftime("%H:%M:%S"),
        "timezone": timezone,
        "date": datetime.utcnow().strftime("%Y-%m-%d"),
    }


def search_web(query: str, num_results: int = 5) -> List[Dict[str, Any]]:
    """
    Search the web for information.

    Args:
        query: Search query
        num_results: Number of results to return

    Returns:
        List of search results
    """
    # Mock implementation - replace with actual search API
    return [
        {
            "title": f"Result {i+1} for: {query}",
            "url": f"https://example.com/result/{i+1}",
            "snippet": f"This is a snippet for result {i+1}...",
        }
        for i in range(num_results)
    ]


def execute_code(code: str, language: str = "python") -> Dict[str, Any]:
    """
    Execute code and return the result.

    Args:
        code: Code to execute
        language: Programming language

    Returns:
        Execution result
    """
    # WARNING: This is a mock. Do NOT actually execute arbitrary code
    # without proper sandboxing!
    return {
        "status": "success",
        "output": "Code execution result (mock)",
        "error": None,
    }


# Tool definitions in OpenAI format

WEATHER_TOOL = Tool(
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
)

TIME_TOOL = Tool(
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
)

SEARCH_TOOL = Tool(
    name="search_web",
    description="Search the web for information",
    parameters={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query",
            },
            "num_results": {
                "type": "integer",
                "description": "Number of results to return",
                "default": 5,
            },
        },
        "required": ["query"],
    },
    handler=search_web,
)

CODE_TOOL = Tool(
    name="execute_code",
    description="Execute code and return the result",
    parameters={
        "type": "object",
        "properties": {
            "code": {
                "type": "string",
                "description": "Code to execute",
            },
            "language": {
                "type": "string",
                "description": "Programming language",
                "default": "python",
            },
        },
        "required": ["code"],
    },
    handler=execute_code,
)


# All available tools
ALL_TOOLS = [
    WEATHER_TOOL,
    TIME_TOOL,
    SEARCH_TOOL,
    CODE_TOOL,
]


def get_tools_schema() -> List[Dict[str, Any]]:
    """Get all tools in OpenAI format"""
    return [tool.to_openai_format() for tool in ALL_TOOLS]


if __name__ == "__main__":
    import json

    # Print tools schema
    schema = get_tools_schema()
    print(json.dumps(schema, indent=2))

    # Test tool execution
    print("\nTesting weather tool:")
    result = get_weather("Beijing, China")
    print(json.dumps(result, indent=2))

    print("\nTesting time tool:")
    result = get_current_time("Asia/Shanghai")
    print(json.dumps(result, indent=2))