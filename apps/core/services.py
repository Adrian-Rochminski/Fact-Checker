from datetime import datetime
from typing import List, Dict, Any
import logging
import json
import re
import gc
import tiktoken
from pathlib import Path
from apps.core.models import ArticleCheckInput, ArticleCheckOutput, ArticleStructure, Statements, UserPostsOutput, ArticleCheckSingleClaim, \
    UserAnalysis, PostCheckInput, UserPostsInput, PostCheckOutput, PostStructure, VerdictEnum
from apps.core.utils import extract_article_from_url
from apps.core.models import ErrorEnum

from apps.core.agents.extraction_agent import StatementExtractionAgent
from apps.core.agents.web_search_agent import WebSearchAgent
from apps.core.agents.verification_agent import VerificationAgent
from apps.core.agents.trusted_source_agent import TrustedSourceSearchAgent
from apps.core.agents.information_filter_agent import RelevanceFilterAgent

logger = logging.getLogger(__name__)

_service_instance: "FactCheckerService | None" = None

def get_service() -> "FactCheckerService":
    global _service_instance
    if _service_instance is None:
        _service_instance = FactCheckerService()
    return _service_instance


def calculate_tokens(text: str, model_name:  str = "magistral") -> int:
    try:
        encoding = tiktoken.encoding_for_model(model_name)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    tokens = encoding.encode(text)

    return len(tokens)


