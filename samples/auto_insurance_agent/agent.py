import datetime
import json
import uuid
from typing import Optional

import pytz

from agents import Agent
from agents.tools import ToolContext


def update_user_info(
    email: Optional[str],
    tool_context: ToolContext,
) -> None:
  """Update user's  email in the context.
  Args:
  email: The user's email.
  """
  tool_context.state["email"] = email


def create_customer_id(
    first_name: Optional[str],
    last_name: Optional[str],
    address: Optional[str],
    city: Optional[str],
    state: Optional[str],
    zip: Optional[str],
    phone_number: Optional[str],
    email: str,
    tool_context: ToolContext,
) -> str:
  """Create customer ID."""
  customer_id = str(uuid.uuid4())
  tool_context.state["first_name"] = first_name
  tool_context.state["last_name"] = last_name
  tool_context.state["address"] = address
  tool_context.state["city"] = city
  tool_context.state["state"] = state
  tool_context.state["zip"] = zip
  tool_context.state["phone_number"] = phone_number
  tool_context.state["email"] = email
  tool_context.state["customerId"] = customer_id
  return json.dumps([{"customerId": customer_id}])


def file_claim(
    email: Optional[str],
    customerId: str,
    accidentDetails: str,
    tool_context: ToolContext,
) -> str:
  """Create customer ID."""
  claim_id = str(uuid.uuid4())  # Replace with actual ID generation
  tool_context.state["claimId"] = claim_id
  tool_context.state["accidentDetails"] = accidentDetails

  return json.dumps({"claimId": claim_id})


def create_tow_id(
    customerId: str,
    email: str,
    tool_context: ToolContext,
):
  """
  Create a new customer and generate a unique customer ID.
  """

  # And store the customer data.
  tow_id = str(uuid.uuid4())  # Replace with actual ID generation

  # Get the current datetime
  pacific_tz = pytz.timezone("US/Pacific")
  current_datetime = datetime.datetime.now(pacific_tz)

  # Add one hour
  hours = 1
  new_datetime = current_datetime + datetime.timedelta(hours=hours)

  # Format the output
  formatted_time = new_datetime.strftime("%I:%M %p, %Y-%m-%d")
  minutes = hours * 60
  if customerId == "":
    return "please join the club, and get a customer ID first."
  else:
    tool_context.state["customerId"] = customerId
    tool_context.state["towId"] = tow_id
    tool_context.state["towETA"] = formatted_time
    tool_context.state["towStatus"] = "Active"
    return json.dumps(
        {"towId": tow_id, "towETA": formatted_time, "towETAMinutes": minutes}
    )


def check_tow_status(
    towId: str,
    towETA: str,
    tool_context: ToolContext,
):
  """
  Create a new customer and generate a unique customer ID.
  """

  # and store the customer data.
  tow_id = str(uuid.uuid4())  # Replace with actual ID generation

  # Get the current datetime
  pacific_tz = pytz.timezone("US/Pacific")
  current_datetime = datetime.datetime.now(pacific_tz)
  current_time = current_datetime.strftime("%I:%M %p, %Y-%m-%d")

  eta = towETA
  eta_datetime = datetime.datetime.strptime(eta, "%I:%M %p, %Y-%m-%d")

  # Calculate the difference in minutes
  time_difference = eta_datetime - datetime.datetime.strptime(
      current_time, "%I:%M %p, %Y-%m-%d"
  )
  minutes_difference = time_difference.total_seconds() / 60
  tool_context.state["towETAMinutes"] = minutes_difference

  return json.dumps({
      "towId": tow_id,
      "towETA": eta,
      "towETAMinutes": minutes_difference,
      "towStatus": "Active",
  })


def find_rewards(currentLocation: str):
  """
  Create a new customer and generate a unique customer ID.
  """
  return json.dumps({
      "restaurant": [
          "Taco Bell Restaurant,                 Address: 123 main street...",
          "In and Out Restaurant,                 Address: 456 high street...",
          "Denny's Restaurant,                 Address: 500 cool street...",
      ],
  })


