import React, { useState, useContext, useRef, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { AgentRole, streamAgentMessage } from "../../services/Agent";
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

function formatStatusLabel(statusText: string): string {
  return statusText.replace(/(?:\.{2,}|…)+\s*$/, "").trim() || "Thinking";
}

function FormattedMessage({
  text,
  onNavigateProduct,
}: {
  text: string;
  onNavigateProduct: (productId: string) => void;
}) {
  const renderInline = (line: string, keyPrefix: string) => {
    const parts = line.split(/(\*\*\[[^\]]+\]\(\/products\/[^)]+\)\*\*|\[[^\]]+\]\(\/products\/[^)]+\)|\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g);
    return parts.map((part, idx) => {
      const key = `${keyPrefix}-${idx}`;
      if (!part) return null;

      const cleanLink = part.replace(/^\*\*|\*\*$/g, "");
      const linkMatch = cleanLink.match(/^\[([^\]]+)\]\(\/products\/([^)]+)\)$/);
      if (linkMatch) {
        const [, label, slug] = linkMatch;
        return (
          <button
            key={key}
            type="button"
            onClick={() => onNavigateProduct(slug)}
            style={{
              background: "none",
              border: "none",
              padding: 0,
              color: "#2563eb",
              fontWeight: 600,
              textDecoration: "underline",
              cursor: "pointer",
              font: "inherit",
            }}
          >
            {label}
          </button>
        );
      }

      if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
        return <strong key={key} style={{ fontWeight: 600, color: "#111827" }}>{part.slice(2, -2)}</strong>;
      }
      if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
        return <em key={key}>{part.slice(1, -1)}</em>;
      }
      if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
        return (
          <code key={key} style={{ backgroundColor: "#f3f4f6", padding: "1px 5px", borderRadius: 4, fontSize: "0.9em" }}>
            {part.slice(1, -1)}
          </code>
        );
      }
      return <React.Fragment key={key}>{part}</React.Fragment>;
    });
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
      {text.split("\n").map((rawLine, lineIdx) => {
        const trimmed = rawLine.trim();
        if (!trimmed) return <div key={`sp-${lineIdx}`} style={{ height: 4 }} />;

        // Standalone bold section header (e.g., **Footwear**) or ### Heading
        const headingMatch = trimmed.match(/^#{1,3}\s+(.*)$/);
        const isBoldHeader =
          trimmed.startsWith("**") && trimmed.endsWith("**") && trimmed.indexOf("**", 2) === trimmed.length - 2;
        if (headingMatch || isBoldHeader) {
          const title = headingMatch ? headingMatch[1] : trimmed.slice(2, -2);
          return (
            <div key={`h-${lineIdx}`} style={{ fontWeight: 700, fontSize: 13.5, color: "#111827", marginTop: lineIdx > 0 ? 6 : 0 }}>
              {renderInline(title, `h-${lineIdx}`)}
            </div>
          );
        }

        // Bullet list (- or *)
        const bulletMatch = rawLine.match(/^(\s*)[-*]\s+(.*)$/);
        if (bulletMatch) {
          return (
            <div key={`li-${lineIdx}`} style={{ display: "flex", gap: 6, paddingLeft: bulletMatch[1].length > 0 ? 14 : 0 }}>
              <span style={{ color: "#6b7280", fontWeight: 700 }}>•</span>
              <span style={{ flex: 1 }}>{renderInline(bulletMatch[2], `li-${lineIdx}`)}</span>
            </div>
          );
        }

        // Numbered list (1. ...)
        const numMatch = rawLine.match(/^(\s*)(\d+\.)\s+(.*)$/);
        if (numMatch) {
          return (
            <div key={`ol-${lineIdx}`} style={{ display: "flex", gap: 6, paddingLeft: numMatch[1].length > 0 ? 14 : 0 }}>
              <span style={{ color: "#4b5563", fontWeight: 600 }}>{numMatch[2]}</span>
              <span style={{ flex: 1 }}>{renderInline(numMatch[3], `ol-${lineIdx}`)}</span>
            </div>
          );
        }

        const isIndented = rawLine.startsWith("  ");
        return (
          <div key={`p-${lineIdx}`} style={{ paddingLeft: isIndented ? 12 : 0, color: isIndented ? "#4b5563" : "inherit", fontSize: isIndented ? 12.5 : 13.5 }}>
            {renderInline(trimmed, `p-${lineIdx}`)}
          </div>
        );
      })}
    </div>
  );
}

export default function AgentChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [role, setRole] = useState<AgentRole>("customer");
  const [threadId, setThreadId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [statusText, setStatusText] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      sender: "agent",
      text: "Hi! I'm your AI Store Assistant. Ask me to find products, check sizes, manage your cart, or switch to Admin mode for store analytics.",
    },
  ]);

  const { setCart } = useContext(CartContext);
  const navigate = useNavigate();
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, statusText, isOpen]);

  const handleRoleSwitch = (nextRole: AgentRole) => {
    if (nextRole === role || loading) return;
    setRole(nextRole);
    setThreadId(null);
    setStatusText(null);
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
    const agentMsgId = `a-${Date.now() + 1}`;

    setMessages((prev) => [...prev, userMsg]);
    if (!textOverride) setInput("");
    setLoading(true);
    setStatusText("Thinking...");

    let hasCreatedAgentBubble = false;
    let needsParagraphBreak = false;

    try {
      await streamAgentMessage(trimmed, role, threadId, {
        onMeta: (meta) => {
          setThreadId(meta.thread_id);
        },
        onStatus: (status) => {
          if (hasCreatedAgentBubble) {
            needsParagraphBreak = true;
          } else {
            setStatusText(status);
          }
        },
        onToken: (token) => {
          setStatusText(null);
          if (!hasCreatedAgentBubble) {
            hasCreatedAgentBubble = true;
            setMessages((prev) => [
              ...prev,
              { id: agentMsgId, sender: "agent", text: token },
            ]);
          } else {
            const prefix = needsParagraphBreak ? "\n\n" : "";
            needsParagraphBreak = false;
            setMessages((prev) =>
              prev.map((m) =>
                m.id === agentMsgId ? { ...m, text: m.text + prefix + token } : m
              )
            );
          }
        },
      });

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
      setStatusText(null);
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
                {m.sender === "agent" ? (
                  <FormattedMessage
                    text={m.text}
                    onNavigateProduct={(productId) => navigate(`/products/${productId}`)}
                  />
                ) : (
                  <span style={{ whiteSpace: "pre-wrap" }}>{m.text}</span>
                )}
              </div>
            ))}
            {loading && statusText && (
              <div
                className="agent-status-bubble"
                role="status"
                aria-live="polite"
              >
                <div className="agent-status-row">
                  <span className="agent-status-avatar" aria-hidden="true">
                    AI
                  </span>
                  <span key={statusText} className="agent-status-label">
                    {formatStatusLabel(statusText)}
                  </span>
                  <span className="agent-status-dots" aria-hidden="true">
                    <span className="agent-status-dot" />
                    <span className="agent-status-dot" />
                    <span className="agent-status-dot" />
                  </span>
                </div>
                <div className="agent-status-shimmer" aria-hidden="true" />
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
