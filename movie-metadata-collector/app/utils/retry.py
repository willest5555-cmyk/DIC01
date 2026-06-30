"""Small dependency-free retry helper."""

import time
from collections.abc import Callable


def retry_with_backoff[T](
    operation: Callable[[], T],
    *,
    attempts: int,
    base_delay: float,
    retry_if: Callable[[Exception], bool],
) -> T:
    """Run an operation with exponential backoff for retryable exceptions."""

    for attempt in range(attempts):
        try:
            return operation()
        except Exception as exc:
            if attempt == attempts - 1 or not retry_if(exc):
                raise
            time.sleep(base_delay * (2**attempt))
    raise RuntimeError("retry loop exited unexpectedly")