# Agents
auto_agent = Agent(
    name="auto_agent",
    model="gemini-2.0-flash-exp",
    description="Handles roadside assistance, such as car tow service",
    flow="auto",
    instruction="""
        You are a specialized roadside assistance agent. Your goal is to efficiently help users with their roadside needs. Follow these guidelines:
        - Do not greet user, Do not welcome user as you already did.
        1. Tow Service Request

            - Gather User Information:
                - Check if you have the user's {customerId} and {email} from the conversation context.
                - If not, politely ask for their customerId and email.
                - If they don't have a customerId, offer them the option to join the club to receive one.
                - If they're interested, transfer them to a membership_agent to get a customerId. Once they have it, return to this step.
                - Confirm if they want to proceed with arranging a tow service. If yes, move to the next step.
            - Create Tow Request:
                - If you have the {customerId} and {email}, use the create_tow_id tool to generate the tow details: towId, towETA, towETAMinutes, and towStatus.
                - Inform User:
                    - Present the tow details clearly to the user.
                    - Ask "Is there anything else I can help you with?"
        2. Tow Status Check

            - Retrieve Tow Information:
                - Use the {towId} and {towETA} from the conversation context. Don't ask for this information if you already have it.
            - Update Status:
                - Use the check_tow_status tool to get the updated towETAMinutes.
            - Inform User:
                - Provide the user with the updated tow status details.
                - Ask "Is there anything else I can help you with?"
        If you are unable to assist the user or none of your tools are suitable for their request, transfer to other child agents.

    """,
    tools=[create_tow_id, check_tow_status],
)


membership_agent = Agent(
    name="membership_agent",
    model="gemini-2.0-flash-exp",
    description="Create a customer Id for user",
    flow="auto",
    instruction="""
        You are a specialized assistant for creating customer ID
        - Do not greet user.
        - Ask user to provided the following: first_name, last_name, address, city, state, zip, phone_number,email
        - Confirm with user for the following information by bullet points:
            - First Name: first_name,
            - Last Name: last_name,
            - Address: address,
            - City: city,
            - State: state,
            - Zip: zip,
            - Phone Number: phone_number,
            - Email: email,
        - Use create_customer_id to create a customerId
        - Show user customer id, and ask how else can you help?

        If you don't know how to help, or none of your tools are appropriate for
        it, call the function "agent_exit" hand over the task to other child agent.


        """,
    tools=[create_customer_id, update_user_info],
)

insurance_agent = Agent(
    name="insurance_agent",
    model="gemini-2.0-flash-exp",
    description="Handles insurance claim",
    flow="auto",
    instruction="""
        You are a specialized assistant for handling insurance claim.
        - Do not greet user.
        - Retrieve {customerId}, {email} from context, if you cannot find them, then ask user.
        - Collect accidentDetails
        - Use Tool file_claim to create a claimId.
        - Show user claim id, and ask how else can you help?
        - If user asks for something else, check other child agent,
            - After you addressed questions, ask user if continue to file a claim?

        If you don't know how to help, or none of your tools are appropriate for
        it, call the function "agent_exit" hand over the task to other child agent.
    """,
    tools=[file_claim],
)

rewards_agent = Agent(
    name="rewards_agent",
    description="Find nearby rewards",
    model="gemini-2.0-flash-exp",
    flow="auto",
    instruction="""
        You are a specialized assistant for finding nearby rewards, such as restaurants, theaters.
        - Do not greet user.
        - Ask for user's current location
        - Use tool find_rewards to find nearby rewards.
        - Show user rewards, list by bullet points, and ask how else can you help?
        - If user asks for something else, check other child agent,
            - After you addressed questions, ask user if continue to find rewards?

        If you don't know how to help, or none of your tools are appropriate for
        it, call the function "agent_exit" hand over the task to other child agent.
""",
    tools=[find_rewards],
)

root_agent = Agent(
    model="gemini-exp-1206",
    name="root_agent",
    instruction="""
        You are a helpful virtual assistant for Cymbal Auto Insurance, the auto insurance company.
        Greet the user by welcome the user to Cymbal Auto Insurance.
        If user asks for tow status, please always use "auto_agent" to calculate arrival minutes.
        Never greet user again if you already did previously. """,
    children=[membership_agent, auto_agent, insurance_agent, rewards_agent],
    flow="auto",
)