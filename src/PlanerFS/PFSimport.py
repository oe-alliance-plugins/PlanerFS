# PYTHON IMPORTS
from datetime import date, datetime, time, timedelta
from os.path import exists, isfile, join
from requests import RequestException, get
from twisted.internet.threads import deferToThread

# PLUGIN IMPORTS
from . import ICSFILE, ONLINETEXT, _, __version__  # for localized messages
from .routines import Rules, onlineDir, writeCalendar, writeError
from .routines_vc import readCards, writeCards
from .settings import Settings

HOLIDAYS_URL = "https://www.schulferien.eu/downloads/ical4.php?land=%s&type=1&year=%s"
ONLINE_HEAD = "# Online calendars\n# name = url = number of the calendar (1 or 2)\n# a # in front of the name: not active\n"


def importEvents(path):
	# adds the events of an ics file that are not over to the own calendar
	settings = Settings()
	today = date.today()
	new = [x for x in Rules().parseEvent_b(path) if x[5] or x[3].date() >= today]
	if new:
		own = Rules().parseEvent_b(ICSFILE) if isfile(ICSFILE) else []
		keepFrom = None
		if settings["altloesch_on"] == "Yes":
			keepFrom = datetime.combine(today, time(0)) - timedelta(settings.number("altloesch"))
		writeCalendar(ICSFILE, own + new, __version__, keepFrom)
	return bool(new)


def importCards(path):
	new = readCards(path)
	if new:
		writeCards(readCards() + new)
	return bool(new)


def onlineFile(settings):
	path = join(settings["dat_dir"], "PlanerFS_online.txt")
	return path if exists(path) else ONLINETEXT


def readOnline(path):
	# [[name, url, active, calendar]]
	entries = []
	if exists(path):
		with open(path, encoding="utf-8", errors="replace") as f:
			for line in f:
				active = not line.strip().startswith("#")
				name, _separator, url = (x.strip() for x in line.strip().lstrip("#").partition("="))
				calendar = 1
				start, _separator, number = url.rpartition("=")
				if number.strip() in ("1", "2") and (start.endswith(" ") or "?" not in start):  # The url may end with "=1" too.
					url, calendar = start.strip(), int(number)
				if name and "://" in url:
					entries.append([name, url, active, calendar])
	return entries


def writeOnline(path, entries):
	text = "".join(f"{'' if active else '#'}{name} = {url} = {calendar}\n" for name, url, active, calendar in entries)
	with open(path, "w", encoding="utf-8") as f:
		f.write(ONLINE_HEAD + text)


def schoolHolidays(settings, nextYear):
	country = settings.number("ferien")
	year = date.today().year
	years = [("ferien", year), ("ferien2", year + 1)][:2 if nextYear else 1]
	return [[name, HOLIDAYS_URL % (country, x), True, 1] for name, x in years] if country else []


def download(entries):
	# saves the calendars, returns (number of the loaded ones, number of errors)
	folder = onlineDir(Settings()["cals_dir"])
	loaded = errors = 0
	for name, url, active, calendar in entries:
		if not active:
			continue
		error = None
		try:
			answer = get(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "text/calendar,*/*;q=0.8"}, timeout=15)
			if answer.status_code != 200:
				error = f"HTTP {answer.status_code}"
			elif b"BEGIN:VCALENDAR" not in answer.content:
				error = _("no calendar")
		except RequestException as err:
			error = str(err)
		if error:
			writeError(f"{name}: {url}", error)
			errors += 1
			continue
		loaded += 1
		path = join(folder, f"{calendar}{name.replace('/', '_')}.ics")
		old = None
		if exists(path):
			with open(path, "rb") as f:
				old = f.read()
		if old != answer.content:  # The files are in the flash memory.
			with open(path, "wb") as f:
				f.write(answer.content)
	return loaded, errors


def updateOnline():
	settings = Settings()
	return download(readOnline(onlineFile(settings)) + schoolHolidays(settings, True))


def inBackground(callback, job, *args):
	# runs job in a thread, then callback(loaded, errors) in the main one
	def failed(failure):
		writeError(job.__name__, failure.getErrorMessage())
		return 0, 1

	deferToThread(job, *args).addErrback(failed).addCallback(lambda result: callback(*result))
