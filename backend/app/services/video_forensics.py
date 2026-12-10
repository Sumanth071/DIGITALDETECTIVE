import math
import re
import struct
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


MAC_EPOCH = datetime(1904, 1, 1, tzinfo=timezone.utc)

KNOWN_AI_VIDEO_TOOLS = (
    "sora",
    "runway",
    "kling",
    "pika",
    "luma",
    "heygen",
    "synthesia",
    "d-id",
    "gen-2",
    "gen-3",
    "midjourney",
    "stable video",
    "comfyui",
    "deepfacelab",
    "faceswap",
    "roop",
)

KNOWN_VIDEO_EDITORS = (
    "premiere",
    "davinci",
    "final cut",
    "capcut",
    "after effects",
    "handbrake",
    "lavf",
    "ffmpeg",
    "shotcut",
    "imovie",
    "kinemaster",
)


def _mac_time_to_iso(seconds_since_1904: int) -> Optional[str]:
    if seconds_since_1904 <= 0:
        return None
    try:
        dt = MAC_EPOCH + timedelta(seconds=seconds_since_1904)
        if 1990 <= dt.year <= 2035:
            return dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    except Exception:
        pass
    return None


def _shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = [0] * 256
    for b in data:
        counts[b] += 1
    n = len(data)
    ent = 0.0
    for c in counts:
        if c:
            p = c / n
            ent -= p * math.log2(p)
    return round(ent, 3)


def _parse_iso6709(coord_str: str) -> Optional[Tuple[float, float]]:
    m = re.search(r"([+-]\d+(?:\.\d+)?)([+-]\d+(?:\.\d+)?)", coord_str)
    if not m:
        return None
    try:
        lat = round(float(m.group(1)), 6)
        lon = round(float(m.group(2)), 6)
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return lat, lon
    except Exception:
        pass
    return None


