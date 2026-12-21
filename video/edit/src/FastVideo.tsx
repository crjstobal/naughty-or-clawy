import React from 'react';
import { OffthreadVideo, Sequence, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { C, MONO } from './theme';

// A slice of a real screen recording: [from, to] in seconds, played at `rate`.
export type Slice = { from: number; to: number; rate: number };

export function slicesSeconds(slices: Slice[]) {
  return slices.reduce((s, x) => s + (x.to - x.from) / x.rate, 0);
}

export const FastVideo: React.FC<{ file: string; slices: Slice[]; style?: React.CSSProperties }> = ({ file, slices, style }) => {
  const { fps } = useVideoConfig();
  const frame = useCurrentFrame();
  let start = 0;
  return (
    <div style={{ position: 'relative', borderRadius: 14, overflow: 'hidden', border: `1px solid ${C.border}`, boxShadow: '0 30px 80px rgba(0,0,0,.45)', ...style }}>
      {slices.map((s, i) => {
        const len = Math.max(1, Math.round(((s.to - s.from) / s.rate) * fps));
        const from = start;
        start += len;
        const active = frame >= from && frame < from + len;
        return (
          <Sequence key={i} from={from} durationInFrames={len} layout="none">
            <OffthreadVideo src={staticFile(`ui/${file}.webm`)} startFrom={Math.round(s.from * fps)} playbackRate={s.rate} muted
              style={{ width: '100%', display: 'block' }} />
            {active && s.rate > 1.5 ? (
              <div style={{ position: 'absolute', right: 24, top: 20, background: 'rgba(118,185,0,.92)', color: '#071000', fontFamily: MONO, fontWeight: 700, fontSize: 26, padding: '6px 14px', borderRadius: 8 }}>
                ⏩ {Math.round(s.rate)}×
              </div>
            ) : null}
          </Sequence>
        );
      })}
    </div>
  );
};
