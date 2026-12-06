from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from langchain.mcp import MCPAdapter

from app.MCP.servers import build_client_group


@asynccontextmanager
async def get_mcp_tools() -> AsyncIterator[list]:
    group = build_client_group()

    if group is None:
        yield []
        return

    async with MCPAdapter(group) as adapter:
        yield await adapter.list_tools()