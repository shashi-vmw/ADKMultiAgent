"""Constants used by the ChaseSQL algorithm."""

from typing import Any
import immutabledict


# Parameters for ChaseSQL.
chase_sql_constants_dict: immutabledict.immutabledict[str, Any] = (
    immutabledict.immutabledict({
        # Whether to transpile the SQL to BigQuery.
        'transpile_to_bigquery': True,
        # Whether to process input errors.
        'process_input_errors': True,
        # Whether to process SQLGlot tool output errors.
        'process_tool_output_errors': True,
        # Number of candidates to generate.
        'number_of_candidates': 1,
        # Model to use for generation.
        'model': 'gemini-1.5-flash-002',
        # Temperature for generation.
        'temperature': 0.5,
        # Type of SQL generation method.
        'generate_sql_type': 'dc',
    })
)
