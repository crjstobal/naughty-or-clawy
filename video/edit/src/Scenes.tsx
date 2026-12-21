import React, { useEffect, useState } from 'react';
import { AbsoluteFill, Sequence, continueRender, delayRender, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { C, MONO, SANS } from './theme';
import { Terminal } from './Terminal';
import { FastVideo } from './FastVideo';

const Bg: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill style={{ background: `radial-gradient(1200px 700px at 20% 0%, #1b2440 0%, ${C.bg} 60%)`, fontFamily: SANS, color: C.text }}>
    <Snow />
    {children}
  </AbsoluteFill>
);

const Snow: React.FC = () => {
  const frame = useCurrentFrame();
  const flakes = Array.from({ length: 40 }, (_, i) => i);
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      {flakes.map((i) => {
        const x = (i * 197) % 1920;
        const speed = 0.6 + ((i * 37) % 10) / 10;
        const y = ((frame * speed + i * 83) % 1180) - 60;
        return <div key={i} style={{ position: 'absolute', left: x + Math.sin((frame + i * 20) / 30) * 12, top: y, width: 4 + (i % 3), height: 4 + (i % 3), borderRadius: 4, background: 'rgba(255,255,255,.18)' }} />;
      })}
    </AbsoluteFill>
  );
};

const Caption: React.FC<{ kicker?: string; children: React.ReactNode }> = ({ kicker, children }) => (
  <div style={{ position: 'absolute', left: 80, top: 46, right: 80 }}>
    {kicker ? <div style={{ color: C.nvidia, fontFamily: MONO, fontSize: 24, letterSpacing: 2, textTransform: 'uppercase' }}>{kicker}</div> : null}
    <div style={{ fontSize: 46, fontWeight: 800, marginTop: 6 }}>{children}</div>
  </div>
);

const Pop: React.FC<{ at: number; children: React.ReactNode; style?: React.CSSProperties }> = ({ at, children, style }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: frame - at * fps, fps, config: { damping: 14 } });
  return <div style={{ opacity: s, transform: `translateY(${(1 - s) * 30}px)`, ...style }}>{children}</div>;
};

// 1 ─ Hook
export const Hook: React.FC = () => (
  <Bg>
    <AbsoluteFill style={{ justifyContent: 'center', padding: '0 160px', gap: 28 }}>
      <Pop at={0.2}><div style={{ fontSize: 58, fontWeight: 700 }}>Every skill you install runs with</div></Pop>
      <Pop at={1.6}><div style={{ fontSize: 72, fontWeight: 900 }}>🔑 your keys&nbsp;&nbsp;📁 your files&nbsp;&nbsp;🌐 your network</div></Pop>
      <Pop at={5.6}><div style={{ fontSize: 50, color: C.dim }}>The scanner reads the code. <span style={{ color: C.snow, fontWeight: 800 }}>Nobody watches what it does.</span></div></Pop>
    </AbsoluteFill>
    <Sequence from={Math.round(10.2 * 30)}>
      <Bg>
        <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', gap: 20 }}>
          <Pop at={0}><div style={{ fontSize: 150 }}>🎅</div></Pop>
          <Pop at={0.3}><div style={{ fontSize: 120, fontWeight: 900, letterSpacing: -2 }}>Naughty <span style={{ color: C.dim }}>or</span> <span style={{ color: C.green }}>Clawy</span></div></Pop>
          <Pop at={1.2}><div style={{ fontSize: 44, color: C.dim }}>Before your agent installs it, Santa runs it.</div></Pop>
        </AbsoluteFill>
      </Bg>
    </Sequence>
  </Bg>
);

// 2 ─ How it works
const Box: React.FC<{ title: string; lines: string[]; color: string; at: number; w?: number }> = ({ title, lines, color, at, w = 420 }) => (
  <Pop at={at}>
    <div style={{ width: w, border: `3px solid ${color}`, borderRadius: 20, padding: '26px 30px', background: 'rgba(17,24,39,.85)' }}>
      <div style={{ fontSize: 38, fontWeight: 800, color }}>{title}</div>
      {lines.map((l) => <div key={l} style={{ fontSize: 28, marginTop: 12, color: C.text }}>{l}</div>)}
    </div>
  </Pop>
);
const Arrow: React.FC<{ at: number }> = ({ at }) => <Pop at={at}><div style={{ fontSize: 64, color: C.dim }}>→</div></Pop>;

