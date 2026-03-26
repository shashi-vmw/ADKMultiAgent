"""This file contains the tools used by the database agent."""

import datetime
import logging
import os
import re
import time
from typing import Tuple

from agents.tools import ToolContext
from google.genai import Client
import google.generativeai as genai

from vertexai.preview.generative_models import GenerationConfig, GenerativeModel

from sqlalchemy import text


from .const import EVAL_ALLOYDB_INSTANCE, DB_PASSWORD, DB_USERNAME
from . import const

from .utils import create_alloydb_pg_engine, generate_ddl


PG_DATASET_ID = 'financial'
PG_PROJECT_ID = 'cloud-db-nl2sql'

DEFAULT_PG_NL2SQL_METHOD = 'initial_pg_nl2sql'

prompt_mapping = {
    'POSTGRES_COT_TEMPLATE': const.POSTGRES_COT_TEMPLATE,
}

llm_client = Client()

MAX_NUM_ROWS = 80


logger = logging.getLogger(__name__)

database_settings = None


def get_database_settings():
  """Get database settings."""
  global database_settings

  logger.info('get_database_settings')
  if database_settings is None:
    database_settings = update_database_settings()
  return database_settings


def update_database_settings():
  """Update database settings."""
  global database_settings

  logger.info('update_database_settings.Creating AlloyDB engine...')

  alloydb_engine = create_alloydb_pg_engine(
      instance_connection_name=const.EVAL_ALLOYDB_INSTANCE,
      db_user=const.DB_USERNAME,
      db_pass=const.DB_PASSWORD,
      db_name=PG_DATASET_ID,
  )

  schema_query = const.SIMPLE_SCHEMA_QUERY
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

  database_settings = {
      'pg_project_id': PG_PROJECT_ID,
      'pg_dataset_id': PG_DATASET_ID,
      'pg_ddl_schema': schema_with_comments,
      'base_prompt': base_prompt,
      'generation_config': {'temperature': 0.1},
  }
  return database_settings


def generate(human_language_question: str, tool_context: ToolContext) -> Tuple[str, float]:
    """Generates a SQL query string based on a human-readable question by utilizing the Gemini model.

    Also returns the time spent in generating the SQL query.

    Args:
        generahuman_language_questionte (str): The human-readable question to be
          converted into a SQL query.

    Returns:
        tuple:
            - str: The generated SQL query as a string.
            - float: The time spent in the generation process in seconds.
    """

    base_prompt = tool_context.state['database_settings']['base_prompt']

    """
    start_time = time.time()
    response = llm_client.models.generate_content(
      model='gemini-2.0-flash-exp',
      contents=base_prompt + human_language_question,
      config={'temperature': 0.1},
    )

    end_time = time.time()
    time_spent = end_time - start_time

    response_text = ""
    # print(f"Original response: {response_text}")
    if "<FINAL_ANSWER>" in response.text and "</FINAL_ANSWER>" in response.text:
      response_text = response.text.split("<FINAL_ANSWER>")[1].split(
          "</FINAL_ANSWER>"
      )[0]

    output_query = (
        response_text.replace("```sql", "")
        .replace("```", "")
        .replace("\n", " ")
    )
    """

    # The Magic version is too old so the following may need to be updated later.

    # Replace escaped single quotes with double quotes
    human_language_question = human_language_question.replace("\\'", "\"")
    #Replace single quotes with double quotes
    human_language_question = human_language_question.replace("\'", "\"")

    print(f"generate human_language_question after cleanup:for {human_language_question}")

    magic_get_sql = const.MAGIC_GET_SQL_AGENTIC.format(
        "gemini-pro-1_5_flash-nl2sql",
        # const.DEFAULT_VERTEX_MODEL,  # Model gemini-2.0-flash-exp does not exist
        human_language_question)

    alloydb_engine = create_alloydb_pg_engine(
        instance_connection_name=EVAL_ALLOYDB_INSTANCE,
        db_user=DB_USERNAME,
        db_pass=DB_PASSWORD,
        db_name=PG_DATASET_ID,
        )

    output_query = ""

    start_time = time.time()

    with alloydb_engine.connect() as connection:
      # with connection.cursor() as cur:
      with connection.begin():
        print("\n ----- Executing MagicSQLGenerator -----\n")
        print(magic_get_sql)

        # result = connection.execute(text(magic_get_sql))

        try:
          results = connection.execute(text(magic_get_sql))
          fetchall_results = results.fetchall()
          output_query = fetchall_results[0][0]
          print(f"output_query: {output_query}")
        except Exception as err:
          print(f"Error generating query: {err}")
          raise err

    end_time = time.time()
    time_spent = end_time - start_time

    return output_query, time_spent


