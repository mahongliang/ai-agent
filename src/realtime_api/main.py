"""
FastAPI application entry point
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from realtime_api.config import get_settings
from realtime_api.handlers.websocket import router as websocket_router

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if get_settings().debug else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="LiveKit Realtime API",
    description="OpenAI-compatible Realtime API with audio and video support",
    version="0.1.0",
    docs_url="/docs" if get_settings().debug else None,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(websocket_router)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": "0.1.0"}


@app.on_event("startup")
async def startup_event():
    """Application startup tasks"""
    settings = get_settings()
    logger.info(f"Starting LiveKit Realtime API on {settings.host}:{settings.port}")
    logger.info(f"LiveKit URL: {settings.livekit_url}")


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown tasks"""
    logger.info("Shutting down LiveKit Realtime API")


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "realtime_api.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )