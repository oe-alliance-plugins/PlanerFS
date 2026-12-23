# PYTHON IMPORTS
from datetime import datetime, timedelta
from os.path import join
from time import time

# ENIGMA IMPORTS
from enigma import eDVBVolumecontrol, eServiceReference, eTimer, iPlayableService
from Components.ActionMap import ActionMap
from Components.config import ConfigClock, ConfigInteger, NoSave, getConfigListEntry
from Components.ConfigList import ConfigListScreen
from Components.Label import Label
from Components.ServiceEventTracker import ServiceEventTracker
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen

# PLUGIN IMPORTS
from . import PLUGINPATH, _, loadSkin  # for localized messages


class PFS_show_we(Screen, ConfigListScreen):
	def __init__(self, session):
		self.skin = loadSkin("alarm")
		self.time = NoSave(ConfigClock(default=time()))
		self.volume = NoSave(ConfigInteger(default=30, limits=(0, 99)))
		Screen.__init__(self, session)
		self.skinName = "PFS_alarm_setup"
		self.setTitle("PlanerFS - " + _("alarm-clock"))
		ConfigListScreen.__init__(self, [getConfigListEntry(_("alarm time"), self.time), getConfigListEntry(_("max volume"), self.volume)], session=session)
		self["key_green"] = Label(_("Start"))
		self["key_red"] = Label(_("Cancel"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
			"ok": self.start,
			"green": self.start,
			"red": self.close,
			"cancel": self.close,
		}, -1)

	def start(self):
		now = datetime.now()
		alarm = now.replace(hour=self.time.value[0], minute=self.time.value[1], second=0, microsecond=0)
		if alarm <= now:
			alarm += timedelta(1)
		self.session.openWithCallback(self.back, PFS_alarm_clock, self.volume.value, int(alarm.timestamp() - now.timestamp()) + 1)

	def back(self, rang=False):
		if rang:
			self.close()


class PFS_alarm_clock(Screen):
	# waits for the alarm, closes with True if it was ringing
	def __init__(self, session, maxVolume, seconds):
		self.skin = loadSkin("alarmclock")
		self.maxVolume = maxVolume
		self.seconds = seconds
		self.ringing = False
		Screen.__init__(self, session)
		self.skinName = "PFS_alarm_clock"
		self["time"] = Label()
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
			"red": self.exit,
			"cancel": self.exit,
			"ok": self.info,
			"left": self.info,
			"right": self.info,
			"up": self.info,
			"down": self.info,
		}, -1)
		self.tracker = ServiceEventTracker(screen=self, eventmap={iPlayableService.evEOF: self.soundEnded})
		self.timer = eTimer()
		self.timer.callback.append(self.play)
		self.volumeTimer = eTimer()
		self.volumeTimer.callback.append(self.louder)
		self.onLayoutFinish.append(self.wait)
		self.onClose.append(self.cleanup)

	def wait(self):
		self["time"].hide()
		self.timer.startLongTimer(self.seconds)

	def info(self):
		self.session.open(MessageBox, _("The alarm clock is running - press EXIT to abort"), MessageBox.TYPE_INFO, timeout=5)

	def play(self):
		if not self.ringing:
			self.ringing = True
			self.oldService = self.session.nav.getCurrentlyPlayingServiceReference()
			self.oldVolume = eDVBVolumecontrol.getInstance().getVolume()
			self.louder()
		self["time"].setText(datetime.now().strftime("%H:%M"))
		self["time"].show()
		self.session.nav.playService(eServiceReference(4097, 0, join(PLUGINPATH, "PFSsound.mp3")))

	def louder(self):
		control = eDVBVolumecontrol.getInstance()
		volume = control.getVolume()
		if volume < self.maxVolume:
			control.setVolume(volume + 1, volume + 1)
			self.volumeTimer.startLongTimer(5)
		elif volume > self.maxVolume:
			control.setVolume(self.maxVolume, self.maxVolume)

	def soundEnded(self):
		if self.ringing:
			self.session.nav.playService(self.oldService)
			self.timer.startLongTimer(15)

	def exit(self):
		self.close(self.ringing)

	def cleanup(self):
		self.timer.stop()
		self.volumeTimer.stop()
		if self.ringing:
			self.session.nav.stopService()
			eDVBVolumecontrol.getInstance().setVolume(self.oldVolume, self.oldVolume)
			if self.oldService:
				self.session.nav.playService(self.oldService)
