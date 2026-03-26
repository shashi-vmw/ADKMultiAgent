# Agent Framework User Guide

[TOC]

## Agent

### Folder Structure

To build an agent, you create a folder for that agent, named after the agent and
contains at least the following files:

-   `agent.py`: The main file for the agent. You have to define your root agent
    under the global variable `root_agent`.
-   `__init__.py`: The python module file. It has to at least contain a line
    `from agents import Agent` to import the `Agent` class.

Optionally, you are encouraged to add the following files:

-   `requirements.txt`: The python requirements file for the agent.
-   `README.md`: The README file for the agent. It should contain the
    instructions setting up the agent and running it.

### The Bare Minimum agent.py

Building an agent starts with creating an instance of the `Agent` class. The
bare minimum agent should have the following attributes:

-   `name`: The name of the agent.
-   `model`: The name of the LLM model to use.
-   `instruction`: Natural language instructions for the agent.

For example:

```python
from agents import Agent

root_agent = Agent(
    model='gemini-1.5-flash',
    name='root_agent',
    instruction="Be polite and answer all users' questions.",
)
```

To create a bare minimum agent, you can copy the the folder `_empty_agent` and
modify the `agent.py` file.

### Attributes

#### name

```python
  name: str
```

The name of the agent.

-   **Identifier**

    -   The name has to follow the identifier naming convention.
    -   A string is considered a valid identifier if it only contains
        alphanumeric letters (a-z) and (0-9), or underscores (_). A valid
        identifier cannot start with a number, or contain any spaces.

-   **Unique**

    -   The name has to be unique within the entire agent tree.

-   **Root Agent**

    -   While the variable of the root agent has to be named `root_agent`, you
        can set a more meaningful name attribute of the root agent.

#### model

```python
  model: str
```

The name of the LLM model to use.

-   **Required for LLM Agent**

    -   model attribute is only required for LLM Agent.
    -   You don't have to set the model attribute for Sequential, Loop or other
        non-LLM agents.

-   **Parent Agent**

    -   You can omit the model attribute. In this case, the agent will use the
        model attribute of the parent / anchestor agent.

-   **Format**

    -   The model name format varies by the vendor of the LLM.
    -   For Gemini, it looks like `gemini-1.5-flash`, or `gemini-2.0-flash-exp`.
    -   For Anthropic on Vertex, it looks like `claude-3-5-sonnet-v2@20241022`
    -   While the framework's design allows any model vendor, we currently only
        support Gemini and Anthropic on Vertex.

#### instruction

```python
  instruction: str | InstructionProvider
```

The natural language instructions for the agent.

-   **Required for LLM Agent**

    -   The instruction is only required for LLM Agent.
    -   You don't have to set the instruction attribute for Sequential, Loop or
        other non-LLM agents.

-   **Data Type**

    -   The instruction can be a string.
    -   The instruction can also be an callable InstructionProvider

-   **InstructionProvider**

    -   A InstructionProvider is defined as `Callable[[InvocationContext], str]`
    -   It allows you to provide a function to dynamically generate the
        instruction based on the invocation context.

-   **State**

    -   The instruction is a string template, you can use the {var} syntax to
        insert dynamic values into the instruction.
    -   {var} is used to insert the value of the state variable named var.
    -   {artifact.var} is used to insert the text content of the artifact named
        var.
    -   If the state variable or artifact does not exist, the agent will raise
        an error. If you want to ignore the error, you can append a `?` to the
        variable name, e.g. `{var?}`.

-   **Guidelines**

    -   Start by stating who the agent is, what it can do, and what it cannot
        do.
    -   You can use markdown format to make the guidelines more readable, both
        to human and to the model.
    -   If the agent can do multiple tasks, give it a list of tasks and have
        separate sections for each task.
    -   If a task has multiple steps, give it a list of steps, and detailed
        instructions for each step.
    -   If the agent can use tools, list the tools under `tools` attribute. The
        tool definition has instructions on how to use them, but detailed
        instructions on when to use them can be added to the agent instruction
        to improve the performance.
    -   For a multi-agent system, describe when it should hand over to the other
        agent.
    -   You can include examples of input and expected output in the
        instruction, you can also use the `examples` attribute to provide
        examples.
    -   Be thorough and specific in the instruction. Treat the agent as an new
        employee going through the training process.
    -   Don't rely on instructions on rules that have to be followed 100% of the
        time. The model intrinsically has some degree of freedom and can make
        mistakes. Rely on tools and callbacks to enforce strict rules.

