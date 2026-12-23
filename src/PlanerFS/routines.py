# PYTHON IMPORTS
from calendar import monthrange
from datetime import date, datetime, time, timedelta, timezone
from os import listdir, remove
from os.path import basename, dirname, exists, isdir, join
from re import findall, match, sub
from icalendar import Calendar

# PLUGIN IMPORTS
from . import CONFIGPATH, ERRORLOG, ICSNAME, ICSNAME2, _  # for localized messages
from .settings import SHIFTCOLOR, Settings

WEEKDAYS = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")


def writeError(source, text):
	old = ""
	if exists(ERRORLOG):
		with open(ERRORLOG, encoding="utf-8", errors="replace") as f:
			old = f.read()
	entry = f"plfs_err:\n{source}\n{text}\n"
	if entry not in old:  # The files are read again and again, one entry is enough.
		with open(ERRORLOG, "a", encoding="utf-8") as f:
			f.write(entry)


def onlineDir(value):
	# The directory for the downloaded calendars. /tmp was the default, they were gone after a restart.
	return join(value, "") if value and value.rstrip("/") != "/tmp" else CONFIGPATH


def calendarFiles(datDir, calsDir, secFile=None):
	files = []
	names = []
	for folder in (datDir, CONFIGPATH, onlineDir(calsDir)):
		if folder and isdir(folder):
			for name in sorted(listdir(folder), key=lambda x: (x not in (ICSNAME, ICSNAME2), x)):  # own calendars first
				path = join(folder, name)
				if name.endswith(".ics") and path not in files and not (name in (ICSNAME, ICSNAME2) and name in names):
					files.append(path)
					names.append(name)
	secFile = (secFile or "").replace("//", "/")
	if secFile not in files and exists(secFile):
		files.append(secFile)
	return files


def isOnlineFile(path, calsDir):
	# 1name.ics or 2name.ics, the number is the calendar. 2027.ics is no download.
	return dirname(path) == dirname(onlineDir(calsDir)) and match(r"[12]\D", basename(path)) is not None


def isSecondCalendar(path, calsDir):
	return basename(path) == ICSNAME2 or (isOnlineFile(path, calsDir) and basename(path).startswith("2"))


def isSchoolHolidays(path):
	return basename(path) in ("1ferien.ics", "1ferien2.ics")


def removeOnline(name, calsDir, keep=None):
	for number in ("1", "2"):
		path = join(onlineDir(calsDir), f"{number}{name}.ics")
		if number != str(keep) and exists(path):
			remove(path)


def localTime(value):
	# The plugin works with the local time of the receiver, without a time zone.
	return value if value.tzinfo is None else value.astimezone().replace(tzinfo=None)


def oneLine(text):
	return str(text).replace("\\n", ", ").replace("\n", ", ")


def reminderTime(start, alert):
	# alert = (time of the first reminder, text, unit, number), unit is None for a fixed date and time.
	unit = {"m": "minutes", "h": "hours", "d": "days"}.get(alert[2])
	return start - timedelta(**{unit: alert[3]}) if unit else alert[0]


