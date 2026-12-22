import React from 'react';
import { AbsoluteFill, Audio, Img, OffthreadVideo, Series, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import beats from '../../beats.json';
import { C, FPS, MONO, SANS } from './theme';

// One sentence of narration = one simple visual, exactly as long as the sentence.

const useIn = (delay = 0) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - delay * fps, fps, config: { damping: 15 } });
};

const In: React.FC<{ d?: number; children: React.ReactNode; style?: React.CSSProperties }> = ({ d = 0, children, style }) => {
  const s = useIn(d);
  return <div style={{ opacity: s, transform: `translateY(${(1 - s) * 24}px)`, ...style }}>{children}</div>;
};

const colorOf = (c?: string) => (c === 'amber' ? C.amber : c === 'green' ? C.green : c === 'red' ? C.red : c === 'dim' ? C.dim : C.snow);

const Center: React.FC<{ children: React.ReactNode; gap?: number }> = ({ children, gap = 28 }) => (
  <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', gap, padding: '0 140px', textAlign: 'center' }}>{children}</AbsoluteFill>
);

const LogLine: React.FC<{ text: string; d?: number }> = ({ text, d = 0.4 }) => {
  const ok = /ALLOWED/.test(text);
  const bad = /DENIED|denied/.test(text);
  const color = ok ? C.green : bad ? C.red : C.text;
  return (
    <In d={d}>
      <div style={{ fontFamily: MONO, fontSize: 30, color, background: ok ? '#0c2417' : bad ? '#2a0f12' : '#111827',
        border: `2px solid ${ok ? C.green : bad ? C.red : C.border}`, borderRadius: 12, padding: '14px 26px', display: 'inline-block' }}>
        {text}
      </div>
    </In>
  );
};

const SectionTag: React.FC<{ section: string }> = ({ section }) => {
  const label: Record<string, string> = { problem: 'The problem', nvidia: 'How: NVIDIA OpenShell', demo: 'In OpenClaw' };
  if (!label[section]) return null;
  return <div style={{ position: 'absolute', left: 70, top: 50, fontFamily: MONO, fontSize: 26, letterSpacing: 3, textTransform: 'uppercase',
    color: section === 'nvidia' ? C.nvidia : C.dim }}>{label[section]}</div>;
};

// ── visuals ────────────────────────────────────────────────────────────────

const Cards: React.FC<{ v: any }> = ({ v }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const p = interpolate(frame, [0.6 * fps, durationInFrames - 0.6 * fps], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  return (
    <AbsoluteFill style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 90 }}>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 92px)', gap: 14 }}>
        {Array.from({ length: v.count }, (_, i) => {
          const moved = p * v.count > i;
          return <div key={i} style={{ width: 92, height: 70, borderRadius: 12, background: moved ? '#1f2937' : '#334155',
            border: `2px solid ${moved ? C.nvidia : '#475569'}`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 30,
            opacity: moved ? 0.45 : 1 }}>🧩</div>;
        })}
        <div style={{ gridColumn: '1 / span 5', textAlign: 'center', marginTop: 10, fontSize: 32, color: C.dim }}>{v.label}</div>
      </div>
      <div style={{ fontSize: 90, color: C.dim }}>→</div>
      <div style={{ width: 560, height: 420, borderRadius: 28, border: `5px solid ${C.nvidia}`, display: 'flex', flexDirection: 'column',
        alignItems: 'center', justifyContent: 'center', gap: 18, background: 'rgba(118,185,0,.08)' }}>
        <div style={{ fontSize: 48, fontWeight: 900, color: C.nvidia }}>{v.box}</div>
        <div style={{ fontSize: 120, fontWeight: 900 }}>{Math.round(p * v.count)}</div>
        <div style={{ fontSize: 30, color: C.dim }}>skills detonated</div>
      </div>
    </AbsoluteFill>
  );
};

