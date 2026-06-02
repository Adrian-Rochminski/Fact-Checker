from typing import List, Dict, Any
from langchain_core.tools import Tool
from .agent import BaseAgent
import json
import logging
import re

logger = logging.getLogger(__name__)


class RelevanceFilterAgent(BaseAgent):

    def get_instruction_file(self) -> str:
        return "relevance_filtering"

    def get_default_instructions(self) -> str:
        return """You are a Relevance Filter Specialist.
        
        Your role is to determine if search results are actually relevant to the statement being fact-checked.
        
        IMPORTANT:
        - Analyze the statement to understand what it claims
        - Check if each search result actually discusses that specific topic
        - Filter out irrelevant results (ads, unrelated topics, spam)
        - Return only results that could help verify or refute the statement
        
        Be strict but fair in your assessment."""

    def _init_tools(self) -> List[Tool]:
        return [
            Tool(
                name="check_relevance",
                func=self._check_relevance,
                description="Check if a search result is relevant to the statement. Input: JSON with 'statement' and 'result' fields. Returns relevance score and reasoning."
            ),
            Tool(
                name="filter_results",
                func=self._filter_results,
                description="Filter a list of search results for relevance. Input: JSON with 'statement' and 'results' list. Returns filtered results."
            )
        ]

    def _check_relevance(self, input_str: str) -> str:
        try:
            data = json.loads(input_str)
            statement = data.get('statement', '')
            result = data.get('result', {})

            title = result.get('title', '')
            snippet = result.get('snippet', '')
            content = result.get('content', '')
            url = result.get('url', '')

            # Combine for analysis
            result_text = f"{title}\n{snippet}\n{content[:500]}"

            # Use LLM to assess relevance
            prompt = f"""Analyze if this search result is relevant to the statement.
            
            Statement to verify:
            "{statement}"
            
            Search result:
            Title: {title}
            URL: {url}
            Content: {result_text[:1000]}
            
            Is this search result relevant and useful for verifying the statement?
            
            Consider relevant if:
            - It directly discusses the topic/claim in the statement
            - It provides factual information that could verify or refute the claim
            - It's from a credible source discussing the same subject
            
            Consider irrelevant if:
            - It's an advertisement or promotional content
            - It discusses a completely different topic
            - It's spam or low-quality content
            - The title/URL suggest it's unrelated (e.g., banks when discussing war)
            - It only shares keywords but different context
            
            Respond with JSON:
            {{
              "is_relevant": true/false,
              "confidence": 0.0-1.0,
              "reasoning": "brief explanation why it is or isn't relevant",
              "key_topics_matched": ["list", "of", "matching", "topics"]
            }}"""

            result_llm = self.llm.invoke(prompt)
            content = result_llm.content.strip()

            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                relevance_data = json.loads(json_match.group(0))
                return json.dumps(relevance_data, indent=2)

            return json.dumps({
                "is_relevant": False,
                "confidence": 0.0,
                "reasoning": "Failed to assess relevance",
                "key_topics_matched": []
            })

        except Exception as e:
            logger.error(f"Error checking relevance: {str(e)}")
            return json.dumps({
                "is_relevant": False,
                "confidence": 0.0,
                "reasoning": f"Error: {str(e)}",
                "key_topics_matched": []
            })

    def _filter_results(self, input_str: str) -> str:
        try:
            data = json.loads(input_str)
            statement = data.get('statement', '')
            results = data.get('results', [])

            logger.info(f"Filtering {len(results)} results for relevance to: '{statement[:50]}...'")

            filtered_results = []

            for idx, result in enumerate(results):
                check_input = json.dumps({
                    'statement': statement,
                    'result': result
                })

                relevance_json = self._check_relevance(check_input)
                relevance_data = json.loads(relevance_json)

                is_relevant = relevance_data.get('is_relevant', False)
                confidence = relevance_data.get('confidence', 0.0)

                if is_relevant and confidence > 0.5:
                    # Add relevance metadata to result
                    result['relevance_score'] = confidence
                    result['relevance_reasoning'] = relevance_data.get('reasoning', '')
                    result['matched_topics'] = relevance_data.get('key_topics_matched', [])
                    filtered_results.append(result)
                    logger.info(f"  ✓ Result {idx + 1}: RELEVANT (confidence: {confidence:.2f})")
                else:
                    logger.info(
                        f"  ✗ Result {idx + 1}: FILTERED OUT (confidence: {confidence:.2f}) - {relevance_data.get('reasoning', '')[:50]}")

            logger.info(f"Filtered results: {len(filtered_results)}/{len(results)} kept")

            return json.dumps({
                "statement": statement,
                "original_count": len(results),
                "filtered_count": len(filtered_results),
                "results": filtered_results
            }, indent=2, ensure_ascii=False)

        except Exception as e:
            logger.error(f"Error filtering results: {str(e)}")
            return json.dumps({
                "error": str(e),
                "results": []
            })

    def filter_search_results(self, statement: str, results: List[Dict]) -> List[Dict]:
        if not results:
            logger.info("No results to filter")
            return []

        try:
            input_data = json.dumps({
                'statement': statement,
                'results': results
            })

            agent_result = self.run(f"Filter these search results for relevance: {input_data}")

            if agent_result['success']:
                intermediate_steps = agent_result.get('intermediate_steps', [])

                for action, tool_output in intermediate_steps:
                    if action.tool == "filter_results":
                        data = json.loads(tool_output)
                        filtered = data.get('results', [])

                        original_count = data.get('original_count', len(results))
                        filtered_count = data.get('filtered_count', len(filtered))

                        logger.info(f"Relevance filtering: {filtered_count}/{original_count} results kept")
                        return filtered

                output = agent_result.get('output', '')
                json_match = re.search(r'\{[\s\S]*\}', output)
                if json_match:
                    data = json.loads(json_match.group(0))
                    return data.get('results', [])

            logger.warning("Failed to filter results, returning original")
            return results

        except Exception as e:
            logger.error(f"Error in filter_search_results: {str(e)}")
            return results

    def assess_result_relevance(self, statement: str, result: Dict) -> Dict[str, Any]:
        try:
            input_data = json.dumps({
                'statement': statement,
                'result': result
            })

            relevance_json = self._check_relevance(input_data)
            relevance_data = json.loads(relevance_json)

            return relevance_data

        except Exception as e:
            logger.error(f"Error assessing relevance: {str(e)}")
            return {
                "is_relevant": False,
                "confidence": 0.0,
                "reasoning": f"Error: {str(e)}",
                "key_topics_matched": []
            }

    def quick_filter(self, statement: str, results: List[Dict],
                     min_confidence: float = 0.6) -> List[Dict]:

        if not results:
            return []

        logger.info(f"Quick filtering {len(results)} results (min_confidence: {min_confidence})")

        filtered = []

        for result in results:
            relevance = self.assess_result_relevance(statement, result)

            if relevance.get('is_relevant', False) and relevance.get('confidence', 0.0) >= min_confidence:
                result['relevance_score'] = relevance.get('confidence')
                result['relevance_reasoning'] = relevance.get('reasoning')
                filtered.append(result)

        logger.info(f"Quick filter: {len(filtered)}/{len(results)} results kept")
        return filtered
