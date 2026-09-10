const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export type Citation = {
  source: string;
  page: number;
};

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  declined?: boolean;
};

export async function fetchHistory(threadId: string): Promise<ChatMessage[]> {
  const response = await fetch(`${API_URL}/chat/history/${encodeURIComponent(threadId)}`);
  if (!response.ok) {
    throw new Error(`History request failed: ${response.status}`);
  }
  const data = await response.json();
  return (data.messages || []).map(
    (
      msg: {
        role: "user" | "assistant";
        content: string;
        citations?: Citation[];
        declined?: boolean;
      },
      index: number
    ) => ({
      id: `${threadId}-${index}`,
      role: msg.role,
      content: msg.content,
      citations: msg.citations || [],
      declined: Boolean(msg.declined),
    })
  );
}

export async function streamChat(
  threadId: string,
  message: string,
  handlers: {
    onToken: (token: string) => void;
    onMetadata: (meta: { declined: boolean; citations: Citation[]; final_answer: string }) => void;
    onError: (message: string) => void;
    onDone: () => void;
  }
): Promise<void> {
  const response = await fetch(`${API_URL}/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify({ thread_id: threadId, message }),
  });

  if (!response.ok || !response.body) {
    throw new Error(`Stream request failed: ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() || "";

    for (const part of parts) {
      const lines = part.split("\n");
      let eventName = "message";
      let dataLine = "";
      for (const line of lines) {
        if (line.startsWith("event:")) {
          eventName = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataLine = line.slice(5).trim();
        }
      }
      if (!dataLine) continue;
      const data = JSON.parse(dataLine);
      if (eventName === "token") {
        handlers.onToken(data.token || "");
      } else if (eventName === "metadata") {
        handlers.onMetadata(data);
      } else if (eventName === "error") {
        handlers.onError(data.message || "Unknown stream error");
      } else if (eventName === "done") {
        handlers.onDone();
      }
    }
  }
}
