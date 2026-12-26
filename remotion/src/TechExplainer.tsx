import {AbsoluteFill, Html5Audio, staticFile} from 'remotion';
import {BottomBar} from './BottomBar';
import {BrandHeader} from './BrandHeader';
import {Captions} from './Captions';
import {NumberCards} from './NumberCard';
import {OpeningBriefing} from './OpeningBriefing';
import {Outro} from './Outro';
import {FONT} from './layout';
import {CueProps} from './types';
import {useFonts} from './useFonts';
import {VisualLayer} from './VisualLayer';

export const TechExplainer: React.FC<CueProps> = (props) => {
  useFonts();
  return (
    <AbsoluteFill style={{backgroundColor: props.bgColor, fontFamily: FONT}}>
      {props.audioFileName ? <Html5Audio src={staticFile(props.audioFileName)} /> : null}
      <VisualLayer
        cues={props.emoticonCues}
        numberCards={props.numberCards}
        logoCues={props.companyLogoCues}
      />
      <NumberCards cards={props.numberCards} />
      <BrandHeader logoFileName={props.headerLogoFileName} date={props.headerDate} />
      <BottomBar />
      <Captions
        words={props.words}
        segments={props.captionSegments}
        highlightKeywords={props.highlightKeywords}
      />
      {props.showOpening ? (
        <OpeningBriefing text={props.openingText} durationMs={props.openingDurationMs} />
      ) : null}
      {props.showOutro ? <Outro text={props.ctaText} /> : null}
    </AbsoluteFill>
  );
};
