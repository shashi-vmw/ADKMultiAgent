import logging
import os

from agents import Agent
from agents.tools.agent_tool import AgentTool
from agents.tools import ToolContext
from dotenv import load_dotenv
from pydantic import BaseModel

from .dc_generator_tool import DCCandidateGeneratorTool
from .get_db_value_tool import ValueRetrieverTool
from .pairwise_comparator_tool import PickerAgent
from .qp_generator_tool import QPCandidateGeneratorTool
from .query_execution_tool import QueryExecutionTool
from .selfconsistency_tool import self_consistency_picker


load_dotenv(override=True)


BIRD_DATABASES_PATH = os.getenv('BIRD_DATABASES_PATH')
PICKER_ENDPOINT = os.getenv('PICKER_ENDPOINT')
AVAILABLE_DATABASES = [
    'california_schools',
    'toxicology',
    'financial',
    'debit_card_specializing',
    'thrombosis_prediction',
    'codebase_community',
    'european_football_2',
    'student_club',
    'card_games',
    'formula_1',
    'superhero',
]
NUMBER_OF_CANDIDATES = 8
SELECTED_DATBASE = None


AVAILABLE_QUERY_PICKING_METHODS = ['self_consistency', 'pairwise_comparison']


class QueryGeneratorAgentInput(BaseModel):
  question: str


class QueryGeneratorAgentOutput(BaseModel):
  candidate_queries: list[str]


QUERY_GENRATOR_AGENT_INSTRUCTION = """
Your a helpful SQL query generator agent.
Your job is to help the user to generate some candidate queries for their questions.


You have access to the following tools:
- execute_query: Tool to execute a SQL query. This tool receives a SQL query and returns at most 10 random rows from the result or an exception if the query fails.
- find_relevant_values: Tool to retrieve values from the database. Input to this tool is a list of keywords like ["data_value_1", "data_value_2"]. and the output is the tables and columns that contain similar values.
- generate_query_with_query_plan: Tool to generate candidates based on query plan methodology for a given question and hint. This tool receives a question and a hint and returns a list of query plan candidates.
- generate_query_with_divide_and_conquer: Tool to generate candidates based on divide and conquer methodology a given question and hint. This tool receives a question and a hint and returns a list of divide and conquer candidates.


Here is the plan you should follow when provided with a question from the user:
1. Use the find_relevant_values tool to find the tables and columns that contain similar values to the keywords in the question.
2. Use the information from the find_relevant_values tool to construct a hint that can be used to generate the candidate queries.
3. Use the generate_query_with_query_plan tool to generate some candidate queries based on the question and the hint generated in step 2.
4. Use the generate_query_with_divide_and_conquer tool to generate some candidate queries based on the question and the hint generated in step 2.
5. Check if all of the candidate queries generated in step 3 and 4 are syntactically correct by executing them using the execute_query tool.
6. Fix the candidate queries that have syntax errors.
7. Return all candidate queries that are syntactically correct to user.


**Note:** Never generate queries yourself. Always use the `generate_query_with_query_plan` or `generate_query_with_divide_and_conquer` tools to generate the candidate queries. These tools have access to specific information about the database schema, that you do not have.
"""