#### description

```python
  description: str
```

Describes what this agent can do. This description is sent to the model as part
of the system instructions so:

1.  The agent itself understands its own capabilities based on the description.

2.  An agents understands what other agents can do and decide whether to
    transfer based on their descriptions.

#### global_instruction

```python
  global_instruction: str | InstructionProvider
```

The global instruction for the entire agent tree.

While instruction tells a particular agent what to do and how to do it, the
global instruction applies to all the agents in the entire agent tree.

The usage of the global instruction is similar to the instruction attribute,
including the data type, support of InstructionProvider, and the ability to
access state variables and artifacts.

-   **Identify and Behavior**
    -   You use global instruction to set the identity and the behavior /
        standard for the entire agent tree, rather than how to do a specific
        task for a particular agent.

#### generate_content_config

```python
  generate_content_config: google.genai.types.GenerateContentConfig
```

Additional model configuration for the agent. These will be merged into the
request to the model.

There are a few attributes that you should not set in this field because they
are manage by the framework: - `tools` - `system_instruction` -
`response_schema`

#### examples

```python
  examples: list[Example] | BaseExampleProvider
```

The few-shot examples for the agent. Research shows that providing few-shot
examples can improve the performance of the agent.

-   **Static Examples**
    -   You can provide a list of static examples. An example is defined as
        follows, where `input` is the input content, and `output` is the
        expected output content.

```python
class Example(BaseModel):
  input: types.Content
  output: list[types.Content]
```

-   **Output List**

    -   The output can be a list of `Content`.
    -   So you can define a sequence of contents as the expected output. For
        example, the model should first make a function call, then generate some
        text.

-   **BaseExampleProvider**

    -   You can also provide an instance of the `BaseExampleProvider` class.
    -   The `BaseExampleProvider` class has a method `get_examples(query: str)`
        and returns a list of `Example`.
    -   With the `BaseExampleProvider`, you can dynamically generate the
        examples based on the query.

#### greeting_prompt

```python
  greeting_prompt: str
```

You can set a prompt that will be send to the model to generate a greeting
message. The greeting prompt will be used when you call the agent with an empty
session and an empty user input.

#### planning

```python
  planning: bool
```

Setting `planning` to True will enable the planning mode for the agent. In
planning mode, the agent will first generate a plan to address the user query,
then execute the plan step by step.

#### code_executor

```python
  code_executor: BaseCodeExecutor
```

The agent you built have the ability to solve problems by writing code and
executing the code.

There are two ways to enable the code execution:

1.  Some models have the ability to execute code directly. For example, the
    Gemini 2.0 model in live mode generates and executes code automatically,
    without the need for a separate code execution tool.

2.  You can set the `code_executor` attribute to an instance of the
    `BaseCodeExecutor` class to enable the code execution. Currently, we have a
    `VertexCodeExecutor` and `UnsafeLocalCodeExecutor` (Since codes generated by
    LLM could be devastating, only use `UnsafeLocalCodeExecutor` for
    prototyping.) class that you can use to execute code on Vertex AI. More code
    executors will be added in the future.

#### input_schema

```python
  input_schema: type[BaseModel]
```

The agent will enforce the input schema when you specify a Pydantic model as
`input_schema`. The input content has to be a JSON string that conforms to the
schema.

#### output_schema

```python
  output_schema: type[BaseModel]
```

The agent will enforce the output schema when you specify a Pydantic model as
`output_schema`. The output content will always be a JSON string that conforms
to the schema.

#### output_key

```python
  output_key: str
```

The agent will store its output to the state variable under the name specified
by the `output_key` attribute.

#### include_contents

```python
  include_contents: Literal['default', 'none']
```

