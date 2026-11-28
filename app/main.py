from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agent.agent import get_agent
from app.api.chat_records import chat_router
from app.api.video_records import video_router
from app.memory.client import memory_service_context


@asynccontextmanager
async def lifespan(application: FastAPI):
    async with memory_service_context() as memory_service:
        async with get_agent(memory_service=memory_service) as agent:
            application.state.agent = agent
            application.state.memory_service = memory_service
            yield
        application.state.agent = None
        application.state.memory_service = None


app = FastAPI(
    title="AI Video Assistant",
    description='AI助手',
    version="0.1.0",
    lifespan=lifespan,
)


app.add_middleware(
    # CORS跨域
    CORSMiddleware,
    allow_origins=[
         "chrome-extension://fdojgofmlebkpapjbkifkmokedlpcmnb",
         "http://localhost:3000",
         "http://localhost:5173",
         "http://127.0.0.1:3000",
         "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "X-Extension-Token",
    ],
)


app.include_router(video_router)
app.include_router(chat_router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {
        "status": "ok",
    }