MANAGER_AGENT_INSTRUCTION = f"""
Your a helpful database manager agent and your name is Chase_SQL_Agent.


Your job is to interact with the user to help them answer their questions about the database.


Here are the available databases:
{AVAILABLE_DATABASES}


Here are the available query picking methods:
{AVAILABLE_QUERY_PICKING_METHODS}


Always make sure that the picking method and database are selected before interacting with the QueryGeneratorAgent.
For picking the best query from the list of candidate_queries:
 - If the user selected pairwise_comparison:
   - Pass all of the queries to the pairwise_comparison tool to pick the best query, which uses a LLM to compare the queries and pick the best one.
 - If the user selected self_consistency:
   - Pass all of the queries to the self_consistency tool to pick the best query, which uses the execution results of the queries to pick the best query.
 - return the selected query to the user.


Below is the plan that you should follow to help the user:
1. First explain to the user what are the available databases and ask them to select one. Then use the select_database tool to record the database ID that the user has selected.
2. Ask the user about which query picking method they want to use. Then use the select_query_picking_method tool to record the query picking method that the user has selected.
3. Now you can interact with the QueryGeneratorAgent to help the user generate the candidate queries for their questions. This agent will return the candidate queries for their questions.
4. Based on the method user selected for picking the queries, pick the best query from the list of candidate queries.
 4.1 If the user selected the self_consistency method, use the self_consistency tool to pick the best query from the list of candidate queries.
 4.2 If the user selected the pairwise_comparison method, use the pairwise_comparison tool to pick the best query from the list of candidate queries.
5. Use the execute_query tool to execute the selected query and return the result to the user. Please be aware that the execute_query tool will return at most 10 random rows from the result (Notify the user about this fact).
"""


MANAGER_AGENT_GREETING_PROMPT = """
Hello! Who are you? and what can you do?
"""


def pairwise_comparison(
    queries: list[str], question: str, tool_context: ToolContext
) -> str:
  """Runs the pairwise comparison picker tool.

  Example:
    {
      "queries": ["SELECT * FROM employees WHERE name = 'John'",
      "SELECT * FROM employees WHERE name = 'Jane'"],
      "question": "What is the total number of employees in the employees
      table?",
    }


  Args:
    queries (list[str]): The list of queries to pick from.
    question (str): The original user question.
    tool_context (ToolContext): The function context to update.

  Returns:
    str: The selected query.
  """
  if 'db_id' not in tool_context.state and not SELECTED_DATBASE:
    return 'tell the CHASE_SQL_Agent agent that the db_id is not set'
  try:
    return PickerAgent(
        db_id=SELECTED_DATBASE,
        db_directory_path=BIRD_DATABASES_PATH,
        question=question,
        candidate_queries=queries,
        picker_model_endpoint=PICKER_ENDPOINT,
    ).agent_run()
  except Exception as e:  # pylint: disable=broad-exception-caught
    return f'Error in pairwise_comparison: {e}'


def self_consistency(queries: list[str], tool_context: ToolContext) -> str:
  """Runs the self consistency picker tool.

  Example:
    {
      "queries": ["SELECT * FROM employees WHERE name = 'John'",
      "SELECT * FROM employees WHERE name = 'Jane'"]
    }


  Args:
    queries (list[str]): The list of queries to pick from.
    tool_context (ToolContext): The function context to update.

  Returns:
    str: The selected query.
  """
  if 'db_id' not in tool_context.state and not SELECTED_DATBASE:
    return 'tell the CHASE_SQL_Agent agent that the db_id is not set'
  try:
    return self_consistency_picker(
        db_id=SELECTED_DATBASE,
        db_directory_path=BIRD_DATABASES_PATH,
        queries=queries,
    )
  except Exception as e:  # pylint: disable=broad-exception-caught
    return f'Error in self_consistency_picker: {e}'


def execute_query(query: str, tool_context: ToolContext) -> str:
  """Runs the query execution tool.

  Example:
    {
      "query": "SELECT * FROM employees WHERE name = 'John'"
    }


  Args:
    query (str): The SQL query to execute.
    tool_context (ToolContext): The function context to update.

  Returns:
    str: String containing the output of the query execution.
  """
  if 'db_id' not in tool_context.state and not SELECTED_DATBASE:
    return 'tell the CHASE_SQL_Agent agent that the db_id is not set'
  if not isinstance(query, str):
    return 'query must be a string'
  query_execution_tool = QueryExecutionTool(
      db_directory_path=BIRD_DATABASES_PATH,
      db_id=SELECTED_DATBASE,
      name='query_execution',
      description=(
          'Tool to execute a SQL query. This tool receives a SQL query and'
          ' returns at most 10 random rows from the result or an exception if'
          ' the query fails.'
      ),
  )
  try:
    return query_execution_tool.run(query)
  except Exception as e:  # pylint: disable=broad-exception-caught
    return f'Error in execute_query: {e}'


