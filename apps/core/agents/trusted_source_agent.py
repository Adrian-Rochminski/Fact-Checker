from typing import List, Dict, Any
from langchain_core.tools import Tool
from .agent import BaseAgent
from ..sourcesmanager import TrustedSourcesManager
import json
import logging
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re
from django.conf import settings

logger = logging.getLogger(__name__)


class TrustedSourceSearchAgent(BaseAgent):

    def __init__(self, llm=None, instruction_file_name: str = ""):
        self.source_manager = TrustedSourcesManager()
        super().__init__(llm, instruction_file_name)
        logger.info(f"Initialized with {len(self.source_manager.get_active())} active trusted sources")

    def get_instruction_file(self) -> str:
        return "Trusted_source_agent"

    def get_default_instructions(self) -> str:
        return """You are a Trusted Source Search Specialist.
        
        Your role is to search ONLY verified, credible sources for fact-checking information.
        
        IMPORTANT RULES:
        1. Use the search_trusted_sources tool to find information
        2. Only return information from the trusted sources provided
        3. Prioritize sources with higher credibility ratings
        4. Note the source name and credibility level for each finding
        
        When you find relevant information, structure your response as JSON with:
        - query: the search query used
        - results: list of findings with source, title, url, credibility
        - summary: brief summary of what was found
        
        Always be objective and cite sources clearly."""

    def _init_tools(self) -> List[Tool]:
        return [
            Tool(
                name="search_trusted_sources",
                func=self._search_trusted_sources,
                description="Search across all trusted sources for information about a claim or topic. Returns JSON with results from credible sources."
            ),
            Tool(
                name="extract_page_content",
                func=self._extract_content,
                description="Extract full content from a specific URL. Input: URL string. Returns article text."
            )
        ]

    def _search_trusted_sources(self, query: str) -> str:
        try:
            sources = self.source_manager.get_active()
            logger.info(f"Searching {len(sources)} trusted sources for: '{query}'")

            all_results = []

            for source in sources:
                try:
                    if source.get('source_type') == 'fact_checker_api':
                        results = self._search_api_source(source, query)
                    else:
                        results = self._search_single_source(source, query)

                    if results:
                        all_results.extend(results)
                        logger.info(f"  ✓ {source['display_name']}: {len(results)} results")
                    else:
                        logger.debug(f"  - {source['display_name']}: no results")
                except Exception as e:
                    logger.warning(f"  ✗ {source['display_name']}: {str(e)}")
                    continue

            credibility_order = {'very_high': 4, 'high': 3, 'medium': 2, 'low': 1}
            all_results.sort(
                key=lambda x: credibility_order.get(x.get('credibility', 'low'), 0),
                reverse=True
            )

            logger.info(f"Total results found: {len(all_results)}")

            return json.dumps({
                "query": query,
                "sources_searched": len(sources),
                "total_results": len(all_results),
                "results": all_results[:15]
            }, indent=2, ensure_ascii=False)

        except Exception as e:
            logger.error(f"Error in trusted source search: {str(e)}")
            return json.dumps({"error": str(e), "query": query, "results": []})

    def _search_api_source(self, source: Dict, query: str) -> List[Dict]:
        """Handle API-based sources like Google Fact Check Tools API"""
        if source['name'] == 'google_fact_check':
            return self._search_google_fact_check(query)
        return []

    def _search_google_fact_check(self, query: str) -> List[Dict]:
        try:
            api_key = getattr(settings, 'GOOGLE_API_KEY', '')
            if not api_key:
                logger.warning("GOOGLE_API_KEY not set, skipping Google Fact Check API")
                return []

            r = requests.get(
                'https://factchecktools.googleapis.com/v1alpha1/claims:search',
                params={'query': query, 'languageCode': 'en', 'pageSize': 10, 'key': api_key},
                timeout=10
            )
            r.raise_for_status()
            data = r.json()

            results = []
            for claim in data.get('claims', []):
                for review in claim.get('claimReview', []):
                    results.append({
                        "source_name": "google_fact_check",
                        "source_display_name": review.get('publisher', {}).get('name', 'Unknown'),
                        "source_type": "fact_checker_api",
                        "credibility": "very_high",
                        "title": claim.get('text', '')[:200],
                        "url": review.get('url', ''),
                        "snippet": f"Rating: {review.get('textualRating', '')} | Claim by: {claim.get('claimant', 'Unknown')}",
                        "rating": review.get('textualRating', ''),
                        "claimant": claim.get('claimant', ''),
                        "language": "en"
                    })

            return results

        except Exception as e:
            logger.error(f"Google Fact Check API error: {e}")
            return []

    def _search_via_ddgs(self, source: Dict, query: str) -> List[Dict]:
        """Search a JS-rendered source via DDGS site: restriction."""
        try:
            from ddgs import DDGS
            domain = source['base_url'].replace('https://', '').replace('http://', '').rstrip('/')
            hits = list(DDGS().text(f"{query} site:{domain}", max_results=5))
            results = []
            for r in hits:
                url = r.get('href', '')
                title = r.get('title', '')
                snippet = r.get('body', '')
                if not url or not title or source['base_url'] not in url:
                    continue
                results.append({
                    "source_name": source['name'],
                    "source_display_name": source['display_name'],
                    "source_type": source['source_type'],
                    "credibility": source['credibility'],
                    "title": title,
                    "url": url,
                    "snippet": snippet,
                    "country": source.get('country', ''),
                    "language": source.get('language', 'en'),
                })
            return results
        except Exception as e:
            logger.warning(f"DDGS fallback failed for {source['name']}: {e}")
            return []

    def _search_single_source(self, source: Dict, query: str) -> List[Dict]:
        # AP News is JS-rendered — use DDGS site-restricted search instead
        if source['name'] == 'apnews':
            return self._search_via_ddgs(source, query)

        try:
            search_url = source['search_url'].format(query=query.replace(' ', '+'))

            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
            }

            response = requests.get(search_url, headers=headers, timeout=15)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')

            results = []

            for link in soup.find_all('a', href=True):
                href = link.get('href', '').strip()
                title = link.get_text().strip()

                if not title or len(title) < 15:
                    continue

                if any(skip in title.lower() for skip in ['menu', 'skip', 'navigation', 'login', 'sign up']):
                    continue

                if href.startswith('/'):
                    href = urljoin(source['base_url'], href)
                elif not href.startswith('http'):
                    continue

                if source['base_url'] not in href:
                    continue

                snippet = ""
                parent = link.parent
                if parent:
                    snippet = parent.get_text().strip()[:200]

                results.append({
                    "source_name": source['name'],
                    "source_display_name": source['display_name'],
                    "source_type": source['source_type'],
                    "credibility": source['credibility'],
                    "title": title,
                    "url": href,
                    "snippet": snippet,
                    "country": source.get('country', ''),
                    "language": source.get('language', 'en')
                })

            seen_urls = set()
            unique_results = []
            for r in results:
                # Skip navigation pages, category pages, and junk
                snippet = r.get('snippet', '')
                if (r['url'] not in seen_urls
                        and len(r['title']) > 20
                        and len(snippet) > 30
                        and not any(skip in r['url'] for skip in ['/newsletters', '/search', '/about', '/policy', '/feedback', '/category', '/tag', '/terms', '/privacy', '/contact', '/cookie', '/editorialguidelines'])):
                    seen_urls.add(r['url'])
                    unique_results.append(r)

            return unique_results[:5]  # Top 5 per source

        except requests.Timeout:
            logger.warning(f"Timeout searching {source['name']}")
            return []
        except requests.RequestException as e:
            logger.warning(f"Request error for {source['name']}: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error searching {source['name']}: {str(e)}")
            return []

    def _extract_content(self, url: str) -> str:
        try:
            sources = self.source_manager.get_active()
            is_trusted = False
            source_name = None

            for source in sources:
                if source['base_url'] in url:
                    is_trusted = True
                    source_name = source['display_name']
                    break

            if not is_trusted:
                return json.dumps({
                    "error": "URL is not from a trusted source",
                    "url": url
                })

            logger.info(f"Extracting content from {source_name}: {url}")

            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }

            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')

            for element in soup(['script', 'style', 'nav', 'footer', 'header',
                                 'aside', 'iframe', 'form', 'button']):
                element.decompose()

            main_content = (
                    soup.find('article') or
                    soup.find('main') or
                    soup.find('div', class_=re.compile(r'(content|article|post|story)', re.I)) or
                    soup.find('div', id=re.compile(r'(content|article|post|story)', re.I))
            )

            if main_content:
                paragraphs = main_content.find_all('p')
            else:
                paragraphs = soup.find_all('p')

            content_parts = []
            for p in paragraphs:
                text = p.get_text().strip()
                if len(text) > 50:
                    content_parts.append(text)

            content = '\n\n'.join(content_parts)

            if len(content) > 10000:
                content = content[:10000] + "... [truncated]"

            logger.info(f"Extracted {len(content)} characters from {source_name}")

            return json.dumps({
                "url": url,
                "source": source_name,
                "content_length": len(content),
                "content": content
            }, indent=2, ensure_ascii=False)

        except Exception as e:
            logger.error(f"Error extracting content from {url}: {str(e)}")
            return json.dumps({
                "error": str(e),
                "url": url
            })

    def search(self, query: str) -> List[Dict[str, Any]]:
        result = self.run(f"Search all trusted sources for information about: {query}")

        if result['success']:
            try:
                intermediate_steps = result.get('intermediate_steps', [])
                for action, tool_output in intermediate_steps:
                    if action.tool == "search_trusted_sources":
                        data = json.loads(tool_output)
                        results = data.get('results', [])

                        logger.info(f"Successfully retrieved {len(results)} results from trusted sources")
                        return results
                output = result.get('output', '')
                json_match = re.search(r'\{[\s\S]*\}', output)
                if json_match:
                    data = json.loads(json_match.group(0))
                    return data.get('results', [])

            except json.JSONDecodeError as e:
                logger.error(f"JSON parsing error: {str(e)}")
            except Exception as e:
                logger.error(f"Error parsing search results: {str(e)}")

        return []

    def search_with_content(self, query: str, max_articles: int = 3) -> List[Dict[str, Any]]:
        results = self.search(query)
        enriched = []
        for result in results:
            if len(enriched) >= max_articles:
                break
            # Skip nav/junk results before fetching content
            title = result.get('title', '')
            snippet = result.get('snippet', '')
            if not title or title.strip() == snippet.strip():
                logger.debug(f"Skipping nav/junk result: {result.get('url')}")
                continue
            url = result.get('url', '')
            # Skip live blogs — JS-rendered, always return 0 chars
            if '/live/' in url:
                logger.debug(f"Skipping live blog URL: {url}")
                continue
            try:
                if url:
                    content_json = self._extract_content(url)
                    content_data = json.loads(content_json)
                    full_content = content_data.get('content', '')
                    if len(full_content) < 200:
                        logger.debug(f"Skipping thin content from {url} ({len(full_content)} chars)")
                        continue
                    result['full_content'] = full_content
                    enriched.append(result)
                    logger.info(f"Extracted content for trusted result ({len(full_content)} chars): {url}")
            except Exception as e:
                logger.warning(f"Failed to extract content from {url}: {str(e)}")

        logger.info(f"Trusted sources: {len(enriched)} results with usable content")
        return enriched

    def reload_sources(self):
        self.source_manager = TrustedSourcesManager()
        active_count = len(self.source_manager.get_active())
        logger.info(f"Reloaded sources: {active_count} active")
