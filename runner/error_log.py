import json
import os

from datetime import datetime, timezone
from threading import Lock

from runner.recorder import AttemptRecorder


_ERROR_LOCK = Lock()


def log_run_error(
    recorder: AttemptRecorder,
    attempt_id: str,
    stage: str,
    error: Exception
) -> None:

    event = {
        "event": "attempt_error",
        "run_id": recorder.run_id,
        "attempt_id": attempt_id,
        "stage": stage,
        "error_type": type(error).__name__,
        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat()
    }

    path = recorder.path.with_name(
        "errors.jsonl"
    )

    line = json.dumps(
        event,
        ensure_ascii=False
    )

    with _ERROR_LOCK:

        with path.open(
            "a",
            encoding="utf-8"
        ) as file:

            file.write(line + "\n")
            file.flush()

            os.fsync(file.fileno())