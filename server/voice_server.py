"""
Topdoo Neural Voice Studio & Acoustic Zero-Shot Voice Cloner Server
Runs via PM2 on 127.0.0.1:17495 and is proxied at /api/voice/ by Nginx.

Capabilities:
1. Multi-speaker Neural TTS (Vietnamese Male/Female + English) via Microsoft Neural Edge Voices
   with independent pitch-shifting, formant preservation, and acoustic EQ via ffmpeg + rubberband.
2. Zero-shot Acoustic Voice Cloning (/clone):
   - Decodes any browser recording (.webm/.ogg) or uploaded audio (.mp3/.wav/.m4a)
   - Extracts voiced fundamental frequency (F0 median & range) via autocorrelation
   - Auto-detects vocal register/gender and selects matching neural backbone
   - Computes 8-band Long-Term Average Spectrum (LTAS) differential vocal-tract EQ curve
   - Applies pitch scaling + timbre EQ + studio loudness normalization on synthesis
"""

import asyncio
import json
import logging
import os
import re
import socket
import subprocess
import tempfile
import time
import uuid
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import edge_tts
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

try:
    from piper.voice import PiperVoice  # type: ignore
    from piper.config import SynthesisConfig  # type: ignore
except Exception:
    PiperVoice = None
    SynthesisConfig = None

# Force IPv4 DNS resolution so aiohttp/edge-tts never stalls on blackholed IPv6 routes
_orig_getaddrinfo = socket.getaddrinfo


def _ipv4_only_getaddrinfo(*args: Any, **kwargs: Any) -> Any:
    res = _orig_getaddrinfo(*args, **kwargs)
    v4 = [r for r in res if r[0] == socket.AF_INET]
    return v4 or res


socket.getaddrinfo = _ipv4_only_getaddrinfo

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("topdoo-voice")

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("TOPDOO_VOICE_DATA_DIR", BASE_DIR / "data"))
MODELS_DIR = Path(os.environ.get("TOPDOO_VOICE_MODELS_DIR", BASE_DIR.parent / "models"))
if not MODELS_DIR.exists() and Path("/opt/topdoo-voice/models").exists():
    MODELS_DIR = Path("/opt/topdoo-voice/models")
SAMPLES_DIR = DATA_DIR / "samples"
PROFILES_FILE = DATA_DIR / "profiles.json"

DATA_DIR.mkdir(parents=True, exist_ok=True)
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

OMNIVOICE_DIR = Path(os.environ.get("TOPDOO_OMNIVOICE_DIR", "/opt/omnivoice"))
OMNIVOICE_TTS_BIN = OMNIVOICE_DIR / "omnivoice.cpp/build/omnivoice-tts"
OMNIVOICE_CODEC_BIN = OMNIVOICE_DIR / "omnivoice.cpp/build/omnivoice-codec"
OMNIVOICE_BASE_MODEL = OMNIVOICE_DIR / "models/omnivoice-base-Q4_K_M.gguf"
OMNIVOICE_CODEC_MODEL = OMNIVOICE_DIR / "models/omnivoice-tokenizer-Q4_K_M.gguf"

_OMNIVOICE_LOCK = asyncio.Lock()
_SYNTH_JOBS: Dict[str, Dict[str, Any]] = {}
_OMNIVOICE_STEP_RE = re.compile(r"\[MaskGIT-Step\]\s+(\d+)/(\d+)")
_OMNIVOICE_CHUNK_RE = re.compile(r"\[TTS-(?:Long|Stream)\]\s+Chunk\s+(\d+)/(\d+)")

_PIPER_MODELS: Dict[str, Any] = {}
_EDGE_VI_COOLDOWN_UNTIL: float = 0.0
# Calibrated native Vietnamese speakers inside vi_VN-vivos-x_low.onnx
VIVOS_SPEAKER_BANK: List[Tuple[int, str, float]] = [
    (57, "Nam", 106.7),
    (29, "Nam", 124.0),
    (50, "Nam", 134.5),
    (6, "Nữ", 186.0),
    (18, "Nữ", 235.3),
]
PRESET_VIVOS_MAP: Dict[str, Tuple[str, Optional[int], float]] = {
    "kokoro-vi-huyen": ("vais1000", None, 225.0),
    "chatter-podcaster": ("vivos", 6, 186.0),
    "topdoo-vi-giabao": ("vivos", 50, 134.5),
    "kokoro-vi-minh": ("vivos", 29, 124.0),
    "qwen-narrator": ("vivos", 57, 106.7),
}

# Calibrated reference measurements (empirically measured from Edge Neural voices at 24kHz mono)
LTAS_BANDS_HZ = [125, 250, 500, 1000, 2000, 3200, 4800, 6500]
BACKBONE_BASELINES = {
    "vi-VN-NamMinhNeural": {
        "gender": "Nam",
        "f0_hz": 160.0,
        "ltas": [25.24, 20.86, 12.78, 3.80, -5.66, -11.21, -20.74, -25.08],
    },
    "vi-VN-HoaiMyNeural": {
        "gender": "Nữ",
        "f0_hz": 237.6,
        "ltas": [8.60, 28.53, 18.59, 4.03, -6.22, -11.46, -17.88, -24.20],
    },
    "en-US-AndrewNeural": {
        "gender": "Nam",
        "f0_hz": 141.6,
        "ltas": [28.61, 23.36, 24.14, 7.12, -15.74, -12.96, -22.38, -32.15],
    },
    "en-US-AvaMultilingualNeural": {
        "gender": "Nữ",
        "f0_hz": 205.0,
        "ltas": [10.0, 26.0, 19.0, 5.0, -6.0, -11.0, -18.0, -25.0],
    },
}

