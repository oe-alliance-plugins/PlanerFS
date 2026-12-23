# PYTHON IMPORTS
from os import unlink
from os.path import exists
from time import time

# ENIGMA IMPORTS
from enigma import eActionMap, eTimer
from Screens import Standby
from Screens.MessageBox import MessageBox
from Tools import Notifications

# PLUGIN IMPORTS
from . import _  # for localized messages
from .routines import oneLine
from .settings import Settings

try:
	from Plugins.Extensions.LCD4linux.module import L4Lelement
	MyElements = L4Lelement()
except Exception:
	MyElements = None

MISSED = "/tmp/plfst1"
KEY_OK = 352


class Timer_dats:
	# waits for the next reminder
	def __init__(self):
		self.session = None
		self.timer = eTimer()
		self.timer.callback.append(self.showReminder)
		self.reminders = []
		self.current = None
		self.waitsForKey = False

	def startTimer(self, session, reminders):
		self.timer.stop()
		self.session = session
		self.reminders = sorted((x for x in reminders if x[10] > time()), key=lambda x: x[10])
		self.next()

	def next(self):
		if self.reminders:
			self.current = self.reminders.pop(0)
			self.timer.startLongTimer(max(1, int(self.current[10] - time())))

	def showReminder(self):
		from .PFSanzeige import Timermeldung  # not at every start of the receiver
		text, sound, active, volume, url, duration = (self.current[x] for x in (1, 4, 5, 6, 7, 11))
		self.showLCD(text)
		if Standby.inStandby is None:
			self.session.open(Timermeldung, text, duration, sound, volume, url)
		elif active in ("sb", "dsb"):
			Standby.inStandby.Power()
			Notifications.AddNotification(Timermeldung, text, duration, sound, volume, url)
		else:
			if not exists(MISSED):
				Standby.inStandby.onHide.append(self.showMissed)
			with open(MISSED, "a", encoding="utf-8") as f:
				f.write(oneLine(text) + "\n")
		self.next()

	def showLCD(self, text):
		settings = Settings()
		if MyElements is None or settings["l4l_on"] != "Yes":
			return
		lcd = settings["l4l_lcd"]
		screen = settings["l4l_screen"]
		size = MyElements.getResolution(lcd)
		place = {"Screen": screen, "Mode": "OnMediaIdle", "Lcd": lcd}
		MyElements.add("plFS.07.wait1", {"Typ": "wait", "Lcd": lcd})
		MyElements.add("plFS.08.box1", dict(place, Typ="box", PosX=0, PosY=0, Color="red", Fill=True, Width=size[0], Height=size[1]))
		MyElements.add("plFS.09.txt1", dict(place, Typ="txt", Text=_("Timer message") + f"\n\n{text}", Pos=30, Size=settings["l4lm_font"], Lines=3))
		MyElements.setScreen(screen, lcd)
		if Standby.inStandby and not self.waitsForKey:  # the message is only on the LCD, OK removes it
			self.waitsForKey = True
			eActionMap.getInstance().bindAction("", -0x7FFFFFFF, self.keyPressed)

	def keyPressed(self, key, flag):
		if key == KEY_OK:
			eActionMap.getInstance().unbindAction("", self.keyPressed)
			self.waitsForKey = False
			for name in ("plFS.07.wait1", "plFS.08.box1", "plFS.09.txt1"):
				MyElements.delete(name)
			MyElements.setScreen("0", "1")
		return 0

	def showMissed(self):
		if exists(MISSED):
			with open(MISSED, encoding="utf-8") as f:
				text = _("Missed reminders:") + "\n\n" + f.read()
			unlink(MISSED)
			Notifications.AddNotification(MessageBox, text, type=MessageBox.TYPE_INFO)
