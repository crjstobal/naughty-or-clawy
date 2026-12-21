import React from 'react';
import { Audio, Composition, Series, staticFile } from 'remotion';
import timeline from './timeline.json';
import { FPS, H, W } from './theme';
import { Campaign, Clawy, Gate, Hook, How, Outro, Santa } from './Scenes';
import { BeatsVideo, totalFrames } from './Beats';

const Video: React.FC = () => (
  <Series>
    {timeline.scenes.map((s: any) => {
      const frames = Math.round(s.seconds * FPS);
      let body: React.ReactNode = null;
      if (s.id === '01-hook') body = <Hook />;
      if (s.id === '02-how') body = <How />;
      if (s.id === '03-gate') body = <Gate cast={s.cast} />;
      if (s.id === '04-santa') body = <Santa ui={s.ui} />;
      if (s.id === '05-clawy') body = <Clawy casts={s.casts} ui={s.ui} ocsf={s.ocsf} seconds={s.seconds} />;
      if (s.id === '06-campaign') body = <Campaign campaign={s.campaign} />;
      if (s.id === '07-outro') body = <Outro />;
      return (
        <Series.Sequence key={s.id} durationInFrames={frames}>
          {body}
          <Audio src={staticFile(s.voice)} />
        </Series.Sequence>
      );
    })}
  </Series>
);

export const Root: React.FC = () => (
  <>
  <Composition id="NaughtyOrClawy2" component={BeatsVideo} durationInFrames={totalFrames} fps={FPS} width={W} height={H} />
  <Composition id="NaughtyOrClawy" component={Video} durationInFrames={Math.round(timeline.total * FPS)} fps={FPS} width={W} height={H} />
  </>
);
