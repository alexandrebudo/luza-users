"""Logs estruturados em JSON (LOG-01). Nunca registrar corpo de requisição: tem CPF (LOG-04)."""

import json
import logging
import sys
from datetime import UTC, datetime

_NIVEIS = {"WARNING": "WARNING", "ERROR": "ERROR", "CRITICAL": "CRITICAL", "INFO": "INFO", "DEBUG": "DEBUG"}


class FormatoJson(logging.Formatter):
    def format(self, registro: logging.LogRecord) -> str:
        corpo = {
            "timestamp": datetime.fromtimestamp(registro.created, UTC).isoformat(),
            "severity": _NIVEIS.get(registro.levelname, "DEFAULT"),
            "message": registro.getMessage(),
            "logger": registro.name,
        }
        for chave in ("http_method", "http_path", "http_status", "duracao_ms", "correlation_id", "trace"):
            if hasattr(registro, chave):
                corpo[chave] = getattr(registro, chave)
        if registro.exc_info:
            corpo["stack_trace"] = self.formatException(registro.exc_info)
        return json.dumps(corpo, ensure_ascii=False)


def configurar_logs(nivel: str = "INFO") -> None:
    manipulador = logging.StreamHandler(sys.stdout)
    manipulador.setFormatter(FormatoJson())
    raiz = logging.getLogger()
    raiz.handlers = [manipulador]
    raiz.setLevel(nivel)
    for nome in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logging.getLogger(nome).handlers = []
        logging.getLogger(nome).propagate = nome != "uvicorn.access"