The agent will include the contents of the session history (chat history) by
default. You can set the `include_contents` attribute to `none` to disable this
behavior, in which case the specific agent will not see the chat history. This
is useful when the agent doesn't need to know about the chat history.

## Tools

The ability to use tools separates agents from just the model. Just like the
ability to use tools in a complex and versatile way is considered a defining
characteristic of humans.

In the agent framework, you give tools to your agent via the `tools` attribute.
The `tools` attribute is a list of tools, each tool can be:

-   A python function.
-   A class that implements the `BaseTool` class.

### Python Function Tool

You can define a python function as a tool.

-   **Parameters**

    -   Your function can have any number of parameters.
    -   Each parameter can be any types, as long as the type is JSON
        serializable.
    -   Do not set a default value for your parameters, those are not supported
        by the model.

-   **Return Type**

    -   The return type has to be a dict.
    -   If you return anything that's not a dict, the framework will wrap it
        into a dict with a single key `result`.
    -   Try to be descriptive in your return value. E.g. instead of returning a
        number error code, return a `error_message: str` with human readable
        error message. Remember that this return value is for the model to read
        and understand, rather than for a piece of code to execute.
    -   It's a good practice to have a `status` key to indicate `success`,
        `error`, `pending`, etc, so the model understand the general status of
        the operation.

-   **Docstring**

    -   The docstring of the function will be used as the tool description and
        sent to the model. So the better docstring is, the better the model can
        use the tool.

-   **Simplicity**

    -   Although you have a lot of freedom in defining your function, you should
        keep it simple and easy so the model can use it more accurately.
    -   Having fewer parameters is better than having many parameters.
    -   Use simple data types as much as possible, e.g. `str`, `int`, rather
        than custom classes.
    -   The name of the function and the parameters matters a lot. If you have a
        function called `do_stuff()`, even if you tell the model it's used to
        cancel a flight, the model may still refuse to use it.
    -   Separate complex functions into smaller ones. For example, separate
        `update_profile(profile: Profile)` into `update_name(name: str)`,
        `update_age(age: int)`, etc.

-   **Reference in the Instruction**

    -   You can reference the tool in the instruction by using its name.
    -   If the function's name and docstring is detailed enough, you can focus
        only on when to use the tool in the instruction.
    -   Instruct the agent how to deal with different return values. E.g. if the
        tool returns an error message, should the agent give up, retry, or ask
        for more information?
    -   Tools can be used in sequence, one tool can depend on the output of
        another tool. Describe the sequence in the instruction.

### Tool Context

In your tool function, you can add a special parameter `tool_context:
ToolContext` to get additional information about the context where the tool is
called.

The `ToolContext` class is in the `agents.types` module, and has the following
attributes:

-   `function_call_event_id: str`
    -   The id of the event where the tool call is triggered.
-   `function_call_id: str`
    -   The id of the function call.
-   `state: State`
    -   A dict-like object to read and update the state variables.
-   `actions: EventActions`
    -   Additinal actions that the tool can perform.

The `EventActions` class is in the `agents.events` module, and has the following
attributes to allow the tool to perform additional actions:

-   `skip_summarization: bool`
    -   If set to True, the framework will skip the summarization step for the
        event where the tool is called.
-   `transfer_to_agent: str`
    -   If set, the framework will transfer to the agent with the name specified
        by the `transfer_to_agent` attribute.
-   `escalate: bool`
    -   If set to True, the agent will escalate the query to its parent agent.
        Escalation from a child agent within a LoopFlow means the end of the
        loop.

### AsyncFunctionTool

AsyncFunctionTool is a subclass of FunctionTool. It's designed for tools that
take a long time to complete.

To create an AsyncFunctionTool, you need to define a regular python function,
and wrap it into the `AsyncFunctionTool` class. Like this:
`AsyncFunctionTool(func=your_function)`

AsyncFunctionTool will still call your python function, where you can initiate
the task that could take a long time. You can return an intermediate result to
the model to let the model know that the task is not yet complete. Adding
information like `status: 'pending'`, `progress: 20`,
`estimated_completion_time: '...'`, etc, will help the model provide a
meaningful response to the user.

