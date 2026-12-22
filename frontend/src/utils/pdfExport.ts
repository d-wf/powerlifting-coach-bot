import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';
import type { AthleteProfile } from '../api';

export type ContentBlock =
  | { type: 'text'; lines: string[] }
  | { type: 'table'; headers: string[]; rows: string[][] };

function parseTableCells(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, '')
    .replace(/\|$/, '')
    .split('|')
    .map((cell) => cell.trim());
}

function isSeparatorLine(line: string): boolean {
  return /^\|?(\s*:?-+:?\s*\|)+\s*:?-+:?\s*\|?$/.test(line.trim());
}

export function parseMessageBlocks(content: string): ContentBlock[] {
  const lines = content.split('\n');
  const blocks: ContentBlock[] = [];
  let i = 0;
  let textBuffer: string[] = [];

  const flushText = () => {
    if (textBuffer.length > 0) {
      blocks.push({ type: 'text', lines: textBuffer });
      textBuffer = [];
    }
  };

  while (i < lines.length) {
    const line = lines[i];
    if (line.includes('|') && i + 1 < lines.length && isSeparatorLine(lines[i + 1])) {
      flushText();
      const headers = parseTableCells(line);
      i += 2;
      const rows: string[][] = [];
      while (i < lines.length && lines[i].includes('|') && lines[i].trim() !== '') {
        rows.push(parseTableCells(lines[i]));
        i += 1;
      }
      blocks.push({ type: 'table', headers, rows });
      continue;
    }
    textBuffer.push(line);
    i += 1;
  }
  flushText();
  return blocks;
}

export function exportPlanToPdf(content: string, profile: AthleteProfile | null) {
  const doc = new jsPDF({ orientation: 'landscape', unit: 'mm', format: 'a4' });
  const pageWidth = doc.internal.pageSize.getWidth();

  doc.setFillColor(16, 30, 56);
  doc.rect(0, 0, pageWidth, 22, 'F');
  doc.setTextColor(255, 255, 255);
  doc.setFontSize(15);
  doc.text('PowerCoach Pro — Planilha de Treino', 14, 11);

  doc.setFontSize(9);
  const subtitle = profile
    ? `Atleta: ${profile.name} | Agach: ${profile.squat_1rm_kg} kg | Sup: ${profile.bench_1rm_kg} kg | Terra: ${profile.deadlift_1rm_kg} kg | Dias: ${profile.training_days.join(', ')}`
    : 'Planilha personalizada de Powerlifting';
  doc.text(subtitle, 14, 17);

  let y = 30;
  const blocks = parseMessageBlocks(content);

  for (const block of blocks) {
    if (block.type === 'text') {
      const cleanText = block.lines.join('\n').replace(/\*\*/g, '').trim();
      if (!cleanText) continue;
      doc.setTextColor(15, 23, 42);
      doc.setFontSize(10);
      const wrapped = doc.splitTextToSize(cleanText, pageWidth - 28) as string[];
      if (y + wrapped.length * 5 > doc.internal.pageSize.getHeight() - 15) {
        doc.addPage();
        y = 18;
      }
      doc.text(wrapped, 14, y);
      y += wrapped.length * 5 + 4;
    } else {
      autoTable(doc, {
        startY: y,
        head: [block.headers],
        body: block.rows.map((r) => block.headers.map((_, idx) => (r[idx] ?? '').replace(/\*\*/g, ''))),
        styles: { fontSize: 8.5, cellPadding: 2.5 },
        headStyles: { fillColor: [16, 30, 56], textColor: [255, 255, 255] },
        alternateRowStyles: { fillColor: [248, 250, 252] },
        margin: { left: 14, right: 14 },
      });
      const finalY = (doc as unknown as { lastAutoTable?: { finalY: number } }).lastAutoTable?.finalY;
      y = (finalY ?? y) + 8;
    }
  }

  const safeName = profile?.name ? profile.name.toLowerCase().replace(/[^a-z0-9]+/g, '-') : 'atleta';
  const blockMatch = content.match(/bloco\s*\d+/i)?.[0]?.toLowerCase().replace(/\s+/g, '-');
  const now = new Date();
  const stamp = [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, '0'),
    String(now.getDate()).padStart(2, '0'),
    '-',
    String(now.getHours()).padStart(2, '0'),
    String(now.getMinutes()).padStart(2, '0'),
    String(now.getSeconds()).padStart(2, '0'),
  ].join('');
  const parts = ['powercoach', safeName, blockMatch, stamp].filter(Boolean);
  doc.save(`${parts.join('-')}.pdf`);
}
