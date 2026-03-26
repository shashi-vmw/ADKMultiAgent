"""This code contains the source code for the Divide and Conquor candidate generator tool."""

from typing import List

from .prompts.prompt_loader import load_prompt
from .chase_tool import ChaseTool
from .utils.database_manager import get_db_schema_db_id
from .utils.llm_utils import GeminiModel
from vertexai.generative_models import FunctionDeclaration


class DCCandidateGeneratorTool(ChaseTool):
  """Implementation of the Divide and Conquor candidate generator tool."""

  def __init__(
      self,
      db_directory_path: str,
      db_id: str,
      name: str,
      description: str,
      response_count: int = 10,
      model_name: str = "gemini-1.5-pro",
      temperature: float = 0.5,
      prompt_name: str = "divide_and_conquer_prompt",
      **kwargs,
  ):
    super().__init__(
        name=name,
        description=description,
    )
    self.database_path = db_directory_path
    self.database_id = db_id
    self.response_count = response_count
    self.prompt_name = prompt_name
    self.model = GeminiModel(
        model_name=model_name, temperature=temperature, **kwargs
    )

  def parse_response(self, response: str) -> str:
    """Parses the output to extract SQL content from markdown.

    Args:
        response (str): The output string containing SQL query.

    Returns:
        Dict[str, str]: A dictionary with the SQL query.
    """
    try:
      if "<FINAL_ANSWER>" in response and "</FINAL_ANSWER>" in response:
        response = response.split("<FINAL_ANSWER>")[1].split("</FINAL_ANSWER>")[
            0
        ]
      query = (
          response.replace("```sql", "").replace("```", "").replace("\n", " ")
      )
    except ValueError as e:
      print(f"Error in parsing response: {e}")
      query = response
    return query.strip()

  def run(self, question: str, hint: str) -> List[str]:
    """Runs the Divide and Conquor candidate generator tool.

    Args:
        question (str): The question to generate the Query Plan candidates for.
        hint (str): The hint to generate the Query Plan candidates for.

    Returns:
        List[str]: A list of Query Plan candidates.
    """
    prompt = load_prompt(self.prompt_name)
    if "(evidence: " in question:
      user_hint = question.split("(evidence: ")[1].strip()
      if user_hint:
        hint = user_hint
      question = question.split("(evidence: ")[0].strip()
    requests = []
    for _ in range(self.response_count):
      full_db_schema = get_db_schema_db_id(self.database_id, self.database_path)
      requests.append(
          prompt.format(
              QUESTION=question, HINT=hint, DATABASE_SCHEMA=full_db_schema
          )
      )
    responses = self.model.call_parallel(
        requests, parser_func=self.parse_response
    )
    return responses

  def get_function_declaration(self) -> FunctionDeclaration:
    """Returns the function declaration for the Divide and Conquor candidate generator tool."""
    return FunctionDeclaration(
        name=self.name,
        description=self.description,
        parameters={
            "type_": "OBJECT",
            "properties": {
                "question": {
                    "type": "STRING",
                    "description": (
                        "A question without any ambiguity that we want to"
                        " generate a SQL query for. Question should be clear"
                        " without any ambiguity."
                    ),
                },
                "hint": {
                    "type": "STRING",
                    "description": (
                        "A hint to help generate the SQL query.Hint should help"
                        " to identify which columns, tables, etc. to use in the"
                        " SQL query."
                    ),
                },
            },
            "required": ["question", "hint"],
        },
    )