# Distinct curated presets (guaranteed different voices, registers & mastering EQ)
PRESET_VOICES: Dict[str, Dict[str, Any]] = {
    "kokoro-vi-huyen": {
        "name": "Huyền Trang",
        "gender": "Nữ",
        "language": "vi-VN",
        "base_voice_vi": "vi-VN-HoaiMyNeural",
        "base_voice_en": "en-US-JennyNeural",
        "pitch_scale": 1.05,
        "rate_scale": 1.02,
        "eq_chain": "highpass=f=90,treble=g=2.5:f=3200",
        "omni_instruct": "female, young adult, high pitch",
        "engine": "Topdoo Neural Core (HoaiMy Soprano)",
    },
    "kokoro-vi-minh": {
        "name": "Minh Quân",
        "gender": "Nam",
        "language": "vi-VN",
        "base_voice_vi": "vi-VN-NamMinhNeural",
        "base_voice_en": "en-US-AndrewNeural",
        "pitch_scale": 0.83,
        "rate_scale": 0.98,
        "eq_chain": "highpass=f=60,bass=g=3.5:f=135,equalizer=f=2400:t=q:w=1.2:g=2.0",
        "omni_instruct": "male, middle-aged, low pitch",
        "engine": "Topdoo Neural Core (NamMinh Baritone)",
    },
    "qwen-narrator": {
        "name": "Hoàng Nam",
        "gender": "Nam",
        "language": "vi-VN",
        "base_voice_vi": "vi-VN-NamMinhNeural",
        "base_voice_en": "en-US-ChristopherNeural",
        "pitch_scale": 0.71,
        "rate_scale": 0.89,
        "eq_chain": "highpass=f=50,bass=g=6.0:f=100,equalizer=f=340:t=q:w=1.0:g=-2.0,treble=g=-2.5:f=4000",
        "omni_instruct": "male, middle-aged, very low pitch",
        "engine": "Topdoo Studio Master (Deep Cinema)",
    },
    "chatter-podcaster": {
        "name": "Thu Hà",
        "gender": "Nữ",
        "language": "vi-VN",
        "base_voice_vi": "vi-VN-HoaiMyNeural",
        "base_voice_en": "en-US-AriaNeural",
        "pitch_scale": 0.87,
        "rate_scale": 0.95,
        "eq_chain": "highpass=f=75,equalizer=f=190:t=q:w=1.0:g=4.0,treble=g=-2.5:f=4800",
        "omni_instruct": "female, young adult, moderate pitch",
        "engine": "Topdoo Natural Dialogue (Mezzo Warm)",
    },
    "topdoo-vi-giabao": {
        "name": "Gia Bảo",
        "gender": "Nam",
        "language": "vi-VN",
        "base_voice_vi": "vi-VN-NamMinhNeural",
        "base_voice_en": "en-US-BrianNeural",
        "pitch_scale": 0.94,
        "rate_scale": 1.06,
        "eq_chain": "highpass=f=70,bass=g=2.0:f=150,equalizer=f=2200:t=q:w=1.2:g=1.8",
        "omni_instruct": "male, young adult, moderate pitch",
        "engine": "Topdoo Neural Core (Youthful Tenor)",
    },
    "kokoro-en-sarah": {
        "name": "Sarah Jenkins",
        "gender": "Nữ",
        "language": "en-US",
        "base_voice_vi": "en-US-AvaMultilingualNeural",
        "base_voice_en": "en-US-JennyNeural",
        "pitch_scale": 1.00,
        "rate_scale": 1.00,
        "eq_chain": "highpass=f=80,equalizer=f=2800:t=q:w=1.2:g=1.5",
        "omni_instruct": "female, young adult, moderate pitch, american accent",
        "engine": "Topdoo Neural Core (US Native)",
    },
}

VI_DIACRITIC_RE = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
    re.IGNORECASE,
)


class SynthesizeRequest(BaseModel):
    text: str
    profileId: str = "kokoro-vi-huyen"
    speed: float = 1.0
    pitch: float = 1.0
    gender: Optional[str] = None
    acousticProfile: Optional[Dict[str, Any]] = None
    useOmniVoice: Optional[bool] = None
    steps: int = 12


