"""Turn a free-form workout description into workout form values.

Example input:
    peleton 01:14:27 625 active calories 116 avg hr 123 max hr November 29
    5:15pm - 6:29pm 27.46 miles 60 cadence 213 output 63 resistance

parse_workout_text() returns (fields, notes):
  fields -- dict keyed by the workout form's input names, values as strings
            ready to drop into the form (dates YYYY-MM-DD, times HH:MM,
            duration hh:mm:ss). Only recognized values are included.
  notes  -- short human-readable messages about anything guessed or ignored.

Nothing here touches the database; the /quick route shows the result in the
normal form so the user can review it before saving.
"""
import re
from datetime import date, timedelta

# Full type names are matched first (longest first, so "Gym Bike Blue" wins
# over "Gym Bike"); aliases are only consulted if no full name matched.
TYPE_ALIASES = [
    (r"pelotons?", "Peleton"),
    (r"assault\s*bike", "Air Bike"),
    (r"stair\s*master|stairmaster|stairs|stepper|step\s*mill", "Stair Stepper"),
    (r"rower|row(?:ing|ed)?", "Rowing"),
    (r"bike\s*ride|ride|cycling", "Outdoor Cycle"),
    (r"walk(?:ing|ed)?", "Outdoor Walk"),
    (r"run(?:ning)?|ran|jog(?:ging)?", "Outdoor Run"),
]

# Types whose form uses peleton_output for watts instead of avg_power.
OUTPUT_TYPES = {"Peleton", "Gym Bike Blue"}

AVG = r"(?:avg\.?|average)\s*"
# (label regex, field). Order matters where one label is a prefix of another.
LABELS = [
    (r"(?:max\.?|maximum|peak)\s*(?:hr|heart\s*rate|bpm)", "max_heart_rate"),
    (rf"(?:{AVG})?(?:hr|heart\s*rate|bpm)", "avg_heart_rate"),
    (r"(?:active\s*)?(?:calories|cals?|kcal)", "active_calories"),
    (r"miles?|mi", "miles"),
    (rf"(?:{AVG})?(?:cadence|rpm|spm)", "avg_cadence"),
    (rf"(?:{AVG})?(?:total\s*)?output", "peleton_output"),
    (rf"(?:{AVG})?(?:power|watts?|w)", "avg_power"),  # remapped for OUTPUT_TYPES
    (rf"(?:{AVG})?resistance", "peleton_resistance"),
    (r"meters?|metres?|m", "meters"),
    (r"flights?|floors?", "flights"),
    (r"(?:ft|feet)?\s*(?:elevation(?:\s*gain)?|elev\.?|gain)|ft|feet", "elevation_gain"),
    (r"vo2\s*max|vo2", "vo2_max"),
]
FLOAT_FIELDS = {"miles", "vo2_max"}

MONTHS = {m: i for i, names in enumerate([
    ("jan", "january"), ("feb", "february"), ("mar", "march"), ("apr", "april"),
    ("may",), ("jun", "june"), ("jul", "july"), ("aug", "august"),
    ("sep", "sept", "september"), ("oct", "october"), ("nov", "november"),
    ("dec", "december"),
], start=1) for m in names}
MONTH_RE = "|".join(sorted(MONTHS, key=len, reverse=True))

NUM = r"(?<![\d.:/])(\d+(?:\.\d+)?)"
FILLER = {"and", "with", "for", "at", "on", "the", "a", "an", "of", "in", "to",
          "from", "today", "workout", "session", "did", "my", "i"}


class _Text:
    """Lower-cased text that blanks out each span once it has been used."""

    def __init__(self, s):
        self.s = " " + s.lower().replace("–", "-").replace("—", "-") + " "

    def take(self, pattern, flags=0):
        m = re.search(pattern, self.s, flags)
        if m:
            self.s = self.s[:m.start()] + " " * (m.end() - m.start()) + self.s[m.end():]
        return m

    def leftovers(self):
        words = re.findall(r"[a-z0-9.:/]+", self.s)
        return [w for w in words if w not in FILLER and w.strip(".")]


def _clock(h, m, ampm):
    h, m = int(h), int(m or 0)
    if ampm:
        if not 1 <= h <= 12:
            return None
        h = h % 12 + (12 if ampm == "pm" else 0)
    if not (0 <= h <= 23 and 0 <= m <= 59):
        return None
    return h, m


