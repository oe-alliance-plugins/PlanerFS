# PYTHON IMPORTS
from ast import literal_eval
from configparser import ConfigParser, Error
from datetime import date, datetime
from os import replace
from os.path import exists, join

# PLUGIN IMPORTS
from . import CONFIGFILE, CONFIGPATH, _  # for localized messages

SECTION = "settings"
DEFAULTS = {
	"adr_menu": "1",
	"adr_on": "1",
	"akt_intv": "24",
	"altloesch": "365",
	"altloesch_on": "No",
	"autosync": "No",
	"bgr_skin": "1",
	"cal_menu": "1",
	"cals_dir": "/tmp/",
	"cat_color_list": "",
	"categories": "",
	"countdown": "",
	"dat_dir": CONFIGPATH,
	"doubles": "0",
	"doubles_in_startscreen": "",
	"erinn_ext": "1",
	"extern_color": "On",
	"ferien": "0",
	"holidays_in_startscreen": "Yes",
	"kalender_art": "Gregorian",
	"l4l_font": "40",
	"l4l_ges_file": "Yes",
	"l4l_ges_file_len": "200",
	"l4l_lcd": "1",
	"l4l_on": "Yes",
	"l4l_screen": "1",
	"l4l_sets": "",
	"l4lm_font": "60",
	"l_ferien": "0",
	"last_backup_path": "/",
	"m_dauer": "0",
	"m_radio_url": "",
	"m_sound": "None",
	"m_vol_max": "100",
	"m_vol_min": "10",
	"schicht_art": "0,0,0,",
	"schicht_col": "",
	"schicht_send_url": "",
	"sec_file": "none",
	"start_back": "no_l",
	"start_display_autohide": "0",
	"startanzeige2": "systemstart",
	"startscreen_plus": "True",
	"starttime": "None",
	"timer_on": "On",
	"timestartstandby": "No",
	"version": "",
	"vorschaum": "3",
	"z_liste": "0,1,0,1,1,0,0,0,0,0",
}
# categories 0-9, then the entries of PFScateg.COLORNAMES
COLORS = ("#00008B", "#D2691E", "#006400", "#696969", "#FFD700", "#000000", "#B22222", "#8B8878", "#CD0000", "#00868B", "#f0f8ff", "#ff4500",
	"#20343c4f", "#deb887", "#228B22", "#5F9EA0", "#DC143C", "#F0F8FF", "#EEC900", "#20343c4f", "#f0f8ff", "#000000", "#ffffff")
SHIFTCOLORS = {"F": "#008B45", "S": "#FFD700", "N": "#3A5FCD", "fr": "#858585"}
SHIFTCOLOR = "#858585"
L4LSETS = ("On", "1", "1", "0", "60", "100", "500", "10", "On", "0")  # on, lcd, screen, top, size, width, height, distance, mode, left


def colorValue(color):
	# eListbox takes 0 for "no color".
	try:
		return int(str(color).strip().lstrip("#"), 16) or 1
	except ValueError:
		return 1


def readConfig():
	parser = ConfigParser(interpolation=None, strict=False)
	try:
		parser.read(CONFIGFILE, encoding="utf-8")
	except (Error, OSError, UnicodeDecodeError) as err:
		print(f"[PlanerFS] settings can not be read: {err}")
	if not parser.has_section(SECTION):
		parser.add_section(SECTION)
	return parser


def saveSettings(values, remove=()):
	parser = readConfig()
	for key in remove:
		parser.remove_option(SECTION, key)
	for key, value in values.items():
		parser.set(SECTION, key, str(value))
	with open(CONFIGFILE + ".new", "w", encoding="utf-8") as f:
		parser.write(f)
	replace(CONFIGFILE + ".new", CONFIGFILE)


def fill(values, defaults):
	return values + list(defaults[len(values):])


class Settings(dict):
	# The values of the settings file as text, an empty one is the default.
	def __init__(self):
		dict.__init__(self, DEFAULTS)
		if exists(CONFIGFILE):
			self.update((key, value.strip()) for key, value in readConfig().items(SECTION) if value.strip())
		self["dat_dir"] = join(self["dat_dir"], "")

	def number(self, key):
		try:
			return int(self[key])
		except ValueError:
			return int(DEFAULTS[key])

	def colors(self):
		return fill([x.strip() for x in self["cat_color_list"].split(",") if x.strip()], COLORS)

	def categories(self):
		names = [x.strip() for x in self["categories"].split(",")]
		return names[:10] if len(names) > 9 else [_("None"), _("Birthday"), _("Holiday"), _("Anniversary"), _("Wedding day")] + [_("None")] * 5

	def ages(self):  # "1": the number of the years is shown for the category
		return fill(self["z_liste"].split(","), DEFAULTS["z_liste"].split(","))

	def shifts(self):  # calendar (0 = off), on the start screen, with description, name
		values = fill(self["schicht_art"].split(",", 3), ("0", "0", "0", ""))
		return tuple(int(x) if x.strip().isdigit() else 0 for x in values[:3]) + (values[3].strip() or _("Shift"),)

	def shiftColors(self):
		try:
			colors = literal_eval(self["schicht_col"])
		except (ValueError, SyntaxError):
			colors = None
		return {str(k): f"#{str(v).lstrip('#')}" for k, v in colors.items()} if isinstance(colors, dict) else dict(SHIFTCOLORS)

	def l4lSets(self):
		return fill([x for x in self["l4l_sets"].split(":") if x], L4LSETS)

	def countdown(self):  # (text, days) or None
		text, _separator, day = self["countdown"].rpartition(",")
		try:
			days = (datetime.strptime(day.strip(), "%d.%m.%Y").date() - date.today()).days
		except ValueError:
			return None
		return (text.strip().replace("pd", str(days)), days) if text.strip() and days > 0 else None
