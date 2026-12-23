The events of PlanerFS for other plugins

	from Plugins.Extensions.PlanerFS.PFShmexp import hm_exp
	files = hm_exp().get_calfiles()
	dates, timers = hm_exp().get_caldates()

Parameters
	get_caldates() -> until the end of the next month, all files
	get_caldates(3) -> 3 months, all files
	get_caldates(2, "/mypath/my_file.ics") -> 2 months, this file

files
	(name, path of the ics file), the name of the floating holidays is "Feiertage"

dates
	((2018, 7, 5), 'test', datetime.datetime(2018, 7, 5, 15, 30), datetime.datetime(2018, 7, 5, 15, 30), 'test', datetime.datetime(2018, 7, 5, 15, 30))
	date, title, start and end in the file, description, date and time of this event
	a floating holiday: date, name, day, 'Holiday' (translated), day

timers (events of the category 'timer' and events with a reminder)
	('test2', 'timer', datetime.datetime(2018, 6, 28, 9, 40), (9, 40), datetime.datetime(2018, 6, 12, 9, 40), datetime.datetime(2018, 6, 14, 9, 50))
	('test', 'DISPLAY', datetime.datetime(2018, 7, 15, 11, 0), (11, 0), datetime.datetime(2018, 7, 15, 12, 0), datetime.datetime(2018, 7, 15, 14, 0))
	title, 'timer' (category) or 'DISPLAY' (reminder), date and time of the reminder, its time, start and end in the file
