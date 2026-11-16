import logging
from fastapi import APIRouter, HTTPException, Request, status

logger = logging.getLogger(__name__)

chat_router = APIRouter(
    prefix="/api/v1/knowledge",
    tags=["knowledge"],
)

