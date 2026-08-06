from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field, HttpUrl, field_validator, ConfigDict
from datetime import datetime
from enum import Enum


class VerdictEnum(str, Enum):
    # 6-label mode matching LIAR2 original labels
    TRUE = "true"
    MOSTLY_TRUE = "mostly-true"
    HALF_TRUE = "half-true"
    MOSTLY_FALSE = "mostly-false"
    FALSE = "false"
    PANTS_FIRE = "pants-fire"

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

##For tests
class ArticleCheckSingleClaim(BaseModel):
    claim: str =  Field(..., example="Earth is flat")


##Information structures
class ArticleStructure(BaseModel):
    content: str = Field(..., description="Full article content")
    title: str = Field(..., description="Article title")
    author: str = Field(None, description="Article author")
    source_url: Optional[str] = Field(..., description="Source URL of the article")
    published_date: str = Field(None, description="Publication date")
    language: Optional[str] = Field(default="", description="Language code (ISO 639-1)")
    comments: Optional[str] = Field(None, description="Comments or additional information")
    #tags: Optional[lis[str]] = Field(description="List of tags")
    #categories: Optional[List[str]] = Field(description="List of categories")

    @field_validator('content')
    @classmethod
    def validate_content(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('Content cannot be empty')
        return v

##Information structures
class VerificationResult(BaseModel):
    statement: str = Field(..., description="statement")
    verdict: str = Field(..., description="verdict")
    confidence: str = Field(..., description="confidence")


class Statements(BaseModel):
    source_text: str = Field("", description="Source text")
    statement_text: str = Field("", description="Statement text")
    verdict : VerdictEnum = Field(None, description="Verdict enum")
    sources_links: List[str] = Field([], description="Sources links")
    similar_links: List[str] = Field([], description="Similar links")

##Endpoints outputs
class ArticleCheckOutput(BaseModel):
    content: Optional[str] = Field(None, description="Full article content")
    statements: List[Any] = Field([], description="Statements")
    errors: Optional[List[ErrorEnum]] = Field(None)

##For twitter

class PostEngagement(BaseModel):
    likes: int = Field(0, description="Number of likes")
    retweets: int = Field(0, description="Number of retweets")
    replies: int = Field(0, description="Number of replies")
    views: Optional[int] = Field(None, description="Number of views")

class PostStructure(BaseModel):
    post_id: str = Field(..., description="Unique post identifier")
    text: str = Field(..., description="Post content")
    author: str = Field(..., description="Post author username")
    author_id: Optional[str] = Field(None, description="Author unique ID")
    created_at: str = Field(..., description="Post creation timestamp")
    platform: str = Field("twitter", description="Social media platform")
    url: Optional[str] = Field(None, description="Direct URL to post")
    engagement: Optional[PostEngagement] = Field(None, description="Post engagement metrics")
    media_urls: List[str] = Field([], description="URLs of attached media")
    hashtags: List[str] = Field([], description="Hashtags used in post")
    mentions: List[str] = Field([], description="Mentioned users")

class PostCheckInput(BaseModel):
    url: Optional[str] = Field(None, description="Direct URL to post")
    text: Optional[str] = Field(None, description="Post text content")
    platform: str = Field("twitter", description="Social media platform")
    author: Optional[str] = Field(None, description="Post author")
    date: Optional[str] = Field(None, description="Post date")

class UserPostsInput(BaseModel):
    username: str = Field(..., description="Username to analyze")
    platform: str = Field("twitter", description="Social media platform")
    limit: int = Field(10, description="Number of posts to fetch")
    mode: str = Field("detailed", description="Analysis mode: detailed or summary")

class PostCheckOutput(BaseModel):
    post: PostStructure = Field(..., description="Post information")
    statements: List[Statements] = Field([], description="Extracted statements")
    errors: Optional[List[ErrorEnum]] = Field(None)

class UserAnalysis(BaseModel):
    username: str = Field(..., description="Analyzed username")
    total_posts: int = Field(..., description="Total posts analyzed")
    true_count: int = Field(0, description="Number of true statements")
    false_count: int = Field(0, description="Number of false statements")
    misleading_count: int = Field(0, description="Number of misleading statements")
    unverified_count: int = Field(0, description="Number of unverified statements")
    overall_credibility: float = Field(0.0, description="Overall credibility score 0-100")
    patterns: List[str] = Field([], description="Detected patterns in posting behavior")
    summary: str = Field("", description="Summary of user's posting history")

class UserPostsOutput(BaseModel):
    user: Dict[str, Any] = Field(..., description="User information")
    posts: List[PostCheckOutput] = Field([], description="Analyzed posts")
    analysis: UserAnalysis = Field(..., description="Overall analysis")
    errors: Optional[List[ErrorEnum]] = Field(None)