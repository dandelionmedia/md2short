"""API 키 없이 파이프라인 전체를 확인하는 개발용 스크립트 (Windows 전용).

ElevenLabs 대신 Windows 내장 한국어 음성으로 읽고, 음성 엔진이 알려 주는 실제 단어 시각을
Scribe 결과 자리에 넣는다. 나머지 단계(자막·cue·Remotion·QC)는 제품 코드 그대로다.

    uv run python scripts/offline_demo.py sample.md
"""

import json
import subprocess
import sys
import tempfile
import wave
from array import array
from pathlib import Path

from md2short import pipeline, render, transcript, voice
from md2short.jsonio import read_json, write_json
from md2short.schema import JobConfig

PS_SCRIPT = r"""
param($TextPath, $WavPath, $JsonPath)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
Add-Type -ReferencedAssemblies System.Speech -TypeDefinition @'
using System.Collections.Generic;
using System.Speech.Synthesis;
public static class Speaker {
  public static List<string> Speak(string text, string wav) {
    var marks = new List<string>();
    using (var s = new SpeechSynthesizer()) {
      s.SelectVoiceByHints(VoiceGender.NotSet, VoiceAge.NotSet, 0, new System.Globalization.CultureInfo("ko-KR"));
      s.Rate = 2;
      s.SetOutputToWaveFile(wav, new System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, System.Speech.AudioFormat.AudioBitsPerSample.Sixteen, System.Speech.AudioFormat.AudioChannel.Mono));
      s.SpeakProgress += (o, e) => marks.Add(e.CharacterPosition + "," + e.AudioPosition.TotalSeconds.ToString(System.Globalization.CultureInfo.InvariantCulture));
      s.Speak(text);
    }
    return marks;
  }
}
'@
$text = [IO.File]::ReadAllText($TextPath, [Text.Encoding]::UTF8)
$marks = [Speaker]::Speak($text, $WavPath)
[IO.File]::WriteAllText($JsonPath, '["' + ($marks -join '","') + '"]')
"""


def trim_trailing_silence(path: Path, threshold: int = 100) -> None:
    """마지막 단어 끝이 곧 오디오 끝이 되게 한다 (16-bit WAV)."""
    with wave.open(str(path)) as f:
        params, samples = f.getparams(), array("h", f.readframes(f.getnframes()))
    end = next((i for i in range(len(samples) - 1, -1, -1) if abs(samples[i]) > threshold), 0) + 1
    with wave.open(str(path), "wb") as f:
        f.setparams(params)
        f.writeframes(samples[: end - end % params.nchannels].tobytes())


def synthesize(text: str, out_path: Path, *, logs_dir: Path, **_) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        script, source, wav, marks = (tmp_dir / n for n in ("s.ps1", "t.txt", "a.wav", "m.json"))
        script.write_text(PS_SCRIPT, encoding="utf-8-sig")
        source.write_text(text, encoding="utf-8")
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, source, wav, marks],
            check=True, timeout=120,
        )  # fmt: skip
        ffmpeg = Path(render.find_ffmpeg_tool("ffmpeg"))
        trim_trailing_silence(wav)
        subprocess.run(
            [ffmpeg, "-y", "-v", "error", "-i", wav, "-ar", "44100", "-b:a", "128k", out_path],
            check=True, timeout=120, cwd=ffmpeg.parent,
        )  # fmt: skip
        positions = [m.split(",") for m in json.loads(marks.read_text(encoding="utf-8"))]
    write_json(logs_dir / "offline_marks.json", {"text": text, "marks": positions})


def transcribe(audio_path: Path, *, audio_duration_ms: int, logs_dir: Path, **_):
    data = read_json(logs_dir / "offline_marks.json")
    text, marks = data["text"], [(int(p), float(t)) for p, t in data["marks"]]
    words, cursor = [], 0
    for token in text.split():
        start = text.index(token, cursor)
        cursor = start + len(token)
        time = next((t for p, t in marks if start <= p < cursor), None)
        if time is None:  # 엔진이 앞 단어와 묶어 읽은 경우
            words[-1]["text"] += f" {token}"
        else:
            words.append({"text": token, "start": time})
    ends = [w["start"] for w in words[1:]] + [audio_duration_ms / 1000]
    raw = {"language_code": "kor", "text": text, "words": [{**w, "end": e} for w, e in zip(words, ends)]}
    write_json(logs_dir / "scribe_raw.json", raw)
    return transcript.parse_scribe(raw, audio_duration_ms)


if __name__ == "__main__":
    voice.synthesize, transcript.transcribe = synthesize, transcribe
    report = pipeline.run_job(
        Path(sys.argv[1] if len(sys.argv) > 1 else "sample.md"),
        JobConfig(),
        elevenlabs_key="offline",
        output_copy=Path("output/offline_demo.mp4"),
        on_stage=lambda s: print("  →", s, flush=True),
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
