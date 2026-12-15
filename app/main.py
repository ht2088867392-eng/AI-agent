from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse

from app.agent.agent import get_agent
from app.api.chat_records import chat_router
from app.api.video_records import video_router
from app.api.memories import memory_router
from app.memory.client import memory_service_context
from app.api.knowledge_recodes import knowledge_router
from app.knowledge.manager import KnowledgeManager
from app.tools.knowledge_tools import knowledge
from app.db.main import AsyncSessionLocal
from app.config import Config
import logging


@asynccontextmanager
async def lifespan(application: FastAPI):
    service = KnowledgeManager(AsyncSessionLocal, knowledge, Config.KNOWLEDGE_DATA_DIR,
        max_file_mb=Config.KNOWLEDGE_MAX_FILE_MB, max_files=Config.KNOWLEDGE_MAX_BATCH_FILES)
    application.state.knowledge_manager = None
    try:
        await service.start()
        application.state.knowledge_manager = service
    except Exception:
        logging.getLogger(__name__).exception("知识库管理未启动，请先执行 alembic upgrade head")
    try:
        async with memory_service_context() as memory_service:
            async with get_agent(memory_service=memory_service) as agent:
                application.state.agent = agent
                application.state.memory_service = memory_service
                yield
            application.state.agent = None
            application.state.memory_service = None
    finally:
        await service.stop()
        application.state.knowledge_manager = None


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
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=[
        "Content-Type",
        "X-Extension-Token",
    ],
)


app.include_router(video_router)
app.include_router(chat_router)
app.include_router(memory_router)
app.include_router(knowledge_router)


@app.get("/health")
async def health_check() -> dict:
    return {
        "status": "ok",
        "agent_ready": getattr(app.state, "agent", None) is not None,
        "memory_available": getattr(app.state, "memory_service", None) is not None,
    }


# 让API路由保持在Web前端入口之前（优先注册/匹配）。Vite构建出的静态资源与后端共用同一个源（域名和端口）。
# 前端构建产物目录：frontend/dist（由 npm run build 生成）
frontend_dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
# 前端已构建（存在 index.html）时，把 dist 挂载到根路径作为静态站点。
# html=True：访问目录时自动返回其中的 index.html；因在所有 API 路由之后注册，仅兜底未被接口匹配的请求。
if (frontend_dist / "index.html").is_file():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
else:
    # 前端尚未构建时，访问首页返回 503 提示页，引导先执行 npm run build 再重启服务。
    @app.get("/", response_class=HTMLResponse)
    async def frontend_not_built():
        return HTMLResponse("<h1>网页尚未构建</h1><p>请在 frontend 目录运行 npm run build，然后重启服务。</p>", status_code=503)
