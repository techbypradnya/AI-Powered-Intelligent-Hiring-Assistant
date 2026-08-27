import { useState, useRef, useEffect } from "react";
import { Send, Sparkles } from "lucide-react";
import { api } from "../api/api.js";

export default function ChatPanel({ resumeId }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    setMessages([]);
  }, [resumeId]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);

  const send = async () => {
    const text = input.trim();
    if (!text || loading) return;
    setInput("");
    const next = [...messages, { role: "user", content: text }];
    setMessages(next);
    setLoading(true);
    try {
      const res = await api.chat(resumeId, text, next);
      setMessages((m) => [...m, { role: "assistant", content: res.reply }]);
    } catch (err) {
      setMessages((m) => [
        ...m,
        { role: "assistant", content: "Sorry, something went wrong reaching the assistant." },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const suggestions = ["Does this candidate have cloud experience?", "Summarize their most recent role.", "What's their strongest skill area?"];

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center gap-2 border-b border-line px-4 py-3">
        <Sparkles size={14} className="text-signal" />
        <span className="text-[13px] font-medium text-white">Ask about this candidate</span>
      </div>

      <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto px-4 py-4">
        {messages.length === 0 && (
          <div className="space-y-2">
            <p className="text-[12px] text-ink2">Grounded in this resume only — try:</p>
            {suggestions.map((s) => (
              <button
                key={s}
                onClick={() => setInput(s)}
                className="block w-full rounded-lg border border-line bg-ink px-3 py-2 text-left text-[12px] text-ink2 hover:border-signal/40 hover:text-white transition-colors"
              >
                {s}
              </button>
            ))}
          </div>
        )}
        {messages.map((m, i) => (
          <div
            key={i}
            className={`max-w-[90%] whitespace-pre-wrap rounded-lg px-3 py-2 text-[13px] leading-relaxed ${
              m.role === "user"
                ? "ml-auto bg-signal/15 text-white"
                : "bg-surface-2 text-ink2 border border-line"
            }`}
          >
            {m.content}
          </div>
        ))}
        {loading && (
          <div className="flex items-center gap-1.5 rounded-lg border border-line bg-surface-2 px-3 py-2 w-fit">
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-signal" />
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-signal [animation-delay:150ms]" />
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-signal [animation-delay:300ms]" />
          </div>
        )}
      </div>

      <div className="flex items-center gap-2 border-t border-line p-3">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder="Ask a question…"
          className="flex-1 rounded-lg border border-line bg-ink px-3 py-2 text-[13px] text-white placeholder:text-ink2/60 outline-none focus:border-signal"
        />
        <button
          onClick={send}
          disabled={loading}
          className="flex h-9 w-9 items-center justify-center rounded-lg bg-signal text-ink hover:bg-signal/90 disabled:opacity-50 transition-colors"
        >
          <Send size={15} />
        </button>
      </div>
    </div>
  );
}
