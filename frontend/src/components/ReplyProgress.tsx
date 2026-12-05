import { useEffect, useState } from "react";
import type { ReplyStatus, ReplyStep } from "../types/chat";

type Props = { steps: ReplyStep[]; status: ReplyStatus };
const statusText = { running: "进行中", completed: "已完成", failed: "未成功", skipped: "已跳过" };

export default function ReplyProgress({ steps, status }: Props) {
  const hasWarning = steps.some(step => step.status === "failed");
  const [open, setOpen] = useState(status !== "completed" || hasWarning);
  useEffect(() => {
    if (status !== "running") setOpen(status !== "completed" || hasWarning);
  }, [status, hasWarning]);
  const current = [...steps].reverse().find(step => step.status === "running");
  const label = status === "running" ? current?.label || "等待服务响应"
    : status === "completed" ? hasWarning ? "回复已完成，部分步骤未成功" : "处理已完成"
    : status === "interrupted" ? "连接已中断，结果未确认" : "本轮处理未完成";

  return (
    <details className={`reply-progress ${status}`} open={open} onToggle={event => setOpen(event.currentTarget.open)}>
      <summary>
        <span className={`reply-progress-mark ${status}`} aria-hidden="true">{status === "running" ? "" : status === "completed" ? "✓" : "!"}</span>
        <span className="reply-progress-title" role="status" aria-live="polite">{label}</span>
        <span className="reply-progress-count">{steps.length ? `${steps.filter(step => step.status !== "running").length} 个步骤已结束` : status === "running" ? "处理中" : "尚无执行步骤"}</span>
        <span className="reply-progress-chevron" aria-hidden="true">⌄</span>
      </summary>
      {steps.length > 0 ? (
        <ol className="reply-progress-steps">
          {steps.map(step => (
            <li key={step.id} className={step.status}>
              <span className="reply-step-mark" aria-hidden="true">{step.status === "completed" ? "✓" : step.status === "failed" ? "!" : step.status === "skipped" ? "–" : "·"}</span>
              <div><strong>{step.label}</strong>{step.message && <p>{step.message}</p>}</div>
              <span className="reply-step-status">{statusText[step.status]}</span>
            </li>
          ))}
        </ol>
      ) : <p className="reply-progress-waiting">{status === "running" ? "请求已发出，等待后端执行状态。" : "本轮没有可确认的执行步骤。"}</p>}
    </details>
  );
}
