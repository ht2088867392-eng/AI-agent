import { type FormEvent, useEffect, useRef, useState } from "react";
import { deleteMemory, listMemories, saveMemory, type Memory, type MemoryPage } from "../api/memory";
import Icon from "./Icon";

export default function MemoryPanel({ onClose, refreshKey }: { onClose: () => void; refreshKey: number }) {
  const [queryInput, setQueryInput] = useState("");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState<MemoryPage>({ items: [], has_more: false });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [revision, setRevision] = useState(0);
  const [editor, setEditor] = useState<{ id: string | null; content: string } | null>(null);
  const [deleting, setDeleting] = useState<Memory | null>(null);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");
  const [notice, setNotice] = useState("");
  const editDialog = useRef<HTMLDialogElement>(null);
  const deleteDialog = useRef<HTMLDialogElement>(null);
  const requestRef = useRef<AbortController | null>(null);
  const version = useRef(0);
  const mutation = useRef(false);
  const mounted = useRef(true);
  const loadingRef = useRef(false);
  async function load(offset: number) {
    const serial = ++version.current;
    requestRef.current?.abort();
    const controller = new AbortController();
    requestRef.current = controller;
    loadingRef.current = true;
    setLoading(true);
    setError("");
    try {
      const result = await listMemories(query, offset, controller.signal);
      if (serial !== version.current || !mounted.current) return;
      setPage(previous => ({ has_more: result.has_more, items: offset ? [...previous.items, ...result.items.filter(m => !previous.items.some(old => old.id === m.id))] : result.items }));
    } catch (failure) {
      if (!controller.signal.aborted && mounted.current && serial === version.current) setError(failure instanceof Error ? failure.message : "读取记忆失败。");
    } finally {
      if (mounted.current && serial === version.current) { setLoading(false); loadingRef.current = false; }
    }
  }
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; ++version.current; requestRef.current?.abort(); }; }, []);
  useEffect(() => { setPage({ items: [], has_more: false }); void load(0); }, [query, revision, refreshKey]);
  useEffect(() => { if (editor) editDialog.current?.showModal(); else editDialog.current?.close(); }, [editor !== null]);
  useEffect(() => { if (deleting) deleteDialog.current?.showModal(); else deleteDialog.current?.close(); }, [deleting]);
  function search(event: FormEvent) { event.preventDefault(); const next = queryInput.trim(); if (next === query) setRevision(r => r + 1); else setQuery(next); }
  async function save(event: FormEvent) {
    event.preventDefault();
    if (!editor || mutation.current || !editor.content.trim()) return;
    mutation.current = true; setSaving(true); setFormError("");
    try {
      await saveMemory(editor.id, editor.content.trim());
      if (!mounted.current) return;
      setNotice(editor.id ? "记忆已更新" : "记忆已添加");
      setEditor(null); setRevision(r => r + 1);
    } catch (failure) { if (mounted.current) setFormError(failure instanceof Error ? failure.message : "保存失败。"); }
    finally { mutation.current = false; if (mounted.current) setSaving(false); }
  }
  async function remove() {
    if (!deleting || mutation.current) return;
    mutation.current = true; setSaving(true); setFormError("");
    try {
      await deleteMemory(deleting.id);
      if (!mounted.current) return;
      setDeleting(null); setNotice("记忆已删除，已有聊天内容会保留。"); setRevision(r => r + 1);
    } catch (failure) { if (mounted.current) setFormError(failure instanceof Error ? failure.message : "删除失败。"); }
    finally { mutation.current = false; if (mounted.current) setSaving(false); }
  }
  function date(value: string | null) {
    if (!value) return "";
    const parsed = new Date(value);
    return Number.isNaN(parsed.getTime()) ? "" : parsed.toLocaleDateString("zh-CN");
  }
  return <aside id="memory-panel" className="memory-panel" aria-label="长期记忆管理">
    <header className="panel-top"><div className="panel-title"><Icon name="memory" />长期记忆</div><div className="panel-tools"><button className="icon-button" aria-label="刷新记忆" disabled={loading || saving} onClick={() => setRevision(r => r + 1)}>↻</button><button className="icon-button" aria-label="收起记忆面板" onClick={onClose}><Icon name="close" /></button></div></header>
    <div className="panel-content"><p className="panel-desc">你希望我记住的事，都在这里。<br />随时查看、更正，或让它们被忘记。</p>
      <form className="search-box" onSubmit={search}><input aria-label="搜索长期记忆" placeholder="查找一条记忆…" maxLength={1000} value={queryInput} onChange={e => setQueryInput(e.target.value)} /><button type="submit">搜索</button>{(queryInput || query) && <button type="button" aria-label="清空搜索" onClick={() => { setQueryInput(""); setQuery(""); }}>×</button>}</form>
      <div className="list-label"><span>{query ? "相关记忆" : "已保存的记忆"}</span><span>已显示 {page.items.length} 条{page.has_more ? " · 还有更多" : ""}</span></div>
      {notice && <p className="memory-meta" role="status">{notice}</p>}
      {error && <div className="form-error" role="alert">{error}<button className="button" onClick={() => setRevision(r => r + 1)}>重试</button></div>}
      <div className="memory-list">{page.items.map(memory => <article className="memory-item" key={memory.id}><p>{memory.content}</p><div className="memory-meta">{memory.updated_at ? "更新于 " + date(memory.updated_at) : memory.created_at ? "保存于 " + date(memory.created_at) : "长期记忆"}</div><div className="item-actions"><button disabled={saving} onClick={() => { setFormError(""); setEditor({ id: memory.id, content: memory.content }); }}>编辑</button><button disabled={saving} onClick={() => { setFormError(""); setDeleting(memory); }}>删除</button></div></article>)}</div>
      {loading ? <p className="loading-state" role="status">正在读取记忆…</p> : !error && !page.items.length ? <p className="empty-state">{query ? "没有找到相关记忆，试试其他关键词。" : "这里还没有记忆。\n从一条偏好或一个长期目标开始吧。"}</p> : null}
      {page.has_more && <button className="button" disabled={loading} onClick={() => { if (!loadingRef.current) void load(page.items.length); }}>加载更多</button>}
      <button className="add-memory" disabled={saving} onClick={() => { setFormError(""); setEditor({ id: null, content: "" }); }}><Icon name="plus" />添加一条记忆</button>
    </div>
    <footer className="panel-footer"><Icon name="memory" /><span>记忆跨对话使用。<br />删除记忆不会清除已有的聊天记录。</span></footer>
    <dialog ref={editDialog} aria-labelledby="memory-editor-title" onCancel={e => { if (saving) e.preventDefault(); else setEditor(null); }}><form onSubmit={save}><div className="dialog-heading"><h2 id="memory-editor-title">{editor?.id ? "编辑记忆" : "添加记忆"}</h2><button type="button" className="icon-button" disabled={saving} aria-label="关闭编辑窗口" onClick={() => setEditor(null)}><Icon name="close" /></button></div><p className="dialog-desc">写下一条希望助手长期记住的事实或偏好。</p><label className="dialog-label" htmlFor="memory-content">记忆内容</label><textarea autoFocus className="editor" id="memory-content" required maxLength={2000} disabled={saving} value={editor?.content || ""} onChange={e => setEditor(previous => previous ? { ...previous, content: e.target.value } : previous)} /><div className="char-count">{editor?.content.length || 0} / 2,000</div>{formError && <p className="form-error" role="alert">{formError}</p>}<div className="dialog-buttons"><button className="button" type="button" disabled={saving} onClick={() => setEditor(null)}>取消</button><button className="button primary" disabled={saving || !editor?.content.trim()}>{saving ? "正在保存…" : "保存记忆"}</button></div></form></dialog>
    <dialog ref={deleteDialog} aria-labelledby="delete-memory-title" onCancel={e => { if (saving) e.preventDefault(); else setDeleting(null); }}><h2 id="delete-memory-title">忘记这条记忆？</h2><p className="dialog-desc">这条记忆会从长期记忆中删除，已有聊天内容仍会保留。</p><div className="delete-content">{deleting?.content}</div>{formError && <p className="form-error" role="alert">{formError}</p>}<div className="dialog-buttons"><button className="button" disabled={saving} onClick={() => setDeleting(null)}>保留记忆</button><button className="button danger" disabled={saving} onClick={() => void remove()}>{saving ? "正在删除…" : "确认删除"}</button></div></dialog>
  </aside>;
}
