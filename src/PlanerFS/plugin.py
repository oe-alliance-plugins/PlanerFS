######################################
# PlanerFS (started 24.10.2010)      #
#                                    #
#   Enigma2 Plugin                   #
#                                    #
#  Author: shadowrider (fs-plugins)  #
#  Py3-Version: Mr.Servo (openA.TV)  #
######################################

# PYTHON IMPORTS
from datetime import date, datetime, timedelta
from filecmp import cmp
from os import makedirs, replace
from os.path import exists, join
from shutil import copyfile
from time import strftime, time

# ENIGMA IMPORTS
from enigma import eTimer
from Components.config import config
from Plugins.Plugin import PluginDescriptor
from Screens import Standby
from Screens.MessageBox import MessageBox
from Tools.Notifications import AddNotification, AddNotificationWithCallback

# PLUGIN IMPORTS
# Only what the reminders need: this file is loaded at every start of the receiver, the screens when they are opened.
from . import CONFIGFILE, CONFIGPATH, ERRORLOG, ICSFILE, PLUGINPATH, VCFFILE, _, __version__  # for localized messages
from .routines import calendarFiles, isSchoolHolidays, shiftDays, writeError
from .settings import SECTION, Settings, readConfig, saveSettings
from .termin import TerminList
from .timer import Timer_dats

try:
	from Plugins.Extensions.LCD4linux.module import L4Lelement
	MyElements = L4Lelement()
except Exception:
	MyElements = None

plfs_list = []  # the coming events, see termin.TerminList
TIMEISSET = 1383701983  # An earlier time: the receiver has not got its time yet.


def restoreFile(path, unused):
	# The files belonged to the package up to version 1.0. The update removes them, opkg only leaves a copy of the changed ones.
	backup = f"{path}-opkg.backup"
	if exists(backup) and (not exists(path) or unused(path)):
		replace(backup, path)


def prepareFiles():
	makedirs(CONFIGPATH, exist_ok=True)
	restoreFile(CONFIGFILE, lambda path: not set(readConfig().options(SECTION)) - {"version"})
	for name, path in (("sample.ics", ICSFILE), ("sample.vcf", VCFFILE)):
		sample = join(PLUGINPATH, name)
		restoreFile(path, lambda path, sample=sample: cmp(path, sample, shallow=False))
		if not exists(path):
			copyfile(sample, path)
	if Settings()["version"] != __version__:
		saveSettings({"version": __version__})
	with open(ERRORLOG, "w", encoding="utf-8") as f:
		f.write(f"VERSION: {__version__}\n")


def sendShifts(url, shifts):
	from requests import RequestException, get
	days = shiftDays(shifts, date.today() - timedelta(1), 20)
	text = "".join(f"{x[3].strftime('%d.%m.%Y')},{(x[1] or 'frei').replace(' ', '%20')};" for x in days)
	try:
		get(url + text, timeout=15)
		error = None
	except RequestException as err:
		error = str(err)
	if error:
		writeError("schicht_send_url", error)
	with open("/tmp/schicht", "w", encoding="utf-8") as f:
		f.write(strftime("%d.%m.%y %H:%M:%S") + " send schichtdaten\n")
	return int(not error), int(bool(error))


class Termin_Timer:
	# reads the events regularly, for the start screen, the reminders and the LCD
	def __init__(self):
		self.session = None
		self.reminders = Timer_dats()
		self.updateTimer = eTimer()
		self.updateTimer.callback.append(self.aktual)
		self.waitTimer = eTimer()
		self.waitTimer.callback.append(self.start)
		self.clockTimer = eTimer()
		self.clockTimer.callback.append(self.showAtTime)
		self.lcdTimer = eTimer()
		self.lcdTimer.callback.append(self.showLCD)
		self.shown = False

	def start(self, session=None):
		self.session = session or self.session
		if time() < TIMEISSET:
			self.waitTimer.startLongTimer(2)
			return
		self.aktual()
		config.misc.standbyCounter.addNotifier(self.standbyStarted, initial_call=False)

	def aktual(self, sync=True):
		# sync: load the online calendars before
		if sync and Settings()["autosync"] == "Yes":
			from .PFSimport import inBackground, updateOnline
			inBackground(self.loaded, updateOnline)
		else:
			self.read()

	def loaded(self, loaded, errors):
		if errors and not Standby.inStandby:
			AddNotification(MessageBox, "PlanerFS\n" + _("Error: at least one external file could not be loaded!"), type=MessageBox.TYPE_ERROR, timeout=30)
		self.read(loaded or not errors)

	def read(self, online=True):
		global plfs_list
		settings = Settings()
		events, reminders, shifts = readLists(settings)
		plfs_list = events
		self.reminders.startTimer(self.session, reminders if settings["timer_on"] == "On" else [])
		url = settings["schicht_send_url"]
		if online and shifts and "://" in url:
			from .PFSimport import inBackground
			inBackground(lambda loaded, errors: None, sendShifts, url, shifts)
		if MyElements:
			if shifts:
				from .PFSpaint import paintShifts
				paintShifts(MyElements, shifts)
			self.showLCD()
		self.startTimers(settings)
		if not self.shown:
			self.shown = True
			if "systemstart" in settings["startanzeige2"]:
				self.showStart()

	def startTimers(self, settings):
		# The lists hold the next 24 hours, so they are always read again at midnight.
		now = datetime.now()
		midnight = datetime.combine(now.date() + timedelta(1), datetime.min.time())
		seconds = int((midnight - now).total_seconds()) + 2
		interval = settings.number("akt_intv") * 60
		self.updateTimer.startLongTimer(min(seconds, interval) if interval else seconds)
		self.clockTimer.stop()
		if "time" in settings["startanzeige2"]:
			try:
				hour, minute = (int(x) for x in settings["starttime"].split(":"))
				start = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
			except ValueError:
				return
			if start > now:  # The time of tomorrow is set at midnight.
				self.clockTimer.startLongTimer(int((start - now).total_seconds()) + 1)

	def standbyStarted(self, configElement):
		if "standby" in Settings()["startanzeige2"] and Standby.inStandby:
			Standby.inStandby.onClose.append(self.showStart)

	def showAtTime(self):
		if not Standby.inStandby:
			self.showStart()
		elif Settings()["timestartstandby"] == "Yes" and "standby" not in Settings()["startanzeige2"]:
			Standby.inStandby.onClose.append(self.showStart)

	def showStart(self):
		if plfs_list:
			from .PFSanzeige import startscreen8
			AddNotificationWithCallback(openCalendar, startscreen8, plfs_list, __version__)

	def showLCD(self):
		settings = Settings()
		if settings["l4l_on"] == "Yes":
			height = MyElements.getResolution(settings.number("l4l_lcd"))[1]
			if height > 0:
				from .PFSl4l import PFS_l4l
				PFS_l4l(MyElements, plfs_list, height)
			else:  # LCD4Linux is not ready
				self.lcdTimer.startLongTimer(10)


