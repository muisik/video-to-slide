from __future__ import annotations

import threading
import time
from typing import Optional


class OperationCancelled(RuntimeError):
    """Raised when the user requests a safe stop."""


def raise_if_cancelled(stop_event: Optional[threading.Event]) -> None:
    if stop_event is not None and stop_event.is_set():
        raise OperationCancelled("İşlem kullanıcı tarafından durduruldu.")


def wait_with_cancel(
    stop_event: Optional[threading.Event],
    seconds: float,
) -> None:
    if seconds <= 0:
        raise_if_cancelled(stop_event)
        return
    if stop_event is not None:
        if stop_event.wait(seconds):
            raise OperationCancelled("İşlem kullanıcı tarafından durduruldu.")
    else:
        time.sleep(seconds)
