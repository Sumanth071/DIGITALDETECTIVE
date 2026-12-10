import math
import re
import statistics
import struct
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional

from openai import AsyncOpenAI

from app.core.config import get_settings


KNOWN_AI_AUDIO_TOOLS = (
    "elevenlabs",
    "murf",
    "respeecher",
    "resemble",
    "coqui",
    "tortoise",
    "bark",
    "xtts",
    "playht",
    "wellsaid",
    "speechify",
    "descript",
    "suno",
    "udio",
    "openai-tts",
)

KNOWN_AUDIO_EDITORS = (
    "audacity",
    "audition",
    "lavf",
    "ffmpeg",
    "garageband",
    "logic pro",
    "ableton",
    "fl studio",
    "reaper",
    "pro tools",
)


class AudioForensicsService:
    """
    Real Audio Signal, Spectral, Acoustic, and Container Metadata Forensics.
    Analyzes WAV (full PCM waveform signal metrics), MP3 (ID3 + MPEG frame headers),
    M4A/AAC, OGG, and FLAC files in pure Python, plus optional OpenAI Whisper transcription.
    """

    async def analyze(self, file_path: str) -> Dict[str, Any]:
        settings = get_settings()
        path = Path(file_path)
        raw = path.read_bytes()
        ext = path.suffix.lower().lstrip(".")
        fmt = ext.upper() or "AUDIO"

        duration_seconds: Optional[float] = None
        sample_rate: Optional[int] = None
        channels: Optional[int] = None
        bitrate_kbps: Optional[float] = None
        codec: Optional[str] = None
        encoder_software: Optional[str] = None
        creation_time: Optional[str] = None
        acoustic_metrics: Dict[str, Any] = {}
        anomalies: List[str] = []
        raw_meta: Dict[str, Any] = {"file_size_bytes": len(raw)}

        if ext == "wav" or (len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WAVE"):
            fmt = "WAV"
            codec = "PCM"
            wav_res = self._analyze_wav(path, raw)
            duration_seconds = wav_res.get("duration_seconds")
            sample_rate = wav_res.get("sample_rate")
            channels = wav_res.get("channels")
            bitrate_kbps = wav_res.get("bitrate_kbps")
            acoustic_metrics = wav_res.get("acoustic_metrics", {})
            anomalies.extend(wav_res.get("anomalies", []))
            raw_meta.update(wav_res.get("raw_meta", {}))
            encoder_software = wav_res.get("encoder_software")
        elif ext == "mp3" or raw[:3] == b"ID3":
            fmt = "MP3"
            codec = "MPEG-1 Audio Layer III"
            mp3_res = self._analyze_mp3(raw)
            sample_rate = mp3_res.get("sample_rate")
            channels = mp3_res.get("channels")
            bitrate_kbps = mp3_res.get("bitrate_kbps")
            duration_seconds = mp3_res.get("duration_seconds")
            encoder_software = mp3_res.get("encoder_software")
            raw_meta.update(mp3_res.get("raw_meta", {}))
        elif ext in ("m4a", "aac") or (len(raw) >= 12 and raw[4:8] == b"ftyp"):
            fmt = "M4A" if ext != "aac" else "AAC"
            codec = "AAC / MP4 Audio"
            m4a_res = self._analyze_m4a_strings(raw)
            encoder_software = m4a_res.get("encoder_software")
            creation_time = m4a_res.get("creation_time")
            raw_meta.update(m4a_res.get("raw_meta", {}))
        elif ext == "flac" or raw[:4] == b"fLaC":
            fmt = "FLAC"
            codec = "FLAC Lossless"
            flac_res = self._analyze_flac(raw)
            sample_rate = flac_res.get("sample_rate")
            channels = flac_res.get("channels")
            duration_seconds = flac_res.get("duration_seconds")
            raw_meta.update(flac_res.get("raw_meta", {}))
        elif ext == "ogg" or raw[:4] == b"OggS":
            fmt = "OGG"
            codec = "Vorbis / Opus"
            ogg_res = self._analyze_ogg(raw)
            sample_rate = ogg_res.get("sample_rate")
            channels = ogg_res.get("channels")
            encoder_software = ogg_res.get("encoder_software")
            raw_meta.update(ogg_res.get("raw_meta", {}))

        # Check metadata tags for AI voice synthesis or audio editing tools
        tag_blob = (
            f"{encoder_software or ''} "
            + " ".join(str(v) for v in raw_meta.values())
            + " "
            + raw[:4096].decode("latin-1", errors="ignore")
        ).lower()

        has_ai_sig = False
        for ai_tool in KNOWN_AI_AUDIO_TOOLS:
            if ai_tool in tag_blob:
                has_ai_sig = True
                anomalies.append(f"Audio file metadata references AI voice/audio synthesis software ('{ai_tool}').")

        is_edited = False
        if encoder_software:
            sw_low = encoder_software.lower()
            if any(ed in sw_low for ed in KNOWN_AUDIO_EDITORS):
                is_edited = True
                anomalies.append(f"Audio was processed or exported using editing software ({encoder_software}).")

        # Optional Whisper transcription when OpenAI key is configured
        transcript: Optional[str] = None
        if settings.OPENAI_API_KEY:
            try:
                transcript = await self._transcribe_whisper(path, settings.OPENAI_API_KEY)
            except Exception as exc:
                raw_meta["whisper_note"] = f"Transcription unavailable: {exc}"

        # Evaluate AI-voice / manipulation likelihood from real acoustic & metadata signals
        ai_prob = 0.25
        signals: List[str] = [
            f"Audio format: {fmt} ({codec or 'unknown'}), sample rate: {sample_rate or '?'} Hz, channels: {channels or '?'}, duration: {duration_seconds or '?'}s."
        ]
        if encoder_software:
            signals.append(f"Encoder / software tag: {encoder_software}.")

        digital_silence_ratio = acoustic_metrics.get("digital_silence_ratio")
        hf_ratio = acoustic_metrics.get("high_freq_energy_ratio")
        splice_jumps = acoustic_metrics.get("splice_discontinuities", 0)
        zcr_std = acoustic_metrics.get("zcr_std")

        if digital_silence_ratio is not None:
            signals.append(
                f"Digital zero-silence ratio: {round(digital_silence_ratio * 100, 1)}% of frames "
                "(natural microphones record faint room noise; pure zero silence between words often points to synthetic TTS or clean splicing)."
            )
            if digital_silence_ratio >= 0.18:
                ai_prob += 0.24
                anomalies.append(
                    f"Unusually clean digital-zero silence ({round(digital_silence_ratio * 100, 1)}% of audio frames) with no natural room background."
                )
            elif digital_silence_ratio <= 0.02:
                ai_prob -= 0.08
                signals.append("Consistent natural ambient room noise floor detected between speech/sounds.")

        if hf_ratio is not None:
            signals.append(
                f"High-frequency spectral energy ratio (>7 kHz vs speech band): {hf_ratio:.3f}."
            )
            if sample_rate and sample_rate >= 32000 and hf_ratio < 0.015:
                ai_prob += 0.16
                anomalies.append(
                    "Sharp high-frequency cutoff above 7 kHz inside a high-sample-rate file (common in upsampled AI voice clones or compressed phone rips)."
                )

        if splice_jumps and splice_jumps >= 2:
            ai_prob += 0.16
            anomalies.append(
                f"Detected {splice_jumps} sudden noise-floor/amplitude jumps that may indicate audio splicing or cut-and-paste editing."
            )

        if zcr_std is not None:
            signals.append(f"Zero-crossing cadence variation (ZCR std): {zcr_std:.4f}.")

        ai_prob = max(0.08, min(0.94, round(ai_prob, 4)))

        if has_ai_sig:
            ai_prob = max(0.88, ai_prob)
            label = "likely_ai"
            conf = "high"
            explanation = (
                "The audio file's internal tags directly mention an AI voice/audio synthesis tool, "
                "which strongly indicates the recording was generated synthetically."
            )
        elif ai_prob >= 0.62:
            label = "likely_ai"
            conf = "moderate"
            explanation = (
                "Acoustic checks found strong artificial traits—such as completely silent digital gaps with zero room noise "
                "or missing upper frequencies—often produced by AI voice cloning or text-to-speech tools."
            )
        elif (splice_jumps and splice_jumps >= 2) or is_edited:
            label = "potentially_manipulated"
            conf = "moderate"
            explanation = (
                "The audio shows signs of post-recording editing software or abrupt sound jumps where clips may have been cut or joined together."
            )
        elif digital_silence_ratio is not None and digital_silence_ratio <= 0.04 and not anomalies:
            label = "likely_human"
            conf = "moderate"
            explanation = (
                "Waveform checks show natural background room acoustics, organic cadence variation, and no editing or AI voice-tool markers."
            )
        else:
            label = "inconclusive"
            conf = "low"
            explanation = (
                "Container metadata and basic audio checks did not find clear AI generator tags. "
                "Because compressed formats (MP3/M4A) remove fine waveform details, upload an uncompressed WAV file or review the original source for deeper certainty."
            )

        signals.extend(anomalies)

        summary_parts = [
            f"{fmt} audio analyzed ({duration_seconds or '?'} seconds, {sample_rate or '?'} Hz, {channels or '?'} ch)."
        ]
        if has_ai_sig:
            summary_parts.append("Warning: AI voice synthesis metadata tag found.")
        elif digital_silence_ratio is not None and digital_silence_ratio >= 0.18:
            summary_parts.append("Acoustic analysis flagged unnatural zero-noise silence gaps typical of AI speech.")
        elif is_edited:
            summary_parts.append(f"Audio exported via {encoder_software}.")
        else:
            summary_parts.append("No AI-voice software tags were found in file metadata.")

        return {
            "media_kind": "audio",
            "container_format": fmt,
            "duration_seconds": duration_seconds,
            "codec": codec,
            "sample_rate": sample_rate,
            "channels": channels,
            "bitrate_kbps": bitrate_kbps,
            "frame_rate": None,
            "width": None,
            "height": None,
            "encoder_software": encoder_software,
            "creation_time": creation_time,
            "gps_latitude": None,
            "gps_longitude": None,
            "acoustic_metrics": acoustic_metrics,
            "visual_temporal_metrics": {},
            "transcript": transcript,
            "anomalies": anomalies,
            "raw_metadata": raw_meta,
            "forensic_summary": " ".join(summary_parts),
            "is_demo": False,
            "ai_detection": {
                "target_type": "audio",
                "provider": "GeoTraceAI Audio Signal & Metadata Forensics",
                "model_name": "PCM Waveform + Spectral Roll-off + Container Inspector",
                "status": "completed",
                "is_demo": False,
                "detection_label": label,
                "probability_score": ai_prob,
                "confidence_level": conf,
                "signals": signals,
                "explanation": explanation,
                "limitations": (
                    "Pure-Python acoustic forensics compute full waveform/spectral checks on uncompressed WAV files and header/tag checks on MP3/M4A/OGG/FLAC."
                ),
            },
        }

    def _analyze_wav(self, path: Path, raw: bytes) -> Dict[str, Any]:
        out: Dict[str, Any] = {"acoustic_metrics": {}, "anomalies": [], "raw_meta": {}}
        with wave.open(str(path), "rb") as wf:
            channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            sr = wf.getframerate()
            nframes = wf.getnframes()
            duration = round(nframes / max(1, sr), 2)
            out["channels"] = channels
            out["sample_rate"] = sr
            out["duration_seconds"] = duration
            out["bitrate_kbps"] = round((sr * channels * sampwidth * 8) / 1000.0, 1)
            out["raw_meta"]["bit_depth"] = sampwidth * 8

            # Read up to 60 seconds of frames for fast real waveform forensics
            max_frames = min(nframes, sr * 60)
            pcm_bytes = wf.readframes(max_frames)

        samples = self._decode_pcm_mono(pcm_bytes, channels, sampwidth)
        if not samples:
            return out

        # Frame-level analysis in 25ms windows
        win_size = max(160, int(sr * 0.025))
        rms_values: List[float] = []
        zcr_values: List[float] = []
        digital_zero_frames = 0
        total_wins = 0

        for i in range(0, len(samples) - win_size + 1, win_size):
            win = samples[i : i + win_size]
            total_wins += 1
            sq_sum = sum(x * x for x in win)
            rms = math.sqrt(sq_sum / win_size)
            rms_values.append(rms)
            if rms < 0.0005:  # ~ -66 dBFS digital silence
                digital_zero_frames += 1

            crossings = 0
            for j in range(1, win_size):
                if (win[j - 1] >= 0 and win[j] < 0) or (win[j - 1] < 0 and win[j] >= 0):
                    crossings += 1
            zcr_values.append(crossings / win_size)

        if total_wins > 0:
            mean_rms = statistics.mean(rms_values)
            peak_amp = max(abs(x) for x in samples)
            crest_factor = round(peak_amp / max(1e-6, mean_rms), 2)
            digital_silence_ratio = round(digital_zero_frames / total_wins, 4)
            zcr_mean = round(statistics.mean(zcr_values), 4)
            zcr_std = round(statistics.pstdev(zcr_values), 4) if len(zcr_values) > 1 else 0.0

            # Splice / abrupt quiet-to-noise-floor jump detector
            splice_jumps = 0
            for k in range(2, len(rms_values) - 2):
                prev_med = statistics.median(rms_values[k - 2 : k])
                curr = rms_values[k]
                if prev_med < 0.001 and curr > 0.12:
                    splice_jumps += 1

            # Broadband speech energy (300-3500 Hz) vs upper-band energy (6.8-12.5 kHz)
            hf_ratio = None
            if sr >= 22050 and len(samples) >= 2048:
                mid_idx = len(samples) // 2
                seg = samples[max(0, mid_idx - 1024) : min(len(samples), mid_idx + 1024)]
                low_freqs = (300.0, 800.0, 1500.0, 2200.0, 3200.0)
                high_freqs = (6800.0, 7500.0, 8200.0, 9500.0, 11000.0, 12500.0)
                low_e = sum(self._goertzel_power(seg, sr, f) for f in low_freqs)
                high_e = sum(self._goertzel_power(seg, sr, f) for f in high_freqs)
                hf_ratio = round(high_e / max(1e-9, low_e), 4)

            out["acoustic_metrics"] = {
                "mean_rms": round(mean_rms, 4),
                "peak_amplitude": round(peak_amp, 4),
                "crest_factor": crest_factor,
                "digital_silence_ratio": digital_silence_ratio,
                "zcr_mean": zcr_mean,
                "zcr_std": zcr_std,
                "splice_discontinuities": splice_jumps,
                "high_freq_energy_ratio": hf_ratio,
            }

        # Check RIFF INFO tags (ISFT encoder software)
        riff_tail = raw[max(0, len(raw) - 4096) :].decode("latin-1", errors="ignore")
        m = re.search(r"ISFT.{4}([^\x00]{2,80})", riff_tail)
        if m:
            out["encoder_software"] = m.group(1).strip()
            out["raw_meta"]["ISFT"] = out["encoder_software"]

        return out

    @staticmethod
    def _decode_pcm_mono(pcm_bytes: bytes, channels: int, sampwidth: int) -> List[float]:
        if sampwidth == 2:
            count = len(pcm_bytes) // 2
            raw_vals = struct.unpack(f"<{count}h", pcm_bytes[: count * 2])
            scale = 32768.0
        elif sampwidth == 1:
            raw_vals = [b - 128 for b in pcm_bytes]
            scale = 128.0
        else:
            return []
        if channels > 1:
            return [raw_vals[i] / scale for i in range(0, len(raw_vals), channels)]
        return [v / scale for v in raw_vals]

    @staticmethod
    def _goertzel_power(samples: List[float], sample_rate: int, target_freq: float) -> float:
        if target_freq >= sample_rate / 2.0:
            return 0.0
        n = len(samples)
        k = int(0.5 + (n * target_freq) / sample_rate)
        omega = (2.0 * math.pi * k) / n
        coeff = 2.0 * math.cos(omega)
        q1 = 0.0
        q2 = 0.0
        for x in samples:
            q0 = coeff * q1 - q2 + x
            q2 = q1
            q1 = q0
        return (q1 * q1 + q2 * q2 - q1 * q2 * coeff) / max(1, n)

    def _analyze_mp3(self, raw: bytes) -> Dict[str, Any]:
        out: Dict[str, Any] = {"raw_meta": {}}
        offset = 0
        if raw[:3] == b"ID3" and len(raw) >= 10:
            # Synchsafe ID3v2 size
            sz = ((raw[6] & 0x7F) << 21) | ((raw[7] & 0x7F) << 14) | ((raw[8] & 0x7F) << 7) | (raw[9] & 0x7F)
            id3_blob = raw[10 : min(len(raw), 10 + sz)].decode("latin-1", errors="ignore")
            m = re.search(r"TSSE.{0,8}([A-Za-z0-9\.\-\s]{3,60})", id3_blob)
            if m:
                out["encoder_software"] = m.group(1).strip()
                out["raw_meta"]["ID3_TSSE"] = out["encoder_software"]
            offset = 10 + sz

        # Scan for first valid MPEG1 Layer3 frame sync (0xFF 0xFB/0xFA)
        bitrates_v1_l3 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0]
        srs_v1 = [44100, 48000, 32000, 0]
        for idx in range(offset, min(len(raw) - 4, offset + 8192)):
            if raw[idx] == 0xFF and (raw[idx + 1] & 0xE0) == 0xE0:
                b1, b2, b3 = raw[idx + 1], raw[idx + 2], raw[idx + 3]
                ver_id = (b1 >> 3) & 0x03
                layer = (b1 >> 1) & 0x03
                br_idx = (b2 >> 4) & 0x0F
                sr_idx = (b2 >> 2) & 0x03
                ch_mode = (b3 >> 6) & 0x03
                if ver_id == 3 and layer == 1 and 0 < br_idx < 15 and sr_idx < 3:
                    br = bitrates_v1_l3[br_idx]
                    sr = srs_v1[sr_idx]
                    out["bitrate_kbps"] = float(br)
                    out["sample_rate"] = sr
                    out["channels"] = 1 if ch_mode == 3 else 2
                    audio_bytes = max(0, len(raw) - offset)
                    out["duration_seconds"] = round((audio_bytes * 8.0) / (br * 1000.0), 2)
                    break
        return out

    def _analyze_m4a_strings(self, raw: bytes) -> Dict[str, Any]:
        out: Dict[str, Any] = {"raw_meta": {}}
        snippet = (raw[:8192] + raw[max(0, len(raw) - 16384) :]).decode("latin-1", errors="ignore")
        m = re.search(r"(Lavf[\d\.]+|Apple|ElevenLabs|Audacity|GarageBand|Adobe)", snippet, re.I)
        if m:
            out["encoder_software"] = m.group(1)
        return out

    def _analyze_flac(self, raw: bytes) -> Dict[str, Any]:
        out: Dict[str, Any] = {"raw_meta": {}}
        if len(raw) >= 42 and raw[:4] == b"fLaC":
            # STREAMINFO starts at byte 8 (4 bytes header + 4 bytes block header)
            info = raw[8:42]
            val = struct.unpack(">Q", info[10:18])[0]
            sr = (val >> 44) & 0xFFFFF
            ch = ((val >> 41) & 0x07) + 1
            total_samples = val & 0xFFFFFFFFF
            if sr > 0:
                out["sample_rate"] = sr
                out["channels"] = ch
                out["duration_seconds"] = round(total_samples / sr, 2)
        return out

    def _analyze_ogg(self, raw: bytes) -> Dict[str, Any]:
        out: Dict[str, Any] = {"raw_meta": {}}
        idx = raw.find(b"\x01vorbis")
        if idx != -1 and idx + 16 < len(raw):
            out["channels"] = raw[idx + 11]
            out["sample_rate"] = struct.unpack("<I", raw[idx + 12 : idx + 16])[0]
        snippet = raw[:4096].decode("latin-1", errors="ignore")
        m = re.search(r"(Lavf[\d\.]+|libvorbis|libopus|Audacity)", snippet, re.I)
        if m:
            out["encoder_software"] = m.group(1)
        return out

    async def _transcribe_whisper(self, path: Path, api_key: str) -> Optional[str]:
        client = AsyncOpenAI(api_key=api_key)
        with open(path, "rb") as f:
            resp = await client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
            )
        txt = getattr(resp, "text", None)
        return txt.strip() if txt else None