class VideoForensicsService:
    """
    Real Video Container, Metadata, Timestamp, GPS, and Deepfake/Editing Signal Forensics.
    Parses MP4/MOV ISO-BMFF boxes, AVI RIFF chunks, and WebM/MKV headers in pure Python.
    """

    def analyze(self, file_path: str) -> Dict[str, Any]:
        path = Path(file_path)
        raw = path.read_bytes()
        ext = path.suffix.lower().lstrip(".")

        container = ext.upper() or "VIDEO"
        codec: Optional[str] = None
        duration_seconds: Optional[float] = None
        width: Optional[int] = None
        height: Optional[int] = None
        frame_rate: Optional[float] = None
        bitrate_kbps: Optional[float] = None
        encoder_software: Optional[str] = None
        creation_time: Optional[str] = None
        gps_lat: Optional[float] = None
        gps_lon: Optional[float] = None
        anomalies: List[str] = []
        raw_meta: Dict[str, Any] = {"file_size_bytes": len(raw)}
        visual_metrics: Dict[str, Any] = {}

        if len(raw) >= 12 and raw[4:8] == b"ftyp":
            container = "MOV" if b"qt  " in raw[8:16] else "MP4"
            parsed = self._parse_mp4_boxes(raw)
            codec = parsed.get("codec")
            duration_seconds = parsed.get("duration_seconds")
            width = parsed.get("width")
            height = parsed.get("height")
            encoder_software = parsed.get("encoder_software")
            creation_time = parsed.get("creation_time")
            gps_lat = parsed.get("gps_latitude")
            gps_lon = parsed.get("gps_longitude")
            raw_meta.update(parsed.get("raw_meta", {}))
            anomalies.extend(parsed.get("anomalies", []))
            visual_metrics["mdat_entropy"] = parsed.get("mdat_entropy")
            visual_metrics["box_count"] = parsed.get("box_count")
        elif len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"AVI ":
            container = "AVI"
            parsed = self._parse_avi(raw)
            duration_seconds = parsed.get("duration_seconds")
            width = parsed.get("width")
            height = parsed.get("height")
            frame_rate = parsed.get("frame_rate")
            codec = parsed.get("codec")
            encoder_software = parsed.get("encoder_software")
            raw_meta.update(parsed.get("raw_meta", {}))
        elif len(raw) >= 4 and raw[:4] == b"\x1a\x45\xdf\xa3":
            container = "WEBM" if b"webm" in raw[:128].lower() else "MKV"
            parsed = self._parse_ebml_strings(raw)
            encoder_software = parsed.get("encoder_software")
            codec = parsed.get("codec")
            raw_meta.update(parsed.get("raw_meta", {}))

        if duration_seconds and duration_seconds > 0:
            bitrate_kbps = round((len(raw) * 8.0) / (duration_seconds * 1000.0), 1)
            visual_metrics["bitrate_kbps"] = bitrate_kbps

        if "mdat_entropy" not in visual_metrics:
            sample_slice = raw[min(1024, len(raw) // 4) : min(len(raw), 65536)]
            visual_metrics["payload_entropy"] = _shannon_entropy(sample_slice)

        # Scan printable metadata strings for AI video generator or editor signatures
        printable_blob = self._extract_metadata_strings(raw).lower()
        has_ai_sig = False
        for ai_tool in KNOWN_AI_VIDEO_TOOLS:
            if ai_tool in printable_blob or (encoder_software and ai_tool in encoder_software.lower()):
                has_ai_sig = True
                anomalies.append(f"Video file metadata contains an AI video tool signature ('{ai_tool}').")

        is_reencoded = False
        if encoder_software:
            sw_low = encoder_software.lower()
            if any(ed in sw_low for ed in KNOWN_VIDEO_EDITORS):
                is_reencoded = True
                anomalies.append(
                    f"Video was exported or re-encoded with editing/muxing software ({encoder_software}), which often strips original camera sensor clues."
                )

        if not creation_time:
            anomalies.append(
                "Original recording date/time is missing or stripped from the video container header."
            )

        if gps_lat is not None and gps_lon is not None:
            raw_meta["GPSCoordinates"] = f"{gps_lat}, {gps_lon}"

        # Build AI/deepfake detection assessment for video
        ai_prob = 0.24
        signals: List[str] = [
            f"Inspected {container} video container ({width or '?'}x{height or '?'}, codec: {codec or 'unknown'}, duration: {duration_seconds or '?'}s)."
        ]
        if encoder_software:
            signals.append(f"Encoder/muxer software tag: {encoder_software}.")
        if creation_time:
            signals.append(f"Embedded container creation timestamp: {creation_time}.")
        if gps_lat is not None and gps_lon is not None:
            signals.append(f"Embedded QuickTime GPS coordinates found: {gps_lat}, {gps_lon}.")

        if has_ai_sig:
            ai_prob = 0.88
            det_label = "likely_ai"
            det_conf = "high"
            det_expl = (
                "The video file's internal metadata directly references an AI video generation or face-swap tool, "
                "which strongly indicates synthetic or manipulated video content."
            )
        elif is_reencoded:
            ai_prob = 0.52
            det_label = "potentially_manipulated"
            det_conf = "moderate"
            det_expl = (
                f"The video was re-encoded or exported using software ({encoder_software}) rather than coming straight from a camera. "
                "Re-encoding does not automatically mean a deepfake, as social apps and editors do this too, so verify the original source."
            )
        elif creation_time and gps_lat is not None:
            ai_prob = 0.16
            det_label = "likely_human"
            det_conf = "moderate"
            det_expl = (
                "The video contains intact recording timestamps, camera/GPS location tags, and no AI generator signatures."
            )
        else:
            ai_prob = 0.34
            det_label = "inconclusive"
            det_conf = "low"
            det_expl = (
                "Container and metadata inspection found no AI-tool signatures, but original camera timestamps/GPS are absent. "
                "We cannot confirm whether frames were altered without frame-by-frame deepfake neural scanning."
            )

        signals.extend(anomalies)

        summary_parts = [
            f"{container} video file analyzed ({width or '?'}×{height or '?'} px, {duration_seconds or '?'} seconds)."
        ]
        if gps_lat is not None:
            summary_parts.append(f"Embedded GPS location found ({gps_lat}, {gps_lon}).")
        if has_ai_sig:
            summary_parts.append("Warning: AI video generator tag detected in file metadata.")
        elif is_reencoded:
            summary_parts.append(f"Note: Video was processed/re-encoded using {encoder_software}.")
        else:
            summary_parts.append("No AI video generator tags were found in the container header.")

        return {
            "media_kind": "video",
            "container_format": container,
            "duration_seconds": duration_seconds,
            "codec": codec,
            "sample_rate": None,
            "channels": None,
            "bitrate_kbps": bitrate_kbps,
            "frame_rate": frame_rate,
            "width": width,
            "height": height,
            "encoder_software": encoder_software,
            "creation_time": creation_time,
            "gps_latitude": gps_lat,
            "gps_longitude": gps_lon,
            "acoustic_metrics": {},
            "visual_temporal_metrics": visual_metrics,
            "transcript": None,
            "anomalies": anomalies,
            "raw_metadata": raw_meta,
            "forensic_summary": " ".join(summary_parts),
            "is_demo": False,
            "ai_detection": {
                "target_type": "video",
                "provider": "GeoTraceAI Video Container & Metadata Forensics",
                "model_name": "ISO-BMFF / RIFF / EBML Header & Entropy Inspector",
                "status": "completed",
                "is_demo": False,
                "detection_label": det_label,
                "probability_score": round(ai_prob, 4),
                "confidence_level": det_conf,
                "signals": signals,
                "explanation": det_expl,
                "limitations": (
                    "Container metadata and binary structure analysis accurately expose encoder signatures, timestamps, and GPS tags, "
                    "but cannot inspect individual pixel deepfake artifacts without ffmpeg/vision frame decoding."
                ),
            },
        }

    def _parse_mp4_boxes(self, data: bytes) -> Dict[str, Any]:
        out: Dict[str, Any] = {"raw_meta": {}, "anomalies": []}
        box_count = 0
        mvhd_creation: Optional[int] = None
        tkhd_creations: List[int] = []
        codecs_found: List[str] = []

        def walk(buf: bytes, start: int, end: int, depth: int = 0) -> None:
            nonlocal box_count, mvhd_creation
            pos = start
            while pos + 8 <= end and depth < 8:
                size = struct.unpack(">I", buf[pos : pos + 4])[0]
                btype = buf[pos + 4 : pos + 8].decode("latin-1", errors="replace")
                hdr = 8
                if size == 1 and pos + 16 <= end:
                    size = struct.unpack(">Q", buf[pos + 8 : pos + 16])[0]
                    hdr = 16
                elif size == 0:
                    size = end - pos
                if size < hdr or pos + size > end:
                    break
                box_count += 1
                payload_start = pos + hdr
                payload_end = pos + size

                if btype == "ftyp" and payload_end - payload_start >= 4:
                    brand = buf[payload_start : payload_start + 4].decode("latin-1", errors="replace").strip()
                    out["raw_meta"]["major_brand"] = brand
                elif btype == "mvhd" and payload_end - payload_start >= 20:
                    ver = buf[payload_start]
                    if ver == 0 and payload_end - payload_start >= 20:
                        ctime, mtime, timescale, dur = struct.unpack(">IIII", buf[payload_start + 4 : payload_start + 20])
                        mvhd_creation = ctime
                        if timescale > 0:
                            out["duration_seconds"] = round(dur / timescale, 2)
                        iso = _mac_time_to_iso(ctime)
                        if iso:
                            out["creation_time"] = iso
                            out["raw_meta"]["mvhd_creation_time"] = iso
                elif btype == "tkhd" and payload_end - payload_start >= 84:
                    ver = buf[payload_start]
                    if ver == 0:
                        ctime = struct.unpack(">I", buf[payload_start + 4 : payload_start + 8])[0]
                        tkhd_creations.append(ctime)
                        w_fixed, h_fixed = struct.unpack(">II", buf[payload_start + 76 : payload_start + 84])
                        w, h = w_fixed >> 16, h_fixed >> 16
                        if w > 0 and h > 0:
                            out["width"] = w
                            out["height"] = h
                elif btype == "stsd" and payload_end - payload_start >= 16:
                    c_name = buf[payload_start + 12 : payload_start + 16].decode("latin-1", errors="replace").strip()
                    if c_name.isprintable() and c_name not in codecs_found:
                        codecs_found.append(c_name)
                elif btype == "mdat":
                    sample = buf[payload_start : min(payload_end, payload_start + 65536)]
                    out["mdat_entropy"] = _shannon_entropy(sample)
                elif btype in ("©too", "\xa9too", "cprt", "©swr", "\xa9swr"):
                    txt = buf[payload_start:payload_end].decode("utf-8", errors="ignore")
                    cleaned = re.sub(r"[\x00-\x1f]+", " ", txt).strip()
                    if cleaned:
                        out["encoder_software"] = cleaned[:140]
                elif btype in ("©xyz", "\xa9xyz"):
                    txt = buf[payload_start:payload_end].decode("utf-8", errors="ignore")
                    coords = _parse_iso6709(txt)
                    if coords:
                        out["gps_latitude"], out["gps_longitude"] = coords

                # Recurse into container boxes
                if btype in ("moov", "trak", "mdia", "minf", "stbl", "udta", "ilst", "edts"):
                    walk(buf, payload_start, payload_end, depth + 1)
                elif btype == "meta" and payload_end - payload_start > 4:
                    # FullBox has 4-byte version/flags before child boxes
                    walk(buf, payload_start + 4, payload_end, depth + 1)

                pos += size

        walk(data, 0, len(data))
        out["box_count"] = box_count
        if codecs_found:
            out["codec"] = ", ".join(codecs_found[:3])

        # Check track vs movie timestamp discrepancy
        if mvhd_creation and tkhd_creations:
            valid_t = [t for t in tkhd_creations if t > 0]
            if valid_t and any(abs(t - mvhd_creation) > 86400 for t in valid_t):
                out["anomalies"].append(
                    "Movie header timestamp and track timestamp differ by more than 24 hours (possible track splicing or re-muxing)."
                )

        # Fallback regex search for QuickTime ISO-6709 GPS or encoder string inside udta
        if "gps_latitude" not in out:
            tail = data[max(0, len(data) - 65536) :].decode("latin-1", errors="ignore")
            m = re.search(r"([+-]\d{2}\.\d{3,}[+-]\d{2,3}\.\d{3,})", tail)
            if m:
                coords = _parse_iso6709(m.group(1))
                if coords:
                    out["gps_latitude"], out["gps_longitude"] = coords

        if "encoder_software" not in out:
            head_tail = (data[:8192] + data[max(0, len(data) - 32768) :]).decode("latin-1", errors="ignore")
            m = re.search(r"(Lavf[\d\.]+|HandBrake[\d\.\s]*|Apple QuickTime|CapCut|Premiere|DaVinci|Runway|Sora|Kling|HeyGen)", head_tail, re.I)
            if m:
                out["encoder_software"] = m.group(1).strip()

        return out

    def _parse_avi(self, data: bytes) -> Dict[str, Any]:
        out: Dict[str, Any] = {"raw_meta": {}}
        if len(data) >= 56 and data[24:28] == b"avih":
            microsec_per_frame = struct.unpack("<I", data[32:36])[0]
            total_frames = struct.unpack("<I", data[48:52])[0]
            w = struct.unpack("<I", data[56:60])[0] if len(data) >= 64 else None
            h = struct.unpack("<I", data[60:64])[0] if len(data) >= 64 else None
            if microsec_per_frame > 0:
                fps = round(1_000_000.0 / microsec_per_frame, 2)
                out["frame_rate"] = fps
                if total_frames > 0:
                    out["duration_seconds"] = round(total_frames / fps, 2)
            out["width"] = w
            out["height"] = h
            out["codec"] = "AVI/RIFF"
        return out

    def _parse_ebml_strings(self, data: bytes) -> Dict[str, Any]:
        snippet = data[:16384].decode("latin-1", errors="ignore")
        out: Dict[str, Any] = {"raw_meta": {}}
        for c in ("V_VP9", "V_VP8", "V_AV1", "V_MPEG4/ISO/AVC", "V_MPEGH/ISO/HEVC"):
            if c in snippet:
                out["codec"] = c
                break
        m = re.search(r"(Lavf[\d\.]+|Chrome|Firefox|GStreamer|obs-studio|CapCut|HandBrake)", snippet, re.I)
        if m:
            out["encoder_software"] = m.group(1)
        return out

    def _extract_metadata_strings(self, data: bytes) -> str:
        head = data[:16384].decode("latin-1", errors="ignore")
        tail = data[max(0, len(data) - 32768) :].decode("latin-1", errors="ignore")
        return head + " " + tail
