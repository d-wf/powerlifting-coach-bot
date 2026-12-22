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
    <div className="min-h-screen bg-zinc-200 text-slate-900">
      <header className="border-b-2 border-white bg-[#101E38]">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-6">
          <div className="flex items-center gap-4">
            <img
              src="/logo.png"
              alt="PowerCoach Pro"
              className="h-20 w-20 sm:h-24 sm:w-24 rounded-xl object-contain border border-white/25 bg-[#091224] p-1"
            />
            <div>
              <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
                PowerCoach Pro
              </h1>
              <p className="text-sm text-slate-300">
                Assistente inteligente para treino de força, periodização e cálculo de cargas
              </p>
            </div>
          </div>

          <span
            className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${
              apiOnline === true
                ? 'border-emerald-400/40 bg-emerald-950/60 text-emerald-300'
                : apiOnline === false
                  ? 'border-red-400/50 bg-red-950/60 text-red-200'
                  : 'border-white/25 bg-[#091224] text-slate-300'
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                apiOnline === true
                  ? 'bg-emerald-400'
                  : apiOnline === false
                    ? 'bg-red-400'
                    : 'bg-slate-400'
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
