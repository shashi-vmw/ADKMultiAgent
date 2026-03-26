"""This code contains the source code for the value retriever tool."""

import pathlib

from vertexai.generative_models import FunctionDeclaration

from .chase_tool import ChaseTool
from .utils.lsh_utils import get_similar_entities


class ValueRetrieverTool(ChaseTool):
  """Implementation of the value retriever tool."""

  def __init__(
      self, db_directory_path: str, db_id: str, name: str, description: str
  ):
    super().__init__(
        name=name,
        description=description,
    )
    self.database_path = pathlib.Path(db_directory_path + "/" + db_id)
    self.database_id = db_id

  def run(self, keywords: list[str]) -> str:
    """Runs the value retriever tool.

    Args:
      keywords: A list of keywords to search in database from the question
        formatted as a list of strings. For example: "keyword1", "keyword2".

    Returns:
      The output of the tool.
    """
    output = ""
    similar_values = get_similar_entities(
        keywords, self.database_path, self.database_id
    )
    for table_name, column_values in similar_values.items():
      for column_name, values in column_values.items():
        output += f"Table: `{table_name}`, Column: `{column_name}`\n"
        for value in values:
          output += f"Value: {value.strip()}, "
        output += "\n"
      output += "---------"
    if not output:
      output = (
          "No similar values found. Call the SQL generator function to"
          " generate SQL queries."
      )
    return output

  def get_function_declaration(self) -> FunctionDeclaration:
    """Returns the function declaration for the value retriever tool."""
    return FunctionDeclaration(
        name=self.name,
        description=self.description,
        parameters={
            "type_": "OBJECT",
            "properties": {
                "keywords": {
                    "type": "STRING",
                    "description": (
                        "A list of keywords to search in database from the"
                        " question formatted as a list of strings. For example:"
                        ' "keyword1", "keyword2".'
                    ),
                }
            },
            "required": ["keywords"],
        },
    )
