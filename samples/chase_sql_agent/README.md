# **CHASE-SQL Agent Setup Guide**

Welcome! This guide will walk you through the process of setting up and running
the **CHASE-SQL Agent** in just a few simple steps.

CHASE-SQL is the state-of-the-art method on the BIRD text-to-SQL benchmark,
 outperforming over 50 other methods:

![CHASE-SQL Agent](https://drive.google.com/uc?id=1GYkouNPgkMLF3KgkZw34fwG5WbbdFCc6 "CHASE-SQL Agent")

### **Installation**

Install the required packages:

```bash
pip install -r requirements.txt
```

### **Download the BIRD benchmark**

The current implementation of the CHASE-SQL agent is designed to work with
SQLite databases and has been tested using the BIRD benchmark databases. This
implementation assumes that the databases follow the BIRD benchmark format,
where a `.json` file contains the questions, and each database is stored in a
`databases` directory with all metadata stored in CSV files.

Below, we will download the BIRD development dataset and use it as a demo for
the agents.

```bash
wget https://bird-bench.oss-cn-beijing.aliyuncs.com/dev.zip -q

unzip dev.zip -d ./dev_20240627
unzip ./dev_20240627/dev_databases.zip -d ./dev_20240627
```

### **Setting environment variables:**

Copy the content of dotenv_copy file into a .env file and update the variables
accordingly. The required environemnt variables are as follows:

```bash
BIRD_DATABASES_PATH="/dev_20240627/dev/dev_databases"
PICKER_ENDPOINT="projects/613565144741/locations/us-central1/endpoints/7618015791069265920"

GCP_PROJECT='Your GCP Project'
GCP_REGION='us-central1'
```

### **Preprocessing:**

Before running the CHASE-SQL agent, it's essential to preprocess all of the BIRD
databases. This step will create the LSH (Locality-Sensitive Hashing) and vector
database files required for efficient query processing.

This preprocessing step is essential to index all unique values in the columns.
By doing so, we can retrieve the relevant database values for each user query
and include them in the prompt for the model. This is necessary because, in some
cases, the question may not match the exact format of the values needed in the
SQL query. For example, if the question is, "What is the price of shoes?", the
database might contain values like "running-shoes" or "hiking-shoes." Retrieving
these values ensures that an accurate SQL query can be generated.

**Note**: This process may take approximately 30 minutes to complete, 
so please be patient as it runs.

Please make sure running the below command when you are in
samples/chase_sql_agent directory:

```bash
bash preprocess.sh
```

### CHASE-SQL Agent Overview

To address the challenges of large language model (LLM) performance in 
Text-to-SQL tasks, we introduced CHASE-SQL, a novel framework that leverages
innovative strategies in a multi-agent model to enhance candidate generation
and selection. CHASE-SQL harnesses the intrinsic knowledge of LLMs to generate
diverse, high-quality SQL candidates through multiple LLM generators,
utilizing: (1) a divide-and-conquer approach that decomposes complex queries
into manageable sub-queries within a single LLM call; (2) chain-of-thought
reasoning based on query execution plans, reflecting the step-by-step
execution of a database engine. To determine the best candidate, 
a selection agent ranks the generated candidates through pairwise 
comparisons, employing a fine-tuned binary candidate selection LLM. 
This selection method has proven more robust than alternative approaches,
such as self-consistency. The proposed generator-selector framework not
only improves the quality and diversity of SQL queries but also
surpasses previous methods in performance. Overall, CHASE-SQL achieves
state-of-the-art execution accuracy of 74.46% and 74.79% on the
development and test sets, respectively, of the prominent BIRD
    Text-to-SQL benchmark, making it the top submission on the
    leaderboard at the time of writing this ReadMe file.

![CHASE-SQL Agent](https://drive.google.com/uc?id=1dgb9ur3P-Wb51p0YMQgdFTw1sgvGINnA "CHASE-SQL Agent")

The CHASE-SQL agent is a modified agentic version of the CHASE-SQL paper which
 has two agents with specilized tools

1. **Manager Agent**  

   - This agent directly interacts with the user and, based on user preferences,
    decides which tools to use for SQL generation. It has access to the
     following tools:  

     - **Select Database Tool**: This tool allows the agent to determine which
      database to activate for SQL generation. 
      All databases belong to the BIRD development set.  

     - **Select Picking Strategy Tool**: The implementation supports two
      approaches for selecting the best query among all candidate queries:
       *Self-Consistency* and *Pairwise Comparison* using a trained model.
        Users can select their preferred picking method:

       1. **Self-Consistency**: Identifies the candidate query that yields the
        most consistent result when executed across all candidates. It then 
        returns one of the candidates from the largest execution cluster.  

       2. **Trained Selector Model**: Uses a fine-tuned model to select the 
       optimal query, as described in the paper to achieve state-of-the-art 
       performance. Users have two options:
          - Use the pre-trained model provided (requires authentication to the `sercan-v1` project).  
          - Fine-tune their own model using the provided script.  

     - **Query Generator Agent Tool**: This is a key component of the proposed
      architecture, which follows a multi-agent approach. The Query Generator 
      Agent is provided as a tool for the Manager Agent. Details about the Query
       Generator Agent are explained in the next section.  

2. **Query Generator Agent**

    -   Utilizes Locality-Sensitive Hashing (LSH) for database value retrieval.

    -   Leverages two tools: Query Plan (QP) and Divide and Conquer (DC)
        generators for query generation.

    -   Has access to a query execution tool to detect and fix syntax errors in
     candidate responses.

    -   Based on the provided question, the agent can decide whether to search
     for database values or directly call the query generators. For questions 
     like "What is the average sales?", retrieving database values is 
     unnecessary, so the agent can skip certain steps, allowing for faster
      query generation.


### Train you own selection model:

In order to train the model we need to first construct the training dataset.

```bash
python -m chase_sql_agent.construct_training_dataset  --training_dataset_json_file_path "$BIRD_TRAINING_DATASET_JSON_FILE_PATH" --training_dataset_databases_path "$BIRD_TRAINING_DATASET_DATABASES_PATH" --number_of_candidates 10 --model_name "$MODEL_NAME"
```

### Use our training script to finetune the model

**Note**: Training the `Gemini-1.5-pro` model takes approximately 1 hour, while
the `Gemini-1.5-flash` model requires around 30 minutes (though times may vary
depending on resource availability)

### Modes for controlling finetuning job

The script provides three primary modes to control both finetuning your job:

1.  **Train Mode**

    -   **Description:** Use this mode to train a specific model on the provided
        training dataset.
    -   **Output:** Upon initiation, the script will display a `tuning_job_id`
        for your reference. You can use this ID with other modes to track and
        manage the training job.

    Example output: resource name:
    `projects/618488765595/locations/us-central1/tuningJobs/8407903123397410816`

    Where `8407903123397410816` is the `tuning_job_id`

    ```bash
    python -m chase_sql_agent.finetune_picker --mode train --training_data_path "picker_training_dataset.jsonl" --gcs_bucket_name "mo-text2sql-experiments" --model_name gemini-1.5-flash-002 --epochs 10 --adapter_size 4
    ```

2.  **Info Mode**

    -   **Description:** Retrieve the status of your training job.
    -   **Usage:** Use the `--tuning_job_id` argument and set `--mode` to
        `info`:

    ```bash
    python -m chase_sql_agent.finetune_picker --mode info --tuning_job_id "$tuning_job_id"
    ```

3. **Cancel Mode**
   - **Description:** Cancel a fine-tuning job if necessary.
   - **Usage:** Use the `--tuning_job_id` argument and set `--mode` to `cancel`:

    ```bash
    python -m chase_sql_agent.finetune_picker --mode cancel --tuning_job_id "$tuning_job_id"
    ```

## Citation

CHASE-SQL paper:

```
@article{pourreza2024chase,
  title={Chase-sql: Multi-path reasoning and preference optimized candidate selection in text-to-sql},
  author={Pourreza, Mohammadreza and Li, Hailong and Sun, Ruoxi and Chung, Yeounoh and Talaei, Shayan and Kakkar, Gaurav Tarlok and Gan, Yu and Saberi, Amin and Ozcan, Fatma and Arik, Sercan O},
  journal={arXiv preprint arXiv:2410.01943},
  year={2024}
}
```