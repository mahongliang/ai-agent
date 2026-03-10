"""
Basic WebSocket client example for Realtime API
"""

import asyncio
import base64
import json
import logging
import wave
from pathlib import Path

import websockets

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RealtimeClient:
    """Basic client for LiveKit Realtime API"""

    def __init__(self, url: str = "ws://localhost:8000/v1/realtime"):
        self.url = url
        self.ws = None
        self.session_id = None

    async def connect(self):
        """Connect to the Realtime API"""
        logger.info(f"Connecting to {self.url}")
        self.ws = await websockets.connect(self.url)

        # Wait for session.created
        message = await self.ws.recv()
        event = json.loads(message)

        if event["type"] == "session.created":
            self.session_id = event["session"]["id"]
            logger.info(f"Session created: {self.session_id}")
        else:
            raise Exception(f"Unexpected event: {event}")

    async def disconnect(self):
        """Disconnect from the API"""
        if self.ws:
            await self.ws.close()
            logger.info("Disconnected")

    async def update_session(self, config: dict):
        """Update session configuration"""
        event = {
            "type": "session.update",
            "session": config,
        }
        await self.ws.send(json.dumps(event))

        # Wait for confirmation
        message = await self.ws.recv()
        event = json.loads(message)

        if event["type"] == "session.updated":
            logger.info("Session updated")
            return event
        else:
            logger.warning(f"Unexpected response: {event}")
            return event

    async def send_audio(self, audio_data: bytes):
        """Send audio data to the API"""
        audio_base64 = base64.b64encode(audio_data).decode()

        event = {
            "type": "input_audio_buffer.append",
            "audio": audio_base64,
        }
        await self.ws.send(json.dumps(event))

    async def commit_audio(self):
        """Commit the audio buffer"""
        event = {
            "type": "input_audio_buffer.commit",
        }
        await self.ws.send(json.dumps(event))

    async def create_response(self):
        """Trigger a model response"""
        event = {
            "type": "response.create",
        }
        await self.ws.send(json.dumps(event))

    async def receive_events(self, timeout: float = 10.0):
        """Receive events from the API"""
        events = []

        try:
            while True:
                message = await asyncio.wait_for(
                    self.ws.recv(),
                    timeout=timeout
                )
                event = json.loads(message)
                events.append(event)
                logger.info(f"Received event: {event['type']}")

                if event["type"] == "response.done":
                    break
        except asyncio.TimeoutError:
            logger.warning("Timeout waiting for events")

        return events


def create_test_audio() -> bytes:
    """Create a simple test audio file (1 second of silence)"""
    import struct

    sample_rate = 24000
    duration = 1.0
    num_samples = int(sample_rate * duration)

    # Create silence (all zeros)
    audio_data = struct.pack("<" + "h" * num_samples, *([0] * num_samples))

    return audio_data


async def main():
    """Main example"""
    client = RealtimeClient()

    try:
        # Connect
        await client.connect()

        # Update session
        await client.update_session({
            "voice": "alloy",
            "temperature": 0.7,
        })

        # Send test audio
        audio = create_test_audio()
        await client.send_audio(audio)
        await client.commit_audio()

        # Receive response
        events = await client.receive_events()

        for event in events:
            print(f"\nEvent: {json.dumps(event, indent=2)}")

    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())