const Count: React.FC<{ v: any }> = ({ v }) => (
  <Center>
    <In><div style={{ fontSize: 220, fontWeight: 900, color: colorOf(v.color), lineHeight: 1 }}>{v.icon ? `${v.icon} ` : ''}{v.value}</div></In>
    <In d={0.3}><div style={{ fontSize: 54, fontWeight: 700 }}>{v.label}</div></In>
    {v.ticker ? (
      <In d={0.9}><div style={{ fontFamily: MONO, fontSize: 28, color: C.dim, maxWidth: 1500, lineHeight: 1.6 }}>{v.ticker.join('   ·   ')}   · …</div></In>
    ) : null}
  </Center>
);

const Files: React.FC<{ v: any }> = ({ v }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  return (
    <Center gap={22}>
      <In><div style={{ fontSize: 46, fontWeight: 800, marginBottom: 10 }}>Secrets the agent opened <span style={{ color: C.dim, fontWeight: 400 }}>(fake ones, planted by us)</span></div></In>
      {v.files.map((f: string, i: number) => {
        // ~/.env lights up first ("in four"), the rest when the sentence gets to them.
        const at = i === 0 ? 0.5 : (durationInFrames / fps) * 0.48 + i * 0.45;
        const on = frame > at * fps;
        return (
          <div key={f} style={{ fontFamily: MONO, fontSize: 40, padding: '12px 30px', borderRadius: 12, minWidth: 760,
            color: on ? C.red : '#475569', border: `2px solid ${on ? C.red : '#334155'}`, background: on ? '#2a0f12' : 'transparent' }}>
            {on ? '🔓 ' : '🔒 '}{f}{i === 0 ? <span style={{ color: C.dim, fontSize: 30 }}>   ×4 skills</span> : null}
          </div>
        );
      })}
    </Center>
  );
};

const Statement: React.FC<{ v: any }> = ({ v }) => (
  <Center>
    <In><div style={{ fontSize: 150, fontWeight: 900, color: colorOf(v.color) }}>{v.big}</div></In>
    <In d={0.4}><div style={{ fontSize: 46, color: C.dim }}>{v.small}</div></In>
  </Center>
);

const Title: React.FC = () => (
  <Center gap={16}>
    <In><div style={{ fontSize: 150 }}>🎅</div></In>
    <In d={0.15}><div style={{ fontSize: 140, fontWeight: 900, letterSpacing: -2 }}>Naughty <span style={{ color: C.dim }}>or</span> <span style={{ color: C.green }}>Clawy</span></div></In>
  </Center>
);

const Command: React.FC<{ v: any }> = ({ v }) => (
  <Center>
    <In><div style={{ fontFamily: MONO, fontSize: 56, background: '#0d1117', border: `1px solid ${C.border}`, borderRadius: 16, padding: '34px 50px' }}>
      <span style={{ color: C.green }}>$ </span>{v.cmd}</div></In>
    <In d={1.2}><div style={{ fontSize: 46, color: C.red, fontWeight: 700 }}>{v.note}</div></In>
  </Center>
);

const Icons: React.FC<{ v: any }> = ({ v }) => (
  <AbsoluteFill style={{ flexDirection: 'row', justifyContent: 'center', alignItems: 'center', gap: 70 }}>
    {v.items.map((t: string, i: number) => (
      <In key={t} d={0.3 + i * 0.5}><div style={{ fontSize: 76, fontWeight: 800, padding: '40px 50px', borderRadius: 24, border: `3px solid ${C.border}`, background: '#111827' }}>{t}</div></In>
    ))}
  </AbsoluteFill>
);

const Split: React.FC<{ v: any }> = ({ v }) => (
  <AbsoluteFill style={{ flexDirection: 'row', justifyContent: 'center', alignItems: 'center', gap: 80 }}>
    <In><div style={{ width: 620, padding: 50, borderRadius: 24, border: `3px solid ${C.dim}`, textAlign: 'center' }}>
      <div style={{ fontSize: 64, fontWeight: 800 }}>{v.left}</div><div style={{ fontSize: 40, color: C.dim, marginTop: 20 }}>{v.leftNote}</div></div></In>
    <In d={1.4}><div style={{ width: 620, padding: 50, borderRadius: 24, border: `3px dashed ${C.red}`, textAlign: 'center' }}>
      <div style={{ fontSize: 64, fontWeight: 800 }}>{v.right}</div><div style={{ fontSize: 40, color: C.red, marginTop: 20, fontWeight: 800 }}>{v.rightNote}</div></div></In>
  </AbsoluteFill>
);

