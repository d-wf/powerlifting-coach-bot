import { type FormEvent, useState } from 'react';
import {
  calc1RM,
  calcWorkingWeight,
  type OneRMResponse,
  type WorkingWeightResponse,
} from '../api';

export function CalculatorsPanel() {
  const [weightKg, setWeightKg] = useState('');
  const [reps, setReps] = useState('');
  const [oneRmResult, setOneRmResult] = useState<OneRMResponse | null>(null);
  const [oneRmError, setOneRmError] = useState<string | null>(null);

  const [refOneRm, setRefOneRm] = useState('');
  const [intensityPct, setIntensityPct] = useState('');
  const [workingResult, setWorkingResult] = useState<WorkingWeightResponse | null>(null);
  const [workingError, setWorkingError] = useState<string | null>(null);

  async function handleCalc1RM(e: FormEvent) {
    e.preventDefault();
    setOneRmError(null);
    try {
      const res = await calc1RM(Number(weightKg), Number(reps));
      setOneRmResult(res);
    } catch (err) {
      setOneRmError(err instanceof Error ? err.message : 'Erro no cálculo de 1RM.');
    }
  }

  async function handleCalcWorking(e: FormEvent) {
    e.preventDefault();
    setWorkingError(null);
    try {
      const res = await calcWorkingWeight(Number(refOneRm), Number(intensityPct));
      setWorkingResult(res);
    } catch (err) {
      setWorkingError(err instanceof Error ? err.message : 'Erro no cálculo de carga.');
    }
  }

  return (
    <aside className="space-y-4">
      <form
        onSubmit={handleCalc1RM}
        className="rounded-xl border border-slate-200 bg-white shadow-sm p-4 space-y-3"
      >
        <h2 className="text-base font-semibold text-[#1B3159]">Calculadora de 1RM</h2>
        <div className="grid grid-cols-2 gap-2">
          <label className="text-xs text-slate-600">
            Carga (kg)
            <input
              type="number"
              step="0.5"
              min="1"
              value={weightKg}
              onChange={(e) => setWeightKg(e.target.value)}
              placeholder="Ex.: 160"
              required
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
            />
          </label>
          <label className="text-xs text-slate-600">
            Repetições
            <input
              type="number"
              min="1"
              value={reps}
              onChange={(e) => setReps(e.target.value)}
              placeholder="Ex.: 5"
              required
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
            />
          </label>
        </div>
        <button
          type="submit"
          className="w-full rounded-lg bg-[#1B3159] hover:bg-[#254275] py-2 text-sm font-semibold text-white transition"
        >
          Calcular 1RM
        </button>

        {oneRmError && <p className="text-xs text-red-600">{oneRmError}</p>}

        {oneRmResult && (
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 space-y-1.5">
            <p className="text-sm font-semibold text-[#1B3159]">
              Média estimada: {oneRmResult.average_1rm_kg} kg
            </p>
            <div className="grid grid-cols-2 gap-x-2 gap-y-1 text-xs text-slate-600">
              {Object.entries(oneRmResult.formulas).map(([name, val]) => (
                <span key={name}>
                  <span className="capitalize">{name}</span>:{' '}
                  <strong className="text-[#1B3159]">{val} kg</strong>
                </span>
              ))}
            </div>
          </div>
        )}
      </form>

      <form
        onSubmit={handleCalcWorking}
        className="rounded-xl border border-slate-200 bg-white shadow-sm p-4 space-y-3"
      >
        <h2 className="text-base font-semibold text-[#1B3159]">Carga por % de 1RM</h2>
        <div className="grid grid-cols-2 gap-2">
          <label className="text-xs text-slate-600">
            1RM (kg)
            <input
              type="number"
              step="0.5"
              min="1"
              value={refOneRm}
              onChange={(e) => setRefOneRm(e.target.value)}
              placeholder="Ex.: 200"
              required
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
            />
          </label>
          <label className="text-xs text-slate-600">
            Intensidade (%)
            <input
              type="number"
              step="0.5"
              min="1"
              max="100"
              value={intensityPct}
              onChange={(e) => setIntensityPct(e.target.value)}
              placeholder="Ex.: 85"
              required
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#1B3159] focus:outline-none"
            />
          </label>
        </div>
        <button
          type="submit"
          className="w-full rounded-lg bg-[#1B3159] hover:bg-[#254275] py-2 text-sm font-semibold text-white transition"
        >
          Calcular Carga
        </button>

        {workingError && <p className="text-xs text-red-600">{workingError}</p>}

        {workingResult && (
          <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
            <p className="text-sm font-semibold text-[#1B3159]">
              Carga alvo: {workingResult.target_weight_kg} kg
            </p>
            <p className="text-xs text-slate-600">
              {workingResult.intensity_pct}% de {workingResult.one_rm_kg} kg
            </p>
          </div>
        )}
      </form>
    </aside>
  );
}
