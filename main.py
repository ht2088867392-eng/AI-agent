import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
from app.agent.agent import get_agent, config
import asyncio
from app.db.main import async_engine
import traceback
from app.chat.service import ChatService
from app.memory.client import memory_service_context

config = config


async def run(agent, memory_service) -> None:
    print("AI助手已启动。")
    print("输入 exit 或 quit 退出。")
    chat_service = ChatService(agent, memory_service)
    while True:
        try:
            user_input = input("\n你：").strip()

            if not user_input:
                continue

            if user_input.lower() in {"exit", "quit"}:
                print("已退出。")
                break

            _, final_message = await chat_service.send_message(
                conversation_id=None,
                thread_id=config["configurable"]["thread_id"],
                message=user_input,
            )
            print(f"\nAI：{final_message}")

        except KeyboardInterrupt:
            print("\n已退出。")
            break

        except Exception as exc:
            print("异常类型：", type(exc).__name__)
            print("异常内容：", repr(exc))
            traceback.print_exc()


async def main() -> None:
    try:
        async with memory_service_context() as memory_service:
            async with get_agent(memory_service=memory_service) as agent:
                await run(agent, memory_service)
    finally:
        await async_engine.dispose()  # 释放数据库连接池


# 入口
if __name__ == "__main__":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

    asyncio.run(main())