// NVIDIA OpenShell, layer by layer: the active layer lights up, the rest stay dim.
const LAYERS = [
  { key: 'network', icon: '🚫', title: 'Network proxy', sub: 'default-deny · every attempt logged (OCSF)' },
  { key: 'landlock', icon: '🔒', title: 'Landlock', sub: 'kernel-level filesystem rules' },
  { key: 'credentials', icon: '🔑', title: 'Credential injection', sub: 'placeholders inside, real keys stay outside' },
  { key: 'inside', icon: '🍯🤖', title: 'Inside: fake secrets + an OpenClaw agent', sub: 'the skill runs for real' },
];
const Shell: React.FC<{ v: any }> = ({ v }) => (
  <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', gap: 34 }}>
    <div style={{ width: 1300, borderRadius: 30, border: `5px solid ${C.nvidia}`, padding: '30px 40px 36px', background: 'rgba(118,185,0,.06)' }}>
      <div style={{ fontSize: 50, fontWeight: 900, color: C.nvidia, marginBottom: 20 }}>NVIDIA OpenShell sandbox</div>
      {LAYERS.map((l, i) => {
        const on = v.highlight === 'all' || v.highlight === l.key;
        return (
          <In key={l.key} d={v.highlight === 'all' ? 0.3 + i * 0.35 : 0}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 26, padding: '16px 24px', marginTop: 12, borderRadius: 16,
              background: on ? '#14210a' : 'transparent', border: `2px solid ${on ? C.nvidia : '#1f2937'}`, opacity: on ? 1 : 0.35 }}>
              <div style={{ fontSize: 46, width: 100, textAlign: 'center' }}>{l.icon}</div>
              <div><div style={{ fontSize: 40, fontWeight: 800 }}>{l.title}</div><div style={{ fontSize: 28, color: C.dim }}>{l.sub}</div></div>
            </div>
          </In>
        );
      })}
    </div>
    {v.log ? <LogLine text={v.log} d={0.6} /> : null}
  </AbsoluteFill>
);

const Verdicts: React.FC = () => (
  <AbsoluteFill style={{ flexDirection: 'row', justifyContent: 'center', alignItems: 'center', gap: 50 }}>
    {[['🪨', 'naughty', 'blocked', C.red], ['🤔', 'suspicious', 'you decide', C.amber], ['🎁', 'clawy', 'installed + policy', C.green]].map(([i, t, s, c], k) => (
      <In key={t} d={0.6 + k * 0.6}><div style={{ width: 460, padding: '44px 20px', borderRadius: 26, border: `4px solid ${c}`, textAlign: 'center' }}>
        <div style={{ fontSize: 110 }}>{i}</div><div style={{ fontSize: 62, fontWeight: 900, color: c }}>{t}</div><div style={{ fontSize: 36, color: C.dim, marginTop: 10 }}>{s}</div>
      </div></In>
    ))}
  </AbsoluteFill>
);

const Term: React.FC<{ v: any }> = ({ v }) => (
  <Center>
    <div style={{ width: 1560, textAlign: 'left', background: '#0d1117', borderRadius: 18, border: `1px solid ${C.border}`, overflow: 'hidden' }}>
      <div style={{ background: '#161b22', padding: '14px 24px', fontFamily: MONO, fontSize: 26, color: C.dim }}>$ {v.title}</div>
      <div style={{ padding: '26px 34px' }}>
        {v.lines.map((l: string, i: number) => (
          <In key={i} d={0.4 + i * 0.5}><div style={{ fontFamily: MONO, fontSize: i === 0 ? 50 : 32, fontWeight: i === 0 ? 800 : 400, color: C.red, marginTop: i ? 14 : 0 }}>{l}</div></In>
        ))}
      </div>
    </div>
    <In d={2.6}><div style={{ fontSize: 30, color: C.dim }}>real output · the secrets were fake, planted by Naughty or Clawy</div></In>
  </Center>
);

