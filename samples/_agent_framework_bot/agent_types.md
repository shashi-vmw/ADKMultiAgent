Only import types that you use in your code. This is how you import these types:
```python
from agents import Agent
from agents import InvocationContext
from agents.tools.agent_tool import AgentTool
from agents.tools import BaseTool
from agents.tools import ToolContext
```

agents/agent.txt:

```python
class Agent(BaseAgent):
  """The LLM-based agent."""

  model_config = ConfigDict(
      arbitrary_types_allowed=True,
      extra='forbid',
  )

  model: str | BaseLlm = ''
  """The model to use for the agent.

  When not set, the agent will inherit the model from its parent agent.
  """

  instruction: str | InstructionProvider = ''
  """Instructions for the LLM model, guiding the agent's behavior."""

  global_instruction: str | InstructionProvider = ''
  """Instructions for all the children agents in the entire agent tree.
  Only allowd in root agent.
  You can use this instruction to set up a stable identify or personality across all child agents."""

  flow: str | BaseFlow | FlowCallable = 'single'
  children: list[BaseAgent] = []
  tools: list[ToolUnion] = []
  generate_content_config: types.GenerateContentConfig | None = None
  examples: ExamplesUnion | None = None
  greeting_prompt: str | None = None

  planning: bool = False
  """If true, the agent will be instructed to make a plan and execute it step by
  step. Default to false.
  """

  code_executor: BaseCodeExecutor | None = None
  """If set, the agent will execute the code blocks from model responses and
  incorporate the code execution results into its final response.
  Default to None.
  """

  disable_sibling_agent_transfer: bool = False
  """If true, the agent will not be able to transfer the question to its sibling
  agents. Default to false.
  """

  input_schema: type[BaseModel] | None = None
  output_schema: type[BaseModel] | None = None
  output_key: str | None = None
  """If set, the output of the agent will be stored in the state under this key.
  """

  include_contents: Literal['default', 'none'] | None = None
  """Control the contents to include in the model request.

  'default': All contents are included.
  'none': No contents are included.
  """

  before_model_callback: BeforeModelCallback | None = None
  """Called before the model is called.

  The returned response will be returned to user and the actual model call will
  be skipped.

  Args:
    callback_context: CallbackContext
    llm_request: LlmRequest, The raw model request. Callback can mutate the request.
"""

  after_model_callback: AfterModelCallback | None = None
  """Called after the model is called.

  The returned response takes precedence over the model response.

  Args:
    callback_context: CallbackContext,
    llm_response: LlmResponse, the actual model response.
  """

  before_agent_callback: BeforeAgentCallback | None = None
  """Called before the agent is called.

  If the returned content is not None, it will be added to the session and the
  agent will not be called.

  Args:
    callback_context: CallbackContext,

  Returns:
    The content to return to the user.
  """

  after_agent_callback: AfterAgentCallback | None = None
  """Called after the agent is called.

  If the returned content is not None, it will be added to the session.

  Args:
    callback_context: CallbackContext,
  """

  before_tool_callback: BeforeToolCallback | None = None
  """Called before the tool is called.

  If you return an object, that object will be used as the tool response.
  Otherwise, the tool will be called.

  Args:
    tool: The tool to be called.
    args: The arguments to the tool.
    tool_context: ToolContext,

  Returns:
    The tool response event or None to let the framework call the tool.
  """

  after_tool_callback: AfterToolCallback | None = None
  """Called after the tool is called.

  If you return an object, that object will be used as the tool response.
  Otherwise, the tool will be called.

  Args:
    tool: The tool to be called.
    args: The arguments to the tool.
    tool_context: ToolContext,
    tool_response: The response from the tool.

  Returns:
    None
  """
```

