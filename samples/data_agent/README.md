# Data Science Agent with Multiple Agents

This project demonstrates a multi-agent system for data analysis, combining a
Database Agent (NL2SQL) with a Data Science Agent (NL2Py). It retrieves data
from BigQuery and performs further analysis using Python.

## Setup Instructions

1.  **Set up the Agents Framework:** Follow the setup instructions in the main
    README of the Agents Framework.

2.  **BigQuery Setup:**

    *   Copy the public
        [iowa_liquor_sales dataset](https://console.cloud.google.com/marketplace/product/iowa-department-of-commerce/iowa-liquor-sales?hl=en-GB)
        in your project:
    *   Once the dataset is copied, navigate over to .env and add:
        `BQ_PROJECT_ID = 'YOUR-BQ-PROJECT-ID'` and `BQ_DATASET_ID =
        'iowa_liquor_sales'` (or whatever dataset name you chose). If you want
        to adjust the agent to your own dataset, change these values
        accordingly.

    Alternatively, run in terminal: ```bash export
    BQ_PROJECT_ID='YOUR-BQ-PROJECT-ID' export BQ_DATASET_ID='YOUR-DATASET-ID`

3.  **AlloyDB Setup:** If you are deploying the agent to a different project you
    will need to configure the permission to access the AlloyDB instances in
    project `cloud-db-nl2sql` which is hard coded in the agent.

    *   Gain `roles/resourcemanager.projectIamAdmin` access to project
        `cloud-db-nl2sql` or ask someone with access to help.
    *   In `cloud-db-nl2sql` project's IAM page, grant your project's P4SA
        (`service-<project
        number>@gcp-sa-aiplatform-re.iam.gserviceaccount.com`) "Cloud AlloyDB
        Admin" role and "Service Usage Consumer" role.
        <!-- TODO: We probably only need a subset of the permissions these roles grant. -->

4.  **Other Environment Variables:** Set the following environment variables:

    *   `GOOGLE_CLOUD_REGION`: The GCP Region where the LLM calls for the intent
        understanding agent will be sent. This defaults to `us-central1`.
    *   `CODE_INTERPRETER_EXTENSION_NAME`: (Optional) The full resource name of
        a pre-existing Code Interpreter extension in Vertex AI. If not provided,
        a new extension will be created. (e.g.,
        `projects/<YOUR_PROJECT_ID>/locations/<YOUR_LOCATION>/extensions/<YOUR_EXTENSION_ID>`).
        Check the logs for the ID of the newly created Code Interpreter
        Extension and provide the value in your environment variables to avoid
        creating multiple extensions.

    From the terminal: ```bash export
    CODE_INTERPRETER_EXTENSION_NAME='projects/<YOUR_PROJECT_ID>/locations/us-central1/extensions/<YOUR_EXTENSION_ID>'

## Running the Agent

### With Streamlit GUI

1.  Run the web app from your terminal or IDE: `bash af web``

### Locally Without GUI

1.  Navigate to the sample directory: `bash cd samples`
2.  Run the tests: `bash python -m data_agent.test`

## Test Queries

These are example queries you can use to test the agent:

**SQL Agent Only:**

*   "What are the top 10 selling liquor categories in Iowa?"

**SQL & Python Agents:**

## Installs

```bash
pip install -r requirements.txt
```

## Setting up

```bash
export GOOGLE_API_KEY=<YOUR_GOOGLE_API_KEY>
export BQ_PROJECT_ID=<YOUR_PROJECT_NAME>
export BQ_DATASET_ID=iowa_liquor_sales
export GOOGLE_CLOUD_REGION=<YOUR_REGION_NAME>
```

`test.py` provides additional examples. Make sure to comment in/out the examples
you would like to run/skip.

## Optimizing and Adjustment Tips

*   **Prompt Engineering:** Refine the prompts for `data_agent`, `db_agent`
    and `ds_agent` to improve accuracy and guide the agents more effectively.
    Experiment with different phrasing and levels of detail.
*   **Model Selection:** Try different language models for both the top-level
    agent and the sub-agents to find the best performance for your data and
    queries.
*   **Code Interpreter Extension:** If you have specific requirements for
    libraries or compute resources for the Python analysis, consider using a
    dedicated pre-existing code interpreter extension, and set its resource name
    in the `CODE_INTERPRETER_EXTENSION_NAME` environment variable.

## Troubleshooting

*   If you face `500 Internal Server Errors`simply re-run your last command.
    That should fix the issue.

*   If you encounter issues with the code interpreter, review the logs to
    understand the errors. Make sure you're using base-64 encoding for
    files/images if interacting directly with a code interpreter extension
    instead of through the agent's helper functions.
