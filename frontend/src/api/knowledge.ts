export type KnowledgeDocument = {
  id: string;
  filename: string;
  relative_path: string;
  file_type: string;
  size_bytes: number;
  status: string;
  chunk_count: number;
  indexed_chunks: number;
  error: string | null;
  legacy: boolean;
  source_verified: boolean;
  created_at: string;
  updated_at: string;
};
export type ImportItem = {
  id: string;
  document_id: string | null;
  relative_path: string;
  status: string;
  error: string | null;
  indexed_chunks: number;
  attempts: number;
};
export type ImportJob = {
  id: string;
  status: string;
  total: number;
  created_at: string;
  counts: Record<string, number>;
  items: ImportItem[];
};
export type Chunk = {
  id: string;
  content: string;
  metadata: Record<string, unknown>;
};
const base = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");
async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${base}/api/v1/knowledge${path}`, options);
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError")
      throw error;
    throw new Error("无法连接知识库服务，请检查后端连接。");
  }
  if (!response.ok) {
    let message = "知识库操作失败，请稍后重试。";
    try {
      const body = await response.json();
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      /* Proxy errors can have no JSON body. */
    }
    throw new Error(message);
  }
  return response.status === 204
    ? (undefined as T)
    : ((await response.json()) as T);
}
export function listDocuments(
  q: string,
  status: string,
  type: string,
  offset: number,
  signal?: AbortSignal,
) {
  return request<{ items: KnowledgeDocument[]; total: number }>(
    `/documents?${new URLSearchParams({ q, status, file_type: type, offset: String(offset), limit: "20" })}`,
    { signal },
  );
}
export function listImports(signal?: AbortSignal) {
  return request<ImportJob[]>("/imports", { signal });
}
export function retryImport(id: string) {
  return request<ImportJob>(`/imports/${id}/retry`, { method: "POST" });
}
export function documentDetails(id: string, signal?: AbortSignal) {
  return request<KnowledgeDocument>(`/documents/${id}`, { signal });
}
export function documentChunks(
  id: string,
  offset: number,
  signal?: AbortSignal,
) {
  return request<{ items: Chunk[]; total: number }>(
    `/documents/${id}/chunks?offset=${offset}&limit=20`,
    { signal },
  );
}
export function deleteDocuments(ids: string[]) {
  return request<{
    items: { id: string; deleted: boolean; error: string | null }[];
  }>("/documents/batch-delete", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ids }),
  });
}
export function uploadDocuments(
  files: File[],
  key: string,
  progress: (value: number) => void,
): Promise<ImportJob> {
  const body = new FormData();
  files.forEach((file) => body.append("files", file, file.name));
  body.append(
    "paths",
    JSON.stringify(files.map((file) => file.webkitRelativePath || file.name)),
  );
  body.append("request_key", key);
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${base}/api/v1/knowledge/imports`);
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable)
        progress(Math.round((event.loaded / event.total) * 100));
    };
    xhr.onerror = () => reject(new Error("上传连接中断，可重试本次上传。"));
    xhr.onload = () => {
      try {
        const result = JSON.parse(xhr.responseText);
        if (xhr.status >= 200 && xhr.status < 300) resolve(result);
        else
          reject(
            new Error(
              typeof result.detail === "string"
                ? result.detail
                : "上传失败，请检查文件数量和格式。",
            ),
          );
      } catch {
        reject(new Error("上传失败，请检查后端连接。"));
      }
    };
    xhr.send(body);
  });
}