def readLists(settings):
	files = [x for x in calendarFiles(settings["dat_dir"], settings["cals_dir"], settings["sec_file"]) if settings.number("l_ferien") or not isSchoolHolidays(x)]
	if settings["kalender_art"] != "Off":
		files.insert(0, "kalender")
	lists = ([], [], [])
	for path in files:
		for x, new in zip(lists, TerminList().getlists(path, settings["timer_on"] == "On")):
			x.extend(new)
	lists[0].sort(key=lambda x: x[9])
	return lists


prepareFiles()
t_timer = Termin_Timer()


def uebersicht(session, **kwargs):
	from .PFSanzeige import startscreen8
	session.openWithCallback(openCalendar, startscreen8, readLists(Settings())[0], __version__)


def main(session, **kwargs):
	from .PlanerFS import PlanerFS7
	session.openWithCallback(openCalendar, PlanerFS7)


def openCalendar(session=None, *args):
	# after the start screen, and after new settings
	if session and args:
		main(session)


def adress(session, **kwargs):
	from .PFSCards import PFS_show_card_List7
	session.open(PFS_show_card_List7)


def adress_menu(menuid, **kwargs):
	if menuid == "mainmenu":
		return [(_("PlanerFS address book"), adress, "PlanerFS address book", 58)]
	return []


def calen_menu(menuid, **kwargs):
	if menuid == "mainmenu":
		return [("PlanerFS", main, "PlanerFS", 57)]
	return []


def pfs_wecker(session, **kwargs):
	from .PFSwe import PFS_show_we
	session.open(PFS_show_we)


def wakeupTime(**kwargs):
	# the next timer of the own calendar, for the start from deep standby
	if Settings()["timer_on"] == "On" and exists(ICSFILE):
		times = [x[10] for x in TerminList().getlists(ICSFILE)[1] if x[10] > time()]
		if times:
			return int(min(times))
	return -1


def autostart(session=None, **kwargs):
	if session:
		t_timer.start(session)


def Plugins(**kwargs):
	settings = Settings()

	def places(menu):
		return [PluginDescriptor.WHERE_PLUGINMENU] + ([PluginDescriptor.WHERE_EXTENSIONSMENU] if menu in (2, 4) else [])

	cal_menu = settings.number("cal_menu")
	adr_menu = settings.number("adr_menu")
	plugins = [
		PluginDescriptor(where=[PluginDescriptor.WHERE_SESSIONSTART], fnc=autostart, wakeupfnc=wakeupTime),
		PluginDescriptor(name="PlanerFS", where=places(cal_menu), icon="PlanerFS.png", description=_("Schedule appointments, view events"), fnc=main),
		PluginDescriptor(name=_("PlanerFS alarm clock"), description=_("Alarm timer"), where=[PluginDescriptor.WHERE_PLUGINMENU, PluginDescriptor.WHERE_EXTENSIONSMENU], icon="PlanerFS.png", fnc=pfs_wecker),
	]
	if settings["startscreen_plus"] == "True":
		plugins.append(PluginDescriptor(name=_("PlanerFS overview"), where=places(cal_menu), icon="PlanerFS.png", description=_("Show start screen with overview"), fnc=uebersicht))
	if cal_menu in (3, 4):
		plugins.append(PluginDescriptor(name="PlanerFS", where=PluginDescriptor.WHERE_MENU, fnc=calen_menu))
	if settings.number("adr_on"):
		plugins.append(PluginDescriptor(name=_("PlanerFS address book"), description=_("Search, find and manage addresses and phone numbers"), where=places(adr_menu), icon="PlanerFS_adr.png", fnc=adress))
		if adr_menu in (3, 4):
			plugins.append(PluginDescriptor(name=_("PlanerFS address book"), where=PluginDescriptor.WHERE_MENU, fnc=adress_menu))
	return plugins
