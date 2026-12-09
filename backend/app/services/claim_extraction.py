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
            # DNS resolution may fail in offline environments; allow httpx to report clean error
            pass
        return True, None
    except Exception as exc:
        return False, str(exc)


class ClaimExtractionService:
    """
    Independent Claim Extraction, Article Fetching, and OSINT Source Discovery Service.
    Integrates Tavily or Serper for web source discovery and OpenAI for structured claim decomposition.
    """

    async def fetch_article_url(self, article_url: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        safe, err = _is_safe_public_url(article_url)
        if not safe:
            return None, None, f"Blocked URL: {err}"

        try:
            async with httpx.AsyncClient(
                timeout=12.0,
                follow_redirects=True,
                headers={"User-Agent": "DigitalDetectiveOSINT/1.0 (+verification-research)"},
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

        # 2. Discover external sources for top claims
        sources: List[Dict[str, Any]] = []
        search_available = bool(settings.TAVILY_API_KEY or settings.SERPER_API_KEY)
        search_errors: List[str] = []

        if search_available and claims:
            for idx, claim in enumerate(claims[:3]):
                query = claim["claim_text"][:220]
                try:
                    found = await self._search_sources(query, settings)
                    for src in found:
                        src["claim_index"] = idx
                        sources.append(src)
                except Exception as exc:
                    search_errors.append(str(exc))

        # 3. Contextual & contradiction evaluation
        is_demo = False
        limitations: List[str] = []
        contradictions: List[str] = []

        if not search_available:
            if not demo_mode:
                limitations.append(
                    "External OSINT web source discovery could not be performed because neither TAVILY_API_KEY nor SERPER_API_KEY is configured."
                )
                for c in claims:
                    c["verification_status"] = "unavailable"
                    c["confidence_level"] = "insufficient"
                    c["supporting_notes"] = "No external search API configured to cross-check this claim."
                contextual_analysis = (
                    "Claims were extracted from the submitted text, but independent web corroboration "
                    "could not run without TAVILY_API_KEY or SERPER_API_KEY."
                )
                status = "partial"
            else:
                is_demo = True
                demo_bundle = self._demo_sources_and_verification(claims, text, article_url)
                claims = demo_bundle["claims"]
                sources = demo_bundle["sources"]
                contradictions = demo_bundle["contradictions"]
                contextual_analysis = demo_bundle["contextual_analysis"]
                limitations.append(
                    "DEMO DATA: Simulated source cross-checking was used because TAVILY_API_KEY / SERPER_API_KEY are not configured. Do not treat simulated URLs as real evidence."
                )
                status = "completed"
        else:
            if search_errors:
                limitations.append(f"Some search queries encountered errors: {'; '.join(search_errors)}")
            eval_result = await self._evaluate_claims_with_sources(claims, sources, text, context, settings)
            claims = eval_result["claims"]
            sources = eval_result["sources"]
            contradictions = eval_result["contradictions"]
            contextual_analysis = eval_result["contextual_analysis"]
            status = "completed"

        if not settings.OPENAI_API_KEY:
            limitations.append(
                "Claim segmentation used deterministic sentence heuristics because OPENAI_API_KEY is not configured."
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

        # Deterministic heuristic claim extractor (real text parsing, never fabricated)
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
                    "Never invent external facts not present in the sources.\n\n"
                    f"Submitted text summary: {text[:1500]}\n"
                    f"Context: {context or 'None'}\n"
                    f"Claims: {json.dumps(claims)}\n"
                    f"Sources: {json.dumps(sources)}\n\n"
                    "Return JSON with:\n"
                    "- claims: array matching input order with verification_status ('supported'|'contradicted'|'mixed'|'unverified'), "
                    "confidence_level ('high'|'moderate'|'low'|'insufficient'), supporting_notes, contradicting_notes\n"
                    "- source_stances: array of stance strings ('supporting'|'contradicting'|'contextual'|'neutral') matching sources order\n"
                    "- contradictions: array of contradiction strings\n"
                    "- contextual_analysis: concise paragraph."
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
                "Configure OPENAI_API_KEY for automated stance classification across retrieved snippets."
            ),
        }

    def _demo_sources_and_verification(
        self,
        claims: List[Dict[str, Any]],
        text: str,
        article_url: Optional[str],
    ) -> Dict[str, Any]:
        lower_text = text.lower()
        suspicious_markers = any(
            k in lower_text
            for k in ("100% proven", "miracle cure", "secretly banned", "breaking:", "share before deleted", "shocking truth")
        )
        sources: List[Dict[str, Any]] = []
        contradictions: List[str] = []

        for idx, c in enumerate(claims):
            if suspicious_markers and idx == 0:
                c["verification_status"] = "contradicted"
                c["confidence_level"] = "moderate"
                c["contradicting_notes"] = (
                    "DEMO DATA: Sensationalist phrasing and unsubstantiated absolute claim flagged by demo fact-check rule."
                )
                contradictions.append(
                    f"[DEMO DATA] Claim '{c['claim_text'][:90]}...' conflicts with standard reference guidance in demo corpus."
                )
                stance = "contradicting"
            else:
                c["verification_status"] = "unverified"
                c["confidence_level"] = "low"
                c["supporting_notes"] = "DEMO DATA: Placeholder source linkage only (no live search API key)."
                stance = "contextual"

            sources.append(
                {
                    "claim_index": idx,
                    "title": f"[DEMO DATA] Simulated Reference Check for Claim #{idx + 1}",
                    "url": article_url or "https://example.org/demo-osint-source",
                    "domain": urlparse(article_url).netloc if article_url else "example.org",
                    "published_date": "2025-01-15",
                    "stance": stance,
                    "reliability_note": "DEMO DATA: Simulated source entry generated because Tavily/Serper keys are unconfigured.",
                    "snippet": "Simulated verification snippet. Configure TAVILY_API_KEY or SERPER_API_KEY for live source discovery.",
                    "is_demo": True,
                }
            )

        return {
            "claims": claims,
            "sources": sources,
            "contradictions": contradictions,
            "contextual_analysis": (
                "DEMO DATA: Claim decomposition ran on the submitted text, and simulated reference sources were attached "
                "because live search APIs (Tavily/Serper) are not configured."
            ),
        }
