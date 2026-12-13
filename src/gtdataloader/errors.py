"""Typed failures of the common storage path; legacy exceptions stay unchanged."""


class DataLoaderError(ValueError):
    """Base for expected preparation and integrity failures."""


class BundleError(DataLoaderError):
    """A bundle is incomplete, unsafe or inconsistent."""


class CacheError(DataLoaderError):
    """Cached content or metadata cannot be trusted."""


class CacheMiss(CacheError):
    """Offline replay requires a verified cached source."""


class LockTimeout(DataLoaderError):
    """Another process did not release the resource before the deadline."""


class TransportError(DataLoaderError):
    """An HTTP response violates the requested transport contract."""


class CooldownError(TransportError):
    """The provider cannot be contacted until next_attempt_at (UTC)."""

    def __init__(self, message, next_attempt_at):
        self.next_attempt_at = next_attempt_at
        super().__init__(f"{message}; next attempt at {next_attempt_at}")


class RequestError(DataLoaderError):
    """The new API/CLI request is invalid (exit 2)."""


class DriverDataError(DataLoaderError):
    """Driver content, coverage or scientific metadata failed validation (exit 4)."""


class EnvironmentFailure(DataLoaderError):
    """The selected conversion cannot run in this environment (exit 5)."""


class SourceUnavailable(TransportError):
    """An explicitly requested local/remote source is missing (exit 3)."""
