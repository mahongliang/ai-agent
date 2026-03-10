"""
WebSocket handler for Realtime API
"""

import asyncio
import json
import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, Header

from realtime_api.models import (
    Session,
    SessionConfig,
    SessionCreatedEvent,
    SessionUpdatedEvent,
    InputAudioBufferSpeechStartedEvent,
    InputAudioBufferCommittedEvent,
    ConversationItemCreatedEvent,
    ResponseCreatedEvent,
    ResponseAudioDeltaEvent,
    ResponseTextDeltaEvent,
    ResponseDoneEvent,
    ErrorEvent,
    generate_event_id,
)
from realtime_api.models.events import (
    SessionUpdateEvent,
    InputAudioBufferAppendEvent,
    InputAudioBufferCommitEvent,
    InputAudioBufferClearEvent,
    ConversationItemCreateEvent,
    ResponseCreateEvent,
    ResponseCancelEvent,
    InputVideoBufferAppendEvent,
)
from realtime_api.services import session_manager, AudioProcessor
from realtime_api.utils.auth import AuthMiddleware

logger = logging.getLogger(__name__)

router = APIRouter()
auth_middleware = AuthMiddleware()


async def send_error(websocket: WebSocket, code: str, message: str) -> None:
    """Send an error event to the client"""
    event = ErrorEvent(
        error={
            "type": "error",
            "code": code,
            "message": message,
        }
    )
    await websocket.send_json(event.model_dump())


async def handle_session_update(
    websocket: WebSocket,
    session: Session,
    event: SessionUpdateEvent
) -> None:
    """Handle session.update event"""
    try:
        session.update_config(event.session)
        response = SessionUpdatedEvent(session=session.to_dict())
        await websocket.send_json(response.model_dump())
        logger.info(f"Session updated: {session.id}")
    except Exception as e:
        logger.error(f"Error updating session: {e}")
        await send_error(websocket, "session_update_error", str(e))


async def handle_audio_append(
    websocket: WebSocket,
    session: Session,
    event: InputAudioBufferAppendEvent,
    audio_processor: AudioProcessor
) -> None:
    """Handle input_audio_buffer.append event"""
    try:
        # Append audio to buffer
        session.append_audio(event.audio)
        audio_processor.append_audio(event.audio)

        # Process for VAD if enabled
        audio_bytes = AudioProcessor.base64_to_pcm16(event.audio)
        vad_result = audio_processor.process_audio_chunk(audio_bytes)

        if vad_result.get("speech_started"):
            # Notify client of speech start
            speech_event = InputAudioBufferSpeechStartedEvent(
                audio_start_ms=audio_processor.get_speech_start_ms(),
                item_id="",  # Will be set when audio is committed
            )
            await websocket.send_json(speech_event.model_dump())

        if vad_result.get("speech_stopped"):
            # Auto-commit if server VAD is enabled
            if session.config.turn_detection and session.config.turn_detection.type.value == "server_vad":
                await handle_audio_commit(websocket, session, audio_processor)

    except Exception as e:
        logger.error(f"Error processing audio: {e}")
        await send_error(websocket, "audio_processing_error", str(e))


async def handle_audio_commit(
    websocket: WebSocket,
    session: Session,
    audio_processor: AudioProcessor
) -> None:
    """Handle input_audio_buffer.commit event"""
    try:
        # Get audio buffer
        audio_bytes = session.get_audio_buffer_bytes()
        if not audio_bytes:
            logger.warning("Audio buffer is empty")
            return

        # Generate item ID for the committed audio
        from realtime_api.models.session import generate_item_id
        item_id = generate_item_id()

        # Send committed event
        committed_event = InputAudioBufferCommittedEvent(item_id=item_id)
        await websocket.send_json(committed_event.model_dump())

        # Clear buffer after commit
        session.clear_audio_buffer()
        audio_processor.clear_buffer()

        logger.info(f"Audio committed: {len(audio_bytes)} bytes, item_id={item_id}")

        # Trigger response creation (auto-response)
        # In a full implementation, this would send to STT -> LLM -> TTS
        await trigger_response(websocket, session, item_id)

    except Exception as e:
        logger.error(f"Error committing audio: {e}")
        await send_error(websocket, "audio_commit_error", str(e))


async def handle_audio_clear(
    websocket: WebSocket,
    session: Session,
    audio_processor: AudioProcessor
) -> None:
    """Handle input_audio_buffer.clear event"""
    try:
        session.clear_audio_buffer()
        audio_processor.clear_buffer()
        logger.info(f"Audio buffer cleared: {session.id}")
    except Exception as e:
        logger.error(f"Error clearing audio: {e}")
        await send_error(websocket, "audio_clear_error", str(e))


async def handle_item_create(
    websocket: WebSocket,
    session: Session,
    event: ConversationItemCreateEvent
) -> None:
    """Handle conversation.item.create event"""
    try:
        item_id = session.conversation.add_item(event.item)
        response = ConversationItemCreatedEvent(
            item={
                **event.item.model_dump(),
                "id": item_id,
            }
        )
        await websocket.send_json(response.model_dump())
        logger.info(f"Conversation item created: {item_id}")
    except Exception as e:
        logger.error(f"Error creating item: {e}")
        await send_error(websocket, "item_create_error", str(e))


