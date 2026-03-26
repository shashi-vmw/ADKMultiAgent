"""Abstract base class for tools."""

import abc


class ChaseTool(abc.ABC):
  """Abstract base class for tools."""

  name: str
  description: str
  is_used: bool = False

  def __init__(self, name: str, description: str):
    self.name = name
    self.description = description

  @abc.abstractmethod
  def run(self):
    """Runs the tool."""
    raise NotImplementedError("run is not implemented")

  @abc.abstractmethod
  def get_function_declaration(self):
    """Returns the function declaration for the tool."""
    raise NotImplementedError("get_function_declaration is not implemented")

  def get_name(self):
    return self.name

  def get_description(self):
    return self.description
