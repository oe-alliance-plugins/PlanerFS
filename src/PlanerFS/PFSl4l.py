# PYTHON IMPORTS
from datetime import date

# PLUGIN IMPORTS
from . import _  # for localized messages
from .routines import dayName, monthName, shortDays
from .settings import Settings
from .termin import overview

TEXTFILE = "/tmp/plfs_ges"
LINES = 20


class PFS_l4l:
	# writes the coming events on the display of LCD4Linux
	def __init__(self, elements, events, height):
		settings = Settings()
		self.elements = elements
		self.place = {"Typ": "txt", "Screen": settings["l4l_screen"], "Lcd": settings["l4l_lcd"], "Mode": "OnMediaIdle"}
		font = settings.number("l4l_font")
		small = int(font * 5 / 6)
		today, anniversaries, coming = overview(events, settings, "all" if settings.number("doubles") else "No", LINES)
		for number in range(LINES + 10):
			for name in ("01", "02", "03", "05"):
				elements.delete(f"PLFSlist.{name}.txt{number}")
		countdown = settings.countdown()
		if countdown:
			height -= (font + 10) * 2
		day = date.today()
		lines = []  # (text, color, heading, entry of a coming event)
		if today:
			lines.append((f"{dayName(day)}, {day.day:02d}. {monthName(day.month)} {day.year}", "yellow", True, None))
			lines += [(self.text(x), self.color(x), False, None) for x in today]
		else:
			lines.append(("-- " + _("No Events registered for today") + " --", "grey", False, None))
		if anniversaries:
			lines.append((_("Anniversaries today:"), "yellow", True, None))
			lines += [(self.text(x), self.color(x), False, None) for x in anniversaries]
		else:
			lines.append(("-- " + _("No anniversary registered for today") + " --", "grey", False, None))
		lines.append((_("Next events:"), "yellow", True, None))
		lines += [(self.text(x), self.color(x), False, x) for x in coming]
		if settings["l4l_ges_file"].lower() in ("yes", "on"):
			length = settings.number("l4l_ges_file_len")
			with open(TEXTFILE, "w", encoding="utf-8") as f:
				f.write("".join(f"{x[0][:length]}\n" for x in lines if not x[2]))
		position = 0
		lastDay = None
		days = shortDays()
		for number, (text, color, heading, entry) in enumerate(lines[:LINES]):
			if position >= height:
				break
			if heading:
				position += 10
			if entry:
				day = entry.event[9]
				if day.date() != lastDay:  # the day is only written once
					lastDay = day.date()
					self.add(f"PLFSlist.01.txt{number}", days[day.weekday()], position, font, "tomato" if day.weekday() == 6 else "white", "1%")
					self.add(f"PLFSlist.02.txt{number}", day.strftime("%d.%m."), position, font, "white", font * 2 + 5)
			self.add(f"PLFSlist.03.txt{number}", text, position, small if heading else font, color, font * 6 if entry else 40 if heading else 20)
			position += small if heading else font
		if countdown:
			self.add("PLFSlist.05.txt0", countdown[0], position + 20, font, "yellow", "18%")
		elements.setRefresh()

	def add(self, name, text, position, size, color, align):
		self.elements.add(name, dict(self.place, Text=text, Pos=str(position), Size=str(size), Color=color, Align=str(align)))

	def text(self, entry):
		x = entry.event
		clock = f"{x[6][0]:02d}:{x[6][1]:02d} " if x[6][0] + x[6][1] else ""
		age = ""
		if entry.age > 0:
			age = f", {entry.age}" if entry.category in x[1] else f", {entry.category}, {entry.age}"
		return clock + x[1] + age

	def color(self, entry):
		if entry.holiday:
			return "tomato"
		return "red" if entry.age > 0 and entry.age % 5 == 0 else "white"


class l4l_export:
	# for other plugins: (date, title, category, description, time, description, age)
	def __init__(self, monate=None):
		from .plugin import plfs_list
		self.planerfs_liste = [(x[9], x[1], x[2], x[5], x[6], x[5], x[8]) for x in plfs_list]
