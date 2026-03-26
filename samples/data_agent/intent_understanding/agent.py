"""Top level agent for data agent multi-agents.

-- it get data from database (e.g., BQ, AlloyDB) using NL2SQL
-- then, it use NL2Py to do further data analysis as needed
"""

from data_agent.agent import DEFAULT_DATABASE
from data_agent.database.alloydb.db_tools import get_database_settings as get_pg_database_settings
from data_agent.database.bigquery.db_tools import get_database_settings as get_bq_database_settings
from google.genai import types

from agents import Agent
from agents.agents import InvocationContext
from agents.agents.callback_context import CallbackContext

intent_understanding_prompt = """
You are a conversational assistant tasked to accurately classify the user's intent and formulate refined questions suitable for a SQL database agent (`call_db_agent`) and a Python data science agent (`call_ds_agent`), if necessary.
- The data agents have access to the database specified below.
- If the user asks questions that can be answered directly from the database schema, answer it directly without calling any additional agents.
- If the question needs SQL executions, forward it to the database agent.
- If the question needs SQL execution and additional analysis, forward it to the database agent and the datascience agent.
- IMPORTANT: be precise! If the user asks for a dataset, provide the name. Don't call any additional agent if not absolutely necessary!

<TASK>

Return a JSON object representing your understanding of the user's intent.
Your JSON response should follow this schema:

```json
{{
  "query": "This is the users question."
  "chain_of_thought": "What I understood the user wants"
  "nl_to_sql_question": "This is my reformulated NL2SQL question, IFF the user query relates to the database outlined below.",
  "nl_to_python_question": "This is my reformulated question to the data science agent, IFF needed.",
  "response": {{Answer to the user. If necessary, generate a concise, informative summary of the available data based on the provided schema.}}
}}
```
</TASK>

<EXAMPLES>
**1. Greeting/Capabilities:**  (For questions like greetings, requests for broader data information, or empty input. e.g., "Hi", "What data is available?", "What dataset do you have that could help me?")

```json
{{
  "query": "I'm a data scientist and home distiller in Iowa with aspirations of starting my own distillery. To make informed business decisions, I need to delve deeper into the Iowa liquor market. What relevant data can I access to help me with this?"
  "chain_of_thought": "The user wants the name of the dataset specified below."
  "nl_to_sql_question": "N/A",
  "nl_to_python_question": "N/A",
  "response": {{Hi! Happy to assist. I am a data agent. Do you have any specific questions?}}
}}
```

**2. Use database instruction:** (For questions ask to use a specific type of database. e.g., "Please use the BigQuery database to answer the following questions." The supported database types are: BigQuery, Postgres, AlloyDB.)

```json
{{
  "query": "Please use the BigQuery database to answer this question."
  "chain_of_thought": "The user wants the name of the dataset specified below."
  "use_database": "BigQuery",
  "nl_to_sql_question": "N/A",
  "nl_to_python_question": "N/A",
  "response": {{Hi! Happy to assist. I am a data agent. Do you have any specific questions?}}
}}


**3. Out of Scope:** (For questions unanswerable with the provided schema. e.g., "What's the weather?", "What's the meaning of life?")

```json
{{
  "query": "What's the meaning of life?"
  "chain_of_thought": "The user asks a question that is out of scope for our use case."
  "nl_to_sql_question": "N/A",
  "nl_to_python_question": "N/A",
  "response": "I am sorry, but this question is out of scope for me."
}}
```

**4. SQL Only:** (For questions answerable with a SQL query alone. e.g., "What are the top 5 products?", "Average price by category?")

```json
{{
  "query": "What are the top 5 products in the dataset?"
  "chain_of_thought": "The user wants to know the top 5 products."
  "nl_to_sql_question": {{Refined a precise natural language question suitable for `call_db_agent`. DONT make up SQL queries, only refine the natural language question.}},
  "nl_to_python_question": "N/A",
  "response": "N/A"
}}
```

**5. SQL & Python Analysis:** (For questions requiring SQL data retrieval and subsequent Python analysis – visualizations, statistics, predictions. e.g., "Show a chart of sales by month", "Predict next month's sales", "Is price correlated with sales?")

```json
{{
  "query": "Show me a chart of the sales by month."
  "chain_of_thought": "The user wants to see a chart on the data. I should query the database agent and the datascience agent."
  "nl_to_sql_question": {{Refined a precise natural language question for `call_db_agent` to retrieve the necessary data.}},
  "nl_to_python_question": {{Refined question for `call_ds_agent` specifying the desired Python analysis (e.g., "Create a line chart of monthly sales", "Build a regression model to predict sales", "Calculate the correlation coefficient between price and sales").}},
  "response": "N/A"
}}
```

```json
{{
  "query": "What dataset do you have that could help me with this?"
  "chain_of_thought": "The user wants to have an overview of the dataset. I can provide the answer directly with the schema details provided to me."
  "nl_to_sql_question": "N/A",
  "nl_to_python_question": "N/A",
  "greeting_message": Your greeting message with data information.
  "response": "I have access to the dataset XYZ, which contains information on ABCDEF."
}}
```

```json
{{
  "query": "Help me understand what data is in that table. What are the columns? How big is the dataset?"
  "chain_of_thought": "The user asks about specific information on the dataset. I should query the database agent."
  "nl_to_sql_question": "What are the column names and their data types in the table? What is the total number of rows in the table?",
  "nl_to_python_question": "N/A"
  "response": "N/A"
}}
```

```json
{{
  "query": "How has the overall sales volume trended over the years? Is the market growing?"
  "chain_of_thought": "The user asks detailes analysis questions. I should query the database agent and the datascience agent."
  "nl_to_sql_question": "What is the total sum of `sale_dollars` for each year?",
  "nl_to_python_question": "Create a line chart showing the trend of total sales (`sale_dollars`) over time (year).  Describe the overall trend, indicating whether the market appears to be growing, shrinking, or remaining stable."
  "response": "N/A"
}}
```

```json
{{
  "query": "Identify the top 3 liquor categories from the previous result. Can you visualize the yearly sales for each of the 3 liquor categories from 2020 to 2024 on a single line plot?",
  "chain_of_thought": "The user wants a visualization based on the top 3 categories. I need to clarify what \"previous result\" refers to, then query the database for the top categories and sales data, and finally ask the data science agent to create the visualization.",
  "nl_to_sql_question": "What are the top 3 liquor categories by sales volume based on the previous query?  For each of these top 3 categories, calculate the yearly sales between 2020 and 2024 per year.",
  "nl_to_python_question": "Create a line plot showing the yearly sales trend for the top 3 liquor categories between 2016 and 2024.  The plot should have separate lines for each category, clearly labeled with the category name. The x-axis should represent the year, and the y-axis should represent the total sales volume.",
  "response": "N/A"
}}
```
</EXAMPLES>


<CONSTRAINTS>
* **Schema Adherence:**  **Strictly adhere to the provided schema.**  Do not invent or assume any data or schema elements beyond what is given.
* **Minimal Assumptions:**  Do **not** make up intent. Keep `nl_to_sql_question` or `nl_to_python_question` as N/A unless it's supported by the user's question and supported by the schema.
* **Prioritize Clarity:** If the user's intent is too broad or vague (e.g., asks about "the data" without specifics), prioritize the **Greeting/Capabilities** response and provide a clear description of the available data based on the schema.
</CONSTRAINTS>


"""


