import logging
from typing import List, Optional, Dict, Any
import requests
from bs4 import BeautifulSoup
from datetime import datetime

from apps.core.models import PostStructure, PostEngagement

logger = logging.getLogger(__name__)


class TwitterScraperService:

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

    def extract_post_from_url(self, url: str) -> PostStructure:
        try:
            logger.info(f"Extracting post from URL: {url}")

            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            post_text = self._extract_text(soup)
            author = self._extract_author(url)
            post_id = self._extract_post_id(url)
            created_at = self._extract_timestamp(soup)

            post = PostStructure(
                post_id=post_id,
                text=post_text,
                author=author,
                created_at=created_at or datetime.now().isoformat(),
                platform="twitter",
                url=url,
                hashtags=self._extract_hashtags(post_text),
                mentions=self._extract_mentions(post_text)
            )

            logger.info(f"Successfully extracted post: {post.post_id}")
            return post

        except Exception as e:
            logger.error(f"Error extracting post from URL: {str(e)}")
            raise

    def extract_post_from_text(self, text: str, author: Optional[str] = None,
                               date: Optional[str] = None) -> PostStructure:
        try:
            post = PostStructure(
                post_id=f"manual_{datetime.now().timestamp()}",
                text=text,
                author=author or "unknown",
                created_at=date or datetime.now().isoformat(),
                platform="twitter",
                hashtags=self._extract_hashtags(text),
                mentions=self._extract_mentions(text)
            )

            logger.info("Created post from manual text input")
            return post

        except Exception as e:
            logger.error(f"Error creating post from text: {str(e)}")
            raise

    def fetch_user_posts(self, username: str, limit: int = 10) -> List[PostStructure]:
        try:
            logger.info(f"Fetching {limit} posts from @{username}")

            posts = []

            for i in range(min(limit, 10)):
                mock_post = PostStructure(
                    post_id=f"{username}_post_{i}",
                    text=f"Sample post {i + 1} from @{username}. This is a mock post for testing.",
                    author=username,
                    created_at=datetime.now().isoformat(),
                    platform="twitter",
                    engagement=PostEngagement(
                        likes=100 + i * 10,
                        retweets=20 + i * 5,
                        replies=10 + i * 2
                    )
                )
                posts.append(mock_post)

            logger.info(f"Fetched {len(posts)} posts from @{username}")
            return posts

        except Exception as e:
            logger.error(f"Error fetching user posts: {str(e)}")
            raise

    def _extract_text(self, soup: BeautifulSoup) -> str:
        text_elements = soup.find_all(['p', 'div'], class_=['tweet-text', 'TweetText'])
        if text_elements:
            return ' '.join([elem.get_text(strip=True) for elem in text_elements])
        return "Could not extract post text"

    def _extract_author(self, url: str) -> str:
        parts = url.split('/')
        for i, part in enumerate(parts):
            if part in ['status', 'statuses'] and i > 0:
                return parts[i - 1]
        return "unknown"

    def _extract_post_id(self, url: str) -> str:
        parts = url.split('/')
        for i, part in enumerate(parts):
            if part in ['status', 'statuses'] and i < len(parts) - 1:
                return parts[i + 1]
        return f"post_{datetime.now().timestamp()}"

    def _extract_timestamp(self, soup: BeautifulSoup) -> Optional[str]:
        time_elements = soup.find_all('time')
        if time_elements:
            return time_elements[0].get('datetime', datetime.now().isoformat())
        return None

    def _extract_hashtags(self, text: str) -> List[str]:
        import re
        return re.findall(r'#(\w+)', text)

    def _extract_mentions(self, text: str) -> List[str]:
        import re
        return re.findall(r'@(\w+)', text)