# ENIGMA IMPORTS
from Components.ActionMap import ActionMap, HelpableActionMap
from Components.Input import Input
from Components.Label import Label
from Components.Sources.List import List
from Screens.ChoiceBox import ChoiceBox
from Screens.HelpMenu import HelpableScreen
from Screens.InputBox import InputBox
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard

# PLUGIN IMPORTS
from . import _, loadSkin  # for localized messages
from .settings import SHIFTCOLOR, Settings, colorValue, saveSettings

try:
	from Plugins.Extensions.LCD4linux.module import L4Lelement  # noqa: F401
	hasL4L = True
except Exception:
	hasL4L = False

pfscolor_list = ("#006400", "#BDB76B", "#556B2F", "#CAFF70", "#BCEE68", "#A2CD5A", "#6E8B3D", "#8FBC8F", "#C1FFC1",
"#B4EEB4", "#9BCD9B", "#698B69", "#228B22", "#ADFF2F", "#7CFC00", "#90EE90", "#20B2AA", "#32CD32", "#3CB371", "#00FA9A", "#F5FFFA", "#6B8E23", "#C0FF3E", "#B3EE3A", "#9ACD32",
"#698B22", "#98FB98", "#9AFF9A", "#7CCD7C", "#548B54", "#2E8B57", "#54FF9F", "#4EEE94", "#43CD80", "#00FF7F", "#00EE76", "#00CD66", "#008B45", "#7FFF00", "#76EE00", "#66CD00",
"#458B00", "#00FF00", "#00EE00", "#00CD00", "#008B00", "#F0E68C", "#FFF68F", "#EEE685", "#CDC673", "#8B864E", "#F0F8FF", "#8A2BE2", "#5F9EA0", "#98F5FF", "#8EE5EE", "#7AC5CD",
"#53868B", "#6495ED", "#00008B", "#008B8B", "#483D8B", "#00CED1", "#00BFFF", "#00B2EE", "#009ACD", "#00688B", "#1E90FF", "#1C86EE", "#1874CD", "#104E8B", "#ADD8E6", "#BFEFFF",
"#B2DFEE", "#9AC0CD", "#68838B", "#E0FFFF", "#D1EEEE", "#B4CDCD", "#7A8B8B", "#87CEFA", "#B0E2FF", "#A4D3EE", "#8DB6CD", "#607B8B", "#8470FF", "#B0C4DE", "#CAE1FF", "#BCD2EE",
"#A2B5CD", "#6E7B8B", "#66CDAA", "#0000CD", "#7B68EE", "#48D1CC", "#191970", "#000080", "#AFEEEE", "#BBFFFF", "#AEEEEE", "#96CDCD", "#668B8B", "#B0E0E6", "#4169E1", "#4876FF",
"#436EEE", "#3A5FCD", "#27408B", "#87CEEB", "#87CEFF", "#7EC0EE", "#6CA6CD", "#4A708B", "#6A5ACD", "#836FFF", "#7A67EE", "#6959CD", "#473C8B", "#4682B4", "#63B8FF", "#5CACEE",
"#4F94CD", "#36648B", "#7FFFD4", "#76EEC6", "#458B74", "#F0FFFF", "#E0EEEE", "#C1CDCD", "#838B8B", "#0000FF", "#0000EE", "#00FFFF", "#00EEEE", "#00CDCD", "#40E0D0", "#00F5FF",
"#00E5EE", "#00C5CD", "#00868B", "#8B008B", "#9932CC", "#BF3EFF", "#B23AEE", "#9A32CD", "#68228B", "#9400D3", "#FFF0F5", "#EEE0E5", "#CDC1C5", "#8B8386", "#BA55D3", "#E066FF",
"#D15FEE", "#B452CD", "#7A378B", "#9370DB", "#AB82FF", "#9F79EE", "#8968CD", "#5D478B", "#E6E6FA", "#FF00FF", "#EE00EE", "#CD00CD", "#B03060", "#FF34B3", "#EE30A7", "#CD2990",
"#8B1C62", "#DA70D6", "#FF83FA", "#EE7AE9", "#CD69C9", "#8B4789", "#DDA0DD", "#FFBBFF", "#EEAEEE", "#CD96CD", "#8B668B", "#A020F0", "#9B30FF", "#912CEE", "#7D26CD", "#551A8B",
"#D8BFD8", "#FFE1FF", "#EED2EE", "#CDB5CD", "#8B7B8B", "#EE82EE", "#8B0000", "#FF1493", "#EE1289", "#CD1076", "#8B0A50", "#FF69B4", "#FF6EB4", "#EE6AA7", "#CD6090", "#8B3A62",
"#CD5C5C", "#FF6A6A", "#EE6363", "#CD5555", "#8B3A3A", "#FFB6C1", "#FFAEB9", "#EEA2AD", "#CD8C95", "#8B5F65", "#C71585", "#FFE4E1", "#EED5D2", "#CDB7B5", "#8B7D7B", "#FF4500",
"#EE4000", "#CD3700", "#8B2500", "#DB7093", "#FF82AB", "#EE799F", "#CD6889", "#8B475D", "#D02090", "#FF3E96", "#EE3A8C", "#CD3278", "#8B2252", "#B22222", "#FF3030", "#EE2C2C",
"#CD2626", "#8B1A1A", "#FFC0CB", "#FFB5C5", "#EEA9B8", "#CD919E", "#8B636C", "#FF0000", "#EE0000", "#CD0000", "#FF6347", "#EE5C42", "#CD4F39", "#8B3626", "#FF8C00", "#FF7F00",
"#EE7600", "#CD6600", "#8B4500", "#E9967A", "#F08080", "#FFA07A", "#EE9572", "#CD8162", "#8B5742", "#FFDAB9", "#EECBAD", "#CDAF95", "#8B7765", "#FFE4C4", "#EED5B7", "#CDB79E",
"#8B7D6B", "#FF7F50", "#FF7256", "#EE6A50", "#CD5B45", "#8B3E2F", "#F0FFF0", "#E0EEE0", "#C1CDC1", "#838B83", "#FFA500", "#EE9A00", "#CD8500", "#8B5A00", "#FA8072", "#FF8C69",
"#EE8262", "#CD7054", "#8B4C39", "#A0522D", "#FF8247", "#EE7942", "#CD6839", "#8B4726", "#FFEBCD", "#D9D919", "#B8860B", "#FFB90F", "#EEAD0E", "#CD950C", "#8B6508", "#FFFACD", "#EEE9BF",
"#CDC9A5", "#8B8970", "#EEDD82", "#FFEC8B", "#EEDC82", "#CDBE70", "#8B814C", "#FAFAD2", "#FFFFE0", "#EEEED1", "#CDCDB4", "#8B8B7A", "#EEE8AA", "#FFEFD5", "#FFF8DC", "#EEE8CD",
"#CDC8B1", "#8B8878", "#FFD700", "#EEC900", "#CDAD00", "#8B7500", "#DAA520", "#FFC125", "#EEB422", "#CD9B1D", "#8B6914", "#FFE4B5", "#FFFF00", "#EEEE00", "#CDCD00", "#8B8B00",
"#BC8F8F", "#FFC1C1", "#EEB4B4", "#CD9B9B", "#8B6969", "#8B4513", "#F4A460", "#F5F5DC", "#A52A2A", "#FF4040", "#EE3B3B", "#CD3333", "#8B2323", "#DEB887", "#FFD39B", "#EEC591",
"#CDAA7D", "#8B7355", "#D2691E", "#FF7F24", "#EE7621", "#CD661D", "#CD853F", "#D2B48C", "#FFA54F", "#EE9A49", "#8B5A2B", "#2F4F4F", "#97FFFF", "#8DEEEE", "#79CDCD", "#528B8B",
"#696969", "#D3D3D3", "#778899", "#708090", "#C6E2FF", "#B9D3EE", "#9FB6CD", "#6C7B8B", "#BEBEBE", "#000000", "#030303", "#050505", "#080808", "#0A0A0A", "#0D0D0D", "#0F0F0F",
"#121212", "#141414", "#171717", "#1A1A1A", "#1C1C1C", "#1F1F1F", "#212121", "#242424", "#262626", "#292929", "#2B2B2B", "#2E2E2E", "#303030", "#333333", "#363636", "#383838",
"#3B3B3B", "#3D3D3D", "#404040", "#424242", "#454545", "#474747", "#4A4A4A", "#4D4D4D", "#4F4F4F", "#525252", "#545454", "#575757", "#595959", "#5C5C5C", "#5E5E5E", "#616161",
"#636363", "#666666", "#6B6B6B", "#6E6E6E", "#707070", "#737373", "#757575", "#787878", "#7A7A7A", "#7D7D7D", "#7F7F7F", "#828282", "#858585", "#878787", "#8A8A8A", "#8C8C8C",
"#8F8F8F", "#919191", "#949494", "#969696", "#999999", "#9C9C9C", "#9E9E9E", "#A1A1A1", "#A3A3A3", "#A6A6A6", "#A8A8A8", "#ABABAB", "#ADADAD", "#B0B0B0", "#B3B3B3", "#B5B5B5",
"#B8B8B8", "#BABABA", "#BDBDBD", "#BFBFBF", "#C2C2C2", "#C4C4C4", "#C7C7C7", "#C9C9C9", "#CCCCCC", "#CFCFCF", "#D1D1D1", "#D4D4D4", "#D6D6D6", "#D9D9D9", "#DBDBDB", "#DEDEDE",
"#E0E0E0", "#E3E3E3", "#E5E5E5", "#E8E8E8", "#EBEBEB", "#EDEDED", "#F0F0F0", "#F2F2F2", "#F5F5F5", "#F7F7F7", "#FAFAFA", "#FCFCFC", "#FFFFFF", "#FAEBD7", "#FFEFDB", "#EEDFCC",
"#CDC0B0", "#8B8378", "#FFFAF0", "#F8F8FF", "#FFDEAD", "#EECFA1", "#CDB38B", "#8B795E", "#FDF5E6", "#DCDCDC", "#FFFFF0", "#EEEEE0", "#CDCDC1", "#8B8B83", "#FAF0E6", "#FFF5EE",
"#EEE5DE", "#CDC5BF", "#8B8682", "#FFFAFA", "#EEE9E9", "#CDC9C9", "#8B8989", "#F5DEB3", "#FFE7BA", "#EED8AE", "#CDBA96", "#8B7E66", "#20343c4f", "#C6E0F3", "#5C3317", "#B5A642",
"#8C7853", "#D98719", "#B87333", "#DC143C", "#5C4033", "#A9A9A9", "#4A766E", "#871F78", "#8FBC8B", "#97694F", "#855E42", "#856363", "#F5CCCC", "#D19275", "#527F76", "#215E21",
"#4B0082", "#E9C2A6", "#E47833", "#EAEAAE", "#9370D8", "#A68064", "#23238E", "#4E4EFF", "#FF6EC7", "#00009C", "#EBC79E", "#CFB53B", "#D87093", "#D9D9F3", "#5959AB", "#8C1717",
"#6B4226", "#FF1CAE", "#38B0DE", "#CDCDCD",)


