"""FastAPI application entry point."""

import logging

# pyrefly: ignore [missing-import]
from fastapi import FastAPI

# pyrefly: ignore [missing-import]
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from api.classification import router as classification_router
from db.database import init_db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    logger.info("Transcript Intent Classifier API starting up...")
    try:
        init_db()
        logger.info("Database initialization completed successfully.")
    except Exception as e:
        logger.error("Database initialization failed: %s", str(e))
        raise

    yield  # The application runs here

    # --- Shutdown ---
    logger.info("Transcript Intent Classifier API shutting down...")


app = FastAPI(
    title="Transcript Intent Classifier",
    description="API for classifying medical call transcripts by intent, outcome, and clinic.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(classification_router)
