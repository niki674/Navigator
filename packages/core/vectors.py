"""Read the line-only SVG subset used by the four supplied maps."""
from functools import lru_cache
import re
from xml.etree import ElementTree
from packages.core.generate import MAPS

NUMBER = r'-?(?:\d+\.?\d*|\.\d+)'


@lru_cache(maxsize=4)
def walls(floor):
    root = ElementTree.parse(MAPS/f'floor-{floor}.svg').getroot()
    result = []
    for element in root.iter('{http://www.w3.org/2000/svg}path'):
        tx,ty,sx,sy = 0,0,1,1
        transform = element.get('transform')
        if transform:
            if not re.fullmatch(r'translate\([^)]+\)\s*scale\([^)]+\)',transform):
                raise ValueError(transform)
            tx,ty,sx,sy = map(float,re.findall(NUMBER,transform))
        width = float(element.get('stroke-width','1'))
        tokens = iter(re.findall(r'[A-Za-z]|'+NUMBER,element.attrib['d']))
        x=y=0
        for op in tokens:
            a,b=x,y
            if op in ('M','L'):
                x,y=float(next(tokens)),float(next(tokens))
                if op=='M':
                    origin=x,y
                    continue
            elif op in ('H','h'):
                x=float(next(tokens))+(x if op=='h' else 0)
            elif op in ('V','v'):
                y=float(next(tokens))+(y if op=='v' else 0)
            elif op in ('Z','z'):
                x,y=origin
            else:
                raise ValueError('Unsupported SVG command '+op)
            result.append((tx+a*sx,ty+b*sy,tx+x*sx,ty+y*sy,width*abs(sx if a==x else sy)))
    return result
