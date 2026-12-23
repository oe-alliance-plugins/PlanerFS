# The interface for other plugins, see readme_export.txt

# PYTHON IMPORTS
from datetime import date, datetime
from os.path import basename, isfile

# PLUGIN IMPORTS
from . import _  # for localized messages
from .routines import Rules, calendarFiles, eventDates, floatingHolidays, isOnlineFile, isSchoolHolidays, monthsLater, reminderTime
from .settings import Settings

HOLIDAYS = "Feiertage"  # other plugins know this name


class hm_exp:
	def __init__(self):
		self.settings = Settings()

	def get_calfiles(self):
		settings = self.settings
		files = [(HOLIDAYS, HOLIDAYS)] if settings["kalender_art"] != "Off" else []
		for path in calendarFiles(settings["dat_dir"], settings["cals_dir"]):
			name = basename(path).replace(".ics", "")
			if settings.number("l_ferien") or not isSchoolHolidays(path):
				files.append((name[1:] if isOnlineFile(path, settings["cals_dir"]) else name, path))
		return files

	def get_caldates(self, vorsch=1, term_datei1=None):
		today = date.today()
		now = datetime.now()
		month = (today.year, today.month)
		months = int(vorsch) + 1
		names = list(self.settings.shiftColors())
		dates = []
		timers = []
		for path in [term_datei1] if term_datei1 else [x[1] for x in self.get_calfiles()]:
			if path == HOLIDAYS:
				lastYear = monthsLater(today.year, today.month, months - 1)[0]
				for name, day in floatingHolidays(self.settings["kalender_art"], *range(today.year, lastYear + 1)):
					if day.date() >= today:
						dates.append(((day.year, day.month, day.day), name, day, _("Holiday"), day))
				continue
			for x in Rules().parseEvent_b(path, names) if isfile(path) else []:
				title, category, start, end, action, rule, description = x[:7]
				if x[14]:  # a shift
					continue
				isTimer = (category or "").lower() == "timer"
				if isTimer and x[10] == "no_activ":
					continue
				for day in eventDates(rule, start, start if isTimer else end, month, months, x[17]):
					if day.date() < today:
						continue
					if not isTimer:
						dates.append(((day.year, day.month, day.day), title, start, end, description, day))
					if isTimer or x[15] or action == "DISPLAY":
						remind = reminderTime(day, x[15]) if x[15] else day
						if remind > now or not isTimer:
							timers.append((title, category if isTimer else "DISPLAY", remind, (remind.hour, remind.minute), start, end))
		return dates, timers
