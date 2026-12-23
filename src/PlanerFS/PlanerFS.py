#######################################################################
#  PlanerFS von shadowrider, Python3-Version von Mr.Servo (openA.TV)  #
#  License: MIT, see LICENSE                                          #
#######################################################################

# PYTHON IMPORTS
from calendar import monthrange
from collections import namedtuple
from datetime import date, datetime, time, timedelta
from os.path import exists, getmtime, getsize, join
from time import time as now

# ENIGMA IMPORTS
from enigma import eSize, eTimer
from Components.ActionMap import HelpableActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Components.ScrollLabel import ScrollLabel
from Components.Sources.List import List
from Screens.ChoiceBox import ChoiceBox
from Screens.HelpMenu import HelpableScreen
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from skin import parseColor

# PLUGIN IMPORTS
from . import ERRORLOG, ICSNAME, ICSNAME2, _, __version__, loadSkin  # for localized messages
from .PFScateg import PFS_categorie_conf7, schicht_conf
from .PFSCards import PFS_show_card7, PFS_show_card_List7
from .PFSconfig import PlanerFSConfiguration
from .PFSEdit import PFS_edit_Termin
from .PFSfiles import PFS_filemenu7, PFSmenu
from .PFSimport import download, inBackground, schoolHolidays, updateOnline
from .PFSonl import PlanerFSonline_files
from .routines import Rules, calendarFiles, categoryIndex, dayName, eventDates, floatingHolidays, isHoliday, isSecondCalendar, monthName, monthsLater, oneLine, onlineDir, shiftDays, shortDays, writeCalendar
from .settings import Settings, colorValue

try:
	from Plugins.Extensions.mspFS.exporter import exporter
except Exception:
	exporter = None

# day: date and time of the event in this month, event: see Rules.parseComponent, calculated: a floating holiday
Entry = namedtuple("Entry", "day event calculated")


def hasErrors():
	return exists(ERRORLOG) and getsize(ERRORLOG) > 60


def dogYears(age):
	return 14 if age == 1 else 22 + (age - 2) * 5


