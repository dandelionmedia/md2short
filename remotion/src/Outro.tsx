import {AbsoluteFill, Sequence, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {BLACK, YELLOW} from './layout';
import {msToFrames} from './timing';

const OUTRO_MS = 2600;

const Cta: React.FC<{text: string}> = ({text}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{backgroundColor: BLACK, alignItems: 'center', justifyContent: 'center'}}>
      <div style={{textAlign: 'center', transform: `scale(${spring({frame, fps, config: {damping: 14}})})`}}>
        <div style={{fontSize: 260}}>🐯</div>
        <div style={{fontSize: 120, fontWeight: 900, color: YELLOW}}>{text}</div>
      </div>
    </AbsoluteFill>
  );
};

export const Outro: React.FC<{text: string}> = ({text}) => {
  const {durationInFrames} = useVideoConfig();
  return (
    <Sequence from={Math.max(0, durationInFrames - msToFrames(OUTRO_MS))} layout="none">
      <Cta text={text} />
    </Sequence>
  );
};