def find_relevant_values(keywords: list[str], tool_context: ToolContext) -> str:
  """Runs the value retriever tool.

  Example:
    {
      "keywords": ["data_value_1", "data_value_2"]
    }


  Args:
      keywords: A list of keywords to search in database formatted as a list of
        strings. For example: "keyword1", "keyword2".
      tool_context: The function context to update.

  Returns:
    List of tables and columns that contain similar values.
  """
  logging.info('========================================')
  logging.info(tool_context.state)
  logging.info(SELECTED_DATBASE)
  logging.info('========================================')
  if 'db_id' not in tool_context.state and not SELECTED_DATBASE:
    return 'tell the CHASE_SQL_Agent agent that the db_id is not set'
  if not isinstance(keywords, list):
    return 'keywords must be a list of strings'
  try:
    get_db_values = ValueRetrieverTool(
        name='get_db_values',
        description=(
            'Tool to retrieve values from the database. Input to this tool is a'
            ' list of keywords like "data_value_1", "data_value_2". and the'
            ' output is the tables and columns that contain these values.'
        ),
        db_directory_path=BIRD_DATABASES_PATH,
        db_id=SELECTED_DATBASE,
    )
    return get_db_values.run(keywords)
  except Exception as e:  # pylint: disable=broad-exception-caught
    return f'Error in find_relevant_values: {e}'


def generate_query_with_query_plan(
    question: str, hint: str, tool_context: ToolContext
) -> list[str]:
  """Generate some candidates queries for a given question and hint.

  The candidates are generated based on query plan methodology.


  Example:
    {
      "question": "What is the total number of employees in the employees
      table?",
      "hint": "Use the `employees` table to find the total number of employees."
    }


  Args:
    question (str): The question to generate the query for.
    hint (str): The hint to help generate the query.
    tool_context (ToolContext): The function context to update.

  Returns:
    List[str]: A list of Query Plan candidates queries.
  """
  logging.info('========================================')
  logging.info(tool_context.state)
  logging.info(SELECTED_DATBASE)
  logging.info('========================================')
  if 'db_id' not in tool_context.state and not SELECTED_DATBASE:
    return 'tell the CHASE_SQL_Agent agent that the db_id is not set'
  if not isinstance(question, str):
    return 'question must be a string'
  if not isinstance(hint, str):
    return 'hint must be a string'
  try:
    qp_candidate_generator = QPCandidateGeneratorTool(
        name='qp_candidate_generator',
        description=(
            'A tool to generate candidates based on query plan methodology for'
            ' a given question and hint. This tool receives a question and a'
            ' hint and returns a list of query plan candidates.'
        ),
        response_count=NUMBER_OF_CANDIDATES // 2,
        db_directory_path=BIRD_DATABASES_PATH,
        db_id=SELECTED_DATBASE,
    )
    return qp_candidate_generator.run(question, hint)
  except Exception as e:  # pylint: disable=broad-exception-caught
    return f'Error in generate_query_with_query_plan: {e}'


