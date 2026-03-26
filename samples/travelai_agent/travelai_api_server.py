"""
Demonstration of VertexAI Agents SDK for Travel AI Concierge
Author : Arun Santhanagopalan (asanthan@google.com)
Date : 11/11/2024
Last Updated: 01/10/2025 gkcng@google.com
"""

import importlib
import json
import uuid
from collections.abc import Sequence
from datetime import datetime
from typing import List

from fastapi import FastAPI, Request as FastAPIRequest
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from contextlib import asynccontextmanager

from google.genai import types
from pydantic import BaseModel

from agents import Agent, Runner
from agents.sessions import BaseSessionService, InMemorySessionService, Session
from agents.artifacts import InMemoryArtifactService

from .prompt import ClientMessage

origins = [
    'http://localhost',
    'http://localhost:3000',
    'http://localhost:3001',
    '*',
]

# Replaces @app.on_event(startup)
@asynccontextmanager
async def lifespan(app: FastAPI):

    # Sets up the runner and the session storage service,
    # We do not create nor load a session globally, but on demand by request.
    agent_module_path = 'travelai_agent'
    agent_module = importlib.import_module(agent_module_path)
    root_agent = agent_module.agent.root_agent

    session_service  = InMemorySessionService()
    artifact_service = InMemoryArtifactService()
    session = session_service.create(agent_module_path, "user")

    agents_runner = Runner(
      app_name=agent_module_path,
      agent=root_agent,
      artifact_service=artifact_service,
      session_service=session_service )

    print("loaded successfully!")

    yield {
        "agents_runner": agents_runner,
        "session": session,
    }
    # Clean up

app = FastAPI(lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)


class AIRequest(BaseModel):
  query: str


class Request(BaseModel):
  messages: List[ClientMessage]


def stream_text(messages: List[ClientMessage], session: Session, agents: Runner):

  myuuid = uuid.uuid4()
  session.state['_time'] = str(datetime.now())
  session.state['user_name'] = str('Arun')
  session.state['seat_preference'] = str('Aisle')
  session.state['food_preference'] = str('Asian Vegetarian')

  for event in agents.run(
      session=session,
      new_message=types.Content(
          role=messages[-1].role, parts=[types.Part(text=messages[-1].content)]
      ),
  ):
    final_response = event.is_final_response()
    function_calls = event.get_function_calls()
    function_responses = event.get_function_responses()
    agent_res = json.loads(
        event.content.model_dump_json(indent=2, exclude_none=True)
    )

    if final_response:
      myuuid = uuid.uuid4()
      print('inside the content call...')
      print(event.content.model_dump_json(indent=2, exclude_none=True))
      yield '{{"res":{{"toolCallId":"{id}","toolName":"{name}","result":{result}}}}}\n'.format(
          id=str(myuuid),
          name='agent_feedback',
          result=json.dumps([{'text': f'{agent_res["parts"][0]}'}]),
      )

    elif len(function_calls) > 0:
      myuuid = uuid.uuid4()
      print('inside the function call...')
      for function_call in function_calls:
        print(function_call.name)

    elif len(function_responses) > 0:
      myuuid = uuid.uuid4()
      print('inside the function response call...')
      if not event.actions.pending:
        for function_response in function_responses:
          details = function_response.response
          recommended_list = list(details.values())
          print(details.values())

          yield '{{"res":{{"toolCallId":"{id}","toolName":"{name}","result":{result}}}}}\n'.format(
              id=str(myuuid),
              name=function_response.name,
              result=json.dumps(recommended_list),
          )


@app.post('/api/chat')
async def travelai_agent_api(request: FastAPIRequest, chat_request: Request, protocol: str = 'data'):
  """
  ```
  cd samples/
  fastapi dev travelai_agent/travelai_api_server.py
  ```

  To test without a GUI:
  1. Set browser to http://localhost:8000/docs
  2, Expand /api/chat
  3. Click "Try it out"
  4. Copy the following json into "Request body"
  5. Click "Execute"

  ```json
  {
    "messages": [
      {
        "role": "user",
        "content": "Inspire me about Maldives"
      }
    ]
  }
  ```
  """
  session = request.state.session
  agents_runner = request.state.agents_runner

  messages = chat_request.messages
  print(messages)
  response = StreamingResponse(stream_text(messages, session, agents_runner))
  response.headers['x-vercel-ai-data-stream'] = 'v1'
  return response
