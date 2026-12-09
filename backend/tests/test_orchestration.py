import asyncio

from app.services.evidence_synthesis import EvidenceSynthesisService


def test_genuine_image_false_caption_classified_contextually_misleading():
    synth = EvidenceSynthesisService()
    report = asyncio.run(
        synth.synthesize_image(
            metadata={"exif_present": True, "camera_make": "Nikon", "camera_model": "Z6", "inconsistencies": []},
            reverse_results=[
                {
                    "provider": "Reverse Image Search [DEMO DATA]",
                    "status": "completed",
                    "is_demo": True,
                    "match_type": "exact",
                    "context_mismatch": True,
                    "context_notes": "Image appeared in 2019 archive, contradicting 2026 claim.",
                }
            ],
            geo_result={"status": "unavailable", "is_demo": False, "coordinates_supported": False},
            ai_result={"status": "completed", "is_demo": True, "detection_label": "likely_human"},
            submitted_context="Breaking flood in 2026",
            source_url=None,
        )
    )
    assert report["verdict_category"] == "Contextually Misleading"


def test_unavailable_apis_without_demo_returns_inconclusive_no_fabrication():
    synth = EvidenceSynthesisService()
    report = asyncio.run(
        synth.synthesize_image(
            metadata={"exif_present": False, "inconsistencies": []},
            reverse_results=[{"status": "unavailable", "is_demo": False, "match_type": "unavailable", "context_mismatch": False}],
            geo_result={"status": "unavailable", "is_demo": False, "coordinates_supported": False},
            ai_result={"status": "unavailable", "is_demo": False, "detection_label": "unavailable"},
            submitted_context=None,
            source_url=None,
        )
    )
    assert report["verdict_category"] == "Inconclusive"
    assert report["confidence_level"] == "Insufficient Evidence"
    assert report["evidence_confidence_score"] is None
    assert len(report["missing_evidence"]) >= 3
