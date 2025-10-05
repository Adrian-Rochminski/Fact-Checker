from typing import List, Dict, Any
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents import AgentExecutor, create_openai_functions_agent
from langchain.tools import Tool
from langchain.schema import Document
from django.conf import settings
import logging

from apps.core.models import ArticleCheckInput, ArticleCheckOutput

logger = logging.getLogger(__name__)


class FactCheckerService:
    def __init__(self):
        self.llm = self._init_llm()


    def _init_llm(self) -> ChatOpenAI:
        return ChatOpenAI(
            model=settings.DEFAULT_LLM_MODEL,
            temperature=0.7,
            openai_api_key=settings.OPENAI_API_KEY,
        )


    def _init_agent(self) -> AgentExecutor:
        pass


    def review_article(self, article: ArticleCheckInput) -> ArticleCheckOutput:
        pass




