import { type FormEvent, type KeyboardEvent, useEffect, useState } from 'react';
import {
  askCoach,
  type AthleteProfile,
  getFeedbacks,
  getProfile,
  type WeeklyFeedback,
} from '../api';
import { exportPlanToPdf, parseMessageBlocks } from '../utils/pdfExport';
import { FeedbackModal } from './FeedbackModal';
import { ProfileWizardModal } from './ProfileWizardModal';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  toolsUsed?: string[];
}

function createSessionId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return `web-${crypto.randomUUID().slice(0, 8)}`;
  }
  const rand = Math.random().toString(36).slice(2, 10);
  return `web-${rand}`;
}

function renderInlineBold(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) =>
    part.startsWith('**') && part.endsWith('**') ? (
      <strong key={idx} className="font-semibold">
        {part.slice(2, -2)}
      </strong>
    ) : (
      part
    ),
  );
}

function MessageContent({ content }: { content: string }) {
  const blocks = parseMessageBlocks(content);

  return (
    <div className="space-y-3">
      {blocks.map((block, bIdx) =>
        block.type === 'text' ? (
          <div key={bIdx} className="whitespace-pre-wrap">
            {renderInlineBold(block.lines.join('\n'))}
          </div>
        ) : (
          <div key={bIdx} className="overflow-x-auto rounded-lg border border-slate-300 bg-white">
            <table className="min-w-full border-collapse text-xs text-slate-800">
              <thead>
                <tr className="bg-[#101E38] text-white">
                  {block.headers.map((header, hIdx) => (
                    <th key={hIdx} className="px-2.5 py-2 text-left font-semibold whitespace-nowrap">
                      {header}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {block.rows.map((row, rIdx) => (
                  <tr key={rIdx} className={rIdx % 2 === 0 ? 'bg-white' : 'bg-slate-50'}>
                    {block.headers.map((_, cIdx) => (
                      <td key={cIdx} className="border-t border-slate-200 px-2.5 py-1.5">
                        {renderInlineBold(row[cIdx] ?? '')}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ),
      )}
    </div>
  );
}

function hasTable(content: string): boolean {
  return parseMessageBlocks(content).some((b) => b.type === 'table');
}

function isNextWeeksRequest(text: string): boolean {
  return /pr[oó]xim(a|as|o|os)\s+(semana|bloco)|semanas?\s+seguintes?|bloco\s*[2-9]|outra\s+planilha|nova\s+planilha|detalhada\s+das\s+4\s+semanas/i.test(
    text,
  );
}

export function ChatPanel() {
  const [sessionId, setSessionId] = useState<string>(createSessionId);
  const [messages, setMessages] = useState<Message[]>([]);
  const [prompt, setPrompt] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [rateLimited, setRateLimited] = useState(false);
  const [questionUsage, setQuestionUsage] = useState<{ used: number; limit: number } | null>(null);
  const [profile, setProfile] = useState<AthleteProfile | null>(null);
  const [profileLoaded, setProfileLoaded] = useState(false);
  const [feedbacks, setFeedbacks] = useState<WeeklyFeedback[]>([]);
  const [wizardSkipped, setWizardSkipped] = useState(false);
  const [wizardOpen, setWizardOpen] = useState(false);
  const [feedbackOpen, setFeedbackOpen] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([
      getProfile(sessionId).catch(() => ({ session_id: sessionId, profile: null })),
      getFeedbacks(sessionId).catch(() => ({ session_id: sessionId, feedbacks: [] })),
    ]).then(([profRes, fbRes]) => {
      if (active) {
        setProfile(profRes.profile);
        setFeedbacks(fbRes.feedbacks);
        setProfileLoaded(true);
      }
    });
    return () => {
      active = false;
    };
  }, [sessionId]);

  async function sendPrompt(text: string, showUserMessage = true) {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    setError(null);
    if (showUserMessage) {
      setMessages((prev) => [...prev, { role: 'user', content: trimmed }]);
    }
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
      if (typeof res.questions_used === 'number' && typeof res.questions_limit === 'number') {
        setQuestionUsage({ used: res.questions_used, limit: res.questions_limit });
      }
      if (res.session_closed) {
        setRateLimited(true);
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Erro ao consultar o coach.';
      setError(msg);
      if (/limite de perguntas|24h/i.test(msg)) {
        setRateLimited(true);
      }
    } finally {
      setLoading(false);
    }
  }

  const hasGeneratedPlan = messages.some((m) => m.role === 'assistant' && hasTable(m.content));

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = prompt.trim();
    if (!trimmed || loading) return;

    if (hasGeneratedPlan && feedbacks.length === 0 && isNextWeeksRequest(trimmed)) {
      setError('Registre primeiro o feedback da planilha atual antes de gerar as próximas semanas.');
      setFeedbackOpen(true);
      return;
    }

    setPrompt('');
    await sendPrompt(trimmed, true);
  }

  async function handleInitialWizardSaved(saved: AthleteProfile) {
    setProfile(saved);
    const compInfo = saved.competition_date
      ? `Data da competição: ${saved.competition_date}.`
      : 'Sem data de competição definida.';
    const autoPrompt =
      `Gere a periodização inicial personalizada para o aluno (${saved.name}, ${saved.sex}, ${saved.age} anos, ` +
      `${saved.height_cm} cm, ${saved.bodyweight_kg} kg; 1RMs: Agachamento ${saved.squat_1rm_kg} kg, ` +
      `Supino ${saved.bench_1rm_kg} kg, Terra ${saved.deadlift_1rm_kg} kg; ` +
      `dias de treino: ${saved.training_days.join(', ')}; objetivos: ${saved.goals.join(', ')}; ${compInfo}). ` +
      `Indique claramente no título/cabeçalho quais semanas esta planilha atende (ex.: Bloco 1 — Semanas 1 a 4). ` +
      `Retorne a divisão em formato de planilha (tabela Markdown com Dia, Exercício, Séries, Repetições, Carga em kg / %1RM, RPE, Descanso e Alteração Semanal de Carga de semana para semana). ` +
      `Quando incluir exercícios acessórios, especifique exatamente o nome de cada exercício (nunca genérico), quantos exercícios são, séries, repetições, RPE/carga sugerida e descanso. ` +
      `Seja objetivo e conclusivo: não termine com perguntas abertas oferecendo trabalho extra.`;
    await sendPrompt(autoPrompt, false);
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
    setProfile(null);
    setFeedbacks([]);
    setWizardSkipped(false);
    setRateLimited(false);
    setQuestionUsage(null);
    setError(null);
  }

  if (profileLoaded && !profile && !wizardSkipped) {
    return (
      <ProfileWizardModal
        sessionId={sessionId}
        initialProfile={null}
        inline
        onSkip={() => setWizardSkipped(true)}
        onSaved={handleInitialWizardSaved}
      />
    );
  }

  return (
    <section className="flex flex-col rounded-xl border border-slate-200 bg-white shadow-sm p-4 h-[640px]">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3 mb-3">
        <div>
          <h2 className="text-base font-semibold text-[#101E38]">Fale com o treinador</h2>
          <p className="text-xs text-slate-500">Sessão: {sessionId}</p>
        </div>
        <div className="flex items-center gap-2">
          {hasGeneratedPlan && (
            <button
              type="button"
              onClick={() => setFeedbackOpen(true)}
              className="rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs font-medium text-[#101E38] hover:bg-slate-100 transition"
            >
              Feedback ({feedbacks.length})
            </button>
          )}
          <button
            type="button"
            onClick={() => setWizardOpen(true)}
            className="rounded-lg bg-[#101E38] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#1A2F57] transition"
          >
            {profile ? 'Editar Perfil' : 'Configurar Perfil'}
          </button>
          <button
            type="button"
            onClick={handleResetSession}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-[#101E38] hover:bg-slate-50 transition"
          >
            Nova sessão
          </button>
        </div>
      </div>

      {profile ? (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-700">
          <span>
            <strong className="text-[#101E38]">{profile.name}:</strong> Agach {profile.squat_1rm_kg} kg • Sup{' '}
            {profile.bench_1rm_kg} kg • Terra {profile.deadlift_1rm_kg} kg • {profile.training_days.length}x/sem
          </span>
          <span className="text-slate-500">{profile.training_days.join(', ')}</span>
        </div>
      ) : (
        <div className="mb-3 flex items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-700">
          <span>Configure seu perfil (1RM, experiência, lesões e rotina) para respostas personalizadas.</span>
          <button
            type="button"
            onClick={() => setWizardOpen(true)}
            className="shrink-0 font-semibold text-[#101E38] underline"
          >
            Abrir Wizard
          </button>
        </div>
      )}

      <div className="flex-1 overflow-y-auto space-y-3 pr-1">
        {messages.length === 0 && !loading && (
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
              className={`rounded-xl px-4 py-2.5 text-sm ${
                msg.role === 'user'
                  ? 'max-w-[85%] bg-[#101E38] text-white font-medium whitespace-pre-wrap'
                  : 'max-w-[96%] bg-slate-100 border border-slate-200 text-slate-800'
              }`}
            >
              {msg.role === 'user' ? msg.content : <MessageContent content={msg.content} />}
            </div>
            {msg.role === 'assistant' && hasTable(msg.content) && (
              <div className="mt-2 max-w-[96%] space-y-2">
                <div className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs text-slate-700">
                  Agora é treinar forte! Volte aqui se tiver dúvidas ou ao finalizar todas as semanas deste bloco para passar seu feedback e ajustar as próximas fases. <strong className="text-[#101E38]">Bons treinos — força se constrói uma repetição por vez!</strong>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => exportPlanToPdf(msg.content, profile)}
                    className="rounded-lg border border-[#101E38] bg-white px-2.5 py-1 text-xs font-semibold text-[#101E38] hover:bg-slate-100 transition"
                  >
                    Baixar PDF
                  </button>
                </div>
              </div>
            )}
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

      {questionUsage && questionUsage.used >= 5 && (
        <div
          className={`mt-2 rounded-lg border px-3 py-2 text-xs ${
            rateLimited
              ? 'border-red-300 bg-red-50 text-red-800 font-medium'
              : questionUsage.used >= questionUsage.limit - 1
                ? 'border-amber-300 bg-amber-50 text-amber-900 font-medium'
                : 'border-slate-200 bg-slate-50 text-slate-700'
          }`}
        >
          {rateLimited
            ? `Atendimento encerrado (${questionUsage.used}/${questionUsage.limit}). Novas perguntas liberadas após 24h.`
            : questionUsage.used >= questionUsage.limit - 1
              ? `Aviso (${questionUsage.used}/${questionUsage.limit}): resta apenas mais 1 pergunta antes de encerrar por 24h.`
              : `Perguntas usadas: ${questionUsage.used}/${questionUsage.limit}. Conclua suas dúvidas para partir para o treino!`}
        </div>
      )}

      {error && (
        <div className="mt-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="mt-3 flex items-end gap-2">
        <textarea
          rows={3}
          value={prompt}
          disabled={rateLimited}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={
            rateLimited
              ? 'Limite de perguntas atingido. Novas perguntas liberadas após 24h.'
              : 'Pergunte sobre treino, técnica ou cargas... (Shift+Enter para quebrar linha)'
          }
          className="flex-1 resize-y min-h-[76px] max-h-48 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#101E38] focus:outline-none disabled:bg-slate-100 disabled:text-slate-500"
        />
        <button
          type="submit"
          disabled={loading || rateLimited || !prompt.trim()}
          className="h-10 rounded-lg bg-[#101E38] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1A2F57] disabled:opacity-50 transition"
        >
          Enviar
        </button>
      </form>

      {wizardOpen && (
        <ProfileWizardModal
          sessionId={sessionId}
          initialProfile={profile}
          onClose={() => setWizardOpen(false)}
          onSaved={(saved) => setProfile(saved)}
        />
      )}

      {feedbackOpen && (
        <FeedbackModal
          sessionId={sessionId}
          onClose={() => setFeedbackOpen(false)}
          onSaved={(items) => {
            setFeedbacks(items);
            setError(null);
          }}
        />
      )}
    </section>
  );
}
