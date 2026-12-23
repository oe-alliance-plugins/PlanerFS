# PYTHON IMPORTS
from gettext import bindtextdomain, dgettext, gettext, translation
from os.path import join

# ENIGMA IMPORTS
from enigma import getDesktop
from Components.Language import language
from Tools.Directories import resolveFilename, SCOPE_PLUGINS, SCOPE_SYSETC

# PLUGIN-GLOBALS
CONFIGPATH = resolveFilename(SCOPE_SYSETC, "ConfFS/")
CONFIGFILE = join(CONFIGPATH, "PlanerFS.conf")
PLUGINPATH = resolveFilename(SCOPE_PLUGINS, "Extensions/PlanerFS/")
ICSNAME = "PlanerFS.ics"
ICSNAME2 = "PlanerFS2.ics"
VCFNAME = "PlanerFS.vcf"
ICSFILE = join(CONFIGPATH, ICSNAME)
ICSFILE2 = join(CONFIGPATH, ICSNAME2)
VCFFILE = join(CONFIGPATH, VCFNAME)
ERRORLOG = "/tmp/PlanerFS-Errors.txt"
ONLINETEXT = join(CONFIGPATH, "PlanerFS_online.txt")

PluginLanguageDomain = "PlanerFS"


def localeInit():
	bindtextdomain(PluginLanguageDomain, join(PLUGINPATH, "locale"))


def pluginCatalog():
	# The plugin's own catalogue for the current language ({} without one); gettext caches the file.
	return getattr(translation(PluginLanguageDomain, join(PLUGINPATH, "locale"), fallback=True), "_catalog", {})


def _(txt):
	t = dgettext(PluginLanguageDomain, txt)
	if t == txt and txt not in pluginCatalog():
		# Only strings the plugin does not translate fall back to enigma2's catalogue: a translation
		# equal to the English text (German "Action") must not become enigma2's own one ("Aktion").
		t = gettext(txt)
	return t


def loadSkin(name):
	# read when a screen is opened, so another skin or resolution needs no restart of the GUI
	folder = "fHD" if getDesktop(0).size().width() > 1300 else "HD"
	with open(join(PLUGINPATH, "skin", folder, f"{name}.xml"), encoding="utf-8") as f:
		return f.read()


localeInit()
language.addCallback(localeInit)

__version__ = "10.1"
