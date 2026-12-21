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

  it('renderiza o header PowerCoach Pro e status API Online', async () => {
    vi.spyOn(api, 'checkHealth').mockResolvedValue({ status: 'ok' });

    render(<App />);

    expect(screen.getByText('PowerCoach Pro')).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText('API Online')).toBeInTheDocument();
    });
  });

  it('envia pergunta no ChatPanel e exibe resposta e tools_used', async () => {
    const askSpy = vi.spyOn(api, 'askCoach').mockResolvedValue({
      answer: 'Seu 1RM estimado é 185.3 kg.',
      tools_used: ['estimate_1rm'],
      session_id: 'web-test',
    });

    render(<ChatPanel />);

    expect(screen.getByText('Fale com o treinador')).toBeInTheDocument();
    const textarea = screen.getByPlaceholderText(/Pergunte sobre treino/i);
    fireEvent.change(textarea, { target: { value: 'Qual meu 1RM para 160 kg x 5?' } });
    fireEvent.click(screen.getByRole('button', { name: 'Enviar' }));

    await waitFor(() => {
      expect(screen.getByText('Seu 1RM estimado é 185.3 kg.')).toBeInTheDocument();
    });
    expect(screen.getByText('estimate_1rm')).toBeInTheDocument();
    expect(askSpy).toHaveBeenCalledTimes(1);
  });

  it('calcula 1RM no CalculatorsPanel', async () => {
    vi.spyOn(api, 'calc1RM').mockResolvedValue({
      input_weight_kg: 160,
      reps: 5,
      average_1rm_kg: 185.3,
      formulas: { epley: 186.7 },
    });

    render(<CalculatorsPanel />);

    fireEvent.click(screen.getByRole('button', { name: 'Calcular 1RM' }));

    await waitFor(() => {
      expect(screen.getByText(/Média estimada: 185.3 kg/)).toBeInTheDocument();
    });
    expect(screen.getByText('epley')).toBeInTheDocument();
  });
});
