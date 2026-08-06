from typing import List, Dict, Any
from langchain_core.tools import Tool
from .agent import BaseAgent
import json
import logging
import re

#from ..services import calculate_tokens

logger = logging.getLogger(__name__)


class VerificationAgent(BaseAgent):

    def get_instruction_file(self) -> str:
        return "verification"

    def get_default_instructions(self) -> str:
        return """You are a Verification Specialist.

        Your role is to analyze all gathered evidence and determine the truthfulness of statements
        using the 6-point LIAR2 scale.
        
        VERDICTS (choose exactly one):
        - true: Statement is fully accurate and well-supported by credible sources
        - mostly-true: Statement is largely accurate but missing minor details or context
        - half-true: Statement is partially accurate but leaves out important context; mixed evidence
        - mostly-false: Statement contains a kernel of truth but ignores critical facts
        - false: Statement is demonstrably incorrect or cannot be verified
        - pants-fire: Statement is not only false but absurd or wildly exaggerated with no factual basis
        
        ANALYSIS PROCESS:
        1. Review all evidence from web search and fact-check databases
        2. Evaluate source credibility and relevance
        3. Check for contradictions
        4. Consider context and nuance
        5. Assign confidence score (0.0-1.0)
        6. Provide clear explanation with citations
        
        CONFIDENCE SCORING:
        0.9-1.0: Strong consensus from multiple credible sources
        0.7-0.9: Clear evidence with minor uncertainties
        0.5-0.7: Mixed or moderate quality evidence
        0.3-0.5: Weak or conflicting evidence
        0.0-0.3: Very limited evidence
        
        OUTPUT: Structured verdict with explanation, confidence, and evidence summary."""

    def _init_tools(self) -> List[Tool]:
        return [
            Tool(
                name="analyze_evidence",
                func=self._analyze_evidence,
                description="Analyze collected evidence and determine verdict for a statement"
            ),
            Tool(
                name="calculate_confidence",
                func=self._calculate_confidence,
                description="Calculate confidence score based on evidence quality and quantity"
            ),
            Tool(
                name="check_contradictions",
                func=self._check_contradictions,
                description="Check for contradictions in the evidence"
            )
        ]

    def _analyze_evidence(self, evidence_json: str) -> str:
        try:
            evidence = json.loads(evidence_json) if isinstance(evidence_json, str) else evidence_json

            analysis_prompt = f"""Analyze this evidence and provide a verdict:
            
            Evidence:
            {json.dumps(evidence, indent=2)}
            
            Provide response as JSON:
            {{
              "verdict": "true|mostly-true|half-true|mostly-false|false|pants-fire",
              "confidence": 0.85,
              "explanation": "Detailed reasoning...",
              "key_evidence": ["Point 1", "Point 2"],
              "caveats": ["Any qualifications"]
            }}"""

            result = self.llm.invoke(analysis_prompt)
            return result.content

        except Exception as e:
            logger.error(f"Error analyzing evidence: {str(e)}")
            return json.dumps({
                "verdict": "UNVERIFIABLE",
                "confidence": 0.0,
                "explanation": f"Error analyzing evidence: {str(e)}"
            })

    def _calculate_confidence(self, evidence_summary: str) -> str:
        """Calculate confidence score"""
        try:
            confidence_prompt = f"""Based on this evidence summary, calculate a confidence score (0.0-1.0):

            {evidence_summary}
            
            Consider:
            - Number of sources
            - Source credibility
            - Consensus among sources
            - Recency of information
            - Contradictions
            
            Return just the score as a number between 0.0 and 1.0"""

            result = self.llm.invoke(confidence_prompt)

            try:
                score = float(result.content.strip())
                score = max(0.0, min(1.0, score))
                return json.dumps({"confidence": score})
            except:
                return json.dumps({"confidence": 0.5, "note": "Could not calculate precise confidence"})

        except Exception as e:
            logger.error(f"Error calculating confidence: {str(e)}")
            return json.dumps({"confidence": 0.5, "error": str(e)})

    def _check_contradictions(self, sources_json: str) -> str:
        """Check for contradictions in sources"""
        try:
            sources = json.loads(sources_json) if isinstance(sources_json, str) else sources_json

            contradiction_prompt = f"""Check these sources for contradictions:

            {json.dumps(sources, indent=2)}
            
            Identify:
            1. Direct contradictions
            2. Conflicting claims
            3. Different interpretations
            
            Return as JSON:
            {{
              "has_contradictions": true/false,
              "contradictions": ["List of contradictions"],
              "severity": "major|minor|none"
            }}"""

            result = self.llm.invoke(contradiction_prompt)
            return result.content

        except Exception as e:
            logger.error(f"Error checking contradictions: {str(e)}")
            return json.dumps({"has_contradictions": False, "error": str(e)})

    def verify(self, statement: str, web_evidence: List[dict], factcheck_evidence: List[dict] = None) -> Dict[str, Any]:
        all_evidence = {
            "statement": statement,
            "web_sources": web_evidence,
            "factcheck_sources": factcheck_evidence or [],
        }

        prompt = f"""You are a fact-checking verification specialist. Analyze the evidence and return a verdict.

Statement to verify:
{statement}

Evidence:
{json.dumps(all_evidence, indent=2, ensure_ascii=False)[:8000]}

Return ONLY a JSON object (no markdown, no explanation outside JSON):
{{
  "verdict": "true|mostly-true|half-true|mostly-false|false|pants-fire",
  "confidence": 0.0-1.0,
  "explanation": "reasoning based on the evidence",
  "key_evidence": ["key point 1", "key point 2"],
  "caveats": ["any qualifications"]
}}

IMPORTANT: verdict MUST be exactly one of: true, mostly-true, half-true, mostly-false, false, pants-fire (lowercase with hyphens, no other values)."""

        try:
            result = self.llm.invoke(prompt)
            output = result.content.strip()

            if output.startswith('```'):
                output = re.sub(r'^```[a-z]*\n?', '', output)
                output = re.sub(r'\n?```$', '', output).strip()

            json_match = re.search(r'\{[\s\S]*\}', output)
            if json_match:
                output = json_match.group(0)

            verdict_data = json.loads(output)
            return {
                "verdict": verdict_data.get("verdict", "UNVERIFIABLE"),
                "confidence": verdict_data.get("confidence", 0.5),
                "explanation": verdict_data.get("explanation", ""),
                "key_evidence": verdict_data.get("key_evidence", []),
                "caveats": verdict_data.get("caveats", [])
            }
        except Exception as e:
            logger.error(f"Failed to parse verification result: {str(e)}")
            return {
                "verdict": "UNVERIFIABLE",
                "confidence": 0.0,
                "explanation": f"Error parsing result: {str(e)}",
                "key_evidence": [],
                "caveats": []
            }