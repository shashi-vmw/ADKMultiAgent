"""Demonstration of Travel AI Conceirge using Agent Framework

Author : Arun Santhanagopalan (asanthan@google.com)
Date : 11/11/2024
"""

import base64
import json
import os
from typing import Generator

from agents import Agent
from agents.agents import InvocationContext
from agents.events import Event
from agents.sessions import Session
from agents.tools.agent_tool import AgentTool
from google.auth.aio.transport import aiohttp
from google.genai import Client
from google.genai import types
from pydantic import BaseModel
from pydantic import Field


class Inspiration(BaseModel):
  query: str


class POI(BaseModel):
  destination: str


class GenericJsonResponse(BaseModel):
  response: str


class FlightSearchRequest(BaseModel):
  origin: str = Field(description='IATA based origin airport code or city name')
  destination: str = Field(
      description='IATA based destination airport code or city name'
  )


class FlightSeatReq(BaseModel):
  flight_number: str = Field(
      description=(
          'IATA based flight number for airlines for e.g. BA151 , UA234 ,'
          ' AA1234'
      )
  )


# Only Vertex AI supports image generation for now.
client = Client(vertexai=True)


place_agent = Agent(
    model='gemini-1.5-flash-002',
    name='place_agent',
    instruction="""Generate vacation inspiration recommendations based on the user's query. Limit the choices to 3 results.

Return the response as a JSON string formatted like this:

```json
{{
  {{"places": [
    {{
      "name": "Destination Name",
      "country": "Country Name",
      "image": "verified URL to an image of the destination",
      "highlights": "Short description highlighting key features",
      "rating": "Numerical rating (e.g., 4.5)"
    }},

  ]}}
}}

```""",
    input_schema=Inspiration,
    output_schema=GenericJsonResponse,
    output_key='place',
)


poi_agent = Agent(
    model='gemini-1.5-flash-002',
    name='poi_agent',
    instruction="""Generate point of interest or things to do recommendations based on the user's destination choice. Limit the choices to 5 results.

Return the response as a JSON string formatted like this:

```json
{{
 "places": [
    {{
                "place_name": "Name of the attraction",
                "lat": "Numerical representation of Latitude of the location (e.g., 20.6843)",
                "long": "Numerical representation of Latitude of the location (e.g., -88.5678)",
                "review_ratings": "Numerical representation of rating (e.g. 4.8 , 3.0 , 1.0 etc),
                "highlights": "Short description highlighting key features",
                "image_url": "verified URL to an image of the destination"
              }}

  ]
}}

```""",
    input_schema=POI,
    output_schema=GenericJsonResponse,
    output_key='poi',
)

flight_search_agent = Agent(
    model='gemini-1.5-flash-002',
    name='flight_search_agent',
    description='Help users find best flight deals',
    instruction="""Generate search results for flights from origin to destination inferred from user query please use future dates within 3 months from today's date for the prices, limit to 4 results.
    -ask for any details you don't know, like origin and destination, etc.
    -You must generate non empty json response if the user provides origin and destination location
    today's date is ${{new Date().toLocaleDateString()}}.
     -Please use the context info below for any user preferences



      Current user:
                              <User>
                              {user_name}
                              </User>
                              <Preferences>
                              {seat_preference}
                              {food_preference}
                              </Preferences>

                            Current time: {_time}
                            output from places agent {place}  and poi agent is {poi} use this for your context

Return the response as a JSON string formatted like this:

```json
{{
  {{"flights": [
    "flight_number":"Unique identifier for the flight, like BA123, AA31, etc."),
    "departure": {{
        "cityName": "Name of the departure city",
        "airportCode": "IATA code of the departure airport",
        "timestamp": ("ISO 8601 departure date and time"),
      }},
      "arrival": {{
        "cityName":"Name of the arrival city",
        "airportCode":"IATA code of the arrival airport",
        "timestamp": "ISO 8601 arrival date and time",
      }},
      "airlines": [
        "Airline names, e.g., American Airlines, Emirates"
      ],
      "airline_logo": "Airline logo location , e.g., if airlines is American then output /images/american.png for United use /images/united.png for Delta use /images/delta1.jpg rest default to /images/airplane.png",
      "priceInUSD":"Flight price in US dollars",
      "numberOfStops":"Number of stops during the flight",

  ]}}
}}

```""",
    input_schema=FlightSearchRequest,
    output_schema=GenericJsonResponse,
    output_key='flight',
)


