# PYTHON IMPORTS
from os import listdir, remove
from os.path import dirname, exists, isdir, isfile, join
from shlex import quote
from shutil import copyfile

# ENIGMA IMPORTS
from Components.ActionMap import ActionMap, NumberActionMap
from Components.config import ConfigLocations
from Components.Sources.List import List
from Screens.Console import Console
from Screens.LocationBox import LocationBox
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen

# PLUGIN IMPORTS
from . import CONFIGPATH, ICSFILE, ICSFILE2, ICSNAME, ONLINETEXT, VCFFILE, _, __version__, loadSkin  # for localized messages
from .PFSimport import importCards, importEvents, readOnline
from .routines import calendarFiles, writeCalendar
from .settings import Settings, saveSettings


class PFSmenu(Screen):
	# closes with the value of the selected entry, entries: [(text, value)]
	def __init__(self, session, title, entries):
		self.skin = loadSkin("PFSmenulist")
		Screen.__init__(self, session)
		self.skinName = "menulist7"
		self["menulist"] = List([])
		self.setTitle("PlanerFS: " + title)
		self["actions"] = NumberActionMap(["OkCancelActions", "InputActions"], dict({str(x): self.keyNumber for x in range(1, 10)}, ok=self.keyOk, cancel=self.close), -1)
		self.entries = entries
		self.onLayoutFinish.append(self.showEntries)  # openATV scales only lists that are filled after the layout.

	def showEntries(self):
		self["menulist"].setList([(str(number) if number < 10 else " ", " " + text, value) for number, (text, value) in enumerate(self.entries, 1)])

	def keyNumber(self, number):
		if number <= self["menulist"].count():
			self["menulist"].setIndex(number - 1)
			self.keyOk()

	def keyOk(self):
		current = self["menulist"].getCurrent()
		if current:
			self.selected(current[2])

	def selected(self, value):
		self.close(value)


class PFS_filemenu7(PFSmenu):
	def __init__(self, session):
		self.settings = Settings()
		PFSmenu.__init__(self, session, _("File management"), self.actions())

	def actions(self):
		entries = [
			(_("Show list of all iCal-Files"), lambda: self.session.open(PFS_allfilelist)),
			(_("backup files and settings"), self.backup),
			(_("restore files and settings"), self.restore),
			(_("Delete external ics file"), self.deleteFile),
			(_("Copy ics file to the PlanerFS path"), self.copyIn),
			(_("Copy ics file from the PlanerFS path"), self.copyOut),
			(_("Import all events from an ics file"), lambda: self.importFile(".ics", importEvents, _("Import all data of an ics file"), _("There is no event in this file that is not over yet."))),
		]
		if self.settings.number("adr_on"):
			entries.append((_("Import all cards from a vcf file"), lambda: self.importFile(".vcf", importCards, _("Import all data of a vcf file"), _("There is no card in this file."))))
		if not exists(ICSFILE2):
			entries.append((_("make second calendar"), self.makeSecond))
		return entries

	def selected(self, value):
		value()

	def message(self, text, kind=MessageBox.TYPE_INFO):
		self.session.open(MessageBox, text, kind)

	def askPath(self, text, path, function):
		def back(path):
			if path:
				function(join(path, ""))

		self.session.openWithCallback(back, BackupLocationBox, text, path)

	def askFile(self, folder, ending, title, function, without=()):
		def back(path=None):
			if path:
				function(path)

		files = [(x, join(folder, x)) for x in sorted(listdir(folder)) if x.lower().endswith(ending) and join(folder, x) not in without] if isdir(folder) else []
		if files:
			self.session.openWithCallback(back, del_files7, title, files)
		else:
			self.message(_("There is no vcf file in this path!") if ending == ".vcf" else _("There is no ics file in this path!"))

	def run(self, function, *args):  # a full or missing medium must not stop the GUI
		try:
			return function(*args)
		except OSError as err:
			self.message(str(err), MessageBox.TYPE_ERROR)
			return None

	def makeSecond(self):
		self.run(writeCalendar, ICSFILE2, [], __version__)
		if exists(ICSFILE2):
			self.message(_("The second calendar was created. To see it, press the fast forward key in the calendar."))
			self.entries = self.actions()
			self.showEntries()

	def copyIn(self):
		title = _("Copy ics file to the PlanerFS path")
		self.askPath(_("Please select source path..."), "/tmp/", lambda folder: self.askFile(folder, ".ics", title, lambda path: self.copyFile(path, CONFIGPATH)))

	def copyOut(self):
		def chosen(path):
			self.askPath(_("Please select the target path..."), "/tmp/", lambda folder: self.copyFile(path, folder))

		self.askFile(CONFIGPATH, ".ics", _("Copy ics file from the PlanerFS path"), chosen)

	def copyFile(self, path, folder):
		target = join(folder, path.rsplit("/", 1)[-1])

		def answered(answer):
			if answer:
				self.run(copyfile, path, target)

		if exists(target):
			self.session.openWithCallback(answered, MessageBox, f"{target}\n\n" + _("Overwrite existing Settings and Files?"), type=MessageBox.TYPE_YESNO, default=False)
		else:
			answered(True)

	def importFile(self, ending, function, title, nothing):
		def chosen(path):
			result = self.run(function, path)
			if result is not None:
				self.message(_("Import completed successfully") if result else nothing)

		self.askPath(_("Please select source path..."), "/tmp/", lambda folder: self.askFile(folder, ending, title, chosen, (ICSFILE, VCFFILE)))

	def deleteFile(self):
		def chosen(path):
			def answered(answer):
				if answer:
					self.run(remove, path)

			text = _("Selected file:") + f"\n{path}\n\n" + _("Do you really want to delete this file?")
			self.session.openWithCallback(answered, MessageBox, text, MessageBox.TYPE_YESNO, default=False)

		self.askFile(CONFIGPATH, ".ics", _("Delete external ics file"), chosen, (join(CONFIGPATH, ICSNAME),))

	def backup(self):
		def chosen(folder):
			saveSettings({"last_backup_path": folder})
			path = folder + "ConfFS.tar.gz"

			def answered(answer):
				if answer:
					self.session.open(Console, _("Backup Files and Settings..."), [f"tar -C / -czvf {quote(path)} {quote(CONFIGPATH.strip('/'))}"])

			if isfile(path):
				self.session.openWithCallback(answered, MessageBox, _("Overwrite existing Backup?"), type=MessageBox.TYPE_YESNO)
			else:
				answered(True)

		self.askPath(_("Please select the backup path..."), Settings()["last_backup_path"], chosen)

	def restore(self):
		def chosen(folder):
			path = folder + "ConfFS.tar.gz"

			def answered(answer):
				if answer:
					self.session.open(Console, _("Restore Files and Settings..."), [f"tar -C / -xzvf {quote(path)}"])

			if isfile(path):
				self.session.openWithCallback(answered, MessageBox, _("Overwrite existing Settings and Files?"), type=MessageBox.TYPE_YESNO)
			else:
				self.message(_("File %s nonexistent.") % path, MessageBox.TYPE_ERROR)

		self.askPath(_("Please select the restore path..."), Settings()["last_backup_path"], chosen)


