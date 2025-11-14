from typing import List
from langchain.tools import Tool
from .agent import BaseAgent
import json
import logging
import requests
from bs4 import BeautifulSoup
import re
logger = logging.getLogger(__name__)


class WebSearchAgent(BaseAgent):
    """Agent specialized in searching the web for information"""

    def get_instruction_file(self) -> str:
        return "web_search"

    def get_default_instructions(self) -> str:
        return """You are a Web Search Specialist.

        Your role is to find relevant information on the internet to verify claims.
        
        SEARCH STRATEGY:
        1. Identify key terms from the statement
        2. Search for recent, credible sources
        3. Prioritize official sources and reputable news
        4. Cross-reference multiple sources
        5. Note publication dates
        
        EVALUATION:
        - Assess source credibility
        - Check for bias
        - Verify author credentials
        - Look for primary sources
        
        OUTPUT: Structured information about found sources with URLs, excerpts, and credibility assessment."""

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
        try:
            from ddgs import DDGS

            logger.info(f"Searching web for: {query}")

            ddgs = DDGS()
            results = list(ddgs.text(query, max_results=5))

            if not results:
                return json.dumps({"message": "No results found", "results": []})

            formatted_results = []
            for idx, result in enumerate(results):
                formatted_results.append({
                    "title": result.get('title', ''),
                    "url": result.get('href', ''),
                    "snippet": result.get('body', ''),
                    "position": idx + 1
                })

            logger.info(f"Found {len(formatted_results)} web results")
            return json.dumps({"results": formatted_results}, indent=2)

        except ImportError:
            logger.warning("duckduckgo_search not installed, using mock results")
            return self._mock_search(query)
        except Exception as e:
            logger.error(f"Web search error: {str(e)}")
            return json.dumps({"error": str(e), "results": []})

    def _mock_search(self, query: str) -> str:
        mock_results = [
            {
                "title": f"Information about: {query}",
                "url": "https://example.com/article1",
                "snippet": f"This article discusses {query} and provides detailed information...",
                "position": 1
            },
            {
                "title": f"Facts regarding {query}",
                "url": "https://example.com/article2",
                "snippet": f"According to research, {query} has been verified by multiple sources...",
                "position": 2
            }
        ]
        return json.dumps({"results": mock_results, "note": "Mock data"}, indent=2)

    def _assess_credibility(self, url: str) -> str:
        """Assess source credibility based on domain"""
        credible_domains = [
            '.gov', '.edu', '.org',
            'reuters.com', 'apnews.com', 'bbc.com',
            'nature.com', 'science.org', 'who.int',
            'un.org', 'wikipedia.org'
        ]

        suspicious_domains = [
            'blogspot.com', 'wordpress.com',
            'medium.com'
        ]

        url_lower = url.lower()

        if any(domain in url_lower for domain in credible_domains):
            return json.dumps({
                "url": url,
                "credibility": "high",
                "reason": "Recognized credible domain"
            })
        elif any(domain in url_lower for domain in suspicious_domains):
            return json.dumps({
                "url": url,
                "credibility": "medium",
                "reason": "Personal blog or user-generated content"
            })
        else:
            return json.dumps({
                "url": url,
                "credibility": "unknown",
                "reason": "Domain not in credibility database"
            })

    def _scrape_content(self, url: str) -> str:
        try:
            logger.info(f"Scraping content from: {url}")

            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }

            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')

            for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
                element.decompose()

            paragraphs = soup.find_all('p')
            content = ' '.join([p.get_text().strip() for p in paragraphs if len(p.get_text().strip()) > 50])

            if len(content) > 5000:
                content = content[:5000]

            logger.info(f"Scraped {len(content)} characters")
            return content

        except Exception as e:
            logger.error(f"Scraping error for {url}: {str(e)}")
            return ""
    def search(self, statement: str) -> List[dict]:
        result = self.run(f"Search for information to verify: {statement}")

        if result['success']:
            try:
                output = result['output']

                output = output.strip()
                if output.startswith('```json'):
                    output = output[7:]
                if output.startswith('```'):
                    output = output[3:]
                if output.endswith('```'):
                    output = output[:-3]
                output = output.strip()

                json_match = re.search(r'\{[\s\S]*\}', output)
                if json_match:
                    output = json_match.group(0)

                data = json.loads(output)
                results = data.get('results', [])

                for result_item in results:
                    url = result_item.get('url', '')
                    if url and url.startswith('http'):
                        content = self._scrape_content(url)
                        result_item['content'] = content
                    else:
                        result_item['content'] = ""

                logger.info(f"Successfully parsed {len(results)} search results with content")
                return results

            except json.JSONDecodeError as e:
                logger.error(f"JSON decode error: {str(e)}")
                logger.error(f"Output was: {result['output'][:500]}")
                return []
            except Exception as e:
                logger.error(f"Failed to parse search results: {str(e)}")
                return []

        logger.error("Search agent run was not successful")
        return []