import unittest
from PyQt5.QtCore import QPointF
from PyQt5.QtGui import QImage, QPainter
from PyQt5.QtSvg import QSvgRenderer
from packages.core.generate import build, MAPS


class SvgTests(unittest.TestCase):
    def test_graph_avoids_walls(self):
        nodes,edges=build()
        for floor in range(1,5):
            renderer=QSvgRenderer(str(MAPS/f'floor-{floor}.svg'))
            self.assertTrue(renderer.isValid())
            image=QImage(3200,2400,QImage.Format_RGB32)
            image.fill(0xffffff)
            painter=QPainter(image)
            renderer.render(painter)
            painter.end()
            origin=renderer.viewBoxF().topLeft()
            for a,neighbors in edges.items():
                for b in neighbors:
                    if a>=b or not nodes[a][0]==nodes[b][0]==floor:
                        continue
                    p,q=[(QPointF(*nodes[i][1:3])-origin)*4 for i in [a,b]]
                    count=max(1,int((q-p).manhattanLength()))
                    for step in range(count+1):
                        pixel=(p+(q-p)*(step/count)).toPoint()
                        self.assertGreater(image.pixelColor(pixel).red(),120,(nodes[a],nodes[b]))
