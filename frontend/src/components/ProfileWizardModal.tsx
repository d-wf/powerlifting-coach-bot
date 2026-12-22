import { type FormEvent, useState } from 'react';
import {
  type AthleteProfile,
  type BiologicalSex,
  type RecoveryCapacity,
  type TrainingExperience,
  saveProfile,
} from '../api';

interface ProfileWizardModalProps {
  sessionId: string;
  initialProfile: AthleteProfile | null;
  inline?: boolean;
  onClose?: () => void;
  onSkip?: () => void;
  onSaved: (profile: AthleteProfile) => void;
}

interface WizardFormState {
  name: string;
  sex: BiologicalSex | '';
  age: string;
  height_cm: string;
  bodyweight_kg: string;
  training_experience: TrainingExperience | '';
  squat_1rm_kg: string;
  bench_1rm_kg: string;
  deadlift_1rm_kg: string;
  goals: string[];
  competition_date: string;
  training_days: string[];
  sleep_hours: string;
  recovery_capacity: RecoveryCapacity | '';
  injury_history: string;
  equipment_and_restrictions: string;
}

const GOAL_OPTIONS = [
  'Força máxima',
  'Hipertrofia',
  'Preparação para competição',
  'Técnica e execução',
  'Recomposição corporal',
];

const WEEK_DAYS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'];

const EMPTY_FORM: WizardFormState = {
  name: '',
  sex: '',
  age: '',
  height_cm: '',
  bodyweight_kg: '',
  training_experience: '',
  squat_1rm_kg: '',
  bench_1rm_kg: '',
  deadlift_1rm_kg: '',
  goals: [],
  competition_date: '',
  training_days: [],
  sleep_hours: '',
  recovery_capacity: '',
  injury_history: '',
  equipment_and_restrictions: '',
};

function toFormState(profile: AthleteProfile | null): WizardFormState {
  if (!profile) return EMPTY_FORM;
  return {
    name: profile.name,
    sex: profile.sex,
    age: String(profile.age),
    height_cm: String(profile.height_cm),
    bodyweight_kg: String(profile.bodyweight_kg),
    training_experience: profile.training_experience,
    squat_1rm_kg: String(profile.squat_1rm_kg),
    bench_1rm_kg: String(profile.bench_1rm_kg),
    deadlift_1rm_kg: String(profile.deadlift_1rm_kg),
    goals: profile.goals,
    competition_date: profile.competition_date ?? '',
    training_days: profile.training_days,
    sleep_hours: String(profile.sleep_hours),
    recovery_capacity: profile.recovery_capacity,
    injury_history: profile.injury_history,
    equipment_and_restrictions: profile.equipment_and_restrictions,
  };
}

