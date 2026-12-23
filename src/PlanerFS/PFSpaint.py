# PYTHON IMPORTS
from datetime import date
from os.path import exists, join
from shutil import copyfile
from PIL import Image, ImageDraw, ImageFont

# ENIGMA IMPORTS
from Tools.Directories import SCOPE_FONTS, resolveFilename

# PLUGIN IMPORTS
from . import CONFIGPATH, PLUGINPATH
from .routines import shiftDays
from .settings import Settings, colorValue

PICTURE = "/tmp/mspFS%s.png"


def paintShifts(elements, shifts):
	# The shifts of the next days as a picture for LCD4Linux, those of today (1) and tomorrow (2) also as single pictures.
	sets = Settings().l4lSets()
	enabled, lcd, screen, top, size, width, height, distance, mode, left = sets[:10]
	days = shiftDays(shifts, date.today(), 20)
	for number, day in enumerate(days[:2], 1):
		name = f"{(day[1] or 'notext').replace('/', '_')}.png"
		files = [join(folder, x) for folder, x in ((join(CONFIGPATH, "Schichtpicons"), name), (join(PLUGINPATH, "schichtpicons"), name), (join(PLUGINPATH, "schichtpicons"), "err.png"))]
		copyfile(next(x for x in files if exists(x)), PICTURE % number)
	if enabled != "On":
		elements.delete("mspFS.png")
		elements.setRefresh()
		return
	image = shiftPicture(days, int(size), int(width), int(height), int(distance))
	image.save(PICTURE % "", "PNG")
	elements.add("mspFS.png", {"Typ": "pic", "Align": f"{left}%", "Pos": top, "File": PICTURE % "", "Size": str(image.width), "Screen": screen, "Lcd": lcd, "Mode": mode.replace(",", ""), "Transp": "True"})
	elements.setRefresh()


def shiftPicture(days, size, width, height, distance):
	# a row (or a column) of circles, as many as there is place for
	horizontal = width > height
	number = max(1, min(len(days), (max(width, height) - distance) // max(1, size + distance)))
	length = number * (size + distance) + distance
	image = Image.new("RGBA", (length, size + 2 * distance) if horizontal else (size + 2 * distance, length), (0, 0, 0, 0))
	draw = ImageDraw.Draw(image)
	fontfile = resolveFilename(SCOPE_FONTS, "nmsbd.ttf")
	for x in range(number):
		text = days[x][1][:3]
		color = colorValue(days[x][2])
		position = distance + x * (size + distance)
		left, top = (position, distance) if horizontal else (distance, position)
		draw.ellipse((left, top, left + size, top + size), outline="black", fill=(color >> 16 & 255, color >> 8 & 255, color & 255, 255))
		if text:
			fontsize = int(size * 0.8)
			font = ImageFont.truetype(fontfile, fontsize)
			while fontsize > 6 and font.getlength(text) > size * 0.8:
				fontsize -= 1
				font = ImageFont.truetype(fontfile, fontsize)
			draw.text((left + size / 2, top + size / 2), text, font=font, fill="black", anchor="mm")
	return image