agents/agents/invocation_context.py:
```python
class InvocationContext(BaseModel):
  """An invocation context represents the data of a single invocation of an agent.

  An invocation:
    1. Starts with a user message and ends with a final response.
    2. Can contain one or multiple agent calls.
    3. Is handled by runner.run().
  An invocation runs an agent until it does not request to transfer to another agent.

  An agent call:
    1. Is handled by agent.run().
    2. Ends when agent.run() ends.

  An LLM agent call is an agent with a BaseLLMFlow.
  An LLM agent call can contain one or multiple steps.
  An LLM agent runs steps in a loop until:
    1. A final reponse is generated.
    2. The agent transfers to another agent.
    3. The end_invocation is set to true by any callbacks or tools.

  A step:
    1. Calls the LLM only once and yields its response.
    2. Calls the tools and yields their responses if requested.
  The summarization of the function response is considered another step, since
  it is another llm call.
  A step ends when it's done calling llm and tools, or if the end_invocation
  is set to true at any time.

  ┌─────────────────────── invocation ──────────────────────────┐
  ┌──────────── llm_agent_call_1 ────────────┐ ┌─ agent_call_2 ─┐
  ┌──── step_1 ────────┐ ┌───── step_2 ──────┐
  [call_llm] [call_tool] [call_llm] [transfer]
  """

  model_config = ConfigDict(
      arbitrary_types_allowed=True,
      extra='forbid',
  )

  artifact_service: BaseArtifactService
  session_service: BaseSessionService

  invocation_id: str
  """The id of this invocation context. Readonly."""
  agent: BaseAgent
  """The current agent of this invocation context. Readonly."""
  user_content: types.Content | None = None
  """The user content that started this invocation. Readonly."""
  session: Session
  """The current session of this invocation context. Readonly."""
  streaming: Literal[None, '', 'server-socket', 'bidi'] = ''
  """Streaming mode, None or 'server-socket'."""

  end_invocation: bool = False
  """Whether to end this invocation.

  Set to True in callbacks or tools to terminate this invocation."""

  live_request_queue: LiveRequestQueue | None = None
  """The queue to receive live requests."""

  response_modalities: list[str] | None = None
  """The output modalities of this invocation."""
```

agents/tools/agent_tool.py:
```python
class AgentTool(BaseTool):
  # TODO: Change this to BaseAgent.
  agent: Agent

  skip_summarization: bool = False
  """Whether to skip summarization of the agent output."""
```

agents/tools/base_tool.py:
```python
class BaseTool(BaseModel):
  model_config = ConfigDict(
      arbitrary_types_allowed=True,
  )

  name: str
  type: str
  description: Optional[str] = None
```

agents/agents/readonly_context.py
```python
class ReadonlyContext:

  def __init__(
      self,
      invocation_context: InvocationContext,
  ) -> None:
    self._invocation_context = invocation_context

  @property
  def invocation_id(self) -> str:
    """The current invocation id."""
    return self._invocation_context.invocation_id

  @property
  def agent_name(self) -> str:
    """The name of the agent that is currently running."""
    return self._invocation_context.agent.name

  @property
  def state(self) -> MappingProxyType[str, Any]:
    """The state of the current session. READONLY field."""
    return MappingProxyType(self._invocation_context.session.state)
```

agents/agents/callback_context.py
```python
class CallbackContext(ReadonlyContext):
  """The context of various callbacks within an agent run."""

  def __init__(
      self,
      invocation_context: InvocationContext,
      *,
      event_actions: EventActions | None = None,
  ) -> None:
    super().__init__(invocation_context)

    from ..events.event_actions import EventActions
    from ..sessions.state import State

    # TODO(weisun): make this public for agent framework, but private for users.
    self._event_actions = event_actions or EventActions()
    self._state = State(
        value=invocation_context.session.state,
        delta=self._event_actions.state_delta,
    )

  @property
  @override
  def state(self) -> State:
    """The delta-aware state of the current session.

    For any state change, you can mutate this object directly,
    e.g. `ctx.state['foo'] = 'bar'`
    """
    return self._state

  @property
  def user_content(self) -> types.Content | None:
    """The user content that started this invocation. READONLY field."""
    return self._invocation_context.user_content

  @property
  def last_event(self) -> Event:
    return self._invocation_context.session.events[-1]

  def load_artifact(
      self, filename: str, version: int | None = None
  ) -> types.Part | None:
    """Loads an artifact attached to the current session.

    Args:
      filename: The filename of the artifact.
      version: The version of the artifact. If None, the latest version will be
        returned.

    Returns:
      The artifact.
    """
    return self._invocation_context.artifact_service.load(
        self._invocation_context.session.id, filename, version
    )

  def save_artifact(self, filename: str, artifact: types.Part) -> int:
    """Saves an artifact and records it as delta for the current session.

    Args:
      filename: The filename of the artifact.
      artifact: The artifact to save.

    Returns:
     The version of the artifact.
    """
    version = self._invocation_context.artifact_service.save(
        self._invocation_context.session.id, filename, artifact
    )
    self._event_actions.artifact_delta[filename] = version
    return version
```

agents/tools/tool_context.py:
```python
class ToolContext(CallbackContext):

  def __init__(
      self,
      invocation_context: InvocationContext,
      *,
      function_call_event_id: str | None = None,
      function_call_id: str | None = None,
      event_actions: EventActions | None = None,
  ):
    super().__init__(invocation_context, event_actions=event_actions)
    self.function_call_event_id = function_call_event_id
    self.function_call_id = function_call_id

  @property
  def actions(self) -> EventActions:
    return self._event_actions

  def list_artifacts(self) -> list[str]:
    """Lists the filenames of the artifacts attached to the current session."""
    return self._invocation_context.artifact_service.list_keys(
        self._invocation_context.session.id
    )
```
