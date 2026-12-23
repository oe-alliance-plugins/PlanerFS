# PYTHON IMPORTS
from os.path import exists
from re import match, split, sub
from unicodedata import normalize

# PLUGIN IMPORTS
from . import VCFFILE, _  # for localized messages


def clean(text):
	return sub(r"\\([,;\\])", r"\1", sub(r"\\[nN]", ", ", text)).strip()


class Card:
	# The properties of a vCard as [header, value]. Those that the plugin does not know are kept as they are.
	def __init__(self, props=None):
		self.props = [["VERSION", "3.0"]] if props is None else props

	def kind(self, header):  # item1.TEL;TYPE=HOME -> TEL
		return header.split(";")[0].split(".")[-1].upper()

	def all(self, kind):
		return [x for x in self.props if self.kind(x[0]) == kind]

	def find(self, kind, part=""):
		for x in self.all(kind):
			if part in x[0].upper():
				return x
		return None

	def text(self, kind):
		prop = self.find(kind)
		return clean(prop[1]) if prop else ""

	def set(self, kind, value, header=None, part=""):
		prop = self.find(kind, part)
		if prop:
			if value:
				prop[1] = value
			else:
				self.props.remove(prop)
		elif value:
			self.props.append([header or kind, value])

	def name(self):
		return self.text("FN") or self.label()

	def label(self):  # N:Doe;John;;; -> Doe, John
		prop = self.find("N")
		parts = [clean(x) for x in split(r"(?<!\\);", prop[1])] if prop else []
		return ", ".join(x for x in parts if x) or self.text("FN")

	def sortName(self):  # without accents: an umlaut is in the list of its letter
		return "".join(x for x in normalize("NFKD", self.label().lower()) if x.isalnum() or x == " ")

	def address(self, part):  # 7 parts: post office box, extension, street, city, region, zip code, country
		prop = self.find("ADR", part)
		if prop is None and part == "HOME":
			prop = next((x for x in self.all("ADR") if "WORK" not in x[0].upper()), None)
		parts = [clean(x) for x in split(r"(?<!\\);", prop[1])] if prop else []
		return (parts + [""] * 7)[:7]

	def setAddress(self, part, parts):
		if part == "HOME" and self.find("ADR", part) is None:
			prop = next((x for x in self.all("ADR") if "WORK" not in x[0].upper()), None)
			if prop:
				prop[0] += ";HOME"
		self.set("ADR", ";".join(x.replace(";", "\\;") for x in parts) if any(parts) else "", f"ADR;{part}", part)

	def birthday(self):  # (year, month, day) or None
		found = match(r"(\d{4})-?(\d{1,2})-?(\d{1,2})", self.text("BDAY"))
		return tuple(int(x) for x in found.groups()) if found and int(found.group(1)) else None

	def phones(self):  # [(label, number, property)]
		phones = []
		for prop in self.all("TEL"):
			header = prop[0].upper()
			label = next((text for part, text in (("HOME", _("HOME")), ("CELL", _("MOBILE")), ("WORK", _("WORK"))) if part in header), f"Tel. {len(phones) + 1}")
			if "FAX" in header:
				label += " Fax"
			phones.append((label, clean(prop[1]), prop))
		return phones

	def photo(self):  # (file extension, base64 text) or None
		prop = self.find("PHOTO")
		if prop:
			head = f"{prop[0].lower()}{prop[1][:40].lower()}"
			for kind, extension in (("jpeg", "jpg"), ("jpg", "jpg"), ("png", "png"), ("bmp", "bmp")):
				if kind in head:
					return extension, prop[1].split("base64,")[-1]
		return None

	def lines(self):
		lines = ["BEGIN:VCARD"]
		for header, value in self.props:
			if self.kind(header) == "PHOTO":
				lines.append(f"{header}:")
				lines.extend(f" {value[x:x + 74]}" for x in range(0, len(value), 74))
				if self.find("VERSION") is None or self.text("VERSION") == "2.1":
					lines.append("")  # the end of a base64 text in vCard 2.1
			else:
				lines.append(f"{header}:{value}")
		return lines + ["END:VCARD"]


def readCards(path=VCFFILE):
	if not exists(path):
		return []
	with open(path, "rb") as f:
		data = f.read()
	try:
		text = data.decode("utf-8-sig")
	except UnicodeDecodeError:
		text = data.decode("latin-1")
	cards = []
	props = None
	for line in sub(r"\r?\n[ \t]", "", text).splitlines():
		if line.upper().startswith("BEGIN:VCARD"):
			props = []
		elif line.upper().startswith("END:VCARD"):
			if props:
				cards.append(Card(props))
			props = None
		elif props is not None and ":" in line:
			props.append(line.split(":", 1))
	return sorted(cards, key=Card.sortName)


def writeCards(cards):
	text = "".join(f"{line}\n" for card in cards for line in card.lines())
	with open(VCFFILE, "w", encoding="utf-8") as f:
		f.write(text)
