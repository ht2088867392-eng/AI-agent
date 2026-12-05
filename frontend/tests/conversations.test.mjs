import assert from "node:assert/strict";
import test from "node:test";
import { loadWorkspace, removeConversation, newConversation, WORKSPACE_KEY } from "../.test-build/conversations.js";

const storage = entries => ({ getItem: key => entries[key] ?? null });
test("migrates the existing chat with original server thread and messages", () => {
  const result = loadWorkspace(storage({ "ai-agent:conversation-id": "server-id", "ai-agent:messages": JSON.stringify([{ id: "m1", role: "user", content: "之前的问题" }]) }));
  assert.equal(result.conversations[0].serverId, "server-id");
  assert.equal(result.conversations[0].title, "之前的问题");
  assert.equal(result.conversations[0].messages[0].content, "之前的问题");
});
test("reload isolates each conversation, draft, and interrupted reply", () => {
  const a = { ...newConversation(), draft: "第一段草稿", messages: [{ id: "a", role: "assistant", content: "未确认的回答", status: "running" }] };
  const b = { ...newConversation(), draft: "另一段草稿", serverId: "different-thread" };
  const result = loadWorkspace(storage({ [WORKSPACE_KEY]: JSON.stringify({ activeId: b.id, conversations: [a, b] }) }));
  assert.equal(result.activeId, b.id);
  assert.equal(result.conversations[0].messages[0].status, "interrupted");
  assert.equal(result.conversations[0].draft, "第一段草稿");
  assert.equal(result.conversations[1].draft, "另一段草稿");
  assert.equal(result.conversations[1].messages.length, 0);
});
test("delete selects remaining thread, last delete creates blank thread", () => {
  const a = newConversation(), b = newConversation();
  const remaining = removeConversation({ activeId: a.id, conversations: [a, b] }, a.id);
  assert.equal(remaining.activeId, b.id);
  assert.equal(remaining.conversations.length, 1);
  const blank = removeConversation(remaining, b.id);
  assert.equal(blank.conversations.length, 1);
  assert.notEqual(blank.activeId, b.id);
  assert.equal(blank.conversations[0].serverId, null);
});
test("invalid and duplicate persisted records cannot break navigation", () => {
  const a = newConversation();
  const result = loadWorkspace(storage({ [WORKSPACE_KEY]: JSON.stringify({ activeId: "missing", conversations: [null, a, a] }) }));
  assert.equal(result.conversations.length, 1);
  assert.equal(result.activeId, a.id);
});
