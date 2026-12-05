import type { ChatMessage } from "./types/chat";
import { recoverStoredMessage } from "./chatState.js";

export const WORKSPACE_KEY = "ai-agent:workspace:v2";
export type Conversation = { id: string; serverId: string | null; title: string; messages: ChatMessage[]; draft: string; error?: string };
export type Workspace = { activeId: string; conversations: Conversation[] };
type StorageReader = Pick<Storage, "getItem">;
export const newId = () => crypto.randomUUID();
export function newConversation(): Conversation {
  return { id: newId(), serverId: null, title: "新对话", messages: [], draft: "" };
}
export function removeConversation(workspace: Workspace, id: string): Workspace {
  const remaining = workspace.conversations.filter(item => item.id !== id);
  if (!remaining.length) remaining.push(newConversation());
  return { conversations: remaining, activeId: remaining.some(item => item.id === workspace.activeId) ? workspace.activeId : remaining[0].id };
}
export function loadWorkspace(storage: StorageReader): Workspace {
  try {
    const raw = storage.getItem(WORKSPACE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      const seen = new Set<string>();
      const conversations: Conversation[] = (Array.isArray(parsed.conversations) ? parsed.conversations : []).flatMap((item: Record<string, unknown>) => {
        if (!item || typeof item.id !== "string" || seen.has(item.id) || !Array.isArray(item.messages)) return [];
        seen.add(item.id);
        return [{ id: item.id, serverId: typeof item.serverId === "string" ? item.serverId : null,
          title: typeof item.title === "string" ? item.title : "对话", draft: typeof item.draft === "string" ? item.draft : "",
          messages: item.messages.map(recoverStoredMessage).filter((m): m is ChatMessage => m !== null) }];
      });
      if (conversations.length) return { conversations, activeId: conversations.some(item => item.id === parsed.activeId) ? parsed.activeId : conversations[0].id };
    }
    const serverId = storage.getItem("ai-agent:conversation-id");
    const messagesRaw = storage.getItem("ai-agent:messages");
    if (serverId && messagesRaw) {
      const parsed = JSON.parse(messagesRaw);
      const messages: ChatMessage[] = Array.isArray(parsed) ? parsed.map(recoverStoredMessage).filter((m): m is ChatMessage => m !== null) : [];
      const item = { ...newConversation(), serverId, messages, title: messages.find(m => m.role === "user")?.content.slice(0, 26) || "之前的对话" };
      return { activeId: item.id, conversations: [item] };
    }
  } catch { /* Corrupt browser data should not prevent opening the app. */ }
  const item = newConversation();
  return { activeId: item.id, conversations: [item] };
}
