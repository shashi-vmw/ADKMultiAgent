import atexit
import functools
import json
import os
from vertexai.preview.extensions import Extension
import sqlalchemy
from google.cloud.alloydb.connector import Connector as AlloyDBConnector


def list_all_extensions():
  extensions = Extension.list(location='us-central1')
  for extension in extensions:
    print('Name:', extension.gca_resource.name)
    print('Display Name:', extension.gca_resource.display_name)
    print('Description:', extension.gca_resource.description)


def get_env_var(var_name):
  """Retrieves the value of an environment variable.

  Args:
    var_name: The name of the environment variable.

  Returns:
    The value of the environment variable, or None if it is not set.

  Raises:
    ValueError: If the environment variable is not set.
  """
  try:
    value = os.environ[var_name]
    return value
  except KeyError:
    raise ValueError(f'Missing environment variable: {var_name}')


def get_image_bytes(filepath):
  """Reads an image file and returns its bytes.

  Args:
    filepath: The path to the image file.

  Returns:
    The bytes of the image file, or None if the file does not exist or cannot be
    read.
  """
  try:
    with open(filepath, 'rb') as f:  # "rb" mode for reading in binary
      image_bytes = f.read()
    return image_bytes
  except FileNotFoundError:
    print(f'Error: File not found at {filepath}')
    return None
  except Exception as e:
    print(f'Error reading file: {e}')
    return None


def extract_json_from_model_output(model_output):
  """Extracts JSON object from a string that potentially contains markdown

  code fences.

  Args:
    model_output: A string potentially containing a JSON object wrapped in
      markdown code fences (```json ... ```).

  Returns:
    A Python dictionary representing the extracted JSON object,
    or None if JSON extraction fails.
  """
  try:
    cleaned_output = (
        model_output.replace('```json', '').replace('```', '').strip()
    )
    json_object = json.loads(cleaned_output)
    return json_object
  except json.JSONDecodeError as e:
    print(f'Error decoding JSON: {e}')
    return None


def create_alloydb_pg_engine(
    instance_connection_name, db_user, db_pass, db_name
):
  connector = AlloyDBConnector()

  print(f"Connection Details: '{instance_connection_name}' '{db_user}' '{db_pass}' '{db_name}'")

  def getconn():
    conn = connector.connect(
        instance_connection_name,
        'pg8000',
        user=db_user,
        password=db_pass,
        db=db_name,
        ip_type='public',
    )
    return conn

  engine = sqlalchemy.create_engine(
      'postgresql+pg8000://',
      creator=getconn,
      pool_size=50,
      connect_args={'command_timeout': 60},
  )

  # Register cleanup function with atexit
  @atexit.register
  def cleanup_engine():
    try:
      # Dispose the connection pool
      engine.dispose()
    except Exception as e:
      # Log errors if disposal fails
      print(f'Error disposing AlloyDB engine: {e}')
    finally:
      # Close the underlying connector in all cases
      connector.close()

  return engine


def generate_ddl(data, db_name, comments_data=None):
  """Generate DDL statements, considering comments."""
  ddl_statements = []
  current_table = None
  # if comments_data is None:
  #  comments_data = dict()

  print('Generate database schema...')
  for table_name, column_name, data_type in data:
    if table_name != current_table:
      if current_table is not None:
        ddl_statements.append(');\n')  # End previous table statement
      ddl_statements.append(f'CREATE TABLE "{table_name}" (\n')
      current_table = table_name

    column_comment = None
    if comments_data is not None:
      try:
        column_comment = comments_data[db_name][table_name][column_name][
            'column_description'
        ]
      except Exception as e:
        print(f'Error getting column comment: {e}')

    if column_comment is None:
      ddl_statements.append(f'    "{column_name}" {data_type},\n')
    else:
      ddl_statements.append(
          f'    "{column_name}" {data_type}, -- {column_comment} \n'
      )

  if current_table is not None:
    ddl_statements.append(');\n')  # End the last table statement

  # print('Done with generate database schema')
  return ''.join(ddl_statements)

if __name__ == '__main__':
  list_all_extensions()
