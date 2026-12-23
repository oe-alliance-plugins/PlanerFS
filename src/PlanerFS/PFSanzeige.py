# PYTHON IMPORTS
from datetime import date
from os.path import join

# ENIGMA IMPORTS
from enigma import eDVBVolumecontrol, eServiceReference, eTimer, iPlayableService
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.ServiceEventTracker import ServiceEventTracker
from Components.Sources.List import List
from Components.VolumeControl import VolumeControl
from Screens.InfoBarGenerics import InfoBarNotifications
from Screens.Screen import Screen
from skin import parseColor

# PLUGIN IMPORTS
from . import PLUGINPATH, _, loadSkin  # for localized messages
from .routines import dayName, shortDays
from .settings import Settings, colorValue
from .termin import overview

try:
	from Plugins.Extensions.LCD4linux.module import L4Lelement
	MyElements = L4Lelement()
except Exception:
	MyElements = None


class Timermeldung(Screen, InfoBarNotifications):
	ALLOW_SUSPEND = True

	def __init__(self, session, text="", duration=0, sound=None, volume=(10, 100), url=None):
		self.skin = loadSkin("timermeldung")
		Screen.__init__(self, session)
		self.skinName = "Timermeldung"
		InfoBarNotifications.__init__(self)
		self.maxVolume = volume[1]
		self["text1"] = Label(_("radio alarm Clock") if sound == "radio" else _("Event is due!"))
		self["text2"] = Label(text)
		self["actions"] = ActionMap(["OkCancelActions", "GlobalActions"], {
			"ok": self.okPressed,
			"cancel": self.okPressed,
			"volumeDown": self.volumeDown,
			"volumeUp": self.volumeUp,
		})
		self.setTitle("PlanerFS\n" + _("Timer message!"))
		self.closeTimer = eTimer()
		self.closeTimer.callback.append(self.close)
		self.replayTimer = eTimer()
		self.replayTimer.callback.append(self.play)
		self.volumeTimer = eTimer()
		self.volumeTimer.callback.append(self.louder)
		if duration > 0:
			self.closeTimer.startLongTimer(duration)
		self.hasSound = sound in ("AUDIO", "radio")
		if self.hasSound:
			self.sound = url if sound == "radio" and url else join(PLUGINPATH, "PFSsound.mp3")
			control = eDVBVolumecontrol.getInstance()
			self.oldVolume = control.getVolume()
			control.setVolume(volume[0], volume[0])
			self.oldService = session.nav.getCurrentlyPlayingServiceReference()
			if sound == "AUDIO":
				self.tracker = ServiceEventTracker(screen=self, eventmap={iPlayableService.evEOF: self.soundEnded})
			self.onLayoutFinish.append(self.play)
			self.volumeTimer.startLongTimer(20)
		self.onClose.append(self.cleanup)

	def okPressed(self):  # the first press keeps the volume, the second one closes
		if self.volumeTimer.isActive():
			self.volumeTimer.stop()
		else:
			self.close()

	def volumeDown(self):
		self.volumeTimer.stop()
		VolumeControl.instance.volDown()

	def volumeUp(self):
		self.volumeTimer.stop()
		VolumeControl.instance.volUp()

	def louder(self):
		if eDVBVolumecontrol.getInstance().getVolume() < self.maxVolume:
			VolumeControl.instance.volUp()
			self.volumeTimer.startLongTimer(20)

	def play(self):
		self.session.nav.playService(eServiceReference(4097, 0, self.sound))

	def soundEnded(self):
		self.session.nav.playService(self.oldService)
		self.replayTimer.startLongTimer(15)

	def cleanup(self):
		for timer in (self.closeTimer, self.replayTimer, self.volumeTimer):
			timer.stop()
		if MyElements:
			MyElements.setScreen("0", "1")
			for name in ("plFS.07.wait1", "plFS.08.box1", "plFS.09.txt1"):
				MyElements.delete(name)
		if self.hasSound:
			self.session.nav.stopService()
			eDVBVolumecontrol.getInstance().setVolume(self.oldVolume, self.oldVolume)
			if self.oldService:
				self.session.nav.playService(self.oldService)


class startscreen8(Screen, InfoBarNotifications):
	ALLOW_SUSPEND = True
	LINES = 20

	def __init__(self, session, events, version):
		self.skin = loadSkin("startscreen")
		self.settings = Settings()
		self.events = events
		Screen.__init__(self, session)
		self.skinName = "startscreen8"
		InfoBarNotifications.__init__(self)
		self["listlabel"] = List([])
		self["titel"] = Label(_("Upcoming calendar events"))
		self["version"] = Label(version)
		self["greentext"] = Label(_("OK"))
		self["yellowtext"] = Label(_("Calendar"))
		self["countdown"] = Label()
		today = date.today()
		self["dat1"] = Label(f"{dayName(today)}, {today.strftime('%d.%m.%Y')}")
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
			"ok": self.exit,
			"cancel": self.exit,
			"green": self.exit,
			"yellow": self.calendar,
		})
		self.closeTimer = eTimer()
		self.closeTimer.callback.append(self.exit)
		self.onLayoutFinish.append(self.showList)
		self.onClose.append(self.closeTimer.stop)
		self.setTitle("PlanerFS - " + _("Date display"))

	def showList(self):
		settings = self.settings
		if settings.number("start_display_autohide"):
			self.closeTimer.startLongTimer(settings.number("start_display_autohide"))
		colors = settings.colors()
		countdown = settings.countdown()
		if countdown:
			self["countdown"].setText(countdown[0])
			self["countdown"].instance.setBackgroundColor(parseColor(colors[12]))
			self["countdown"].show()
		else:
			self["countdown"].hide()
		holidayColor, inactive, anniversary, heading, background, normal = (colorValue(colors[x]) for x in (11, 15, 16, 18, 19, 20))
		repeats = settings["doubles_in_startscreen"] or ("all" if settings.number("doubles") else "No")
		today, anniversaries, coming = overview(self.events, settings, repeats, self.LINES)

		def text(entry):
			x = entry.event
			if x[12]:
				clock = f"- {x[12].strftime('%d.%m.')} "
			else:
				clock = f"{x[6][2]}{x[6][0]:02d}:{x[6][1]:02d} " if x[6][0] + x[6][1] else ""
			return f"{clock}{x[1]}" + (f" ({entry.age})" if entry.age > 0 else "")

		def color(entry):
			if entry.holiday:
				return holidayColor
			return anniversary if entry.age > 0 and entry.age % 5 == 0 else normal

		def section(title, entries, empty):
			lines = [("  " + title, "", "", heading, background)]
			return lines + ([("     " + text(x), "", "", color(x), background) for x in entries] or [("     " + empty, "", "", inactive, background)])

		lines = section(_("Events for today") + ":", today, _("No Events registered for today"))
		lines += section(_("Anniversaries today:"), anniversaries, _("No anniversary registered for today"))
		lines += [("", "", "", background, background), ("  " + _("Next events:"), "", "", heading, background)]
		days = shortDays()
		for entry in coming:
			day = entry.event[9]
			lines.append((f"     {days[day.weekday()]}, {day.strftime('%d.%m.')}", text(entry), "", color(entry), background))
		lines += [("", "", "", normal, background)] * (self.LINES - len(lines))
		if settings["start_back"] == "lines":
			self["listlabel"].style = "lines"
		self["listlabel"].setList(lines[:self.LINES] + [("", "", "", normal, background)])  # The headings are lines too, the empty one fills the rest.

	def calendar(self):
		self.close(self.session, True)

	def exit(self):
		self.close(None)
