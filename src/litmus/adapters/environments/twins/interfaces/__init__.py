"""
Ports of the twins provider: what each twin product and each kind of planted condition implements.
"""

from litmus.adapters.environments.twins.interfaces.plant import PlantStrategy
from litmus.adapters.environments.twins.interfaces.product import Product
from litmus.adapters.environments.twins.interfaces.trial import ProductTrial

__all__ = ["Product", "ProductTrial", "PlantStrategy"]
