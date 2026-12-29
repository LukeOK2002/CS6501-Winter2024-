"""Slide 6b: the Tung in Javanese folklore, laid out like slide 4. The quote holds for 7.5 s; luke's clip follows.
Run: python3 slide6b.py      STILLS=0 OUT=/tmp python3 slide6b.py"""
import os
from slide import *                                   # noqa
from slide4 import quote_page

NAME, DUR = 'tung-06b-mythology', 7.5
TITLE = 'Indonesians expanded on Tunger mythology'
QUOTE = ['“The Tung (also Tunger) is a', 'little-known forest spirit.', 'Thought to invade the host’s',
         'body, *building a home for*', '*himself within*. Largely', 'recorded in West Javanese', 'folktales, where he is',
         'sometimes depicted as a', 'pentungan bat”']
SOURCE = '— A. G. Cooksworth, Javanese Folklore and Religion'


def draw(cv, t=0):
    quote_page(cv, TITLE, QUOTE, SOURCE, 36)


if __name__ == '__main__':
    if os.environ.get('STILLS'):
        print(render(NAME, DUR, draw))
    else:
        out = os.environ.get('OUT', os.path.join(HERE, 'out'))
        print(render(NAME, DUR, draw, out_dir=out))
        os.replace(render(NAME, DUR, draw, out_dir=out, stills='0')[0], os.path.join(out, NAME + '.png'))
