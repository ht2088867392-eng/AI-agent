export type Memory = { id: string; content: string; created_at: string | null; updated_at: string | null };
export type MemoryPage = { items: Memory[]; has_more: boolean };
const base = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");
async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try { response = await fetch(`${base}/api/v1/memories${path}`, options); }
  catch (error) { if (error instanceof DOMException && error.name === "AbortError") throw error; throw new Error("无法连接长期记忆服务，请检查后端连接。"); }
  if (!response.ok) {
    let message = "记忆操作失败，请稍后重试。";
    try { const body = await response.json(); if (typeof body.detail === "string") message = body.detail; } catch { /* Use fallback for proxy errors. */ }
    throw new Error(message);
  }
  return response.status === 204 ? undefined as T : await response.json() as T;
}
export function listMemories(query: string, offset: number, signal: AbortSignal): Promise<MemoryPage> {
  const params = new URLSearchParams({ limit: "20", offset: String(offset) });
  if (query) params.set("q", query);
  return request(`${query ? "/search" : ""}?${params}`, { signal });
}
export function saveMemory(id: string | null, content: string): Promise<Memory> {
  return request(id ? `/${encodeURIComponent(id)}` : "", { method: id ? "PATCH" : "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ content }) });
}
export function deleteMemory(id: string): Promise<void> {
  return request(`/${encodeURIComponent(id)}`, { method: "DELETE" });
}
