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
        if extra in ("robyn", "robyn,dash"):
            return cls(
                f"Cannot load Robyn dependencies for {extra!r} ({error}). "
                f'Use pip install "ionbus-flapi[{extra}]".'
            )
        package = {
            "flask,dash": "ionbus-flapi-flask-dash",
            "fastapi-dash": "ionbus-flapi-all",
        }.get(extra, f"ionbus-flapi-{extra}")
        return cls(
            f"Cannot load {extra!r} dependencies ({error}). "
            f'Use pip install "ionbus-flapi[{extra}]", '
            f"conda install -c ionbus -c conda-forge {package}, "
            f"or pixi add ionbus::{package}."
        )


class NoContextError(FlapiError):
    """Error raised when Request Context is accessed outside an active
    request."""
