# PYTHON IMPORTS
from datetime import date, datetime, time as clock, timedelta
from time import time

# ENIGMA IMPORTS
from Components.ActionMap import ActionMap
from Components.config import ConfigClock, ConfigInteger, ConfigSelection, ConfigSequence, ConfigText, NoSave, getConfigListEntry
from Components.ConfigList import ConfigListScreen
from Components.Label import Label
from Components.Sources.StaticText import StaticText
from Screens.ChoiceBox import ChoiceBox
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard

# PLUGIN IMPORTS
from . import ICSNAME, _  # for localized messages
from .routines import WEEKDAYS
from .settings import Settings

LINEBREAK = "<tr>"  # in the texts, their input has only one line


class PFS_edit_Termin(ConfigListScreen, Screen):
	# closes with the event (see Rules.parseComponent), with (None, True) to delete it or without anything
	def __init__(self, session, event=None, calendar=ICSNAME, day=None):
		self.event = event
		self.calendar = calendar
		start = event[2] if event else datetime.combine(day or date.today(), clock(0))
		end = event[3] if event else start
		self.rule = event[5] if event else None
		alert = event[15] if event else None
		yesNo = [("Yes", _("Yes")), ("No", _("No"))]

		def text(value):
			return NoSave(ConfigText(default=value.replace("\\n", LINEBREAK).replace("\n", LINEBREAK), fixed_size=False))

		def number(value, highest):
			return NoSave(ConfigInteger(default=min(int(value or 0), highest), limits=(0, highest)))

		def choice(choices, value):
			return NoSave(ConfigSelection(choices=choices, default=value))

		def dateElement(value):
			return NoSave(ConfigSequence(seperator=".", limits=[(1, 31), (1, 12), (1900, 2999)], default=[value.day, value.month, value.year]))

		allDay = event is None or event[12] == "ganztag"
		now = time()
		self.title_ = text(event[0] if event else _("Event-text"))
		self.description = text(event[6] or "" if event else _("Description"))
		self.category = text((event[1] or "").strip() if event else "")
		self.location = text(event[13] if event else "")
		self.startDate = dateElement(start)
		self.endDate = dateElement(end)
		self.allDay = choice(yesNo, "Yes" if allDay else "No")
		self.startTime = NoSave(ConfigClock(default=now if allDay else start.timestamp()))
		self.endTime = NoSave(ConfigClock(default=now if allDay else end.timestamp()))
		self.useRule = choice([("1", _("Yes")), ("0", _("No"))], "1" if self.rule else "0")
		rule = self.rule or ("YEARLY", 1) + (None,) * 11
		monthday = int(rule[3][0]) if rule[3] else 0
		self.frequency = choice([("YEARLY", _("YEARLY")), ("MONTHLY", _("MONTHLY")), ("monthly backward", _("monthly backward")), ("WEEKLY", _("WEEKLY")), ("DAILY", _("DAILY"))],
			"monthly backward" if monthday < 0 and rule[0] == "MONTHLY" else rule[0])
		self.interval = number(rule[1] or 1, 999)
		self.month = number(rule[2][0] if rule[2] else 0, 12)
		self.monthday = number(abs(monthday), 31)
		self.weekdays = number("".join(str(WEEKDAYS.index(x[-2:]) + 1) for x in rule[7] or []), 7777777)  # 1MO is the first Monday
		self.ending = choice([("0", _("never")), ("1", _("by date")), ("2", _("after count"))], "1" if rule[4] else "2" if rule[11] else "0")
		self.until = dateElement(rule[4] or start)
		self.count = number(rule[11], 999)
		self.ruleBefore = self.ruleValues()
		self.onStart = choice(yesNo, "No" if event and event[16] else "Yes")
		self.alert = choice([("1", _("Yes")), ("0", _("No"))], "1" if alert or event and event[4] == "DISPLAY" else "0")
		self.alertText = text(alert[1] if alert else "")
		self.alertFixed = choice([("1", _("Yes")), ("0", _("No"))], "1" if alert and not alert[2] else "0")
		alertDay = alert[0] if alert and not alert[2] else start
		self.alertDate = dateElement(alertDay)
		self.alertTime = NoSave(ConfigClock(default=now if allDay and not alert else alertDay.timestamp()))
		self.alertNumber = number(max(0, alert[3]) if alert and alert[2] else 0, 99999)
		self.alertUnit = choice([("D", _("Days")), ("H", _("Hours")), ("M", _("Minutes"))], alert[2].upper() if alert and alert[2] else "M")
		Screen.__init__(self, session)
		self.skinName = "Setup"
		self.setTitle(_("Edit Event") if event else _("Add new event or timer"))
		self["key_red"] = StaticText(_("Cancel"))
		self["key_green"] = StaticText(_("Save"))
		self["key_yellow"] = StaticText(_("delete") if event else "")
		self["key_blue"] = StaticText("")
		self["description"] = Label("")
		self["footnote"] = Label("")
		ConfigListScreen.__init__(self, [], session=session, on_change=self.showList)
		self["setupActions"] = ActionMap(["SetupActions", "ColorActions"], {
			"green": self.save,
			"red": self.cancel,
			"yellow": self.delete,
			"save": self.save,
			"cancel": self.cancel,
			"ok": self.editText,
		}, -2)
		self["config"].onSelectionChanged.append(self.showHelp)
		self.onClose.append(self.cleanup)
		self.showList()

	def cleanup(self):
		self["config"].onSelectionChanged.remove(self.showHelp)

	def isTimer(self):
		return self.category.value.lower() == "timer"

	def showList(self):
		indent = " " * 5
		entries = [(_("Text"), self.title_), (_("Description"), self.description), (_("Category"), self.category), (_("Location"), self.location), (_("Start-Date"), self.startDate), (_("daylong"), self.allDay)]
		if self.allDay.value == "No":
			entries += [(indent + _("Start-Time"), self.startTime), (indent + _("End-Time"), self.endTime)]
		if self.useRule.value == "0":
			entries.append((_("End-Date"), self.endDate))
		entries.append((_("Use rules"), self.useRule))
		if self.useRule.value == "1":
			entries += [(indent + _("Frequency"), self.frequency), (indent + _("Interval"), self.interval), (indent + _("Month"), self.month), (indent + _("Day of the month"), self.monthday),
				(indent + _("WeekDays"), self.weekdays), (indent + _("Event end"), self.ending)]
			if self.ending.value == "1":
				entries.append((indent * 2 + _("End-Date"), self.until))
			elif self.ending.value == "2":
				entries.append((indent * 2 + _("Count"), self.count))
		if not self.isTimer():
			entries.append((_("Display on Start"), self.onStart))
		entries.append((_("Alert on Display"), self.alert))
		if self.alert.value == "1":
			entries += [(indent + _("Alert-description"), self.alertText), (indent + _("Alert by date-time"), self.alertFixed)]
			if self.alertFixed.value == "1":
				entries += [(indent + _("Alert date"), self.alertDate), (indent + _("Alert time"), self.alertTime)]
			else:
				entries += [(indent + _("Alert reminder beforehand"), self.alertNumber), (indent * 2 + _("Unit of time"), self.alertUnit)]
		self["config"].setList([getConfigListEntry(*x) for x in entries])

	def current(self):
		current = self["config"].getCurrent()
		return current[1] if current else None

	def showHelp(self):
		texts = (
			(self.title_, _("Text for the list, press OK to edit")),
			(self.description, _("Long text, press OK to edit")),
			(self.category, _("Press 'OK' for list")),
			(self.frequency, _("monthly backward = days counted from the end of the month (last day ...)")),
			(self.weekdays, _("Example: for Mo, Th, Sa and Su enter 1467")),
		)
		current = self.current()
		self["description"].setText(next((text for element, text in texts if element is current), ""))

	def editText(self):
		element = self.current()

		def textBack(text):
			if text is not None:
				element.value = text
				self["config"].invalidateCurrent()

		def categoryBack(choice):
			if choice:
				self.category.value = choice[1]
				if self.isTimer():  # it needs a time
					self.allDay.value = "No"
				self.showList()

		if element is self.category:
			names = [x for x in Settings().categories() if x.lower() not in ("none", "keine", _("None").lower())]
			names += [_("Birthday"), _("Holiday"), _("Anniversary"), _("Wedding day"), "timer"]
			self.session.openWithCallback(categoryBack, ChoiceBox, title=_("Select category"), list=[(_("no category"), "")] + [(x, x) for x in dict.fromkeys(names)])
		elif element in (self.title_, self.description, self.location, self.alertText):
			self.session.openWithCallback(textBack, VirtualKeyBoard, title=_("Set/edit Text:"), text=element.value)
		else:
			ConfigListScreen.keySelect(self)

	def ruleValues(self):
		return tuple(str(x.value) for x in (self.frequency, self.interval, self.month, self.monthday, self.weekdays, self.ending, self.until, self.count))

	def buildRule(self):
		if self.useRule.value == "0":
			return None
		if self.rule and self.ruleValues() == self.ruleBefore:
			return self.rule
		old = self.rule or (None,) * 13
		frequency = self.frequency.value
		monthday = self.monthday.value

		def keep(index, element):  # A rule of another program may have more than one value, it is kept if the first one is the same.
			return old[index] if old[index] and str(old[index][0]) == str(element) else [str(element)] if element else None

		if frequency == "monthly backward":
			frequency = "MONTHLY"
			monthday = -max(1, monthday)
		weekdays = [WEEKDAYS[int(x) - 1] for x in str(self.weekdays.value) if x in "1234567"]
		if old[7] and [x[-2:] for x in old[7]] == weekdays:
			weekdays = old[7]
		until = None
		if self.ending.value == "1":
			day, month, year = self.until.value
			until = date(year, month, day)
		count = str(self.count.value) if self.ending.value == "2" and self.count.value else None
		return (frequency, self.interval.value or 1, keep(2, self.month.value), keep(3, monthday), until, old[5], old[6], weekdays or None) + tuple(old[8:11]) + (count, old[12] if len(old) > 12 else None)

	def save(self):
		def moment(element, clockElement=None):
			day, month, year = element.value
			return datetime(year, month, day, *(clockElement.value if clockElement else (0, 0)))

		def plain(element):
			return element.value.replace(LINEBREAK, "\n").strip()

		allDay = self.allDay.value == "Yes"
		try:
			start = moment(self.startDate, None if allDay else self.startTime)
			end = moment(self.startDate if self.useRule.value == "1" else self.endDate, None if allDay else self.endTime)
			if self.useRule.value == "1" and self.rule:  # A repeated event may have several days.
				end += timedelta((self.event[3].date() - self.event[2].date()).days)
			rule = self.buildRule()
			fixed = moment(self.alertDate, self.alertTime)
		except ValueError:
			self.session.open(MessageBox, _("Date Error"), MessageBox.TYPE_ERROR, timeout=5)
			return
		title = plain(self.title_)
		old = self.event or (None,) * 18
		action = old[4] if self.isTimer() or old[4] != "no_startscreen" else None
		trigger = alert = None
		if self.alert.value == "1":
			if self.alertFixed.value == "1":
				trigger = f";VALUE=DATE-TIME:{fixed.strftime('%Y%m%dT%H%M%S')}"
				alert = (fixed, plain(self.alertText) or title, None, None)
			else:
				unit = self.alertUnit.value
				trigger = f"-P{'' if unit == 'D' else 'T'}{self.alertNumber.value}{unit}"
				alert = (None, plain(self.alertText) or title, unit.lower(), self.alertNumber.value)
			action = action or "DISPLAY"
		elif action == "DISPLAY":
			action = None
		self.close((title, plain(self.category) or None, start, max(start, end), action, rule, plain(self.description) or title, 0, old[8], self.calendar, old[10], trigger,
			"ganztag" if allDay else "time", plain(self.location), old[14], alert, 1 if self.onStart.value == "No" else None, old[17] if rule and old[17] else []))

	def delete(self):
		if self.event:
			self.close(None, True)

	def cancel(self):
		self.close()