class color_select(Screen):
	# closes with the selected color or None
	def __init__(self, session, color, title, dayColor="#ffffff", holidayColor="#ff0000"):
		self.skin = loadSkin("PFScatset")
		Screen.__init__(self, session)
		self.skinName = "PFS_categorie_conf5"
		self["catmenu"] = List([])
		self["catmenu"].style = "colorsx"
		for key in ("key_red", "key_green", "key_yellow", "key_blue"):
			self[key] = Label()
		self.index = 0
		self.lines = []
		for index, x in enumerate(pfscolor_list):
			value = colorValue(x)
			current = value == colorValue(color)
			if current:
				self.index = index
			self.lines.append((" >> " if current else " ", " << " if current else " ", value, value, x, colorValue(dayColor), colorValue(holidayColor), _("calendar days"), _("calendar holiday")))
		self.setTitle(_("Select Color for: ") + title)
		self["actions"] = ActionMap(["OkCancelActions"], {
			"ok": lambda: self.close(self["catmenu"].getCurrent()[4]),
			"cancel": lambda: self.close(None),
		}, -1)
		self.onLayoutFinish.append(self.showColors)

	def showColors(self):
		self["catmenu"].setList(self.lines)
		self["catmenu"].setIndex(self.index)


class PFS_categorie_conf7(Screen, HelpableScreen):
	# the names and colors of the categories and the other colors, closes with True if they were changed
	def __init__(self, session):
		self.skin = loadSkin("PFScatset")
		settings = Settings()
		self.ages = settings.ages()
		self.colors = settings.colors()
		self.names = settings.categories() + [_("calendar days"), _("calendar holiday"), _("calendar background"), _("calendar event"), _("calendar today background"), _("list inactive"),
			_("list anniversaries"), _("list text"), _("list heading"), _("startscreen background"), _("startscreen text"), _("calendar week background"), _("calendar week text")]
		self.before = (self.ages[:], self.colors[:], self.names[:])
		Screen.__init__(self, session)
		self.skinName = "PFS_categorie_conf5"
		HelpableScreen.__init__(self)
		self.setTitle(_("Edit colors and categories"))
		self["catmenu"] = List([])
		self["key_green"] = Label(_("Save"))
		self["key_red"] = Label(_("Cancel"))
		self["key_yellow"] = Label(_("Years"))
		self["key_blue"] = Label(_("Color"))
		self["OkCancelActions"] = HelpableActionMap(self, "OkCancelActions", {
			"cancel": (self.cancel, _("Cancel")),
			"ok": (self.editName, _("Edit text for category")),
		})
		self["ColorActions"] = HelpableActionMap(self, "ColorActions", {
			"green": (self.save, _("Save and exit")),
			"red": (self.cancel, _("Cancel")),
			"yellow": (self.toggleAge, _("Toggle number of years")),
			"blue": (self.selectColor, _("Open color list")),
		})
		self.onLayoutFinish.append(self.showList)

	def showList(self):
		colors = [colorValue(x) for x in self.colors]
		lines = []
		for number, name in enumerate(self.names):
			text, background = colors[10], colors[12]
			if number < 10:
				age = _("Number of years") if self.ages[number] == "1" else _("No number of years")
				name = _("Category") + f": {name}, {age}"
				background = colors[number]
			elif number in (13, 14):  # days with an event, today
				background = colors[number]
			elif number in (19, 20):  # start screen
				text, background = colors[20], colors[19]
			elif number in (21, 22):  # weeks
				text, background = colors[22], colors[21]
			elif number != 12:
				text = colors[number]
			lines.append((" text", name, text, background))
		index = self["catmenu"].getIndex() or 0
		self["catmenu"].setList(lines)
		self["catmenu"].setIndex(index)

	def selectColor(self):
		index = self["catmenu"].getIndex()

		def back(color):
			if color:
				self.colors[index] = color
				self.showList()

		self.session.openWithCallback(back, color_select, self.colors[index], self.names[index], self.colors[10], self.colors[11])

	def editName(self):
		index = self["catmenu"].getIndex()

		def back(text):
			if text and text.strip():
				self.names[index] = text.replace(",", " ").strip()  # The names are separated with a comma.
				self.showList()

		if index < 10:
			self.session.openWithCallback(back, VirtualKeyBoard, title=_("Edit text for category"), text=self.names[index])

	def toggleAge(self):
		index = self["catmenu"].getIndex()
		if index < 10:
			self.ages[index] = "0" if self.ages[index] == "1" else "1"
			self.showList()

	def save(self):
		changed = (self.ages, self.colors, self.names) != self.before
		if changed:
			saveSettings({"categories": ",".join(self.names[:10]), "cat_color_list": ",".join(self.colors), "z_liste": ",".join(self.ages)})
		self.close(changed)

	def cancel(self):
		self.close(False)


