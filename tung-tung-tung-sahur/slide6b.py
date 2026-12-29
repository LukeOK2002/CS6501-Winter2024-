"""Slide 6b: the Tung in Javanese folklore. Still, laid out like slide 4. Run: python3 slide6b.py"""
import os
from slide import *                                   # noqa
from slide4 import quote_page

TITLE = 'Indonesians expanded on Tunger mythology'
QUOTE = ['“The Tung (also Tunger) is a', 'little-known forest _jin_.', 'Thought to invade the host’s',
         'body, *building a home for*', '*himself within*. Recorded', 'in West Javanese folktales,', 'where he is sometimes',
         'depicted as a kentongan”']
SOURCE = '— A. G. Cooksworth, Javanese Folklore and Religion'


def draw(cv, t=0):
    quote_page(cv, TITLE, QUOTE, SOURCE, 36)


if __name__ == '__main__':
    out = os.environ.get('OUT', os.path.join(HERE, 'out'))
    os.replace(render('q', 1, draw, out_dir=out, stills='0')[0], os.path.join(out, 'tung-06b-mythology.png'))