def icsText(text):
	return str(text).replace("\r", "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def eventToIcs(event):
	# event: see Rules.parseComponent
	title, category, start, end, action, rule, description = event[:7]
	allDay = event[12] == "ganztag"
	description = f"DESCRIPTION:{icsText(description or title)}"
	lines = ["BEGIN:VEVENT"]
	if allDay:
		lines.append(f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}")
		lines.append(f"DTEND;VALUE=DATE:{(end + timedelta(1)).strftime('%Y%m%d')}")  # DTEND is the day after the last one.
	else:
		lines.append(f"DTSTART;TZID=Europe/Berlin:{start.strftime('%Y%m%dT%H%M%S')}")
		lines.append(f"DTEND;TZID=Europe/Berlin:{end.strftime('%Y%m%dT%H%M%S')}")
	lines.append(f"SUMMARY:{icsText(title)}")
	if category:
		lines.append(f"CATEGORIES:{category.strip()}")
	if rule and rule[0]:
		entries = [f"FREQ={rule[0]}"]
		for name, value in (("INTERVAL", rule[1]), ("BYMONTH", rule[2]), ("BYDAY", rule[7]), ("BYMONTHDAY", rule[3]), ("UNTIL", rule[4]), ("BYHOUR", rule[6]),
			("BYMINUTE", rule[5]), ("BYYEARDAY", rule[8]), ("BYWEEKNO", rule[9]), ("WKST", rule[10]), ("COUNT", rule[11]), ("BYSETPOS", rule[12] if len(rule) > 12 else None)):
			if value is None:
				continue
			if isinstance(value, datetime):
				value = value.strftime("%Y%m%dT%H%M%S")
			elif isinstance(value, date):
				value = value.strftime("%Y%m%d")
			elif isinstance(value, (list, tuple)):
				value = ",".join(str(x) for x in value)
			entries.append(f"{name}={value}")
		lines.append(f"RRULE:{';'.join(entries)}")
	for day in event[17]:
		if allDay:
			lines.append(f"EXDATE;VALUE=DATE:{day.strftime('%Y%m%d')}")
		else:
			lines.append(f"EXDATE;TZID=Europe/Berlin:{day.strftime('%Y%m%d')}T{start.strftime('%H%M%S')}")
	lines.append(description)
	if event[10]:
		lines.append(f"COMMENT:{icsText(event[10])}")
	if event[13] and event[13].strip():
		lines.append(f"LOCATION:{icsText(event[13].strip())}")
	if action == "no_startscreen" or event[16]:
		lines.append("ACTION:no_startscreen")
	alarm = None
	if event[11]:
		text = event[15][1] if event[15] else None
		alarm = [f"ACTION:{action if action and action != 'no_startscreen' else 'DISPLAY'}",
			f"TRIGGER{'' if event[11].startswith(';') else ':'}{event[11]}", f"DESCRIPTION:{icsText(text)}" if text else description]
	elif action and action != "no_startscreen":  # at the start, also the sound of a timer
		alarm = [f"ACTION:{action}", "TRIGGER:PT0S", description]
	if alarm:
		lines.extend(["BEGIN:VALARM"] + alarm + ["END:VALARM"])
	lines.append("END:VEVENT")
	return "\n".join(lines) + "\n"


def writeCalendar(path, events, version, keepFrom=None):
	# keepFrom: events that ended before it are not written. A rule without an end never does.
	text = f"BEGIN:VCALENDAR\nMETHOD:PUBLISH\nPRODID:-Enigma2-Plugin / PlanerFS {version}\nVERSION:2.0\n"
	for event in events:
		end = event[3]
		if event[5] and event[5][0]:
			end = event[5][4]
			if end and not isinstance(end, datetime):
				end = datetime.combine(end, time(0))
		if keepFrom is None or end is None or end >= keepFrom:
			text += eventToIcs(event)
	with open(path, "w", encoding="utf-8") as f:  # Opened last: an error above must not leave an empty file.
		f.write(text + "END:VCALENDAR\n")


def easterSunday(year, kind):
	if kind == "Julian":  # the Easter of the Orthodox churches, as a date of today's calendar
		d = (19 * (year % 19) + 15) % 30
		e = (2 * (year % 4) + 4 * (year % 7) - d + 34) % 7
		month, day = divmod(d + e + 114, 31)
		return date(year, month, day + 1) + timedelta(year // 100 - year // 400 - 2)
	a = year % 19
	b, c = divmod(year, 100)
	d, e = divmod(b, 4)
	g = (b - (b + 8) // 25 + 1) // 3
	h = (19 * a + b - d - g + 15) % 30
	i, k = divmod(c, 4)
	ln = (32 + 2 * e + 2 * i - h - k) % 7
	month, day = divmod(h + ln - 7 * ((a + 11 * h + 22 * ln) // 451) + 114, 31)
	return date(year, month, day + 1)


def floatingHolidays(kind, *years):
	# [(name, start)], kind is the setting "kalender_art"
	if kind not in ("Gregorian", "Julian"):
		return []
	names = ((-2, _("Good Friday")), (0, _("Easter Sunday")), (1, _("Easter Monday")), (39, _("Ascension")), (49, _("Pentecost Sunday")),
		(50, _("Whit Monday")), (60, _("Corpus Christi")))
	return [(name, datetime.combine(easterSunday(year, kind) + timedelta(days), time(0))) for year in years for days, name in names]


def monthsLater(year, month, months):
	years, month = divmod(year * 12 + month - 1 + months, 12)
	return years, month + 1


def monthEnd(year, month):
	return date(year, month, monthrange(year, month)[1])


class RuleDates:
	# The days of a repetition rule (RFC 5545), rule: see Rules.parseRule
	def __init__(self, rule, start):
		self.start = start.date()
		self.freq = rule[0]
		self.interval = max(1, int(rule[1] or 1))
		self.months = [int(x) for x in rule[2] or []]
		self.monthdays = [int(x) for x in rule[3] or []]
		self.weekdays = []
		for x in rule[7] or []:
			number, day = match(r"([+-]?\d*)(\w\w)$", x.strip()).groups()
			self.weekdays.append((int(number or 0), WEEKDAYS.index(day)))
		self.yeardays = self.numbers(rule[8])
		self.weeks = self.numbers(rule[9])
		self.weekstart = WEEKDAYS.index(rule[10]) if rule[10] in WEEKDAYS else 0
		self.count = int(rule[11] or 0)
		self.positions = self.numbers(rule[12] if len(rule) > 12 else None)

	def numbers(self, value):
		return [int(x) for x in str(value).split(",")] if value else []

	def isDay(self, day):
		return (not self.months or day.month in self.months) and (not self.weekdays or day.weekday() in [x[1] for x in self.weekdays])

	def weekdaysOf(self, first, last):  # MO = every Monday, 1MO the first and -1MO the last one of the period
		days = []
		for number, weekday in self.weekdays:
			found = [first + timedelta(x) for x in range((weekday - first.weekday()) % 7, (last - first).days + 1, 7)]
			if number:
				found = [found[number - 1 if number > 0 else number]] if abs(number) <= len(found) else []
			days.extend(found)
		return days

	def month(self, year, month):
		last = monthrange(year, month)[1]
		if self.months and month not in self.months:
			return []
		if self.monthdays:
			days = [x if x > 0 else last + 1 + x for x in self.monthdays]
			return [x for x in (date(year, month, x) for x in days if 0 < x <= last) if self.isDay(x)]
		if self.weekdays:
			return self.weekdaysOf(date(year, month, 1), date(year, month, last))
		return [date(year, month, self.start.day)] if self.start.day <= last else []

	def year(self, year):
		first, last = date(year, 1, 1), date(year, 12, 31)
		length = (last - first).days + 1
		if self.yeardays:
			return [x for x in (first + timedelta(x - 1 if x > 0 else length + x) for x in self.yeardays if 0 < abs(x) <= length) if self.isDay(x)]
		if self.weeks:
			weeks = date(year, 12, 28).isocalendar()[1]
			weeks = [x if x > 0 else weeks + 1 + x for x in self.weeks]
			days = [first + timedelta(x) for x in range(-3, length + 3)]
			return [x for x in days if x.isocalendar()[0] == year and x.isocalendar()[1] in weeks and (self.isDay(x) if self.weekdays else x.weekday() == self.start.weekday())]
		if self.months or self.monthdays:
			return [day for month in range(1, 13) for day in self.month(year, month)]
		if self.weekdays:
			return self.weekdaysOf(first, last)
		# February 29 is on the 28th in the other years
		return [date(year, self.start.month, min(self.start.day, monthrange(year, self.start.month)[1]))]

	def period(self, number):  # first day and the matching days
		number *= self.interval
		if self.freq == "YEARLY":
			year = self.start.year + number
			return date(year, 1, 1), self.year(year)
		if self.freq == "MONTHLY":
			year, month = monthsLater(self.start.year, self.start.month, number)
			return date(year, month, 1), self.month(year, month)
		if self.freq == "WEEKLY":
			first = self.start - timedelta((self.start.weekday() - self.weekstart) % 7 - number * 7)
			weekdays = [x[1] for x in self.weekdays] or [self.start.weekday()]
			days = [first + timedelta((x - self.weekstart) % 7) for x in weekdays]
			return first, [x for x in days if not self.months or x.month in self.months]
		day = self.start + timedelta(number)
		return day, [day] if self.isDay(day) and (not self.monthdays or day.day in self.monthdays or day.day - monthrange(day.year, day.month)[1] - 1 in self.monthdays) else []

	def between(self, first, last):
		if self.freq not in ("YEARLY", "MONTHLY", "WEEKLY", "DAILY"):
			return
		number = found = 0
		if not self.count and first > self.start:  # nothing to count, begin at the first day that is needed
			days = (first - self.start).days
			number = max(0, days // ({"YEARLY": 366, "MONTHLY": 31, "WEEKLY": 7, "DAILY": 1}[self.freq] * self.interval) - 1)
		while True:
			begin, days = self.period(number)
			if begin > last:
				return
			days = sorted(set(days))
			if self.positions:
				days = [days[x] for x in sorted({x - 1 if x > 0 else len(days) + x for x in self.positions}) if 0 <= x < len(days)]
			for day in days:
				if day >= self.start:
					found += 1
					if day > last or self.count and found > self.count:
						return
					if day >= first:
						yield day
			number += 1


def eventDates(rule, start, end, month, months=1, excluded=()):
	# The days of an event in the months from month = (year, month) on, all with the time of its start.
	first = date(month[0], month[1], 1)
	last = monthEnd(*monthsLater(month[0], month[1], int(months) - 1))
	if rule and rule[0]:
		until = rule[4]
		days = RuleDates(rule, start).between(first, last)
		if isinstance(until, datetime) and until.time() != time(0):
			days = [x for x in days if datetime.combine(x, start.time()) <= until]
		elif until:
			until = until.date() if isinstance(until, datetime) else until
			days = [x for x in days if x <= until]
	else:
		begin, stop = max(first, start.date()), min(last, end.date())
		days = [begin + timedelta(x) for x in range((stop - begin).days + 1)]
	return [datetime.combine(x, start.time()) for x in days if x not in excluded]


class Rules:
	def parseRule(self, rule):
		# (FREQ, INTERVAL, BYMONTH, BYMONTHDAY, UNTIL, BYMINUTE, BYHOUR, BYDAY, BYYEARDAY, BYWEEKNO, WKST, COUNT, BYSETPOS)
		values = dict(x.split("=", 1) for x in rule.split(";") if "=" in x)
		if "FREQ" not in values:
			return None
		lists = {x: values[x].split(",") for x in ("BYMONTH", "BYMONTHDAY", "BYDAY") if x in values}
		return (values["FREQ"], int(values.get("INTERVAL", 1)), lists.get("BYMONTH"), lists.get("BYMONTHDAY"),
			self.parseDate(values["UNTIL"]) if "UNTIL" in values else None, values.get("BYMINUTE"), values.get("BYHOUR"), lists.get("BYDAY"),
			values.get("BYYEARDAY"), values.get("BYWEEKNO"), values.get("WKST"), values.get("COUNT"), values.get("BYSETPOS"))

	def parseDate(self, text):
		text = text.strip()
		year, month, day = max(1900, int(text[:4])), int(text[4:6]), int(text[6:8])
		if len(text) <= 10:
			return date(year, month, day)
		value = datetime(year, month, day, int(text[9:11]), int(text[11:13]), int(text[13:15] or 0))
		return localTime(value.replace(tzinfo=timezone.utc)) if text[15:16] == "Z" else value

	def parseTrigger(self, value, raw, start, action, text):
		# returns the trigger for writing it back and the reminder, see reminderTime()
		if isinstance(value, timedelta):
			trigger = raw
			number = int(-value.total_seconds() / 60)
			unit = "m"
			if number and number % 1440 == 0:
				unit, number = "d", int(number / 1440)
			elif number and number % 60 == 0:
				unit, number = "h", int(number / 60)
			alert = (start + value, text, unit, number)
		elif isinstance(value, datetime):
			trigger = f";VALUE=DATE-TIME:{raw}"
			alert = (localTime(value), text, None, None)
		else:
			return None, None
		return trigger, alert if action and action.upper() == "DISPLAY" else None

	def fileName(self, path):
		# The name of the own calendars without a path, wherever they are.
		name = basename(path)
		return name if name in (ICSNAME, ICSNAME2) else path.replace(CONFIGPATH, '')

	def parseSingle(self, data):
		# for a file that the icalendar module refuses, every event is read on its own
		calendars = []
		for lines in findall(rb"(?ms)^BEGIN:VEVENT.*?^END:VEVENT", data):
			try:
				calendars.append(Calendar.from_ical(b"BEGIN:VCALENDAR\r\n%s\r\nEND:VCALENDAR\r\n" % lines))
			except (ValueError, KeyError, IndexError):
				writeError("BEGIN:VEVENT", lines.decode("utf-8", "replace")[:200])
		return calendars

	def parseEvent_b(self, datei, schicht=None):
		events = []
		known = set()
		with open(datei, "rb") as d:
			data = d.read()
		try:
			calendars = Calendar.from_ical(data, multiple=True)
		except (ValueError, KeyError, IndexError) as err:
			writeError(datei, err)
			calendars = self.parseSingle(data)
		dname = self.fileName(datei)
		own = dname in (ICSNAME, ICSNAME2)
		for gcal in calendars:
			for Icomp in gcal.walk("VEVENT"):
				try:
					event = self.parseComponent(Icomp, len(events), dname, own, schicht)
				except (ValueError, KeyError, TypeError) as err:
					writeError(datei, f"{Icomp.get('summary')}: {err}")
					continue
				key = repr(event[:8] + event[9:])  # without the running number
				if key not in known:
					known.add(key)
					events.append(event)
		return events

	def parseComponent(self, Icomp, index, dname, own, schicht):
		def readTime(name):
			value = Icomp.decoded(name, None)
			if isinstance(value, datetime):
				# The own files say Europe/Berlin for the local time of the receiver.
				if own and Icomp[name].params.get("TZID") == "Europe/Berlin":
					return value.replace(tzinfo=None)
				return localTime(value)
			return value

		def readText(component, *names):
			for name in names:
				value = component.get(name)
				if isinstance(value, list):
					value = value[0]
				if value:
					return str(value)
			return None

		# Older versions wrote the translated text in place of DESCRIPTION.
		descriptionNames = ("DESCRIPTION", "Description-text", _("Description-text"))
		timed = 'time'
		title = readText(Icomp, "SUMMARY") or ""
		start = readTime("DTSTART")
		end = readTime("DTEND")
		if start is None:
			raise ValueError("DTSTART is missing")
		if not isinstance(start, datetime):
			timed = 'ganztag'
			start = datetime.combine(start, time(0))
		if end is None:
			duration = Icomp.decoded("DURATION", None)
			end = start
			if duration:
				end = start + duration - (timedelta(1) if timed == 'ganztag' else timedelta(0))
		elif not isinstance(end, datetime):
			end = datetime.combine(end, time(0)) - timedelta(1)  # DTEND is the day after the last one.
		if end < start:
			end = start
		exdate = []
		# Read calendar properties, not their Python object representation.
		for propertyName, propertyValue in Icomp.property_items(recursive=False):
			if propertyName == "EXDATE":
				for dateValue in propertyValue.dts:
					# the days are compared, not the time
					excludedDate = self.parseDate(dateValue.to_ical().decode("utf-8"))
					exdate.append(excludedDate.date() if isinstance(excludedDate, datetime) else excludedDate)
		action = None
		trigger = None
		alert = None
		for alarm in Icomp.walk("VALARM"):
			action = readText(alarm, "ACTION")
			value = alarm.get("TRIGGER")
			if value is not None:
				trigger, alert = self.parseTrigger(value.dt, value.to_ical().decode("utf-8"), start, action, readText(alarm, *descriptionNames) or title)
		rule = Icomp.get("RRULE")
		if rule:
			rule = self.parseRule(rule.to_ical().decode("utf-8"))
		description = readText(Icomp, *descriptionNames) or title
		description = sub(r"(?i)</?span[^>]*>", "", sub(r"(?i)<br\s*/?>", "\n", description))
		categories = Icomp.get("CATEGORIES")
		if isinstance(categories, list):
			categories = ",".join(x.to_ical().decode() for x in categories)
		elif categories:
			categories = categories.to_ical().decode()
		noStartscreen = 1 if readText(Icomp, "ACTION") == "no_startscreen" else None
		isShift = 1 if schicht and title.strip() in schicht else 0
		return (title, categories or None, start, end, action, rule or None, description, 0, index, dname, readText(Icomp, "COMMENT"), trigger, timed,
			readText(Icomp, "LOCATION") or "", isShift, alert, noStartscreen, exdate)


def shiftDays(shifts, first, days):
	# [(day, name, color, date, own event or None)] for each of the days, a day without a shift has no name.
	# shifts: (summary, start, end, rule, description, own event, excluded days)
	settings = Settings()
	withDescription = settings.shifts()[2]
	colors = settings.shiftColors()
	noText = colors.get(_("without text"), SHIFTCOLOR)
	last = first + timedelta(days - 1)
	months = (last.year - first.year) * 12 + last.month - first.month + 1
	found = {}
	for repeated in (False, True):  # a single day goes before a rule
		for title, start, end, rule, description, event, excluded in sorted(shifts, key=lambda x: x[1], reverse=True):
			if bool(rule) != repeated:
				continue
			title = title.strip()
			color = colors.get(title, noText)
			if description and description.strip() and description.strip() != title:
				if withDescription:
					color = colors.get(_("If description"), SHIFTCOLOR)
				title = f"{title} ({description})"
			for day in eventDates(rule, start, end, (first.year, first.month), months, excluded):
				if first <= day.date() <= last:
					found.setdefault(day.date(), (day.day, title, color, day, event))
	days = [first + timedelta(x) for x in range(days)]
	return [found.get(x) or (x.day, "", noText, datetime.combine(x, time(0)), None) for x in days]


def dayName(day):
	return (_("Monday"), _("Tuesday"), _("Wednesday"), _("Thursday"), _("Friday"), _("Saturday"), _("Sunday"))[day.weekday()]


def shortDays():
	return (_("Mon"), _("Tue"), _("Wed"), _("Thu"), _("Fri"), _("Sat"), _("Sun"))


def monthName(month):
	return (_("January"), _("February"), _("March"), _("April"), _("May"), _("June"), _("July"), _("August"), _("September"), _("October"), _("November"), _("December"))[month - 1]


def categoryIndex(names, *texts):
	# the number of the first category that is in one of the texts, the first text goes first
	unused = {"", "none", "keine", _("None").lower()}
	for text in texts:
		text = str(text or "").lower()
		for index, name in enumerate(names):
			if name.lower() not in unused and name.lower() in text:
				return index
	return None


def isHoliday(category):
	return bool(category) and any(x in category.lower() for x in ("holiday", _("Holiday").lower()))
