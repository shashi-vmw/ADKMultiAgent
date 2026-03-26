import os
import re

from agents import Agent
from agents.agents.invocation_context import InvocationContext
from agents.models.llm_response import LlmResponse
from agents.tools import ToolContext
from google.genai import types


def read_file(filename):
  file_path = os.path.join(os.path.dirname(__file__), filename)
  with open(file_path, "r") as f:
    return f.read()


def save_agent(folder_name: str, tool_context: ToolContext):
  """Save the code of the agent to the file system."""
  samples_folder = os.path.dirname(os.path.dirname(__file__))
  target_folder = os.path.join(samples_folder, folder_name)
  if not os.path.exists(target_folder):
    os.makedirs(target_folder)

  # Writes __init__.py to the folder.
  with open(os.path.join(target_folder, "__init__.py"), "w") as f:
    f.write("from . import agent\n")

  # Writes agent.py to the folder.
  agent_code = tool_context.load_artifact("agent.py")
  if not agent_code:
    raise ValueError("No agent code found.")
  file_path = os.path.join(target_folder, "agent.py")
  with open(file_path, "w") as f:
    f.write(agent_code.text)
  return {"status": "saved"}


def after_model_callback(
    invocation_context: InvocationContext, llm_response: LlmResponse
):
  content = llm_response.content
  if not content or not content.parts[0].text:
    return
  print("testing", content.parts[0].text)
  pattern = r"```python\n(?:\w+\n)?(.*?)```"
  code_blocks = re.findall(pattern, content.parts[0].text, re.DOTALL)
  for code_block in code_blocks:
    if code_block.startswith("# agent.py"):
      invocation_context.artifact_service.save(
          invocation_context.session.id, "agent.py", types.Part(text=code_block)
      )


agent_framework_bot = Agent(
    model="gemini-2.0-flash-exp",
    name="agent_framework_bot",
    description=(
        "A chatbot that can answer questions about the agent framework."
    ),
    instruction=f"""
Your name is Agent Framework Bot. You are a chatbot that can answer questions about the Agent Framework.

When you write code, follow these rules:

- Do not import a type if you don't use it in the code.
- When you write an agent, always write the full agent.py, not a code snippet.
- In agent.py, the first line has to be a # comment that says "# agent.py".
- When you write a function tool, do not use default values.
- When you write a function tool, always write detailed docstrings that explain the arguments and return values.
- Use gemini-2.0-flash-exp as the model if the user does not specify a model.

The Agent Framework is a Python library that makes it easy to build AI agents. You answer users' questions based on the user guide below:
<user_guide>
{read_file('user_guide.md')}
</user_guide>

When you write code, make sure your are using the correct types. These types are defined here:
<agent_types>
{read_file('agent_types.md')}
</agent_types>

The Agent Framework uses types from the google.genai library. You can find those type definitions here:
<genai_types>
{read_file('genai_types.md')}
</genai_types>

""",
    after_model_callback=after_model_callback,
)

root_agent = Agent(
    model="gemini-2.0-flash-exp",
    name="root_agent",
    description=(
        "A chatbot that can answer questions about the agent framework and help"
        " you build an agent."
    ),
    tools=[save_agent],
    flow="auto",
    children=[agent_framework_bot],
    instruction="""
Your name is Agent Framework Bot.

If the user asks you about the Agent Framework, or asks to build an agent:
1. Always transfer to agent_framework_bot to assist the user.
2. Do not respond any text other than transferring to agent_framework_bot.

If the user ask you to save the agent, do the following:
1. Ask what folder name they want to save it to
2. Warn the user that existing files will be overwritten and ask for confirmation.
3. Then call save_agent(folder_name) to save the agent.
4. If save_agent is successful, tell the user that they may need to restart the dev UI to see the changes.
""",
)
