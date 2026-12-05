import type { ChatStreamEvent } from "../types/chat";

export class ChatStreamError extends Error {
  constructor(message: string, readonly kind: "protocol" | "server" | "network") {
    super(message);
    this.name = "ChatStreamError";
  }
}

const statuses = new Set(["running", "completed", "failed", "skipped"]);
const MAX_BUFFER_LENGTH = 2_000_000;

export function parseChatStreamEvent(data: string): ChatStreamEvent {
  let value: unknown;
  try { value = JSON.parse(data); }
  catch { throw new ChatStreamError("聊天服务返回了无效的进度数据。", "protocol"); }
  if (typeof value !== "object" || value === null) {
    throw new ChatStreamError("聊天服务返回了无效的进度数据。", "protocol");
  }
  const event = value as Record<string, unknown>;
  if (typeof event.request_id !== "string" || !event.request_id ||
      typeof event.conversation_id !== "string" || !event.conversation_id) {
    throw new ChatStreamError("进度数据缺少请求或会话标识。", "protocol");
  }
  let valid = event.type === "start" || event.type === "done";
  if (event.type === "progress") {
    valid = typeof event.step_id === "string" && !!event.step_id &&
      typeof event.label === "string" && !!event.label &&
      typeof event.status === "string" && statuses.has(event.status) &&
      (event.message === undefined || typeof event.message === "string");
  } else if (event.type === "reply") {
    valid = typeof event.reply === "string" && !!event.reply;
  } else if (event.type === "error") {
    valid = typeof event.message === "string" && !!event.message;
  }
  if (!valid) throw new ChatStreamError("聊天进度数据结构不正确。", "protocol");
  return event as ChatStreamEvent;
}

/** Consume POST SSE, preserving UTF-8, split lines, comments, and multiline data. */
export async function readChatStream(
  body: ReadableStream<Uint8Array>,
  onEvent: (event: ChatStreamEvent) => void,
): Promise<void> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let dataLines: string[] = [];
  let frameLength = 0;
  let requestId: string | null = null;
  let conversationId: string | null = null;
  let hasReply = false;
  let ended = false;

  function dispatch() {
    if (!dataLines.length) { frameLength = 0; return; }
    const event = parseChatStreamEvent(dataLines.join("\n"));
    dataLines = []; frameLength = 0;
    if (requestId === null) {
      if (event.type !== "start") throw new ChatStreamError("进度流缺少开始事件。", "protocol");
      requestId = event.request_id; conversationId = event.conversation_id;
    } else if (event.type === "start" || event.request_id !== requestId || event.conversation_id !== conversationId) {
      throw new ChatStreamError("收到不属于本轮请求的进度数据。", "protocol");
    }
    if (event.type === "reply") {
      if (hasReply) throw new ChatStreamError("聊天服务重复返回最终回复。", "protocol");
      hasReply = true;
    }
    if (event.type === "done" && !hasReply) throw new ChatStreamError("本轮结束但没有收到回复。", "protocol");
    onEvent(event);
    if (event.type === "error") {
      ended = true;
      throw new ChatStreamError(event.message, "server");
    }
    if (event.type === "done") ended = true;
  }

  function drain(eof: boolean) {
    while (!ended) {
      const index = buffer.search(/[\r\n]/);
      if (index < 0) break;
      if (!eof && buffer[index] === "\r" && index === buffer.length - 1) break;
      const line = buffer.slice(0, index);
      const separatorLength = buffer[index] === "\r" && buffer[index + 1] === "\n" ? 2 : 1;
      buffer = buffer.slice(index + separatorLength);
      if (!line) { dispatch(); continue; }
      if (line.startsWith(":")) continue;
      const colon = line.indexOf(":");
      const field = colon < 0 ? line : line.slice(0, colon);
      let value = colon < 0 ? "" : line.slice(colon + 1);
      if (value.startsWith(" ")) value = value.slice(1);
      if (field === "data") {
        frameLength += value.length;
        if (frameLength > MAX_BUFFER_LENGTH) throw new ChatStreamError("进度数据过大。", "protocol");
        dataLines.push(value);
      }
    }
  }

  try {
    while (!ended) {
      let chunk: ReadableStreamReadResult<Uint8Array>;
      try { chunk = await reader.read(); }
      catch { throw new ChatStreamError("聊天连接中断，本轮可能尚未完成。", "network"); }
      buffer += chunk.done ? decoder.decode() : decoder.decode(chunk.value, { stream: true });
      drain(chunk.done);
      if (buffer.length > MAX_BUFFER_LENGTH) throw new ChatStreamError("进度数据过大。", "protocol");
      if (chunk.done) break;
    }
    if (!ended) throw new ChatStreamError("连接已结束，但未收到完成状态；不会自动重发本轮请求。", "network");
  } finally {
    try { await reader.cancel(); } catch { /* The connection may already be closed. */ }
    reader.releaseLock();
  }
}
