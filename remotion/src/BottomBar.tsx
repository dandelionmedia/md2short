import {BLACK, BOTTOM_HEIGHT} from './layout';

export const BottomBar: React.FC = () => (
  <div
    style={{position: 'absolute', bottom: 0, width: '100%', height: BOTTOM_HEIGHT, backgroundColor: BLACK}}
  />
);
