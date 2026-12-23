# PYTHON IMPORTS
from collections import namedtuple
from datetime import datetime, date

# PLUGIN IMPORTS
from . import ICSNAME, ICSNAME2, _  # for localized messages
from .routines import Rules, categoryIndex, eventDates, floatingHolidays, isHoliday, monthsLater, reminderTime
from .settings import Settings

Entry = namedtuple("Entry", "event age holiday category")


class TerminList:
	# The coming events for the start screen and the LCD, the reminders and the shifts.
	# An event is ((year, month, day), title, category, start, 1 = today, description, (hour, minute, text), trigger, age, date, action, 1 = not on the start screen, end)
	# A reminder is (date, title, category, date, sound, "no_activ", volume, url, (hour, minute), trigger, time, duration, age)
	def __init__(self):
		self.settings = Settings()
		self.today = date.today()
		self.month = (self.today.year, self.today.month)
		self.months = self.settings.number("vorschaum") + 1

	def getlists(self, path, reminders=True):
		self.events = []
		self.reminders = []
		self.shifts = []
		if path == "kalender":
			self.readHolidays()
		else:
			self.readFile(path, reminders)
		return self.events, self.reminders, self.shifts

	def readHolidays(self):
		lastYear = monthsLater(self.month[0], self.month[1], self.months - 1)[0]
		for name, day in floatingHolidays(self.settings["kalender_art"], *range(self.month[0], lastYear + 1)):
			if day.date() >= self.today:
				self.events.append(((day.year, day.month, day.day), name, _("Holiday"), day, int(day.date() == self.today), name, (0, 0, ""), None, 0, day, None, None, None))

	def readFile(self, path, reminders):
		settings = self.settings
		names = list(settings.shiftColors())
		shiftsOnStart = settings.shifts()[1]
		categories = settings.categories()
		reminders = reminders and (settings.number("erinn_ext") or path.endswith((ICSNAME, ICSNAME2)))
		now = datetime.now()
		duration = settings.number("m_dauer")
		volume = (settings.number("m_vol_min"), settings.number("m_vol_max"))
		for x in Rules().parseEvent_b(path, names):
			title, category, start, end, action, rule, description = x[:7]
			comment, trigger, alert, excluded = x[10], x[11], x[15], x[17]
			if not rule and end.date() < self.today:
				continue
			if (category or "").lower() == "timer":
				if reminders and comment != "no_activ":
					timerVolume = volume
					url = None
					if action in ("radio", "AUDIO"):  # volume, highest volume, url
						values = (description or "").split(",", 2)
						if len(values) > 1 and values[0].strip().isdigit() and values[1].strip().isdigit():
							timerVolume = (int(values[0]), int(values[1]))
						url = values[2] if action == "radio" and len(values) > 2 else None
					for day in eventDates(rule, start, start, self.month, self.months, excluded):
						day = reminderTime(day, alert) if alert else day
						if day > now:
							self.addReminder(day, x, action, timerVolume, url, duration, 0)
				continue
			if x[14]:
				self.shifts.append((title, start, end, rule, description, None, excluded))
				if not shiftsOnStart:
					continue
			index = categoryIndex(categories, category, description)
			for day in eventDates(rule, start, end, self.month, self.months, excluded):
				if day.date() < self.today:
					continue
				age = day.year - start.year if index is not None else 0
				clock = (start.hour, start.minute, "")
				until = None
				if not rule and end.date() > start.date():  # several days
					if end.date() == self.today:
						clock = (end.hour, end.minute, "- ")
					elif start.date() != self.today:
						until = end
				self.events.append(((day.year, day.month, day.day), title, category, start, int(day.date() == self.today), description, clock, trigger, age, day.replace(hour=clock[0], minute=clock[1]), action, x[16], until))
				if reminders and (alert or action == "DISPLAY"):
					remind = reminderTime(day, alert) if alert else day
					if 0 < (remind - now).total_seconds() <= 86400:
						self.addReminder(remind, x, settings["m_sound"], volume, settings["m_radio_url"] or None, duration, age)

	def addReminder(self, day, event, sound, volume, url, duration, age):
		reminder = ((day.year, day.month, day.day), event[0], event[1], day, sound, event[10], volume, url, (day.hour, day.minute), event[11], day.timestamp(), duration, age)
		if reminder not in self.reminders:  # A fixed date is the same for every repetition.
			self.reminders.append(reminder)


def overview(events, settings, repeats, limit=20):
	# ([entries of today], [anniversaries of today], [coming entries]), repeats: all, No or if_time (only events without a time are shown once)
	categories = settings.categories()
	ages = settings.ages()
	withHolidays = settings["holidays_in_startscreen"] == "Yes"
	known = set()
	today, anniversaries, coming = [], [], []
	for x in sorted(events, key=lambda x: x[9]):
		holiday = isHoliday(x[2])
		if x[11] or x[9].date() < date.today() or (holiday and not withHolidays):
			continue
		if x[12]:
			key = (x[1], x[3], x[12])
		elif repeats == "No" or (repeats == "if_time" and x[6][:2] == (0, 0)):
			key = (x[1], x[6])
		else:
			key = None
		if key in known:
			continue
		if key:
			known.add(key)
		index = categoryIndex(categories, x[2], x[5])
		age = x[8] if index is not None and ages[index] == "1" and not holiday else 0
		entry = Entry(x, age, holiday, categories[index] if index is not None else "")
		if not x[4]:
			coming.append(entry)
		elif age > 0:
			anniversaries.append(entry)
		else:
			today.append(entry)
		if len(today) + len(anniversaries) + len(coming) >= limit:
			break
	return today, anniversaries, coming
