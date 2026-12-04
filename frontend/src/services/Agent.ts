import { BACKEND_URL } from "../constants";

export type AgentRole = "customer" | "admin";

export interface IAgentChatResponse {
  reply: string;
  role: AgentRole;
  user_email?: string | null;
  thread_id: string;
}

export async function sendAgentMessage(
  message: string,
  role: AgentRole,
  threadId?: string | null
): Promise<IAgentChatResponse> {
  const token = localStorage.getItem("accessToken");
  const res = await fetch(`${BACKEND_URL}/agent/chat`, {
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

  const body = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(body?.detail || "Failed to reach AI assistant");
  }
  return body as IAgentChatResponse;
}
