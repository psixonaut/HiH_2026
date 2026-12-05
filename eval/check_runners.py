"""Inspect the two LM Studio scorers independently on validated process data."""

import argparse
import json
from pathlib import Path

from yaml import YAMLError

from src.analysis.diagnostics import diagnose_process
from src.scoring.contract import ScoringConfig
from src.scoring.small_runners import SmallModelRunners
from src.to_be.comparison import ProcessSnapshot


def main() -> int:
    parser = argparse.ArgumentParser(description="Проверка двух оценщиков LM Studio до арбитража.")
    request = parser.add_mutually_exclusive_group(required=True)
    request.add_argument("--status", action="store_true", help="проверить идентификаторы без генерации")
    request.add_argument("--process", type=Path, help="путь к JSON процесса")
    parser.add_argument("--step", help="точный идентификатор шага, по умолчанию проверяются все")
    parser.add_argument("--models", type=Path, help="свой файл models.yaml с локальными model_id")
    args = parser.parse_args()
    if args.status and args.step is not None:
        parser.error("--step используется вместе с --process")
    try:
        runners = SmallModelRunners(models_path=args.models) if args.models else SmallModelRunners()
        if args.status:
            status = runners.models_available()
            output = status.model_dump(mode="json")
            ok = status.scorer_1.state == status.scorer_2.state == "available"
        else:
            process = ProcessSnapshot.capture(json.loads(args.process.read_text(encoding="utf-8"))).read()
            cfg = ScoringConfig(signals_by_step=diagnose_process(process).signals_by_step)
            rows = runners.collect(process, cfg, step_id=args.step)
            output = {
                "models": {role: {
                    "model_id": model.api_id, "provider": model.provider, "seed": model.seed,
                    "temperature": model.temperature, "max_tokens": model.max_tokens,
                } for role, model in runners.models.items()},
                "steps": {key: {role: row.model_dump(mode="json") for role, row in roles.items()}
                          for key, roles in rows.items()},
            }
            ok = all(row.issue is None for roles in rows.values() for row in roles.values())
    except (ValueError, OSError, YAMLError) as exc:
        parser.exit(2, f"{exc}\n")

    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
