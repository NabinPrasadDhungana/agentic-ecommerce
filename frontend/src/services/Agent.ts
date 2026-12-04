import { BACKEND_URL } from "../constants";

export type AgentRole = "customer" | "admin";

export interface IStreamCallbacks {
  onMeta?: (meta: { thread_id: string; role: AgentRole }) => void;
  onStatus?: (statusText: string) => void;
  onToken?: (tokenText: string) => void;
}

export async function streamAgentMessage(
  message: string,
  role: AgentRole,
  threadId: string | null,
  callbacks: IStreamCallbacks
): Promise<void> {
  const token = localStorage.getItem("accessToken");
  const res = await fetch(`${BACKEND_URL}/agent/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({
      message,
      role,
      thread_id: threadId || undefined,
    }),
  });

  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.detail || "Failed to reach AI assistant");
  }

  if (!res.body) {
    throw new Error("Streaming not supported by browser");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() || "";

    for (const part of parts) {
      const line = part.trim();
      if (!line.startsWith("data:")) continue;
      const jsonStr = line.slice(5).trim();
      if (!jsonStr) continue;

      const evt = JSON.parse(jsonStr);
      if (evt.type === "meta") {
        callbacks.onMeta?.({ thread_id: evt.thread_id, role: evt.role });
      } else if (evt.type === "status") {
        callbacks.onStatus?.(evt.text);
      } else if (evt.type === "token") {
        callbacks.onToken?.(evt.text);
      } else if (evt.type === "error") {
        throw new Error(evt.text);
      }
    }
  }
}
