"""
The GitHub twin product: its seed, the agent's GitHub tools, the state read-back and its grading rules.
"""

from litmus.adapters.environments.twins.github.product import GitHubProduct
from litmus.adapters.environments.twins.github.rules import CommentRule, IssueRule

__all__ = ["IssueRule", "CommentRule", "GitHubProduct"]
