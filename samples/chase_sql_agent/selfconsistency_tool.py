"""This code contains the source code for the self consistency picker tool."""

import logging
import sqlite3

from .utils.execution import execute_sql


def self_consistency_picker(
    db_id: str,
    db_directory_path: str,
    queries: list[str],
) -> str:
  """The self consistency picker agent.

  Args:
    db_id: The database id.
    db_directory_path: The database directory path.
    queries: A list of SQL queries.

  Returns:
    The selected query.
  """
  clusters = {}
  for query in queries:
    try:
      result = execute_sql(
          db_path=db_directory_path + "/" + db_id + "/" + db_id + ".sqlite",
          sql=query,
      )
      cluster_id = str(result)
      if cluster_id not in clusters:
        clusters[cluster_id] = [query]
      else:
        clusters[cluster_id].append(query)
    except (sqlite3.Error, TimeoutError) as e:
      logging.exception("Error in self consistency picker: %s", e)
      continue
  if not clusters:
    return queries[0]
  biggest_cluster = max(clusters, key=lambda x: len(clusters[x]))
  return clusters[biggest_cluster][0]