At a later time, when the operation is finished, you can call the agent with a
new FunctionResponse to provide the final result. At which time the agent will
generate a final response to the user.

### AgentTool

AgentTool allows you to call another agent to perform a task. This is equivalent
to creating a python function, calling another agent with the function
arguments, and use the response of that agent as the return value of the
function.

A AgentTool is different from a child agent:

-   When Agent A calls Agent B as an AgentTool, Agent B's answer is passed to
    Agent A, and Agent A will summarize the answer and generate a response to
    the user. Future user input will continue to be answered by Agent A.
-   When Agent A calls Agent B as a child agent, the responsibility of answering
    the user is completely transferred to Agent B. Agent A will be out of the
    picture. In this case, future user input will be answered by Agent B.

To use an agent as a tool, you can use the `AgentTool` class to wrap the agent.
For example: `tools=[AgentTool(agent=agent_b)]`

AgentTool has the following attributes to customize its behavior:

-   `skip_summarization`
    -   If set to True, the framework will skip calling the LLM to summarize the
        response of the tool agent.

## Callbacks

### Callback Types

You can futher customize the behavior of the agent by defining callbacks. We
support two types of callbacks:

-   BeforeCallbacks are called before the agent performs an action. You can
    modify the action, skip the action, or perform additional actions.
-   AfterCallbacks are called after the agent performs an action. You can use
    this callback to modify the result of the action, or perform additional
    actions.

### Supported Actions

We have BeforeCallbacks and AfterCallbacks for the following actions:

-   Calling an agent.
-   Calling an LLM.
-   Calling a tool.

### List of Callbacks

As a result, we have the following 6 callbacks, all are attributes of the
`Agent` class:

#### before_agent_callback

```python
def before_agent_callback(invocation_context: InvocationContext) -> Content | None
```

-   An invocation can include multiple agent calls. So this callback could be
    called multiple times.
-   If you return a `Content` from this callback, the agent will skip the
    current agent call and use the returned `Content` as the response.

#### after_agent_callback

```python
def after_agent_callback(invocation_context: InvocationContext) -> Content | None
```

-   An invocation can include multiple agent calls. So this callback could be
    called multiple times.
-   If you return a `Content` from this callback, the agent will append the
    returned `Content` as after its own response.

#### before_model_callback

```python
def before_model_callback(
    invocation_context: InvocationContext,
    llm_request: LlmRequest) -> LlmResponse | None
```

-   An agent call can include multiple LLM calls. So this callback could be
    called multiple times.
-   If you return a `LlmResponse` from this callback, the agent will use the
    returned `LlmResponse` as the response and skip calling the model.

#### before_model_callback

```python
def after_model_callback(
    invocation_context: InvocationContext,
    llm_response: LlmResponse) -> LlmResponse | None
```

-   An agent call can include multiple LLM calls. So this callback could be
    called multiple times.
-   If you return a `LlmResponse` from this callback, the agent will use the
    returned `LlmResponse` as the response, instead of the response
    generated by the model.

#### before_tool_callback

```python
def before_tool_callback(
    invocation_context: InvocationContext,
    tool: BaseTool,
    args: dict[str, Any],
    tool_context: ToolContext) -> dict | None
```

-   A model call can include multiple tool calls. So this callback could be
    called multiple times.
-   If you return a `dict` from this callback, the agent will use the
    returned `dict` as the response and skip calling the tool.

#### after_tool_callback

```python
def after_tool_callback(
    invocation_context: InvocationContext,
    tool: BaseTool,
    args: dict[str, Any],
    tool_context: ToolContext,
    response: dict) -> dict | None
```

-   A model call can include multiple tool calls. So this callback could be
    called multiple times.
-   If you return a `dict` from this callback, the agent will use the
    returned `dict` as the response, instead of the response generated by
    the tool.

## Sessions

You don't have to directly manipulate the session object when building an agent.
The framework will manage the session object for you. But it's still useful to
understand what it is and how the session works.

A session in the Agent Framework has two major components:

-   Events: A list of events.
-   State: A dict-like object of state variables.

### Events

