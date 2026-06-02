from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.tools import Tool
from django.conf import settings
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class BaseAgent(ABC):

    def __init__(self, llm: Optional[ChatOllama] = None, instruction_file_name: str = ""):
        self.llm = llm or self._init_llm()
        self.filename = instruction_file_name
        self.agent_name = self.__class__.__name__
        self.instructions = self._load_instructions()
        self.tools = self._init_tools()
        self.executor = self._create_executor()

    def _init_llm(self) -> ChatOllama:
        return ChatOllama(
            model="qwen2.5:7b",
            temperature=0.3,
            base_url=settings.OLLAMA_API_URL,
        )

    def _load_instructions(self) -> str:
        instructions_path = Path(__file__).parent.parent / 'instructions' / f'{self.filename}.txt'

        if instructions_path.exists():
            try:
                with open(instructions_path, 'r', encoding='utf-8') as f:
                    instructions = f.read().strip()
                    logger.info(f"Loaded instructions for {self.agent_name} from file")
                    return instructions
            except Exception as e:
                logger.error(f"Error loading instructions for {self.agent_name}: {str(e)}")

        logger.warning(f"Using default instructions for {self.agent_name}")
        return self.get_default_instructions()

    @abstractmethod
    def get_instruction_file(self) -> str:
        pass

    @abstractmethod
    def get_default_instructions(self) -> str:
        pass

    @abstractmethod
    def _init_tools(self) -> List[Tool]:
        pass

    def _create_executor(self) -> AgentExecutor:
        prompt = ChatPromptTemplate.from_messages([
            ("system", self.instructions),
            ("human", "{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ])

        agent = create_tool_calling_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )

        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            max_iterations=5,
            return_intermediate_steps=True,
            handle_parsing_errors=True
        )

    def run(self, input_data: str) -> Dict[str, Any]:
        try:
            logger.info(f"{self.agent_name} processing: {input_data[:100]}...")
            result = self.executor.invoke({"input": input_data})

            return {
                "success": True,
                "agent": self.agent_name,
                "output": result.get("output"),
                "intermediate_steps": result.get("intermediate_steps", [])
            }
        except Exception as e:
            logger.error(f"Error in {self.agent_name}: {str(e)}")
            return {
                "success": False,
                "agent": self.agent_name,
                "error": str(e)
            }

    def __str__(self):
        return f"{self.agent_name}(tools={len(self.tools)})"