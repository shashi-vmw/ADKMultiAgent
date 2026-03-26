"""Database Agent: get data from database (e.g., BQ, AlloyDB) using NL2SQL."""

import logging

from agents.events import Event
from agents.sessions import InMemorySessionService
from agents.tools import ToolContext
from data_agent.database.alloydb import db_agent
from data_agent.database.alloydb import db_tools
from google.genai import types


"""
The following is for testing purpose. It illustrates how to use the tools,
query_generator and query_executor. Because query_generator and query_executor
are not serializable, we don't use them in the agent.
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


"""
Usage:
export GOOGLE_API_KEY=AIzaSyA66wp_IPuCDEB8S4v-9mons9Wz0XPwx6w && export PYTHONPATH=/google/src/cloud/xiaobinma/vertext_agent/google3/experimental/genai/python/agents/samples && python3 test_db_pg_agent.py
"""
if __name__ == '__main__':

  session_service = InMemorySessionService()
  session = session_service.create()
  tool_context = ToolContext(session=session)
  db_settings = db_agent.get_database_settings()
  tool_context.state['database_settings'] = db_settings

  # East Bohemia
  sql_query = db_tools.initial_pg_nl2sql(
      'How many accounts in east Bohemia region?',
      tool_context,
  )

  db_tools.run_db_validation(sql_query, tool_context)

  sql_query = db_tools.initial_pg_nl2sql(
      'How many total accounts in each region (A3 contains region names)?',
      tool_context,
  )

  db_tools.run_db_validation(sql_query, tool_context)
