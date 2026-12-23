# PYTHON IMPORTS
from base64 import b64decode
from datetime import date
from os import remove
from os.path import exists

# ENIGMA IMPORTS
from enigma import ePicLoad
from Components.ActionMap import ActionMap, HelpableActionMap
from Components.config import ConfigNumber, ConfigSequence, ConfigText, NoSave, getConfigListEntry
from Components.ConfigList import ConfigListScreen
from Components.Label import Label
from Components.Pixmap import Pixmap
from Components.Sources.List import List
from Screens.HelpMenu import HelpableScreen
from Screens.InfoBarGenerics import InfoBarNotifications
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard
from skin import parseColor

# PLUGIN IMPORTS
from . import _, loadSkin  # for localized messages
from .routines_vc import Card, readCards, writeCards
from .settings import Settings

try:
	from Plugins.Extensions.FritzCall import plugin as FritzCall
except ImportError:
	FritzCall = None


def dial(session, number):
	fritzbox = getattr(FritzCall, "fritzbox", None)
	if fritzbox and number:
		fritzbox.dial(number.replace(" ", ""))
		session.open(MessageBox, number, type=MessageBox.TYPE_INFO, timeout=10)
	elif number:
		session.open(MessageBox, _("no FritzCall installed"), type=MessageBox.TYPE_INFO)


class PFS_show_card7(Screen, InfoBarNotifications):
	ALLOW_SUSPEND = True

	def __init__(self, session, name=None, birthday=None, card=None):
		# card: a card of readCards(), or the name and the birthday (year, month, day) of an event
		self.skin = loadSkin("PFScard")
		self.card = card
		if card is None:
			self.card = next((x for x in readCards() if x.name().upper() == (name or "").strip().upper()), None)
		if self.card is None:
			self.card = Card()
			self.card.set("FN", (name or "").strip())
		self.birthday = self.card.birthday() or birthday
		Screen.__init__(self, session)
		self.skinName = "show_card7"
		InfoBarNotifications.__init__(self)
		self["tel_listlabel"] = List([])
		self["key_green"] = Label(_("New Card"))
		self["key_red"] = Label(_("Close"))
		self["key_yellow"] = Label(_("Edit"))
		self["key_blue"] = Label("")
		self["adr"] = Label("")
		self["mail"] = Label("")
		self["geb"] = Label("")
		self["bild"] = Pixmap()
		self["adr_background"] = Label()
		self["adr2_background"] = Label()
		self["Actions"] = ActionMap(["OkCancelActions", "DirectionActions", "ColorActions"], {
			"green": self.newCard,
			"blue": self.call,
			"red": self.close,
			"yellow": self.edit,
			"cancel": self.close,
			"ok": self.close,
		}, -2)
		self.picture = None
		self.picload = ePicLoad()
		self.picload.PictureData.get().append(self.showPicture)
		self.onLayoutFinish.append(self.showCard)
		self.onClose.append(self.cleanup)

	def showCard(self):
		card = self.card
		self.setTitle("PlanerFS " + _("business card") + f" - {card.name()}")
		address = [x for x in card.address("HOME") if x] or [x for x in card.address("WORK") if x]
		self["adr"].setText("\n".join(address) or _("No entry found in business cards"))
		self["mail"].setText(f"Mail:\n{card.text('EMAIL')}")
		birthday = self.birthday
		self["geb"].setText(_("Birthday") + ":\n" + (f"{birthday[2]:02d}.{birthday[1]:02d}.{birthday[0]:04d}" if birthday else ""))
		phones = [(x[0], x[1]) for x in card.phones() if x[1]]
		self["tel_listlabel"].style = "default" if FritzCall else "not selected"
		self["tel_listlabel"].setList(phones)
		self["key_blue"].setText(_("Call Number") if FritzCall and phones else "")
		self.cleanupPicture()
		self["bild"].hide()
		photo = card.photo()
		if photo:
			self.picture = f"/tmp/plfs_pic.{photo[0]}"
			try:
				with open(self.picture, "wb") as f:
					f.write(b64decode(photo[1]))
			except ValueError as err:
				print(f"[PlanerFS] picture of the card: {err}")
				return
			size = self["bild"].instance.size()
			self.picload.setPara([size.width(), size.height(), 1, 1, 0, 1, "#ff000000"])
			self.picload.startDecode(self.picture)

	def showPicture(self, picInfo=None):
		picture = self.picload.getData()
		if picture is not None:
			self["bild"].instance.setPixmap(picture)
			self["bild"].show()

	def edit(self):
		self.session.openWithCallback(self.edited, PFS_edit_cards, self.card, self.birthday)

	def newCard(self):
		self.session.openWithCallback(self.edited, PFS_edit_cards)

	def edited(self, card=None):
		if card:
			self.card = card
			self.birthday = card.birthday()
			self.showCard()

	def call(self):
		current = self["tel_listlabel"].getCurrent()
		if current:
			dial(self.session, current[1])

	def cleanupPicture(self):
		if self.picture and exists(self.picture):
			remove(self.picture)
		self.picture = None

	def cleanup(self):
		self.cleanupPicture()
		self.picload.PictureData.get().remove(self.showPicture)
		self.picload = None


