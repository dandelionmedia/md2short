import {CalculateMetadataFunction, Composition, staticFile} from 'remotion';
import {HEIGHT, WIDTH} from './layout';
import {TechExplainer} from './TechExplainer';
import {FPS} from './timing';
import {CueProps, WordsDoc} from './types';

const defaultProps: CueProps = {
  audioFileName: '',
  wordsFileName: '',
  headerLogoFileName: null,
  headerDate: '',
  bgColor: '#FFFFFF',
  chunkSize: 14,
  emoticonCues: [],
  captionSegments: [],
  companyLogoCues: [],
  numberCards: [],
  highlightKeywords: [],
  openingText: '',
  openingDurationMs: 0,
  showOpening: false,
  ctaText: '',
  showOutro: false,
  durationInFrames: 90,
  words: [],
};

const calculateMetadata: CalculateMetadataFunction<CueProps> = async ({props}) => {
  if (!props.wordsFileName) {
    return {durationInFrames: props.durationInFrames};
  }
  const response = await fetch(staticFile(props.wordsFileName));
  if (!response.ok) {
    throw new Error(`words.json 로드 실패: ${props.wordsFileName} (${response.status})`);
  }
  const doc = (await response.json()) as WordsDoc;
  return {durationInFrames: props.durationInFrames, props: {...props, words: doc.words}};
};

export const Root: React.FC = () => (
  <Composition
    id="TechExplainer"
    component={TechExplainer}
    width={WIDTH}
    height={HEIGHT}
    fps={FPS}
    durationInFrames={defaultProps.durationInFrames}
    defaultProps={defaultProps}
    calculateMetadata={calculateMetadata}
  />
);
