#!/bin/bash
# Define variables
source .env

# Define the database root directory and other variables
db_root_directory="$BIRD_DATABASES_PATH"  # Path to the parent directory of the databases
db_id="all"  # Options: all or a specific db_id
signature_size=100
n_gram=3
threshold=0.01
workers=1

# Navigate to the parent directory of chase_sql_agent
cd "$(dirname "$0")"  # This ensures the script runs from the right directory

# Run the Python module using the -m flag to ensure imports work
python3 preprocess.py --db_root_directory "${db_root_directory}" \
                                      --workers "${workers}" \
                                      --signature_size "${signature_size}" \
                                      --n_gram "${n_gram}" \
                                      --threshold "${threshold}" \
                                      --db_id "${db_id}"