class PFS_edit_cards(ConfigListScreen, Screen, InfoBarNotifications):
	ALLOW_SUSPEND = True

	def __init__(self, session, card=None, birthday=None):
		# closes with the saved card or None
		self.skin = loadSkin("PFSconf")
		self.card = card or Card()

		def text(value=""):
			return NoSave(ConfigText(default=value, fixed_size=False))

		self.name = text(self.card.text("FN"))
		self.designation = text(self.card.find("N")[1] if self.card.find("N") else "")
		self.mail = text(self.card.text("EMAIL"))
		self.addresses = {}
		for part in ("HOME", "WORK"):
			parts = self.card.address(part)
			self.addresses[part] = [text(parts[2]), text(parts[3]), text(parts[5]), text(parts[6])]  # street, city, zip code, country
		self.birthday = NoSave(ConfigSequence(seperator=".", limits=[(1, 31), (1, 12), (0, 3000)], default=list((birthday or self.card.birthday() or (0, 1, 1))[::-1])))
		phones = [x[2] for x in self.card.phones()]
		self.phones = []  # [(config element, property or None, header of a new one)]
		for part in ("HOME", "CELL", "WORK"):
			prop = next((x for x in phones if part in x[0].upper() and "FAX" not in x[0].upper()), None)
			if prop:
				phones.remove(prop)
			self.phones.append((prop, f"TEL;{part};VOICE"))
		self.phones += [(x, "TEL;VOICE") for x in (phones + [None, None])[:2]]
		self.phones = [(text(x[0][1] if x[0] else ""),) + x for x in self.phones]
		Screen.__init__(self, session)
		self.skinName = "PFSconf"
		InfoBarNotifications.__init__(self)
		self.extended = False
		ConfigListScreen.__init__(self, [], session=session)
		self["key_green"] = Label(_("save"))
		self["key_red"] = Label(_("cancel"))
		self["key_yellow"] = Label(_("extended"))
		self["key_blue"] = Label("")
		self["help"] = Label("")
		self["setupActions"] = ActionMap(["SetupActions", "ColorActions"], {
			"green": self.save,
			"blue": self.call,
			"red": self.cancel,
			"yellow": self.swapExtended,
			"cancel": self.cancel,
			"ok": self.editText,
		}, -2)
		self["config"].onSelectionChanged.append(self.showHelp)
		self.onClose.append(self.cleanup)
		self.setTitle(_("PlanerFS: ") + _("vCard - Edit"))
		self.showList()

	def cleanup(self):
		self["config"].onSelectionChanged.remove(self.showHelp)

	def showList(self):
		names = (_("Street"), _("City"), _("zip code"), _("Country"))
		phones = [x[0] for x in self.phones]
		entries = [(_("Name"), self.name), (_("Designation"), self.designation)]
		entries += zip(names, self.addresses["HOME"])
		entries += [(_("Email"), self.mail), (_("Birthday"), self.birthday), ("Tel. " + _("HOME"), phones[0]), ("Tel. " + _("MOBILE"), phones[1]), ("Tel. " + _("WORK"), phones[2])]
		if self.extended:
			entries += [(_("Tel.4 "), phones[3]), (_("Tel.5 "), phones[4])]
			entries += [(f"{name} (" + _("WORK") + ")", element) for name, element in zip(names, self.addresses["WORK"])]
		self["config"].setList([getConfigListEntry(*x) for x in entries])
		self["key_yellow"].setText(_("reduced") if self.extended else _("extended"))
		self.showHelp()

	def swapExtended(self):
		self.extended = not self.extended
		self.showList()

	def current(self):
		current = self["config"].getCurrent()
		return current[1] if current else None

	def showHelp(self):
		element = self.current()
		text = _("Press 'OK' for Virtual Keyboard")
		canCall = False
		if element is self.birthday:
			text = ""
		elif element in [x[0] for x in self.phones]:
			text = _("Edit Call-Number")
			canCall = bool(FritzCall and element.value)
			if canCall:
				text += "\n" + _("or\ncall the number with the blue key")
		self["key_blue"].setText(_("Call Number") if canCall else "")
		self["help"].setText(text)

	def call(self):
		element = self.current()
		if element in [x[0] for x in self.phones]:
			dial(self.session, element.value)

	def editText(self):
		element = self.current()
		if isinstance(element, ConfigText) and not isinstance(element, ConfigNumber):
			def back(text):
				if text is not None:
					element.value = text
					self["config"].invalidateCurrent()

			title = _("vCard - edit number") if element in [x[0] for x in self.phones] else _("vCard - edit text")
			self.session.openWithCallback(back, VirtualKeyBoard, title=title, text=element.value)

	def save(self):
		name = self.name.value.strip() or self.designation.value.strip()
		if not name:
			self.session.open(MessageBox, _("Name") + "?", type=MessageBox.TYPE_ERROR, timeout=5)
			return
		day, month, year = self.birthday.value
		try:
			birthday = date(year, month, day).isoformat() if year else ""
		except ValueError:
			self.session.open(MessageBox, _("Date Error"), type=MessageBox.TYPE_ERROR, timeout=5)
			return
		before = self.card.lines()
		card = self.card
		card.set("N", self.designation.value.strip() or name)
		card.set("FN", name)
		card.set("EMAIL", self.mail.value.strip(), "EMAIL;INTERNET")
		if birthday or card.birthday():
			card.set("BDAY", birthday)
		for part, elements in self.addresses.items():
			parts = card.address(part)
			new = parts[:2] + [elements[0].value, elements[1].value, parts[4], elements[2].value, elements[3].value]
			if new != parts:
				card.setAddress(part, new)
		for element, prop, header in self.phones:
			number = element.value.strip()
			if prop and number:
				prop[1] = number
			elif prop:
				card.props.remove(prop)
			elif number:
				card.props.append([header, number])
		cards = readCards()
		writeCards([x for x in cards if x.lines() != before] + [card])
		self.close(card)

	def cancel(self):
		self.close(None)


