import ipaddress
import json
import re
import socket
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from bs4 import BeautifulSoup
import httpx
from openai import AsyncOpenAI

from app.core.config import get_settings


def _is_safe_public_url(url: str) -> Tuple[bool, Optional[str]]:
    """Prevent SSRF against localhost/private/link-local IP ranges."""
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False, "Invalid URL scheme or missing hostname."
        hostname = parsed.hostname.lower()
        if hostname in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
            return False, "Localhost URLs are blocked for security."
        try:
            infos = socket.getaddrinfo(hostname, None)
            for info in infos:
                ip_str = info[4][0]
                ip_obj = ipaddress.ip_address(ip_str)
                if (
                    ip_obj.is_private
                    or ip_obj.is_loopback
                    or ip_obj.is_link_local
                    or ip_obj.is_multicast
                    or ip_obj.is_reserved
                ):
                    return False, "Private or internal network addresses are blocked."
        except socket.gaierror:
            pass
        return True, None
    except Exception as exc:
        return False, str(exc)


class ClaimExtractionService:
    """
    Claim Extraction, Live Article Fetching, and OSINT Source Discovery Service.
    Integrates Tavily, Serper, OpenAI, and public Wikipedia OSINT search,
    plus deterministic claim & sensationalism verification.
    """

    async def fetch_article_url(self, article_url: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        safe, err = _is_safe_public_url(article_url)
        if not safe:
            return None, None, f"Blocked URL: {err}"

        try:
            async with httpx.AsyncClient(
                timeout=10.0,
                follow_redirects=True,
                headers={"User-Agent": "GeoTraceAI-OSINT/2.0 (+verification-research)"},
            ) as client:
                resp = await client.get(article_url)
                resp.raise_for_status()
                content_type = resp.headers.get("content-type", "")
                if "html" not in content_type and "text" not in content_type:
                    return None, None, f"Unsupported content-type for article extraction: {content_type}"
                raw_html = resp.text[:300000]
        except Exception as exc:
            return None, None, f"Could not fetch article URL: {exc}"

        soup = BeautifulSoup(raw_html, "html.parser")
        for tag in soup(["script", "style", "noscript", "nav", "footer", "aside"]):
            tag.decompose()
        title = soup.title.string.strip() if soup.title and soup.title.string else None
        paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all(["p", "h1", "h2", "article"])]
        body_text = "\n".join(p for p in paragraphs if len(p) > 25)
        if not body_text:
            body_text = soup.get_text(" ", strip=True)
        return title, body_text[:12000], None

    async def analyze_claims_and_sources(
        self,
        text: str,
        article_url: Optional[str] = None,
        context: Optional[str] = None,
        demo_mode: bool = False,
    ) -> Dict[str, Any]:
        settings = get_settings()

        # 1. Extract atomic verifiable claims
        claims = await self._extract_claims(text, settings)

        # 2. Discover external sources for top claims (Tavily/Serper first, else free public Wikipedia OSINT)
        sources: List[Dict[str, Any]] = []
        paid_search_available = bool(settings.TAVILY_API_KEY or settings.SERPER_API_KEY)
        search_errors: List[str] = []

        if paid_search_available and claims:
            for idx, claim in enumerate(claims[:3]):
                query = claim["claim_text"][:220]
                try:
                    found = await self._search_sources(query, settings)
                    for src in found:
                        src["claim_index"] = idx
                        sources.append(src)
                except Exception as exc:
                    search_errors.append(str(exc))
        elif claims:
            # Real public Wikipedia OSINT search (no paid key needed, gracefully handles offline)
            for idx, claim in enumerate(claims[:2]):
                found = await self._search_wikipedia_public(claim["claim_text"])
                for src in found:
                    src["claim_index"] = idx
                    sources.append(src)

        # 3. Evaluate claims & contradictions
        is_demo = False
        limitations: List[str] = []
        contradictions: List[str] = []

        if paid_search_available:
            if search_errors:
                limitations.append(f"Some search queries encountered errors: {'; '.join(search_errors)}")
            eval_result = await self._evaluate_claims_with_sources(claims, sources, text, context, settings)
            claims = eval_result["claims"]
            sources = eval_result["sources"]
            contradictions = eval_result["contradictions"]
            contextual_analysis = eval_result["contextual_analysis"]
            status = "completed"
        else:
            eval_result = await self._evaluate_local_and_public_sources(claims, sources, text, article_url, context, settings)
            claims = eval_result["claims"]
            sources = eval_result["sources"]
            contradictions = eval_result["contradictions"]
            contextual_analysis = eval_result["contextual_analysis"]
            if not sources:
                limitations.append(
                    "Live web search APIs (Tavily/Serper) are not configured and no public Wikipedia reference matched the query; "
                    "claim verification relied on linguistic/consistency heuristics."
                )
            else:
                limitations.append(
                    "Public Wikipedia OSINT lookup was used because Tavily/Serper web search APIs are not configured."
                )
            status = "completed" if (sources or not demo_mode) else "partial"

        if not settings.OPENAI_API_KEY:
            limitations.append(
                "Claim breakdown used deterministic sentence parsing because OPENAI_API_KEY is not configured."
            )

        return {
            "status": status,
            "is_demo": is_demo,
            "claims": claims,
            "sources": sources,
            "contradictions_found": contradictions,
            "contextual_analysis": contextual_analysis,
            "verification_limitations": limitations,
        }

    async def _extract_claims(self, text: str, settings: Any) -> List[Dict[str, Any]]:
        if settings.OPENAI_API_KEY:
            try:
                client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
                prompt = (
                    "Extract up to 5 specific, verifiable factual claims from the text below. "
                    "Ignore pure opinions. Classify each claim_type as one of: "
                    "'statistic', 'event', 'attribution', 'policy', 'scientific', 'temporal_location', 'general_fact'.\n\n"
                    f"Text:\n{text[:7000]}\n\n"
                    "Return JSON with key `claims`: array of {claim_text, claim_type}."
                )
                resp = await client.chat.completions.create(
                    model=settings.OPENAI_TEXT_MODEL,
                    response_format={"type": "json_object"},
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.1,
                    max_tokens=600,
                )
                parsed = json.loads(resp.choices[0].message.content or "{}")
                raw_claims = parsed.get("claims", [])
                if raw_claims:
                    return [
                        {
                            "claim_text": str(c.get("claim_text", "")).strip(),
                            "claim_type": str(c.get("claim_type", "general_fact")),
                            "verification_status": "unverified",
                            "confidence_level": "insufficient",
                            "supporting_notes": None,
                            "contradicting_notes": None,
                            "is_demo": False,
                        }
                        for c in raw_claims[:5]
                        if c.get("claim_text")
                    ]
            except Exception:
                pass

        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if len(s.strip()) > 20]
        selected: List[Dict[str, Any]] = []
        for s in sentences[:5]:
            has_number = bool(re.search(r"\d", s))
            ctype = "statistic" if has_number else "general_fact"
            selected.append(
                {
                    "claim_text": s[:500],
                    "claim_type": ctype,
                    "verification_status": "unverified",
                    "confidence_level": "insufficient",
                    "supporting_notes": None,
                    "contradicting_notes": None,
                    "is_demo": False,
                }
            )
        if not selected and text.strip():
            selected.append(
                {
                    "claim_text": text.strip()[:500],
                    "claim_type": "general_fact",
                    "verification_status": "unverified",
                    "confidence_level": "insufficient",
                    "supporting_notes": None,
                    "contradicting_notes": None,
                    "is_demo": False,
                }
            )
        return selected

    async def _search_wikipedia_public(self, claim_text: str) -> List[Dict[str, Any]]:
        keywords = [
            w
            for w in re.findall(r"[A-Za-z0-9]{4,}", claim_text)
            if w.lower() not in {"breaking", "according", "recorded", "share", "before", "deleted", "secretly"}
        ]
        if not keywords:
            return []
        query = " ".join(keywords[:5])
        try:
            async with httpx.AsyncClient(timeout=4.0, headers={"User-Agent": "GeoTraceAI-OSINT/2.0"}) as client:
                resp = await client.get(
                    "https://en.wikipedia.org/w/api.php",
                    params={
                        "action": "query",
                        "list": "search",
                        "srsearch": query,
                        "srlimit": 2,
                        "format": "json",
                    },
                )
                resp.raise_for_status()
                items = resp.json().get("query", {}).get("search", [])
            out: List[Dict[str, Any]] = []
            for item in items:
                title = item.get("title", "")
                slug = title.replace(" ", "_")
                snippet = re.sub(r"<[^>]+>", "", item.get("snippet", ""))
                out.append(
                    {
                        "title": f"Wikipedia: {title}",
                        "url": f"https://en.wikipedia.org/wiki/{slug}",
                        "domain": "en.wikipedia.org",
                        "published_date": (item.get("timestamp") or "")[:10] or None,
                        "stance": "contextual",
                        "reliability_note": "Retrieved via live Wikipedia public OSINT search.",
                        "snippet": snippet[:350],
                        "is_demo": False,
                    }
                )
            return out
        except Exception:
            return []

    async def _search_sources(self, query: str, settings: Any) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        if settings.TAVILY_API_KEY:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    "https://api.tavily.com/search",
                    json={
                        "api_key": settings.TAVILY_API_KEY,
                        "query": query,
                        "max_results": 4,
                        "include_answer": False,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                for item in data.get("results", []):
                    url = item.get("url", "")
                    results.append(
                        {
                            "title": item.get("title") or url,
                            "url": url,
                            "domain": urlparse(url).netloc if url else None,
                            "published_date": item.get("published_date"),
                            "stance": "neutral",
                            "reliability_note": "Retrieved via Tavily OSINT web search.",
                            "snippet": (item.get("content") or "")[:400],
                            "is_demo": False,
                        }
                    )
            return results

        if settings.SERPER_API_KEY:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    "https://google.serper.dev/search",
                    headers={"X-API-KEY": settings.SERPER_API_KEY, "Content-Type": "application/json"},
                    json={"q": query, "num": 4},
                )
                resp.raise_for_status()
                data = resp.json()
                for item in data.get("organic", []):
                    url = item.get("link", "")
                    results.append(
                        {
                            "title": item.get("title") or url,
                            "url": url,
                            "domain": urlparse(url).netloc if url else None,
                            "published_date": item.get("date"),
                            "stance": "neutral",
                            "reliability_note": "Retrieved via Serper Google Search API.",
                            "snippet": (item.get("snippet") or "")[:400],
                            "is_demo": False,
                        }
                    )
            return results
        return results

    async def _evaluate_claims_with_sources(
        self,
        claims: List[Dict[str, Any]],
        sources: List[Dict[str, Any]],
        text: str,
        context: Optional[str],
        settings: Any,
    ) -> Dict[str, Any]:
        if settings.OPENAI_API_KEY and sources:
            try:
                client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
                prompt = (
                    "Evaluate the extracted claims strictly against the retrieved search sources below. "
                    "Never invent external facts not present in the sources. Explain conclusions in simple, clear English.\n\n"
                    f"Submitted text summary: {text[:1500]}\n"
                    f"Context: {context or 'None'}\n"
                    f"Claims: {json.dumps(claims)}\n"
                    f"Sources: {json.dumps(sources)}\n\n"
                    "Return JSON with:\n"
                    "- claims: array matching input order with verification_status ('supported'|'contradicted'|'mixed'|'unverified'), "
                    "confidence_level ('high'|'moderate'|'low'|'insufficient'), supporting_notes, contradicting_notes\n"
                    "- source_stances: array of stance strings ('supporting'|'contradicting'|'contextual'|'neutral') matching sources order\n"
                    "- contradictions: array of contradiction strings\n"
                    "- contextual_analysis: concise plain-English paragraph."
                )
                resp = await client.chat.completions.create(
                    model=settings.OPENAI_TEXT_MODEL,
                    response_format={"type": "json_object"},
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.1,
                    max_tokens=900,
                )
                parsed = json.loads(resp.choices[0].message.content or "{}")
                eval_claims = parsed.get("claims", [])
                for i, c in enumerate(claims):
                    if i < len(eval_claims):
                        ec = eval_claims[i]
                        c["verification_status"] = ec.get("verification_status", "unverified")
                        c["confidence_level"] = ec.get("confidence_level", "low")
                        c["supporting_notes"] = ec.get("supporting_notes")
                        c["contradicting_notes"] = ec.get("contradicting_notes")
                stances = parsed.get("source_stances", [])
                for i, s in enumerate(sources):
                    if i < len(stances):
                        s["stance"] = stances[i]
                return {
                    "claims": claims,
                    "sources": sources,
                    "contradictions": parsed.get("contradictions", []),
                    "contextual_analysis": parsed.get(
                        "contextual_analysis",
                        "Claims compared against retrieved live OSINT web sources.",
                    ),
                }
            except Exception:
                pass

        return {
            "claims": claims,
            "sources": sources,
            "contradictions": [],
            "contextual_analysis": (
                f"Retrieved {len(sources)} external web source(s) for {len(claims)} extracted claim(s). "
                "Review the linked articles to confirm specific numbers and quotes."
            ),
        }

    async def _evaluate_local_and_public_sources(
        self,
        claims: List[Dict[str, Any]],
        sources: List[Dict[str, Any]],
        text: str,
        article_url: Optional[str],
        context: Optional[str],
        settings: Any,
    ) -> Dict[str, Any]:
        if settings.OPENAI_API_KEY and sources:
            return await self._evaluate_claims_with_sources(claims, sources, text, context, settings)

        lower_text = text.lower()
        suspicious_phrases = [
            p
            for p in (
                "100% proven",
                "miracle cure",
                "secretly banned",
                "share before deleted",
                "shocking truth",
                "doctors don't want",
            )
            if p in lower_text
        ]
        contradictions: List[str] = []

        for idx, c in enumerate(claims):
            c_lower = c["claim_text"].lower()
            has_clickbait = any(p in c_lower for p in suspicious_phrases)
            if has_clickbait:
                c["verification_status"] = "contradicted"
                c["confidence_level"] = "moderate"
                c["contradicting_notes"] = (
                    "This statement uses sensational, absolute phrasing ('100% proven', 'miracle cure', or 'secretly banned') "
                    "without naming verifiable scientific studies or official records—a strong red flag for misinformation."
                )
                contradictions.append(
                    f"Claim #{idx + 1} uses unsubstantiated sensationalist language without primary evidence."
                )
            elif any(s.get("claim_index") == idx for s in sources):
                c["verification_status"] = "unverified"
                c["confidence_level"] = "low"
                c["supporting_notes"] = (
                    "Related background information was found on Wikipedia; review the linked reference to verify exact details."
                )
            else:
                c["verification_status"] = "unverified"
                c["confidence_level"] = "insufficient"
                c["supporting_notes"] = (
                    "No primary official source was available locally to confirm or disprove this specific claim."
                )

        if article_url and not any(s.get("url") == article_url for s in sources):
            sources.insert(
                0,
                {
                    "claim_index": 0 if claims else None,
                    "title": f"Submitted Article Source ({urlparse(article_url).netloc})",
                    "url": article_url,
                    "domain": urlparse(article_url).netloc,
                    "published_date": None,
                    "stance": "contextual",
                    "reliability_note": "Original URL submitted by the user for verification.",
                    "snippet": text[:240],
                    "is_demo": False,
                },
            )

        if contradictions:
            summary = (
                "We broke the text into individual factual statements and flagged sensationalist, unverified phrasing "
                "commonly associated with viral misinformation."
            )
        elif sources:
            summary = (
                f"We extracted {len(claims)} key statement(s) and found {len(sources)} public reference link(s) for background cross-checking."
            )
        else:
            summary = (
                f"We extracted {len(claims)} factual statement(s) from the text. Live web fact-check APIs (Tavily/Serper) are not configured, "
                "so check primary news or official records for independent confirmation."
            )

        return {
            "claims": claims,
            "sources": sources,
            "contradictions": contradictions,
            "contextual_analysis": summary,
        }
