"""Required script to construct the training dataset for the picker model."""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import dbm
import json
import random
import sqlite3
from typing import Any, List

import pandas as pd
from tqdm import tqdm

from .dc_generator_tool import DCCandidateGeneratorTool
from .prompts.prompt_loader import load_prompt
from .qp_generator_tool import QPCandidateGeneratorTool
from .utils.context_manager_utils import load_tables_description
from .utils.database_manager import get_database_schema
from .utils.execution import compare_sqls, execute_sql


def check_correctness_of_candidate(
    candidate_query: str,
    gold_query: str,
    db_id: str,
    bird_training_dataset_databases_path: str,
) -> tuple[str, bool]:
  """Checks the correctness of a candidate query.

  Args:
    candidate_query: The candidate query to check.
    gold_query: The gold query to compare against.
    db_id: The database ID to use for the comparison.
    bird_training_dataset_databases_path: The path to the databases.

  Returns:
    A tuple containing the candidate query and a boolean indicating whether the
    candidate query is correct or not.
  """
  comparison_result = compare_sqls(
      bird_training_dataset_databases_path, db_id, candidate_query, gold_query
  )
  return (candidate_query, comparison_result["exec_res"] == 1)


def generate_candidates(
    training_dataset_json_file_path: str,
    training_dataset_databases_path: str,
    number_of_candidates: int,
    model_name: str,
) -> list[dict[str, Any]]:
  """Generates candidates for each question in the BIRD training dataset.

  Args:
    training_dataset_json_file_path: Path to the BIRD training dataset.
    training_dataset_databases_path: Path to BIRD training databases.
    number_of_candidates: Number of candidates to generate per question.
    model_name: Model name to use for generating candidates.

  Returns:
    A list of dictionaries containing the question, gold query, evidence,
    correct candidates, and incorrect candidates.
  """
  df = pd.read_json(training_dataset_json_file_path)
  candidates_training_dataset = []
  for _, row in tqdm(
      df.iterrows(), total=len(df), desc="Generating candidates"
  ):
    question = row["question"]
    db_id = row["db_id"]
    evidence = row["evidence"]
    gold_query = row["SQL"]
    qp_candidate_generator = QPCandidateGeneratorTool(
        name="",
        description="",
        response_count=number_of_candidates // 2,
        db_directory_path=training_dataset_databases_path,
        db_id=db_id,
        model_name=model_name,
    )
    dc_candidate_generator = DCCandidateGeneratorTool(
        name="",
        description="",
        response_count=number_of_candidates // 2,
        db_directory_path=training_dataset_databases_path,
        db_id=db_id,
        model_name=model_name,
    )
    qp_candidates = qp_candidate_generator.run(question, evidence)
    dc_candidates = dc_candidate_generator.run(question, evidence)
    all_candidates = list(set(qp_candidates + dc_candidates))
    correct_candidates = []
    incorrect_candidates = []
    with ThreadPoolExecutor(max_workers=len(all_candidates)) as executor:
      futures = []
      for candidate_query in all_candidates:
        futures.append(
            executor.submit(
                check_correctness_of_candidate,
                candidate_query,
                gold_query,
                db_id,
                training_dataset_databases_path,
            )
        )
      for future in futures:
        candidate_query, is_correct = future.result()
        if is_correct:
          correct_candidates.append(candidate_query)
        else:
          incorrect_candidates.append(candidate_query)
    candidates_training_dataset.append({
        "question": question,
        "gold_query": gold_query,
        "db_id": db_id,
        "evidence": evidence,
        "correct_candidates": correct_candidates,
        "incorrect_candidates": incorrect_candidates,
    })
  return candidates_training_dataset


def construct_gemini_dataset(
    user_message: str, ai_message: str
) -> dict[str, Any]:
  """Constructs a Gemini dataset from a user message and an AI message."""
  return {
      "contents": [
          {"role": "user", "parts": [{"text": user_message}]},
          {"role": "assistant", "parts": [{"text": ai_message}]},
      ]
  }


def append_json_to_jsonl(data: dict[str, Any], filename: str) -> None:
  """Appends a JSON object to a JSONL file."""
  with open(filename, "a") as file:
    file.write(json.dumps(data) + "\n")


