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
    <div className="min-h-screen flex flex-col bg-zinc-200 text-slate-900">
      <header className="border-b-2 border-white bg-[#1B3159]">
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
                Assistente inteligente para treino de força, hipertrofia, periodização e saúde
              </p>
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full flex-1 grid max-w-6xl grid-cols-1 gap-6 px-4 py-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <ChatPanel />
        </div>
        <div>
          <CalculatorsPanel />
        </div>
      </main>

      <footer className="border-t border-slate-300 bg-white/80">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 text-xs text-slate-600">
          <span>PowerCoach Pro</span>
          <span
            className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 font-medium ${
              apiOnline === true
                ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                : apiOnline === false
                  ? 'border-red-200 bg-red-50 text-red-700'
                  : 'border-slate-200 bg-slate-50 text-slate-500'
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                apiOnline === true
                  ? 'bg-emerald-500'
                  : apiOnline === false
                    ? 'bg-red-500'
                    : 'bg-slate-400'
              }`}
            />
            {apiOnline === true
              ? 'Active'
              : apiOnline === false
                ? 'Inactive'
                : '...'}
          </span>
        </div>
      </footer>
    </div>
  );
}

export default App;