export function ProfileWizardModal({
  sessionId,
  initialProfile,
  inline = false,
  onClose,
  onSkip,
  onSaved,
}: ProfileWizardModalProps) {
  const [step, setStep] = useState(1);
  const [form, setForm] = useState<WizardFormState>(() => toFormState(initialProfile));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function toggleItem(field: 'goals' | 'training_days', value: string) {
    setForm((prev) => {
      const current = prev[field];
      const next = current.includes(value)
        ? current.filter((item) => item !== value)
        : [...current, value];
      return { ...prev, [field]: next };
    });
  }

  function limitOneRmInput(raw: string): string {
    const normalized = raw.replace(',', '.').replace(/[^0-9.]/g, '');
    const [intPart = '', ...decParts] = normalized.split('.');
    const clampedInt = intPart.slice(0, 4);
    if (decParts.length === 0) return clampedInt;
    return `${clampedInt}.${decParts.join('').slice(0, 1)}`;
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (step === 1) {
      if (!form.name.trim() || !form.sex || !form.training_experience) {
        setError('Preencha nome, sexo e tempo de treino.');
        return;
      }
      if (form.goals.length === 0) {
        setError('Selecione pelo menos um objetivo.');
        return;
      }
      setStep(2);
      return;
    }

    if (form.training_days.length === 0) {
      setError('Selecione pelo menos um dia da semana para treinar.');
      return;
    }
    if (!form.recovery_capacity) {
      setError('Selecione sua capacidade de recuperação.');
      return;
    }

    const payload: AthleteProfile = {
      name: form.name.trim(),
      sex: form.sex as BiologicalSex,
      age: Number(form.age),
      height_cm: Number(form.height_cm),
      bodyweight_kg: Number(form.bodyweight_kg),
      training_experience: form.training_experience as TrainingExperience,
      squat_1rm_kg: Number(form.squat_1rm_kg),
      bench_1rm_kg: Number(form.bench_1rm_kg),
      deadlift_1rm_kg: Number(form.deadlift_1rm_kg),
      goals: form.goals,
      competition_date: form.competition_date ? form.competition_date : null,
      training_days: form.training_days,
      sleep_hours: Number(form.sleep_hours),
      recovery_capacity: form.recovery_capacity as RecoveryCapacity,
      injury_history: form.injury_history,
      equipment_and_restrictions: form.equipment_and_restrictions,
    };

    setSaving(true);
    try {
      const res = await saveProfile(sessionId, payload);
      if (res.profile) {
        onSaved(res.profile);
      }
      onClose?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao salvar perfil do aluno.');
    } finally {
      setSaving(false);
    }
  }

  const card = (
    <div
      className={
        inline
          ? 'flex flex-col rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden min-h-[640px]'
          : 'w-full max-w-xl rounded-xl border border-slate-200 bg-white shadow-xl overflow-hidden max-h-[90vh] flex flex-col'
      }
    >
      <div className="flex items-center justify-between border-b-2 border-white bg-[#1B3159] px-5 py-4 text-white">
        <div>
          <h3 id="wizard-title" className="text-base font-bold">
            Perfil do Aluno — Passo {step} de 2
          </h3>
          <p className="text-xs text-slate-300">
            Dados usados pelo treinador para personalizar treinos, cargas e periodização
          </p>
        </div>
        {inline ? (
          onSkip && (
            <button
              type="button"
              onClick={onSkip}
              className="rounded-lg border border-white/25 px-2.5 py-1 text-xs hover:bg-white/10 transition"
            >
              Pular por agora
            </button>
          )
        ) : (
          onClose && (
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-white/25 px-2.5 py-1 text-xs hover:bg-white/10 transition"
            >
              Fechar
            </button>
          )
        )}
      </div>

      <form onSubmit={handleSubmit} className="flex-1 flex flex-col justify-between p-5 space-y-4 overflow-y-auto">
        {step === 1 && (
          <div className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label className="text-xs font-medium text-slate-700">
                1. Nome
                <input
                  type="text"
                  required
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  placeholder="Seu nome"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
                />
              </label>

              <label className="text-xs font-medium text-slate-700">
                2. Sexo
                <select
                  required
                  value={form.sex}
                  onChange={(e) => setForm({ ...form, sex: e.target.value as BiologicalSex })}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#1B3159] focus:outline-none"
                >
                  <option value="" disabled>
                    Selecione...
                  </option>
                  <option value="masculino">Masculino</option>
                  <option value="feminino">Feminino</option>
                </select>
              </label>

              <label className="text-xs font-medium text-slate-700">
                3. Idade (anos)
                <input
                  type="number"
                  min={12}
                  max={100}
                  required
                  value={form.age}
                  onChange={(e) => setForm({ ...form, age: e.target.value })}
                  placeholder="Ex.: 28"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
                />
              </label>

              <label className="text-xs font-medium text-slate-700">
                4. Altura (cm)
                <input
                  type="number"
                  min={100}
                  max={250}
                  required
                  value={form.height_cm}
                  onChange={(e) => setForm({ ...form, height_cm: e.target.value })}
                  placeholder="Ex.: 175"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
                />
              </label>

              <label className="text-xs font-medium text-slate-700">
                5. Peso corporal (kg)
                <input
                  type="number"
                  step="0.5"
                  min={25}
                  max={300}
                  required
                  value={form.bodyweight_kg}
                  onChange={(e) => setForm({ ...form, bodyweight_kg: e.target.value })}
                  placeholder="Ex.: 83"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
                />
              </label>

              <label className="text-xs font-medium text-slate-700">
                6. Tempo de treino
                <select
                  required
                  value={form.training_experience}
                  onChange={(e) =>
                    setForm({ ...form, training_experience: e.target.value as TrainingExperience })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#1B3159] focus:outline-none"
                >
                  <option value="" disabled>
                    Selecione...
                  </option>
                  <option value="menos_1_ano">Menos de 1 ano</option>
                  <option value="1_a_3_anos">1 a 3 anos</option>
                  <option value="3_a_6_anos">3 a 6 anos</option>
                  <option value="mais_6_anos">Mais de 6 anos</option>
                </select>
              </label>
            </div>

            <div>
              <p className="text-xs font-medium text-slate-700 mb-1.5">
                7. 1RM Atual — Carga máxima para 1 repetição (kg, máx. 4 dígitos)
              </p>
              <div className="grid grid-cols-3 gap-2">
                <label className="text-xs text-slate-600">
                  Agachamento
                  <input
                    type="number"
                    step="0.5"
                    min={1}
                    max={9999}
                    required
                    value={form.squat_1rm_kg}
                    onChange={(e) =>
                      setForm({ ...form, squat_1rm_kg: limitOneRmInput(e.target.value) })
                    }
                    placeholder="kg"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
                  />
                </label>

                <label className="text-xs text-slate-600">
                  Supino
                  <input
                    type="number"
                    step="0.5"
                    min={1}
                    max={9999}
                    required
                    value={form.bench_1rm_kg}
                    onChange={(e) =>
                      setForm({ ...form, bench_1rm_kg: limitOneRmInput(e.target.value) })
                    }
                    placeholder="kg"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
                  />
                </label>

                <label className="text-xs text-slate-600">
                  Terra
                  <input
                    type="number"
                    step="0.5"
                    min={1}
                    max={9999}
                    required
                    value={form.deadlift_1rm_kg}
                    onChange={(e) =>
                      setForm({ ...form, deadlift_1rm_kg: limitOneRmInput(e.target.value) })
                    }
                    placeholder="kg"
                    className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
                  />
                </label>
              </div>
            </div>

            <div>
              <p className="text-xs font-medium text-slate-700 mb-1.5">
                8. Objetivos (selecione um ou mais)
              </p>
              <div className="flex flex-wrap gap-2">
                {GOAL_OPTIONS.map((goal) => {
                  const selected = form.goals.includes(goal);
                  return (
                    <button
                      key={goal}
                      type="button"
                      onClick={() => toggleItem('goals', goal)}
                      className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                        selected
                          ? 'border-[#1B3159] bg-[#1B3159] text-white'
                          : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                      }`}
                    >
                      {goal}
                    </button>
                  );
                })}
              </div>
            </div>

            <label className="block text-xs font-medium text-slate-700">
              9. Data da próxima competição (opcional)
              <input
                type="date"
                value={form.competition_date}
                onChange={(e) => setForm({ ...form, competition_date: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-[#1B3159] focus:outline-none"
              />
            </label>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-4">
            <div>
              <p className="text-xs font-medium text-slate-700 mb-1.5">
                10. Dias que pretende treinar na semana
              </p>
              <div className="flex flex-wrap gap-2">
                {WEEK_DAYS.map((day) => {
                  const selected = form.training_days.includes(day);
                  return (
                    <button
                      key={day}
                      type="button"
                      onClick={() => toggleItem('training_days', day)}
                      className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                        selected
                          ? 'border-[#1B3159] bg-[#1B3159] text-white'
                          : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                      }`}
                    >
                      {day}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label className="text-xs font-medium text-slate-700">
                11. Horas de sono por noite
                <input
                  type="number"
                  step="0.5"
                  min={3}
                  max={14}
                  required
                  value={form.sleep_hours}
                  onChange={(e) => setForm({ ...form, sleep_hours: e.target.value })}
                  placeholder="Ex.: 7.5"
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
                />
              </label>

              <label className="text-xs font-medium text-slate-700">
                12. Recuperação entre sessões pesadas
                <select
                  required
                  value={form.recovery_capacity}
                  onChange={(e) =>
                    setForm({ ...form, recovery_capacity: e.target.value as RecoveryCapacity })
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#1B3159] focus:outline-none"
                >
                  <option value="" disabled>
                    Selecione...
                  </option>
                  <option value="alta">Alta (recupera em 1 a 2 dias)</option>
                  <option value="moderada">Moderada (recupera em 2 a 3 dias)</option>
                  <option value="baixa">Baixa (precisa de 3 a 4+ dias)</option>
                </select>
              </label>
            </div>

            <label className="block text-xs font-medium text-slate-700">
              13. Histórico de lesões ou limitações físicas
              <textarea
                rows={2}
                value={form.injury_history}
                onChange={(e) => setForm({ ...form, injury_history: e.target.value })}
                placeholder="Ex.: Tendinite no ombro direito, lombar sensível..."
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
              />
            </label>

            <label className="block text-xs font-medium text-slate-700">
              14. Equipamentos disponíveis e restrições médicas
              <textarea
                rows={2}
                value={form.equipment_and_restrictions}
                onChange={(e) =>
                  setForm({ ...form, equipment_and_restrictions: e.target.value })
                }
                placeholder="Ex.: Academia completa / home gym com rack e barra; sem restrições"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
              />
            </label>
          </div>
        )}

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            {error}
          </div>
        )}

        <div className="flex items-center justify-between pt-2 border-t border-slate-200">
          <button
            type="button"
            disabled={step === 1}
            onClick={() => setStep(1)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40 transition"
          >
            Voltar
          </button>

          <button
            type="submit"
            disabled={saving}
            className="rounded-lg bg-[#1B3159] px-4 py-2 text-xs font-semibold text-white hover:bg-[#254275] disabled:opacity-50 transition"
          >
            {step === 1 ? 'Próximo' : saving ? 'Salvando...' : 'Salvar Perfil'}
          </button>
        </div>
      </form>
    </div>
  );

  if (inline) {
    return card;
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="wizard-title"
    >
      {card}
    </div>
  );
}