export const How: React.FC = () => (
  <Bg>
    <Caption kicker="How it works">Detonate first, install later</Caption>
    <AbsoluteFill style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 28, paddingTop: 80 }}>
      <Box at={0.3} color={C.snow} title="Skill" w={300} lines={['plugin', 'MCP server', 'GitHub repo', 'install.sh']} />
      <Arrow at={1.2} />
      <Box at={1.6} color={C.nvidia} title="NVIDIA OpenShell chamber" w={640}
        lines={['🚫 network: default-deny proxy', '🔒 filesystem: Landlock', '🍯 fake SSH/AWS/.env/wallet secrets', '🤖 an OpenClaw agent really uses the skill']} />
      <Arrow at={9.5} />
      <Box at={10} color={C.amber} title="Evidence" w={420} lines={['OCSF: who tried to reach what', 'inotify: which secret was opened']} />
    </AbsoluteFill>
    <Sequence from={Math.round(13.5 * 30)}>
      <AbsoluteFill style={{ justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 90 }}>
        <Pop at={0}><div style={{ display: 'flex', gap: 40, fontSize: 44, fontWeight: 800 }}>
          <span style={{ color: C.red }}>🪨 naughty → block</span>
          <span style={{ color: C.amber }}>🤔 suspicious → ask</span>
          <span style={{ color: C.green }}>🎁 clawy → allow + policy</span>
        </div></Pop>
      </AbsoluteFill>
    </Sequence>
  </Bg>
);

// 3 ─ The gate
export const Gate: React.FC<{ cast: { file: string; speed: number } }> = ({ cast }) => (
  <Bg>
    <Caption kicker="OpenClaw install policy → Naughty or Clawy">A naughty skill never lands</Caption>
    <div style={{ position: 'absolute', left: 80, right: 80, top: 190, bottom: 60 }}>
      <Terminal file={cast.file} speed={cast.speed} rows={22} fontSize={21} title="openclaw skills install (real run)"
        highlight={/honeytoken-read|egress-exfiltration|NAUGHTY/} />
    </div>
  </Bg>
);

// 4 ─ Santa
export const Santa: React.FC<{ ui: { file: string; slices: any[] } }> = ({ ui }) => (
  <Bg>
    <Caption kicker="OpenClaw agent · Santa 🎅">Santa reviews. Santa has limits.</Caption>
    <div style={{ position: 'absolute', left: 160, right: 160, top: 180 }}>
      <FastVideo file={ui.file} slices={ui.slices} />
    </div>
  </Bg>
);

// 5 ─ Clawy (award scene)
const Ocsf: React.FC<{ file: string; at: number }> = ({ file, at }) => {
  const [lines, setLines] = useState<string[]>([]);
  const [h] = useState(() => delayRender('ocsf'));
  useEffect(() => {
    fetch(staticFile(`casts/${file}.json`)).then((r) => (r.ok ? r.json() : null)).then((c) => {
      const txt = c ? c.events.map((e: [number, string]) => e[1]).join('') : '';
      setLines(txt.split('\n').filter((l: string) => /ALLOWED|DENIED/.test(l)).map((l: string) => {
        const m = l.match(/(ALLOWED|DENIED)\s+(\S+)\(\d+\)\s+->\s+(\S+)/);
        return m ? `${m[1]}  ${m[2]}  →  ${m[3]}` : l.trim();
      }));
      continueRender(h);
    }).catch(() => continueRender(h));
  }, [file, h]);
  // The two lines the narration is about: the task's API allowed, everything else denied.
  const allowed = lines.find((l) => l.startsWith('ALLOWED') && /open-meteo/.test(l));
  const denied = lines.find((l) => l.startsWith('DENIED') && /example\.com/.test(l) && /curl/.test(l))
    ?? lines.find((l) => l.startsWith('DENIED') && /example\.com/.test(l));
  const uniq = [allowed, denied].filter(Boolean) as string[];
  return (
    <div style={{ position: 'absolute', left: 80, right: 80, bottom: 40 }}>
      {uniq.map((l, i) => (
        <Pop key={l} at={at + i * 0.6}>
          <div style={{ fontFamily: MONO, fontSize: 30, fontWeight: 700, padding: '10px 22px', marginTop: 10, borderRadius: 10,
            background: l.startsWith('ALLOWED') ? '#0c2417' : '#2a0f12',
            color: l.startsWith('ALLOWED') ? C.green : C.red, border: `2px solid ${l.startsWith('ALLOWED') ? C.green : C.red}` }}>
            OpenShell · {l}
          </div>
        </Pop>
      ))}
    </div>
  );
};

