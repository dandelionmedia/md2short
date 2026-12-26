import {Sequence, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {BLACK, BOTTOM_HEIGHT, DOWN, UP} from './layout';
import {cueFrames} from './timing';
import {NumberCardCue} from './types';

const COLORS = {up: UP, down: DOWN, neutral: BLACK};
const ARROWS = {up: '▲', down: '▼', neutral: ''};

const Card: React.FC<{card: NumberCardCue}> = ({card}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const scale = spring({frame, fps, config: {damping: 13, stiffness: 190}});
  return (
    <div
      style={{
        position: 'absolute',
        bottom: BOTTOM_HEIGHT + 34,
        width: '100%',
        display: 'flex',
        justifyContent: 'center',
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 26,
          padding: '18px 44px',
          borderRadius: 28,
          border: '6px solid white',
          boxShadow: '0 10px 30px rgba(0,0,0,0.28)',
          backgroundColor: COLORS[card.direction],
          color: 'white',
          fontWeight: 900,
          whiteSpace: 'nowrap',
          transform: `scale(${scale}) rotate(-2.5deg)`,
        }}
      >
        {card.label ? <span style={{fontSize: 52}}>{card.label}</span> : null}
        <span style={{fontSize: 92, lineHeight: 1.1, letterSpacing: '-0.02em'}}>{card.value}</span>
        {ARROWS[card.direction] ? <span style={{fontSize: 52}}>{ARROWS[card.direction]}</span> : null}
      </div>
    </div>
  );
};

export const NumberCards: React.FC<{cards: NumberCardCue[]}> = ({cards}) => (
  <>
    {cards.map((card, i) => (
      <Sequence key={i} {...cueFrames(card)} layout="none">
        <Card card={card} />
      </Sequence>
    ))}
  </>
);
