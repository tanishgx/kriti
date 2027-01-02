"""
kriti_reminders.py — "remind me in 20 minutes to drink water", for the Kriti OS shell.

Reminders are kept in ~/.life_missions/reminders.json, so they survive a restart.
One that came due while the computer was off is shown at the next start.
"""

import datetime as dt
import json
import os
import re
import threading

FILE = os.path.join(os.path.expanduser("~"), ".life_missions", "reminders.json")
HOW  = ("20m, 2h, 3d, 18:30, tomorrow 09:00, friday 18:30, 2027-01-31 09:00. To repeat it: "
        "daily 21:00, weekdays 07:00, every monday 09:00, monthly 5 09:00 (on the 5th)")

# The shell adds reminders while its watcher thread takes the due ones out.
_lock = threading.RLock()

_DAYS  = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
_AFTER = re.compile(r"(?:in )?(\d{1,5}) ?(m|h|d)(?:in|ins|inutes?|rs?|ours?|ays?)?")
_CLOCK = re.compile(r"(?:(.+?) )?(?:at )?(\d{1,2})(?:[:.](\d\d))? ?(am|pm)?")


def _repeat(day):
    """"every monday and friday" -> {"days": [0, 4]}, "monthly 5" -> {"monthday": 5}, or None
    if it's none of these. Days count from Monday as 0."""
    day = re.sub(r"\b(on|the|of)\b", " ", day).replace("everyday", "every day")
    if m := re.fullmatch(r"\s*(?:monthly|every month)\s*(\d\d?)(?:st|nd|rd|th)?\s*"
                         r"|\s*(?:every\s+)?(\d\d?)(?:st|nd|rd|th)?\s+(?:monthly|(?:every|each) month)\s*", day):
        number = int(m.group(1) or m.group(2))
        return {"monthday": number} if 1 <= number <= 31 else None
    words = re.findall(r"[a-z]+", day)
    if words in (["daily"], ["every", "day"]):
        return {"days": list(range(7))}
    named = {"weekday": range(5), "weekdays": range(5), "weekend": (5, 6), "weekends": (5, 6)}
    again = any(w in ("every", "weekly", "each") or w in named or w.endswith("days") for w in words)
    found = set()
    for w in words:
        if w in ("every", "weekly", "each", "and", "week"):
            continue
        days = named.get(w) or [i for i, d in enumerate(_DAYS) if len(w) > 2 and (d.startswith(w) or d + "s" == w)]
        if not days or re.search(r"\d", day):
            return None
        found.update(days)
    return {"days": sorted(found)} if again and found else None


def _next(at, repeat, now):
    """The first time after now, at the time of day of at, that the repetition allows."""
    at = max(at, now.replace(hour=at.hour, minute=at.minute, second=0, microsecond=0))
    while True:
        last = (at.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
        if at > now and (at.weekday() in repeat["days"] if "days" in repeat
                         else at.day == min(repeat["monthday"], last.day)):
            return at
        at += dt.timedelta(days=1)


def when_is(text, now):
    """What a time means: (datetime, how it repeats or {}), or None if it's unclear or past."""
    text = " ".join(text.lower().split()).removeprefix("at ")
    text = re.sub(r"^(\d{4}-\d\d-\d\d)t", r"\1 ", text)
    m = _AFTER.fullmatch(text)
    if m:
        unit = {"m": "minutes", "h": "hours", "d": "days"}[m.group(2)]
        return (now + dt.timedelta(**{unit: int(m.group(1))}), {}) if int(m.group(1)) else None

    m = _CLOCK.fullmatch(text)
    if not m or not (m.group(3) or m.group(4)):      # "5" alone could be anything
        return None
    day, hour, minute, half = m.group(1) or "", int(m.group(2)), int(m.group(3) or 0), m.group(4)
    if half:
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if half == "pm" else 0)
    repeat = _repeat(day) or {}
    try:
        at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if re.fullmatch(r"\d{4}-\d\d-\d\d", day):
            at = dt.datetime.combine(dt.date.fromisoformat(day), at.time())
        elif day == "tomorrow":
            at += dt.timedelta(days=1)
        elif day.removeprefix("next ") in _DAYS:
            ahead = (_DAYS.index(day.removeprefix("next ")) - now.weekday()) % 7
            at += dt.timedelta(days=ahead)
            if at <= now:
                at += dt.timedelta(days=7)
        elif repeat:
            at = _next(at, repeat, now)
        elif day in ("", "today"):
            if at <= now and day != "today":
                at += dt.timedelta(days=1)
        else:
            return None
    except ValueError:
        return None
    return (at, repeat) if at > now else None


def repeats(reminder):
    """How it repeats. Reminders made before 2027-01-02 say only whether it's daily."""
    return reminder.get("repeat") or ({"days": list(range(7))} if reminder.get("daily") else {})


def load():
    try:
        with open(FILE) as f:
            found = [r for r in json.load(f) if r["text"] and dt.datetime.fromisoformat(r["at"])]
        return sorted(found, key=lambda r: r["at"])
    except (OSError, ValueError, KeyError, TypeError):
        return []


def _save(reminders):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE + ".new", "w") as f:
        json.dump(reminders, f, indent=2)
    os.replace(FILE + ".new", FILE)


def show(reminder):
    at = dt.datetime.fromisoformat(reminder["at"])
    repeat = repeats(reminder)
    days = repeat.get("days", [])
    day = (f"day {repeat['monthday']} of every month" if "monthday" in repeat else
           "every day" if len(days) == 7 else
           "every " + ", ".join(_DAYS[d][:3].capitalize() for d in days) if days else at.strftime("%a %d %b"))
    return f"{day} {at:%H:%M}  {reminder['text']}"


def add(when, text, now=None):
    """Returns the new reminder, or None if the time isn't clear."""
    found = when_is(when, now or dt.datetime.now())
    if not found or not text.strip():
        return None
    reminder = {"at": found[0].isoformat(timespec="seconds"), "repeat": found[1],
                "text": " ".join(text.split())}
    with _lock:
        _save(load() + [reminder])
    return reminder


def drop(number):
    """Remove one by its number in load(), counted from 1. Returns it, or None."""
    with _lock:
        reminders = load()
        if not 1 <= number <= len(reminders):
            return None
        gone = reminders.pop(number - 1)
        _save(reminders)
        return gone


def drop_all():
    """Returns how many there were."""
    with _lock:
        n = len(load())
        _save([])
        return n


def take_due(now=None):
    """The reminders that are due. They're removed, or moved to the next time."""
    now = now or dt.datetime.now()
    with _lock:
        due, later = [], []
        for r in load():
            at = dt.datetime.fromisoformat(r["at"])
            if at > now:
                later.append(r)
                continue
            due.append(r)
            if repeats(r):
                later.append({**r, "at": _next(at, repeats(r), now).isoformat(timespec="seconds")})
        if due:
            _save(later)
        return due
