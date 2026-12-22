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
  questions_used?: number | null;
  questions_limit?: number | null;
  session_closed?: boolean;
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

export type BiologicalSex = 'masculino' | 'feminino';
export type TrainingExperience = 'menos_1_ano' | '1_a_3_anos' | '3_a_6_anos' | 'mais_6_anos';
export type RecoveryCapacity = 'baixa' | 'moderada' | 'alta';

export interface AthleteProfile {
  name: string;
  sex: BiologicalSex;
  age: number;
  height_cm: number;
  bodyweight_kg: number;
  training_experience: TrainingExperience;
  squat_1rm_kg: number;
  bench_1rm_kg: number;
  deadlift_1rm_kg: number;
  goals: string[];
  competition_date: string | null;
  training_days: string[];
  sleep_hours: number;
  recovery_capacity: RecoveryCapacity;
  injury_history: string;
  equipment_and_restrictions: string;
}

export interface ProfileResponse {
  session_id: string;
  profile: AthleteProfile | null;
}

export type FatigueLevel = 'baixa' | 'moderada' | 'alta';

export interface WeeklyFeedback {
  week_label: string;
  fatigue_level: FatigueLevel;
  completed_as_planned: boolean;
  joint_pain: string;
  notes: string;
}

export interface FeedbackListResponse {
  session_id: string;
  feedbacks: WeeklyFeedback[];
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

export function getProfile(sessionId: string): Promise<ProfileResponse> {
  return requestJson<ProfileResponse>(`/profile/${encodeURIComponent(sessionId)}`);
}

export function saveProfile(sessionId: string, profile: AthleteProfile): Promise<ProfileResponse> {
  return requestJson<ProfileResponse>(`/profile/${encodeURIComponent(sessionId)}`, {
    method: 'PUT',
    body: JSON.stringify(profile),
  });
}

export function getFeedbacks(sessionId: string): Promise<FeedbackListResponse> {
  return requestJson<FeedbackListResponse>(`/feedback/${encodeURIComponent(sessionId)}`);
}

export function saveFeedback(sessionId: string, feedback: WeeklyFeedback): Promise<FeedbackListResponse> {
  return requestJson<FeedbackListResponse>(`/feedback/${encodeURIComponent(sessionId)}`, {
    method: 'POST',
    body: JSON.stringify(feedback),
  });
}
