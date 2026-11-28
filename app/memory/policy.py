"""Application-level rules for when long-term memory may be written."""
from __future__ import annotations

import re


MEMORY_MANAGEMENT_TOOLS = frozenset({
    "search_user_memories",
    "list_user_memories",
    "remember_user_memory",
    "update_user_memory",
    "forget_user_memory",
})

_SENSITIVE_PATTERN = re.compile(
    r"(?i)(password|passwd|api[\s_-]*key|access[\s_-]*token|"
    r"secret|验证码|密码|口令|身份证号|银行卡号|信用卡号|私钥)"
)
_DO_NOT_CAPTURE = re.compile(
    r"(?i)(不要[记保]存|不要记住|别记住|不[要需]保存|忘[记掉]|删除.*记忆|"
    r"don't (?:remember|save|store)|do not (?:remember|save|store)|forget.*)"
)


class MemoryPolicy:
    """Keep storage policy outside the Mem0 SDK adapter and easy to test."""

    def __init__(self, *, auto_capture: bool = True) -> None:
        self.auto_capture = auto_capture

    def should_capture_turn(
        self,
        user_message: str,
        *,
        memory_tool_used: bool = False,
    ) -> bool:
        text = user_message.strip()
        return bool(
            self.auto_capture
            and text
            and not memory_tool_used
            and not self.has_sensitive_data(text)
            and not _DO_NOT_CAPTURE.search(text)
        )

    @staticmethod
    def has_sensitive_data(text: str) -> bool:
        return bool(_SENSITIVE_PATTERN.search(text))