class schicht_conf(Screen, HelpableScreen):
	# the names and colors of the shifts and their picture for LCD4Linux, closes with True if they were saved
	def __init__(self, session):
		self.skin = loadSkin("PFScatset")
		settings = Settings()
		self.colors = settings.shiftColors()
		self.colors.setdefault(_("without text"), SHIFTCOLOR)
		if settings.shifts()[2]:
			self.colors.setdefault(_("If description"), SHIFTCOLOR)
		else:
			self.colors.pop(_("If description"), None)
		self.sets = settings.l4lSets()
		Screen.__init__(self, session)
		self.skinName = "PFS_categorie_conf5"
		HelpableScreen.__init__(self)
		self.setTitle(_("Shift settings"))
		self["catmenu"] = List([])
		self["catmenu"].style = "schicht"
		self["key_green"] = Label(_("Save"))
		self["key_red"] = Label(_("Cancel"))
		self["key_yellow"] = Label(_("delete"))
		self["key_blue"] = Label(_("New"))
		self["OkCancelActions"] = HelpableActionMap(self, "OkCancelActions", {
			"cancel": (self.cancel, _("Cancel")),
			"ok": (self.edit, _("Edit selected option")),
		})
		self["ColorActions"] = HelpableActionMap(self, "ColorActions", {
			"green": (self.save, _("Save and exit")),
			"red": (self.cancel, _("Cancel")),
			"yellow": (self.deleteShift, _("delete shift entry")),
			"blue": (self.newShift, _("Make new entry")),
		})
		self["catmenu"].onSelectionChanged.append(self.showKeys)
		self.onClose.append(self.cleanup)
		self.onLayoutFinish.append(self.showList)

	def cleanup(self):
		self["catmenu"].onSelectionChanged.remove(self.showKeys)

	def showList(self):
		# (text, value, text color, background, name of a shift, option of the picture)
		white = 0xffffff
		lines = [(" >> " + _("Shift colors:"), "", white, None, None, None)]
		lines += [(name, "", white, colorValue(color), name, None) for name, color in self.colors.items()]
		if hasL4L:
			def number(index, text, title):
				return text, self.sets[index], white, None, None, (index, title, None)

			def choice(index, text, title, values):
				return text, next((x[0] for x in values if x[1] == self.sets[index]), self.sets[index]), white, None, None, (index, title, values)

			modes = [(x, x) for x in ("On", "Idle", "Media", "On,Media", "Idle,Media", "On,Idle", "On,Idle,Media")]
			lines += [
				(" ", "", white, None, None, None),
				(_(" >> LCD4Linux picture:"), "", white, None, None, None),
				choice(0, _("Show in LCD"), _("Show on LCD"), [(_("activate"), "On"), (_("deactivate"), "Off")]),
				choice(1, _("LCD"), _("Select the LCD"), [(f"LCD {x}", str(x)) for x in (1, 2, 3)]),
				number(2, _("Screen"), _("Set number for screen")),
				choice(8, _("Mode"), _("Select the Mode(s)"), modes),
				number(5, _("Total width"), _("Set total width")),
				number(6, _("Total height"), _("Set total height")),
				number(3, _("Distance from top (pixel)"), _("Set Distance from top in pixel")),
				number(9, _("Distance from left (%)"), _("Set Distance from left (%)")),
				number(4, _("Size for a single"), _("Set Size for a single")),
				number(7, _("distance between"), _("Set distance between")),
			]
		index = self["catmenu"].getIndex() or 0
		self["catmenu"].setList(lines)
		self["catmenu"].setIndex(min(index, len(lines) - 1))
		self.showKeys()

	def showKeys(self):
		current = self["catmenu"].getCurrent()
		self["key_yellow"].setText(_("delete") if current and current[4] else "")

	def edit(self):
		current = self["catmenu"].getCurrent()
		name, option = current[4], current[5]
		if name:
			def colorSelected(color):
				if color:
					self.colors[name] = color
					self.showList()

			self.session.openWithCallback(colorSelected, color_select, self.colors[name], name)
		elif option:
			index, title, values = option

			def back(value):
				value = value[1] if isinstance(value, tuple) else (value or "").strip()
				if value and (values or value.isdigit()):
					self.sets[index] = value
					self.showList()

			if values:
				self.session.openWithCallback(back, ChoiceBox, title=title, list=values)
			else:
				self.session.openWithCallback(back, InputBox, title=title, text=self.sets[index], maxSize=False, type=Input.NUMBER)

	def deleteShift(self):
		name = self["catmenu"].getCurrent()[4]
		if name:
			del self.colors[name]
			self.showList()

	def newShift(self):
		def back(name):
			name = (name or "").strip()
			if name in self.colors:
				self.session.open(MessageBox, _("entry already exists"), type=MessageBox.TYPE_ERROR)
			elif name:
				self.colors[name] = SHIFTCOLOR
				self.showList()

		self.session.openWithCallback(back, VirtualKeyBoard, title=_("New entry"), text="")

	def save(self):
		values = {"schicht_col": self.colors}
		if hasL4L:
			values["l4l_sets"] = ":".join(self.sets)
		saveSettings(values)
		self.close(True)

	def cancel(self):
		self.close(False)
