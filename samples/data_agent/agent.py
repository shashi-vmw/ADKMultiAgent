"""Top level agent for data agent multi-agents.

-- it get data from database (e.g., BQ, AlloyDB) using NL2SQL
-- then, it use NL2Py to do further data analysis as needed
"""

from google.genai import types

from agents import Agent
from agents.tools import ToolContext
from agents.tools import load_artifacts
from agents.tools.agent_tool import AgentTool

FLAT_USE_DS_AGENT_GEN_EXEC = True
DEFAULT_DATABASE = 'BigQuery'


from .data_science.ds_agent import root_agent as analytics_agent
from .database.alloydb.db_agent import database_agent as pg_db_agent
from .database.bigquery.db_agent import database_agent as bq_db_agent
from .intent_understanding.agent import intent_agent
from .utils import extract_json_from_model_output

###########################################################################
# Data agents implementation with children agents.
###########################################################################
root_agent_ = Agent(
    model='gemini-2.0-flash-exp',
    name='root_agent',
    instruction="""
You are an AI assistant answering data-related questions using provided tools.

First, use intent_agent to understand the user's intent.
If the intent is to access the database, use database_agent to generate SQL.
If the intent is to further analyze the data, use analytics_agent to generate Python code.


**Respond:** Return `RESULT` AND `EXPLANATION`. Please USE the MARKDOWN format (not JSON) with the following sections:

    * **Result:**  "Natural language summary of the data agent findings"
    * **Explanation:**  "Step-by-step explanation of how the result was derived.",

""",
    children=[
        intent_agent,
        bq_db_agent if DEFAULT_DATABASE == 'BigQuery' else pg_db_agent,
        analytics_agent,
    ],
    flow='sequential',
    planning=False,
)

###########################################################################
# Data agents implementation with agent as tools.
###########################################################################

instruction_prompt = """You are an AI assistant answering data-related questions using provided tools. **Never generate answers directly; always USING THE GIVEN TOOLS.**

**Workflow:**

1. **Understand Intent TOOL (`call_intent_understanding`):**  This tool classifies the user question and returns a JSON with one of four structures:

    * **Greeting:** Contains a `greeting_message`. Return this message directly.
    * **Use Database:** Contains a `use_database`. Return "Using database XYZ".
    * **Out of Scope:**  Return: "Your question is outside the scope of this database. Please ask a question relevant to this database."
    * **SQL Query Only:** Contains `nl_to_sql_question`. Proceed to Step 2.
    * **SQL and Python Analysis:** Contains `nl_to_sql_question` and `nl_to_python_question`. Proceed to Step 2.

2. **Retrieve Data TOOL (`call_db_agent` - if applicable):**  If Step 1 returned `nl_to_sql_question` is not 'N/A', use this tool with `question: nl_to_sql_question` to query the database.

3. **Analyze Data TOOL (`call_ds_agent` - if applicable):**  If Step 1 returned `nl_to_python_question` is not 'N/A', use this tool with `question: nl_to_python_question` to perform analysis.

4. **Respond:** Return `RESULT` AND `EXPLANATION`, and optionally `GRAPH` if there are any. Please USE the MARKDOWN format (not JSON) with the following sections:

    * **Result:**  "Natural language summary of the data agent findings"

    * **Explanation:**  "Step-by-step explanation of how the result was derived.",

    * **Graph:**  (this field is optional): "Filename of any plot generated in Step 3. Leave empty if no plot was generated."

**Tool Usage Summary:**

* **Greeting/Out of Scope:** `call_intent_understanding` only.
* **SQL Query:** `call_intent_understanding` then `call_db_agent`.
* **SQL & Python Analysis:** `call_intent_understanding`, `call_db_agent`, then `call_ds_agent`.

**Key Reminder:**
 * **Do not fabricate any answers. Rely solely on the provided tools. ALWAYS USE call_intent_understanding FIRST!**
 * **DO NOT generate python code, ALWAYS USE call_ds_agent to generate further analysis if nl_to_python_question is not N/A!**
 * **IF call_ds_agent is called with valid result, JUST SUMMARIZE ALL RESULTS FROM PREVIOU STEPS USING REPOSNE FORMAT!**
    """


def call_intent_understanding(
    question: str,
    tool_context: ToolContext,
):
  """Tool to do intent understanding."""
  agent_tool = AgentTool(agent=intent_agent)
  intent_agent_output_txt = agent_tool.call(
      args={'request': question}, tool_context=tool_context
  )

  intent_agent_output = extract_json_from_model_output(intent_agent_output_txt)
  tool_context.state['intent_agent_output'] = intent_agent_output
  if 'use_database' in intent_agent_output:
    tool_context.state['all_db_settings']['use_database'] = intent_agent_output[
        'use_database'
    ]

  return intent_agent_output


def call_db_agent(
    question: str,
    tool_context: ToolContext,
):
  """Tool to call database (nl2sql) agent."""
  print(
      '\n call_db_agent.use_database:'
      f' {tool_context.state["all_db_settings"]["use_database"]}'
  )
  database_agent = (
      bq_db_agent
      if tool_context.state['all_db_settings']['use_database'] == 'BigQuery'
      else pg_db_agent
  )
  agent_tool = AgentTool(agent=database_agent)
  db_agent_output = agent_tool.call(
      args={'request': question}, tool_context=tool_context
  )
  tool_context.state['db_agent_output'] = db_agent_output
  return db_agent_output


def call_ds_agent(
    question: str,
    tool_context: ToolContext,
):
  """Tool to call data science (nl2py) agent."""

  if question == 'N/A':
    return tool_context.state['db_agent_output']

  input_data = tool_context.state['query_result']

  question_with_data = f"""
  Question to answer: {question}

  Actual data to analyze prevoius quesiton is already in the following:
  {input_data}

  """

  agent_tool = AgentTool(agent=analytics_agent)
  ds_agent_output = agent_tool.call(
      args={'request': question_with_data}, tool_context=tool_context
  )
  tool_context.state['ds_agent_output'] = ds_agent_output
  return ds_agent_output


root_agent = Agent(
    # model='gemini-2.0-flash-exp',
    model='gemini-1.5-flash-002',
    name='data_agent_multi_agents',
    instruction=instruction_prompt,
    tools=[
        call_intent_understanding,
        call_db_agent,
        call_ds_agent,
        load_artifacts,
    ],
    greeting_prompt='',
    generate_content_config=types.GenerateContentConfig(temperature=0.01),
    flow='auto',
)