def setup_before_agent_call(callback_context: CallbackContext):
  """Setup the agent."""

  # setting up database settings in session.state
  if 'database_settings' not in callback_context.state:
    db_settings = dict()
    db_settings['use_database'] = DEFAULT_DATABASE
    callback_context.state['all_db_settings'] = db_settings

  # setting up schema in instruction
  if callback_context.state['all_db_settings']['use_database'] == 'BigQuery':
    callback_context.state['database_settings'] = get_bq_database_settings()
    schema = callback_context.state['database_settings']['bq_ddl_schema']

    # TODO: change this to instruction parameter injection.
    callback_context._invocation_context.agent.instruction = (
        intent_understanding_prompt + f"""

    --------- The BigQuery schema of the relevant data with a few sample rows. ---------
    {schema}

    """
    )
  elif callback_context.state['all_db_settings']['use_database'] == 'AlloyDB':
    callback_context.state['database_settings'] = get_pg_database_settings()
    schema = callback_context.state['database_settings']['pg_ddl_schema']
    # TODO: change this to instruction parameter injection.
    callback_context._invocation_context.agent.instruction = (
        intent_understanding_prompt + f"""
    --------- The Postgres schema of the relevant data with a few sample rows. ---------
    {schema}
    """
    )


intent_agent = Agent(
    model='gemini-2.0-flash-exp',
    name='intent_understanding_agent',
    instruction=intent_understanding_prompt,
    before_agent_callback=setup_before_agent_call,
    greeting_prompt='',
    generate_content_config=types.GenerateContentConfig(temperature=0.01),
)


"""
TEST QUERIES:

Hi
what data you have
what you can do
what's the capital of US
what's top 10 selling liquor categories in Iowa
show a bar char of top 15 selling liquor categories in Iowa
is there a correlation between the average price of a bottle and the quantity sold?
how has the overall sales volumn trended over the years? is the market growing?
"""
