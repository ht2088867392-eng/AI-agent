from fastmcp.client import Client
from fastmcp.client.group import ClientGroup

from app.config import Config


def build_client_group() -> ClientGroup | None:
    clients = {}

    if Config.TAVILY_API_KEY:
        clients["tavily"] = Client(
            Config.TAVILY_MCP_URL,
            auth=Config.TAVILY_API_KEY,
        )

    # 以后按同样方式添加其他 MCP 服务：
    # if Config.NOTION_MCP_TOKEN:
    #     clients["notion"] = Client(
    #         Config.NOTION_MCP_URL,
    #         auth=Config.NOTION_MCP_TOKEN,
    #     )

    return ClientGroup(clients) if clients else None