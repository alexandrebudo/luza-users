"""Porta de relógio (DI-04)."""

from datetime import datetime
from typing import Protocol


class Relogio(Protocol):
    def agora(self) -> datetime: ...