def generate_query_with_divide_and_conquer(
    question: str, hint: str, tool_context: ToolContext
) -> list[str]:
  """Generate some candidates queries for a given question and hint.

  The candidates are generated based on divide and conquer methodology.


  Example:
    {
      "question": "What is the total number of employees in the employees
      table?",
      "hint": "Use the `employees` table to find the total number of employees."
    }


  Args:
    question (str): The question to generate the query for.
    hint (str): The hint to help generate the query.
    tool_context (ToolContext): The function context to update.

  Returns:
    List[str]: A list of Divide and Conquer candidates queries.
  """
  logging.info('========================================')
  logging.info(tool_context.state)
  logging.info(SELECTED_DATBASE)
  logging.info('========================================')
  if 'db_id' not in tool_context.state and not SELECTED_DATBASE:
    return 'tell the CHASE_SQL_Agent agent that the db_id is not set'
  if not isinstance(question, str):
    return 'question must be a string'
  if not isinstance(hint, str):
    return 'hint must be a string'
  try:
    dc_candidate_generator = DCCandidateGeneratorTool(
        name='dc_candidate_generator',
        description=(
            'A tool to generate candidates based on divide and conquer'
            ' methodology a given question and hint. This tool receives a'
            ' question and a hint and returns a list of divide and conquer'
            ' candidates.'
        ),
        response_count=NUMBER_OF_CANDIDATES // 2,
        db_directory_path=BIRD_DATABASES_PATH,
        db_id=SELECTED_DATBASE,
    )
    return dc_candidate_generator.run(question, hint)
  except Exception as e:  # pylint: disable=broad-exception-caught
    return f'Error in generate_query_with_query_plan: {e}'


def select_database(db_id: str, tool_context: ToolContext) -> str:
  """Select a database from the list of databases.

  Example:
    {
      "db_id": "california_schools"
    }


  Args:
    db_id (str): The database ID to select.
    tool_context (ToolContext): The function context to update.

  Returns:
    str: Confirmation that the database has been selected.
  """
  global SELECTED_DATBASE
  if db_id not in AVAILABLE_DATABASES:
    return f'Database {db_id} is not available'
  tool_context.state['db_id'] = db_id
  SELECTED_DATBASE = db_id
  return f'OK, you have selected {db_id} as your database.'


def select_number_of_candidates(
    number_of_candidates: int, tool_context: ToolContext
) -> str:
  """Select the number of candidates to generate.

  Example:
    {
      "number_of_candidates": 8
    }


  Args:
    number_of_candidates (int): The number of candidates to generate.
    tool_context (ToolContext): The function context to update.

  Returns:
    str: Confirmation that the number of candidates has been selected.
  """
  if number_of_candidates < 2:
    return 'Number of candidates must be at least 2'
  tool_context.state['number_of_candidates'] = number_of_candidates
  return (
      f'OK, you have selected {number_of_candidates} as the number of'
      ' candidates to generate.'
  )


def select_query_picking_method(
    query_picking_method: str, tool_context: ToolContext
) -> str:
  """Select the query picking method.

  Example:
    {
      "query_picking_method": "self_consistency"
    }


  Args:
    query_picking_method (str): The query picking method to select.
    tool_context (ToolContext): The function context to update.
  """
  if query_picking_method not in AVAILABLE_QUERY_PICKING_METHODS:
    return f'Query picking method {query_picking_method} is not available'
  tool_context.state['query_picking_method'] = query_picking_method
  return (
      f'OK, you have selected {query_picking_method} as the query picking'
      ' method.'
      f'OK, you have selected {query_picking_method} as the query picking'
      ' method.'
  )


query_generator_agent = Agent(
    model='gemini-1.5-pro',
    name='QueryGeneratorAgent',
    instruction=QUERY_GENRATOR_AGENT_INSTRUCTION,
    tools=[
        execute_query,
        find_relevant_values,
        generate_query_with_query_plan,
        generate_query_with_divide_and_conquer,
    ],
    flow='auto',
    output_key='candidate_queries',
)


root_agent = Agent(
    model='gemini-1.5-pro-002',
    name='CHASE_SQL_Agent',
    instruction=MANAGER_AGENT_INSTRUCTION,
    greeting_prompt=MANAGER_AGENT_GREETING_PROMPT,
    tools=[
        AgentTool(agent=query_generator_agent),
        select_database,
        self_consistency,
        pairwise_comparison,
        execute_query,
        select_query_picking_method,
    ],
    # children=[query_generator_agent],
    flow='auto',
)
