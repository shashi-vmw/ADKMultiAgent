"""This code contains the source code for the query execution tool."""

import sqlite3

from vertexai.generative_models import FunctionDeclaration

from .chase_tool import ChaseTool
from .utils.execution import execute_sql


class QueryExecutionTool(ChaseTool):
  """Implementation of the query execution tool."""

  def __init__(
      self,
      db_directory_path: str,
      db_id: str,
      name: str,
      description: str,
  ):
    super().__init__(
        name=name,
        description=description,
    )
    self.database_path = db_directory_path
    self.db_id = db_id

  def run(self, sql_query: str) -> str:
    """Runs the query execution tool.

    Example:
      {
        "sql_query": "SELECT * FROM employees WHERE name = 'John'"
      }

    Args:
      sql_query (str): The SQL query to execute.

    Returns:
      str: The output result of the query execution.
    """
    db_path = (
        self.database_path + "/" + self.db_id + "/" + self.db_id + ".sqlite"
    )
    try:
      result = execute_sql(db_path, sql_query, fetch="random")
      return result
    except sqlite3.Error as e:
      return f"Error executing query: {e}"

  def get_function_declaration(self) -> FunctionDeclaration:
    """Returns the function declaration for the query execution tool."""
    return FunctionDeclaration(
        name=self.name,
        description=self.description,
        parameters={
            "type_": "OBJECT",
            "properties": {
                "sql_query": {
                    "type": "STRING",
                    "description": "A SQL query to execute on the database.",
                }
            },
            "required": ["sql_query"],
        },
    )
