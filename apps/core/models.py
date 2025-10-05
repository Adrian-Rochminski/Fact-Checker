from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field, HttpUrl, field_validator, ConfigDict
from datetime import datetime
from enum import Enum


class VerdictEnum(str, Enum):
    TRUE = "True"
    FALSE = "false"
    PARTIALLY_TRUE = "partially_true"
    UNVERIFIABLE = "unverifiable"
    MISLEADING = "misleading"

class StatusEnum(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class CategoryEnum(str, Enum):
    POLITICS = "politics"
    SCIENCE = "science"
    HEALTH = "health"
    ECONOMY = "economy"
    TECHNOLOGY = "technology"
    SPORT = "sport"
    CULTURE = "culture"
    OTHER = "other"


class ErrorEnum(str, Enum):
    NONE = "NONE"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_INPUT = "INVALID_INPUT"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"
    INVALID_FORMAT = "INVALID_FORMAT"
    VALUE_TOO_LONG = "VALUE_TOO_LONG"
    VALUE_TOO_SHORT = "VALUE_TOO_SHORT"
    INVALID_URL = "INVALID_URL"
    INVALID_DATE = "INVALID_DATE"

    NOT_FOUND = "NOT_FOUND"
    ARTICLE_NOT_FOUND = "ARTICLE_NOT_FOUND"
    FACT_CHECK_NOT_FOUND = "FACT_CHECK_NOT_FOUND"
    DOCUMENT_NOT_FOUND = "DOCUMENT_NOT_FOUND"

    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    INVALID_TOKEN = "INVALID_TOKEN"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"

    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"
    TOO_MANY_REQUESTS = "TOO_MANY_REQUESTS"
    BATCH_SIZE_EXCEEDED = "BATCH_SIZE_EXCEEDED"

    LLM_ERROR = "LLM_ERROR"
    LLM_TIMEOUT = "LLM_TIMEOUT"
    LLM_RATE_LIMIT = "LLM_RATE_LIMIT"
    OPENAI_API_ERROR = "OPENAI_API_ERROR"
    MODEL_NOT_AVAILABLE = "MODEL_NOT_AVAILABLE"
    EMBEDDING_ERROR = "EMBEDDING_ERROR"

    AGENT_ERROR = "AGENT_ERROR"
    AGENT_TIMEOUT = "AGENT_TIMEOUT"
    AGENT_EXECUTION_FAILED = "AGENT_EXECUTION_FAILED"
    TOOL_EXECUTION_ERROR = "TOOL_EXECUTION_ERROR"
    MAX_ITERATIONS_EXCEEDED = "MAX_ITERATIONS_EXCEEDED"

    WEB_SCRAPING_ERROR = "WEB_SCRAPING_ERROR"
    WEBSITE_UNREACHABLE = "WEBSITE_UNREACHABLE"
    PARSING_ERROR = "PARSING_ERROR"
    BLOCKED_BY_WEBSITE = "BLOCKED_BY_WEBSITE"

    PROCESSING_ERROR = "PROCESSING_ERROR"
    VERIFICATION_FAILED = "VERIFICATION_FAILED"
    ANALYSIS_FAILED = "ANALYSIS_FAILED"
    SYNTHESIS_FAILED = "SYNTHESIS_FAILED"

    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"
    MISSING_API_KEY = "MISSING_API_KEY"
    INVALID_CONFIGURATION = "INVALID_CONFIGURATION"

    INTERNAL_SERVER_ERROR = "INTERNAL_SERVER_ERROR"
    UNKNOWN_ERROR = "UNKNOWN_ERROR"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    TIMEOUT = "TIMEOUT"


##Endpoints inputs
class ArticleCheckInput(BaseModel):
    url: str =  Field(..., example="https://example.com")


##Information structures
class ArticleStructure(BaseModel):
    content: str = Field(..., description="Full article content")
    title: str = Field(..., description="Article title")
    author: str = Field(None, description="Article author")
    source_url: str = Field(..., description="Source URL of the article")
    published_date: str = Field(None, description="Publication date")
    language: str = Field(default="", description="Language code (ISO 639-1)")
    comments: Optional[str] = Field(None, description="Comments or additional information")
    tags: List[str] = Field(default_factory=list, description="List of tags")
    categories: List[str] = Field(default_factory=list, description="List of categories")

    @field_validator('content')
    @classmethod
    def validate_content(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('Content cannot be empty')
        return v


##Endpoints outputs
class ArticleCheckOutput(BaseModel):
    errors: Optional[List[ErrorEnum]] = Field(None)

