export type Word = {text: string; start: number; end: number};
export type WordsDoc = {language_code: string; audio_duration_ms: number; text: string; words: Word[]};

export type TimedCue = {startMs: number; durationMs: number};
export type EmoticonCue = TimedCue & {
  emoticonFileName: string;
  assetKind: 'emoticon' | 'photo';
  visualMode: 'emoticon' | 'photo';
};
export type NumberCardCue = TimedCue & {
  label: string;
  value: string;
  direction: 'up' | 'down' | 'neutral';
};
export type CompanyLogoCue = TimedCue & {fileName: string};
export type CaptionSegment = {startWord: number; endWord: number; startMs: number; endMs: number};

export type CueProps = {
  audioFileName: string;
  wordsFileName: string;
  headerLogoFileName: string | null;
  headerDate: string;
  bgColor: string;
  chunkSize: number;
  emoticonCues: EmoticonCue[];
  captionSegments: CaptionSegment[];
  companyLogoCues: CompanyLogoCue[];
  numberCards: NumberCardCue[];
  highlightKeywords: string[];
  openingText: string;
  openingDurationMs: number;
  showOpening: boolean;
  ctaText: string;
  showOutro: boolean;
  durationInFrames: number;
  /** calculateMetadata가 wordsFileName을 읽어 채운다. */
  words: Word[];
};
