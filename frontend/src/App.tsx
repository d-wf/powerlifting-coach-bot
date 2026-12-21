import { useEffect, useState } from 'react';
import { checkHealth } from './api';
import { CalculatorsPanel } from './components/CalculatorsPanel';
import { ChatPanel } from './components/ChatPanel';

export function App() {
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);

  useEffect(() => {
    checkHealth()
      .then((res) => setApiOnline(res.status === 'ok'))
      .catch(() => setApiOnline(false));
  }, []);

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100">
      <header className="border-b border-zinc-800 bg-zinc-950/90">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
          <div>
            <h1 className="text-xl font-bold tracking-tight text-zinc-100">
              Powerlifting Coach Bot
            </h1>
            <p className="text-xs text-zinc-400">
              Agachamento, Supino e Levantamento Terra com RAG + Tool Calling
            </p>
          </div>

          <span
            className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${
              apiOnline === true
                ? 'border-emerald-800 bg-emerald-950/60 text-emerald-300'
                : apiOnline === false
                  ? 'border-red-800 bg-red-950/60 text-red-300'
                  : 'border-zinc-700 bg-zinc-900 text-zinc-400'
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                apiOnline === true
                  ? 'bg-emerald-400'
                  : apiOnline === false
                    ? 'bg-red-400'
                    : 'bg-zinc-500'
              }`}
            />
            {apiOnline === true
              ? 'API Online'
              : apiOnline === false
                ? 'API Offline'
                : 'Verificando API...'}
          </span>
        </div>
      </header>

      <main className="mx-auto grid max-w-6xl grid-cols-1 gap-6 px-4 py-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <ChatPanel />
        </div>
        <div>
          <CalculatorsPanel />
        </div>
      </main>
    </div>
  );
}

export default App;
