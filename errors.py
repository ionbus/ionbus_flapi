"""flapi/errors.py

Error types used for clarity by different parts of Flapi.
"""

from __future__ import annotations


class FlapiError(RuntimeError):
    """Base class for errors thrown by the Flapi package."""


class NotInitializedError(FlapiError):
    """Error raised when the FlapiApp is accessed before initialization."""


class InitializationError(FlapiError):
    """Error raised when data initialization fails."""

    @classmethod
    def dependency(
        cls, extra: str, error: ImportError
    ) -> InitializationError:
        """Explain how to install a missing backend or Dash integration."""
        return cls(
            f"Cannot load {extra!r} dependencies ({error}). "
            f'Use pip install "ionbus-flapi[{extra}]", '
            "conda install -c ionbus -c conda-forge ionbus-flapi-all, "
            "or pixi add ionbus::ionbus-flapi-all."
        )


class NoContextError(FlapiError):
    """Error raised when Request Context is accessed outside an active
    request."""
