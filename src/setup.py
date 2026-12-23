from re import search
from setuptools import setup
import setup_translate

pkg = 'Extensions.PlanerFS'
with open('PlanerFS/__init__.py', encoding='utf-8') as f:
    version = search(r'__version__ = "([^"]+)"', f.read()).group(1)  # The version is only kept there.

setup(name='enigma2-plugin-extensions-planerfs',
       version=version,
       description="Calendar with appointments, timers, reminders and an address book on the TV.",
       package_dir={pkg: 'PlanerFS'},
       packages=[pkg],
       package_data={pkg: ['skin/*.png', 'skin/HD/*.png', 'skin/HD/*.xml', 'skin/fHD/*.png', 'skin/fHD/*.xml', 'schichtpicons/*.png', '*.png', '*.xml', '*.txt', '*.mp3', '*.ics', '*.vcf', 'locale/*/LC_MESSAGES/*.mo', 'LICENSE']},
       cmdclass=setup_translate.cmdclass,  # for translation
      )