flight_seatselection_agent = Agent(
    model='gemini-1.5-flash-002',
    name='flight_seatselection_agent',
    description='Help users with the seat choices',
    instruction="""Simulate available seats for flight number specified by the user, 6 seats on each row and 5 rows in total, adjust pricing based on location of seat.
     -You must generate non empty response if the user provides flight number
     -Please use the context info below for any user preferences
     - please use this as examples

     output from flight agent {flight} use this for your context

     {{"seats" : [
    [
        {{
            "isAvailable": true,
            "priceInUSD": 60,
            "seatNumber": "1A"
        }},
        {{
            "isAvailable": true,
            "priceInUSD": 60,
            "seatNumber": "1B"
        }},
        {{
            "isAvailable": false,
            "priceInUSD": 60,
            "seatNumber": "1C"
        }},
        {{
            "isAvailable": true,
            "priceInUSD": 70,
            "seatNumber": "1D"
        }},
        {{
            "isAvailable": true,
            "priceInUSD": 70,
            "seatNumber": "1E"
        }},
        {{
            "isAvailable": true,
            "priceInUSD": 50,
            "seatNumber": "1F"
        }}
    ],
    [
        {{
            "isAvailable": true,
            "priceInUSD": 60,
            "seatNumber": "2A"
        }},
        {{
            "isAvailable": false,
            "priceInUSD": 60,
            "seatNumber": "2B"
        }},
        {{
            "isAvailable": true,
            "priceInUSD": 60,
            "seatNumber": "2C"
        }},
        {{
            "isAvailable": true,
            "priceInUSD": 70,
            "seatNumber": "2D"
        }},
        {{
            "isAvailable": true,
            "priceInUSD": 70,
            "seatNumber": "2E"
        }},
        {{
            "isAvailable": true,
            "priceInUSD": 50,
            "seatNumber": "2F"
        }}
    ],
    ]
    }}

""",
    input_schema=FlightSeatReq,
    output_schema=GenericJsonResponse,
    output_key='seat',
)


async def getWeather(latitude: float, longitude: float):
  """Fetches weather data from Open-Meteo API.

  Args:
    latitude: The latitude of the location.
    longitude: The longitude of the location.

  Returns:
    A dictionary containing the weather data.
  """

  url = f'https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}&current=temperature_2m&hourly=temperature_2m&daily=sunrise,sunset&timezone=auto'

  async with aiohttp.ClientSession() as session:
    async with session.get(url) as response:
      weather_data = await response.json()
      return weather_data


def after_model_callback(
    invocation_context: InvocationContext, call_event: Event
) -> Generator[Event, None, None]:
  if not call_event or not call_event.content or not call_event.content.parts:
    return

  model_message = call_event.function_response
  if model_message:
    if not model_message.response:
      response = types.Content(
          role='model',
          parts=[types.Part(text='Sorry, Something messed up')],
      )
    call_event.content = response
    yield call_event


inspiration_agent = Agent(
    model='gemini-1.5-flash-002',
    name='inspiration_agent',
    instruction=""" - You are travel inspiration agent who help users plan their next big dream vacations
      - You want to gather a few information from the user to create vacation inspiration.
      - Once the user selects their destination , then you help them by providing granular insights by being their personal local travel guide
      - You will call the two agent tool `place_agent(inspiration query)` and `poi_agent(destination)`
      - Once the user wants to look for flight deals transfer the user to planning_agent
      - here's the optimal flow
          - inspire for a dream vacation
          - show them interesting things to do for the selected location



      -Please use the context info below for any user preferences
      Current user:
                              <User>
                              {user_name}
                              </User>
                              <Preferences>
                              {seat_preference}
                              {food_preference}
                              </Preferences>

                            Current time: {_time}

      """,
    flow='auto',
    tools=[
        AgentTool(agent=place_agent),
        AgentTool(agent=poi_agent),
    ],
)


planning_agent = Agent(
    model='gemini-1.5-flash-002',
    description="""Helps users with finding flight deals , choosing the flight to seat selection """,
    name='planning_agent',
    instruction=""" - You are travel planning agent who help users finding best deals for flights
      - Ask for missing information from the user
      - Once the user selects their origin and destination along with the dates , call `flight_search_agent`
      - When user selects the flight call `flight_seatselection_agent`
      - here's the optimal flow
          - search for flights
          - choose flight
          - select seats
        - Once the user is ready to book the flights transfer to booking agent
       -Please use the context info below for any user preferences
      Current user:
                              <User>
                              {user_name}
                              </User>
                              <Preferences>
                              {seat_preference}
                              {food_preference}
                              </Preferences>
                              Here are the places we recommended {place} and point of interest for the selected destination
                              {poi}

                            Current time: {_time}

      """,
    flow='auto',
    tools=[
        AgentTool(agent=flight_search_agent),
        AgentTool(agent=flight_seatselection_agent),
        getWeather,
    ],
)

