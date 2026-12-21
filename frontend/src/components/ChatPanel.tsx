import { type FormEvent, type KeyboardEvent, useState } from 'react';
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

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      e.currentTarget.form?.requestSubmit();
    }
  }

  function handleResetSession() {
    setSessionId(createSessionId());
    setMessages([]);
    setError(null);
  }

  return (
    <section className="flex flex-col rounded-xl border border-slate-200 bg-white shadow-sm p-4 h-[640px]">
      <div className="flex items-center justify-between border-b border-slate-200 pb-3 mb-3">
        <div>
          <h2 className="text-base font-semibold text-[#101E38]">Fale com o treinador</h2>
          <p className="text-xs text-slate-500">Sessão: {sessionId}</p>
        </div>
        <button
          type="button"
          onClick={handleResetSession}
          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-[#101E38] hover:bg-slate-50 transition"
        >
          Nova sessão
        </button>
      </div>

      <div className="flex-1 overflow-y-auto space-y-3 pr-1">
        {messages.length === 0 && (
          <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 p-4 text-sm text-slate-600">
            O que você quer melhorar ou saber sobre seu treino?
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
                  ? 'bg-[#101E38] text-white font-medium'
                  : 'bg-slate-100 border border-slate-200 text-slate-800'
              }`}
            >
              {msg.content}
            </div>
            {msg.toolsUsed && msg.toolsUsed.length > 0 && (
              <div className="mt-1 flex flex-wrap gap-1">
                {msg.toolsUsed.map((tool, tIdx) => (
                  <span
                    key={tIdx}
                    className="rounded bg-white border border-[#DC2626]/40 px-2 py-0.5 text-[11px] font-medium text-[#101E38]"
                  >
                    {tool}
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="text-xs text-[#101E38] animate-pulse">
            Consultando treinador e base documental...
          </div>
        )}
      </div>

      {error && (
        <div className="mt-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="mt-3 flex items-end gap-2">
        <textarea
          rows={3}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Pergunte sobre treino, técnica ou cargas... (Shift+Enter para quebrar linha)"
          className="flex-1 resize-y min-h-[76px] max-h-48 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#101E38] focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading || !prompt.trim()}
          className="h-10 rounded-lg bg-[#101E38] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1A2F57] disabled:opacity-50 transition"
        >
          Enviar
        </button>
      </form>
    </section>
  );
}
