"""Run the FireCast notebook end to end from the project root."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
NOTEBOOK = PROJECT_DIR / "FireCast_pipeline.ipynb"


def resolve_csv(cli_path: str | None) -> Path | None:
    candidate = cli_path or os.environ.get("FIRECAST_FPA_CSV")
    if candidate:
        path = Path(candidate).expanduser().resolve()
    else:
        candidates = [
            PROJECT_DIR / "2020_FPA_FOD_cons.csv",
            PROJECT_DIR / "input" / "2020_FPA_FOD_cons.csv",
        ]
        path = next((p.resolve() for p in candidates if p.is_file()), None)
        if path is None:
            return None
    if not path.is_file():
        raise FileNotFoundError(f"Не найден исходный CSV: {path}")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Запустить FireCast: обработать архив пожаров и погоды за 2020 год."
    )
    parser.add_argument(
        "--csv",
        help="Путь к 2020_FPA_FOD_cons.csv (или задайте FIRECAST_FPA_CSV).",
    )
    args = parser.parse_args()

    if not NOTEBOOK.is_file():
        parser.error(f"Не найден ноутбук проекта: {NOTEBOOK}")

    try:
        csv_path = resolve_csv(args.csv)
    except FileNotFoundError as error:
        parser.error(str(error))
    if csv_path is None:
        parser.error(
            "Укажите путь: python run_firecast.py --csv ПУТЬ_К_CSV, "
            "задайте FIRECAST_FPA_CSV или поместите файл в корень проекта/input/."
        )

    os.environ["FIRECAST_FPA_CSV"] = str(csv_path)
    executed_dir = PROJECT_DIR / "data" / "executed"
    executed_dir.mkdir(parents=True, exist_ok=True)

    command = [
        sys.executable,
        "-m",
        "jupyter",
        "nbconvert",
        "--to",
        "notebook",
        "--execute",
        "--ExecutePreprocessor.timeout=-1",
        "--output-dir",
        str(executed_dir),
        "--output",
        "FireCast_pipeline_executed.ipynb",
        NOTEBOOK.name,
    ]
    print(f"CSV: {csv_path}", flush=True)
    print("Запускаю конвейер. Первая загрузка погоды может занять время.", flush=True)
    try:
        subprocess.run(command, cwd=PROJECT_DIR, env=os.environ.copy(), check=True)
    except FileNotFoundError:
        print(
            "Не найден Jupyter/nbconvert. Установите зависимости: "
            "python -m pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 2
    except subprocess.CalledProcessError as error:
        print(
            "Выполнение ноутбука завершилось ошибкой. Подробности и вывод ячеек "
            f"смотрите в консоли; исполненный ноутбук может находиться в {executed_dir}.",
            file=sys.stderr,
        )
        return error.returncode or 1

    print("\nОбработка завершена. Результаты:")
    for relative in (
        "data/quality/model_metrics.csv",
        "data/predictions/backtest.csv",
        "data/dashboards/subject.html",
        "data/dashboards/operational.html",
    ):
        print(f"  {PROJECT_DIR / relative}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
