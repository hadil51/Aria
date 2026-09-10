import { useCallback, useEffect, useRef, useState } from "react";
import { ChatMessage, Citation, fetchHistory, streamChat } from "../lib/api";

function createThreadId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `thread-${Date.now()}`;
}

function loadThreadId(): string {
  const existing = localStorage.getItem("aria_thread_id");
  if (existing) return existing;
  const created = createThreadId();
  localStorage.setItem("aria_thread_id", created);
  return created;
}

export function useChatStream() {
  const [threadId, setThreadId] = useState(loadThreadId);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const hydratedRef = useRef(false);

  useEffect(() => {
    let cancelled = false;
    hydratedRef.current = false;
    fetchHistory(threadId)
      .then((history) => {
        if (!cancelled) {
          setMessages(history);
          hydratedRef.current = true;
        }
      })
      .catch(() => {
        if (!cancelled) {
          setMessages([]);
          hydratedRef.current = true;
        }
      });
    return () => {
      cancelled = true;
    };
  }, [threadId]);

  const sendMessage = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || isStreaming) return;

      setError(null);
      setIsStreaming(true);
      const userMessage: ChatMessage = {
        id: `user-${Date.now()}`,
        role: "user",
        content: trimmed,
      };
      const assistantId = `assistant-${Date.now()}`;
      setMessages((prev) => [
        ...prev,
        userMessage,
        { id: assistantId, role: "assistant", content: "", citations: [], declined: false },
      ]);

      try {
        await streamChat(threadId, trimmed, {
          onToken: (token) => {
            setMessages((prev) =>
              prev.map((msg) =>
                msg.id === assistantId ? { ...msg, content: msg.content + token } : msg
              )
            );
          },
          onMetadata: (meta: {
            declined: boolean;
            citations: Citation[];
            final_answer: string;
          }) => {
            setMessages((prev) =>
              prev.map((msg) =>
                msg.id === assistantId
                  ? {
                      ...msg,
                      content: meta.final_answer || msg.content,
                      citations: meta.citations || [],
                      declined: meta.declined,
                    }
                  : msg
              )
            );
          },
          onError: (message) => setError(message),
          onDone: () => setIsStreaming(false),
        });
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to stream response");
        setIsStreaming(false);
      }
    },
    [isStreaming, threadId]
  );

  const resetThread = useCallback(() => {
    const created = createThreadId();
    localStorage.setItem("aria_thread_id", created);
    setThreadId(created);
    setMessages([]);
    setError(null);
  }, []);

  return { threadId, messages, isStreaming, error, sendMessage, resetThread };
}