class PlanerFS7(Screen, HelpableScreen):
	def __init__(self, session, fromCards=False):
		self.skin = loadSkin("PlanerFS")
		self.fromCards = fromCards
		self.settings = Settings()
		self.colors = self.settings.colors()
		self.background = colorValue(self.colors[12])
		self.normal = colorValue(self.colors[17])
		self.categories = self.settings.categories()
		self.ages = self.settings.ages()
		self.shiftCalendar, _onStart, _description, self.shiftName = self.settings.shifts()
		self.calendar = 1
		self.hasSecond = False
		self.showShifts = False
		self.showTimers = False
		self.listActive = False
		self.helpShown = False
		self.isOpen = True
		self.loading = False
		self.own = {ICSNAME: [], ICSNAME2: []}
		self.events = {1: [], 2: []}
		self.shiftEvents = []
		self.shiftDays = {}
		self.entries = []
		today = date.today()
		self.year, self.month, self.day = today.year, today.month, today.day
		Screen.__init__(self, session)
		self.skinName = "PlanerFS7"
		HelpableScreen.__init__(self)
		self["weekdays"] = List([])
		self["event_list"] = List([])
		self["event_list"].style = "notselected"
		self["calendar"] = List([])
		self["kwlist"] = List([])
		self["greena_1"] = Pixmap()
		self["greena_2"] = Pixmap()
		self["errs"] = Pixmap()
		self["help"] = ScrollLabel("")
		self["description"] = Label("")
		self["titel"] = Label(f"PlanerFS - {__version__}")
		self["datum"] = Label("")
		self["kal_num"] = Label(_("cal.1"))
		self["ueberschrift"] = Label("")
		self["list_titel"] = Label("")
		self["key_red"] = Label("")
		self["key_green"] = Label(_("Update data"))
		self["key_yellow"] = Label("")
		self["key_blue"] = Label(_("Today"))
		self["OkCancelActions"] = HelpableActionMap(self, "OkCancelActions", {
			"cancel": (self.exit, _("Close PlanerFS")),
			"ok": (self.editEvent, _("Edit selected event")),
		}, -2)
		self["ColorActions"] = HelpableActionMap(self, "ColorActions", {
			"yellow": (self.toggleTimers, _("Show timer")),
			"red": (self.toggleList, _("Toggle calendar/event list")),
			"green": (self.updateData, _("Update data")),
			"blue": (self.showToday, _("Show current month")),
		}, -2)
		self["DirectionActions"] = HelpableActionMap(self, "DirectionActions", {
			"left": self.left,
			"right": self.right,
			"down": self.down,
			"up": self.up,
		}, -2)
		self["EPGSelectActions"] = HelpableActionMap(self, "EPGSelectActions", {
			"prevBouquet": (lambda: self.switchCalendar(-1), _("Change calendar file") + " / " + _("previous month")),
			"nextBouquet": (lambda: self.switchCalendar(1), _("Change calendar file") + " / " + _("next Month")),
			"prevService": (self.previousMonth, _("previous month")),
			"nextService": (self.nextMonth, _("next Month")),
			"input_date_time": (self.showMainMenu, _("Show more Options in Menu")),
		}, -2)
		if self.settings.number("adr_on"):
			self["AdressActions"] = HelpableActionMap(self, "EPGSelectActions", {
				"info": (self.showCard, _("Show business card of selected name")),
			}, -2)
			self["AdressListActions"] = HelpableActionMap(self, "MediaPlayerActions", {
				"subtitles": (self.showCards, _("Open address book")),
			}, -1)
		self["MenuActions"] = HelpableActionMap(self, "MenuActions", {
			"menu": (self.showMainMenu, _("PlanerFSMenu")),
		})
		self["MediaPlayerActions"] = HelpableActionMap(self, "MediaPlayerActions", {
			"previous": (self.previousMonth, _("previous month")),
			"next": (self.nextMonth, _("next Month")),
		}, -1)
		self.clockTimer = eTimer()
		self.clockTimer.callback.append(self.showClock)
		self["event_list"].onSelectionChanged.append(self.showDescription)
		self.onLayoutFinish.append(self.layoutFinished)
		self.onClose.append(self.cleanup)

	def layoutFinished(self):
		self["help"].hide()
		self["description"].setText("X")  # only whole lines, the height of a line depends on the font of the skin
		size, height = self["description"].instance.size(), self["description"].getSize()[1]
		if height:
			self["description"].instance.resize(eSize(size.width(), size.height() // height * height))
		self["description"].setText("")
		self["weekdays"].setList([(_("WN"),) + shortDays()])  # openATV scales only lists that are filled after the layout.
		if self.settings.number("bgr_skin"):
			color = parseColor(self.colors[12])
			self.instance.setBackgroundColor(color)
			self["description"].instance.setBackgroundColor(color)
			self["ueberschrift"].instance.setBackgroundColor(color)
		self.showClock()
		self.readFiles()
		if self.settings.number("ferien"):
			path = join(onlineDir(self.settings["cals_dir"]), "1ferien.ics")
			if not exists(path) or now() - getmtime(path) > 7 * 86400:
				inBackground(self.holidaysLoaded, download, schoolHolidays(self.settings, True))

	def cleanup(self):
		self.isOpen = False
		self.clockTimer.stop()
		self["event_list"].onSelectionChanged.remove(self.showDescription)

	def showClock(self):
		self["datum"].setText(datetime.now().strftime("%d.%m.%Y %H:%M  "))
		self.clockTimer.startLongTimer(60 - datetime.now().second)

	def holidaysLoaded(self, loaded, errors):
		if self.isOpen and loaded:
			self.readFiles()

	# reading

	def readFiles(self, *args):
		self.own = {ICSNAME: [], ICSNAME2: []}
		self.events = {1: [], 2: []}
		self.shiftEvents = []
		self.hasSecond = False
		known = {1: set(), 2: set()}
		names = list(self.settings.shiftColors()) if self.shiftCalendar else []
		for path in calendarFiles(self.settings["dat_dir"], self.settings["cals_dir"]):
			calendar = 2 if isSecondCalendar(path, self.settings["cals_dir"]) else 1
			self.hasSecond = self.hasSecond or calendar == 2
			for event in Rules().parseEvent_b(path, names):
				own = event[9] in self.own
				if own:
					self.own[event[9]].append(event)  # all of them, this list is written to the file
				if (event[0], event[2]) in known[calendar]:
					continue
				known[calendar].add((event[0], event[2]))
				if event[14]:
					self.shiftEvents.append((event[0], event[2], event[3], event[5], event[6], event if own else None, event[17]))
					if not self.showShifts:
						continue
				self.events[calendar].append(event)
		self.showMonth()

	def isOwn(self, event):
		return event[9] in self.own

	def isTimer(self, event):
		return (event[1] or "").upper() == "TIMER"

	def readMonth(self):
		self.entries = []
		month = (self.year, self.month)
		for event in self.events[self.calendar]:
			if not self.isTimer(event):
				self.entries += [Entry(x, event, False) for x in eventDates(event[5], event[2], event[3], month, 1, event[17])]
		for name, day in floatingHolidays(self.settings["kalender_art"], self.year):
			if day.month == self.month:
				event = (name, _("Holiday"), day, day, None, None, name, 0, None, "", None, None, "ganztag", "", 0, None, None, [])
				self.entries.append(Entry(day, event, True))
		self.entries.sort(key=lambda x: x.day)
		self.shiftDays = {}
		if self.shiftCalendar == self.calendar:
			days = []
			if self.shiftEvents:
				days = shiftDays(self.shiftEvents, date(self.year, self.month, 1), self.lastDay())
			elif exporter:
				days = [x for x in exporter(month).w_list if len(x) > 3 and (x[3].year, x[3].month) == month]
			for x in days:
				self.shiftDays.setdefault(x[3].day, x)

	def lastDay(self):
		return monthrange(self.year, self.month)[1]

	# showing

	def showMonth(self):
		self.readMonth()
		self.showTimers = False
		self.setTitle(f"{monthName(self.month)} {self.year}")
		self["errs"].show() if hasErrors() else self["errs"].hide()
		self.showEventList()
		self.showLabels()
		self.showDay()

	def showLabels(self):
		month = f"{monthName(self.month)} {self.year}"
		title = _("Timer") if self.showTimers else _("Event list")
		self["event_list"].style = "default" if self.listActive else "notselected"
		self["ueberschrift"].setText(month if self.listActive else f"<<   {month}   >>")
		self["list_titel"].setText(title + _(" (active)") if self.listActive else title)
		self["key_red"].setText(_("Calendar") if self.listActive else _("Event list"))
		self["key_yellow"].setText(_("Events") if self.showTimers else _("Timer"))
		self["greena_2" if self.listActive else "greena_1"].show()
		self["greena_1" if self.listActive else "greena_2"].hide()

	def showEventList(self):
		lines = []
		known = set()
		if self.showTimers:
			inactive = colorValue(self.colors[15])
			for event in sorted((x for x in self.events[self.calendar] if self.isTimer(x)), key=lambda x: x[2].time()):
				text = f"{' ' if self.isOwn(event) else '* '}{event[2].strftime('%H:%M')} {oneLine(event[0])}"
				lines.append((text, inactive if event[10] == "no_activ" else self.normal, Entry(event[2], event, False)))
		else:
			for entry in self.entries:
				event = entry.event
				if not event[5]:  # one line for an event of several days
					if id(event) in known:
						continue
					known.add(id(event))
				text = oneLine(event[0])
				color = self.normal
				if isHoliday(event[1]):
					text += " (" + _("Holiday") + ")"
				else:
					age = self.age(entry)
					if age is not None:
						text += f" ({age} **{dogYears(age)})" if age > 0 and "dogage" in event[6].lower() else f" ({age})"
						if age % 5 == 0:
							color = 0x87CEEB if age % 10 else colorValue(self.colors[16])
				lines.append((f"{' ' if self.isOwn(event) else '*'} {self.dayText(entry)}  {text}", color, entry))
		self["event_list"].setList(lines)

	def dayText(self, entry):
		event = entry.event
		text = f"{entry.day.day:02d}."
		if event[3].date() > event[2].date():
			end = event[3]
			if event[5]:
				end = entry.day + (event[3] - event[2])
			return text + (f" - {end.day:02d}." if end.month == entry.day.month else f" (- {end.day:02d}.{end.month:02d}.)")
		if event[12] != "ganztag":
			text += event[2].strftime("  %H:%M")
			if event[3] > event[2]:
				text += event[3].strftime(" - %H:%M")
		return text

	def categoryOf(self, event):
		index = categoryIndex(self.categories, event[1])
		return index if index is not None else categoryIndex(self.categories, f"{event[0]} {event[6]}")

	def age(self, entry):
		index = self.categoryOf(entry.event)
		return entry.day.year - entry.event[2].year if index is not None and self.ages[index] == "1" else None

	def eventText(self, entry):
		event = entry.event
		clock = ""
		if event[12] != "ganztag":
			begin, end = event[2].strftime("%H:%M"), event[3].strftime("%H:%M")
			if event[3].date() > event[2].date() and not event[5]:
				if entry.day.date() == event[2].date():
					clock = f" {begin} ... "
				elif entry.day.date() == event[3].date():
					clock = " " + _("until") + f" {end} "
				else:
					clock = " ... "
			else:
				clock = f" {begin} " if begin == end else f" {begin} - {end} "
		text = oneLine(event[6]) if event[0] in event[6] else f"{event[0]}, {oneLine(event[6])}"
		index = self.categoryOf(event)
		category = event[1]
		if not category or category.lower() == "none":
			category = self.categories[index] if index is not None else ""
		if category:
			age = self.age(entry)
			category = " (" + _(category) + ("" if age is None else f" {age}") + ")"
		return clock + text.replace("dogage", "").strip(", ") + (f", {event[13]}" if event[13] else "") + category

	def showDescription(self):
		current = self["event_list"].getCurrent()
		if self.listActive and current:
			entry = current[2]
			text = self.eventText(entry)
			if not self.showTimers:
				text = f"{dayName(entry.day)}, {entry.day.day:02d}. {monthName(entry.day.month)}: {text}"
			self["description"].setText(text)

	def showDay(self):
		first = date(self.year, self.month, 1)
		offset = first.weekday()
		today = date.today()
		holiday, day, event, now = (colorValue(self.colors[x]) for x in (11, 10, 13, 14))
		eventColors = {}
		holidays = set()
		for entry in self.entries:
			if entry.calculated:
				holidays.add(entry.day.day)
			elif self.settings["extern_color"] == "On" or self.isOwn(entry.event):
				if isHoliday(entry.event[1]):
					holidays.add(entry.day.day)
				index = self.categoryOf(entry.event)
				eventColors.setdefault(entry.day.day, event if index is None else colorValue(self.colors[index]))
		rows = []
		weeks = []
		weekColors = (colorValue(self.colors[21]), colorValue(self.colors[22]))
		for start in range(1 - offset, self.lastDay() + 1, 7):
			row = []
			for number in range(start, start + 7):
				if 1 <= number <= self.lastDay():
					isToday = date(self.year, self.month, number) == today
					row += [str(number), now if isToday else eventColors.get(number, self.background),
						holiday if number in holidays or number == start + 6 else day, 0xffffff if number == self.day else 0x000001]
				else:
					row += [" ", self.background, day, self.background]
				if self.shiftDays:
					row.append(colorValue(self.shiftDays[number][2]) if number in self.shiftDays else self.background)
			rows.append(tuple(row))
			weeks.append((f"{(first + timedelta(max(start, 1) - 1)).isocalendar()[1]:02d}",) + weekColors)
		self["calendar"].style = "with_schicht" if self.shiftDays else "default"
		self["calendar"].setList(rows)
		self["kwlist"].setList(weeks)
		if self.listActive:
			self.showDescription()
			return
		selected = date(self.year, self.month, self.day)
		lines = [f"{dayName(selected)}, {self.day:02d}. {monthName(self.month)}:{self.shiftText()}"]
		lines += [self.eventText(x) for x in self.entries if x.day.day == self.day]
		self["description"].setText("\n".join(lines))

	def shiftText(self):
		shift = self.shiftDays.get(self.day)
		if not shift or not shift[1].strip():
			return ""
		text = f" {self.shiftName}: {shift[1].strip()}"
		event = self.shiftEvent()
		if event and (event[2].time() != time(0) or event[3].time() != time(0)):
			text += f" {event[2].strftime('%H:%M')} - {event[3].strftime('%H:%M')}"
		return text

	def shiftEvent(self):  # the own event of the shift, other plugins (mspFS) have none
		shift = self.shiftDays.get(self.day)
		return shift[4] if shift and len(shift) > 4 and isinstance(shift[4], tuple) else None

	# keys

	def goto(self, year, month, day):
		self.year, self.month = year, month
		self.day = min(day, self.lastDay())
		self.showMonth()

	def nextMonth(self):
		self.goto(*monthsLater(self.year, self.month, 1), day=1)

	def previousMonth(self):
		self.goto(*monthsLater(self.year, self.month, -1), day=31)

	def showToday(self):
		today = date.today()
		self.goto(today.year, today.month, today.day)

	def move(self, days):
		day = self.day + days
		if day < 1 and self.day == 1:
			self.previousMonth()
		elif day > self.lastDay() and self.day == self.lastDay():
			self.nextMonth()
		else:
			self.day = min(max(day, 1), self.lastDay())
			self.showDay()

	def left(self):
		if self.helpShown:
			self["help"].pageUp()
		elif self.listActive:
			self["event_list"].pageUp()
		else:
			self.move(-1)

	def right(self):
		if self.helpShown:
			self["help"].pageDown()
		elif self.listActive:
			self["event_list"].pageDown()
		else:
			self.move(1)

	def up(self):
		if self.helpShown:
			self["help"].pageUp()
		elif self.listActive:
			self["event_list"].selectPrevious()
		else:
			self.move(-7)

	def down(self):
		if self.helpShown:
			self["help"].pageDown()
		elif self.listActive:
			self["event_list"].selectNext()
		else:
			self.move(7)

	def toggleList(self):
		self.listActive = not self.listActive
		self.showLabels()
		self.showDay()

	def toggleTimers(self):
		self.showTimers = not self.showTimers
		self.listActive = True
		self.showEventList()
		self.showLabels()
		self.showDescription()

	def switchCalendar(self, step):
		if self.hasSecond or self.calendar == 2:
			self.calendar = 3 - self.calendar
			self["kal_num"].setText(_("cal.2") if self.calendar == 2 else _("cal.1"))
			self.showMonth()
		elif step > 0:
			self.nextMonth()
		else:
			self.previousMonth()

	def hideHelp(self):
		wasShown = self.helpShown
		self.helpShown = False
		self["help"].hide()
		return wasShown

	def exit(self):
		if not self.hideHelp():
			self.close(None)

	def updateData(self):
		if not self.loading:
			self.loading = True
			self["key_green"].setText(_("Please wait..."))
			inBackground(self.updated, updateOnline)

	def updated(self, loaded, errors):
		self.loading = False
		if not self.isOpen:
			return
		self["key_green"].setText(_("Update data"))
		self.readFiles()
		if errors:
			text = _("Error: at least one external file could not be loaded!") + f"\n{ERRORLOG}"
			self.session.open(MessageBox, text, MessageBox.TYPE_ERROR, close_on_any_key=True, timeout=10)
		elif loaded:
			self.session.open(MessageBox, _("Successfully loaded data"), MessageBox.TYPE_INFO, close_on_any_key=True, timeout=3)

	# menu

	def selected(self):
		current = self["event_list"].getCurrent()
		return current[2] if self.listActive and current else None

	def showMainMenu(self):
		self.hideHelp()
		entry = self.selected()
		entries = [(_("Insert new event / timer"), self.newEvent)]
		if entry and not entry.calculated:
			if self.isOwn(entry.event):
				entries.append((_("Edit selected entry"), self.editEvent))
				entries.append((_("Delete selected entry"), lambda: self.askDelete(entry.event)))
			else:
				entries.append((_("Import selected entry"), self.editEvent))
		entries.append(("PlanerFS: " + _("Settings"), lambda: self.session.openWithCallback(self.settingsChanged, PlanerFSConfiguration)))
		entries.append(("PlanerFS: " + _("Color and category settings"), lambda: self.session.openWithCallback(self.settingsChanged, PFS_categorie_conf7)))
		entries.append((_("File management"), lambda: self.session.openWithCallback(self.filesChanged, PFS_filemenu7)))
		entries.append((_("Edit online calendar list"), lambda: self.session.openWithCallback(self.filesChanged, PlanerFSonline_files)))
		if self.settings.number("adr_on"):
			entries.append((_("Open address book"), self.showCards))
		if self.shiftCalendar:
			entries.append((_("Shift settings"), lambda: self.session.openWithCallback(self.settingsChanged, schicht_conf)))
			entries.append((_("Show/Hide Shift dates"), self.toggleShifts))
		if hasErrors():
			entries.append((_("Show errors"), self.showErrors))
		entries.append((_("About"), self.showAbout))
		self.session.openWithCallback(self.menuSelected, PFSmenu, _("Menu"), entries)

	def menuSelected(self, function=None):
		if function:
			function()

	def toggleShifts(self):
		self.showShifts = not self.showShifts
		self.readFiles()

	def showErrors(self):
		with open(ERRORLOG, encoding="utf-8", errors="replace") as f:
			self["help"].setText(f"{ERRORLOG}\n\n{f.read()}")
		self["help"].show()
		self.helpShown = True

	def showAbout(self):
		text = f"PlanerFS {__version__}\n\nshadowrider, Mr.Servo\nhttps://github.com/oe-alliance-plugins/PlanerFS"
		self.session.open(MessageBox, text, MessageBox.TYPE_INFO, close_on_any_key=True)

	def settingsChanged(self, changed=False):
		if changed:
			self.updateReminders()
			self.close(self.session, True)  # The calendar is opened again with the new settings.

	def filesChanged(self, *args):
		self.readFiles()
		self.updateReminders()

	def updateReminders(self):
		from .plugin import t_timer
		t_timer.aktual(sync=False)

	def showCard(self):
		current = self["event_list"].getCurrent()
		if current:
			event = current[2].event
			self.session.open(PFS_show_card7, event[0], (event[2].year, event[2].month, event[2].day))

	def showCards(self):
		if self.fromCards:
			self.close(None)
		else:
			self.session.open(PFS_show_card_List7, True)

	# editing

	def newEvent(self, day=None):
		self.session.openWithCallback(self.eventEdited, PFS_edit_Termin, None, ICSNAME if self.calendar == 1 else ICSNAME2, day)

	def editEvent(self):
		if self.hideHelp():
			return
		if self.listActive:
			if self.selected():
				self.openEvent(self.selected())
			return
		choices = [(_("Add new event"), None)]
		shift = self.shiftEvent()
		if shift:
			choices.append((shift[0], Entry(shift[2], shift, False)))
		choices += [(oneLine(x.event[0]), x) for x in self.entries if x.day.day == self.day]
		self.session.openWithCallback(self.eventChosen, ChoiceBox, title=_("Select for edit or new"), list=choices)

	def eventChosen(self, choice=None):
		if choice:
			if choice[1]:
				self.openEvent(choice[1])
			else:
				self.newEvent(date(self.year, self.month, self.day))

	def openEvent(self, entry):
		event = entry.event
		if entry.calculated:
			self.session.open(MessageBox, _("Internally calculated holiday, import not possible"), type=MessageBox.TYPE_INFO, close_on_any_key=True, timeout=3)
		elif self.isOwn(event):
			self.session.openWithCallback(lambda *answer: self.eventEdited(*answer, old=event), PFS_edit_Termin, event, event[9])
		else:
			def answered(answer):
				if answer:
					self.saveEvent(event, ICSNAME if self.calendar == 1 else ICSNAME2)

			text = _("Event from downloaded file") + f"\n{event[9]}\n" + _("An external file cannot be edited. Import this event?")
			self.session.openWithCallback(answered, MessageBox, text, MessageBox.TYPE_YESNO)

	def eventEdited(self, event=None, delete=False, old=None):
		if delete:
			self.askDelete(old)
		elif event:
			self.saveEvent(event, event[9], old)

	def askDelete(self, event):
		def answered(answer):
			if answer:
				self.saveEvent(None, event[9], event)

		text = _("Caution, this is a recurring appointment! Delete recurring appointment?") if event[5] else _("Do you really want to delete this entry?")
		self.session.openWithCallback(answered, MessageBox, f"\n{event[0]}\n\n{text}", MessageBox.TYPE_YESNO, default=False)

	def saveEvent(self, event, name, old=None):
		# adds event to the own calendar name, instead of the event old
		events = [event if x is old else x for x in self.own[name]]  # a changed event keeps its place
		if old is None:
			events.append(event)
		events = [x for x in events if x]
		keepFrom = None
		if self.settings["altloesch_on"] == "Yes":
			keepFrom = datetime.combine(date.today() - timedelta(self.settings.number("altloesch")), time(0))
		writeCalendar(join(self.settings["dat_dir"], name), events, __version__, keepFrom)
		self.readFiles()
		self.updateReminders()  # The new event may have a reminder.
