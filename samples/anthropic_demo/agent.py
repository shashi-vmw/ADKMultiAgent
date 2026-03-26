"""Hello world agent using Anthropic model."""

from agents import Agent
from agents.models.anthropic_llm import Claude
from agents.models.registry import LLMRegistry

LLMRegistry.register(Claude)


root_agent = Agent(
    model='claude-3-5-sonnet-v2@20241022',
    name='anthropic_agent',
    instruction="""Say hello to the user.""",
    tools=[],
    flow='single',
)