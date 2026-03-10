"""
Function calling example for Realtime API
"""

import asyncio
import json
import logging
from typing import Any, Dict

import websockets

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Define tools
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get the current weather for a location",
            "parameters": {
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
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Get the current time in a timezone",
            "parameters": {
                "type": "object",
                "properties": {
                    "timezone": {
                        "type": "string",
                        "description": "The timezone, e.g., 'Asia/Shanghai'",
                    },
                },
            },
        },
    },
]


# Tool handlers
async def get_weather(location: str, unit: str = "celsius") -> Dict[str, Any]:
    """Get weather (mock implementation)"""
    return {
        "location": location,
        "temperature": 22 if unit == "celsius" else 72,
        "unit": unit,
        "condition": "sunny",
        "humidity": 65,
    }


async def get_current_time(timezone: str = "UTC") -> Dict[str, Any]:
    """Get current time (mock implementation)"""
    from datetime import datetime, timezone
    import pytz

    try:
        tz = pytz.timezone(timezone)
        now = datetime.now(tz)
        return {
            "time": now.strftime("%H:%M:%S"),
            "timezone": timezone,
            "date": now.strftime("%Y-%m-%d"),
        }
    except Exception:
        return {
            "time": datetime.utcnow().strftime("%H:%M:%S"),
            "timezone": "UTC",
            "date": datetime.utcnow().strftime("%Y-%m-%d"),
        }


class FunctionCallingClient:
    """Client with function calling support"""

    def __init__(self, url: str = "ws://localhost:8000/v1/realtime"):
        self.url = url
        self.ws = None
        self.tools = TOOLS
        self.tool_handlers = {
            "get_weather": get_weather,
            "get_current_time": get_current_time,
        }

    async def connect(self):
        """Connect and configure tools"""
        logger.info(f"Connecting to {self.url}")
        self.ws = await websockets.connect(self.url)

        # Wait for session.created
        message = await self.ws.recv()
        event = json.loads(message)
        logger.info(f"Received: {event['type']}")

        # Configure tools
        await self.update_session()

    async def update_session(self):
        """Update session with tools"""
        event = {
            "type": "session.update",
            "session": {
                "tools": self.tools,
                "tool_choice": "auto",
            },
        }
        await self.ws.send(json.dumps(event))

        message = await self.ws.recv()
        event = json.loads(message)
        logger.info(f"Session updated with tools")

    async def handle_function_call(self, call_id: str, name: str, arguments: str):
        """Handle a function call from the model"""
        logger.info(f"Function call: {name}({arguments})")

        # Parse arguments
        args = json.loads(arguments)

        # Execute function
        handler = self.tool_handlers.get(name)
        if handler:
            if asyncio.iscoroutinefunction(handler):
                result = await handler(**args)
            else:
                result = handler(**args)
        else:
            result = {"error": f"Unknown function: {name}"}

        # Send result back
        event = {
            "type": "conversation.item.create",
            "item": {
                "type": "function_call_output",
                "call_id": call_id,
                "output": json.dumps(result),
            },
        }
        await self.ws.send(json.dumps(event))
        logger.info(f"Sent function result: {result}")

    async def run(self):
        """Run the client and handle events"""
        try:
            while True:
                message = await self.ws.recv()
                event = json.loads(message)
                event_type = event.get("type")

                logger.info(f"Received: {event_type}")

                if event_type == "response.function_call":
                    # Handle function call
                    await self.handle_function_call(
                        call_id=event.get("call_id"),
                        name=event.get("name"),
                        arguments=event.get("arguments", "{}"),
                    )

                elif event_type == "response.done":
                    logger.info("Response completed")
                    break

                elif event_type == "error":
                    logger.error(f"Error: {event}")
                    break

        except websockets.ConnectionClosed:
            logger.info("Connection closed")


async def main():
    """Main example"""
    client = FunctionCallingClient()

    try:
        await client.connect()

        # Send a message that will trigger function calling
        event = {
            "type": "conversation.item.create",
            "item": {
                "type": "message",
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "What's the weather like in Beijing?",
                    }
                ],
            },
        }
        await client.ws.send(json.dumps(event))

        # Create response
        event = {"type": "response.create"}
        await client.ws.send(json.dumps(event))

        # Handle events
        await client.run()

    finally:
        if client.ws:
            await client.ws.close()


if __name__ == "__main__":
    asyncio.run(main())