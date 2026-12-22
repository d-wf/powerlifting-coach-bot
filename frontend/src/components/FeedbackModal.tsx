import { type FormEvent, useState } from 'react';
import { type FatigueLevel, saveFeedback, type WeeklyFeedback } from '../api';

interface FeedbackModalProps {
  sessionId: string;
  onClose: () => void;
  onSaved: (feedbacks: WeeklyFeedback[]) => void;
}

export function FeedbackModal({ sessionId, onClose, onSaved }: FeedbackModalProps) {
  const [weekLabel, setWeekLabel] = useState('Bloco 1 (Semanas 1-4)');
  const [fatigueLevel, setFatigueLevel] = useState<FatigueLevel>('moderada');
  const [completedAsPlanned, setCompletedAsPlanned] = useState(true);
  const [jointPain, setJointPain] = useState('');
  const [notes, setNotes] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!weekLabel.trim()) return;
    setError(null);
    setSaving(true);
    try {
      const res = await saveFeedback(sessionId, {
        week_label: weekLabel.trim(),
        fatigue_level: fatigueLevel,
        completed_as_planned: completedAsPlanned,
        joint_pain: jointPain.trim(),
        notes: notes.trim(),
      });
      onSaved(res.feedbacks);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao registrar feedback.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="feedback-title"
    >
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white shadow-xl overflow-hidden">
        <div className="flex items-center justify-between border-b-2 border-white bg-[#101E38] px-5 py-4 text-white">
          <div>
            <h3 id="feedback-title" className="text-base font-bold">
              Feedback da Planilha
            </h3>
            <p className="text-xs text-slate-300">
              Obrigatório antes de gerar as próximas semanas
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-white/25 px-2.5 py-1 text-xs hover:bg-white/10 transition"
          >
            Fechar
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-5 space-y-3">
          <label className="block text-xs font-medium text-slate-700">
            Semana / Bloco avaliado
            <input
              type="text"
              required
              value={weekLabel}
              onChange={(e) => setWeekLabel(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-[#101E38] focus:outline-none"
            />
          </label>

          <div className="grid grid-cols-2 gap-3">
            <label className="text-xs font-medium text-slate-700">
              Fadiga percebida
              <select
                value={fatigueLevel}
                onChange={(e) => setFatigueLevel(e.target.value as FatigueLevel)}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#101E38] focus:outline-none"
              >
                <option value="baixa">Baixa</option>
                <option value="moderada">Moderada</option>
                <option value="alta">Alta</option>
              </select>
            </label>

            <label className="text-xs font-medium text-slate-700">
              Cumpriu o planejado?
              <select
                value={completedAsPlanned ? 'sim' : 'nao'}
                onChange={(e) => setCompletedAsPlanned(e.target.value === 'sim')}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#101E38] focus:outline-none"
              >
                <option value="sim">Sim</option>
                <option value="nao">Não</option>
              </select>
            </label>
          </div>

          <label className="block text-xs font-medium text-slate-700">
            Dores articulares / desconfortos (opcional)
            <input
              type="text"
              value={jointPain}
              onChange={(e) => setJointPain(e.target.value)}
              placeholder="Ex.: Nenhuma ou leve desconforto no ombro"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-[#101E38] focus:outline-none"
            />
          </label>

          <label className="block text-xs font-medium text-slate-700">
            Observações de carga / RPE
            <textarea
              rows={2}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Ex.: Agachamento subiu fácil, supino no limite na semana 4"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-[#101E38] focus:outline-none"
            />
          </label>

          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
              {error}
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2 border-t border-slate-200">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 transition"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-[#101E38] px-4 py-2 text-xs font-semibold text-white hover:bg-[#1A2F57] disabled:opacity-50 transition"
            >
              {saving ? 'Salvando...' : 'Salvar Feedback'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
