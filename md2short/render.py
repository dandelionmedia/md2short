"""Remotion staging·render subprocess와 ffprobe 측정."""

import shutil
import subprocess
from pathlib import Path

from .jsonio import write_json
from .timing import seconds_to_ms

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REMOTION_DIR = PROJECT_ROOT / "remotion"
PUBLIC_DIR = REMOTION_DIR / "public"
COMPOSITION = "TechExplainer"
RENDER_TIMEOUT_SECONDS = 1800


def find_ffmpeg_tool(name: str) -> str | None:
    """시스템 PATH 우선, 없으면 Remotion에 동봉된 바이너리."""
    if found := shutil.which(name):
        return found
    for path in (REMOTION_DIR / "node_modules" / "@remotion").glob(f"compositor-*/{name}*"):
        if path.stem == name and path.suffix in {"", ".exe"}:
            return str(path)
    return None


def ensure_remotion_available() -> None:
    if not (REMOTION_DIR / "node_modules").is_dir():
        raise RuntimeError("Remotion 의존성이 없음 — `cd remotion` 후 `npm install`을 실행하세요")
    if not shutil.which("npx"):
        raise RuntimeError("npx를 찾을 수 없음 — Node.js를 설치하세요")


def ensure_ffmpeg_available() -> None:
    for name in ("ffmpeg", "ffprobe"):
        if not find_ffmpeg_tool(name):
            raise RuntimeError(f"{name}를 찾을 수 없음 — PATH에 추가하거나 remotion에서 `npm install`을 실행하세요")


def get_duration_ms(path: Path) -> int:
    ffprobe = Path(find_ffmpeg_tool("ffprobe"))
    result = subprocess.run(
        [str(ffprobe), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path.resolve())],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=ffprobe.parent,  # 동봉 바이너리는 같은 폴더의 공유 라이브러리를 쓴다
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe 실패 ({path.name}): {result.stderr.strip()}")
    return seconds_to_ms(float(result.stdout.strip()))


get_audio_duration_ms = get_duration_ms


def emoticon_source_dir() -> Path:
    for name in ("emoticon", "emoticom"):
        if (PROJECT_ROOT / name).is_dir():
            return PROJECT_ROOT / name
    raise FileNotFoundError("호랑이 PNG 폴더(emoticon/ 또는 emoticom/)가 없음")


def _stage(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or target.stat().st_mtime < source.stat().st_mtime or target.stat().st_size != source.stat().st_size:
        shutil.copy2(source, target)


def stage_assets(job_id: str, audio_path: Path, words_path: Path, asset_names: set[str]) -> str | None:
    """렌더에 쓰이는 자산만 remotion/public에 복사하고, 헤더 로고가 있으면 그 경로를 돌려준다."""
    staging = PUBLIC_DIR / "jobs" / job_id
    _stage(audio_path, staging / "narration.mp3")
    _stage(words_path, staging / "words.json")
    for name in asset_names:
        folder, _, file = name.partition("/")
        if folder == "emoticon":
            _stage(emoticon_source_dir() / file, PUBLIC_DIR / name)
        elif folder == "company":
            _stage(PROJECT_ROOT / name, PUBLIC_DIR / name)
    logo = PROJECT_ROOT / "img" / "header_logo.png"
    if not logo.exists():
        return None
    _stage(logo, PUBLIC_DIR / "img" / logo.name)
    return "img/header_logo.png"


def render_remotion(job_id: str, props: dict, output_path: Path, log_path: Path) -> None:
    props_path = PUBLIC_DIR / "jobs" / job_id / "props.json"
    write_json(props_path, props)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        shutil.which("npx"), "remotion", "render", "src/index.ts", COMPOSITION, str(output_path.resolve()),
        f"--props={props_path}", "--codec=h264", "--width=1080", "--height=1920", "--log=warn", "--overwrite",
    ]  # fmt: skip
    with log_path.open("w", encoding="utf-8") as log:
        log.write(" ".join(command) + "\n")
        log.flush()
        code = subprocess.run(
            command,
            cwd=REMOTION_DIR,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=RENDER_TIMEOUT_SECONDS,
        ).returncode
    if code != 0 or not output_path.exists():
        tail = log_path.read_text(encoding="utf-8", errors="replace")[-1500:]
        raise RuntimeError(f"Remotion 렌더 실패 (exit {code}) — {log_path}\n{tail}")
