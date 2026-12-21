import { type FormEvent, useState } from 'react';
import { askCoach } from '../api';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  toolsUsed?: string[];
}

function createSessionId(): string {
  return `web-${crypto.randomUUID().slice(0, 8)}`;
}

export function ChatPanel() {
  const [sessionId, setSessionId] = useState<string>(createSessionId);
  const [messages, setMessages] = useState<Message[]>([]);
  const [prompt, setPrompt] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = prompt.trim();
    if (!trimmed || loading) return;

    setError(null);
    setMessages((prev) => [...prev, { role: 'user', content: trimmed }]);
    setPrompt('');
    setLoading(true);

    try {
      const res = await askCoach(trimmed, sessionId);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.answer,
          toolsUsed: res.tools_used,
        },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao consultar o coach.');
    } finally {
      setLoading(false);
    }
  }

  function handleResetSession() {
    setSessionId(createSessionId());
    setMessages([]);
    setError(null);
  }

  return (
    <section className="flex flex-col rounded-xl border border-zinc-800 bg-zinc-900/70 p-4 h-[640px]">
      <div className="flex items-center justify-between border-b border-zinc-800 pb-3 mb-3">
        <div>
          <h2 className="text-base font-semibold text-zinc-100">Chat com o Coach</h2>
          <p className="text-xs text-zinc-400">Sessão: {sessionId}</p>
        </div>
        <button
          type="button"
          onClick={handleResetSession}
          className="rounded-lg border border-zinc-700 px-3 py-1.5 text-xs font-medium text-zinc-300 hover:bg-zinc-800 transition"
        >
          Nova sessão
        </button>
      </div>

      <div className="flex-1 overflow-y-auto space-y-3 pr-1">
        {messages.length === 0 && (
          <div className="rounded-lg border border-dashed border-zinc-800 p-4 text-sm text-zinc-400">
            Pergunte sobre agachamento, supino, levantamento terra, peaking ou peça cálculos de 1RM e carga.
          </div>
        )}

        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
          >
            <div
              className={`max-w-[85%] rounded-xl px-4 py-2.5 text-sm whitespace-pre-wrap ${
                msg.role === 'user'
                  ? 'bg-amber-500 text-zinc-950 font-medium'
                  : 'bg-zinc-800 text-zinc-100'
              }`}
            >
              {msg.content}
            </div>
            {msg.toolsUsed && msg.toolsUsed.length > 0 && (
              <div className="mt-1 flex flex-wrap gap-1">
                {msg.toolsUsed.map((tool, tIdx) => (
                  <span
                    key={tIdx}
                    className="rounded bg-zinc-800/90 border border-zinc-700 px-2 py-0.5 text-[11px] text-amber-400"
                  >
                    {tool}
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="text-xs text-zinc-400 animate-pulse">Consultando coach e base documental...</div>
        )}
      </div>

      {error && (
        <div className="mt-2 rounded-lg border border-red-800 bg-red-950/60 px-3 py-2 text-xs text-red-300">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="mt-3 flex gap-2">
        <input
          type="text"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Ex.: Fiz 160 kg x 5 no supino, qual carga usar a 85%?"
          className="flex-1 rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-sm text-zinc-100 placeholder:text-zinc-500 focus:border-amber-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading || !prompt.trim()}
          className="rounded-lg bg-amber-500 px-4 py-2 text-sm font-semibold text-zinc-950 hover:bg-amber-400 disabled:opacity-50 transition"
        >
          Enviar
        </button>
      </form>
    </section>
  );
}
