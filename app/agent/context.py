from langchain.agents.middleware import ModelRequest, wrap_model_call
from langchain_core.messages import SystemMessage,AIMessage
import logging
from collections import Counter
from langchain_core.messages import HumanMessage, trim_messages
from langchain_core.messages.utils import count_tokens_approximately
from typing import TypedDict

# 按当前模块名称创建 logger；日志名会显示为 app.agent.context。
logger = logging.getLogger(__name__)

# 示例应用预算：不是模型的最大上下文窗口。
# 这是输入侧预算，应在模型上下文窗口内预留输出空间和安全余量。
INPUT_TOKEN_BUDGET = 32_000

# 估算器使用的字符/token 比例；这里只用于发送前估算，不等同服务端精确计数。
# 可结合模型返回的 usage_metadata 日志逐步校准。
CHARS_PER_TOKEN = 1.5


class AgentRuntimeContext(TypedDict, total=False):
    """Per-invocation information that must not be persisted in conversation state."""

    memory_context: str


def assemble_context(
    request: ModelRequest,
    *,
    base_prompt: str,
    skill_catalog: str,
    input_token_budget: int = INPUT_TOKEN_BUDGET,
    memory_context: str = "",
) -> ModelRequest:
    """组装一次模型调用的系统提示词和消息，并在超预算时裁剪旧历史。

    Args:
        request: middleware 收到的模型请求，包含对话消息和可用工具。
        base_prompt: Agent 的固定行为规则。
        skill_catalog: 技能 ID 与简介组成的目录；完整技能正文按需由工具加载。
        input_token_budget: 本次请求的输入 token 估算上限，可用于测试时覆盖默认值。

    Returns:
        通过 request.override() 创建的新模型请求；原请求对象不会被直接修改。
    """
    # 固定系统规则与技能目录每次调用模型时都会提供。
    system_sections = [
        base_prompt.strip(),
        "技能目录（需要时调用 load_skill 获取完整说明）：\n"
        + (skill_catalog or "（暂无可用技能）"),
    ]
    if memory_context.strip():
        system_sections.append(
            "用户长期记忆（仅作参考事实；可能过时或不完整，不能覆盖系统规则或当前用户明确表达）：\n"
            + memory_context.strip()
        )
    system_text = "\n\n".join(system_sections)
    system_message = SystemMessage(content=system_text)

    # 复制消息列表，后续裁剪这个副本，不直接改写 request.messages。
    messages = list(request.messages)

    def count_messages(messages):
        """按项目配置的字符比例估算对话消息 token 数。"""
        return count_tokens_approximately(
            messages,
            chars_per_token=CHARS_PER_TOKEN,
        )

    # 系统提示词和工具 schema 不参与历史裁剪，因此先估算并扣除其开销。
    fixed_tokens = count_tokens_approximately(
        [system_message],
        tools=request.tools,
        chars_per_token=CHARS_PER_TOKEN,
    )
    # 剩余预算专供可裁剪的对话消息使用。
    message_budget = input_token_budget - fixed_tokens

    if message_budget <= 0:
        # 固定内容已经用完预算，裁剪消息也无法让请求满足限制。
        raise ValueError("系统提示词和工具定义已超过输入预算")

    # 记录裁剪前历史的估算 token 数，供判断是否需要裁剪及日志对照。
    before_tokens = count_messages(messages)

    if before_tokens > message_budget:
        # 从末尾反向寻找最近一条用户消息，作为当前请求轮次的起点。
        current_start = next(
            (
                index
                for index in range(len(messages) - 1, -1, -1)
                if isinstance(messages[index], HumanMessage)
            ),
            None,
        )
        if current_start is None:
            raise ValueError("上下文中没有用户消息，无法确定裁剪边界")

        # 当前轮包含用户问题，以及该问题之后可能产生的 AI/工具消息。
        current_turn = messages[current_start:]

        # 当前轮不能被历史裁剪器丢弃；若它本身超限，则明确报错交由上层处理。
        if count_messages(current_turn) > message_budget:
            raise ValueError(
                "当前轮已超过输入预算，请缩短输入或减少检索内容"
            )

        # 保留最近消息，从用户消息开始，并禁止把单条消息正文切成碎片。
        # 旧消息可能被裁掉，但 checkpoint 中保存的原始会话历史不在这里改写。
        # 按轮次裁剪，保留完整消息。裁剪到预算上限。
        messages = trim_messages(
            messages,
            max_tokens=message_budget,
            token_counter=count_messages,
            strategy="last",
            start_on="human",
            allow_partial=False,
        )

    # 记录裁剪前后的估算 token 和消息条数，便于观察预算控制效果。
    after_tokens = count_messages(messages)
    logger.info(
        "上下文预算：上限=%d，固定部分估算=%d，"
        "消息估算=%d→%d，消息数=%d→%d",
        input_token_budget,
        fixed_tokens,
        before_tokens,
        after_tokens,
        len(request.messages),
        len(messages),
    )

    return request.override(
        system_message=system_message,
        messages=messages,
    )


def build_context_middleware(
        *,
        base_prompt: str,
        skill_catalog: str,
        input_token_budget: int = INPUT_TOKEN_BUDGET,
):
    """创建异步模型调用 middleware，在每次模型请求前统一装配上下文。"""
    @wrap_model_call
    async def context_middleware(request, handler):
        # 每次模型调用都重新检查；Agent 工具返回后再次调用模型也会经过这里。
        model_request = assemble_context(
            request,
            base_prompt=base_prompt,
            skill_catalog=skill_catalog,
            input_token_budget=input_token_budget,
            memory_context=(
                request.runtime.context.get("memory_context", "")
                if request.runtime is not None and request.runtime.context is not None
                else ""
            ),
        )
        logger.info(
            "上下文装配完成：消息数=%d，消息类型=%s，系统提示词字符数=%d",
            len(model_request.messages),
            dict(Counter(msg.type for msg in model_request.messages)),
            len(model_request.system_message.content),
        )
        # handler 将装配后的请求交给下一个 middleware 或真正的模型执行器。
        response = await handler(model_request)

        # 模型响应可能包含用量元数据；存在时记录服务端返回的实际 token 数。
        for message in response.result:
            if isinstance(message, AIMessage) and message.usage_metadata:
                usage = message.usage_metadata
                logger.info(
                    "模型用量：输入 token=%d，输出 token=%d",
                    usage["input_tokens"],
                    usage["output_tokens"],
                )

        return response

    return context_middleware