class BackupLocationBox(LocationBox):
	def __init__(self, session, text, path):
		inhibitDirs = ["/bin", "/boot", "/dev", "/lib", "/proc", "/sbin", "/sys", "/usr", "/var"]
		LocationBox.__init__(self, session, text=text, filename="", currDir=path, bookmarks=ConfigLocations(default=[path]), autoAdd=True, editDir=True, inhibitDirs=inhibitDirs)
		self.skinName = "LocationBox"


class del_files7(Screen):
	# closes with the path of the selected file, files: [(name, path)]
	def __init__(self, session, title, files):
		self.skin = loadSkin("PFSmenulist")
		Screen.__init__(self, session)
		self.skinName = "menulist7"
		self["menulist"] = List([])
		self["menulist"].style = "files"
		self.setTitle("PlanerFS: " + title)
		self["actions"] = ActionMap(["OkCancelActions"], {
			"ok": lambda: self.close(self["menulist"].getCurrent()[1]),
			"cancel": self.close,
		}, -1)
		self.files = files
		self.onLayoutFinish.append(self.showFiles)

	def showFiles(self):
		self["menulist"].setList(self.files)


class PFS_allfilelist(Screen):
	def __init__(self, session):
		self.skin = loadSkin("PFSmenulist")
		Screen.__init__(self, session)
		self.skinName = "menulist7"
		self["menulist"] = List([])
		self["menulist"].style = "files"
		self.setTitle("PlanerFS: " + _("Show list of all iCal-Files"))
		self["actions"] = ActionMap(["OkCancelActions"], {
			"ok": self.close,
			"cancel": self.close,
		}, -1)
		self.onLayoutFinish.append(self.showFiles)

	def showFiles(self):
		self["menulist"].setList(self.lines())

	def lines(self):
		settings = Settings()
		lines = []
		folder = None
		for path in calendarFiles(settings["dat_dir"], settings["cals_dir"], settings["sec_file"]):
			if dirname(path) != folder:
				folder = dirname(path)
				lines.append(_("in directory:") + f" >> {folder}/")
			lines.append("     " + path)
		for path in dict.fromkeys((join(settings["dat_dir"], "PlanerFS_online.txt"), ONLINETEXT)):
			if exists(path):
				lines.append(_("in online-file:") + f" >> {path}")
				for name, url, active, _calendar in readOnline(path):
					lines += [f"     {name}" + ("" if active else " (" + _("inactive") + ")"), f"        url: {url}"]
		return [("", x) for x in lines]