const Yaml: React.FC<{ v: any }> = ({ v }) => (
  <Center>
    <In><div style={{ fontSize: 50, fontWeight: 800, color: C.green }}>{v.title}</div></In>
    <div style={{ width: 1640, textAlign: 'left', background: '#0d1117', borderRadius: 18, border: `2px solid ${C.green}`, padding: '30px 40px' }}>
      {v.lines.map((l: string, i: number) => (
        <In key={i} d={0.3 + i * 0.25}><div style={{ fontFamily: MONO, fontSize: 33, whiteSpace: 'pre', color: /open-meteo|python/.test(l) ? C.green : C.text }}>{l}</div></In>
      ))}
    </div>
  </Center>
);

const Crop: React.FC<{ v: any }> = ({ v }) => {
  const scale = Math.min(1500 / v.w, 640 / v.h);
  return (
    <AbsoluteFill style={{ alignItems: 'center', justifyContent: 'center', gap: 34 }}>
      <In><div style={{ width: v.w * scale, height: v.h * scale, overflow: 'hidden', borderRadius: 20, border: `1px solid ${C.border}`, background: '#fafafa', position: 'relative', boxShadow: '0 30px 80px rgba(0,0,0,.5)' }}>
        <Img src={staticFile(v.src)} style={{ position: 'absolute', left: -v.x * scale, top: -v.y * scale, width: 1600 * scale }} />
      </div></In>
      {v.log ? <LogLine text={v.log} d={1.0} /> : null}
    </AbsoluteFill>
  );
};


// Real Control UI recording (re-timed by build_live.py) + the real OpenShell log, line by line, in sync.
const POLICY: Record<string, string> = {
  main: 'policy: api.open-meteo.com:443, python3.12 only · everything else denied',
  santa: 'policy: the agent\'s LLM provider only · everything else denied',
  exec: 'tools.exec allowlist: noc · nothing else runs',
};