def _fmt_hms(total_seconds):
    h, rem = divmod(int(total_seconds), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def _pick_year(month, day, today):
    """Most recent date with this month/day that isn't in the future."""
    for year in (today.year, today.year - 1):
        try:
            d = date(year, month, day)
        except ValueError:
            continue
        if d <= today:
            return d
    return None


def parse_workout_text(text, workout_types, today=None):
    today = today or date.today()
    t = _Text(text or "")
    fields, notes = {}, []

    # --- Duration hh:mm:ss (done first so its colons aren't read as a clock time)
    m = t.take(r"(?<![\d:])(\d{1,2}):(\d{2}):(\d{2})(?![\d:])")
    if m:
        h, mi, s = map(int, m.groups())
        if mi <= 59 and s <= 59:
            fields["duration"] = f"{h:02d}:{mi:02d}:{s:02d}"

    # --- Start/end time range: "5:15pm - 6:29pm", "5:15 to 6:29 pm", "17:15-18:29"
    ampm = r"\s*([ap])\.?m?\.?"
    m = t.take(rf"(?<![\d:])(\d{{1,2}})(?::(\d{{2}}))?(?:{ampm})?\s*(?:-|to|until|till)\s*"
               rf"(\d{{1,2}})(?::(\d{{2}}))?(?:{ampm})?(?![\d:])")
    if m and (m.group(2) or m.group(5) or m.group(3) or m.group(6)):
        sh, sm, sap, eh, em, eap = m.groups()
        sap = sap and sap + "m"
        eap = eap and eap + "m"
        end = _clock(eh, em, eap)
        start = _clock(sh, sm, sap or eap)
        # "11:30 - 12:15pm": borrowing "pm" would put start after end, so it was am.
        if start and end and not sap and eap and start > end:
            start = _clock(sh, sm, "am" if eap == "pm" else "pm")
        if start and end:
            fields["start_time"] = f"{start[0]:02d}:{start[1]:02d}"
            fields["end_time"] = f"{end[0]:02d}:{end[1]:02d}"

    # --- A lone clock time with am/pm is the start time: "at 5:15pm"
    if "start_time" not in fields:
        m = t.take(rf"(?<![\d:])(\d{{1,2}})(?::(\d{{2}}))?{ampm}(?![a-z])")
        if m:
            start = _clock(m.group(1), m.group(2), m.group(3) + "m")
            if start:
                fields["start_time"] = f"{start[0]:02d}:{start[1]:02d}"

    # --- Date
    d = None
    if t.take(r"\byesterday\b"):
        d = today - timedelta(days=1)
    elif t.take(r"\btoday\b"):
        d = today
    elif m := t.take(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)"):
        try:
            d = date(*map(int, m.groups()))
        except ValueError:
            pass
    elif m := t.take(rf"\b({MONTH_RE})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b"
                     rf"(?:,?\s+(20\d\d)\b(?!\s*[a-z]))?"):
        mon, day, year = MONTHS[m.group(1)], int(m.group(2)), m.group(3)
        if year:
            try:
                d = date(int(year), mon, day)
            except ValueError:
                pass
        else:
            d = _pick_year(mon, day, today)
    elif m := t.take(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({MONTH_RE})\b"):
        d = _pick_year(MONTHS[m.group(2)], int(m.group(1)), today)
    elif m := t.take(r"(?<![\d.])(\d{1,2})/(\d{1,2})(?:/(\d{2}|\d{4}))?(?![\d.])"):
        mon, day, year = int(m.group(1)), int(m.group(2)), m.group(3)
        if year:
            try:
                d = date(int(year) + (2000 if len(year) == 2 else 0), mon, day)
            except ValueError:
                pass
        else:
            d = _pick_year(mon, day, today)
    if d:
        fields["workout_date"] = d.isoformat()
    else:
        notes.append("No date found, so today's date is filled in.")

    # --- Other duration forms: "1h 14m 27s", "74 min", "45:30" (mm:ss)
    if "duration" not in fields:
        if m := t.take(r"(?<![\d.])(\d+)\s*h(?:rs?|ours?)?\s*(?:(\d+)\s*m(?:in(?:utes?|s)?)?)?"
                       r"\s*(?:(\d+)\s*s(?:ec(?:onds?|s)?)?)?\b"):
            h, mi, s = (int(g or 0) for g in m.groups())
            fields["duration"] = _fmt_hms(h * 3600 + mi * 60 + s)
        elif m := t.take(r"(?<![\d.])(\d+(?:\.\d+)?)\s*min(?:utes?|s)?\b"):
            fields["duration"] = _fmt_hms(float(m.group(1)) * 60)
        elif m := t.take(r"(?<![\d:])(\d{1,3}):([0-5]\d)(?![\d:])"):
            fields["duration"] = _fmt_hms(int(m.group(1)) * 60 + int(m.group(2)))
    if "duration" not in fields and "start_time" in fields and "end_time" in fields:
        sh, sm = map(int, fields["start_time"].split(":"))
        eh, em = map(int, fields["end_time"].split(":"))
        mins = (eh * 60 + em - sh * 60 - sm) % (24 * 60)
        if mins:
            fields["duration"] = _fmt_hms(mins * 60)
            notes.append("Duration was worked out from the start and end times.")

    # --- Workout type
    wtype = None
    for name in sorted(workout_types, key=len, reverse=True):
        if t.take(r"\b" + r"\s*".join(map(re.escape, name.lower().split())) + r"\b"):
            wtype = name
            break
    if not wtype:
        for pattern, name in TYPE_ALIASES:
            if name in workout_types and t.take(rf"\b(?:{pattern})\b"):
                wtype = name
                break
    if wtype:
        fields["workout_type"] = wtype
    else:
        notes.append("Couldn't tell the workout type. Pick one below.")

    # --- Labeled numbers: "625 active calories", then "calories: 625"
    def store(field, raw):
        if field == "avg_power" and wtype in OUTPUT_TYPES:
            field = "peleton_output"
        if field in fields:
            return
        value = float(raw)
        fields[field] = (f"{value:g}" if field in FLOAT_FIELDS else str(round(value)))

    for label, field in LABELS:
        while m := t.take(rf"{NUM}\s*(?:{label})(?![a-z])"):
            store(field, m.group(1))
    for label, field in LABELS:
        while m := t.take(rf"(?<![a-z])(?:{label})\s*[:=]?\s*{NUM}"):
            store(field, m.group(1))

    leftover = t.leftovers()
    if leftover:
        notes.append("Didn't understand: " + " ".join(leftover))
    return fields, notes
