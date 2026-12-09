from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx

from app.core.config import get_settings


class ReverseImageSearchService:
    """
    Independent OSINT Reverse Image Search Service.
    Integrates with Bing Visual Search or SerpApi when configured.
    Never fabricates matches: if APIs are unavailable, returns unavailable status
    unless demo_mode=True, in which case simulated matches are explicitly tagged DEMO DATA.
    """

    async def search(
        self,
        file_path: str,
        sha256_hash: str,
        source_url: Optional[str] = None,
        submitted_context: Optional[str] = None,
        demo_mode: bool = False,
    ) -> List[Dict[str, Any]]:
        settings = get_settings()

        if settings.BING_VISUAL_SEARCH_KEY:
            try:
                return await self._search_bing(file_path, settings.BING_VISUAL_SEARCH_KEY, submitted_context)
            except Exception as exc:
                return [
                    {
                        "provider": "Bing Visual Search",
                        "status": "error",
                        "is_demo": False,
                        "match_type": "unavailable",
                        "source_url": None,
                        "page_title": None,
                        "domain": None,
                        "publication_date": None,
                        "similarity_score": None,
                        "context_mismatch": False,
                        "context_notes": f"Bing Visual Search API request failed: {exc}",
                        "thumbnail_url": None,
                        "raw_payload": {"error": str(exc)},
                    }
                ]

        if settings.SERPAPI_API_KEY and source_url:
            try:
                return await self._search_serpapi(source_url, settings.SERPAPI_API_KEY, submitted_context)
            except Exception as exc:
                return [
                    {
                        "provider": "SerpApi Google Lens",
                        "status": "error",
                        "is_demo": False,
                        "match_type": "unavailable",
                        "source_url": None,
                        "page_title": None,
                        "domain": None,
                        "publication_date": None,
                        "similarity_score": None,
                        "context_mismatch": False,
                        "context_notes": f"SerpApi reverse search request failed: {exc}",
                        "thumbnail_url": None,
                        "raw_payload": {"error": str(exc)},
                    }
                ]

        if not demo_mode:
            reason = (
                "Reverse image search could not be completed because no reverse image search API "
                "(BING_VISUAL_SEARCH_KEY or SERPAPI_API_KEY with public image URL) is configured."
            )
            return [
                {
                    "provider": "Reverse Image Search (Unconfigured)",
                    "status": "unavailable",
                    "is_demo": False,
                    "match_type": "unavailable",
                    "source_url": None,
                    "page_title": None,
                    "domain": None,
                    "publication_date": None,
                    "similarity_score": None,
                    "context_mismatch": False,
                    "context_notes": reason,
                    "thumbnail_url": None,
                    "raw_payload": {"reason": "missing_api_key"},
                }
            ]

        return self._demo_results(sha256_hash, source_url, submitted_context)

    async def _search_bing(
        self, file_path: str, api_key: str, submitted_context: Optional[str]
    ) -> List[Dict[str, Any]]:
        endpoint = "https://api.bing.microsoft.com/v7.0/images/visualsearch"
        headers = {"Ocp-Apim-Subscription-Key": api_key}
        with open(file_path, "rb") as f:
            files = {"image": ("upload.jpg", f, "application/octet-stream")}
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(endpoint, headers=headers, files=files)
                resp.raise_for_status()
                data = resp.json()

        results: List[Dict[str, Any]] = []
        tags = data.get("tags", [])
        for tag in tags:
            for action in tag.get("actions", []):
                action_type = action.get("actionType", "")
                if action_type in ("PagesIncluding", "VisualSearch"):
                    match_type = "exact" if action_type == "PagesIncluding" else "visually_similar"
                    for item in action.get("data", {}).get("value", [])[:5]:
                        host_url = item.get("hostPageUrl") or item.get("contentUrl")
                        domain = urlparse(host_url).netloc if host_url else None
                        title = item.get("name") or item.get("hostPageDisplayUrl")
                        pub_date = item.get("datePublished")
                        mismatch = self._check_context_mismatch(title, submitted_context)
                        results.append(
                            {
                                "provider": "Bing Visual Search",
                                "status": "completed",
                                "is_demo": False,
                                "match_type": match_type,
                                "source_url": host_url,
                                "page_title": title,
                                "domain": domain,
                                "publication_date": pub_date,
                                "similarity_score": 0.96 if match_type == "exact" else 0.78,
                                "context_mismatch": mismatch,
                                "context_notes": (
                                    "Title/context appears to differ from submitted claim context."
                                    if mismatch
                                    else "Indexed web appearance returned by Bing Visual Search."
                                ),
                                "thumbnail_url": item.get("thumbnailUrl"),
                                "raw_payload": item,
                            }
                        )

        if not results:
            results.append(
                {
                    "provider": "Bing Visual Search",
                    "status": "completed",
                    "is_demo": False,
                    "match_type": "none",
                    "source_url": None,
                    "page_title": "No prior web appearances indexed",
                    "domain": None,
                    "publication_date": None,
                    "similarity_score": None,
                    "context_mismatch": False,
                    "context_notes": "Bing Visual Search returned no matching web pages for this image.",
                    "thumbnail_url": None,
                    "raw_payload": {},
                }
            )
        return results

    async def _search_serpapi(
        self, image_url: str, api_key: str, submitted_context: Optional[str]
    ) -> List[Dict[str, Any]]:
        params = {
            "engine": "google_lens",
            "url": image_url,
            "api_key": api_key,
        }
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get("https://serpapi.com/search.json", params=params)
            resp.raise_for_status()
            data = resp.json()

        results: List[Dict[str, Any]] = []
        for item in data.get("visual_matches", [])[:6]:
            link = item.get("link")
            domain = urlparse(link).netloc if link else None
            title = item.get("title")
            mismatch = self._check_context_mismatch(title, submitted_context)
            results.append(
                {
                    "provider": "SerpApi Google Lens",
                    "status": "completed",
                    "is_demo": False,
                    "match_type": "exact" if item.get("position", 99) <= 2 else "visually_similar",
                    "source_url": link,
                    "page_title": title,
                    "domain": domain,
                    "publication_date": None,
                    "similarity_score": None,
                    "context_mismatch": mismatch,
                    "context_notes": (
                        "Possible context mismatch between matched page title and submitted context."
                        if mismatch
                        else "Visual match returned by Google Lens via SerpApi."
                    ),
                    "thumbnail_url": item.get("thumbnail"),
                    "raw_payload": item,
                }
            )
        if not results:
            results.append(
                {
                    "provider": "SerpApi Google Lens",
                    "status": "completed",
                    "is_demo": False,
                    "match_type": "none",
                    "source_url": None,
                    "page_title": "No visual matches found",
                    "domain": None,
                    "publication_date": None,
                    "similarity_score": None,
                    "context_mismatch": False,
                    "context_notes": "Google Lens returned zero visual matches.",
                    "thumbnail_url": None,
                    "raw_payload": {},
                }
            )
        return results

    @staticmethod
    def _check_context_mismatch(title: Optional[str], submitted_context: Optional[str]) -> bool:
        if not title or not submitted_context:
            return False
        t_words = {w.lower() for w in title.split() if len(w) > 4}
        c_words = {w.lower() for w in submitted_context.split() if len(w) > 4}
        if not t_words or not c_words:
            return False
        return len(t_words & c_words) == 0

    def _demo_results(
        self,
        sha256_hash: str,
        source_url: Optional[str],
        submitted_context: Optional[str],
    ) -> List[Dict[str, Any]]:
        ctx = (submitted_context or "").lower()
        # Simulate context-mismatch scenario cleanly when user tests a mismatched caption/news claim
        is_mismatch_demo = any(k in ctx for k in ("flood", "2026", "breaking", "protest", "earthquake", "explosion"))
        if is_mismatch_demo:
            return [
                {
                    "provider": "Reverse Image Search [DEMO DATA]",
                    "status": "completed",
                    "is_demo": True,
                    "match_type": "exact",
                    "source_url": "https://example.org/archive/2019-regional-weather-report",
                    "page_title": "[DEMO DATA] Archived 2019 Regional Infrastructure Photo (Context Mismatch Example)",
                    "domain": "example.org",
                    "publication_date": "2019-08-14",
                    "similarity_score": 0.94,
                    "context_mismatch": True,
                    "context_notes": (
                        "DEMO DATA: Simulated earlier 2019 appearance demonstrating how an authentic archival image "
                        "reposted with a newer event claim triggers a context-mismatch alert rather than an AI-generated label."
                    ),
                    "thumbnail_url": None,
                    "raw_payload": {"demo": True, "sha256_prefix": sha256_hash[:12]},
                },
                {
                    "provider": "Reverse Image Search [DEMO DATA]",
                    "status": "completed",
                    "is_demo": True,
                    "match_type": "visually_similar",
                    "source_url": "https://example.net/gallery/urban-street-reference",
                    "page_title": "[DEMO DATA] Visually Similar Archival Reference Image",
                    "domain": "example.net",
                    "publication_date": "2021-03-02",
                    "similarity_score": 0.76,
                    "context_mismatch": False,
                    "context_notes": "DEMO DATA: Simulated visually similar image from demo adapter (no external search key configured).",
                    "thumbnail_url": None,
                    "raw_payload": {"demo": True},
                },
            ]

        return [
            {
                "provider": "Reverse Image Search [DEMO DATA]",
                "status": "completed",
                "is_demo": True,
                "match_type": "visually_similar",
                "source_url": source_url or "https://example.org/demo-reference-archive",
                "page_title": "[DEMO DATA] Simulated Visually Similar Match (Configure Bing/SerpApi for live search)",
                "domain": urlparse(source_url).netloc if source_url else "example.org",
                "publication_date": "2024-05-12",
                "similarity_score": 0.72,
                "context_mismatch": False,
                "context_notes": (
                    "DEMO DATA: Simulated placeholder generated because BING_VISUAL_SEARCH_KEY / SERPAPI_API_KEY "
                    "are not configured. Do not treat as real investigative evidence."
                ),
                "thumbnail_url": None,
                "raw_payload": {"demo": True, "sha256_prefix": sha256_hash[:12]},
            }
        ]
