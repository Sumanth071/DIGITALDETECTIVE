import base64
import json
import statistics
from pathlib import Path
from typing import Any, Dict, List

import httpx
from openai import AsyncOpenAI
from PIL import Image, ImageChops, ImageFilter, ImageStat

from app.core.config import get_settings


class ImageAuthenticityService:
    """
    Image AI-Generated Content & Manipulation Detection Service.
    Runs Sightengine GenAI, Hive Moderation, or OpenAI Vision when configured,
    and ALWAYS performs real local pixel, noise-residual, ELA spatial, and metadata forensics
    (never returning fabricated demo scores).
    """

    async def analyze(
        self,
        file_path: str,
        metadata: Dict[str, Any],
        demo_mode: bool = False,
    ) -> Dict[str, Any]:
        settings = get_settings()
        local_signals: List[str] = []

        for inc in metadata.get("inconsistencies", []):
            local_signals.append(inc)

        has_ai_meta = any("AI generation software signature" in s for s in local_signals)
        local_pixel_metrics = self._compute_local_pixel_forensics(file_path, metadata)
        local_signals.extend(local_pixel_metrics["signals"])

        # 1. Sightengine GenAI detector
        if settings.SIGHTENGINE_API_USER and settings.SIGHTENGINE_API_SECRET:
            try:
                return await self._detect_sightengine(
                    file_path,
                    settings.SIGHTENGINE_API_USER,
                    settings.SIGHTENGINE_API_SECRET,
                    local_signals,
                )
            except Exception as exc:
                local_signals.append(f"Sightengine API fallback to local forensics: {exc}")

        # 2. Hive Moderation AI image detector
        if settings.HIVE_API_KEY:
            try:
                return await self._detect_hive(file_path, settings.HIVE_API_KEY, local_signals)
            except Exception as exc:
                local_signals.append(f"Hive API fallback to local forensics: {exc}")

        # 3. OpenAI Vision forensic pattern analysis
        if settings.OPENAI_API_KEY:
            try:
                return await self._detect_openai_vision(
                    file_path,
                    settings.OPENAI_API_KEY,
                    settings.OPENAI_VISION_MODEL,
                    local_signals,
                    has_ai_meta,
                )
            except Exception as exc:
                local_signals.append(f"OpenAI Vision fallback to local forensics: {exc}")

        # 4. Real Local Metadata + Pixel Forensics (always runs genuinely, never fake scores)
        return self._build_local_forensic_result(
            metadata=metadata,
            local_signals=local_signals,
            metrics=local_pixel_metrics,
            has_ai_meta=has_ai_meta,
        )

    def _compute_local_pixel_forensics(self, file_path: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Inspect real pixel-level characteristics using Pillow:
        - High-frequency Laplacian noise residual across a 4x4 grid
        - Regional noise variance (over-smoothed synthetic textures vs camera sensor noise)
        - RGB channel noise balance
        - Color saturation & clipping profile
        - Spatial ELA splicing ratio
        """
        signals: List[str] = []
        with Image.open(file_path) as img:
            rgb = img.convert("RGB")
            w, h = rgb.size
            # Downscale very large images slightly for fast deterministic analysis while preserving micro-texture
            if max(w, h) > 1280:
                scale = 1280.0 / max(w, h)
                rgb = rgb.resize((max(64, int(w * scale)), max(64, int(h * scale))), Image.Resampling.BILINEAR)
            gray = rgb.convert("L")

            # 3x3 Laplacian high-pass filter centered at 128
            lap_kernel = ImageFilter.Kernel((3, 3), [-1, -1, -1, -1, 8, -1, -1, -1, -1], scale=1, offset=128)
            lap = gray.filter(lap_kernel)
            # Measure absolute deviation from 128 across 4x4 patches
            neutral = Image.new("L", lap.size, 128)
            noise_img = ImageChops.difference(lap, neutral)

            gw, gh = noise_img.size
            patch_means: List[float] = []
            if gw >= 32 and gh >= 32:
                pw, ph = gw // 4, gh // 4
                for py in range(4):
                    for px in range(4):
                        patch = noise_img.crop((px * pw, py * ph, (px + 1) * pw, (py + 1) * ph))
                        patch_means.append(ImageStat.Stat(patch).mean[0])
            else:
                patch_means.append(ImageStat.Stat(noise_img).mean[0])

            noise_mean = statistics.mean(patch_means)
            noise_std = statistics.pstdev(patch_means) if len(patch_means) > 1 else 0.0
            noise_cv = noise_std / max(0.5, noise_mean)

            # Check RGB channel high-frequency energy balance
            r_ch, g_ch, b_ch = rgb.split()
            r_noise = ImageStat.Stat(ImageChops.difference(r_ch.filter(lap_kernel), neutral)).mean[0]
            g_noise = ImageStat.Stat(ImageChops.difference(g_ch.filter(lap_kernel), neutral)).mean[0]
            b_noise = ImageStat.Stat(ImageChops.difference(b_ch.filter(lap_kernel), neutral)).mean[0]
            channel_spread = max(r_noise, g_noise, b_noise) - min(r_noise, g_noise, b_noise)

            # Saturation & dynamic range
            hsv = rgb.convert("HSV")
            _, s_ch, v_ch = hsv.split()
            sat_mean = ImageStat.Stat(s_ch).mean[0]
            val_std = ImageStat.Stat(v_ch).stddev[0]

        ela_score = metadata.get("ela_score")
        ela_ratio = metadata.get("ela_spatial_ratio")

        # Interpret measured pixel metrics honestly
        ai_risk = 0.22  # neutral baseline prior

        if noise_mean < 2.2:
            ai_risk += 0.14
            signals.append(
                f"Low high-frequency pixel noise ({noise_mean:.2f}): smooth micro-textures can indicate AI rendering or heavy denoising."
            )
        elif noise_mean > 14.0:
            ai_risk -= 0.06
            signals.append(
                f"Natural high-frequency edge & sensor texture density ({noise_mean:.2f}) observed across image regions."
            )
        else:
            signals.append(
                f"Moderate micro-texture detail ({noise_mean:.2f}) with regional variation coefficient {noise_cv:.2f}."
            )

        if noise_cv < 0.18 and len(patch_means) >= 8:
            ai_risk += 0.12
            signals.append(
                f"Highly uniform noise distribution across image blocks (CV={noise_cv:.2f}), common in synthetic or uniformly filtered images."
            )

        if sat_mean > 125 and not metadata.get("exif_present"):
            ai_risk += 0.10
            signals.append(
                f"Elevated color saturation ({sat_mean:.1f}/255) paired with absent camera EXIF metadata."
            )

        if ela_score is not None:
            signals.append(
                f"Error Level Analysis (ELA) compression residual: {ela_score}/100 (spatial ratio {ela_ratio or 1.0}x)."
            )
            if ela_ratio is not None and ela_ratio >= 3.2 and ela_score >= 4.0:
                ai_risk += 0.18

        if metadata.get("exif_present") and metadata.get("camera_make"):
            ai_risk -= 0.12
            signals.append(
                f"Camera hardware metadata present ({metadata.get('camera_make')} {metadata.get('camera_model') or ''}).".strip()
            )
        elif not metadata.get("exif_present"):
            ai_risk += 0.08

        if metadata.get("c2pa_present"):
            signals.append("Embedded C2PA Content Credentials marker detected in file header.")

        ai_risk = max(0.05, min(0.95, round(ai_risk, 4)))

        return {
            "noise_mean": round(noise_mean, 3),
            "noise_cv": round(noise_cv, 3),
            "channel_spread": round(channel_spread, 3),
            "sat_mean": round(sat_mean, 2),
            "val_std": round(val_std, 2),
            "ai_risk": ai_risk,
            "signals": signals,
        }

    def _build_local_forensic_result(
        self,
        metadata: Dict[str, Any],
        local_signals: List[str],
        metrics: Dict[str, Any],
        has_ai_meta: bool,
    ) -> Dict[str, Any]:
        ela_ratio = metadata.get("ela_spatial_ratio") or 1.0
        ela_score = metadata.get("ela_score") or 0.0
        has_edit_soft = any("editing software" in s.lower() for s in metadata.get("inconsistencies", []))
        has_ela_anomaly = ela_ratio >= 3.2 and ela_score >= 4.0

        if has_ai_meta:
            prob = max(0.86, metrics["ai_risk"])
            label = "likely_ai"
            conf = "high"
            explanation = (
                "The image file's internal metadata directly mentions an AI image generator. "
                "Combined with local pixel and compression inspection, this strongly indicates the image was created by AI software."
            )
        elif has_edit_soft or has_ela_anomaly:
            prob = max(0.55, metrics["ai_risk"])
            label = "potentially_manipulated"
            conf = "moderate"
            explanation = (
                "Local compression and metadata forensics detected editing software signatures or uneven compression blocks, "
                "which suggests the image may have been edited, retouched, or spliced after capture."
            )
        elif metadata.get("exif_present") and metadata.get("camera_make") and metrics["ai_risk"] < 0.35:
            prob = metrics["ai_risk"]
            label = "likely_human"
            conf = "moderate"
            explanation = (
                "Camera device tags are intact, compression residuals look consistent across the image, "
                "and pixel micro-textures align with a real camera photograph rather than AI synthesis."
            )
        elif metrics["ai_risk"] >= 0.62:
            prob = metrics["ai_risk"]
            label = "likely_ai"
            conf = "low"
            explanation = (
                "Multiple local pixel signals—such as missing camera tags, smooth texture uniformity, or elevated synthetic color balance—lean toward AI generation. "
                "Connecting a dedicated pixel-level detector (Sightengine/Hive) or OpenAI Vision is recommended for higher certainty."
            )
        else:
            prob = metrics["ai_risk"]
            label = "inconclusive"
            conf = "low"
            explanation = (
                "Local pixel, noise, and compression checks did not find clear AI generator tags or obvious tampering, "
                "but original camera tags are missing (common when downloaded from social media). We cannot confirm with certainty without deeper external verification."
            )

        return {
            "target_type": "image",
            "provider": "GeoTraceAI Local Pixel & Metadata Forensics",
            "model_name": "ELA-Spatial + Laplacian-Noise + EXIF Inspector",
            "status": "completed",
            "is_demo": False,
            "detection_label": label,
            "probability_score": round(float(prob), 4),
            "confidence_level": conf,
            "signals": local_signals,
            "explanation": explanation,
            "limitations": (
                "Local pixel and metadata forensics inspect real image properties without external cloud APIs. "
                "For deepfake neural-network scoring on recompressed social media images, configure Sightengine, Hive, or OpenAI Vision."
            ),
        }

    async def _detect_sightengine(
        self, file_path: str, api_user: str, api_secret: str, local_signals: List[str]
    ) -> Dict[str, Any]:
        with open(file_path, "rb") as f:
            files = {"media": ("image.jpg", f, "application/octet-stream")}
            data = {
                "models": "genai",
                "api_user": api_user,
                "api_secret": api_secret,
            }
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post("https://api.sightengine.com/1.0/check.json", data=data, files=files)
                resp.raise_for_status()
                payload = resp.json()

        ai_prob = float(payload.get("type", {}).get("ai_generated", 0.0))
        if ai_prob >= 0.75:
            label, conf = "likely_ai", "high"
        elif ai_prob >= 0.45:
            label, conf = "inconclusive", "moderate"
        else:
            label, conf = "likely_human", "moderate"

        return {
            "target_type": "image",
            "provider": "Sightengine",
            "model_name": "Sightengine GenAI",
            "status": "completed",
            "is_demo": False,
            "detection_label": label,
            "probability_score": round(ai_prob, 4),
            "confidence_level": conf,
            "signals": local_signals + [f"Sightengine GenAI probability score: {round(ai_prob * 100, 1)}%"],
            "explanation": (
                f"Sightengine GenAI neural detector evaluated the image pixels and estimated a {round(ai_prob * 100, 1)}% likelihood of AI generation."
            ),
            "limitations": (
                "Automated AI-image classifiers can produce false positives on heavily retouched photos and false negatives on post-processed synthetic images."
            ),
        }

    async def _detect_hive(
        self, file_path: str, api_key: str, local_signals: List[str]
    ) -> Dict[str, Any]:
        headers = {"Authorization": f"Token {api_key}"}
        with open(file_path, "rb") as f:
            files = {"media": ("image.jpg", f, "application/octet-stream")}
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(
                    "https://api.thehive.ai/api/v2/task/sync",
                    headers=headers,
                    files=files,
                )
                resp.raise_for_status()
                payload = resp.json()

        classes = (
            payload.get("status", [{}])[0]
            .get("response", {})
            .get("output", [{}])[0]
            .get("classes", [])
        )
        ai_prob = 0.0
        for c in classes:
            if c.get("class") == "ai_generated":
                ai_prob = float(c.get("score", 0.0))
                break

        label = "likely_ai" if ai_prob >= 0.7 else ("inconclusive" if ai_prob >= 0.4 else "likely_human")
        conf = "high" if ai_prob >= 0.75 or ai_prob <= 0.15 else "moderate"
        return {
            "target_type": "image",
            "provider": "Hive Moderation",
            "model_name": "Hive AI-Generated Detector v2",
            "status": "completed",
            "is_demo": False,
            "detection_label": label,
            "probability_score": round(ai_prob, 4),
            "confidence_level": conf,
            "signals": local_signals + [f"Hive AI-generated score: {round(ai_prob * 100, 1)}%"],
            "explanation": f"Hive AI image detector scored AI generation likelihood at {round(ai_prob * 100, 1)}%.",
            "limitations": "Model outputs are probabilistic and should be corroborated with provenance and reverse search.",
        }

    async def _detect_openai_vision(
        self,
        file_path: str,
        api_key: str,
        model: str,
        local_signals: List[str],
        has_ai_meta: bool,
    ) -> Dict[str, Any]:
        raw_bytes = Path(file_path).read_bytes()
        ext = Path(file_path).suffix.lower().lstrip(".") or "jpeg"
        if ext == "jpg":
            ext = "jpeg"
        b64 = base64.b64encode(raw_bytes).decode("utf-8")

        prompt = (
            "You are a digital media forensics analyst. Inspect this image for visual signs of AI generation or digital manipulation: "
            "1) lighting and shadow consistency, 2) texture artifacts (skin, hair, foliage, fabric), "
            "3) anatomical anomalies (hands, teeth, eyes, ears), 4) distorted text/signage, 5) perspective/geometry errors.\n"
            f"Local metadata & pixel signals: {local_signals}\n\n"
            "Rules:\n"
            "- Explain findings in plain, easy-to-understand English.\n"
            "- Only report observable visual details.\n"
            "Return JSON with keys: detection_label ('likely_human'|'likely_ai'|'potentially_manipulated'|'inconclusive'), "
            "probability_score (number 0-1 representing qualitative AI/manipulation likelihood estimate), "
            "confidence_level ('high'|'moderate'|'low'), signals (array of strings), explanation (string), limitations (string)."
        )

        client = AsyncOpenAI(api_key=api_key)
        resp = await client.chat.completions.create(
            model=model,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/{ext};base64,{b64}"}},
                    ],
                }
            ],
            temperature=0.2,
            max_tokens=600,
        )
        parsed = json.loads(resp.choices[0].message.content or "{}")
        label = parsed.get("detection_label", "inconclusive")
        if has_ai_meta and label == "likely_human":
            label = "likely_ai"

        return {
            "target_type": "image",
            "provider": "OpenAI Vision Forensic Review",
            "model_name": model,
            "status": "completed",
            "is_demo": False,
            "detection_label": label,
            "probability_score": parsed.get("probability_score"),
            "confidence_level": parsed.get("confidence_level", "low"),
            "signals": local_signals + parsed.get("signals", []),
            "explanation": parsed.get("explanation", ""),
            "limitations": parsed.get(
                "limitations",
                "Vision LLMs assess visual artifacts alongside local pixel/metadata forensics rather than acting as standalone proof.",
            ),
        }
