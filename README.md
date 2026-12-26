# MD2Short

마크다운 1개를 한국어 9:16 숏폼 영상(1080×1920 MP4)으로 만드는 CLI.

## 설치

필요한 것: [uv](https://docs.astral.sh/uv/), Node.js 20 이상. ffmpeg는 PATH에 없으면 Remotion에 동봉된 것을 쓴다.

```powershell
uv sync
cd remotion; npm install; cd ..
Copy-Item .env.example .env   # 열어서 실제 키로 교체
```

| 키 | 필요 여부 | 용도 |
| --- | --- | --- |
| `ELEVENLABS_API_KEY` | 필수 | 내레이션(TTS)과 단어 시각(Scribe) |
| `OPENAI_API_KEY` | 선택 | 대본 다듬기, `photo` 모드. 없으면 원문을 그대로 읽는다 |

## 실행

```powershell
uv run md2short run sample.md
uv run md2short run sample.md --visual-mode photo   # 실사 이미지 (이미지 비용 별도)
uv run md2short status <job_id>
uv run md2short clean --older-than 7d --dry-run
```

결과는 `output/ret.mp4`, 중간 산출물과 로그는 `jobs/<job_id>/`에 남는다. 전체 옵션은 `uv run md2short run --help`.

종료 코드: `0` 성공, `1` 입력·키 오류, `2` 실행 또는 QC 실패.

## 입력 형식

일반 마크다운, 또는 컷을 직접 지정하는 스토리보드:

```markdown
### 1컷
- **자막**: 샌디스크, 8% 급등했습니다.
- **화면 연출**: 급등
- **이미지 프롬프트**: flash memory chips on a desk
```

`자막`만 읽는다. `화면 연출`은 호랑이 그림 선택, `이미지 프롬프트`는 photo 모드에 쓴다.

## 브랜드 자산 (선택)

- `img/header_logo.png` — 상단 로고. 없으면 "데이브리핑" 글자가 나온다.
- `company/<회사명>.png` — 자막에 회사명이 나올 때 오른쪽 위에 표시된다.
- `remotion/public/font/font.css` — 자막 폰트. 기본은 Pretendard(OFL 1.1).

## 키 없이 미리보기 (Windows)

Windows 내장 한국어 음성으로 전체 파이프라인을 돌린다. 화면 구성 확인용이며 실제 음성 품질과 다르다.

```powershell
uv run python scripts/offline_demo.py sample.md   # → output/offline_demo.mp4
```

## 테스트

```powershell
uv run pytest
cd remotion; npm run typecheck
```

## 라이선스 참고

Remotion은 일정 규모 이상의 회사가 쓰려면 유료 라이선스가 필요하다: https://remotion.dev/license
