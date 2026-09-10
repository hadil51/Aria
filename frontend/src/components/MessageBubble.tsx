import { ChatMessage } from "../lib/api";
import { SourceCitation } from "./SourceCitation";
import { StreamingIndicator } from "./StreamingIndicator";

type Props = {
  message: ChatMessage;
  isStreaming?: boolean;
};

export function MessageBubble({ message, isStreaming }: Props) {
  const isUser = message.role === "user";
  const classes = [
    "message-bubble",
    isUser ? "message-user" : "message-assistant",
    message.declined ? "message-declined" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={classes}>
      <div className="message-role">{isUser ? "You" : "Aria"}</div>
      <div className="message-content">
        {message.content}
        {isStreaming && !message.content ? <StreamingIndicator /> : null}
        {isStreaming && message.content ? <span className="cursor-blink" /> : null}
      </div>
      {!isUser && message.citations && message.citations.length > 0 ? (
        <SourceCitation citations={message.citations} />
      ) : null}
      {!isUser && message.declined ? (
        <div className="decline-note">Outside documented knowledge</div>
      ) : null}
    </div>
  );
}
