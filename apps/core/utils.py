import trafilatura
import json
from apps.core.models import ArticleCheckInput, ArticleStructure


def extract_article_from_url(data: ArticleCheckInput) -> ArticleStructure:
    url = data.url
    downloaded = trafilatura.fetch_url(url=url)
    metadata = trafilatura.extract(downloaded, include_comments=True,
                                   output_format='json', with_metadata=True)
    try:
        mapped_data = map_article_data(json.loads(metadata))
        return ArticleStructure(**mapped_data)
    except Exception as e:
        raise ValueError()


def map_article_data(extracted_data: dict) -> dict:
    mapped_data = {
        'content': extracted_data.get('text', ''),
        'title': extracted_data.get('title'),
        'author': extracted_data.get('author'),
        'source_url': extracted_data.get('source_url'),
        'published_date': extracted_data.get('date'),
        'language': extracted_data.get('language', 'pl'),
        'comments': extracted_data.get('comments'),
        'tags': extracted_data.get('tags'),
        'categories': extracted_data.get('categories')
    }
    return mapped_data