Events is just a simple list of event objects. You can think of it as a chat
history, either between a user and an agent, or between different agents. It
does not only record the words from the user or the model, but also all the
actions that the agent performs, including calling a tool, the response of the
tool, calling another agent, etc.

The event list is an append-only list. You can only add events to the list, but
you cannot remove or modify any event. When an event happened, it happened,
there's no way to change it. We design it this way so that the system is simple,
and we can always get back to a specific time to see the exact snapshot of the
system.

### State

The state is a dict-like object that contains all the state variables. You can
access it from these places:

-   From the instruction, you can use the `{var}` syntax to insert the value of
    the state variable named var.
-   From the callbacks, you can access the state variable by
    `invocation_context.state['key']`. You can also update the state variable by
    `invocation_context.state['key'] = value`.
-   From the tools, you can access the state variable by
    `tool_context.state['key']`. You can also update the state variable by
    `tool_context.state['key'] = value`.

State is associated with a particular session. So it's the ideal place to store
information that's useful in the context of this session.

State can be accessed by all the agents in the agent tree, making it an ideal
place to communicate between agents. One agent can perform an action, and store
its result in the state, another agent can then read the result from the state
and continue the work.

## Artifacts

When the model or your tool creates a file, be it an image, a video, a document
or any other format, you can store them as an artifact. An artifact is a file
that's associated with a particular session, and can be accessed by the agents
or your own code.

### Use Cases

-   When your agent work with the user to create / modify a file. E.g. an agent
    that helps user generate and edit an image.
-   When you want the agent to answer questions about a file, or edit the file
    based on the user's instruction.

### Performance Benefits

Another way to handle large files is to store them as bytes in the chat history.
However, this approach has a few drawbacks:

-   It makes the session history slow.
-   It's hard to retrieve the file from the chat history.
-   The bytes will be sent to the model for all requests, even if the
    conversation has nothing to do with those files.

### Accessing Artifacts

There are a few ways to access the artifacts:

-   In the instruction, you can use the `{artifact.var}` syntax to insert the
    text content of the artifact named var. Binary artifacts are not supported
    yet.
-   In the callbacks, you can access the artifact by
    `invocation_context.get_artifact('key')`. You can update the artifact by
    `invocation_context.set_artifact('key', value)`.
-   In the tools, you can access the artifact by
    `tool_context.get_artifact('key')`. You can update the artifact by
    `tool_context.set_artifact('key', value)`.

## Multi-Agent

A single agent and a list tools can go a long way to build a complex system. But
sometimes, separating the logic into multiple agents can improve the performance
and maintainability of the overall system.

These are the times when you can considering using multiple agents:

-   When the instruction of the agent is getting too long, with multiple tasks
    and steps for each task.
-   When you have a more deterministic workflow to run. E.g. for a research
    agent, it always generates a plan, then execute the plan, then summarize the
    findings.

### Hierarchical Agent Tree

```python
  children: list[BaseAgent]
```

You build a multi-agent system by creating a hierarchical agent tree. The root
agent is the entry point of the system, and can call other agents based on how
it's configured.

An agent can have multiple child agents. Child agents can have their own child
agents too. The agent tree can be arbitrarily deep, but for the performance
reason, we recommend a shallower tree.

To form the agent tree, you put other agents as children of a parent agent.

### Flows

```python
  flow: str | BaseFlow | FlowCallable
```

When an agent gets a user query, it can choose to either handle the query
itself, or hand over the query to another agent. This is defined by its `flow`
attribute.

There are a few predefined flows, and you can also define your own flows.

-   `sequential`: The agent will call its children agents one by one in
    sequence.
-   `loop`: The agent will call its children agents in a loop. Until any of the
    child agents sets `tool_context.actions.escalate` to True.
-   `single`: This is a LLM based flow. The agent will call the LLM to answer
    the user query, and call its tools when needed.
-   `auto`: This is a LLM based flow. The agent will call the LLM to answer the
    user query, and call its tools when needed. It can also transfer the query
    to either its children, its siblings, or its parent.
-   Custom flows: You can define your own flows by implementing the `BaseFlow`
    class, or simply define a python function following the interface.
