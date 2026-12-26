import {AbsoluteFill, Img, staticFile} from 'remotion';
import {BLACK, HEADER_HEIGHT, HEADER_SAFE_MARGIN, YELLOW} from './layout';

export const BrandHeader: React.FC<{logoFileName: string | null; date: string}> = ({
  logoFileName,
  date,
}) => (
  <AbsoluteFill
    style={{
      height: HEADER_HEIGHT,
      paddingTop: HEADER_SAFE_MARGIN,
      backgroundColor: BLACK,
      alignItems: 'center',
      justifyContent: 'center',
    }}
  >
    {logoFileName ? (
      <Img
        src={staticFile(logoFileName)}
        style={{maxWidth: 900, height: HEADER_HEIGHT - HEADER_SAFE_MARGIN, objectFit: 'contain'}}
      />
    ) : (
      <div style={{textAlign: 'center', lineHeight: 1.15}}>
        <div style={{fontSize: 92, fontWeight: 900, color: 'white', letterSpacing: '-0.03em'}}>
          데이<span style={{color: YELLOW}}>브리핑</span>
        </div>
        <div style={{fontSize: 38, fontWeight: 700, color: '#B9BBC1', marginTop: 8}}>{date}</div>
      </div>
    )}
  </AbsoluteFill>
);
