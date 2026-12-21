function getApiBaseUrl(): string {
  const url = import.meta.env.VITE_API_URL as string | undefined;
  if (!url || !url.trim()) {
    throw new Error('VITE_API_URL não configurada. Defina em frontend/.env (veja frontend/.env.example).');
  }
  return url.replace(/\/+$/, '');
}

export interface HealthResponse {
  status: string;
}

export interface AskResponse {
  answer: string;
  tools_used: string[];
  session_id: string | null;
}

export interface OneRMResponse {
  input_weight_kg: number;
  reps: number;
  average_1rm_kg: number;
  formulas: Record<string, number>;
}

export interface WorkingWeightResponse {
  one_rm_kg: number;
  intensity_pct: number;
  target_weight_kg: number;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
  });

  if (!res.ok) {
    let detail = `Erro HTTP ${res.status}`;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      // mantém mensagem padrão
    }
    throw new Error(detail);
  }

  return (await res.json()) as T;
}

export function checkHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/health');
}

export function askCoach(prompt: string, sessionId: string): Promise<AskResponse> {
  return requestJson<AskResponse>('/ask', {
    method: 'POST',
    body: JSON.stringify({ prompt, session_id: sessionId }),
  });
}

export function calc1RM(weightKg: number, reps: number): Promise<OneRMResponse> {
  return requestJson<OneRMResponse>('/calc/1rm', {
    method: 'POST',
    body: JSON.stringify({ weight_kg: weightKg, reps }),
  });
}

export function calcWorkingWeight(oneRmKg: number, intensityPct: number): Promise<WorkingWeightResponse> {
  return requestJson<WorkingWeightResponse>('/calc/working-weight', {
    method: 'POST',
    body: JSON.stringify({ one_rm_kg: oneRmKg, intensity_pct: intensityPct }),
  });
}
