import {useCurrentFrame} from 'remotion';
import {BOTTOM_HEIGHT, WIDTH, YELLOW} from './layout';
import {msToFrames} from './timing';
import {CaptionSegment, Word} from './types';

const SIDE_PADDING = 60;
const MAX_FONT = 84;
const MIN_FONT = 40;
const LINE_WIDTH = WIDTH - SIDE_PADDING * 2;

/** em 단위 근사 폭: 한글은 전각, 영문·숫자·기호는 반각. */
const emWidth = (text: string) =>
  [...text].reduce((sum, c) => sum + (/[가-힣]/.test(c) ? 0.93 : c === ' ' ? 0.28 : 0.62), 0);

/** 단어를 최대 2줄로 나눈다. 두 줄의 폭 차이가 가장 작은 지점을 고른다. */
const toLines = (words: Word[]): Word[][] => {
  const width = (part: Word[]) => emWidth(part.map((w) => w.text).join(' '));
  if (words.length < 2 || width(words) * MAX_FONT <= LINE_WIDTH) {
    return [words];
  }
  let best = 1;
  for (let i = 1; i < words.length; i++) {
    const widest = (at: number) => Math.max(width(words.slice(0, at)), width(words.slice(at)));
    if (widest(i) < widest(best)) best = i;
  }
  return [words.slice(0, best), words.slice(best)];
};

/** 숫자가 있으면 숫자를, 없으면 키워드를 한 단어만 강조한다. */
const findHighlight = (words: Word[], keywords: string[]) => {
  const numeric = words.findIndex((w) => /\d/.test(w.text));
  return numeric >= 0 ? numeric : words.findIndex((w) => keywords.some((k) => w.text.includes(k)));
};

export const Captions: React.FC<{
  words: Word[];
  segments: CaptionSegment[];
  highlightKeywords: string[];
}> = ({words, segments, highlightKeywords}) => {
  const frame = useCurrentFrame();
  const segment = segments.findLast((s) => msToFrames(s.startMs) <= frame);
  if (!segment) return null;

  const current = words.slice(segment.startWord, segment.endWord);
  const lines = toLines(current);
  const widest = Math.max(...lines.map((l) => emWidth(l.map((w) => w.text).join(' '))));
  const fontSize = Math.max(MIN_FONT, Math.min(MAX_FONT, Math.floor(LINE_WIDTH / widest)));
  const highlight = findHighlight(current, highlightKeywords);
  const active = current.findLastIndex((w) => msToFrames(w.start) <= frame);

  let index = 0;
  return (
    <div
      style={{
        position: 'absolute',
        bottom: 0,
        width: '100%',
        height: BOTTOM_HEIGHT,
        paddingTop: 56,
        textAlign: 'center',
        fontWeight: 900,
        fontSize,
        lineHeight: 1.32,
        letterSpacing: '-0.02em',
        color: 'white',
      }}
    >
      {lines.map((line, l) => (
        <div key={l} style={{whiteSpace: 'nowrap'}}>
          {line.map((word) => {
            const i = index++;
            const speaking = i === active && frame < msToFrames(word.end);
            return (
              <span
                key={i}
                style={{
                  display: 'inline-block',
                  margin: '0 0.13em',
                  color: i === highlight ? YELLOW : 'white',
                  opacity: i <= active ? 1 : 0.45,
                  transform: `scale(${speaking ? 1.04 : 1})`,
                }}
              >
                {word.text}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
};
