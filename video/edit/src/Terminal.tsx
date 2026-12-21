import React, { useEffect, useState } from 'react';
import { continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { C, MONO, lineColor } from './theme';

type Cast = { command: string; duration: number; events: [number, string][]; fastForwards: { at: number; real: number }[] };

const TYPE_SECONDS = 1.6;

function screenAt(cast: Cast, t: number): string {
  let s = '';
  for (const [at, text] of cast.events) {
    if (at > t) break;
    s += text;
  }
  // Carriage returns overwrite the current line (spinners, progress).
  return s.split('\n').map((l) => l.split('\r').pop() ?? '').join('\n');
}

export const Terminal: React.FC<{
  file: string; title?: string; speed?: number; rows?: number; fontSize?: number;
  highlight?: RegExp; width?: number | string; height?: number | string;
}> = ({ file, title, speed = 1, rows = 24, fontSize = 22, highlight, width = '100%', height = '100%' }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const [cast, setCast] = useState<Cast | null>(null);
  const [handle] = useState(() => delayRender(`cast ${file}`));
  useEffect(() => {
    fetch(staticFile(`casts/${file}.json`)).then((r) => r.json()).then((c) => { setCast(c); continueRender(handle); });
  }, [file, handle]);
  if (!cast) return null;

  const t = (frame / fps) * speed;
  const typed = Math.min(cast.command.length, Math.floor((t / TYPE_SECONDS) * cast.command.length));
  const outT = t - TYPE_SECONDS - 0.3;
  const screen = outT > 0 ? screenAt(cast, outT) : '';
  const lines = screen.split('\n');
  const visible = lines.slice(Math.max(0, lines.length - rows));
  const ff = cast.fastForwards.find((f) => outT >= f.at - 2.5 && outT < f.at + 0.3);

  return (
    <div style={{ width, height, background: '#0d1117', borderRadius: 14, border: `1px solid ${C.border}`,
      boxShadow: '0 30px 80px rgba(0,0,0,.45)', overflow: 'hidden', display: 'flex', flexDirection: 'column', position: 'relative' }}>
      <div style={{ height: 40, background: '#161b22', display: 'flex', alignItems: 'center', padding: '0 16px', gap: 8 }}>
        {['#ff5f56', '#ffbd2e', '#27c93f'].map((c) => <div key={c} style={{ width: 13, height: 13, borderRadius: 7, background: c }} />)}
        <div style={{ color: C.dim, fontFamily: MONO, fontSize: 16, marginLeft: 12 }}>{title ?? 'javi@servikaki: ~/naughty-or-clawy'}</div>
      </div>
      <div style={{ padding: '18px 22px', fontFamily: MONO, fontSize, lineHeight: 1.38, color: C.text, whiteSpace: 'pre-wrap', wordBreak: 'break-all', flex: 1, overflow: 'hidden' }}>
        <div><span style={{ color: C.green }}>$ </span>{cast.command.slice(0, typed)}{typed < cast.command.length || outT < 0 ? <span style={{ background: C.text }}> </span> : null}</div>
        {visible.map((l, i) => {
          const hl = highlight && highlight.test(l);
          return <div key={i} style={{ color: lineColor(l), background: hl ? 'rgba(239,68,68,.14)' : undefined, fontWeight: hl ? 700 : 400 }}>{l || ' '}</div>;
        })}
      </div>
      {ff ? (
        <div style={{ position: 'absolute', right: 24, top: 56, background: 'rgba(118,185,0,.92)', color: '#071000', fontFamily: MONO, fontWeight: 700, fontSize: 24, padding: '6px 14px', borderRadius: 8 }}>
          ⏩ {ff.real >= 60 ? `${Math.round(ff.real / 60)} min` : `${Math.round(ff.real)} s`}
        </div>
      ) : null}
    </div>
  );
};

export function castSeconds(c: { duration: number }, speed = 1) {
  return (c.duration + TYPE_SECONDS + 0.3) / speed;
}
