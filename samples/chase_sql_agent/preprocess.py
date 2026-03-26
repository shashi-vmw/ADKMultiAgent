"""This code contains the preprocessing functions for the CHASE-SQL Agent."""

import argparse
import logging
import multiprocessing
import os

import dotenv
from utils import lsh_utils

dotenv.load_dotenv(override=True)

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


def worker_initializer(database_id: str, args: argparse.Namespace):
  """Initializes the worker to create LSH and context vectors for a given database ID.

  Args:
      database_id (str): The database ID.
      args (argparse.Namespace): The command line arguments.
  """
  db_directory_path = f"{args.db_root_directory}/{database_id}"
  logging.info("Creating LSH for %s", database_id)
  lsh_utils.make_db_lsh(
      db_directory_path,
      signature_size=args.signature_size,
      n_gram=args.n_gram,
      threshold=args.threshold,
  )
  logging.info("LSH for %s created.", database_id)


def main():
  """Main function to handle command-line arguments and initiate preprocessing."""
  args_parser = argparse.ArgumentParser()
  args_parser.add_argument(
      "--db_root_directory",
      type=str,
      required=True,
      help="Root directory of the databases",
  )
  args_parser.add_argument(
      "--workers",
      type=int,
      default=1,
      help="Number of workers to use for preprocessing",
  )
  args_parser.add_argument(
      "--signature_size",
      type=int,
      default=20,
      help="Size of the MinHash signature",
  )
  args_parser.add_argument(
      "--n_gram", type=int, default=3, help="N-gram size for the MinHash"
  )
  args_parser.add_argument(
      "--threshold",
      type=float,
      default=0.01,
      help="Threshold for the MinHash LSH",
  )
  args_parser.add_argument(
      "--db_id",
      type=str,
      default="all",
      help="Database ID or 'all' to process all databases",
  )
  args_parser.add_argument(
      "--use_value_description",
      type=bool,
      default=True,
      help="Include value descriptions",
  )

  parsed_args = args_parser.parse_args()

  if parsed_args.db_id == "all":
    print("Processing all databases")
    with multiprocessing.Pool(parsed_args.workers) as pool:
      for db_id in os.listdir(parsed_args.db_root_directory):
        # Check if the db_id is a directory
        if os.path.isdir(f"{parsed_args.db_root_directory}/{db_id}"):
          pool.apply_async(worker_initializer, args=(db_id, parsed_args))
      pool.close()
      pool.join()
  else:
    print(f"Processing database {parsed_args.db_id}")
    worker_initializer(parsed_args.db_id, parsed_args)

  logging.info("Preprocessing is complete.")


# Ensure the script can run both as a module and a script
if __name__ == "__main__":
  main()
