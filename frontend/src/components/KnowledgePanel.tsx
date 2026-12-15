import { useEffect, useRef, useState } from "react";
import {
  deleteDocuments,
  documentChunks,
  documentDetails,
  listDocuments,
  listImports,
  retryImport,
  uploadDocuments,
  type Chunk,
  type ImportJob,
  type KnowledgeDocument,
} from "../api/knowledge";
import Icon from "./Icon";

const labels: Record<string, string> = {
  queued: "等待处理",
  parsing: "正在解析",
  indexing: "正在向量化",
  ready: "可检索",
  failed: "导入失败",
  rejected: "文件未接收",
  skipped: "内容重复，已跳过",
  deleting: "正在删除",
  delete_failed: "删除失败",
  cancelled: "已取消",
  deleted: "已删除",
};
const supported = /\.(md|txt|pdf|docx)$/i;
const active = (status: string) =>
  ["queued", "parsing", "indexing", "deleting"].includes(status);
function size(bytes: number) {
  return bytes < 1024 * 1024
    ? `${Math.ceil(bytes / 1024)} KB`
    : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}
function date(value: string) {
  return new Date(value.endsWith("Z") ? value : value + "Z").toLocaleString(
    "zh-CN",
  );
}

export default function KnowledgePanel() {
  const [page, setPage] = useState<{
    items: KnowledgeDocument[];
    total: number;
  }>({ items: [], total: 0 });
  const [jobs, setJobs] = useState<ImportJob[]>([]);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("");
  const [type, setType] = useState("");
  const [offset, setOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  const [pending, setPending] = useState<File[]>([]);
  const [requestKey, setRequestKey] = useState("");
  const [uploading, setUploading] = useState(false);
  const [percent, setPercent] = useState(0);
  const [busy, setBusy] = useState(false);
  const [deleting, setDeleting] = useState<KnowledgeDocument[]>([]);
  const [detailId, setDetailId] = useState<string | null>(null);
  const [detail, setDetail] = useState<KnowledgeDocument | null>(null);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const [chunkTotal, setChunkTotal] = useState(0);
  const [chunkOffset, setChunkOffset] = useState(0);
  const [detailError, setDetailError] = useState("");
  const [detailLoading, setDetailLoading] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);
  const folderInput = useRef<HTMLInputElement>(null);
  const confirmDialog = useRef<HTMLDialogElement>(null);
  const detailDialog = useRef<HTMLDialogElement>(null);
  const mounted = useRef(true);
  const mutation = useRef(false);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  useEffect(() => {
    if (folderInput.current)
      folderInput.current.setAttribute("webkitdirectory", "");
  }, []);
  useEffect(() => {
    const controller = new AbortController();
    let timer: number | undefined;
    async function load() {
      try {
        const [documents, imports] = await Promise.all([
          listDocuments(query, status, type, offset, controller.signal),
          listImports(controller.signal),
        ]);
        if (controller.signal.aborted) return;
        setPage(documents);
        setJobs(imports);
        setError("");
        if (offset >= documents.total && offset > 0)
          setOffset(Math.max(0, Math.ceil(documents.total / 20) * 20 - 20));
        if (
          imports.some((job) => job.status === "running") ||
          documents.items.some(
            (doc) => active(doc.status) || doc.status === "delete_failed",
          )
        )
          timer = window.setTimeout(load, 2000);
      } catch (failure) {
        if (!controller.signal.aborted)
          setError(failure instanceof Error ? failure.message : "读取失败");
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }
    setLoading(true);
    void load();
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [query, status, type, offset, revision]);
  useEffect(() => {
    setSelected([]);
  }, [query, status, type, offset]);
  useEffect(() => {
    if (deleting.length) confirmDialog.current?.showModal();
    else confirmDialog.current?.close();
  }, [deleting]);
  useEffect(() => {
    if (!detailId) {
      detailDialog.current?.close();
      return;
    }
    detailDialog.current?.showModal();
    const controller = new AbortController();
    setDetailLoading(true);
    setDetailError("");
    void Promise.all([
      documentDetails(detailId, controller.signal),
      documentChunks(detailId, chunkOffset, controller.signal),
    ])
      .then(([doc, result]) => {
        if (!controller.signal.aborted) {
          setDetail(doc);
          setChunks(result.items);
          setChunkTotal(result.total);
        }
      })
      .catch((failure) => {
        if (!controller.signal.aborted) setDetailError(failure.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setDetailLoading(false);
      });
    return () => controller.abort();
  }, [detailId, chunkOffset, revision]);
  function choose(files: FileList | null) {
    setPending(Array.from(files || []));
    setRequestKey(crypto.randomUUID());
    setNotice("");
    setError("");
  }
  async function upload() {
    if (mutation.current) return;
    mutation.current = true;
    setUploading(true);
    setPercent(0);
    setError("");
    try {
      const files = pending.filter((file) => supported.test(file.name));
      const job = await uploadDocuments(files, requestKey, (value) => {
        if (mounted.current) setPercent(value);
      });
      if (mounted.current) {
        setPending([]);
        setNotice(`已接收 ${job.total} 个文件，可在导入任务中查看处理进度。`);
        setRevision((value) => value + 1);
      }
    } catch (failure) {
      if (mounted.current)
        setError(failure instanceof Error ? failure.message : "上传失败");
    } finally {
      mutation.current = false;
      if (mounted.current) setUploading(false);
    }
  }
  async function remove() {
    if (mutation.current) return;
    mutation.current = true;
    setBusy(true);
    setError("");
    try {
      const result = await deleteDocuments(deleting.map((doc) => doc.id));
      if (mounted.current) {
        const failures = result.items.filter((item) => !item.deleted);
        setNotice(`已删除 ${result.items.length - failures.length} 篇文档。`);
        if (failures.length)
          setError(
            failures
              .map(
                (item) =>
                  `${deleting.find((doc) => doc.id === item.id)?.filename} · ${item.error}`,
              )
              .join("\n"),
          );
        setDeleting([]);
        setSelected([]);
        setRevision((value) => value + 1);
      }
    } catch (failure) {
      if (mounted.current)
        setError(failure instanceof Error ? failure.message : "删除失败");
    } finally {
      mutation.current = false;
      if (mounted.current) setBusy(false);
    }
  }
  async function retry(id: string) {
    if (mutation.current) return;
    mutation.current = true;
    setBusy(true);
    try {
      await retryImport(id);
      if (mounted.current) setRevision((value) => value + 1);
    } catch (failure) {
      if (mounted.current)
        setError(failure instanceof Error ? failure.message : "重试失败");
    } finally {
      mutation.current = false;
      if (mounted.current) setBusy(false);
    }
  }
  const valid = pending.filter((file) => supported.test(file.name));
  const deletable = page.items.filter(
    (doc) =>
      !["parsing", "indexing", "deleting"].includes(doc.status) &&
      doc.source_verified,
  );
  return (
    <section className="knowledge-page" aria-label="知识库管理">
      <div className="knowledge-heading">
        <div>
          <h1>知识库</h1>
          <p>导入你的资料，让助手在对话中查找和引用。</p>
        </div>
        <div className="knowledge-actions">
          <button
            className="button"
            disabled={uploading}
            onClick={() => fileInput.current?.click()}
          >
            导入文件
          </button>
          <button
            className="button primary"
            disabled={uploading}
            onClick={() => folderInput.current?.click()}
          >
            导入文件夹
          </button>
        </div>
      </div>
      <input
        ref={fileInput}
        type="file"
        hidden
        multiple
        accept=".md,.txt,.pdf,.docx"
        onChange={(event) => {
          choose(event.target.files);
          event.target.value = "";
        }}
      />
      <input
        ref={folderInput}
        type="file"
        hidden
        multiple
        onChange={(event) => {
          choose(event.target.files);
          event.target.value = "";
        }}
      />
      {pending.length > 0 && (
        <section className="knowledge-card" aria-label="待导入文件">
          <h2>待导入文件</h2>
          <p>
            已选择 {pending.length} 个文件，可导入 {valid.length} 个。支持
            MD、TXT、PDF、DOCX。
          </p>
          <ul className="import-file-list">
            {pending.map((file, index) => (
              <li key={index}>
                <span>{file.webkitRelativePath || file.name}</span>
                <small>
                  {supported.test(file.name)
                    ? size(file.size)
                    : "格式不支持，将跳过"}
                </small>
              </li>
            ))}
          </ul>
          {uploading && (
            <div role="status">
              <progress value={percent} max={100} />{" "}
              {percent < 100
                ? `正在上传 ${percent}%`
                : "上传已完成，正在登记任务…"}
            </div>
          )}
          <div className="knowledge-actions">
            <button
              className="button"
              disabled={uploading}
              onClick={() => setPending([])}
            >
              取消
            </button>
            <button
              className="button primary"
              disabled={uploading || !valid.length}
              onClick={() => void upload()}
            >
              {" "}
              {uploading ? "正在上传…" : `开始导入 ${valid.length} 个文件`}
            </button>
          </div>
        </section>
      )}
      {notice && (
        <p className="knowledge-notice" role="status">
          {notice}
        </p>
      )}
      {error && (
        <div className="form-error knowledge-error" role="alert">
          {error}
          <button
            className="button"
            onClick={() => setRevision((value) => value + 1)}
          >
            刷新
          </button>
        </div>
      )}
      <div className="knowledge-filters">
        <input
          aria-label="搜索文档名称或路径"
          placeholder="搜索文档名称或路径…"
          value={query}
          onChange={(event) => {
            setQuery(event.target.value);
            setOffset(0);
          }}
        />
        <select
          aria-label="文件类型"
          value={type}
          onChange={(event) => {
            setType(event.target.value);
            setOffset(0);
          }}
        >
          <option value="">全部格式</option>
          {["md", "txt", "pdf", "docx"].map((value) => (
            <option key={value} value={value}>
              {value.toUpperCase()}
            </option>
          ))}
        </select>
        <select
          aria-label="处理状态"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value);
            setOffset(0);
          }}
        >
          <option value="">全部状态</option>
          {[
            "ready",
            "queued",
            "parsing",
            "indexing",
            "failed",
            "delete_failed",
          ].map((value) => (
            <option key={value} value={value}>
              {labels[value]}
            </option>
          ))}
        </select>
        <button
          className="button"
          disabled={loading}
          onClick={() => setRevision((value) => value + 1)}
        >
          刷新
        </button>
      </div>
      <div className="knowledge-table-wrap">
        <table className="knowledge-table">
          <thead>
            <tr>
              <th>
                <input
                  type="checkbox"
                  aria-label="选择本页可删除文档"
                  checked={
                    deletable.length > 0 &&
                    deletable.every((doc) => selected.includes(doc.id))
                  }
                  onChange={(event) =>
                    setSelected(
                      event.target.checked
                        ? deletable.map((doc) => doc.id)
                        : [],
                    )
                  }
                />
              </th>
              <th>文档名称 / 来源</th>
              <th>分块</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            {page.items.map((doc) => (
              <tr key={doc.id}>
                <td>
                  <input
                    type="checkbox"
                    aria-label={`选择 ${doc.filename}`}
                    disabled={!deletable.some((item) => item.id === doc.id)}
                    checked={selected.includes(doc.id)}
                    onChange={(event) =>
                      setSelected((value) =>
                        event.target.checked
                          ? [...value, doc.id]
                          : value.filter((id) => id !== doc.id),
                      )
                    }
                  />
                </td>
                <td>
                  <button
                    className="document-name"
                    onClick={() => {
                      setDetail(null);
                      setChunkOffset(0);
                      setDetailId(doc.id);
                    }}
                  >
                    {doc.filename}
                  </button>
                  <small>
                    {doc.relative_path} · {size(doc.size_bytes)}
                    {doc.legacy ? " · 历史文档" : ""}
                  </small>
                  {doc.error && (
                    <small className="document-error">{doc.error}</small>
                  )}
                </td>
                <td>
                  {doc.status === "indexing"
                    ? `${doc.indexed_chunks}/${doc.chunk_count}`
                    : doc.chunk_count || "—"}
                </td>
                <td>
                  <span className={`knowledge-status ${doc.status}`}>
                    {labels[doc.status] || doc.status}
                  </span>
                </td>
                <td>
                  <div className="knowledge-row-actions">
                    <button
                      onClick={() => {
                        setDetail(null);
                        setChunkOffset(0);
                        setDetailId(doc.id);
                      }}
                    >
                      查看
                    </button>
                    <button
                      disabled={
                        busy || !deletable.some((item) => item.id === doc.id)
                      }
                      onClick={() => setDeleting([doc])}
                    >
                      {doc.status === "delete_failed" ? "重试删除" : "删除"}
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!page.items.length && (
          <p className="empty-state" role="status">
            {loading
              ? "正在读取文档…"
              : query || status || type
                ? "没有符合条件的文档。"
                : "还没有文档。导入文件或选择一个文件夹开始。"}
          </p>
        )}
      </div>
      <div className="knowledge-pagination">
        <span>
          共 {page.total} 篇 · 已选择 {selected.length} 篇
        </span>
        <button
          className="button danger"
          disabled={busy || !selected.length}
          onClick={() =>
            setDeleting(page.items.filter((doc) => selected.includes(doc.id)))
          }
        >
          删除所选
        </button>
        <div>
          <button
            className="button"
            disabled={!offset || loading}
            onClick={() => setOffset((value) => Math.max(0, value - 20))}
          >
            上一页
          </button>
          <button
            className="button"
            disabled={offset + 20 >= page.total || loading}
            onClick={() => setOffset((value) => value + 20)}
          >
            下一页
          </button>
        </div>
      </div>
      {jobs.length > 0 && (
        <section className="knowledge-jobs">
          <h2>导入任务</h2>
          {jobs.map((job) => {
            const finished =
              job.total -
              job.counts.queued -
              job.counts.parsing -
              job.counts.indexing;
            return (
              <details
                className="knowledge-card"
                key={job.id}
                open={job.status === "running"}
              >
                <summary>
                  <span>{date(job.created_at)}</span>
                  <span>
                    {finished} / {job.total} 已处理 · 成功 {job.counts.ready} ·
                    跳过 {job.counts.skipped} · 失败{" "}
                    {job.counts.failed + job.counts.rejected}
                  </span>
                </summary>
                <progress
                  aria-label="导入处理进度"
                  value={finished}
                  max={job.total}
                />
                <ul className="import-file-list">
                  {job.items.map((item) => (
                    <li key={item.id}>
                      <span>
                        {item.relative_path}
                        <small>{item.error}</small>
                      </span>
                      <span>
                        {labels[item.status] || item.status}
                        {item.status === "indexing"
                          ? ` · 已写入 ${item.indexed_chunks} 块`
                          : ""}
                      </span>
                    </li>
                  ))}
                </ul>
                {job.counts.failed > 0 && (
                  <button
                    className="button"
                    disabled={busy || job.status === "running"}
                    onClick={() => void retry(job.id)}
                  >
                    重试失败文档
                  </button>
                )}
              </details>
            );
          })}
        </section>
      )}
      <dialog
        ref={confirmDialog}
        onCancel={(event) => {
          if (busy) event.preventDefault();
          else setDeleting([]);
        }}
        aria-labelledby="delete-documents-title"
      >
        <h2 id="delete-documents-title">删除 {deleting.length} 篇文档？</h2>
        <p className="dialog-desc">
          确认后会移除这些文档的检索内容、上传文件和解析产物。
        </p>
        <ul className="import-file-list">
          {deleting.map((doc) => (
            <li key={doc.id}>
              {doc.relative_path}
              <small>{doc.chunk_count} 个分块</small>
            </li>
          ))}
        </ul>
        {error && (
          <p className="form-error" role="alert">
            {error}
          </p>
        )}
        <div className="dialog-buttons">
          <button
            className="button"
            disabled={busy}
            onClick={() => setDeleting([])}
          >
            取消
          </button>
          <button
            className="button danger"
            disabled={busy}
            onClick={() => void remove()}
          >
            {busy ? "正在删除…" : "确认删除"}
          </button>
        </div>
      </dialog>
      <dialog
        className="document-dialog"
        ref={detailDialog}
        onCancel={() => setDetailId(null)}
        aria-labelledby="document-details-title"
      >
        <div className="dialog-heading">
          <h2 id="document-details-title">{detail?.filename || "文档详情"}</h2>
          <button
            className="icon-button"
            aria-label="关闭文档详情"
            onClick={() => setDetailId(null)}
          >
            <Icon name="close" />
          </button>
        </div>
        {detailError && (
          <p className="form-error" role="alert">
            {detailError}
          </p>
        )}
        {detailLoading ? (
          <p role="status">正在读取文档…</p>
        ) : (
          detail && (
            <>
              <dl className="document-metadata">
                <dt>来源路径</dt>
                <dd>{detail.relative_path}</dd>
                <dt>状态</dt>
                <dd>{labels[detail.status]}</dd>
                <dt>文件大小</dt>
                <dd>{size(detail.size_bytes)}</dd>
                <dt>导入时间</dt>
                <dd>{date(detail.created_at)}</dd>
                <dt>文档编号</dt>
                <dd>{detail.id}</dd>
              </dl>
              {detail.error && <p className="form-error">{detail.error}</p>}
              <h3>分块预览 · 共 {chunkTotal} 块</h3>
              {chunks.map((chunk, index) => (
                <article className="document-chunk" key={chunk.id}>
                  <small>分块 {chunkOffset + index + 1}</small>
                  <pre>{chunk.content}</pre>
                </article>
              ))}
              <div className="knowledge-actions">
                <button
                  className="button"
                  disabled={!chunkOffset}
                  onClick={() =>
                    setChunkOffset((value) => Math.max(0, value - 20))
                  }
                >
                  上一页
                </button>
                <button
                  className="button"
                  disabled={chunkOffset + 20 >= chunkTotal}
                  onClick={() => setChunkOffset((value) => value + 20)}
                >
                  下一页
                </button>
              </div>
            </>
          )
        )}
      </dialog>
    </section>
  );
}