def initial_pg_nl2sql(
    question: str,
    tool_context: ToolContext,
) -> str:
  """Generates an initial SQL query from a natural language question.

  Args:
      question (str): Natural language question.

  Returns:
      str: An SQL statement to answer this question.
  """

  print(f"initial_pg_nl2sql question:for {question}")

  try:
    generated_query, _ = generate(question, tool_context)
  except Exception as e:
    print(f"initial_pg_nl2sql.Error generating query for : {e}")
    return None

  print(f"initial_pg_nl2sql.Generated query:{generated_query}")

  tool_context.state['sql_query'] = generated_query

  return generated_query


def run_db_validation(
    sql_string: str,
    tool_context: ToolContext,
) -> str:
  """Validates AlloyDB SQL syntax and functionality.

  This function validates the provided SQL string by attempting to execute it
  against AlloyDB in dry-run mode. It performs the following checks:

  1. **SQL Cleanup:**  Preprocesses the SQL string using a `cleanup_sql`
  function
  2. **DML/DDL Restriction:**  Rejects any SQL queries containing DML or DDL
     statements (e.g., UPDATE, DELETE, INSERT, CREATE, ALTER) to ensure
     read-only operations.
  3. **Syntax and Execution:** Sends the cleaned SQL to BigQuery for validation.
     If the query is syntactically correct and executable, it retrieves the
     results.
  4. **Result Analysis:**  Checks if the query produced any results. If so, it
     formats the first few rows of the result set for inspection.

  Args:
      sql_string (str): The SQL query string to validate.

  Returns:
      str: A message indicating the validation outcome. This includes:
           - "Valid SQL. Results: ..." if the query is valid and returns data.
           - "Valid SQL. Query executed successfully (no results)." if the query
              is valid but returns no data.
           - "Invalid SQL: ..." if the query is invalid, along with the error
              message from BigQuery.
  """

  def cleanup_sql(sql_string):
    """Processes the SQL string to get a printable, valid SQL string."""

    # 1. Remove backslashes escaping double quotes
    sql_string = sql_string.replace('\\"', '"')

    # 2. Remove backslashes before newlines (the key fix for this issue)
    sql_string = sql_string.replace('\\\n', '\n')  # Corrected regex

    # 3. Replace escaped single quotes
    sql_string = sql_string.replace("\\'", "'")

    # 4. Replace escaped newlines (those not preceded by a backslash)
    sql_string = sql_string.replace('\\n', '\n')

    # 5. Replace ending semicolon
    sql_string = sql_string.replace(';', '')

    # 6. Add limit clause if not present
    if 'limit' not in sql_string.lower():
      sql_string = sql_string + ' limit ' + str(MAX_NUM_ROWS)

    return sql_string

  print(f'Validating SQL: {sql_string}')
  sql_string = cleanup_sql(sql_string)

  final_result = {'query_result': None, 'error_message': None}

  # More restrictive check for Postgres - disallow DML and DDL
  # Magic should have already done this.
  if re.search(
      r'(?i)(update|delete|drop|insert|create|alter|truncate|merge)', sql_string
  ):
    final_result['error_message'] = (
        'Invalid SQL: Contains disallowed DML/DDL operations.'
    )
    return final_result

  print(f'Validating SQL (after cleanup): {sql_string}')

  generated_query_result = ""
  time_spent = None

  alloydb_engine = create_alloydb_pg_engine(
      instance_connection_name=EVAL_ALLOYDB_INSTANCE,
      db_user=DB_USERNAME,
      db_pass=DB_PASSWORD,
      db_name=PG_DATASET_ID,
  )

  with alloydb_engine.connect() as conn:
    print(f'sql_string {sql_string}')
    result = conn.execute(text(sql_string))
    print(f'Loaded schema for {PG_DATASET_ID}')
    headers = tuple(result.keys())
    generated_query_result = result.fetchall()
    print(f'Loaded headers {headers}')
    print(f'Loaded rows {generated_query_result}')

    results = []
    for row_data in generated_query_result:
      row = {}
      for i, header in enumerate(headers):
        row[header] = row_data[i]
      results.append(row)

    rows = [
        {
            key: (value)
            for (key, value) in row.items()
        }
        for row in results
        ][:MAX_NUM_ROWS]
    final_result['query_result'] = rows
    tool_context.state['query_result'] = rows

  print(f'time_spent: {time_spent}')

  print('\n run_db_validation final_result: \n', final_result)

  return final_result