async def trigger_response(
    websocket: WebSocket,
    session: Session,
    input_item_id: str
) -> None:
    """Trigger a model response"""
    try:
        from realtime_api.models.session import generate_response_id, generate_item_id

        response_id = generate_response_id()
        output_item_id = generate_item_id()

        # Create response
        response = ResponseCreatedEvent(
            response={
                "id": response_id,
                "object": "realtime.response",
                "status": "in_progress",
                "status_details": {},
                "output": [],
                "usage": None,
            }
        )
        await websocket.send_json(response.model_dump())

        # Simulate processing and response
        # In a real implementation, this would:
        # 1. Send audio to STT (Deepgram)
        # 2. Send transcript to LLM (OpenAI)
        # 3. Send LLM response to TTS (Deepgram)
        # 4. Stream audio back

        # For now, send a placeholder text response
        await asyncio.sleep(0.5)  # Simulate processing

        # Send text delta
        text_event = ResponseTextDeltaEvent(
            response_id=response_id,
            item_id=output_item_id,
            output_index=0,
            delta="Hello! This is a placeholder response. ",
        )
        await websocket.send_json(text_event.model_dump())

        # Send response done
        done_event = ResponseDoneEvent(
            response={
                "id": response_id,
                "object": "realtime.response",
                "status": "completed",
                "status_details": {"type": "completed"},
                "output": [
                    {
                        "id": output_item_id,
                        "object": "realtime.item",
                        "type": "message",
                        "status": "completed",
                        "role": "assistant",
                        "content": [
                            {
                                "type": "text",
                                "text": "Hello! This is a placeholder response.",
                            }
                        ],
                    }
                ],
                "usage": {
                    "total_tokens": 10,
                    "input_tokens": 5,
                    "output_tokens": 5,
                },
            }
        )
        await websocket.send_json(done_event.model_dump())

        logger.info(f"Response completed: {response_id}")

    except Exception as e:
        logger.error(f"Error triggering response: {e}")
        await send_error(websocket, "response_error", str(e))


async def handle_response_create(
    websocket: WebSocket,
    session: Session,
    event: ResponseCreateEvent
) -> None:
    """Handle response.create event"""
    await trigger_response(websocket, session, "")


async def handle_response_cancel(
    websocket: WebSocket,
    session: Session
) -> None:
    """Handle response.cancel event"""
    logger.info("Response cancelled")
    # In a real implementation, this would cancel the ongoing response


async def handle_video_append(
    websocket: WebSocket,
    session: Session,
    event: InputVideoBufferAppendEvent
) -> None:
    """Handle input_video_buffer.append event (LiveKit extension)"""
    try:
        frame_id = session.append_video_frame(event.video)
        logger.debug(f"Video frame appended: {frame_id}")

        # In a real implementation, this would:
        # 1. Decode video frame
        # 2. Send to vision model for analysis
        # 3. Update context for LLM

    except Exception as e:
        logger.error(f"Error processing video: {e}")
        await send_error(websocket, "video_processing_error", str(e))


@router.websocket("/v1/realtime")
async def realtime_endpoint(
    websocket: WebSocket,
    token: Optional[str] = Query(None),
    authorization: Optional[str] = Header(None),
):
    """
    WebSocket endpoint for Realtime API.

    Compatible with OpenAI Realtime API format.
    """
    await websocket.accept()
    logger.info("WebSocket connection accepted")

    # Authenticate
    headers = {"authorization": authorization} if authorization else {}
    auth_token = auth_middleware.extract_token({"token": token}, headers)

    if not auth_token:
        user_id = None
        # For development, allow unauthenticated connections
        logger.warning("No authentication provided, allowing connection")
    else:
        user_id = await auth_middleware.authenticate(auth_token)
        if not user_id:
            await websocket.close(code=4001, reason="Authentication failed")
            return

    # Create session
    session = await session_manager.create_session(websocket)

    # Create audio processor
    audio_processor = AudioProcessor(
        sample_rate=session.config.input_audio_format and 24000 or 24000,
        vad_threshold=session.config.turn_detection.threshold if session.config.turn_detection else 0.5,
        silence_duration_ms=session.config.turn_detection.silence_duration_ms if session.config.turn_detection else 500,
    )

    try:
        # Send session.created event
        created_event = SessionCreatedEvent(session=session.to_dict())
        await websocket.send_json(created_event.model_dump())
        logger.info(f"Session created: {session.id}")

        # Main message loop
        while True:
            try:
                # Receive message
                data = await websocket.receive_text()
                message = json.loads(data)

                event_type = message.get("type")
                event_id = message.get("event_id", generate_event_id())

                logger.debug(f"Received event: {event_type}")

                # Route to appropriate handler
                if event_type == "session.update":
                    event = SessionUpdateEvent(**message)
                    await handle_session_update(websocket, session, event)

                elif event_type == "input_audio_buffer.append":
                    event = InputAudioBufferAppendEvent(**message)
                    await handle_audio_append(websocket, session, event, audio_processor)

                elif event_type == "input_audio_buffer.commit":
                    await handle_audio_commit(websocket, session, audio_processor)

                elif event_type == "input_audio_buffer.clear":
                    await handle_audio_clear(websocket, session, audio_processor)

                elif event_type == "conversation.item.create":
                    event = ConversationItemCreateEvent(**message)
                    await handle_item_create(websocket, session, event)

                elif event_type == "response.create":
                    event = ResponseCreateEvent(**message)
                    await handle_response_create(websocket, session, event)

                elif event_type == "response.cancel":
                    await handle_response_cancel(websocket, session)

                elif event_type == "input_video_buffer.append":
                    event = InputVideoBufferAppendEvent(**message)
                    await handle_video_append(websocket, session, event)

                else:
                    logger.warning(f"Unknown event type: {event_type}")
                    await send_error(websocket, "unknown_event", f"Unknown event type: {event_type}")

            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON: {e}")
                await send_error(websocket, "invalid_json", str(e))

            except Exception as e:
                logger.error(f"Error processing message: {e}", exc_info=True)
                await send_error(websocket, "processing_error", str(e))

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {session.id}")

    finally:
        await session_manager.close_session(session.id)