import json
import logging
from pathlib import Path
import pandas as pd
from src.config import settings

logger = logging.getLogger(__name__)

COLUMNS = ["timestamp", "method", "path", "status_code", "latency_ms", "client_ip"]

class MetricsProcessor:
    def __init__(self, log_path: str = settings.METRICS_LOG_PATH):
        self.log_path = log_path

    def process_and_clean(self) -> pd.DataFrame:
        records = []
        invalid_lines = 0
        with open(self.log_path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    # Ex.: última linha cortada a meio quando a API é interrompida
                    invalid_lines += 1

        if invalid_lines:
            logger.warning("%d linha(s) inválida(s) ignorada(s) em %s", invalid_lines, self.log_path)

        # columns= garante que as colunas existem mesmo com o log vazio
        df = pd.DataFrame(records, columns=COLUMNS)

        df["is_error"] = (df["status_code"] >= 400).astype(int)
        return df

    def calculate_kpis(self, df: pd.DataFrame) -> pd.DataFrame:
        summary = df.groupby(["path", "method"]).agg(
            avg_latency_ms=("latency_ms", "mean"),
            total_requests=("latency_ms", "count"),
            error_count=("is_error", "sum")
        ).reset_index()

        return summary

def main():
    processor = MetricsProcessor()
    try:
        df = processor.process_and_clean()
    except FileNotFoundError:
        raise SystemExit(f"{processor.log_path} não existe. Arranca a API e gera tráfego primeiro.")

    kpis = processor.calculate_kpis(df)
    Path(settings.KPIS_CSV_PATH).parent.mkdir(parents=True, exist_ok=True)
    kpis.to_csv(settings.KPIS_CSV_PATH, index=False)

    print(kpis.to_string(index=False))
    print(f"\nKPIs guardados em {settings.KPIS_CSV_PATH}")

if __name__ == "__main__":
    main()
