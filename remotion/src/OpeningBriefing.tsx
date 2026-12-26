import {AbsoluteFill, Sequence, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {BLACK, BOTTOM_HEIGHT, HEADER_HEIGHT, YELLOW} from './layout';
import {cueFrames} from './timing';

const Box: React.FC<{text: string}> = ({text}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  // 첫 프레임이 썸네일로 쓰일 수 있어 처음부터 보이는 크기에서 시작한다.
  const scale = 0.9 + 0.1 * spring({frame, fps, config: {damping: 14}});
  const [first, ...rest] = text.split('\n');
  return (
    <AbsoluteFill
      style={{top: HEADER_HEIGHT, bottom: BOTTOM_HEIGHT, height: 'auto', alignItems: 'center', justifyContent: 'center'}}
    >
      <div
        style={{
          padding: '70px 80px',
          borderRadius: 48,
          backgroundColor: YELLOW,
          border: `10px solid ${BLACK}`,
          color: BLACK,
          textAlign: 'center',
          fontWeight: 900,
          lineHeight: 1.2,
          letterSpacing: '-0.03em',
          whiteSpace: 'nowrap',
          transform: `scale(${scale})`,
        }}
      >
        <div style={{fontSize: 84}}>{first}</div>
        <div style={{fontSize: 150}}>{rest.join(' ')}</div>
      </div>
    </AbsoluteFill>
  );
};

export const OpeningBriefing: React.FC<{text: string; durationMs: number}> = ({text, durationMs}) => (
  <Sequence {...cueFrames({startMs: 0, durationMs})} layout="none">
    <Box text={text} />
  </Sequence>
);
