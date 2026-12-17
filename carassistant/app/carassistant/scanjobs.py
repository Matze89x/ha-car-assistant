"""Short-lived jobs for the scan of a paper (so far the registration certificate): the photo goes in, a job id comes back at once, and the page asks for how far
it is - the phase (``reading``, ``checking``, ``done``; ``error`` when it failed), the seconds, and the fields that are known so far.

A job lives in memory only, belongs to ONE person (another person gets "not found", not "forbidden": the id is not even confirmed to exist), is bounded (a few
per person and in all) and is forgotten ten minutes after it began. The photo is held only while it is read: it is never written anywhere by this module (the
reading itself uses its usual temporary files, deleted at once), and the bytes are dropped the moment the reading is over. What stays for the ten minutes is the
answer (plate, VIN, ...); a restart of the app forgets everything.
"""

from __future__ import annotations

import secrets
import threading
import time
from collections.abc import Callable

TTL = 600.0  # seconds a job is kept, counted from its start
PER_PERSON = 3  # jobs of one person that may exist at the same time (a new one beyond it is refused: "wait for the last scan")
IN_ALL = 12  # jobs of everybody together
PHASES = ("reading", "checking", "done", "error")

_lock = threading.Lock()
_jobs: dict[str, dict] = {}


class Busy(Exception):
    """Too many jobs of this person (or of everybody) at the moment."""


def _purge(now: float) -> None:
    for key in [k for k, j in _jobs.items() if now - j["began"] > TTL]:
        del _jobs[key]


def start(person, data: bytes, work: Callable[..., dict], clock: Callable[[], float] = time.monotonic) -> str:
    """Begin a job for ``person`` (any hashable id; ``None`` is the person without an account). ``work(data, progress)`` is the reading (``registration.scan_file``);
    it runs in a thread of its own. Returns the id of the job; ``Busy`` when there are too many."""
    now = clock()
    key = secrets.token_urlsafe(12)
    with _lock:
        _purge(now)
        if len(_jobs) >= IN_ALL or sum(1 for j in _jobs.values() if j["person"] == person) >= PER_PERSON:
            raise Busy
        _jobs[key] = {
            "person": person,
            "began": now,
            "clock": clock,
            "phase": "reading",
            "fields": {},
            "found": [],
            "unsure": [],
            "inspection": "",
            "readings": 0,
            "ended": None,
        }

    def progress(phase: str, partial: dict) -> None:
        _update(key, phase, partial)

    def run(photo: bytes) -> None:
        try:
            result = work(photo, progress)
        except ValueError:
            _update(key, "error", {"error": "not_a_photo"})
        except Exception:  # (whatever goes wrong in the reading is an error of the job, never a crash of the thread)
            _update(key, "error", {"error": "failed"})
        else:
            _update(key, "done", result)

    threading.Thread(target=run, args=(data,), name="scanjob", daemon=True).start()  # (the thread holds the photo; the job does not)
    return key


def _update(key: str, phase: str, partial: dict) -> None:
    with _lock:
        job = _jobs.get(key)
        if job is None:  # expired while it was reading: the answer is not wanted
            return
        job["phase"] = phase
        for name in ("fields", "found", "unsure", "inspection", "readings", "error"):
            if name in partial:
                job[name] = partial[name]
        if phase in ("done", "error"):
            job["ended"] = job["clock"]()


def get(person, key: str) -> dict | None:
    """The state of a job of THIS person, else None (unknown, expired or somebody else's - not told apart)."""
    with _lock:
        now = time.monotonic()
        job = _jobs.get(key)
        if job is not None:
            now = job["clock"]()
        _purge(now)
        job = _jobs.get(key)
        if job is None or job["person"] != person:
            return None
        end = job["ended"] if job["ended"] is not None else now
        out = {
            "id": key,
            "phase": job["phase"],
            "elapsed": round(end - job["began"], 1),
            "fields": dict(job["fields"]),
            "found": list(job["found"]),
            "unsure": list(job["unsure"]),
            "inspection": job["inspection"],
            "readings": job["readings"],
        }
        if "error" in job:
            out["error"] = job["error"]
        return out


def clear() -> None:
    """Forget every job (tests)."""
    with _lock:
        _jobs.clear()
