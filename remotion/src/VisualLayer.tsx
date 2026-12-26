import {Img, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {CONTENT_HEIGHT, HEADER_HEIGHT, WIDTH} from './layout';
import {cueFrames} from './timing';
import {CompanyLogoCue, EmoticonCue, NumberCardCue, TimedCue} from './types';

const EMOTICON_SIZE = 900;
/** 숫자 카드가 뜨는 컷은 그림을 줄여 아래쪽에 카드 자리를 비워 둔다. */
const EMOTICON_SIZE_WITH_CARD = 760;

const overlaps = (a: TimedCue, b: TimedCue) =>
  a.startMs < b.startMs + b.durationMs && b.startMs < a.startMs + a.durationMs;

const Visual: React.FC<{cue: EmoticonCue; index: number; durationInFrames: number; hasCard: boolean}> = ({
  cue,
  index,
  durationInFrames,
  hasCard,
}) => {
  const frame = useCurrentFrame();
  const photo = cue.assetKind === 'photo';
  const range = photo ? [1, 1.08] : [0.97, 1.03];
  const zoom = interpolate(frame, [0, durationInFrames], index % 2 ? range.reverse() : range);
  const pop = photo ? 1 : interpolate(frame, [0, 6], [0.94, 1], {extrapolateRight: 'clamp'});
  const size = hasCard ? EMOTICON_SIZE_WITH_CARD : EMOTICON_SIZE;
  const box = photo
    ? {left: 0, top: 0, width: WIDTH, height: CONTENT_HEIGHT}
    : {left: (WIDTH - size) / 2, top: hasCard ? 25 : (CONTENT_HEIGHT - size) / 2, width: size, height: size};
  return (
    <Img
      src={staticFile(cue.emoticonFileName)}
      style={{
        position: 'absolute',
        ...box,
        objectFit: photo ? 'cover' : 'contain',
        // 흰 배경 PNG의 사각 테두리가 배경색 위에 드러나지 않게 한다.
        filter: photo ? undefined : 'brightness(1.03)',
        mixBlendMode: photo ? 'normal' : 'multiply',
        transform: `scale(${zoom * pop})`,
      }}
    />
  );
};

export const VisualLayer: React.FC<{
  cues: EmoticonCue[];
  numberCards: NumberCardCue[];
  logoCues: CompanyLogoCue[];
}> = ({cues, numberCards, logoCues}) => (
  <div
    style={{
      position: 'absolute',
      top: HEADER_HEIGHT,
      width: WIDTH,
      height: CONTENT_HEIGHT,
      overflow: 'hidden',
    }}
  >
    {cues.map((cue, i) => {
      const timing = cueFrames(cue);
      return (
        <Sequence key={i} {...timing} layout="none">
          <Visual
            cue={cue}
            index={i}
            durationInFrames={timing.durationInFrames}
            hasCard={numberCards.some((card) => overlaps(card, cue))}
          />
        </Sequence>
      );
    })}
    {logoCues.map((cue, i) => (
      <Sequence key={i} {...cueFrames(cue)} layout="none">
        <Img
          src={staticFile(cue.fileName)}
          style={{position: 'absolute', top: 24, right: 32, width: 180, height: 120, objectFit: 'contain'}}
        />
      </Sequence>
    ))}
  </div>
);
