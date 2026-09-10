import { FormEvent, useEffect, useRef, useState } from "react";
import { useChatStream } from "../hooks/useChatStream";
import { MessageBubble } from "./MessageBubble";

export function ChatWindow() {
  const { messages, isStreaming, error, sendMessage, resetThread } = useChatStream();
  const [input, setInput] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isStreaming]);

  const onSubmit = (event: FormEvent) => {
    event.preventDefault();
    const value = input;
    setInput("");
    void sendMessage(value);
  };

  return (
    <div className="chat-window">
      <div className="chat-toolbar">
        <button type="button" className="ghost-button" onClick={resetThread}>
          New thread
        </button>
      </div>
      <div className="message-list">
        {messages.length === 0 ? (
          <p className="empty-state">Ask a question about company documents.</p>
        ) : (
          messages.map((message, index) => (
            <MessageBubble
              key={message.id}
              message={message}
              isStreaming={isStreaming && index === messages.length - 1 && message.role === "assistant"}
            />
          ))
        )}
        <div ref={bottomRef} />
      </div>
      {error ? <div className="error-banner">{error}</div> : null}
      <form className="composer" onSubmit={onSubmit}>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type a message..."
          disabled={isStreaming}
        />
        <button type="submit" disabled={isStreaming || !input.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}
