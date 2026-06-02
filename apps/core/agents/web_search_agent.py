from typing import List
from langchain_core.tools import Tool
from .agent import BaseAgent
import json
import logging
import requests
from bs4 import BeautifulSoup
import re
from django.conf import settings

logger = logging.getLogger(__name__)

# Options: "tavily" | "ddgs_enhanced" | "serper"
WEB_SEARCH_STRATEGY = "ddgs_enhanced"


class WebSearchAgent(BaseAgent):

    def get_instruction_file(self) -> str:
        return "web_search"

    def get_default_instructions(self) -> str:
        return """You are a Web Search Specialist.
        Your role is to find relevant information on the internet to verify claims.
        OUTPUT: Structured JSON with found sources, URLs, excerpts, and credibility assessment."""

    def _init_tools(self) -> List[Tool]:
        return [
            Tool(
                name="search_web",
                func=self._search_web,
                description="Search the web for information about a statement. Returns list of relevant sources with URLs and excerpts."
            ),
            Tool(
                name="assess_source_credibility",
                func=self._assess_credibility,
                description="Assess the credibility of a source URL"
            )
        ]

    def _search_web(self, query: str) -> str:
        logger.info(f"[{WEB_SEARCH_STRATEGY}] Searching web for: {query}")
        if WEB_SEARCH_STRATEGY == "tavily":
            return self._search_tavily(query)
        elif WEB_SEARCH_STRATEGY == "ddgs_enhanced":
            return self._search_ddgs_enhanced(query)
        elif WEB_SEARCH_STRATEGY == "serper":
            return self._search_serper(query)
        else:
            raise ValueError(f"Unknown WEB_SEARCH_STRATEGY: {WEB_SEARCH_STRATEGY}")

    def _search_tavily(self, query: str) -> str:
        try:
            from tavily import TavilyClient
            client = TavilyClient(api_key=settings.TAVILY_API_KEY)
            response = client.search(
                query=query,
                search_depth="advanced",
                max_results=5,
                include_raw_content=False,
            )
            results = [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "snippet": r.get("content", ""),
                    "score": r.get("score", 0),
                }
                for r in response.get("results", [])
            ]
            logger.info(f"Tavily returned {len(results)} results")
            return json.dumps({"results": results}, indent=2)
        except Exception as e:
            logger.error(f"Tavily search error: {e}")
            return json.dumps({"error": str(e), "results": []})

    def _search_ddgs_enhanced(self, query: str) -> str:
        try:
            from ddgs import DDGS

            # Two variants: base query + news site restriction
            queries = [
                query,
                f"{query} site:reuters.com OR site:apnews.com OR site:bbc.com OR site:theguardian.com",
            ]

            seen_urls = set()
            all_results = []

            ddgs = DDGS()
            for q in queries:
                try:
                    hits = list(ddgs.text(q, max_results=5))
                    for r in hits:
                        url = r.get("href", "")
                        if url and url not in seen_urls:
                            seen_urls.add(url)
                            all_results.append({
                                "title": r.get("title", ""),
                                "url": url,
                                "snippet": r.get("body", ""),
                                "query_variant": q,
                            })
                except Exception as e:
                    logger.warning(f"DDGS query failed for '{q}': {e}")

            # No scraping here — content is fetched after relevance filtering in services.py
            logger.info(f"DDGS returned {len(all_results)} results")
            return json.dumps({"results": all_results[:15]}, indent=2)

        except ImportError:
            logger.error("ddgs package not installed")
            return json.dumps({"error": "ddgs not installed", "results": []})
        except Exception as e:
            logger.error(f"DDGS search error: {e}")
            return json.dumps({"error": str(e), "results": []})

    def _search_serper(self, query: str) -> str:
        try:
            response = requests.post(
                "https://google.serper.dev/search",
                headers={
                    "X-API-KEY": settings.SERPER_API_KEY,
                    "Content-Type": "application/json",
                },
                json={"q": query, "num": 10},
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()

            results = [
                {
                    "title": r.get("title", ""),
                    "url": r.get("link", ""),
                    "snippet": r.get("snippet", ""),
                    "position": r.get("position", idx + 1),
                }
                for idx, r in enumerate(data.get("organic", []))
            ]

            if "knowledgeGraph" in data:
                kg = data["knowledgeGraph"]
                results.insert(0, {
                    "title": kg.get("title", ""),
                    "url": kg.get("website", ""),
                    "snippet": kg.get("description", ""),
                    "position": 0,
                    "source": "knowledge_graph",
                })

            logger.info(f"Serper returned {len(results)} results")
            return json.dumps({"results": results}, indent=2)

        except Exception as e:
            logger.error(f"Serper search error: {e}")
            return json.dumps({"error": str(e), "results": []})

    def _assess_credibility(self, url: str) -> str:
        credible_domains = ['.gov', '.edu', '.org', 'reuters.com', 'apnews.com',
                            'bbc.com', 'nature.com', 'who.int', 'un.org', 'wikipedia.org']
        suspicious_domains = ['blogspot.com', 'wordpress.com']
        url_lower = url.lower()

        if any(d in url_lower for d in credible_domains):
            credibility, reason = "high", "Recognized credible domain"
        elif any(d in url_lower for d in suspicious_domains):
            credibility, reason = "medium", "Personal blog or user-generated content"
        else:
            credibility, reason = "unknown", "Domain not in credibility database"

        return json.dumps({"url": url, "credibility": credibility, "reason": reason})

    def _scrape_content(self, url: str) -> str:
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            for el in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
                el.decompose()
            content = ' '.join(
                p.get_text().strip() for p in soup.find_all('p') if len(p.get_text().strip()) > 50
            )
            return content[:5000]
        except Exception as e:
            logger.warning(f"Scrape failed for {url}: {e}")
            return ""

    def search(self, statement: str) -> List[dict]:
        result = self.run(f"Search for information to verify: {statement}")

        if result['success']:
            try:
                output = result['output'].strip()
                for marker in ('```json', '```'):
                    if output.startswith(marker):
                        output = output[len(marker):]
                if output.endswith('```'):
                    output = output[:-3]
                output = output.strip()

                json_match = re.search(r'\{[\s\S]*\}', output)
                if json_match:
                    output = json_match.group(0)

                data = json.loads(output)
                results = data.get('results', [])

                if WEB_SEARCH_STRATEGY not in ("tavily", "ddgs_enhanced"):
                    for item in results:
                        if not item.get('content') and item.get('url', '').startswith('http'):
                            item['content'] = self._scrape_content(item['url'])

                logger.info(f"Parsed {len(results)} search results")
                return results

            except Exception as e:
                logger.error(f"Failed to parse search results: {e}")
                return []

        logger.error("Search agent run was not successful")
        return []