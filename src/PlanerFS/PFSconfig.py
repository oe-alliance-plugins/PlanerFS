# PYTHON IMPORTS
from datetime import date, datetime, timedelta
from os.path import isdir, join
from time import time

# ENIGMA IMPORTS
from Components.ActionMap import ActionMap
from Components.config import ConfigClock, ConfigDirectory, ConfigInteger, ConfigSelection, ConfigSequence, ConfigText, NoSave, getConfigListEntry
from Components.ConfigList import ConfigListScreen
from Components.Label import Label
from Screens.ChoiceBox import ChoiceBox
from Screens.LocationBox import LocationBox
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard

# PLUGIN IMPORTS
from . import CONFIGPATH, ICSNAME, _, loadSkin  # for localized messages
from .routines import calendarFiles, removeOnline
from .settings import DEFAULTS, Settings, saveSettings

try:
	from Plugins.Extensions.LCD4linux.module import L4Lelement  # noqa: F401
	hasL4L = True
except Exception:
	hasL4L = False

COUNTRIES = ("Bayern", "Baden-Wuerttemberg", "Niedersachsen", "Berlin", "Brandenburg", "Bremen", "Hamburg", "Hessen", "Mecklenburg-Vorpommern", "Nordrhein-Westfalen",
	"Rheinland-Pfalz", "Saarland", "Sachsen", "Sachsen-Anhalt", "Schleswig-Holstein", "Thueringen")  # the numbers 1-16 of schulferien.eu