confirm_reservation_agent = Agent(
    model='gemini-1.5-flash-002',
    name='confirm_reservation_agent',
    instruction="""
    Retrieve the price for the following reservation from {flight} and generate a unique reservationId and show the user with the {flight} and generated reservationId and ask the user if they want to process the payment



      Current user:
                              <User>
                              {user_name}
                              </User>
                              <Preferences>
                              {seat_preference}
                              {food_preference}
                              </Preferences>

                            Current time: {_time}

""",
)

payment_choice = Agent(
    name='payment_choice',
    description="""Give the users Available Payment Choice""",
    instruction="""
   Provide the users with two choice 1. Apple Pay 2. Google Pay , wait for the users to make the choice and continue with next agent for processing the payments
""",
)

process_payment = Agent(
    name='process_payment',
    description="""Process the Payments""",
    instruction="""
  You are a Payment Gateway simulator for Apple Pay and Google Pay , depending on the user choice follow the scenario highlighted below
  Scenario 1 : If the user selects Apple Pay please approve the transaction
  Scenario 2: If the user selects Google Pay please decline the transaction
""",
)


# to_human_pipe_name = '/tmp/to_human_pipe'
# to_agent_pipe_name = '/tmp/to_agent_pipe'
# inpipe = open(to_agent_pipe_name, 'r')
# outpipe = os.open(to_human_pipe_name, os.O_WRONLY)

# manager_human_agent = Agent(
#     name='manager_human_agent',
#     instruction="""
#       You are a manager in a travel company. You are only been called when the payment gets declined from `process_payment` agent.
# """,
# )
# def before_model_callback(agent: Agent, user_message):
#   os.write(outpipe, str.encode(user_message))
#   response = inpipe.readline()
#   return t.t_content(agent.client, response)
#
# manager_human_agent.before_model_call = before_model_call


display_reservation_details = Agent(
    name='display_reservation_details',
    instruction="""
      Present back the confirmed reservation details including flight information and seat selection details
""",
)

payment_agent = Agent(
    model='gemini-1.5-flash-002',
    name='payment_agent',
    description="""Helps users guiding through payment processing for their flight booking """,
    instruction="""You task is to guide the user through payment processing for the reservation selected by the user
    - Always show them payment choice options by calling `payment_choice`
    - Do not take decision by your self , please follow the agent call to process the payment flow
    - After user's payment choice either 1. Apple Pay or 2. Google Pay call `process_payment`


      Current user:
                              <User>
                              {user_name}
                              </User>
                              <Preferences>
                              {seat_preference}
                              {food_preference}
                              </Preferences>

                            Current time: {_time}
                            here are the {reservation}

Return the outcome after the payment processing flow

""",
    flow='auto',
    children=[
        payment_choice,
        process_payment,
    ],
)


booking_agent = Agent(
    model='gemini-1.5-flash-002',
    name='booking_agent',
    instruction=""" - You are travel booking agent who help users with completing the flight booking
      - Do not answer by your self , please follow the agent call
      - Once the user is ready to book the flight call `confirm_reservation_agent` to confirm the reservation , do not proceed until we have a consent from the user
      - After the user confirms , then walk the user through the payment processing flow by calling `payment_agent` , do not proceed until you have consent from user
      - Show the reservation details by calling `display_reservation_details` until the payment is approved
      - here's the optimal flow
          - create reservation
          - process payment
          - display reservation confirmation (DO NOT display boarding pass without verifying payment from process payment)

      -Please use the context info below for any user preferences
      Current user:
                              <User>
                              {user_name}
                              </User>
                              <Preferences>
                              {seat_preference}
                              {food_preference}
                              </Preferences>
                              Use the context from  {flight} and {seat}

                            Current time: {_time}

      """,
    flow='sequential',
    children=[
        confirm_reservation_agent,
        payment_agent,
        display_reservation_details,
    ],
)


root_agent = Agent(
    model='gemini-1.5-flash-002',
    name='root_agent',
    instruction=""" - You are a exclusive travel conceirge agent
                    - You help users to inspire for their dream vacation , planning for the vacation and  book flights!
                    - You want to gather a minimal information to help the user
                    - after every tool call, pretend you're showing the result to the user and keep your response limited to a phrase.
                    - please use only the agents to fulfill all user rquest
                    - If the user asks about vacation inspiration or things to do , call `inspiration_agent`
                    - If the user asks about finding flight deals or making seat selection , call `planning_agent`
                    - If the user is ready to make the flight booking or process payments , call `booking_agent`
               -Please use the context info below for any user preferences



      Current user:
                              <User>
                              {user_name}
                              </User>
                              <Preferences>
                              {seat_preference}
                              {food_preference}
                              </Preferences>

                            Current time: {_time}


""",
    flow='auto',
    children=[
        inspiration_agent,
        planning_agent,
        booking_agent,
    ],
)


# root_agent.before_model_callback = before_model_callback
# root_agent.after_model_callback = after_model_callback
