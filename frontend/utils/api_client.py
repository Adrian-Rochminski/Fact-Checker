import requests
import os
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class DjangoAPIClient:
    """Client for communication with Django backend"""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or os.getenv('DJANGO_API_URL', 'http://localhost:8000/api/')
        self.timeout = 3600  

    def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None, params: Optional[Dict] = None) -> \
    Dict[str, Any]:
        """Make HTTP request to Django API"""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        try:
            response = requests.request(method=method, url=url, json=data, params=params, timeout=self.timeout)
            response.raise_for_status()
            return {"success": True, "data": response.json(), "status_code": response.status_code}
        except requests.exceptions.Timeout:
            return {"success": False, "error": "Request timeout", "status_code": 408}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Cannot connect to backend. Is Django running?", "status_code": 503}
        except requests.exceptions.HTTPError as e:
            error_data = e.response.json() if e.response.content else {}
            return {"success": False, "error": error_data.get('error', str(e)), "status_code": e.response.status_code,
                    "details": error_data}
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            return {"success": False, "error": str(e), "status_code": 500}

    def health_check(self) -> Dict[str, Any]:
        """Check if backend is healthy"""
        return self._make_request('GET', '/health/')

    def add_article(self, content: str, title: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Add single article to knowledge base"""

        return self._make_request('POST', '/review-article/')

    def add_articles_batch(self, articles: list) -> Dict[str, Any]:
        """Add multiple articles at once"""
        data = {"articles": articles}
        return self._make_request('POST', '/articles/batch/', data=data)

    def verify_claim(self, claim: str, context: Optional[str] = None, priority: int = 0) -> Dict[str, Any]:
        """Verify a fact claim"""
        data = {"claim": claim, "context": context, "priority": priority}
        return self._make_request('POST', '/fact-check/', data=data)

    def get_fact_check_result(self, request_id: int) -> Dict[str, Any]:
        """Get fact check result by ID"""
        return self._make_request('GET', f'/fact-check/{request_id}/')

    def get_all_fact_checks(self) -> Dict[str, Any]:
        """Get list of all fact checks"""
        return self._make_request('GET', '/fact-check/')

    def search_knowledge_base(self, query: str, top_k: int = 5, threshold: float = 0.7,
                              category: Optional[str] = None) -> Dict[str, Any]:
        """Search in knowledge base"""
        data = {"query": query, "top_k": top_k, "threshold": threshold}
        if category:
            data["category"] = category
        return self._make_request('POST', '/knowledge-base/search/', data=data)

    def check_article(self, url: str) -> Dict[str, Any]:
        """Extract and analyze article from URL"""
        data = {"url": url}
        return self._make_request('POST', '/review-article/', data=data)
    
    def check_article_test(self, claim: str) -> Dict[str, Any]:
        data = {"claim": claim}
        return self._make_request('POST', '/review-article-test/', data=data)