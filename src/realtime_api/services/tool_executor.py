"""
Tool executor for handling function calls
"""

import asyncio
import json
import logging
from typing import Any, Dict, Optional

from realtime_api.models.tools import ToolRegistry, Tool

logger = logging.getLogger(__name__)


class ToolExecutor:
    """Executes tool/function calls"""

    def __init__(self, registry: Optional[ToolRegistry] = None):
        self.registry = registry or ToolRegistry()

    def register_tool(self, tool: Tool) -> None:
        """Register a tool"""
        self.registry.register(tool)

    async def execute(
        self,
        name: str,
        arguments: str,
        call_id: str
    ) -> Dict[str, Any]:
        """
        Execute a tool call.

        Args:
            name: Tool name
            arguments: JSON string of arguments
            call_id: Call ID for tracking

        Returns:
            Dict with output or error
        """
        tool = self.registry.get(name)
        if not tool:
            error_msg = f"Tool not found: {name}"
            logger.error(error_msg)
            return {
                "call_id": call_id,
                "name": name,
                "output": None,
                "error": error_msg,
            }

        try:
            # Parse arguments
            args = json.loads(arguments) if arguments else {}
            logger.info(f"Executing tool: {name} with args: {args}")

            # Execute handler
            if tool.handler:
                if asyncio.iscoroutinefunction(tool.handler):
                    result = await tool.handler(**args)
                else:
                    result = tool.handler(**args)

                logger.info(f"Tool {name} result: {result}")
                return {
                    "call_id": call_id,
                    "name": name,
                    "output": json.dumps(result) if not isinstance(result, str) else result,
                    "error": None,
                }
            else:
                return {
                    "call_id": call_id,
                    "name": name,
                    "output": None,
                    "error": f"No handler registered for tool: {name}",
                }

        except json.JSONDecodeError as e:
            error_msg = f"Invalid JSON arguments: {e}"
            logger.error(error_msg)
            return {
                "call_id": call_id,
                "name": name,
                "output": None,
                "error": error_msg,
            }
        except Exception as e:
            error_msg = f"Error executing tool {name}: {e}"
            logger.error(error_msg, exc_info=True)
            return {
                "call_id": call_id,
                "name": name,
                "output": None,
                "error": error_msg,
            }

    def get_tools_schema(self) -> list:
        """Get OpenAI-compatible tools schema"""
        return self.registry.to_openai_tools()