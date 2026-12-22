import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as api from './api';
import { App } from './App';
import { CalculatorsPanel } from './components/CalculatorsPanel';
import { ChatPanel } from './components/ChatPanel';

describe('PowerCoach Pro Frontend', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('renderiza o header PowerCoach Pro e status Active', async () => {
    vi.spyOn(api, 'checkHealth').mockResolvedValue({ status: 'ok' });

    render(<App />);

    expect(screen.getByRole('heading', { name: 'PowerCoach Pro' })).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText('Active')).toBeInTheDocument();
    });
  });

  it('envia pergunta no ChatPanel quando o usuário já tem perfil salvo', async () => {
    vi.spyOn(api, 'getFeedbacks').mockResolvedValue({ session_id: 'web-test', feedbacks: [] });
    vi.spyOn(api, 'getProfile').mockResolvedValue({
      session_id: 'web-test',
      profile: {
        name: 'Diogo',
        sex: 'masculino',
        age: 26,
        height_cm: 175,
        bodyweight_kg: 83,
        training_experience: '3_a_6_anos',
        squat_1rm_kg: 160,
        bench_1rm_kg: 115,
        deadlift_1rm_kg: 200,
        goals: ['Força máxima'],
        competition_date: null,
        training_days: ['Seg', 'Qua', 'Sex', 'Sáb'],
        sleep_hours: 7.5,
        recovery_capacity: 'moderada',
        injury_history: '',
        equipment_and_restrictions: '',
      },
    });
    const askSpy = vi.spyOn(api, 'askCoach').mockResolvedValue({
      answer: 'Seu 1RM estimado é 185.3 kg.',
      tools_used: ['estimate_1rm'],
      session_id: 'web-test',
    });

    render(<ChatPanel />);

    await waitFor(() => {
      expect(screen.getByText('Fale com o treinador')).toBeInTheDocument();
    });
    const textarea = screen.getByPlaceholderText(/Pergunte sobre treino/i);
    fireEvent.change(textarea, { target: { value: 'Qual meu 1RM para 160 kg x 5?' } });
    fireEvent.click(screen.getByRole('button', { name: 'Enviar' }));

    await waitFor(() => {
      expect(screen.getByText('Seu 1RM estimado é 185.3 kg.')).toBeInTheDocument();
    });
    expect(screen.getByText('estimate_1rm')).toBeInTheDocument();
    expect(askSpy).toHaveBeenCalledTimes(1);
  });

  it('exibe o Wizard inline em 2 passos quando não há perfil salvo e gera periodização inicial ao salvar', async () => {
    vi.spyOn(api, 'getFeedbacks').mockResolvedValue({ session_id: 'web-test', feedbacks: [] });
    vi.spyOn(api, 'getProfile').mockResolvedValue({ session_id: 'web-test', profile: null });
    const askSpy = vi.spyOn(api, 'askCoach').mockResolvedValue({
      answer: 'Aqui está sua periodização inicial de 4 dias.',
      tools_used: ['working_weight_from_1rm'],
      session_id: 'web-test',
    });
    const saveSpy = vi.spyOn(api, 'saveProfile').mockResolvedValue({
      session_id: 'web-test',
      profile: {
        name: 'Diogo',
        sex: 'masculino',
        age: 26,
        height_cm: 175,
        bodyweight_kg: 83,
        training_experience: '3_a_6_anos',
        squat_1rm_kg: 160,
        bench_1rm_kg: 115,
        deadlift_1rm_kg: 200,
        goals: ['Força máxima'],
        competition_date: null,
        training_days: ['Seg', 'Qua', 'Sex', 'Sáb'],
        sleep_hours: 7.5,
        recovery_capacity: 'moderada',
        injury_history: '',
        equipment_and_restrictions: '',
      },
    });

    render(<ChatPanel />);

    await waitFor(() => {
      expect(screen.getByText('Perfil do Aluno — Passo 1 de 2')).toBeInTheDocument();
    });

    fireEvent.change(screen.getByPlaceholderText('Seu nome'), { target: { value: 'Diogo' } });
    fireEvent.change(screen.getByLabelText(/2\. Sexo/i), { target: { value: 'masculino' } });
    fireEvent.change(screen.getByLabelText(/3\. Idade/i), { target: { value: '26' } });
    fireEvent.change(screen.getByLabelText(/4\. Altura/i), { target: { value: '175' } });
    fireEvent.change(screen.getByLabelText(/5\. Peso corporal/i), { target: { value: '83' } });
    fireEvent.change(screen.getByLabelText(/6\. Tempo de treino/i), {
      target: { value: '3_a_6_anos' },
    });
    fireEvent.change(screen.getByLabelText('Agachamento'), { target: { value: '160' } });
    fireEvent.change(screen.getByLabelText('Supino'), { target: { value: '115' } });
    fireEvent.change(screen.getByLabelText('Terra'), { target: { value: '200' } });
    fireEvent.click(screen.getByRole('button', { name: 'Força máxima' }));

    fireEvent.click(screen.getByRole('button', { name: 'Próximo' }));
    expect(screen.getByText('Perfil do Aluno — Passo 2 de 2')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Seg' }));
    fireEvent.change(screen.getByLabelText(/11\. Horas de sono/i), { target: { value: '7.5' } });
    fireEvent.change(screen.getByLabelText(/12\. Recuperação/i), {
      target: { value: 'moderada' },
    });

    fireEvent.click(screen.getByRole('button', { name: 'Salvar Perfil' }));

    await waitFor(() => {
      expect(saveSpy).toHaveBeenCalledTimes(1);
      expect(askSpy).toHaveBeenCalledTimes(1);
    });
    expect(screen.getByText('Fale com o treinador')).toBeInTheDocument();
    expect(screen.getByText(/Diogo:/)).toBeInTheDocument();
    expect(screen.getByText('Aqui está sua periodização inicial de 4 dias.')).toBeInTheDocument();
  });

  it('calcula 1RM no CalculatorsPanel', async () => {
    vi.spyOn(api, 'calc1RM').mockResolvedValue({
      input_weight_kg: 160,
      reps: 5,
      average_1rm_kg: 185.3,
      formulas: { epley: 186.7 },
    });

    render(<CalculatorsPanel />);

    fireEvent.change(screen.getByPlaceholderText('Ex.: 160'), { target: { value: '160' } });
    fireEvent.change(screen.getByPlaceholderText('Ex.: 5'), { target: { value: '5' } });
    fireEvent.click(screen.getByRole('button', { name: 'Calcular 1RM' }));

    await waitFor(() => {
      expect(screen.getByText(/Média estimada: 185.3 kg/)).toBeInTheDocument();
    });
    expect(screen.getByText('epley')).toBeInTheDocument();
  });

  it('renderiza tabela Markdown, botão Baixar PDF e exige feedback antes das próximas semanas', async () => {
    vi.spyOn(api, 'getFeedbacks').mockResolvedValue({ session_id: 'web-test', feedbacks: [] });
    vi.spyOn(api, 'getProfile').mockResolvedValue({
      session_id: 'web-test',
      profile: {
        name: 'Diogo',
        sex: 'masculino',
        age: 26,
        height_cm: 175,
        bodyweight_kg: 83,
        training_experience: '3_a_6_anos',
        squat_1rm_kg: 160,
        bench_1rm_kg: 115,
        deadlift_1rm_kg: 200,
        goals: ['Força máxima'],
        competition_date: null,
        training_days: ['Seg', 'Qua', 'Sex'],
        sleep_hours: 7.5,
        recovery_capacity: 'moderada',
        injury_history: '',
        equipment_and_restrictions: '',
      },
    });
    const askSpy = vi.spyOn(api, 'askCoach').mockResolvedValue({
      answer: '| Dia | Exercício |\n| --- | --- |\n| Segunda | Agachamento |',
      tools_used: [],
      session_id: 'web-test',
    });

    render(<ChatPanel />);

    await waitFor(() => {
      expect(screen.getByText('Fale com o treinador')).toBeInTheDocument();
    });
    fireEvent.change(screen.getByPlaceholderText(/Pergunte sobre treino/i), {
      target: { value: 'Mostre a tabela' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Enviar' }));

    await waitFor(() => {
      expect(screen.getByRole('table')).toBeInTheDocument();
    });
    expect(screen.getByText('Agachamento')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Baixar PDF' })).toBeInTheDocument();

    fireEvent.change(screen.getByPlaceholderText(/Pergunte sobre treino/i), {
      target: { value: 'Gere as próximas semanas do bloco 2' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Enviar' }));

    expect(
      screen.getByText(/Registre primeiro o feedback da planilha atual/i),
    ).toBeInTheDocument();
    expect(askSpy).toHaveBeenCalledTimes(1);
  });
});