app = FastAPI(title="Topdoo Neural Voice & Cloner Engine", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def load_saved_profiles() -> Dict[str, Dict[str, Any]]:
    if not PROFILES_FILE.exists():
        return {}
    try:
        data = json.loads(PROFILES_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception as exc:
        logger.warning("Failed reading profiles.json: %s", exc)
        return {}


def save_profiles(profiles: Dict[str, Dict[str, Any]]) -> None:
    PROFILES_FILE.write_text(json.dumps(profiles, ensure_ascii=False, indent=2), encoding="utf-8")


def has_vietnamese_text(text: str) -> bool:
    return bool(VI_DIACRITIC_RE.search(text or ""))


def sanitize_text_for_tts(text: str) -> str:
    # Strip markdown symbols so TTS reads naturally without spelling out asterisks or backticks
    cleaned = re.sub(r"[`*_#>~|]", " ", text or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:4000] or "Xin chào từ Topdoo Voice Studio."


def run_ffmpeg(args: List[str]) -> None:
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="ignore")
        raise RuntimeError(f"ffmpeg failed: {err}")


def analyze_voice_sample(raw_audio_path: Path, clean_wav_path: Path, requested_gender: str) -> Dict[str, Any]:
    """
    Normalizes uploaded/recorded speech and extracts speaker acoustic DNA:
    - Median fundamental frequency (F0 Hz) on voiced segments
    - Detected gender (if auto) and matched neural backbone
    - 8-band LTAS spectral envelope difference EQ gains
    """
    # Convert any audio container to trimmed 24kHz mono 16-bit PCM WAV
    run_ffmpeg([
        "-i", str(raw_audio_path),
        "-ac", "1",
        "-ar", "24000",
        "-af",
        "highpass=f=65,silenceremove=start_periods=1:start_threshold=-42dB:stop_periods=-1:stop_threshold=-42dB:stop_duration=0.25,loudnorm=I=-16:TP=-1.5:LRA=11",
        "-c:a", "pcm_s16le",
        str(clean_wav_path),
    ])

    import wave
    with wave.open(str(clean_wav_path), "rb") as wf:
        sr = wf.getframerate()
        nframes = wf.getnframes()
        raw_bytes = wf.readframes(nframes)

    if nframes < int(sr * 0.6):
        raise ValueError("Mẫu âm thanh quá ngắn hoặc chủ yếu là khoảng lặng. Vui lòng nói rõ ràng tối thiểu 2-3 giây.")

    samples = np.frombuffer(raw_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    duration_sec = round(len(samples) / sr, 2)

    win = int(0.040 * sr)
    hop = int(0.015 * sr)
    min_lag = int(sr / 360)
    max_lag = int(sr / 65)
    freqs = np.fft.rfftfreq(win, 1.0 / sr)
    hann = np.hanning(win)

    f0_list: List[float] = []
    spec_accum = np.zeros(len(LTAS_BANDS_HZ), dtype=np.float64)
    n_voiced = 0

    for start in range(0, max(0, len(samples) - win), hop):
        seg = samples[start : start + win]
        rms = float(np.sqrt(np.mean(seg * seg)))
        if rms < 0.015:
            continue

        seg_w = (seg - np.mean(seg)) * hann
        ac = np.correlate(seg_w, seg_w, mode="full")[win - 1 :]
        if ac[0] <= 1e-8:
            continue
        ac_norm = ac / ac[0]
        search_slice = ac_norm[min_lag:max_lag]
        if search_slice.size == 0:
            continue
        rel_idx = int(np.argmax(search_slice))
        lag = min_lag + rel_idx

        if ac_norm[lag] > 0.38:
            f0 = sr / lag
            f0_list.append(f0)
            mag = np.abs(np.fft.rfft(seg_w)) + 1e-9
            db = 20.0 * np.log10(mag)
            for idx, fc in enumerate(LTAS_BANDS_HZ):
                mask = (freqs >= fc * 0.72) & (freqs <= fc * 1.38)
                spec_accum[idx] += float(np.mean(db[mask])) if np.any(mask) else -60.0
            n_voiced += 1

    if len(f0_list) < 5:
        raise ValueError("Không phát hiện rõ giọng nói trong file/bản ghi âm. Vui lòng ghi âm ở nơi yên tĩnh và nói rõ tiếng.")

    f0_arr = np.array(f0_list, dtype=np.float32)
    f0_median = float(np.median(f0_arr))
    ltas_user = (spec_accum / max(1, n_voiced))
    ltas_user = ltas_user - float(np.mean(ltas_user))

    # Determine effective speaker gender (threshold calibrated at 178 Hz between NamMinh 160Hz and HoaiMy 237.6Hz)
    auto_gender = "Nam" if f0_median < 178.0 else "Nữ"
    eff_gender = auto_gender if requested_gender in ("", "auto", "Tự động") else requested_gender

    backbone_vi = "vi-VN-NamMinhNeural" if eff_gender == "Nam" else "vi-VN-HoaiMyNeural"
    backbone_en = "en-US-AndrewNeural" if eff_gender == "Nam" else "en-US-AvaMultilingualNeural"
    baseline = BACKBONE_BASELINES[backbone_vi]

    # Pitch ratio clamped to natural studio range to preserve naturalness without artifacts
    pitch_scale = float(np.clip(f0_median / baseline["f0_hz"], 0.68, 1.38))

    # Spectral envelope difference EQ curve (clamped +/- 7.5 dB for clean vocal character transfer)
    ref_ltas = np.array(baseline["ltas"], dtype=np.float64)
    eq_diff = np.clip((ltas_user - ref_ltas) * 0.65, -7.5, 7.5)
    eq_gains = [round(float(g), 2) for g in eq_diff]

    # Human-readable register tag
    if eff_gender == "Nam":
        if f0_median < 120:
            tone_label = f"Nhân bản Nam trầm ({round(f0_median)}Hz)"
        elif f0_median < 150:
            tone_label = f"Nhân bản Nam trung ({round(f0_median)}Hz)"
        else:
            tone_label = f"Nhân bản Nam sáng ({round(f0_median)}Hz)"
    else:
        if f0_median < 205:
            tone_label = f"Nhân bản Nữ trung ấm ({round(f0_median)}Hz)"
        else:
            tone_label = f"Nhân bản Nữ cao ({round(f0_median)}Hz)"

    return {
        "detectedGender": auto_gender,
        "gender": eff_gender,
        "f0Hz": round(f0_median, 1),
        "pitchMultiplier": round(pitch_scale, 3),
        "rateMultiplier": 1.0,
        "eqGains": eq_gains,
        "baseVoiceVi": backbone_vi,
        "baseVoiceEn": backbone_en,
        "tone": tone_label,
        "durationSec": duration_sec,
        "voicedFrames": len(f0_list),
    }


def build_eq_filter(eq_gains: Optional[List[float]]) -> str:
    if not eq_gains or len(eq_gains) != len(LTAS_BANDS_HZ):
        return ""
    parts = ["highpass=f=60"]
    for fc, gain in zip(LTAS_BANDS_HZ, eq_gains):
        if abs(gain) >= 0.4:
            parts.append(f"equalizer=f={fc}:t=q:w=1.2:g={gain:.2f}")
    return ",".join(parts)


def get_piper_model(key: str) -> Optional[Any]:
    if key in _PIPER_MODELS:
        return _PIPER_MODELS[key]
    if PiperVoice is None:
        return None
    filename = "vi_VN-vivos-x_low.onnx" if key == "vivos" else "vi_VN-vais1000-medium.onnx"
    onnx_path = MODELS_DIR / filename
    if not onnx_path.exists():
        return None
    try:
        model = PiperVoice.load(str(onnx_path))
        _PIPER_MODELS[key] = model
        logger.info("Loaded offline Piper model %s from %s", key, onnx_path)
        return model
    except Exception as exc:
        logger.warning("Failed to load Piper model %s: %s", key, exc)
        return None


@app.on_event("startup")
async def warmup_local_models() -> None:
    get_piper_model("vivos")
    get_piper_model("vais1000")


def normalize_vi_for_piper(text: str) -> str:
    # Keep punctuation clean (missing punctuation ids in vivos/vais1000 can emit warnings) & adapt brand words
    replacements = [
        (r"\bTopdoo\b", "Tốp đu"),
        (r"\bVoicebox\b", "Voi bóc"),
        (r"\bStudio\b", "Xtiu đi ô"),
        (r"\bAI\b", "Ây Ai"),
        (r"\bSecOps\b", "Xéc Óp"),
    ]
    out = text
    for pat, rep in replacements:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    out = re.sub(r"[()\"'\[\]{}]", " ", out)
    out = out.replace("!", ".").replace(";", ",")
    out = re.sub(r"\s+", " ", out).strip()
    return out


def pick_vivos_speaker_for_clone(eff_gender: str, target_f0: Optional[float]) -> Tuple[int, float]:
    candidates = [s for s in VIVOS_SPEAKER_BANK if s[1] == eff_gender] or VIVOS_SPEAKER_BANK
    if target_f0:
        best = min(candidates, key=lambda s: abs(s[2] - target_f0))
        return best[0], best[2]
    return candidates[1][0] if len(candidates) > 1 else candidates[0][0], candidates[0][2]


def generate_piper_backup(
    text: str,
    out_wav: Path,
    profile_id: str,
    eff_gender: str,
    target_f0: Optional[float] = None,
    rate_scale: float = 1.0,
) -> Tuple[bool, str, float]:
    """
    Generates natural local neural Vietnamese speech using genuine Male/Female speakers
    (vivos multi-speaker for Male & Mezzo Female, vais1000 for Soprano Female).
    Returns (success, model_tag, pitch_adjustment_multiplier).
    """
    model_key = "vivos"
    speaker_id: Optional[int] = None
    ref_f0 = 124.0

    if profile_id in PRESET_VIVOS_MAP:
        model_key, speaker_id, ref_f0 = PRESET_VIVOS_MAP[profile_id]
        pitch_adj = 1.0
    elif target_f0:
        speaker_id, ref_f0 = pick_vivos_speaker_for_clone(eff_gender, target_f0)
        pitch_adj = float(np.clip(target_f0 / ref_f0, 0.78, 1.25))
    elif eff_gender == "Nam":
        speaker_id, ref_f0 = 29, 124.0
        pitch_adj = 1.0
    else:
        model_key, speaker_id, ref_f0 = "vais1000", None, 225.0
        pitch_adj = 1.0

    voice = get_piper_model(model_key)
    if voice is None:
        # Fallback between the two local models if one isn't on disk
        alt_key = "vais1000" if model_key == "vivos" else "vivos"
        voice = get_piper_model(alt_key)
        if voice is None:
            return False, "none", 1.0
        model_key = alt_key
        speaker_id = None

    clean_txt = normalize_vi_for_piper(text)
    length_scale = float(np.clip(1.0 / max(0.5, rate_scale), 0.65, 1.45))

    try:
        syn_cfg = (
            SynthesisConfig(speaker_id=speaker_id, length_scale=length_scale)
            if SynthesisConfig is not None
            else None
        )
        with wave.open(str(out_wav), "wb") as wf:
            if syn_cfg is not None:
                voice.synthesize_wav(clean_txt, wf, syn_config=syn_cfg)
            else:
                voice.synthesize_wav(clean_txt, wf)
        ok = out_wav.exists() and out_wav.stat().st_size > 200
        tag = f"piper-{model_key}" + (f"-spk{speaker_id}" if speaker_id is not None else "")
        return ok, tag, pitch_adj
    except Exception as exc:
        logger.warning("Piper backup synthesis error: %s", exc)
        return False, "error", 1.0


async def generate_edge_tts_audio(text: str, voice_name: str, rate_percent: int, out_path: Path) -> None:
    rate_str = f"{rate_percent:+d}%"
    communicate = edge_tts.Communicate(text=text, voice=voice_name, rate=rate_str)
    await asyncio.wait_for(communicate.save(str(out_path)), timeout=4.0)
    if not (out_path.exists() and out_path.stat().st_size > 200):
        raise RuntimeError("Empty audio received from Edge Neural TTS")


def omnivoice_is_ready() -> bool:
    """Return True when OmniVoice C++ binaries and GGUF weights are present on disk."""
    return (
        OMNIVOICE_TTS_BIN.exists()
        and OMNIVOICE_CODEC_BIN.exists()
        and OMNIVOICE_BASE_MODEL.exists()
        and OMNIVOICE_CODEC_MODEL.exists()
    )


def encode_rvq_for_wav(wav_path: Path, timeout: int = 45) -> bool:
    """Pre-encode a 24kHz mono WAV sample into discrete RVQ codes for zero-shot OmniVoice cloning."""
    if not (OMNIVOICE_CODEC_BIN.exists() and OMNIVOICE_CODEC_MODEL.exists() and wav_path.exists()):
        return False
    rvq_path = wav_path.with_suffix(".rvq")
    cmd = [
        str(OMNIVOICE_CODEC_BIN),
        "--model",
        str(OMNIVOICE_CODEC_MODEL),
        "-i",
        str(wav_path),
    ]
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
        if proc.returncode != 0:
            logger.warning(
                "omnivoice-codec failed (%s): %s",
                proc.returncode,
                proc.stderr.decode("utf-8", errors="ignore")[-400:],
            )
            return False
        return rvq_path.exists() and rvq_path.stat().st_size > 16
    except Exception as exc:
        logger.warning("omnivoice-codec error: %s", exc)
        return False


def _prune_old_jobs() -> None:
    """Evict completed/errored jobs older than 10 minutes to bound memory."""
    if len(_SYNTH_JOBS) <= 30:
        return
    cutoff = time.time() - 600.0
    stale_ids = [
        jid
        for jid, job in _SYNTH_JOBS.items()
        if job.get("created_at", 0.0) < cutoff and job.get("status") in {"done", "error", "cancelled"}
    ]
    for jid in stale_ids:
        _SYNTH_JOBS.pop(jid, None)


def _update_job_progress_from_stderr(
    job: Dict[str, Any], line: str, chunk_idx: int, total_chunks: int
) -> Tuple[int, int]:
    """Parse omnivoice-tts stderr log lines and update MaskGIT step progress."""
    chunk_match = _OMNIVOICE_CHUNK_RE.search(line)
    if chunk_match:
        chunk_idx = max(1, int(chunk_match.group(1)))
        total_chunks = max(chunk_idx, int(chunk_match.group(2)))
        job["detail"] = f"Đang xử lý đoạn {chunk_idx}/{total_chunks}..."

    step_match = _OMNIVOICE_STEP_RE.search(line)
    if step_match:
        step = int(step_match.group(1))
        total_steps = max(1, int(step_match.group(2)))
        base_frac = (chunk_idx - 1) / max(1, total_chunks)
        step_frac = (step / total_steps) / max(1, total_chunks)
        pct = int(round(10 + 80 * min(1.0, base_frac + step_frac)))
        job["step"] = step
        job["total_steps"] = total_steps
        job["progress"] = max(job.get("progress", 10), min(90, pct))
        chunk_prefix = f"Đoạn {chunk_idx}/{total_chunks} • " if total_chunks > 1 else ""
        job["detail"] = f"OmniVoice Neural đang giải mã ({chunk_prefix}bước {step}/{total_steps})..."

    if "[TTS] Decode:" in line:
        job["progress"] = max(job.get("progress", 90), 92)
        job["detail"] = "Đang tái tạo sóng âm 24kHz chuẩn phòng thu..."
    return chunk_idx, total_chunks


async def _run_omnivoice_job(job_id: str, req: SynthesizeRequest) -> None:
    """Execute OmniVoice C++ synthesis sequentially behind _OMNIVOICE_LOCK and populate MP3 bytes."""
    job = _SYNTH_JOBS.get(job_id)
    if not job:
        return

    req_start = time.time()
    try:
        async with _OMNIVOICE_LOCK:
            if job.get("cancelled"):
                job["status"] = "cancelled"
                return

            if not omnivoice_is_ready():
                raise RuntimeError("OmniVoice GGUF engine chưa sẵn sàng trên máy chủ.")

            text = sanitize_text_for_tts(req.text)
            is_vi = has_vietnamese_text(text)
            preset = PRESET_VOICES.get(req.profileId)
            saved_profiles = load_saved_profiles()
            cloned = saved_profiles.get(req.profileId) or (
                req.acousticProfile if req.profileId.startswith("cloned-") else None
            )

            job["status"] = "running"
            job["progress"] = 5
            job["detail"] = "Đang nạp trọng số OmniVoice GGUF..."

            steps = int(np.clip(req.steps, 8, 32))
            lang_label = "Vietnamese" if is_vi else (
                "English" if (preset and preset.get("language") == "en-US") else "Vietnamese"
            )
            if not is_vi and not preset:
                lang_label = "English"

            cmd = [
                str(OMNIVOICE_TTS_BIN),
                "--model",
                str(OMNIVOICE_BASE_MODEL),
                "--codec",
                str(OMNIVOICE_CODEC_MODEL),
                "--lang",
                lang_label,
                "--steps",
                str(steps),
                "--chunk-duration",
                "15",
                "--chunk-threshold",
                "25",
            ]

            if cloned:
                rvq_path = SAMPLES_DIR / f"{req.profileId}.rvq"
                wav_path = SAMPLES_DIR / f"{req.profileId}.wav"
                txt_path = SAMPLES_DIR / f"{req.profileId}.txt"
                if not rvq_path.exists() and wav_path.exists():
                    job["detail"] = "Đang trích xuất mã RVQ cho giọng nhân bản..."
                    await asyncio.to_thread(encode_rvq_for_wav, wav_path)
                if not txt_path.exists():
                    fallback_ref = (
                        (cloned.get("refText") or "").strip()
                        or "Xin chào, tôi đang thử nghiệm giọng nói trên hệ thống Topdoo Studio."
                    )
                    txt_path.write_text(fallback_ref, encoding="utf-8")

                if rvq_path.exists():
                    cmd.extend(["--ref-rvq", str(rvq_path), "--ref-text", str(txt_path)])
                elif wav_path.exists():
                    cmd.extend(["--ref-wav", str(wav_path), "--ref-text", str(txt_path)])
                else:
                    raise RuntimeError("Không tìm thấy mẫu âm thanh gốc (.wav/.rvq) của giọng nhân bản.")

                voice_used = f"omnivoice-clone-{req.profileId}"
                engine_label = "Topdoo OmniVoice Neural Cloner"
            elif preset:
                instruct = preset.get("omni_instruct") or (
                    "male, middle-aged, moderate pitch"
                    if preset.get("gender") == "Nam"
                    else "female, young adult, moderate pitch"
                )
                cmd.extend(["--instruct", instruct])
                voice_used = f"omnivoice-instruct-{req.profileId}"
                engine_label = f"OmniVoice Neural HD ({preset['name']})"
            else:
                fallback_instruct = (
                    "male, middle-aged, moderate pitch"
                    if (req.gender or "Nữ") == "Nam"
                    else "female, young adult, moderate pitch"
                )
                cmd.extend(["--instruct", fallback_instruct])
                voice_used = f"omnivoice-{req.profileId}"
                engine_label = "Topdoo OmniVoice Neural HD"

            with tempfile.TemporaryDirectory(prefix="topdoo_omni_") as tmp_dir:
                out_wav = Path(tmp_dir) / "omni.wav"
                out_mp3 = Path(tmp_dir) / "omni.mp3"
                cmd.extend(["-o", str(out_wav)])

                proc = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                job["proc"] = proc

                if proc.stdin:
                    proc.stdin.write(text.encode("utf-8"))
                    await proc.stdin.drain()
                    proc.stdin.close()

                chunk_idx = 1
                total_chunks = 1
                tail_logs: List[str] = []

                while proc.stderr:
                    if job.get("cancelled"):
                        proc.terminate()
                        await proc.wait()
                        job["status"] = "cancelled"
                        return
                    try:
                        raw_line = await asyncio.wait_for(proc.stderr.readline(), timeout=1.0)
                    except asyncio.TimeoutError:
                        if proc.returncode is not None:
                            break
                        continue
                    if not raw_line:
                        break
                    line = raw_line.decode("utf-8", errors="ignore").strip()
                    if line:
                        tail_logs.append(line)
                        if len(tail_logs) > 25:
                            tail_logs.pop(0)
                        chunk_idx, total_chunks = _update_job_progress_from_stderr(
                            job, line, chunk_idx, total_chunks
                        )

                rc = await proc.wait()
                job["proc"] = None
                if job.get("cancelled"):
                    job["status"] = "cancelled"
                    return
                if rc != 0 or not (out_wav.exists() and out_wav.stat().st_size > 200):
                    err_tail = " | ".join(tail_logs[-5:]) or f"exit code {rc}"
                    raise RuntimeError(f"OmniVoice lỗi thực thi: {err_tail}")

                job["progress"] = 95
                job["detail"] = "Đang chuẩn hóa âm lượng và xuất MP3..."

                filters: List[str] = ["highpass=f=55"]
                user_speed = float(np.clip(req.speed, 0.5, 2.0))
                user_pitch = float(np.clip(req.pitch, 0.5, 1.5))
                if abs(user_speed - 1.0) > 0.02:
                    filters.append(f"atempo={user_speed:.3f}")
                if abs(user_pitch - 1.0) > 0.02:
                    filters.append(f"rubberband=pitch={user_pitch:.3f}:tempo=1.000:formant=preserved:pitchq=quality")
                filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")

                await asyncio.to_thread(
                    run_ffmpeg, ["-i", str(out_wav), "-af", ",".join(filters), "-b:a", "128k", str(out_mp3)]
                )
                audio_bytes = out_mp3.read_bytes()

                job["audio_bytes"] = audio_bytes
                job["voice_used"] = voice_used
                job["engine"] = engine_label
                job["pitch_applied"] = f"{user_pitch:.3f}"
                job["elapsed_ms"] = int((time.time() - req_start) * 1000)
                job["progress"] = 100
                job["detail"] = "Hoàn tất!"
                job["status"] = "done"
                logger.info(
                    "OmniVoice job=%s profile=%s voice=%s steps=%d bytes=%d ms=%d",
                    job_id, req.profileId, voice_used, steps, len(audio_bytes), job["elapsed_ms"],
                )
    except Exception as exc:
        logger.exception("OmniVoice job=%s failed", job_id)
        job["proc"] = None
        if job.get("cancelled"):
            job["status"] = "cancelled"
        else:
            job["status"] = "error"
            job["error"] = str(exc)
            job["detail"] = str(exc)
    finally:
        _prune_old_jobs()


@app.get("/health")
async def health() -> Dict[str, Any]:
    profiles = load_saved_profiles()
    return {
        "status": "healthy",
        "engine": "Topdoo Neural Voice Engine + OmniVoice Zero-Shot Cloner",
        "version": "2.1.0",
        "omnivoice_ready": omnivoice_is_ready(),
        "presets_count": len(PRESET_VOICES),
        "cloned_profiles_count": len(profiles),
        "profiles_count": len(PRESET_VOICES) + len(profiles),
    }


@app.get("/profiles")
async def list_profiles() -> Dict[str, Any]:
    return {"presets": list(PRESET_VOICES.keys()), "cloned": list(load_saved_profiles().values())}


@app.delete("/profiles/{profile_id}")
async def delete_profile(profile_id: str) -> Dict[str, Any]:
    profiles = load_saved_profiles()
    removed = profiles.pop(profile_id, None)
    if removed:
        save_profiles(profiles)
    for ext in (".wav", ".rvq", ".txt"):
        p = SAMPLES_DIR / f"{profile_id}{ext}"
        if p.exists():
            p.unlink(missing_ok=True)
    return {"success": True, "deleted": bool(removed)}


@app.post("/clone")
async def clone_voice(
    audio: UploadFile = File(...),
    name: str = Form(...),
    gender: str = Form("auto"),
    description: str = Form(""),
    refText: str = Form(""),
) -> JSONResponse:
    raw_bytes = await audio.read()
    if not raw_bytes or len(raw_bytes) < 1000:
        raise HTTPException(
            status_code=400,
            detail="File âm thanh rỗng hoặc quá nhỏ. Vui lòng ghi âm hoặc chọn file dài ít nhất 3 giây.",
        )

    profile_id = f"cloned-{int(time.time() * 1000)}-{uuid.uuid4().hex[:6]}"
    suffix = Path(audio.filename or "recording.webm").suffix or ".webm"

    with tempfile.TemporaryDirectory(prefix="topdoo_clone_") as tmp_dir:
        tmp_raw = Path(tmp_dir) / f"input{suffix}"
        tmp_raw.write_bytes(raw_bytes)
        clean_wav = SAMPLES_DIR / f"{profile_id}.wav"

        try:
            dna = analyze_voice_sample(tmp_raw, clean_wav, gender)
        except ValueError as ve:
            clean_wav.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail=str(ve))
        except Exception as exc:
            clean_wav.unlink(missing_ok=True)
            logger.exception("Voice analysis error")
            raise HTTPException(status_code=400, detail=f"Không thể giải mã file âm thanh ({exc}). Hãy thử file MP3, WAV hoặc ghi âm lại.")

    clean_name = (name or "Giọng nhân bản").strip()
    clean_ref_text = (refText or "").strip() or (
        "Xin chào, tôi đang thử nghiệm nhân bản giọng nói trên hệ thống Topdoo Voice Studio."
    )
    ref_txt_path = SAMPLES_DIR / f"{profile_id}.txt"
    ref_txt_path.write_text(clean_ref_text, encoding="utf-8")

    has_omnivoice = False
    if omnivoice_is_ready():
        has_omnivoice = await asyncio.to_thread(encode_rvq_for_wav, clean_wav)

    tags = ["Custom Cloned", f"{round(dna['f0Hz'])}Hz DNA"]
    if has_omnivoice:
        tags.insert(0, "OmniVoice Zero-Shot")

    profile_obj = {
        "id": profile_id,
        "name": clean_name,
        "gender": dna["gender"],
        "detectedGender": dna["detectedGender"],
        "language": "vi-VN",
        "description": (description or "").strip() or f"Giọng nhân bản từ mẫu âm thanh ({dna['durationSec']}s • {dna['f0Hz']}Hz)",
        "engine": "Topdoo OmniVoice Neural Cloner" if has_omnivoice else "Topdoo Zero-Shot Voice Cloner",
        "tags": tags,
        "sampleRate": "24kHz" if has_omnivoice else "44.1kHz",
        "isCloned": True,
        "hasOmniVoice": has_omnivoice,
        "refText": clean_ref_text,
        "tone": dna["tone"],
        "f0Hz": dna["f0Hz"],
        "pitchMultiplier": dna["pitchMultiplier"],
        "rateMultiplier": dna["rateMultiplier"],
        "eqGains": dna["eqGains"],
        "baseVoiceVi": dna["baseVoiceVi"],
        "baseVoiceEn": dna["baseVoiceEn"],
        "durationSec": dna["durationSec"],
        "sampleText": f"Xin chào, đây là giọng nói nhân bản của {clean_name} trên hệ thống Topdoo Voice Studio.",
        "avatar": (
            "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?auto=format&fit=crop&w=120&q=80"
            if dna["gender"] == "Nam"
            else "https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=120&q=80"
        ),
    }

    profiles = load_saved_profiles()
    profiles[profile_id] = profile_obj
    save_profiles(profiles)

    logger.info(
        "Cloned profile %s (%s): gender=%s f0=%.1fHz omnivoice=%s duration=%.2fs",
        profile_id, clean_name, dna["gender"], dna["f0Hz"], has_omnivoice, dna["durationSec"]
    )
    return JSONResponse({"success": True, "profile": profile_obj})


@app.post("/synthesize")
async def synthesize_speech(req: SynthesizeRequest) -> Response:
    req_start = time.time()
    text = sanitize_text_for_tts(req.text)
    is_vi = has_vietnamese_text(text)

    preset = PRESET_VOICES.get(req.profileId)
    saved_profiles = load_saved_profiles()
    cloned = saved_profiles.get(req.profileId) or (req.acousticProfile if req.profileId.startswith("cloned-") else None)

    if preset:
        eff_gender = preset["gender"]
        # Keep Vietnamese characters on Vietnamese neural voices unless preset itself is en-US
        if preset["language"] == "en-US":
            voice_name = preset["base_voice_vi"] if is_vi else preset["base_voice_en"]
        else:
            voice_name = preset["base_voice_vi"]
        pitch_scale = float(preset["pitch_scale"]) * float(np.clip(req.pitch, 0.5, 1.5))
        rate_scale = float(preset["rate_scale"]) * float(np.clip(req.speed, 0.5, 2.0))
        eq_chain = preset["eq_chain"]
        engine_label = preset["engine"]
    elif cloned:
        eff_gender = cloned.get("gender") or req.gender or "Nữ"
        voice_name = cloned.get("baseVoiceVi") or ("vi-VN-NamMinhNeural" if eff_gender == "Nam" else "vi-VN-HoaiMyNeural")
        base_pitch = float(cloned.get("pitchMultiplier") or (0.86 if eff_gender == "Nam" else 1.0))
        pitch_scale = float(np.clip(base_pitch * float(np.clip(req.pitch, 0.5, 1.5)), 0.55, 1.65))
        rate_scale = float(cloned.get("rateMultiplier") or 1.0) * float(np.clip(req.speed, 0.5, 2.0))
        eq_chain = build_eq_filter(cloned.get("eqGains"))
        engine_label = cloned.get("engine") or "Topdoo Zero-Shot Voice Cloner"
    else:
        eff_gender = req.gender or "Nữ"
        if eff_gender == "Nam":
            voice_name = "vi-VN-NamMinhNeural"
            pitch_scale = 0.86 * float(np.clip(req.pitch, 0.5, 1.5))
        else:
            voice_name = "vi-VN-HoaiMyNeural"
            pitch_scale = 1.02 * float(np.clip(req.pitch, 0.5, 1.5))
        rate_scale = float(np.clip(req.speed, 0.5, 2.0))
        eq_chain = "highpass=f=70"
        engine_label = "Topdoo Neural Core"

    edge_rate_pct = int(round((np.clip(rate_scale, 0.60, 1.80) - 1.0) * 100))

    with tempfile.TemporaryDirectory(prefix="topdoo_tts_") as tmp_dir:
        raw_audio = Path(tmp_dir) / "raw.mp3"
        final_mp3 = Path(tmp_dir) / "final.mp3"
        used_piper_fallback = False
        piper_tag = ""

        try:
            global _EDGE_VI_COOLDOWN_UNTIL
            if voice_name.startswith("vi-VN-") and time.time() < _EDGE_VI_COOLDOWN_UNTIL:
                raise RuntimeError("Edge VI cooldown active, routing directly to local neural engine")
            await generate_edge_tts_audio(text, voice_name, edge_rate_pct, raw_audio)
        except Exception as exc:
            if voice_name.startswith("vi-VN-") and "cooldown" not in str(exc):
                _EDGE_VI_COOLDOWN_UNTIL = time.time() + 120.0
                logger.info("Activated 120s local-first neural routing for vi-VN after Edge timeout/error")
            backup_wav = Path(tmp_dir) / "piper.wav"
            target_f0 = float(cloned.get("f0Hz")) if (cloned and cloned.get("f0Hz")) else None
            ok, piper_tag, piper_pitch_adj = generate_piper_backup(
                text=text,
                out_wav=backup_wav,
                profile_id=req.profileId,
                eff_gender=eff_gender,
                target_f0=target_f0,
                rate_scale=rate_scale,
            )
            if ok:
                raw_audio = backup_wav
                used_piper_fallback = True
                # Preserve native speaker gender timbre; only apply user pitch slider + clone adjustment
                user_pitch_slider = float(np.clip(req.pitch, 0.5, 1.5))
                pitch_scale = float(np.clip(piper_pitch_adj * user_pitch_slider, 0.68, 1.40))
                engine_label = f"{engine_label} (Local Neural)"
                logger.info("Used local %s for profile=%s gender=%s pitch_scale=%.3f", piper_tag, req.profileId, eff_gender, pitch_scale)
            else:
                logger.exception("Synthesis failed with no backup")
                raise HTTPException(status_code=502, detail=str(exc))

        filters: List[str] = []
        if used_piper_fallback and "vivos" in piper_tag:
            filters.append("aresample=24000,highpass=f=70,lowpass=f=7000,afftdn=nf=-22")
        if abs(pitch_scale - 1.0) > 0.015:
            clamped_p = float(np.clip(pitch_scale, 0.55, 1.65))
            filters.append(f"rubberband=pitch={clamped_p:.3f}:tempo=1.000:formant=preserved:pitchq=quality")
        if eq_chain:
            filters.append(eq_chain)
        filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")

        af_arg = ",".join(filters)
        try:
            run_ffmpeg(["-i", str(raw_audio), "-af", af_arg, "-b:a", "128k", str(final_mp3)])
            audio_bytes = final_mp3.read_bytes()
        except Exception as exc:
            logger.warning("ffmpeg post-processing failed: %s", exc)
            if raw_audio.suffix == ".wav":
                run_ffmpeg(["-i", str(raw_audio), "-b:a", "128k", str(final_mp3)])
                audio_bytes = final_mp3.read_bytes()
            else:
                audio_bytes = raw_audio.read_bytes()

    elapsed_ms = int((time.time() - req_start) * 1000)
    logger.info(
        "Synthesized profile=%s gender=%s voice=%s pitch=%.3f piper=%s len=%d bytes=%d ms=%d",
        req.profileId, eff_gender, piper_tag or voice_name, pitch_scale, used_piper_fallback, len(text), len(audio_bytes), elapsed_ms
    )

    safe_engine_header = str(engine_label).encode("latin-1", "ignore").decode("latin-1") or "Topdoo Neural Core"
    return Response(
        content=audio_bytes,
        media_type="audio/mpeg",
        headers={
            "X-Topdoo-Voice-Used": piper_tag if used_piper_fallback else voice_name,
            "X-Topdoo-Pitch-Applied": f"{pitch_scale:.3f}",
            "X-Topdoo-Engine": safe_engine_header,
            "Cache-Control": "no-store",
        },
    )


@app.post("/synthesize-async")
async def start_synthesize_async(req: SynthesizeRequest) -> JSONResponse:
    """Enqueue an asynchronous OmniVoice GGUF synthesis job to avoid HTTP proxy timeouts."""
    if not omnivoice_is_ready():
        raise HTTPException(
            status_code=503,
            detail="OmniVoice Neural GGUF chưa được cài đặt hoặc thiếu model trên máy chủ.",
        )
    job_id = uuid.uuid4().hex[:12]
    _SYNTH_JOBS[job_id] = {
        "jobId": job_id,
        "status": "queued",
        "progress": 2,
        "step": 0,
        "total_steps": int(np.clip(req.steps, 8, 32)),
        "detail": "Đang chờ hàng đợi OmniVoice CPU...",
        "error": None,
        "created_at": time.time(),
        "elapsed_ms": 0,
        "voice_used": "",
        "engine": "Topdoo OmniVoice Neural HD",
        "pitch_applied": "1.000",
        "audio_bytes": None,
        "cancelled": False,
        "proc": None,
    }
    asyncio.create_task(_run_omnivoice_job(job_id, req))
    return JSONResponse({"jobId": job_id, "status": "queued", "engine": "Topdoo OmniVoice Neural HD"})


@app.get("/jobs/{job_id}")
async def get_synth_job_status(job_id: str) -> JSONResponse:
    job = _SYNTH_JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Không tìm thấy tiến trình tổng hợp giọng nói.")
    return JSONResponse(
        {
            "jobId": job["jobId"],
            "status": job["status"],
            "progress": job["progress"],
            "step": job["step"],
            "totalSteps": job["total_steps"],
            "detail": job["detail"],
            "error": job["error"],
            "elapsedMs": job["elapsed_ms"] or int((time.time() - job["created_at"]) * 1000),
            "voiceUsed": job["voice_used"],
            "engine": job["engine"],
        }
    )


@app.get("/jobs/{job_id}/audio")
async def get_synth_job_audio(job_id: str) -> Response:
    job = _SYNTH_JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Không tìm thấy tiến trình tổng hợp giọng nói.")
    if job["status"] == "error":
        raise HTTPException(status_code=500, detail=job.get("error") or "OmniVoice synthesis error")
    if job["status"] != "done" or not job.get("audio_bytes"):
        raise HTTPException(status_code=409, detail="Âm thanh chưa tổng hợp xong.")

    safe_engine = str(job.get("engine") or "Topdoo OmniVoice Neural HD").encode("latin-1", "ignore").decode("latin-1")
    return Response(
        content=job["audio_bytes"],
        media_type="audio/mpeg",
        headers={
            "X-Topdoo-Voice-Used": str(job.get("voice_used") or "omnivoice"),
            "X-Topdoo-Pitch-Applied": str(job.get("pitch_applied") or "1.000"),
            "X-Topdoo-Engine": safe_engine,
            "Cache-Control": "no-store",
        },
    )


@app.delete("/jobs/{job_id}")
async def cancel_synth_job(job_id: str) -> JSONResponse:
    job = _SYNTH_JOBS.get(job_id)
    if not job:
        return JSONResponse({"success": True, "cancelled": False})
    job["cancelled"] = True
    proc = job.get("proc")
    if proc and proc.returncode is None:
        try:
            proc.terminate()
        except Exception:
            pass
    job["status"] = "cancelled"
    job["detail"] = "Đã hủy tổng hợp."
    return JSONResponse({"success": True, "cancelled": True})


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", "17495"))
    uvicorn.run(app, host="127.0.0.1", port=port)
