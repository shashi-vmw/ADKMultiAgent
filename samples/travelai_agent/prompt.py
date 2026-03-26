import json
from typing import List, Optional

from pydantic import BaseModel

from .types import ClientAttachment, ToolInvocation


class ClientMessage(BaseModel):
  role: str
  content: str
  experimental_attachments: Optional[List[ClientAttachment]] = None
  toolInvocations: Optional[List[ToolInvocation]] = None
