#!/usr/bin/env python3
"""kb_doc_tts.py — Optional Pocket TTS installer & per-beat WAV synthesizer for SHOW narrations.

Uses Kyutai's `pocket-tts` (CPU, ~100M params, zero GPU required, MIT license) inside an isolated
venv at `<board>/_tts_venv`. When disabled, offline, or uninstalled, returns clean metadata
so CinemaEngine seamlessly falls back to browser Web Speech API (`speechSynthesis`) or mute.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import kb_doc_store

DEFAULT_VOICE = "alba"
SAFE_BEATS_SYNTH_SCRIPT = r'''
import json, os, sys
from pathlib import Path

beats_path = Path(sys.argv[1])
out_dir = Path(sys.argv[2])
voice_name = sys.argv[3]
beats = json.loads(beats_path.read_text(encoding="utf-8"))
out_dir.mkdir(parents=True, exist_ok=True)

from pocket_tts import TTSModel
import scipy.io.wavfile as wavfile

tts = TTSModel.load_model()
state = tts.get_state_for_audio_prompt(voice_name)
sr = tts.sample_rate
manifest = {"engine": "pocket-tts", "voice": voice_name, "sample_rate": sr, "beats": []}
for i, b in enumerate(beats):
    if not isinstance(b, dict):
        continue
    text = str(b.get("narration") or b.get("so") or b.get("caption") or "").strip()
    if not text:
        continue
    audio = tts.generate_audio(state, text)
    arr = audio.detach().cpu().numpy() if hasattr(audio, "detach") else audio
    fname = f"beat-{i + 1:02d}.wav"
    wavfile.write(str(out_dir / fname), sr, arr)
    manifest["beats"].append({
        "index": i,
        "file": fname,
        "text": text,
        "duration_s": round(float(len(arr)) / float(sr), 2),
    })
(out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(json.dumps({"ok": True, "count": len(manifest["beats"])}))
'''


def _tts_venv_dir(board: Path) -> Path:
    return Path(board) / "_tts_venv"


def _tts_python(venv_dir: Path) -> Path:
    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def _section_audio_dir(board: Path, project: str, slug: str) -> Path:
    proj = kb_doc_store._validate_project(project)
    sec = kb_doc_store.validate_slug(slug)
    return kb_doc_store.doc_root(Path(board), proj) / "sections" / sec / "audio"


def is_pocket_tts_ready(board: Path) -> bool:
    py = _tts_python(_tts_venv_dir(board))
    if not py.is_file():
        return False
    try:
        r = subprocess.run([str(py), "-c", "import pocket_tts, scipy"], capture_output=True, text=True, timeout=15)
        return r.returncode == 0
    except Exception:
        return False


def ensure_pocket_tts(board: Path, auto_install: bool = False) -> dict[str, Any]:
    if is_pocket_tts_ready(board):
        return {"ok": True, "engine": "pocket-tts", "installed_now": False}
    if not auto_install:
        return {"ok": False, "engine": "speechSynthesis-fallback", "reason": "pocket-tts not installed"}
    venv_dir = _tts_venv_dir(board)
    py = _tts_python(venv_dir)
    try:
        if not py.is_file():
            subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], check=True, timeout=90)
        subprocess.run(
            [str(py), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "pocket-tts", "scipy"],
            check=True, timeout=300,
        )
        return {"ok": True, "engine": "pocket-tts", "installed_now": True}
    except Exception as e:
        return {"ok": False, "engine": "speechSynthesis-fallback", "reason": str(e)[:200]}


def extract_beats_from_show_js(show_js: str) -> list[dict[str, Any]]:
    """Best-effort extraction of beat narrations from generated show.js when storyboard wasn't passed."""
    out: list[dict[str, Any]] = []
    for m in re.finditer(
        r"narration\s*:\s*(['\"`])((?:\\.|(?!\1).)*)\1", show_js or ""
    ):
        txt = m.group(2).replace('\\"', '"').replace("\\'", "'").strip()
        if txt:
            out.append({"narration": txt})
    return out


