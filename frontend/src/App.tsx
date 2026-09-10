import { ChatWindow } from "./components/ChatWindow";

export default function App() {
  return (
    <div className="app">
      <header className="app-header">
        <h1 className="brand">Aria</h1>
        <p className="tagline">Answers grounded in your documents</p>
      </header>
      <ChatWindow />
    </div>
  );
}
