"""Database Agent: get data from database (e.g., BQ, AlloyDB) using NL2SQL."""

import logging

from google.genai import types

from agents import Agent
from agents.agents.callback_context import CallbackContext

from . import const
from . import db_tools

PG_DATASET_ID = 'financial'
PG_PROJECT_ID = 'cloud-db-nl2sql'

DEFAULT_PG_NL2SQL_METHOD = 'initial_pg_nl2sql'

db_tool_name = DEFAULT_PG_NL2SQL_METHOD


prompt_mapping = {
    'POSTGRES_COT_TEMPLATE': const.POSTGRES_COT_TEMPLATE,
}


logger = logging.getLogger(__name__)


def setup_before_agent_callback(callback_context: CallbackContext):
  """Setup the agent."""

  logger.info('setup_before_agent_call.db_agent')
  if 'database_settings' not in callback_context.state:
    callback_context.state['database_settings'] = (
        db_tools.get_database_settings()
    )
    print('\n Add database_settings in db_agent.')


database_agent = Agent(
    model='gemini-2.0-flash-exp',
    name='database_agent_magic',
    instruction=f"""
      You are an AI assistant that converts natural language question into Postgres SQL query - MUST USIGN GIVEN TOOLS.
      Your job is to help users generate SQL answers from natural language questions (inside Nl2sqlInput).
      You should proeuce the result as NL2SQLOutput.

      Use the provided tools to help generate the most accurate SQL:
      1. First, use {db_tool_name} tool to generate initial SQL from the question.
      2. You should also validate the SQL you have created for syntax and function errors (Use run_db_validation tool). If there are any errors, you should go back and address the error in the SQL. Recreate the SQL based by addressing the error.
      4. Generate the final result in JSON format with four keys: "explain", "sql", "sql_results", "nl_results".
          "explain": "write out step-by-step reasoning to explain how you are generating the query based on the schema, example, and question.",
          "sql": "Output your generated SQL!",
          "sql_results": "raw sql execution query_result from run_db_validation if it's available, otherwise None",
          "nl_results": "Natual language about results, otherwise it's None if generated SQL is invalid"
      ```
      You should pass one tool call to another tool call as needed!

      NOTE: you should ALWAYS USE THE TOOLS ({db_tool_name} AND run_db_validation) to generate SQL, not make up SQL WITHOUT CALLING TOOLS.

""",
    tools=[
        db_tools.initial_pg_nl2sql,
        db_tools.run_db_validation,
    ],
    flow='auto',
    before_agent_callback=setup_before_agent_callback,
    generate_content_config=types.GenerateContentConfig(temperature=0.01),
)

"""
The following is for testing purpose. It illustrates how to use the tools,
query_generator and query_executor. Because query_generator and query_executor
are not serializable, we don't use them in the agent.
We can always create them in the agent when the tools are called though.
if __name__ == '__main__':

    schema_query = const.SIMPLE_SCHEMA_QUERY

    alloydb_engine = create_alloydb_pg_engine(
        instance_connection_name=const.EVAL_ALLOYDB_INSTANCE,
        db_user=const.DB_USERNAME,
        db_pass=const.DB_PASSWORD,
        db_name=PG_DATASET_ID,
    )

    with alloydb_engine.connect() as conn:
      print(f'schema_query {schema_query}')
      result = conn.execute(text(schema_query))
      print(f'Loaded schema for {PG_DATASET_ID}')
      headers = tuple(result.keys())
      rows = result.fetchall()
      print(f'Loaded headers {headers}')
      print(f'Loaded rows {rows}')

    schema_with_comments = generate_ddl(rows, PG_DATASET_ID)
    values = dict()
    values['schema'] = schema_with_comments
    base_prompt = prompt_mapping.get('POSTGRES_COT_TEMPLATE').format(**values)
    # SimpleGeminiGenerator
    query_generator = SimpleGeminiGenerator( # MagicSQLGenerator(
        # db_engine=alloydb_engine,
        location=const.DEFAULT_GCP_PROJECT_LOCATION,
        project_id=PG_PROJECT_ID,
        vertex_model=const.DEFAULT_VERTEX_MODEL, # MODEL_GEMINI_1_5_PRO,
        base_prompt=base_prompt,
        )

    query_executor = SQLQueryExecutor(alloydb_engine)

    # East Bohemia
    sql_query = db_tools.initial_pg_nl2sql(
        # 'How many accounts in east Bohemia region?',
        'How many total accounts in each region (A3 contains region names)?',
        query_generator,
        )

    db_tools.run_db_validation(sql_query, query_executor)
"""
