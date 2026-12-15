import importlib
import pkgutil

from .user import User

__all__ = ["User"]

for _module in pkgutil.iter_modules(__path__):
    importlib.import_module(f"{__name__}.{_module.name}")
