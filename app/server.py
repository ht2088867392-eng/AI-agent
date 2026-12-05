"""服务启动入口。

psycopg 的异步连接依赖 selector 事件通知，无法运行在 Windows 默认的
ProactorEventLoop 上。uvicorn 0.36+ 改为通过 loop factory 创建事件循环，
不再读取 asyncio 设置的全局事件循环策略，因此需要显式指定 selector loop：

    python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 \
        --loop app.server:selector_loop_factory

也可以直接运行本模块，参数与上面等价：

    python -m app.server
"""

import asyncio

import uvicorn


def selector_loop_factory(use_subprocess: bool = False) -> asyncio.AbstractEventLoop:
    """供 uvicorn 的 --loop 使用，创建可运行 psycopg 异步连接的 selector 事件循环。

    uvicorn 把自定义 loop 路径直接当作 asyncio 的 loop_factory 调用（不再传入
    参数），use_subprocess 只是为兼容内置 loop factory 的调用约定而保留。
    """
    del use_subprocess
    return asyncio.SelectorEventLoop()


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    """以 selector 事件循环启动 FastAPI 应用。"""
    config = uvicorn.Config(
        "app.main:app",
        host=host,
        port=port,
        loop="app.server:selector_loop_factory",
    )
    uvicorn.Server(config).run()


if __name__ == "__main__":
    run()