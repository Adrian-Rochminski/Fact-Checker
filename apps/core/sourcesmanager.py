import json
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class TrustedSourcesManager:

    def __init__(self, json_file: str = "sources.json"):
        self.json_file = Path(__file__).parent / 'sources' / json_file
        self.json_file.parent.mkdir(parents=True, exist_ok=True)

        if not self.json_file.exists():
            self._init_default_sources()

    def _init_default_sources(self):
        default_sources = [
            {
                "name": "snopes",
                "display_name": "Snopes",
                "base_url": "https://www.snopes.com",
                "search_url": "https://www.snopes.com/?s={query}",
                "credibility": "very_high",
                "source_type": "fact_checker",
                "country": "United States",
                "language": "en",
                "is_active": True,
                "description": "Fact-checking website",
                "created_at": datetime.now().isoformat()
            },
            {
                "name": "reuters",
                "display_name": "Reuters",
                "base_url": "https://www.reuters.com",
                "search_url": "https://www.reuters.com/site-search/?query={query}",
                "credibility": "high",
                "source_type": "news",
                "country": "United Kingdom",
                "language": "en",
                "is_active": True,
                "description": "International news organization",
                "created_at": datetime.now().isoformat()
            },
        ]
        self._save(default_sources)
        logger.info(f"Created default sources file: {self.json_file}")

    def _load(self) -> List[Dict]:
        try:
            with open(self.json_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading JSON: {str(e)}")
            return []

    def _save(self, sources: List[Dict]):
        try:
            with open(self.json_file, 'w', encoding='utf-8') as f:
                json.dump(sources, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved {len(sources)} sources to {self.json_file}")
        except Exception as e:
            logger.error(f"Error saving JSON: {str(e)}")

    def get_all(self) -> List[Dict]:
        return self._load()

    def get_active(self) -> List[Dict]:
        sources = self._load()
        return [s for s in sources if s.get('is_active', True)]

    def get_by_name(self, name: str) -> Optional[Dict]:
        sources = self._load()
        for source in sources:
            if source['name'] == name:
                return source
        return None

    def add(self, source: Dict) -> bool:
        sources = self._load()
        if any(s['name'] == source['name'] for s in sources):
            logger.warning(f"Source '{source['name']}' already exists")
            return False

        source['is_active'] = source.get('is_active', True)
        source['created_at'] = datetime.now().isoformat()

        sources.append(source)
        self._save(sources)
        logger.info(f"Added source: {source['name']}")
        return True

    def update(self, name: str, updates: Dict) -> bool:
        sources = self._load()

        for source in sources:
            if source['name'] == name:
                source.update(updates)
                source['updated_at'] = datetime.now().isoformat()
                self._save(sources)
                logger.info(f"Updated source: {name}")
                return True

        logger.warning(f"Source '{name}' not found")
        return False

    def delete(self, name: str) -> bool:
        sources = self._load()
        initial_count = len(sources)

        sources = [s for s in sources if s['name'] != name]

        if len(sources) < initial_count:
            self._save(sources)
            logger.info(f"Deleted source: {name}")
            return True

        logger.warning(f"Source '{name}' not found")
        return False

    def activate(self, name: str) -> bool:
        return self.update(name, {'is_active': True})

    def deactivate(self, name: str) -> bool:
        return self.update(name, {'is_active': False})
