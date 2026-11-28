from langchain.agents.middleware import ModelRequest, wrap_model_call
from langchain_core.messages import SystemMessage,AIMessage
import logging
from collections import Counter
from langchain_core.messages import HumanMessage, trim_messages
from langchain_core.messages.utils import count_tokens_approximately
logger = logging.getLogger(__name__)
# 示例应用预算：不是模型的最大上下文窗口。
# 应在模型窗口内，预先为输出和安全余量留出空间。
INPUT_TOKEN_BUDGET = 32_000

# 中文场景的初始估算参数，后续结合实际用量日志校准。
CHARS_PER_TOKEN = 1.5
def assemble_context(
    request: ModelRequest,
    *,
    base_prompt: str,
    skill_catalog: str,
    input_token_budget: int = INPUT_TOKEN_BUDGET,
) -> ModelRequest:
    system_text = "\n\n".join([
        base_prompt.strip(),
        "技能目录（需要时调用 load_skill 获取完整说明）：\n"
        + (skill_catalog or "（暂无可用技能）"),
    ])
    system_message = SystemMessage(content=system_text)
    messages = list(request.messages)

    def count_messages(messages):
        return count_tokens_approximately(
            messages,
            chars_per_token=CHARS_PER_TOKEN,
        )

    # 系统提示词和工具定义占用固定预算。
    fixed_tokens = count_tokens_approximately(
        [system_message],
        tools=request.tools,
        chars_per_token=CHARS_PER_TOKEN,
    )
    message_budget = input_token_budget - fixed_tokens

    if message_budget <= 0:
        raise ValueError("系统提示词和工具定义已超过输入预算")

    before_tokens = count_messages(messages)

    if before_tokens > message_budget:
        # 最近一条用户消息及其后续模型、工具消息，属于当前轮。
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

        current_turn = messages[current_start:]

        # 当前轮必须完整保留，不能通过裁掉它来满足预算。
        if count_messages(current_turn) > message_budget:
            raise ValueError(
                "当前轮已超过输入预算，请缩短输入或减少检索内容"
            )

        messages = trim_messages(
            messages,
            max_tokens=message_budget,
            token_counter=count_messages,
            strategy="last",
            start_on="human",
            allow_partial=False,
        )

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
    @wrap_model_call
    async def context_middleware(request, handler):
        model_request = assemble_context(
            request,
            base_prompt=base_prompt,
            skill_catalog=skill_catalog,
            input_token_budget=input_token_budget,
        )
        logger.info(
            "上下文装配完成：消息数=%d，消息类型=%s，系统提示词字符数=%d",
            len(model_request.messages),
            dict(Counter(msg.type for msg in model_request.messages)),
            len(model_request.system_message.content),
        )
        response = await handler(model_request)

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
