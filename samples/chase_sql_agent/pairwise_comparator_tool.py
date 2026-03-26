"""This code contains the source code for the picker agent."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import logging
import sqlite3
import time
from typing import Any, List, Tuple

import numpy as np

from .prompts.prompt_loader import load_prompt
from .utils.context_manager_utils import load_tables_description
from .utils.database_manager import get_database_schema
from .utils.execution import execute_sql
from .utils.llm_utils import GeminiModel


class PickerAgent:
  """The picker agent."""

  def __init__(
      self,
      db_id: str,
      question: str,
      db_directory_path: str,
      candidate_queries: list[str],
      picker_model_endpoint: str,
      hint: str = "",
      prompt_name: str = "picker_prompt",
      cache_name: str | None = None,
      **kwargs,
  ):
    """Initialize the picker agent.

    Args:
      db_id: The database id.
      question: The question.
      db_directory_path: The database directory path.
      candidate_queries: A list of candidate queries.
      picker_model_endpoint: The picker model endpoint.
      hint: The hint.
      prompt_name: The prompt name.
      cache_name: The cache name.
      **kwargs: Additional keyword arguments.
    """
    self.question = question
    self.hint = hint
    self.db_id = db_id
    self.db_directory_path = db_directory_path
    self.queries = candidate_queries
    self.picker_model_endpoint = picker_model_endpoint
    self.prompt_name = prompt_name
    self.prompt = load_prompt(self.prompt_name)
    finetuned_model = cache_name is None
    self.picker_model = GeminiModel(
        model_name=picker_model_endpoint,
        cache_name=cache_name,
        finetuned_model=finetuned_model,
        **kwargs,
    )
    self.filtered_candidates = []
    self.selected_query = ""
    self.comparison_matrix = []
    self.scores = []
    self.execution_time = 0

  def _filter_queries(self, queries: list[str]) -> List[Tuple[str, str]]:
    """Filters the queries.

    Args:
        queries: A list of SQL queries.

    Returns:
        A list of filtered queries and their execution results.
    """
    filtered_queries = []
    for query in queries:
      try:
        result = execute_sql(
            db_path=self.db_directory_path
            + "/"
            + self.db_id
            + "/"
            + self.db_id
            + ".sqlite",
            sql=query,
        )
      except (sqlite3.Error, TimeoutError):
        continue
      if not result:
        continue
      formatted_result = self._format_sql_query_result(result)
      filtered_queries.append((query, formatted_result))
    return filtered_queries

  def _format_sql_query_result(self, execution_result: List[Any]) -> str:
    """Formats the SQL query to pass to the picker model.

    Args:
        execution_result: The execution result of the SQL query.

    Returns:
        The formatted output
    """
    number_of_rows = len(execution_result)
    if number_of_rows == 0:
      number_of_columns = 0
    else:
      number_of_columns = len(execution_result[0])
    if number_of_rows > 20:
      execution_result = execution_result[:20]
    if len(str(execution_result)) > 5000:
      execution_result = str(execution_result)[:5000]
    formatted_result = (
        f"Rows: {number_of_rows}, Columns: {number_of_columns}, Results:"
        f" {execution_result}"
    )
    return formatted_result

  def _compare_two_candidates(
      self,
      candidate_a: str,
      candidate_b: str,
      candidate_a_result: str,
      candidate_b_result: str,
  ) -> Tuple[str, str]:
    """Compares two candidates and selects the better one.

    Args:
        candidate_a (str): The first candidate.
        candidate_b (str): The second candidate.
        candidate_a_result (str): The execution result of the first candidate.
        candidate_b_result (str): The execution result of the second candidate.

    Returns:
        Tuple[str, str]: The better candidate.

    Raises:
        ValueError: If the picker model fails to pick a candidate.
    """
    schema_with_descriptions = load_tables_description(
        self.db_directory_path, self.db_id
    )
    try:
      db_schema = get_database_schema(
          db_id=self.db_id,
          bird_database_path=self.db_directory_path,
          schema_with_examples={},
          schema_with_descriptions=schema_with_descriptions,
          queries=[candidate_a, candidate_b],
      )
    except Exception as e:  # pylint: disable=broad-exception-caught
      logging.exception("Error in get_database_schema: %s", e)
      db_schema = ""

    if candidate_a_result == candidate_b_result:
      return candidate_a, candidate_b
    if "Results: []" in candidate_a_result:
      return candidate_b, candidate_a
    if "Results: []" in candidate_b_result:
      return candidate_a, candidate_b

    request = self.prompt.format(
        DATABASE_SCHEMA=db_schema,
        QUESTION=self.question,
        HINT=self.hint,
        CANDIDATE_A_RESULT=candidate_a_result,
        CANDIDATE_B_RESULT=candidate_b_result,
        CANDIDATE_A_QUERY=candidate_a,
        CANDIDATE_B_QUERY=candidate_b,
    )

    response = self.picker_model.call(request)
    if "A" in response:
      return candidate_a, candidate_b
    else:
      return candidate_b, candidate_a

  def compare_batch(
      self, pairs: List[Tuple[int, int]]
  ) -> List[Tuple[Tuple[int, int], str]]:
    """A helper function to compare a batch of query pairs.

    Args:
      pairs: A list of query pairs to compare.

    Returns:
      A list of comparison results.
    """
    results = []
    for pair in pairs:
      winner, _ = self._compare_two_candidates(
          candidate_a=self.filtered_queries[pair[0]][0],
          candidate_b=self.filtered_queries[pair[1]][0],
          candidate_a_result=self.filtered_queries[pair[0]][1],
          candidate_b_result=self.filtered_queries[pair[1]][1],
      )
      results.append((pair, winner))
    return results

  def agent_run(self) -> str:
    """Runs the picker agent."""
    start_time = time.time()
    if not self.queries:
      self.selected_query = "SELECT * FROM table"
      return

    self.filtered_queries = self._filter_queries(self.queries)
    print(
        "number of healthy queries: %d", len(self.filtered_queries)
    )
    comparison_matrix = np.zeros(
        [len(self.filtered_queries), len(self.filtered_queries)]
    )

    pair_ids = []
    for i in range(len(self.filtered_queries)):
      for j in range(i + 1, len(self.filtered_queries)):
        pair_ids.append((i, j))
    pair_ids += [(j, i) for (i, j) in pair_ids]  # Add reverse pairs

    if not pair_ids:
      print("no pairs to compare")
      self.selected_query = self.queries[0]
      return self.selected_query

    batch_size = 5
    with ThreadPoolExecutor() as executor:
      futures = []
      for i in range(0, len(pair_ids), batch_size):
        batch = pair_ids[i : i + batch_size]
        futures.append(executor.submit(self.compare_batch, batch))
      for future in as_completed(futures):
        results = future.result()
        for pair, winner in results:
          if winner == self.filtered_queries[pair[0]][0]:
            comparison_matrix[pair[0]][pair[1]] += 1
          else:
            comparison_matrix[pair[1]][pair[0]] += 1

    self.comparison_matrix = comparison_matrix
    self.scores = np.sum(comparison_matrix, axis=1)

    if np.sum(self.scores) == 0:
      print("no pairs to compare")
      self.selected_query = self.filtered_queries[0][0]
    else:
      max_index = np.argmax(self.scores)
      self.selected_query = self.filtered_queries[max_index][0]

    self.execution_time = time.time() - start_time
    return self.selected_query

  def agent_logs(self) -> dict[str, str]:
    """Returns the agent logs."""
    return {
        "agent_type": f"picker_agent_{self.prompt_name}",
        "question": self.question,
        "hint": self.hint,
        "filtered_queries": self.filtered_queries,
        "comparison_matrix": str(self.comparison_matrix),
        "scores": str(self.scores),
        "execution_time": self.execution_time,
        "selected_query": self.selected_query,
    }
