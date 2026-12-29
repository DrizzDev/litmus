"""
Models of the sandboxes: the model API and Vercel Sandbox settings.
"""

from litmus.adapters.sandbox.schemas.model import ModelSettings
from litmus.adapters.sandbox.schemas.vercel import VercelSettings

__all__ = ["ModelSettings", "VercelSettings"]
