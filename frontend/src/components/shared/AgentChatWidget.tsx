import React, { useState, useContext, useRef, useEffect } from "react";
import { AgentRole, sendAgentMessage } from "../../services/Agent";
import { CartContext } from "../../App";
import { getCart } from "../../services/Cart";

interface ChatMessage {
  id: string;
  sender: "user" | "agent" | "error";
  text: string;
}

const CUSTOMER_PROMPTS = [
  "Show products under $100",
  "What's in my cart?",
  "Show my past orders",
];

const ADMIN_PROMPTS = [
  "Give me a store sales summary",
  "Top 5 best-selling products",
  "Check low stock alerts",
];

export default function AgentChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [role, setRole] = useState<AgentRole>("customer");
  const [threadId, setThreadId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      sender: "agent",
      text: "Hi! I'm your AI Store Assistant. Ask me to find products, check sizes, manage your cart, or switch to Admin mode for store analytics.",
    },
  ]);

  const { setCart } = useContext(CartContext);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isOpen]);

  const handleRoleSwitch = (nextRole: AgentRole) => {
    if (nextRole === role) return;
    setRole(nextRole);
    setThreadId(null); // Start a fresh memory thread when switching personas
    setMessages([
      {
        id: `switch-${Date.now()}`,
        sender: "agent",
        text:
          nextRole === "admin"
            ? "Switched to Store Operations & Analytics (Admin) mode. Ask about revenue, top sellers, or low inventory."
            : "Switched to AI Shopping Assistant (Customer) mode. How can I help you shop today?",
      },
    ]);
  };

  const handleSend = async (textOverride?: string) => {
    const trimmed = (textOverride ?? input).trim();
    if (!trimmed || loading) return;

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      sender: "user",
      text: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    if (!textOverride) setInput("");
    setLoading(true);

    try {
      const res = await sendAgentMessage(trimmed, role, threadId);
      setThreadId(res.thread_id ?? null);
      setMessages((prev) => [
        ...prev,
        { id: `a-${Date.now()}`, sender: "agent", text: res.reply },
      ]);

      // Refresh frontend cart state if logged in and in customer mode
      if (role === "customer" && localStorage.getItem("accessToken")) {
        getCart()
          .then(setCart)
          .catch(() => {});
      }
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `e-${Date.now()}`,
          sender: "error",
          text: err?.message || "Something went wrong.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const quickPrompts = role === "admin" ? ADMIN_PROMPTS : CUSTOMER_PROMPTS;

  return (
    <div style={{ position: "fixed", bottom: 24, right: 24, zIndex: 9999, fontFamily: "inherit" }}>
      {isOpen && (
        <div
          style={{
            width: 380,
            maxWidth: "calc(100vw - 32px)",
            height: 520,
            maxHeight: "calc(100vh - 100px)",
            backgroundColor: "#ffffff",
            borderRadius: 16,
            boxShadow: "0 12px 36px rgba(0,0,0,0.18)",
            border: "1px solid #e5e7eb",
            display: "flex",
            flexDirection: "column",
            overflow: "hidden",
            marginBottom: 12,
          }}
        >
          {/* Header */}
          <div
            style={{
              padding: "14px 16px",
              backgroundColor: role === "admin" ? "#1e1b4b" : "#111827",
              color: "#ffffff",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
            }}
          >
            <div>
              <div style={{ fontWeight: 600, fontSize: 15 }}>
                {role === "admin" ? "Store Ops AI (Admin)" : "AI Shopping Assistant"}
              </div>
              <div style={{ fontSize: 11, opacity: 0.8 }}>
                {localStorage.getItem("accessToken") ? "Signed in" : "Browsing as guest"}
              </div>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <button
                type="button"
                onClick={() => handleRoleSwitch("customer")}
                style={{
                  padding: "4px 8px",
                  fontSize: 11,
                  borderRadius: 6,
                  border: "none",
                  cursor: "pointer",
                  fontWeight: 600,
                  backgroundColor: role === "customer" ? "#ffffff" : "rgba(255,255,255,0.15)",
                  color: role === "customer" ? "#111827" : "#ffffff",
                }}
              >
                Shop
              </button>
              <button
                type="button"
                onClick={() => handleRoleSwitch("admin")}
                style={{
                  padding: "4px 8px",
                  fontSize: 11,
                  borderRadius: 6,
                  border: "none",
                  cursor: "pointer",
                  fontWeight: 600,
                  backgroundColor: role === "admin" ? "#ffffff" : "rgba(255,255,255,0.15)",
                  color: role === "admin" ? "#1e1b4b" : "#ffffff",
                }}
              >
                Admin
              </button>
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                aria-label="Close chat"
                style={{
                  marginLeft: 4,
                  background: "transparent",
                  border: "none",
                  color: "#ffffff",
                  fontSize: 18,
                  cursor: "pointer",
                  lineHeight: 1,
                }}
              >
                ×
              </button>
            </div>
          </div>

          {/* Messages */}
          <div
            style={{
              flex: 1,
              padding: 14,
              overflowY: "auto",
              display: "flex",
              flexDirection: "column",
              gap: 10,
              backgroundColor: "#f9fafb",
              textAlign: "left",
            }}
          >
            {messages.map((m) => (
              <div
                key={m.id}
                style={{
                  alignSelf: m.sender === "user" ? "flex-end" : "flex-start",
                  maxWidth: "85%",
                  padding: "10px 13px",
                  borderRadius: 12,
                  fontSize: 13.5,
                  lineHeight: 1.45,
                  whiteSpace: "pre-wrap",
                  backgroundColor:
                    m.sender === "user"
                      ? "#111827"
                      : m.sender === "error"
                      ? "#fef2f2"
                      : "#ffffff",
                  color:
                    m.sender === "user"
                      ? "#ffffff"
                      : m.sender === "error"
                      ? "#b91c1c"
                      : "#1f2937",
                  border:
                    m.sender === "user"
                      ? "none"
                      : m.sender === "error"
                      ? "1px solid #fecaca"
                      : "1px solid #e5e7eb",
                }}
              >
                {m.text}
              </div>
            ))}
            {loading && (
              <div
                style={{
                  alignSelf: "flex-start",
                  padding: "8px 12px",
                  borderRadius: 12,
                  fontSize: 12.5,
                  color: "#6b7280",
                  backgroundColor: "#ffffff",
                  border: "1px solid #e5e7eb",
                }}
              >
                Thinking...
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Quick prompts */}
          <div
            style={{
              padding: "8px 12px",
              borderTop: "1px solid #f3f4f6",
              backgroundColor: "#ffffff",
              display: "flex",
              gap: 6,
              overflowX: "auto",
            }}
          >
            {quickPrompts.map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => handleSend(p)}
                disabled={loading}
                style={{
                  whiteSpace: "nowrap",
                  fontSize: 11.5,
                  padding: "4px 10px",
                  borderRadius: 999,
                  border: "1px solid #d1d5db",
                  backgroundColor: "#f9fafb",
                  color: "#374151",
                  cursor: "pointer",
                }}
              >
                {p}
              </button>
            ))}
          </div>

          {/* Input */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            style={{
              padding: 10,
              borderTop: "1px solid #e5e7eb",
              backgroundColor: "#ffffff",
              display: "flex",
              gap: 8,
            }}
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                role === "admin" ? "Ask about sales or stock..." : "Ask about products or your cart..."
              }
              style={{
                flex: 1,
                padding: "9px 12px",
                borderRadius: 8,
                border: "1px solid #d1d5db",
                fontSize: 13.5,
                outline: "none",
              }}
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              style={{
                padding: "9px 14px",
                borderRadius: 8,
                border: "none",
                backgroundColor: "#111827",
                color: "#ffffff",
                fontWeight: 600,
                fontSize: 13.5,
                cursor: loading || !input.trim() ? "not-allowed" : "pointer",
                opacity: loading || !input.trim() ? 0.5 : 1,
              }}
            >
              Send
            </button>
          </form>
        </div>
      )}

      {/* Floating Toggle Button */}
      <div style={{ display: "flex", justifyContent: "flex-end" }}>
        <button
          type="button"
          onClick={() => setIsOpen((prev) => !prev)}
          style={{
            padding: "12px 18px",
            borderRadius: 999,
            border: "none",
            backgroundColor: "#111827",
            color: "#ffffff",
            fontWeight: 600,
            fontSize: 14,
            boxShadow: "0 8px 20px rgba(0,0,0,0.22)",
            cursor: "pointer",
            display: "flex",
            alignItems: "center",
            gap: 8,
          }}
        >
          {isOpen ? "Close AI" : "Ask AI Assistant"}
        </button>
      </div>
    </div>
  );
}