def _format_sql_query_result(execution_result: List[Any]) -> str:
  """Formats the SQL query to use in the prompt.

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


def remove_syntax_error_candidates(
    candidates: list[str],
    db_id: str,
    training_dataset_databases_path: str,
) -> list[tuple[str, list[Any]]]:
  """Removes candidates that have syntax errors."""
  filtered_candidates = []
  db_path = (
      training_dataset_databases_path + "/" + db_id + "/" + db_id + ".sqlite"
  )
  for candidate in candidates:
    try:
      result = execute_sql(db_path=db_path, sql=candidate)
      if result:
        filtered_candidates.append((candidate, result))
    except (sqlite3.Error, TimeoutError) as e:
      print("Error in execute_sql: %s", e)
      continue
  return filtered_candidates


def training_dataset_builder(
    candidates_training_dataset: list[dict[str, Any]],
    training_dataset_databases_path: str,
    output_path: str,
) -> None:
  """Builds the training dataset for the picker model.

  Args:
    candidates_training_dataset: The training dataset to build.
    training_dataset_databases_path: The path to the databases.
    output_path: The path to the output file.
  """
  for sample in tqdm(
      candidates_training_dataset,
      total=len(candidates_training_dataset),
      desc="Building training dataset",
  ):
    question = sample["question"]
    db_id = sample["db_id"]
    evidence = sample["evidence"]
    prompt = load_prompt("picker_prompt")
    correct_candidates = remove_syntax_error_candidates(
        sample["correct_candidates"],
        db_id,
        training_dataset_databases_path,
    )
    incorrect_candidates = remove_syntax_error_candidates(
        sample["incorrect_candidates"],
        db_id,
        training_dataset_databases_path,
    )
    if len(correct_candidates) < 1 or len(incorrect_candidates) < 1:
      continue
    schema_with_descriptions = load_tables_description(
        training_dataset_databases_path, db_id
    )
    for correct_candidate, correct_candidate_result in correct_candidates:
      incorrect_candidate, incorrect_candidate_result = random.choice(
          incorrect_candidates
      )
      try:
        db_schema = get_database_schema(
            db_id=db_id,
            bird_database_path=training_dataset_databases_path,
            schema_with_examples={},
            schema_with_descriptions=schema_with_descriptions,
            queries=[correct_candidate, incorrect_candidate],
        )
      except Exception as e:  # pylint: disable=broad-exception-caught
        print("Error in get_database_schema: %s", e)
        db_schema = ""
      rand_num = random.randint(0, 1)
      if rand_num == 0:
        user_message = prompt.format(
            DATABASE_SCHEMA=db_schema,
            QUESTION=question,
            HINT=evidence,
            CANDIDATE_A_RESULT=_format_sql_query_result(
                correct_candidate_result
            ),
            CANDIDATE_B_RESULT=_format_sql_query_result(
                incorrect_candidate_result
            ),
            CANDIDATE_A_QUERY=correct_candidate,
            CANDIDATE_B_QUERY=incorrect_candidate,
        )
        ai_message = "A"
      else:
        user_message = prompt.format(
            DATABASE_SCHEMA=db_schema,
            QUESTION=question,
            HINT=evidence,
            CANDIDATE_A_RESULT=_format_sql_query_result(
                incorrect_candidate_result
            ),
            CANDIDATE_B_RESULT=_format_sql_query_result(
                correct_candidate_result
            ),
            CANDIDATE_A_QUERY=incorrect_candidate,
            CANDIDATE_B_QUERY=correct_candidate,
        )
        ai_message = "B"
      gemini_dataset = construct_gemini_dataset(user_message, ai_message)
      append_json_to_jsonl(gemini_dataset, output_path)


if __name__ == "__main__":
  parser = ArgumentParser()
  parser.add_argument(
      "--training_dataset_json_file_path",
      required=True,
      help="Path to the training dataset.",
  )
  parser.add_argument(
      "--training_dataset_databases_path",
      required=True,
      help="Path to the training dataset databases.",
  )
  parser.add_argument(
      "--output_path",
      required=False,
      default="picker_training_dataset.jsonl",
      help="Path to the output file.",
  )
  parser.add_argument(
      "--number_of_candidates",
      required=False,
      default=10,
      help="Number of candidates to generate per question.",
  )
  parser.add_argument(
      "--model_name",
      required=False,
      default="gemini-1.5-pro-002",
      help="Model name to use for generating candidates.",
  )
  args = parser.parse_args()

  candidates_dataset = generate_candidates(
      args.training_dataset_json_file_path,
      args.training_dataset_databases_path,
      args.number_of_candidates,
      args.model_name,
  )
  training_dataset_builder(
      candidates_dataset,
      args.training_dataset_databases_path,
      args.output_path,
  )
