"""Milestone 2: CSV upload, schema validation and row rejection."""
import csv
import io
import json
from datetime import datetime

from flask import current_app

from app import db
from app.models import Event

MAX_ROWS = 10000
NUMERIC = {"duration": float, "bytes_sent": int, "failed_logins": int, "connections": int}
TEXT_LIMIT = 64


class IngestionError(Exception):
    """The whole file is unusable (bad type, bad header, too big)."""


def _parse_row(row):
    ts_raw = (row.get("timestamp") or "").strip()
    try:
        ts = datetime.fromisoformat(ts_raw)
    except ValueError:
        raise ValueError(f"invalid timestamp '{ts_raw[:30]}'")

    text = {}
    for col in ("source", "destination", "protocol"):
        val = (row.get(col) or "").strip()
        if not val:
            raise ValueError(f"missing {col}")
        if len(val) > TEXT_LIMIT:
            raise ValueError(f"{col} too long")
        text[col] = val

    features = {}
    for col, cast in NUMERIC.items():
        raw = (row.get(col) or "").strip()
        try:
            num = cast(raw)
        except ValueError:
            raise ValueError(f"{col} is not a number ('{raw[:20]}')")
        if num < 0:
            raise ValueError(f"{col} is negative")
        features[col] = num
    return ts, text, features


def validate_and_load(file_storage):
    """Validate an uploaded CSV and save good rows as Events.

    Returns {"accepted": int, "rejected": [(line_number, reason), ...]}.
    Raises IngestionError if the file as a whole is unusable.
    The file is read in memory and never written to disk.
    """
    filename = (file_storage.filename or "").lower()
    if not filename.endswith(".csv"):
        raise IngestionError("Only .csv files are accepted.")

    try:
        text = file_storage.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise IngestionError("File is not valid UTF-8 text.")

    reader = csv.DictReader(io.StringIO(text))
    required = current_app.config["REQUIRED_COLUMNS"]
    header = [h.strip() for h in (reader.fieldnames or [])]
    missing = [c for c in required if c not in header]
    if missing:
        raise IngestionError("Missing required columns: " + ", ".join(missing))
    reader.fieldnames = header

    accepted, rejected = 0, []
    for line_no, row in enumerate(reader, start=2):  # line 1 is the header
        if line_no - 1 > MAX_ROWS:
            raise IngestionError(f"Too many rows (limit {MAX_ROWS}).")
        try:
            ts, text_fields, features = _parse_row(row)
        except ValueError as exc:
            rejected.append((line_no, str(exc)))
            continue
        db.session.add(Event(timestamp=ts, features_json=json.dumps(features), **text_fields))
        accepted += 1

    db.session.commit()
    return {"accepted": accepted, "rejected": rejected}
