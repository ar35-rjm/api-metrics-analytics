import os
import tempfile
from pathlib import Path

# Tem de ser definido antes de importar a app: o log é aberto no import do middleware
os.environ["METRICS_LOG_PATH"] = str(Path(tempfile.mkdtemp()) / "logs" / "metrics.log")

import pytest

from src.config import settings


@pytest.fixture
def metrics_log():
    # Esvazia o log em vez de o apagar, porque o handler mantém o ficheiro aberto
    path = Path(settings.METRICS_LOG_PATH)
    path.write_text("")
    return path
