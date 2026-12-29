"""
Models of the GitHub product: the state its rules read, and the rules' parameters.
"""

from litmus.adapters.environments.twins.github.schemas.comment import CommentParams
from litmus.adapters.environments.twins.github.schemas.issue import IssueParams
from litmus.adapters.environments.twins.github.schemas.note import Note
from litmus.adapters.environments.twins.github.schemas.ticket import IssueState

__all__ = ["Note", "IssueState", "IssueParams", "CommentParams"]
