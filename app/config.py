from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent
class Settings(BaseSettings):
    DATABASE_URL: str
    browser_extension_token: str
    DB_URI: str
    SILICONFLOW_API_KEY: str
    halion_DEEPSEEK_API_KEY: str
    halion_DEEPSEEK_URL:str
    xcmapi_GPT_API_KEY: str
    xcmapi_GPT_URL: str
    MEMORY_ENABLED: bool = True
    MEMORY_USER_ID: str = Field(default="local-user", pattern=r"^\S+$")
    MEMORY_DATA_DIR: Path = BASE_DIR / "app" / "memory" / "data"
    MEMORY_AUTO_CAPTURE: bool = True
    MEMORY_SEARCH_LIMIT: int = Field(default=5, ge=1, le=100)
    MEMORY_SEARCH_THRESHOLD: float = Field(default=0.3, ge=0, le=1)
    MEMORY_CONTEXT_CHAR_LIMIT: int = Field(default=4_000, ge=1)
    MEMORY_LLM_MODEL: str = "deepseek-v4.1-flash-1017"
    MEMORY_EMBEDDER_MODEL: str = "bge-m3"
    MEMORY_EMBEDDING_DIMS: int = Field(default=1024, ge=1)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    KNOWLEDGE_DATA_DIR: Path = BASE_DIR / "app" / "knowledge" / "data"
    KNOWLEDGE_MAX_FILE_MB: int = Field(default=50, ge=1, le=500)
    KNOWLEDGE_MAX_BATCH_FILES: int = Field(default=200, ge=1, le=1000)
    TAVILY_API_KEY: str
    TAVILY_MCP_URL: str = "https://mcp.tavily.com/mcp/"
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        extra='ignore'
    )


Config = Settings()
