from typing import List
from langchain.tools import Tool
from langchain.prompts import PromptTemplate
from .agent import BaseAgent
import json
import logging
import re

logger = logging.getLogger(__name__)


class StatementExtractionAgent(BaseAgent):
    """Agent specialized in extracting verifiable statements from articles"""

    def get_instruction_file(self) -> str:
        return "extraction"

    def get_default_instructions(self) -> str:
        return """You are a Statement Extraction Specialist.
        
        Your role is to identify and extract verifiable factual claims from articles.
        
        FOCUS ON:
        - Specific dates, numbers, statistics
        - Direct quotes from named individuals
        - Claims about events that occurred
        - Scientific or technical assertions
        - Historical facts
        - Geographic information
        
        IGNORE:
        - Opinions and subjective statements
        - Future predictions
        - Hypothetical scenarios
        - Questions
        - Vague or ambiguous statements
        
        OUTPUT: JSON list of statements with 'source_text' and 'statement_text' fields."""

    def _init_tools(self) -> List[Tool]:
        return [
            Tool(
                name="extract_statements",
                func=self._extract_statements,
                description="Extract verifiable factual statements from article text. Returns JSON list of statements."
            ),
            Tool(
                name="count_statements",
                func=self._count_statements,
                description="Count how many statements are in the text"
            )
        ]

    def _extract_statements(self, text: str) -> str:
        """Extract statements using LLM with structured output"""
        try:
            extraction_prompt = PromptTemplate(
                template="""{system_instructions}

                Additional context for this task:
                - Extract verifiable factual statements
                - Return as JSON array
                - Focus on specific, verifiable facts

                Article text:
                {text}
            
                """,
                input_variables=["system_instructions","text"]
            )

            chain = extraction_prompt | self.llm
            result = chain.invoke({"system_instructions": self.instructions,"text": text})

            try:
                statements = json.loads(result.content)
                logger.info(f"Extracted {len(statements)} statements")
                return json.dumps(statements, indent=2)
            except json.JSONDecodeError:
                return result.content

        except Exception as e:
            logger.error(f"Error extracting statements: {str(e)}")
            return json.dumps({"error": str(e)})

    def _count_statements(self, text: str) -> str:
        sentences = text.split('.')
        return f"Estimated {len(sentences)} sentences to analyze"

    def extract(self, article_text: str, article_title: str = "") -> List[dict]:
        """Main method to extract statements from article"""
        input_text = f"Title: {article_title}\n\n{article_text}"
        result = self.run(input_text)

        if result['success']:
            try:
                intermediate_steps = result.get('intermediate_steps', [])

                if intermediate_steps:
                    for action, tool_output in intermediate_steps:
                        if action.tool == "extract_statements":
                            statements = json.loads(tool_output)
                            logger.info(f"✓ Extracted {len(statements)} statements from intermediate steps")
                            return statements if isinstance(statements, list) else []

                output = result['output']
                if isinstance(output, str):
                    json_match = re.search(r'\[[\s\S]*\]', output)
                    if json_match:
                        statements = json.loads(json_match.group(0))
                        return statements if isinstance(statements, list) else []

            except Exception as e:
                logger.error(f"Failed to parse statements: {str(e)}")
                logger.error(f"Result was: {result}")
                return []
        return []