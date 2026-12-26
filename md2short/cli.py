import os
import re
import shutil
import sys
import time
from pathlib import Path
from typing import Annotated

import typer
from dotenv import load_dotenv

from . import render
from .jsonio import read_json
from .pipeline import DEFAULT_OUTPUT_COPY, run_job
from .schema import DEFAULT_MODEL, DEFAULT_VOICES, JobConfig

app = typer.Typer(help="마크다운 1개를 한국어 9:16 숏폼 영상으로 만든다.", no_args_is_help=True)
JOB_ID_RE = re.compile(r"sf_\d{8}_[0-9a-f]{6}")
_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}


@app.callback()
def _main() -> None:
    for stream in (sys.stdout, sys.stderr):  # Windows cp949 콘솔에서 한글·기호 출력 보호
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def _fail(message: str) -> typer.Exit:
    typer.secho(f"오류: {message}", fg="red", err=True)
    return typer.Exit(1)


def _api_key(name: str) -> str | None:
    """.env.example의 자리표시값(`a`)은 설정되지 않은 것으로 본다."""
    value = (os.environ.get(name) or "").strip()
    return value if len(value) >= 10 else None


@app.command()
def run(
    markdown_file: Annotated[Path, typer.Argument(help="입력 마크다운")],
    lang: Annotated[str, typer.Option("--lang", "-l", help="한국어(ko)만 지원")] = "ko",
    voice: Annotated[str, typer.Option("--voice", "-v", help="ElevenLabs voice id")] = DEFAULT_VOICES["ko"],
    speed: Annotated[float, typer.Option(help="TTS 속도 0.7~1.2")] = 1.0,
    template: Annotated[str, typer.Option("--template", "-t")] = "tech_explainer",
    chunk_size: Annotated[int, typer.Option(help="자막 한 덩어리 최대 단어 수 1~24")] = 14,
    bg: Annotated[str, typer.Option(help="가운데 영역 배경색 (0xRRGGBB)")] = "0xFFFFFF",
    jobs_root: Annotated[Path, typer.Option()] = Path("jobs"),
    engine: Annotated[str, typer.Option(help="remotion만 지원")] = "remotion",
    visual_mode: Annotated[str, typer.Option(help="emoticon | photo")] = "emoticon",
    model: Annotated[str, typer.Option(help="OpenAI 대본 모델")] = DEFAULT_MODEL,
    opening: Annotated[bool, typer.Option("--opening/--no-opening", help="날짜 오프닝")] = True,
    outro: Annotated[bool, typer.Option("--outro/--no-outro", help="마지막 구독 CTA 화면")] = False,
    output: Annotated[str, typer.Option("--output", "-o", help="최종 사본 경로. 빈 문자열이면 생략")] = str(
        DEFAULT_OUTPUT_COPY
    ),
) -> None:
    """마크다운으로 영상 1편을 만든다."""
    load_dotenv(Path(".env"))
    if not markdown_file.is_file():
        raise _fail(f"입력 파일이 없음: {markdown_file}")
    if lang != "ko":
        raise _fail("v1은 한국어(ko)만 지원함")
    if engine != "remotion":
        raise _fail("렌더 엔진은 remotion만 지원함")
    if visual_mode not in ("emoticon", "photo"):
        raise _fail("--visual-mode는 emoticon 또는 photo")
    if not 1 <= chunk_size <= 24:
        raise _fail("--chunk-size는 1~24")
    if not 0.7 <= speed <= 1.2:
        raise _fail("--speed는 0.7~1.2")
    if not re.fullmatch(r"(?:0x|#)?[0-9A-Fa-f]{6}", bg):
        raise _fail("--bg는 0xRRGGBB 형식")
    elevenlabs_key, openai_key = _api_key("ELEVENLABS_API_KEY"), _api_key("OPENAI_API_KEY")
    if not elevenlabs_key:
        raise _fail("ELEVENLABS_API_KEY가 없음 — .env.example을 .env로 복사하고 실제 키를 넣으세요")
    if visual_mode == "photo" and not openai_key:
        raise _fail("photo 모드에는 OPENAI_API_KEY가 필요함")
    if not openai_key:
        typer.echo("OPENAI_API_KEY가 없어 원문을 그대로 대본으로 사용합니다.")

    config = JobConfig(
        voice_id=voice, voice_speed=speed, template_id=template, bg_color=bg, chunk_size=chunk_size,
        visual_mode=visual_mode, model=model, show_opening=opening, show_outro=outro,
    )  # fmt: skip
    try:
        report = run_job(
            markdown_file,
            config,
            elevenlabs_key=elevenlabs_key,
            openai_key=openai_key,
            jobs_root=jobs_root,
            output_copy=Path(output) if output else None,
            on_stage=lambda stage: typer.echo(f"  → {stage}"),
        )
    except Exception as exc:
        typer.secho(f"실패: {exc}", fg="red", err=True)
        raise typer.Exit(2) from exc
    if not report["passed"]:
        failed = [c["name"] for c in report["checks"] if not c["passed"]]
        typer.secho(f"QC 실패: {', '.join(failed)}", fg="red", err=True)
        raise typer.Exit(2)
    typer.secho(f"완료: {output or jobs_root / report['job_id'] / 'edit' / 'final.mp4'}", fg="green")


@app.command()
def status(job_id: str, jobs_root: Annotated[Path, typer.Option()] = Path("jobs")) -> None:
    """job 상태와 QC 요약을 출력한다."""
    job_dir = jobs_root / job_id
    if not JOB_ID_RE.fullmatch(job_id) or not (job_dir / "status.json").is_file():
        raise _fail(f"job을 찾을 수 없음: {job_id}")
    doc = read_json(job_dir / "status.json")
    for key in ("job_id", "status", "started_at", "updated_at", "markdown_input", "error"):
        if doc.get(key):
            typer.echo(f"{key}: {doc[key]}")
    if (job_dir / "qc_report.json").is_file():
        report = read_json(job_dir / "qc_report.json")
        for check in report["checks"]:
            mark = "PASS" if check["passed"] else "FAIL"
            typer.echo(f"[{mark}] {check['name']}: {check['delta_ms']:+d}ms (허용 ±{check['tolerance_ms']}ms)")
        typer.echo(f"예상 비용: ${report['cost_estimate_usd']['total']:.4f}")


@app.command()
def clean(
    older_than: Annotated[str, typer.Option(help="예: 3600, 30m, 24h, 7d")],
    jobs_root: Annotated[Path, typer.Option()] = Path("jobs"),
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
) -> None:
    """오래된 job 폴더와 그 Remotion staging 폴더를 삭제한다."""
    match = re.fullmatch(r"(\d+)([smhd]?)", older_than)
    if not match:
        raise _fail("--older-than 형식: 3600, 30m, 24h, 7d")
    cutoff = time.time() - int(match[1]) * _UNITS[match[2] or "s"]
    count = 0
    for job_dir in sorted(jobs_root.glob("sf_*")):
        marker = job_dir / "status.json"
        if not JOB_ID_RE.fullmatch(job_dir.name) or not marker.is_file() or marker.stat().st_mtime > cutoff:
            continue
        count += 1
        typer.echo(f"{'삭제 예정' if dry_run else '삭제'}: {job_dir}")
        if not dry_run:
            shutil.rmtree(job_dir)
            shutil.rmtree(render.PUBLIC_DIR / "jobs" / job_dir.name, ignore_errors=True)
    typer.echo(f"{count}개 job")