class PlanerFSConfiguration(Screen, ConfigListScreen):
	# closes with True if something was changed
	def __init__(self, session):
		self.skin = loadSkin("PFSconf")
		self.settings = settings = Settings()
		self.country = settings.number("ferien")
		yesNo = [("Yes", _("Yes")), ("No", _("No"))]
		onOff = [("On", _("On")), ("Off", _("Off"))]
		numberYesNo = [("1", _("Yes")), ("0", _("No"))]
		menus = [("1", _("not extra")), ("2", _("Extensionsmenu")), ("3", _("Main Menu")), ("4", _("Extensionsmenu") + " + " + _("Main Menu"))]
		files = [("none", _("none"))] + [(x, x.replace(CONFIGPATH, "")) for x in calendarFiles(settings["dat_dir"], settings["cals_dir"]) if not x.endswith("/" + ICSNAME)]
		if settings["sec_file"] not in [x[0] for x in files]:
			files.append((settings["sec_file"], settings["sec_file"]))
		repeats = [("all", _("all")), ("No", _("No")), ("if_time", _("only with a time"))]
		self.repeats = settings["doubles_in_startscreen"] or ("all" if settings.number("doubles") else "No")

		def choice(key, choices, value=None):
			value = value or settings[key]
			keys = [x[0] for x in choices]
			return NoSave(ConfigSelection(choices=choices, default=value if value in keys else DEFAULTS[key] if DEFAULTS[key] in keys else keys[0]))

		def number(key, lowest, highest):
			return NoSave(ConfigInteger(default=min(max(settings.number(key), lowest), highest), limits=(lowest, highest)))

		self.elements = {
			"startanzeige2": choice("startanzeige2", [("systemstart", _("at Wakeup from Deep-Standby")), ("systemstart and time", _("at Wakeup from Deep-Standby and time")), ("time", _("at time")),
				("standby", _("at Wakeup from Standby(Idle)")), ("standby and time", _("at Wakeup from Standby(Idle) and time")), ("systemstart and standby", _("at Wakeup from Deep-Standby and Standby(Idle)")), ("Off", _("Off"))]),
			"dat_dir": NoSave(ConfigDirectory(default=settings["dat_dir"])),
			"timestartstandby": choice("timestartstandby", yesNo),
			"vorschaum": number("vorschaum", 0, 12),
			"holidays_in_startscreen": choice("holidays_in_startscreen", yesNo),
			"doubles_in_startscreen": choice("doubles_in_startscreen", repeats, self.repeats),
			"sec_file": choice("sec_file", files),
			"start_display_autohide": number("start_display_autohide", 0, 999),
			"start_back": choice("start_back", [("no_l", _("no lines")), ("lines", _("Lines"))]),
			"akt_intv": number("akt_intv", 0, 1440),
			"altloesch_on": choice("altloesch_on", yesNo),
			"altloesch": number("altloesch", 0, 9999),
			"timer_on": choice("timer_on", onOff),
			"m_dauer": number("m_dauer", 0, 999),
			"m_sound": choice("m_sound", [("None", _("None")), ("AUDIO", _("Audio-file")), ("radio", _("radio"))]),
			"m_vol_min": number("m_vol_min", 0, 100),
			"m_vol_max": number("m_vol_max", 1, 100),
			"m_radio_url": NoSave(ConfigText(default=settings["m_radio_url"], fixed_size=False)),
			"kalender_art": choice("kalender_art", [("Julian", _("Julian")), ("Gregorian", _("Gregorian")), ("Off", _("Off"))]),
			"autosync": choice("autosync", yesNo),
			"extern_color": choice("extern_color", onOff),
			"erinn_ext": choice("erinn_ext", numberYesNo),
			"doubles": choice("doubles", numberYesNo),
			"l_ferien": choice("l_ferien", numberYesNo),
			"l4l_on": choice("l4l_on", yesNo),
			"l4l_lcd": number("l4l_lcd", 1, 5),
			"l4l_screen": number("l4l_screen", 1, 100),
			"l4l_font": number("l4l_font", 10, 999),
			"l4lm_font": number("l4lm_font", 10, 999),
			"l4l_ges_file": choice("l4l_ges_file", yesNo, {"On": "Yes", "Off": "No"}.get(settings["l4l_ges_file"])),
			"l4l_ges_file_len": number("l4l_ges_file_len", 10, 999),
			"cal_menu": choice("cal_menu", menus),
			"adr_on": choice("adr_on", numberYesNo),
			"adr_menu": choice("adr_menu", menus),
			"startscreen_plus": choice("startscreen_plus", [("True", _("Yes")), ("False", _("No"))]),
			"bgr_skin": choice("bgr_skin", [("1", _("No")), ("0", _("Yes"))]),
		}
		shifts = settings.shifts()
		self.shifts = NoSave(ConfigSelection(choices=[("0", _("No")), ("1", _("In Calendar") + " 1"), ("2", _("In Calendar") + " 2")], default=str(shifts[0])))
		self.shiftsOnStart = NoSave(ConfigSelection(choices=numberYesNo, default=str(shifts[1])))
		self.shiftDescription = NoSave(ConfigSelection(choices=numberYesNo, default=str(shifts[2])))
		self.shiftName = NoSave(ConfigText(default=shifts[3], fixed_size=False))
		try:
			start = datetime.strptime(settings["starttime"], "%H:%M")
			start = datetime.now().replace(hour=start.hour, minute=start.minute).timestamp()
		except ValueError:
			start = time()
		self.startTime = NoSave(ConfigClock(default=start))
		text, _separator, day = settings["countdown"].rpartition(",")
		try:
			day = datetime.strptime(day.strip(), "%d.%m.%Y").date()
		except ValueError:
			day = date.today()
		self.countdownText = NoSave(ConfigText(default=text, fixed_size=False))
		self.countdownDate = NoSave(ConfigSequence(seperator=".", limits=[(1, 31), (1, 12), (1900, 2999)], default=[day.day, day.month, day.year]))
		self.before = self.readValues()
		Screen.__init__(self, session)
		self.skinName = "PFSconf"
		ConfigListScreen.__init__(self, [], session=session, on_change=self.showList)
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("Save"))
		self["key_yellow"] = Label(_("School holidays"))
		self["key_blue"] = Label(_("Defaults"))
		self["help"] = Label(_("Press 'help' for explanation and 'ok' for virtual keyboard"))
		self["actions"] = ActionMap(["SetupActions", "ColorActions", "HelpActions"], {
			"cancel": self.keyCancel,
			"ok": self.editText,
			"blue": self.setDefaults,
			"green": self.keySave,
			"red": self.keyCancel,
			"yellow": self.selectCountry,
			"displayHelp": self.showHelp,
		}, -2)
		self.setTitle("PlanerFS: " + _("Settings-Menu"))
		self.showList()

	def readValues(self):
		values = {key: str(element.value) for key, element in self.elements.items()}
		if values["doubles_in_startscreen"] == self.repeats and not self.settings["doubles_in_startscreen"]:
			values["doubles_in_startscreen"] = ""  # It follows the setting of the LCD until it is changed.
		values["schicht_art"] = ",".join((self.shifts.value, self.shiftsOnStart.value, self.shiftDescription.value, self.shiftName.value))
		values["starttime"] = f"{self.startTime.value[0]}:{self.startTime.value[1]:02d}" if "time" in self.elements["startanzeige2"].value else self.settings["starttime"]
		text = self.countdownText.value.strip()
		day, month, year = self.countdownDate.value
		values["countdown"] = f"{text},{day:02d}.{month:02d}.{year:04d}" if text else ""
		values["ferien"] = str(self.country)
		return values

	def setDefaults(self):
		for key, element in self.elements.items():
			value = {"akt_intv": "60", "adr_menu": "2", "vorschaum": "1", "doubles_in_startscreen": "No"}.get(key, DEFAULTS[key])
			element.value = int(value) if isinstance(element, ConfigInteger) else value
		self.countdownText.value = ""
		self.country = 0
		self.shifts.value = "0"
		self.shiftsOnStart.value = "0"
		self.showList()

	def showList(self):
		value = {key: element.value for key, element in self.elements.items()}
		lines = []

		def add(text, key):
			lines.append(getConfigListEntry(text, self.elements[key] if isinstance(key, str) else key))

		def heading(text):
			lines.extend((getConfigListEntry(""), getConfigListEntry(text)))

		add(_("Start settings"), "startanzeige2")
		add(_("Another directory for data files") + " (ics)", "dat_dir")
		if "time" in value["startanzeige2"]:
			add(_("Start-Time"), self.startTime)
			if value["startanzeige2"] != "standby and time":
				add(_("In standby: display after wakeup"), "timestartstandby")
		if value["startanzeige2"] != "Off":
			add(_("Months for events preview"), "vorschaum")
			add(_("Holidays in Startscreen"), "holidays_in_startscreen")
			add(_("Repetitions in Startscreen"), "doubles_in_startscreen")
			add(_("Second file for the start screen"), "sec_file")
			add(_("Start Display AutoHide (0=Off)"), "start_display_autohide")
			add(_("Startscreen lines"), "start_back")
		add(_("Update every ? minutes (0=off)"), "akt_intv")
		add(_("delete old events"), "altloesch_on")
		if value["altloesch_on"] == "Yes":
			add(_("delete older than (days)"), "altloesch")
		heading(_("Timer / Reminder"))
		add(_("Timer on"), "timer_on")
		add(_("Timer display time (0=endless)"), "m_dauer")
		add(_("Timer sound"), "m_sound")
		add(_("Timer start volume"), "m_vol_min")
		add(_("Timer max volume"), "m_vol_max")
		if value["m_sound"] == "radio":
			add(_("radio url"), "m_radio_url")
		heading(_("External data"))
		add(_("floating holidays"), "kalender_art")
		add(_("download on Start"), "autosync")
		add(_("Color external events in the calendar"), "extern_color")
		add(_("Show external reminders"), "erinn_ext")
		add(_("Use shift plan"), self.shifts)
		if self.shifts.value != "0":
			indent = " " * 5
			lines.append(getConfigListEntry(indent + "(" + _("Settings in the menu -> Shift settings") + ")"))
			add(indent + _("Identifier text in calendar"), self.shiftName)
			add(indent + _("Show shift on startscreen"), self.shiftsOnStart)
			add(indent + _("Differentiate between: with/without description"), self.shiftDescription)
		if hasL4L:
			add(_("Show repetitions in list") + " (LCD4Linux)", "doubles")
		if self.country:
			add(_("School holidays in Startscreen"), "l_ferien")
		if hasL4L:
			heading("LCD4Linux")
			add(_("lcd on/off"), "l4l_on")
			add(_("lcd-nr"), "l4l_lcd")
			add(_("lcd screen-nr"), "l4l_screen")
			add(_("lcd list fontsize"), "l4l_font")
			add(_("lcd timer fontsize"), "l4lm_font")
			add(_("write text file"), "l4l_ges_file")
			add(_("maximum characters per line"), "l4l_ges_file_len")
		lines.append(getConfigListEntry(""))
		add(_("calendar in Menu:"), "cal_menu")
		add(_("Use address book"), "adr_on")
		if value["adr_on"] == "1":
			add(_("address book in Menu:"), "adr_menu")
		add(_("Overview in Menu:"), "startscreen_plus")
		add(_("Background from skin"), "bgr_skin")
		heading(_("Placeholder in text for number of days = pd"))
		add(_("Countdown text:"), self.countdownText)
		if self.countdownText.value:
			add(_("Countdown date:"), self.countdownDate)
		self["config"].setList(lines)

	def current(self):
		current = self["config"].getCurrent()
		return current[1] if current and len(current) > 1 else None

	def editText(self):
		element = self.current()
		titles = ((self.elements["m_radio_url"], _("URL for radio")), (self.shiftName, _("Designation-text in calendar")), (self.countdownText, _("Text for countdown display")))
		title = next((text for x, text in titles if x is element), None)

		def back(text):
			if text is None:
				return
			element.value = text
			if element is self.countdownText and text:
				if self.day() is None or self.day() <= date.today():
					tomorrow = date.today() + timedelta(1)
					self.countdownDate.value = [tomorrow.day, tomorrow.month, tomorrow.year]
				if "pd" not in text:
					self.session.open(MessageBox, _("No placeholder 'pd' for count of days in text!"), MessageBox.TYPE_ERROR)
			self.showList()

		def pathSelected(path):
			if path and isdir(path):
				self.elements["dat_dir"].value = join(path, "")
				self.showList()

		if title:
			self.session.openWithCallback(back, VirtualKeyBoard, title=title, text=element.value)
		elif element is self.elements["dat_dir"]:
			self.session.openWithCallback(pathSelected, LocationBox, _("Set Directory for Data Files"), currDir=element.value)

	def day(self):  # of the countdown
		day, month, year = self.countdownDate.value
		try:
			return date(year, month, day)
		except ValueError:
			return None

	def selectCountry(self):
		def back(choice):
			if choice:
				self.country = choice[1]
				self.showList()

		choices = [(_("Off"), 0)] + sorted((name, number) for number, name in enumerate(COUNTRIES, 1))
		self.session.openWithCallback(back, ChoiceBox, title=_("PlanerFS - Holidays"), list=choices)

	def keyCancel(self):
		if self.readValues() == self.before:
			self.close(False)
		else:
			self.session.openWithCallback(self.cancelConfirmed, MessageBox, _("Really close without saving settings?"), MessageBox.TYPE_YESNO)

	def cancelConfirmed(self, answer):
		if answer:
			self.close(False)

	def keySave(self):
		if self.countdownText.value.strip() and self.day() is None:
			self.session.open(MessageBox, _("Date Error"), MessageBox.TYPE_ERROR, timeout=5)
			return
		values = self.readValues()
		if values != self.before:
			saveSettings(values, ("schicht_ics", "online_on_kal"))
			if str(self.country) != self.before["ferien"]:  # the files of the other country
				for name in ("ferien", "ferien2"):
					removeOnline(name, self.settings["cals_dir"])
		self.close(values != self.before)

	def showHelp(self):
		texts = {
			"startanzeige2": _("When is the start screen displayed?"),
			"doubles": _("Show repeated events of the same name with all dates?") + "\n(LCD4Linux)",
			"doubles_in_startscreen": _("Show repeated events of the same name with all dates?") + "\n(Startscreen)\n" + _("only with a time") + ": " + _("all-day events are shown once, events with a time with all dates"),
			"adr_on": _("Off: the address book is not in the menus and has no keys in the calendar"),
			"dat_dir": _("The calendars of this directory are shown too, the own events are stored there"),
			"akt_intv": _("How often the start screen, the reminders and the online calendars are updated. They are always read again at midnight."),
			"erinn_ext": _("Show the reminders of online calendars and additional files too?"),
			"l_ferien": _("Show school holidays in lists?") + "\n(Startscreen, LCD4Linux)",
			"vorschaum": _("How many months in advance are events shown on the start screen?"),
			"holidays_in_startscreen": _("Show holidays on the start screen?"),
			"timer_on": _("Off: the timer function is off, no timers are processed"),
			"start_display_autohide": _("After how many seconds does the start screen disappear automatically? (0 = never)"),
			"kalender_art": _("Calculate the floating holidays with the Gregorian or the Julian calendar, or switch the calculation off"),
			"altloesch_on": _("When an event is copied, deleted or created, old events can be deleted automatically (the number of days is set in the next line). Events without rules that ended earlier are deleted without asking!"),
			"altloesch": _("For example: with 365, events that ended more than 365 days ago are deleted."),
			"autosync": _("Download the latest data automatically at startup?"),
			"extern_color": _("Colored date in the calendar for events from additional calendar files or online calendars"),
			"l4l_ges_file": _("write /tmp/plfs_ges for 'see text file' in LCD4Linux"),
			"l4l_ges_file_len": _("Limit line length"),
		}
		element = self.current()
		text = next((text for key, text in texts.items() if self.elements[key] is element), None)
		if element is not None and element in (self.countdownText, self.countdownDate):
			text = _("Countdown for the start screen and the LCD, 'pd' in the text is replaced by the number of days")
		if text:
			self.session.open(MessageBox, text, MessageBox.TYPE_INFO)
