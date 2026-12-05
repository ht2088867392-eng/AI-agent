import type { ChatMessage, ChatStreamEvent, ReplyStatus, ReplyStep } from "./types/chat";

export function finishReply(message: ChatMessage, status: ReplyStatus, detail: string): ChatMessage {
  return {
    ...message,
    status,
    progress: (message.progress || []).map(step => step.status === "running"
      ? { ...step, status: "failed", message: detail } : step),
  };
}

export function applyChatEvent(message: ChatMessage, event: ChatStreamEvent): ChatMessage {
  if (event.type === "progress") {
    const next: ReplyStep = { id: event.step_id, label: event.label, status: event.status, message: event.message };
    const steps = message.progress || [];
    return { ...message, progress: steps.some(step => step.id === next.id)
      ? steps.map(step => step.id === next.id ? next : step) : [...steps, next] };
  }
  if (event.type === "reply") return { ...message, content: event.reply };
  if (event.type === "done") return finishReply(message, "completed", "本轮已结束，但该步骤的结果未确认");
  if (event.type === "error") return finishReply(message, "failed", event.message);
  return message;
}

export function recoverStoredMessage(value: unknown): ChatMessage | null {
  if (typeof value !== "object" || value === null) return null;
  const item = value as Record<string, unknown>;
  if (typeof item.id !== "string" || typeof item.content !== "string" ||
      (item.role !== "user" && item.role !== "assistant")) return null;
  const message: ChatMessage = { id: item.id, role: item.role, content: item.content };
  if (["running", "completed", "failed", "interrupted"].includes(String(item.status))) {
    message.status = item.status as ReplyStatus;
    message.progress = Array.isArray(item.progress) ? item.progress.filter((step): step is ReplyStep =>
      typeof step === "object" && step !== null && typeof step.id === "string" && typeof step.label === "string" &&
      ["running", "completed", "failed", "skipped"].includes(step.status) &&
      (step.message === undefined || typeof step.message === "string")) : [];
    if (message.status === "running") return finishReply(message, "interrupted", "页面已刷新，未收到本轮最终完成状态");
  }
  return message;
}