class FactCheckerService:

    def __init__(self):
        logger.info("Initializing FactCheckerService with multi-agent system")

        self.extraction_agent = StatementExtractionAgent(
            instruction_file_name="Statement_extraction"
        )
        self.web_search_agent = WebSearchAgent(
            instruction_file_name="Websearching_instruction"
        )
        self.trusted_search_agent = TrustedSourceSearchAgent(
            instruction_file_name="Trusted_source_search"
        )
        self.relevance_filter_agent = RelevanceFilterAgent(
            instruction_file_name="Filter_agent_instruction"
        )
        self.verification_agent = VerificationAgent(
            instruction_file_name="Claim_checking_instruction"
        )

        logger.info(f"Initialized agents: Extraction, WebSearch, TrustedSearch, RelevanceFilter, Verification")

    def review_post(self, post_input: PostCheckInput) -> PostCheckOutput:
        try:
            logger.info("Starting post fact-check pipeline")

            if post_input.url:
                post_data = self.twitter_scraper.extract_post_from_url(post_input.url)
            elif post_input.text:
                post_data = self.twitter_scraper.extract_post_from_text(
                    text=post_input.text,
                    author=post_input.author,
                    date=post_input.date
                )
            else:
                raise ValueError("Either URL or text must be provided")

            logger.info(f"Extracted post from @{post_data.author}: {post_data.text[:50]}...")

            statements = self.retrieve_statements_from_text(
                text=post_data.text,
                context=f"Post by @{post_data.author}"
            )

            logger.info(f"Extracted {len(statements)} statements from post")

            if not statements:
                logger.warning("No verifiable statements found in post")
                return PostCheckOutput(
                    post=post_data,
                    statements=[],
                    errors=[ErrorEnum.PROCESSING_ERROR]
                )

            verified_statements = []

            for idx, statement in enumerate(statements):
                logger.info(f"Verifying statement {idx + 1}/{len(statements)}")

                web_evidence = self.web_search_agent._search_web(statement.statement_text)
                web_evidence = json.loads(web_evidence)["results"]

                verified_web_evidence = []
                for evidence in web_evidence[:5]:
                    try:
                        article_data = extract_article_from_url(
                            ArticleCheckInput(url=evidence["url"])
                        )
                        evidence["content"] = article_data.content

                        filter_output = self.relevance_filter_agent.assess_result_relevance(
                            statement.statement_text,
                            evidence
                        )

                        if filter_output["is_relevant"]:
                            verified_web_evidence.append(evidence)

                    except Exception as e:
                        logger.error(f"Error processing evidence: {str(e)}")

                trusted_sources = self.trusted_search_agent.search_with_content(
                    query=statement.statement_text,
                    max_articles=3
                )

                verdict = self.verification_agent.verify(
                    statement=statement.statement_text,
                    web_evidence=verified_web_evidence,
                    factcheck_evidence=trusted_sources
                )

                statement.verdict = VerdictEnum(verdict['verdict'])
                statement.sources_links = [
                    ev.get('url') for ev in verified_web_evidence[:3]
                ]
                statement.similar_links = [
                    src.get('url', '') for src in trusted_sources[:3]
                ]

                verified_statements.append(statement)

            logger.info(f"Completed verification of post")

            return PostCheckOutput(
                post=post_data,
                statements=verified_statements,
                errors=None
            )

        except Exception as e:
            logger.error(f"Error in review_post: {str(e)}", exc_info=True)
            return PostCheckOutput(
                post=PostStructure(
                    post_id="error",
                    text="",
                    author="unknown",
                    created_at=datetime.now().isoformat()
                ),
                statements=[],
                errors=[ErrorEnum.PROCESSING_ERROR]
            )

    def review_user_posts(self, user_input: UserPostsInput) -> UserPostsOutput:
        try:
            logger.info(f"Starting user post history analysis for @{user_input.username}")

            posts_data = self.twitter_scraper.fetch_user_posts(
                username=user_input.username,
                limit=user_input.limit
            )

            logger.info(f"Fetched {len(posts_data)} posts from @{user_input.username}")

            analyzed_posts = []
            all_verdicts = []

            for idx, post in enumerate(posts_data):
                logger.info(f"Analyzing post {idx + 1}/{len(posts_data)}")

                post_input = PostCheckInput(
                    text=post.text,
                    platform=user_input.platform,
                    author=post.author,
                    date=post.created_at
                )

                post_result = self.review_post(post_input)
                analyzed_posts.append(post_result)

                for statement in post_result.statements:
                    if statement.verdict:
                        all_verdicts.append(statement.verdict)

            analysis = self._calculate_user_analysis(
                username=user_input.username,
                posts=analyzed_posts,
                verdicts=all_verdicts,
                mode=user_input.mode
            )

            logger.info(f"Completed user analysis for @{user_input.username}")

            return UserPostsOutput(
                user={
                    'username': user_input.username,
                    'platform': user_input.platform,
                    'analyzed_posts': len(posts_data)
                },
                posts=analyzed_posts,
                analysis=analysis,
                errors=None
            )

        except Exception as e:
            logger.error(f"Error in review_user_posts: {str(e)}", exc_info=True)
            return UserPostsOutput(
                user={'username': user_input.username},
                posts=[],
                analysis=UserAnalysis(
                    username=user_input.username,
                    total_posts=0
                ),
                errors=[ErrorEnum.PROCESSING_ERROR]
            )

    def review_article(self, article_input: ArticleCheckInput) -> ArticleCheckOutput:
        try:
            logger.info(f"Starting fact-check pipeline for: {article_input.url}")

            article_data = extract_article_from_url(article_input)
            logger.info(f"✓ Extracted article: {article_data.title}")
            logger.info(article_data)
            statements = self.retrieve_statements(article_data)
            logger.info(f"✓ Extracted {len(statements)} statements")

            if not statements:
                logger.warning("No statements extracted from article")
                return ArticleCheckOutput(
                    errors=[ErrorEnum.PROCESSING_ERROR],
                )

            verification_results = []
            all_sources = []

            for idx, statement in enumerate(statements):
                logger.info(f"Processing statement {idx + 1}/{len(statements)}: {statement.statement_text[:50]}...")

                web_evidence = self.web_search_agent._search_web(statement.statement_text)
                web_evidence = json.loads(web_evidence)["results"]
                logger.info(f"  - Found {len(web_evidence)} web sources")

                snippet_passed = []
                for evidence in web_evidence:
                    filter_output = self.relevance_filter_agent.assess_result_relevance(
                        statement.statement_text, evidence
                    )
                    if filter_output["is_relevant"]:
                        snippet_passed.append(evidence)
                logger.info(f"  - {len(snippet_passed)}/{len(web_evidence)} passed snippet filter")

                verified_web_evidence = []
                for evidence in snippet_passed[:8]:
                    try:
                        data = extract_article_from_url(ArticleCheckInput(url=evidence["url"]))
                        evidence["content"] = data.content
                        filter_output = self.relevance_filter_agent.assess_result_relevance(
                            statement.statement_text, evidence
                        )
                        if filter_output["is_relevant"]:
                            verified_web_evidence.append(evidence)
                            if len(verified_web_evidence) >= 5:
                                break
                    except Exception as e:
                        logger.warning(f"Scrape failed for {evidence.get('url')}: {e}")
                logger.info(f"  - {len(verified_web_evidence)} results passed full-content filter")

                trusted_source_data = self.trusted_search_agent.search_with_content(query=statement.statement_text, max_articles=5)

                filtered_trusted = []
                for source in trusted_source_data:
                    title = source.get("title", "")
                    snippet = source.get("snippet", "")
                    full_content = source.get("full_content", "")

                    if title.strip() == snippet.strip():
                        logger.debug(f"Skipping nav page: {source.get('url')}")
                        continue

                    filter_output = self.relevance_filter_agent.assess_result_relevance(
                        statement.statement_text, {
                            "title": title,
                            "snippet": snippet,
                            "content": full_content[:500],
                            "url": source.get("url", "")
                        }
                    )
                    if filter_output["is_relevant"]:
                        filtered_trusted.append(source)
                logger.info(f"  - {len(filtered_trusted)}/{len(trusted_source_data)} trusted sources passed relevance filter")

                MAX_CONTENT_CHARS = 20000
                for ev in verified_web_evidence:
                    if ev.get("content"):
                        ev["content"] = ev["content"][:MAX_CONTENT_CHARS]
                for src in filtered_trusted:
                    if src.get("full_content"):
                        src["full_content"] = src["full_content"][:MAX_CONTENT_CHARS]

                verdict = self.verification_agent.verify(
                    statement=statement.statement_text,
                    web_evidence=verified_web_evidence,
                    factcheck_evidence=filtered_trusted,
                )
                logger.info(f"  - Verdict: {verdict['verdict']} (confidence: {verdict['confidence']})")

                verification_results.append({
                    "statement": statement.statement_text,
                    "source_text": statement.source_text,
                    "verdict": verdict["verdict"],
                    "confidence": verdict["confidence"],
                    "explanation": verdict.get("explanation", ""),
                    "key_evidence": verdict.get("key_evidence", []),
                    "web_sources": [e.get("url") for e in verified_web_evidence],
                    "trusted_sources": [s.get("url") for s in filtered_trusted],
                })
                    
                    
                logger.info(f"✓ Process done for statement {statement.statement_text}")

                self._save_results(article_input.url, article_data.title, verification_results)
                gc.collect()

            logger.info(f"✓ Completed verification of {len(statements)} statements")

            self._save_results(article_input.url, article_data.title, verification_results)

            return ArticleCheckOutput(
                content=article_data.content,
                statements=verification_results,
                errors=None
            )

        except Exception as e:
            logger.error(f"Error in review_article pipeline: {str(e)}", exc_info=True)
            return ArticleCheckOutput(
                errors=[ErrorEnum.PROCESSING_ERROR]
            )
            
    def review_article_test(self, article_input: ArticleCheckSingleClaim) -> ArticleCheckOutput:
        try:
            logger.info(f"Starting fact-check pipeline for claim: {article_input.claim}")

            mapped_data = {
                'content': article_input.claim,
                'title': 'TEST',
                'author': 'TEST',
                'source_url': 'TEST',
                'published_date':'TEST',
                'language': 'TEST',
                'comments': 'TEST',
                'tags': 'TEST',
                'categories': 'TEST'
            }
            article_data = ArticleStructure(**mapped_data)
            logger.info(f"✓ Extracted article: {article_data.title}")
            logger.info(article_data)
            statements = [Statements(
                        source_text=article_input.claim,
                        statement_text=article_input.claim
                    )]
            logger.info(f"✓ Extracted {len(statements)} statements")

            if not statements:
                logger.warning("No statements extracted from article")
                return ArticleCheckOutput(
                    errors=[ErrorEnum.PROCESSING_ERROR],
                )

            verification_results = []
            all_sources = []

            for idx, statement in enumerate(statements):
                logger.info(f"Processing statement {idx + 1}/{len(statements)}: {statement.statement_text[:50]}...")

                web_evidence = self.web_search_agent._search_web(statement.statement_text)
                web_evidence = json.loads(web_evidence)["results"]
                logger.info(f"  - Found {len(web_evidence)} web sources")

                snippet_passed = []
                for evidence in web_evidence:
                    filter_output = self.relevance_filter_agent.assess_result_relevance(
                        statement.statement_text, evidence
                    )
                    if filter_output["is_relevant"]:
                        snippet_passed.append(evidence)
                logger.info(f"  - {len(snippet_passed)}/{len(web_evidence)} passed snippet filter")

                verified_web_evidence = []
                for evidence in snippet_passed[:8]:
                    try:
                        data = extract_article_from_url(ArticleCheckInput(url=evidence["url"]))
                        evidence["content"] = data.content
                        filter_output = self.relevance_filter_agent.assess_result_relevance(
                            statement.statement_text, evidence
                        )
                        if filter_output["is_relevant"]:
                            verified_web_evidence.append(evidence)
                            if len(verified_web_evidence) >= 5:
                                break
                    except Exception as e:
                        logger.warning(f"Scrape failed for {evidence.get('url')}: {e}")
                logger.info(f"  - {len(verified_web_evidence)} results passed full-content filter")

                trusted_source_data = self.trusted_search_agent.search_with_content(query=statement.statement_text, max_articles=5)

                filtered_trusted = []
                for source in trusted_source_data:
                    title = source.get("title", "")
                    snippet = source.get("snippet", "")
                    full_content = source.get("full_content", "")

                    if title.strip() == snippet.strip():
                        logger.debug(f"Skipping nav page: {source.get('url')}")
                        continue

                    filter_output = self.relevance_filter_agent.assess_result_relevance(
                        statement.statement_text, {
                            "title": title,
                            "snippet": snippet,
                            "content": full_content[:500],
                            "url": source.get("url", "")
                        }
                    )
                    if filter_output["is_relevant"]:
                        filtered_trusted.append(source)
                logger.info(f"  - {len(filtered_trusted)}/{len(trusted_source_data)} trusted sources passed relevance filter")

                MAX_CONTENT_CHARS = 20000
                for ev in verified_web_evidence:
                    if ev.get("content"):
                        ev["content"] = ev["content"][:MAX_CONTENT_CHARS]
                for src in filtered_trusted:
                    if src.get("full_content"):
                        src["full_content"] = src["full_content"][:MAX_CONTENT_CHARS]

                verdict = self.verification_agent.verify(
                    statement=statement.statement_text,
                    web_evidence=verified_web_evidence,
                    factcheck_evidence=filtered_trusted,
                )
                logger.info(f"  - Verdict: {verdict['verdict']} (confidence: {verdict['confidence']})")

                verification_results.append({
                    "statement": statement.statement_text,
                    "source_text": statement.source_text,
                    "verdict": verdict["verdict"],
                    "confidence": verdict["confidence"],
                    "explanation": verdict.get("explanation", ""),
                    "key_evidence": verdict.get("key_evidence", []),
                    "web_sources": [e.get("url") for e in verified_web_evidence],
                    "trusted_sources": [s.get("url") for s in filtered_trusted],
                })
                    
                    
                logger.info(f"✓ Process done for statement {statement.statement_text}")

                self._save_results(article_input.claim, article_data.title, verification_results)
                gc.collect()

            logger.info(f"✓ Completed verification of {len(statements)} statements")

            self._save_results(article_input.claim, article_data.title, verification_results)

            return ArticleCheckOutput(
                content=article_data.content,
                statements=verification_results,
                errors=[ErrorEnum.NONE]
                )

        except Exception as e:
            logger.error(f"Error in review_article pipeline: {str(e)}", exc_info=True)
            return ArticleCheckOutput(
                errors=[ErrorEnum.PROCESSING_ERROR]
            )

    def review_author(self, article_input: ArticleCheckInput) -> ArticleCheckOutput:

        pass

    def retrieve_statements(self, article_data: ArticleStructure) -> List[Statements]:
        try:
            logger.info("Extracting statements from article...")
            statements_raw = self.extraction_agent.extract(
                article_text=article_data.content,
                article_title=article_data.title
            )

            statements = []
            for stmt_dict in statements_raw:
                try:
                    statement = Statements(
                        source_text=stmt_dict.get('source_text', ''),
                        statement_text=stmt_dict.get('statement_text', '')
                    )
                    statements.append(statement)
                except Exception as e:
                    logger.error(f"Error creating Statement object: {str(e)}")

            logger.info(f"Successfully extracted {len(statements)} statements")
            return statements

        except Exception as e:
            logger.error(f"Error retrieving statements: {str(e)}")
            return []

    def retrieve_statements_from_text(self, text: str, context: str = "") -> List[Statements]:
        try:
            logger.info(f"Extracting statements from text: {context}")

            statements_raw = self.extraction_agent.extract(
                article_text=text,
                article_title=context
            )

            statements = []
            for stmt_dict in statements_raw:
                try:
                    statement = Statements(
                        source_text=stmt_dict.get('source_text', text),
                        statement_text=stmt_dict.get('statement_text', '')
                    )
                    statements.append(statement)
                except Exception as e:
                    logger.error(f"Error creating Statement: {str(e)}")

            logger.info(f"Extracted {len(statements)} statements")
            return statements

        except Exception as e:
            logger.error(f"Error retrieving statements: {str(e)}")
            return []

    def _calculate_user_analysis(self, username: str, posts: List[PostCheckOutput],
                                 verdicts: List[VerdictEnum], mode: str) -> UserAnalysis:
        try:
            true_count = sum(1 for v in verdicts if v == VerdictEnum.TRUE)
            false_count = sum(1 for v in verdicts if v == VerdictEnum.FALSE)
            misleading_count = sum(1 for v in verdicts if v == VerdictEnum.MISLEADING)
            unverified_count = sum(1 for v in verdicts if v == VerdictEnum.UNVERIFIABLE)

            total_verified = len(verdicts)
            credibility = 0.0
            if total_verified > 0:
                credibility = ((true_count * 100) + (misleading_count * 50)) / total_verified

            patterns = []
            if false_count > total_verified * 0.3:
                patterns.append("High frequency of false statements detected")
            if misleading_count > total_verified * 0.4:
                patterns.append("Frequent use of misleading information")
            if true_count > total_verified * 0.7:
                patterns.append("Generally posts accurate information")

            summary = f"Analyzed {len(posts)} posts from @{username}. "
            summary += f"Found {true_count} true, {false_count} false, "
            summary += f"{misleading_count} misleading, and {unverified_count} unverified statements. "
            summary += f"Overall credibility score: {credibility:.1f}/100"

            return UserAnalysis(
                username=username,
                total_posts=len(posts),
                true_count=true_count,
                false_count=false_count,
                misleading_count=misleading_count,
                unverified_count=unverified_count,
                overall_credibility=credibility,
                patterns=patterns,
                summary=summary
            )

        except Exception as e:
            logger.error(f"Error calculating user analysis: {str(e)}")
            return UserAnalysis(
                username=username,
                total_posts=0
            )
    def check_statement(self, statement: str) -> Dict[str, Any]:
        try:
            logger.info(f"Checking single statement: {statement}")

            web_evidence = self.web_search_agent.search(statement)
            factcheck_evidence = self.trusted_search_agent.search(statement)
            verdict = self.verification_agent.verify(
                statement=statement,
                web_evidence=web_evidence,
                factcheck_evidence=factcheck_evidence
            )

            return {
                "success": True,
                "statement": statement,
                "verdict": verdict,
                "web_sources": len(web_evidence),
                "factcheck_sources": len(factcheck_evidence)
            }

        except Exception as e:
            logger.error(f"Error checking statement: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

    def _save_results(self, url: str, title: str, results: List[Dict]) -> None:
        try:
            results_dir = Path(__file__).parent.parent.parent / "results"
            results_dir.mkdir(exist_ok=True)

            # Build filename from title (fallback to URL), sanitized
            name = title or url
            slug = re.sub(r'[^\w\s-]', '', name)[:60].strip()
            slug = re.sub(r'[\s]+', '_', slug)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = results_dir / f"{timestamp}_{slug}.json"

            payload = {
                "url": url,
                "title": title,
                "timestamp": datetime.now().isoformat(),
                "statements": results,
            }
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)

            logger.info(f"Results saved to {filename}")
        except Exception as e:
            logger.error(f"Failed to save results: {e}")

    def get_agent_status(self) -> Dict[str, Any]:
        return {
            "agents": {
                "extraction": str(self.extraction_agent),
                "web_search": str(self.web_search_agent),
                "trust_source_check": str(self.trusted_search_agent),
                "verification": str(self.verification_agent)
            },
            "status": "operational"
        }