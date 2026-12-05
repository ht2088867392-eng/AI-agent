import type { ChatResponse, ChatStreamEvent } from "../types/chat";
import { ChatStreamError, readChatStream } from "./chatStream";

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");

export class ChatApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ChatApiError";
    this.status = status;
  }
}

async function parseResponse(response: Response): Promise<unknown> {
  const text = await response.text();
  if (!text) {
    return null;
  }

  try {
    return JSON.parse(text) as unknown;
  } catch {
    return text;
  }
}

export async function sendChatMessage(
  conversationId: string | null,
  message: string,
): Promise<ChatResponse> {
  let response: Response;

  try {
    response = await fetch(`${apiBaseUrl}/api/v1/chat/messages`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        conversation_id: conversationId,
        message,
      }),
    });
  } catch {
    throw new ChatApiError("无法连接到聊天服务，请确认后端已经启动。", 0);
  }

  const body = await parseResponse(response);
  if (!response.ok) {
    const detail =
      typeof body === "object" && body !== null && "detail" in body
        ? String(body.detail)
        : "聊天请求失败，请稍后重试。";
    throw new ChatApiError(detail, response.status);
  }

  if (
    typeof body !== "object" ||
    body === null ||
    !("conversation_id" in body) ||
    !("reply" in body)
  ) {
    throw new ChatApiError("聊天服务返回了无效数据。", response.status);
  }

  return body as ChatResponse;
}

export async function checkApiHealth(): Promise<boolean> {
  try {
    const response = await fetch(`${apiBaseUrl}/health`, {
      method: "GET",
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });
    if (!response.ok) return false;
    const body = await response.json();
    return body.agent_ready === true;
  } catch {
    return false;
  }
}

export async function deleteChat(conversationId: string): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl}/api/v1/chat/conversations/${encodeURIComponent(conversationId)}`, { method: "DELETE" });
  } catch { throw new ChatApiError("无法连接服务，对话尚未删除。", 0); }
  if (!response.ok) throw new ChatApiError("服务端未能删除会话，请稍后重试。", response.status);
}


export async function streamChatMessage(
  conversationId: string | null,
  message: string,
  onEvent: (event: ChatStreamEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl}/api/v1/chat/messages/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
      body: JSON.stringify({ conversation_id: conversationId, message }),
      signal,
    });
  } catch {
    throw new ChatApiError("无法连接到聊天服务，请确认后端已经启动。", 0);
  }
  if (!response.ok) {
    const body = await parseResponse(response);
    const detail = typeof body === "object" && body !== null && "detail" in body
      ? String(body.detail) : "聊天请求失败，请稍后重试。";
    throw new ChatApiError(detail, response.status);
  }
  if (!response.body || !response.headers.get("content-type")?.includes("text/event-stream")) {
    throw new ChatApiError("聊天服务未返回有效的进度流。", 502);
  }
  try {
    await readChatStream(response.body, onEvent);
  } catch (error) {
    if (error instanceof ChatStreamError) {
      throw new ChatApiError(error.message, error.kind === "network" ? 0 : 502);
    }
    throw error;
  }
}
