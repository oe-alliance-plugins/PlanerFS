# ENIGMA IMPORTS
from Components.ActionMap import ActionMap, NumberActionMap
from Components.config import ConfigSelection, ConfigText, NoSave, getConfigListEntry
from Components.ConfigList import ConfigListScreen
from Components.Label import Label
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard

# PLUGIN IMPORTS
from . import _, loadSkin  # for localized messages
from .PFSimport import download, inBackground, onlineFile, readOnline, writeOnline
from .routines import removeOnline
from .settings import Settings

NAME, URL, ACTIVE, CALENDAR = range(4)


class PlanerFSonline_files(Screen, ConfigListScreen):
	# the list of the online calendars, closes with True if it was changed
	def __init__(self, session):
		self.skin = loadSkin("PFSconf")
		settings = Settings()
		self.folder = settings["cals_dir"]
		self.path = onlineFile(settings)
		self.entries = readOnline(self.path)
		self.before = [list(x) for x in self.entries]
		Screen.__init__(self, session)
		self.skinName = "PFSconf"
		ConfigListScreen.__init__(self, [], session=session)
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("Save"))
		self["key_yellow"] = Label(_("delete"))
		self["key_blue"] = Label(_("new"))
		self["help"] = Label("")
		self["actions"] = ActionMap(["SetupActions", "ColorActions"], {
			"cancel": self.keyCancel,
			"ok": self.editText,
			"yellow": self.delete,
			"blue": self.newEntry,
			"green": self.keySave,
			"red": self.keyCancel,
			"left": self.switchCalendar,
			"right": self.switchCalendar,
		}, -2)
		self["numactions"] = NumberActionMap(["InputActions"], {"1": self.switchActive}, -1)
		self["config"].onSelectionChanged.append(self.showHelp)
		self.onClose.append(self.cleanup)
		self.setTitle("PlanerFS: " + _("online-calendars"))
		self.showList()

	def cleanup(self):
		self["config"].onSelectionChanged.remove(self.showHelp)

	def current(self):  # (entry, field), the empty lines have none
		current = self["config"].getCurrent()
		return (current[2], current[3]) if current and len(current) > 3 else (None, None)

	def showList(self):
		lines = []
		for entry in self.entries:
			name = _("Name") if entry[ACTIVE] else _("Name") + " (" + _("inactive") + ")"
			lines += [
				getConfigListEntry(name, NoSave(ConfigText(default=entry[NAME], fixed_size=False)), entry, NAME),
				getConfigListEntry("URL", NoSave(ConfigText(default=entry[URL], fixed_size=False)), entry, URL),
				getConfigListEntry(_("Show in calendar"), NoSave(ConfigSelection(choices=[("1", "1"), ("2", "2")], default=str(entry[CALENDAR]))), entry, CALENDAR),
				getConfigListEntry(""),
			]
		self["config"].setList(lines)
		self.showHelp()

	def showHelp(self):
		entry, field = self.current()
		text = ""
		if field == URL and "://" not in entry[URL]:
			text = _("not a valid URL!")
		elif field in (NAME, URL):
			text = _("Press OK to edit, press 1 to activate/deactivate")
		self["help"].setText(text)

	def switchActive(self, number=None):
		entry = self.current()[0]
		if entry:
			entry[ACTIVE] = not entry[ACTIVE]
			self.showList()

	def switchCalendar(self):
		entry, field = self.current()
		if field == CALENDAR:
			entry[CALENDAR] = 3 - entry[CALENDAR]
			self.showList()

	def delete(self):
		entry = self.current()[0]
		if entry:
			self.entries.remove(entry)
			self.showList()

	def newEntry(self):
		self.askText(["", "https://", True, 1], NAME)

	def editText(self):
		entry, field = self.current()
		if field in (NAME, URL):
			self.askText(entry, field)

	def askText(self, entry, field):
		def back(text):
			text = (text or "").strip()
			if not text:
				return
			if field == NAME:
				if any(x is not entry and x[NAME] == text for x in self.entries) or any(x in text for x in "=#/"):
					self.session.open(MessageBox, _("Name already exists or not allowed"), MessageBox.TYPE_ERROR)
					return
				if not entry[NAME]:
					self.entries.append(entry)
			entry[field] = text
			self.showList()

		self.session.openWithCallback(back, VirtualKeyBoard, title=_("Enter Text"), text=entry[field])

	def keyCancel(self):
		if self.entries == self.before:
			self.close(False)
		else:
			self.session.openWithCallback(self.cancelConfirmed, MessageBox, _("Really close without saving settings?"), MessageBox.TYPE_YESNO)

	def cancelConfirmed(self, answer):
		if answer:
			self.close(False)

	def keySave(self):
		entries = [x for x in self.entries if "://" in x[URL]]
		writeOnline(self.path, entries)
		files = {x[NAME]: x[CALENDAR] for x in entries if x[ACTIVE]}
		for entry in self.before + entries:  # the files of deleted, renamed and switched off calendars
			removeOnline(entry[NAME], self.folder, files.get(entry[NAME]))
		if entries == self.before:
			self.close(False)
		else:
			self["help"].setText(_("Please wait..."))
			self["actions"].setEnabled(False)
			inBackground(lambda loaded, errors: self.close(True), download, entries)
