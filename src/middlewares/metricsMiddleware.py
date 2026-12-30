import time
import logging
import json
from datetime import datetime, timezone
from pathlib import Path
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
from src.config import settings

# Logger próprio e sem propagação: o ficheiro só pode ter um JSON por linha,
# porque é esse o formato que o MetricsProcessor lê
Path(settings.METRICS_LOG_PATH).parent.mkdir(parents=True, exist_ok=True)
_handler = logging.FileHandler(settings.METRICS_LOG_PATH, encoding="utf-8")
_handler.setFormatter(logging.Formatter("%(message)s"))

metrics_logger = logging.getLogger("api_metrics")
metrics_logger.setLevel(logging.INFO)
metrics_logger.propagate = False
metrics_logger.addHandler(_handler)

class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.perf_counter()

        try:
            response = await call_next(request)
        except Exception:
            # O 500 só é gerado depois deste middleware, por isso é registado aqui
            self._record(request, 500, start_time)
            raise

        self._record(request, response.status_code, start_time)
        return response

    @staticmethod
    def _record(request: Request, status_code: int, start_time: float):
        metric_payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "method": request.method,
            "path": request.url.path,
            "status_code": status_code,
            "latency_ms": round((time.perf_counter() - start_time) * 1000, 2),
            "client_ip": request.client.host if request.client else "127.0.0.1"
        }
        metrics_logger.info(json.dumps(metric_payload))
