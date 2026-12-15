import { type FormEvent, type KeyboardEvent, useEffect, useRef, useState } from "react";
import { ChatApiError, checkApiHealth, deleteChat, streamChatMessage } from "./api/chat";
import { applyChatEvent, finishReply } from "./chatState";
import { loadWorkspace, newConversation, newId, removeConversation, WORKSPACE_KEY, type Conversation } from "./conversations";
import ReplyProgress from "./components/ReplyProgress";
import MemoryPanel from "./components/MemoryPanel";
import KnowledgePanel from "./components/KnowledgePanel";
import Icon from "./components/Icon";

const suggestions = ["继续上次的视频", "帮我查找最近观看的内容", "搜索知识库中的相关资料"];
export default function App() {
  const [workspace, setWorkspace] = useState(() => loadWorkspace(localStorage));
  const [memoryOpen, setMemoryOpen] = useState(false);
  const [knowledgeOpen, setKnowledgeOpen] = useState(false);
  const [navOpen, setNavOpen] = useState(false);
  const [online, setOnline] = useState<boolean | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<Conversation | null>(null);
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [deleteError, setDeleteError] = useState("");
  const [storageError, setStorageError] = useState("");
  const [memoryVersion, setMemoryVersion] = useState(0);
  const sending = useRef(false);
  const controllerRef = useRef<AbortController | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const deleteDialog = useRef<HTMLDialogElement>(null);
  const current = workspace.conversations.find(c => c.id === workspace.activeId)!;
  function update(id: string, transform: (c: Conversation) => Conversation) {
    setWorkspace(w => ({ ...w, conversations: w.conversations.map(c => c.id === id ? transform(c) : c) }));
  }
  useEffect(() => {
    try {
      localStorage.setItem(WORKSPACE_KEY, JSON.stringify(workspace));
      localStorage.removeItem("ai-agent:conversation-id");
      localStorage.removeItem("ai-agent:messages");
      setStorageError("");
    } catch { setStorageError("浏览器空间不足，当前更改暂时无法保存，请勿刷新页面。"); }
  }, [workspace]);
  useEffect(() => {
    let alive = true;
    const check = () => { void checkApiHealth().then(value => { if (alive) setOnline(value); }); };
    check();
    const timer = window.setInterval(check, 15000);
    window.addEventListener("online", check);
    return () => { alive = false; clearInterval(timer); window.removeEventListener("online", check); };
  }, []);
  useEffect(() => () => controllerRef.current?.abort(), []);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [current.messages, current.id]);
  useEffect(() => { if (deleting) deleteDialog.current?.showModal(); else deleteDialog.current?.close(); }, [deleting]);
  useEffect(() => {
    const onKey = (event: globalThis.KeyboardEvent) => { if (event.key === "Escape" && !document.querySelector("dialog[open]")) { setMemoryOpen(false); setNavOpen(false); } };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  function newChat() {
    setKnowledgeOpen(false);
    const item = newConversation();
    setWorkspace(w => ({ activeId: item.id, conversations: [item, ...w.conversations] }));
    setNavOpen(false);
  }
  async function submit(text: string) {
    const content = text.trim();
    if (!content || sending.current || deleteBusy) return;
    const id = current.id;
    const replyId = newId();
    sending.current = true;
    const controller = new AbortController();
    controllerRef.current = controller;
    setBusyId(id);
    update(id, c => ({ ...c, draft: "", error: undefined,
      title: c.messages.length ? c.title : content.slice(0, 26),
      messages: [...c.messages, { id: newId(), role: "user", content }, { id: replyId, role: "assistant", content: "", status: "running", progress: [] }] }));
    try {
      await streamChatMessage(current.serverId, content, event => {
        if (event.type === "start") setOnline(true);
        update(id, c => ({ ...c, serverId: event.conversation_id,
          messages: c.messages.map(m => m.id === replyId ? applyChatEvent(m, event) : m) }));
      }, controller.signal);
    } catch (error) {
      const detail = error instanceof Error ? error.message : "本轮请求失败，请稍后重试。";
      const interrupted = error instanceof ChatApiError && error.status === 0;
      if (interrupted) setOnline(false);
      update(id, c => ({ ...c, error: detail, messages: c.messages.map(m => m.id === replyId ? finishReply(m, interrupted ? "interrupted" : "failed", detail) : m) }));
    } finally {
      sending.current = false;
      controllerRef.current = null;
      setBusyId(null);
      setMemoryVersion(v => v + 1);
    }
  }
  async function confirmDelete() {
    if (!deleting || deleteBusy || deleting.id === busyId) return;
    setDeleteBusy(true);
    setDeleteError("");
    try {
      if (deleting.serverId) await deleteChat(deleting.serverId);
      setWorkspace(w => removeConversation(w, deleting.id));
      setDeleting(null);
    } catch (error) { setDeleteError(error instanceof Error ? error.message : "删除失败，请重试。"); }
    finally { setDeleteBusy(false); }
  }
  function onSubmit(event: FormEvent) { event.preventDefault(); void submit(current.draft); }
  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); void submit(current.draft); }
  }
  const connection = online === null ? "正在连接 Agent" : online ? "Agent 已连接" : "Agent 未连接";
  const dot = `status-dot ${online === null ? "checking" : online ? "connected" : "offline"}`;
  return <div className={`app ${memoryOpen ? "" : "closed"} ${navOpen ? "nav-open" : ""}`}>
    {navOpen && <button className="nav-shade" aria-label="关闭导航" onClick={() => setNavOpen(false)} />}
    <aside className="rail" aria-label="会话导航">
      <div className="brand"><span className="brand-symbol"><Icon name="spark" /></span>栖知 <small>QIZHI</small></div>
      <button className="new new-chat-button" onClick={newChat}><Icon name="plus" />新建对话<span>＋</span></button>
      <div className="rail-label">你的空间</div>
      <button className={`nav-button ${knowledgeOpen ? "" : "active"}`} onClick={() => { setKnowledgeOpen(false); setMemoryOpen(false); setNavOpen(false); }}><Icon name="chat" />对话</button>
      <button className={`nav-button ${memoryOpen ? "selected" : ""}`} id="rail-memory" aria-expanded={memoryOpen} aria-controls="memory-panel" onClick={() => { setMemoryOpen(v => !v); setNavOpen(false); }}><Icon name="memory" />长期记忆<span className="nav-hint">{memoryOpen ? "收起" : "展开"}</span></button>
      <button className={`nav-button ${knowledgeOpen ? "active" : ""}`} onClick={() => { setKnowledgeOpen(true); setMemoryOpen(false); setNavOpen(false); }}><Icon name="book" />知识库</button>
      <div className="rail-label">最近对话 <span>{workspace.conversations.length}</span></div>
      <div className="history-list">{workspace.conversations.map(c => <div key={c.id} className={`history-row ${c.id === current.id ? "selected" : ""}`}>
        <button className="history" aria-current={c.id === current.id ? "page" : undefined} onClick={() => { setWorkspace(w => ({ ...w, activeId: c.id })); setKnowledgeOpen(false); setNavOpen(false); }}><Icon name="chat" /><span>{c.title}</span>{busyId === c.id && <i className="small-spinner" aria-label="正在回复" />}</button>
        <button className="delete-chat icon-button" disabled={c.id === busyId || deleteBusy} aria-label={`删除对话：${c.title}`} onClick={() => { setDeleteError(""); setDeleting(c); }}><Icon name="trash" /></button>
      </div>)}</div>
      <div className="rail-bottom"><div className="profile"><div className="avatar">我</div><div><b>我的个人空间</b><small role="status"><span className={dot} />{connection}</small></div></div><p className="rail-note">随时开始，一起思考</p></div>
    </aside>
    <main className="workspace">
      <header className="topbar"><div className="breadcrumbs"><button className="mobile-menu icon-button" aria-label="打开会话列表" onClick={() => setNavOpen(true)}><Icon name="menu" /></button><span className="space-label">个人空间</span><i>/</i><span className="project-dot" /><strong>{knowledgeOpen ? "知识库" : current.title}</strong></div><button className="memory-toggle" aria-expanded={memoryOpen} aria-controls="memory-panel" onClick={() => setMemoryOpen(v => !v)}><Icon name="memory" /><span>长期记忆</span></button></header>
      <div hidden={!knowledgeOpen} className="knowledge-host"><KnowledgePanel /></div>
      <div hidden={knowledgeOpen} className="chat-host">
      <section className="conversation" aria-label="聊天消息">
        {current.messages.length === 0 ? <div className="welcome"><div className="topic-kicker"><Icon name="spark" />更懂你的个人助手</div><h1>从一个问题，<br />开始新的思考。</h1><p>一起整理想法、继续学习，<br className="mobile-break" />也记住那些对你重要的事。</p><div className="suggestions">{suggestions.map((s, i) => <button key={s} disabled={!!busyId} onClick={() => void submit(s)}><span className="suggestion-number">0{i + 1}</span>{s}<span>↗</span></button>)}</div><div className="welcome-note"><Icon name="memory" />你的长期记忆，可以随时查看和管理。</div></div>
          : <div className="message-list">{current.messages.map(m => <article key={m.id} className={`message ${m.role}`}><div className="message-label">{m.role === "assistant" && <span className="mini-logo"><Icon name="spark" /></span>}{m.role === "assistant" ? "栖知" : "你"}</div><div className={m.role === "user" ? "bubble" : "answer"}>{m.role === "assistant" && m.status && <ReplyProgress steps={m.progress || []} status={m.status} />}{m.content && <div className="message-content">{m.content}</div>}</div></article>)}</div>}
        <div ref={endRef} />
      </section>
      {(current.error || storageError) && <div className="error-banner" role="alert">{storageError || current.error}<button aria-label="关闭提示" onClick={() => update(current.id, c => ({ ...c, error: undefined }))}>×</button></div>}
      <div className="composer-area"><form className="composer" onSubmit={onSubmit}><textarea aria-label="输入消息" placeholder="有什么想继续讨论的？" maxLength={10000} value={current.draft} onChange={e => update(current.id, c => ({ ...c, draft: e.target.value }))} onKeyDown={onKeyDown} /><div className="composer-controls"><span className="model"><Icon name="spark" />个人助手</span><span className="composer-status">{busyId ? busyId === current.id ? "正在处理本轮回复…" : "其他对话正在回复…" : ""}</span><button className="send-button" aria-label="发送消息" disabled={!current.draft.trim() || !!busyId || deleteBusy}><Icon name="arrow" /></button></div></form><div className="composer-foot"><span>对话保存在此浏览器 · 记忆跨对话使用</span><span>Enter 发送 · Shift + Enter 换行</span></div></div>
      </div>
    </main>
    {memoryOpen && <><button className="mobile-shade" aria-label="关闭长期记忆面板" onClick={() => setMemoryOpen(false)} /><MemoryPanel onClose={() => setMemoryOpen(false)} refreshKey={memoryVersion} /></>}
    <dialog ref={deleteDialog} onCancel={e => { if (deleteBusy) e.preventDefault(); else setDeleting(null); }} aria-labelledby="delete-chat-title"><h2 id="delete-chat-title">删除这段对话？</h2><p className="dialog-desc">将删除此浏览器中的对话和服务端对应的会话历史。长期记忆会保留。</p><div className="delete-content">{deleting?.title}</div>{deleteError && <p role="alert" className="form-error">{deleteError}</p>}<div className="dialog-buttons"><button className="button" disabled={deleteBusy} onClick={() => setDeleting(null)}>取消</button><button className="button danger" disabled={deleteBusy} onClick={() => void confirmDelete()}>{deleteBusy ? "正在删除…" : "确认删除"}</button></div></dialog>
  </div>;
}
