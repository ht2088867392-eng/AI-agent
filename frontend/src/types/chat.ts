export type MessageRole = "user" | "assistant";

export type ChatMessage = {
  id: string;
  role: MessageRole;
  content: string;
  progress?: ReplyStep[];
  status?: ReplyStatus;
};

export type ReplyStatus = "running" | "completed" | "failed" | "interrupted";
export type StepStatus = "running" | "completed" | "failed" | "skipped";
export type ReplyStep = {
  id: string;
  label: string;
  status: StepStatus;
  message?: string;
};

export type ChatStreamEvent = {
  request_id: string;
  conversation_id: string;
} & (
  | { type: "start" | "done" }
  | { type: "progress"; step_id: string; label: string; status: StepStatus; message?: string }
  | { type: "reply"; reply: string }
  | { type: "error"; message: string }
);

export type ChatResponse = {
  conversation_id: string;
  reply: string;
};
