export const FPS = 30;

/** ms → frame 변환의 유일한 헬퍼. */
export const msToFrames = (ms: number) => Math.round((ms * FPS) / 1000);

/** cue 끝을 절대 시각에서 계산해 인접 cue 사이에 빈 프레임이 생기지 않게 한다. */
export const cueFrames = (cue: {startMs: number; durationMs: number}) => {
  const from = msToFrames(cue.startMs);
  return {from, durationInFrames: Math.max(1, msToFrames(cue.startMs + cue.durationMs) - from)};
};
