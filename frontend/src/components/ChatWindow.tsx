export function ChatWindow() {
  return (
    <div className="chat-window">
      <div className="message-list">
        <p className="empty-state">Ask a question about company documents.</p>
      </div>
      <form className="composer" onSubmit={(e) => e.preventDefault()}>
        <input type="text" placeholder="Type a message..." disabled />
        <button type="submit" disabled>
          Send
        </button>
      </form>
    </div>
  );
}
