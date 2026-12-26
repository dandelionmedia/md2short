import {useEffect, useState} from 'react';
import {cancelRender, continueRender, delayRender, staticFile} from 'remotion';

/** 폰트가 준비되기 전 프레임이 캡처되지 않도록 렌더를 붙잡는다. */
export const useFonts = () => {
  const [handle] = useState(() => delayRender('font.css 로드'));
  useEffect(() => {
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = staticFile('font/font.css');
    link.onload = () => {
      Promise.all([700, 900].map((w) => document.fonts.load(`${w} 40px "MD2Short"`, '가A1')))
        .then(() => continueRender(handle))
        .catch(cancelRender);
    };
    link.onerror = () => cancelRender(new Error('font/font.css 로드 실패'));
    document.head.appendChild(link);
  }, [handle]);
};
