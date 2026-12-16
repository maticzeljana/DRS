import importlib
import pkgutil

from .location import Location
from .user import User

__all__ = ["Location", "User"]

for _module in pkgutil.iter_modules(__path__):
    importlib.import_module(f"{__name__}.{_module.name}")