class PFS_show_card_List7(Screen, HelpableScreen, InfoBarNotifications):
	LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

	def __init__(self, session, fromCalendar=False):
		self.skin = loadSkin("PFScard_list")
		self.fromCalendar = fromCalendar
		colors = Settings().colors()
		self.normal = (parseColor(colors[10]), parseColor(colors[12]))
		self.selected = (parseColor("#000000"), parseColor("#C8EAFF"))
		self.letter = 0  # 0: all
		self.cards = readCards()
		Screen.__init__(self, session)
		self.skinName = "show_card_List7"
		HelpableScreen.__init__(self)
		InfoBarNotifications.__init__(self)
		self["name_listlabel"] = List([])
		self["filter_background"] = Label()
		self["key_green"] = Label(_("New Card"))
		self["key_red"] = Label(_("Delete"))
		self["key_yellow"] = Label(_("Edit"))
		self["key_blue"] = Label(_("Calendar"))
		for number, text in enumerate([_("All")] + list(self.LETTERS)):
			self[f"d{number}"] = Label(text)
		self["ColorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.delete, _("Delete business card of selected name")),
			"green": (self.newCard, _("Make new business card")),
			"yellow": (self.edit, _("Edit data of selected name")),
			"blue": (self.calendar, _("Open Calendar")),
		}, -2)
		self["OkCancelActions"] = HelpableActionMap(self, "OkCancelActions", {
			"cancel": (self.close, _("Close address book")),
			"ok": (self.showCard, _("Show business card of selected name")),
		}, -2)
		self["EPGSelectActions"] = HelpableActionMap(self, "EPGSelectActions", {
			"prevBouquet": (lambda: self.filter(-1), _("Filter - previous letter")),
			"nextBouquet": (lambda: self.filter(1), _("Filter - next letter")),
			"prevService": (lambda: self.filter(-1), _("Filter - previous letter")),
			"nextService": (lambda: self.filter(1), _("Filter - next letter")),
		}, -2)
		self.setTitle(_("PlanerFS address book"))
		self.onLayoutFinish.append(self.layoutFinished)

	def setColor(self, name, colors):
		self[name].instance.setForegroundColor(colors[0])
		self[name].instance.setBackgroundColor(colors[1])

	def layoutFinished(self):
		self.setColor("filter_background", self.normal)
		for number in range(len(self.LETTERS) + 1):
			self.setColor(f"d{number}", self.normal if number else self.selected)
		self.showList()

	def filter(self, step):
		self.setColor(f"d{self.letter}", self.normal)
		self.letter = (self.letter + step) % (len(self.LETTERS) + 1)
		self.setColor(f"d{self.letter}", self.selected)
		self.showList()

	def showList(self):
		letter = self.LETTERS[self.letter - 1].lower() if self.letter else ""
		index = self["name_listlabel"].getIndex() or 0
		cards = [(x.label(), x) for x in self.cards if x.sortName().startswith(letter)]
		self["name_listlabel"].setList(cards)
		if cards:
			self["name_listlabel"].setIndex(min(index, len(cards) - 1))

	def reload(self, *args):
		self.cards = readCards()
		self.showList()

	def current(self):
		current = self["name_listlabel"].getCurrent()
		return current[1] if current else None

	def showCard(self):
		if self.current():
			self.session.openWithCallback(self.reload, PFS_show_card7, card=self.current())

	def newCard(self):
		self.session.openWithCallback(self.reload, PFS_edit_cards)

	def edit(self):
		self.session.openWithCallback(self.reload, PFS_edit_cards, self.current())

	def delete(self):
		if self.current():
			self.session.openWithCallback(self.deleteConfirmed, MessageBox, f"{self.current().name()}\n\n" + _("Delete the selected card?"), MessageBox.TYPE_YESNO, default=False)

	def deleteConfirmed(self, answer=None):
		if answer:
			lines = self.current().lines()
			writeCards([x for x in readCards() if x.lines() != lines])
			self.reload()

	def calendar(self):
		if self.fromCalendar:
			self.close()
		else:
			from .PlanerFS import PlanerFS7
			self.session.open(PlanerFS7, True)