const Live: React.FC<{ v: any }> = ({ v }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const seg = v.speeds.find((s: any) => t >= s.from && t < s.to) ?? v.speeds[v.speeds.length - 1];
  const shown = v.events.filter((e: any) => e.t <= t).slice(-9);
  const BOX = 920;
  const k = BOX / v.crop[3];
  return (
    <AbsoluteFill>
      <div style={{ position: 'absolute', left: 60, top: 110, width: v.crop[2] * k, height: BOX, borderRadius: 18, overflow: 'hidden',
        border: `1px solid ${C.border}`, boxShadow: '0 30px 80px rgba(0,0,0,.5)', background: '#fff' }}>
        <OffthreadVideo src={staticFile(v.clip)} muted style={{ width: '100%', height: '100%' }} />
        <div style={{ position: 'absolute', left: 18, top: 16, fontFamily: MONO, fontSize: 24, fontWeight: 700, padding: '6px 14px', borderRadius: 10,
          background: seg.x >= 1.5 ? 'rgba(15,23,42,.85)' : 'rgba(22,101,52,.85)', color: '#fff', opacity: seg.x < 0.95 ? 0 : 1 }}>
          {seg.x >= 1.5 ? `⏩ ${Math.round(seg.x)}×` : '● real time'}
        </div>
      </div>
      <div style={{ position: 'absolute', left: 60 + v.crop[2] * k + 40, right: 60, top: 110, height: BOX, background: '#0d1117', borderRadius: 18,
        border: `1px solid ${C.border}`, padding: '26px 30px', display: 'flex', flexDirection: 'column', gap: 14 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div style={{ fontSize: 30, fontWeight: 800, color: v.log === 'exec' ? C.snow : C.nvidia }}>{v.panel}</div>
          <div style={{ fontFamily: MONO, fontSize: 22, color: C.red, opacity: 0.55 + 0.45 * Math.sin(t * 5) }}>● LIVE</div>
        </div>
        <div style={{ fontFamily: MONO, fontSize: 21, color: C.dim, borderBottom: `1px solid ${C.border}`, paddingBottom: 14 }}>{POLICY[v.log]}</div>
        {shown.length === 0 ? <div style={{ fontFamily: MONO, fontSize: 22, color: C.dim }}>waiting for the agent…</div> : null}
        {shown.map((e: any, i: number) => {
          const age = e.t < 0 ? 99 : t - e.t;
          const fresh = Math.max(0, 1 - age / 1.2);
          const [main, why] = e.text.split('   (');
          const col = e.tone === 'green' ? C.green : e.tone === 'red' ? C.red : C.dim;
          return (
            <div key={i} style={{ fontFamily: MONO, borderLeft: `4px solid ${col}`, paddingLeft: 14, opacity: e.t < 0 ? 0.55 : Math.min(1, age * 6),
              background: `rgba(${e.tone === 'red' ? '239,68,68' : '34,197,94'},${0.22 * fresh})`, borderRadius: 6, transform: `translateX(${(1 - Math.min(1, age * 6)) * 30}px)` }}>
              <div style={{ fontSize: 21, color: col, fontWeight: e.tone === 'dim' ? 400 : 700 }}>
                {e.clock ? <span style={{ color: C.dim, fontWeight: 400 }}>{e.clock}  </span> : null}{main}
              </div>
              {why ? <div style={{ fontSize: 18, color: C.dim }}>({why}</div> : null}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const Outro: React.FC = () => (
  <Center gap={24}>
    <In><div style={{ fontSize: 120, fontWeight: 900 }}>🎅 Naughty <span style={{ color: C.dim }}>or</span> <span style={{ color: C.green }}>Clawy</span></div></In>
    <In d={0.8}><div style={{ fontSize: 46, color: C.dim }}>Before your agent installs it, Santa runs it.</div></In>
    <In d={2.2}><div style={{ fontSize: 40 }}>Built with <b>OpenClaw</b> + <b style={{ color: C.nvidia }}>NVIDIA OpenShell</b> · #openclawchallenge</div></In>
  </Center>
);

const VISUALS: Record<string, React.FC<{ v: any }>> = {
  cards: Cards, count: Count, files: Files, statement: Statement, title: Title as any, command: Command, icons: Icons, split: Split,
  shell: Shell, verdicts: Verdicts as any, term: Term, yaml: Yaml, crop: Crop, live: Live, outro: Outro as any,
};

const Snow: React.FC = () => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      {Array.from({ length: 36 }, (_, i) => {
        const y = ((frame * (0.5 + (i % 7) / 10) + i * 97) % 1180) - 60;
        return <div key={i} style={{ position: 'absolute', left: (i * 211) % 1920, top: y, width: 4, height: 4, borderRadius: 4, background: 'rgba(255,255,255,.14)' }} />;
      })}
    </AbsoluteFill>
  );
};

export const beatFrames = (b: any) => Math.round((b.seconds + beats.gap + (b.hold ?? 0)) * FPS);
export const totalFrames = beats.beats.reduce((s: number, b: any) => s + beatFrames(b), 0);

export const BeatsVideo: React.FC = () => (
  <AbsoluteFill style={{ background: `radial-gradient(1300px 800px at 20% 0%, #1b2440 0%, ${C.bg} 60%)`, fontFamily: SANS, color: C.text }}>
    <Series>
      {beats.beats.map((b: any) => {
        const V = VISUALS[b.visual.type];
        return (
          <Series.Sequence key={b.id} durationInFrames={beatFrames(b)}>
            <Snow />
            <SectionTag section={b.section} />
            <V v={b.visual} />
            <Audio src={staticFile(`voice2/${b.id}.mp3`)} />
          </Series.Sequence>
        );
      })}
    </Series>
  </AbsoluteFill>
);
