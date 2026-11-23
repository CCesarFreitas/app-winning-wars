import type { ReactNode } from 'react';

export function LinkText({ text }: { text: string }) {
  const result: ReactNode[] = [];
  const pattern = /\[([^\]\n]+)\]\((https?:\/\/[^\s]+?)\)(?=\s|$)|https?:\/\/[^\s<>]+/g;
  let last = 0;
  for (const match of text.matchAll(pattern)) {
    const start = match.index!;
    result.push(text.slice(last, start));
    const raw = match[2] || match[0].replace(/[.,;!?]+$/, '');
    let valid = false;
    try { const url = new URL(raw); valid = ['http:', 'https:'].includes(url.protocol) && !!url.hostname && !url.username && !url.password; } catch { /* texto inválido permanece texto */ }
    result.push(valid ? <a className="mural-link" key={start} href={raw} target="_blank" rel="noopener noreferrer" title={raw}>{match[1] || raw} ↗</a> : match[0]);
    if (valid && !match[2]) result.push(match[0].slice(raw.length));
    last = start + match[0].length;
  }
  result.push(text.slice(last));
  return <>{result}</>;
}
