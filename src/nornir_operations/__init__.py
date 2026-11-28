"""A catalog of Nornir Operations, with input and output models defined in Pydantic."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("nornir-operations")
except PackageNotFoundError:  # pragma: no cover - only when the package is not installed
    __version__ = "0.0.0"

__all__ = ["__version__"]