export const Clawy: React.FC<{ casts: { file: string; speed: number; seconds: number }[]; ui: { file: string; slices: any[] }; ocsf: string; seconds: number }> = ({ casts, ui, ocsf, seconds }) => {
  const { fps } = useVideoConfig();
  const termEnd = casts.reduce((s, c) => s + c.seconds, 0);
  let start = 0;
  return (
    <Bg>
      <Caption kicker="⭐ Real task inside OpenShell">Exactly what it proved it needs</Caption>
      <Sequence durationInFrames={Math.round(termEnd * fps)}>
        {casts.map((c) => {
          const from = start;
          start += c.seconds;
          return (
            <Sequence key={c.file} from={Math.round(from * fps)} durationInFrames={Math.round(c.seconds * fps)}>
              <div style={{ position: 'absolute', left: 80, right: 80, top: 180, bottom: 60 }}>
                <Terminal file={c.file} speed={c.speed} rows={22} fontSize={22} title={c.file === '05-policy' ? 'the gift: a least-privilege OpenShell policy' : 'noc scan (real run)'} />
              </div>
            </Sequence>
          );
        })}
      </Sequence>
      <Sequence from={Math.round(termEnd * fps)}>
        <div style={{ position: 'absolute', left: 400, right: 400, top: 150 }}>
          <FastVideo file={ui.file} slices={ui.slices} />
        </div>
        <Ocsf file={ocsf} at={Math.max(0, seconds - termEnd - 7)} />
      </Sequence>
    </Bg>
  );
};

// 6 ─ Campaign
export const Campaign: React.FC<{ campaign: any }> = ({ campaign: c }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const bar = (n: number, color: string, label: string, at: number) => {
    const w = interpolate(frame, [at * fps, (at + 1) * fps], [0, (n / c.total) * 1100], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
    return (
      <div style={{ display: 'flex', alignItems: 'center', gap: 24, marginTop: 26 }}>
        <div style={{ width: 470, fontSize: 38, fontWeight: 800, color }}>{label}</div>
        <div style={{ height: 56, width: w, background: color, borderRadius: 10 }} />
        <div style={{ fontSize: 46, fontWeight: 900 }}>{frame > (at + 0.6) * fps ? n : ''}</div>
      </div>
    );
  };
  return (
    <Bg>
      <Caption kicker="25 trending skills on ClawHub · Dec 21">ClawHub says clean. We watched them run.</Caption>
      <div style={{ position: 'absolute', left: 120, top: 260 }}>
        {bar(c.clawhubClean, C.dim, 'ClawHub: clean', 1.0)}
        {bar(c.clawy, C.green, '🎁 clawy', 4.0)}
        {bar(c.suspicious, C.amber, '🤔 undeclared APIs', 5.5)}
        {bar(c.naughty, C.red, '🪨 thieves', 3.0)}
      </div>
      <Sequence from={Math.round(13 * fps)}>
        <div style={{ position: 'absolute', left: 120, right: 120, bottom: 110 }}>
          <Pop at={0}><div style={{ fontSize: 44, fontWeight: 800 }}>
            In {c.agentSecretHunt} runs the <span style={{ color: C.amber }}>agent</span> went through <span style={{ fontFamily: MONO }}>~/.env</span> and wallets hunting for an API key.
          </div></Pop>
          <Pop at={5}><div style={{ fontSize: 40, color: C.dim, marginTop: 18 }}>Honest skill, nosy agent → secrets on disk need a sandbox.</div></Pop>
        </div>
      </Sequence>
    </Bg>
  );
};

// 7 ─ Outro
export const Outro: React.FC = () => (
  <Bg>
    <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center', gap: 26 }}>
      <Pop at={0}><div style={{ fontSize: 110, fontWeight: 900 }}>🎅 Naughty <span style={{ color: C.dim }}>or</span> <span style={{ color: C.green }}>Clawy</span></div></Pop>
      <Pop at={0.8}><div style={{ fontSize: 38, color: C.dim }}>skills · plugins · MCP servers · GitHub repos · install scripts</div></Pop>
      <Pop at={1.8}><div style={{ fontSize: 38, fontFamily: MONO, color: C.snow }}>github.com/crjstobal/naughty-or-clawy</div></Pop>
      <Pop at={2.6}><div style={{ fontSize: 34 }}>Built with <b>OpenClaw</b> + <b style={{ color: C.nvidia }}>NVIDIA OpenShell</b> · #openclawchallenge</div></Pop>
    </AbsoluteFill>
  </Bg>
);