def resolve_audio_file(board: Path, project: str, slug: str, filename: str) -> Path | None:
    # Validate project and slug first (raises ValueError on traversal/invalid segments -> HTTP 400)
    adir = _section_audio_dir(board, project, slug).resolve()
    board_root = Path(board).resolve()
    if board_root not in adir.parents:
        raise ValueError("Resolved audio directory escapes board root.")
    if not re.match(r"^(?:manifest\.json|beat-\d{2}\.wav)$", filename or ""):
        return None
    target = (adir / filename).resolve()
    if adir not in target.parents or not target.is_file():
        return None
    return target


def write_silent_wav(path: Path, duration_s: float = 0.25, sample_rate: int = 24000) -> None:
    """Create a valid minimal WAV placeholder for deterministic tests or fallback validation."""
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = max(1, int(duration_s * sample_rate))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(b"\x00\x00" * frames)


def synthesize_show_audio(
    board: Path,
    project: str,
    slug: str,
    beats: list[dict[str, Any]],
    *,
    enabled: bool = True,
    auto_install: bool = False,
    voice: str = DEFAULT_VOICE,
) -> dict[str, Any]:
    """Generate per-beat WAV narration files into `<section>/audio/` if Pocket TTS is available."""
    adir = _section_audio_dir(board, project, slug)
    if not enabled:
        return {"ok": False, "engine": "disabled", "beats": []}
    indexed_beats = [
        (i, str(b.get("narration") or b.get("so") or b.get("caption") or "").strip())
        for i, b in enumerate(beats or [])
        if isinstance(b, dict)
    ]
    clean_indexed = [(i, txt) for i, txt in indexed_beats if txt]
    if not clean_indexed:
        return {"ok": False, "engine": "none", "reason": "no narratable beats", "beats": []}

    prep = ensure_pocket_tts(board, auto_install=auto_install)
    if not prep.get("ok"):
        # Preserve original 0-based beat index even when an earlier beat has blank text
        adir.mkdir(parents=True, exist_ok=True)
        fallback_manifest = {
            "engine": "speechSynthesis-fallback",
            "reason": prep.get("reason", ""),
            "voice": voice,
            "beats": [
                {"index": i, "file": None, "text": txt}
                for i, txt in clean_indexed
            ],
        }
        (adir / "manifest.json").write_text(json.dumps(fallback_manifest, indent=2), encoding="utf-8")
        return {"ok": False, **fallback_manifest}

    py = _tts_python(_tts_venv_dir(board))
    adir.mkdir(parents=True, exist_ok=True)
    beats_json = adir / "_beats_input.json"
    # Keep original list slots (empty dict for silent/unvoiced beats) so SAFE_BEATS_SYNTH_SCRIPT preserves beat indices
    beats_payload = [
        (b if (isinstance(b, dict) and str(b.get("narration") or b.get("so") or b.get("caption") or "").strip()) else {})
        for b in (beats or [])
    ]
    beats_json.write_text(json.dumps(beats_payload, indent=2), encoding="utf-8")
    try:
        r = subprocess.run(
            [str(py), "-c", SAFE_BEATS_SYNTH_SCRIPT, str(beats_json), str(adir), voice],
            capture_output=True, text=True, timeout=180,
        )
        if r.returncode != 0:
            return {"ok": False, "engine": "speechSynthesis-fallback", "reason": (r.stderr or r.stdout)[-240:], "beats": []}
        manifest = json.loads((adir / "manifest.json").read_text(encoding="utf-8"))
        return {"ok": True, **manifest}
    except Exception as e:
        return {"ok": False, "engine": "speechSynthesis-fallback", "reason": str(e)[:200], "beats": []}
    finally:
        beats_json.unlink(missing_ok=True)
