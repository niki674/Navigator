import unittest
import json
from xml.etree import ElementTree
from packages.core.generate import build, MAPS
from packages.core.routing import connect, tree, path

nodes, graph = build()
parents = {i:tree(graph,i)[0] for i,p in enumerate(nodes) if p[3]}


def route(a,b):
    def lookup(label):
        return next(i for i,n in enumerate(nodes) if n[3]==str(label))
    start,end=lookup(a),lookup(b)
    return [nodes[i] for i in path(parents[start],start,end)]


class CampusTests(unittest.TestCase):
    def test_shortest(self):
        g={}
        for a,b,w in [(0,1,7),(0,2,2),(2,1,1)]:
            connect(g,a,b,w)
        self.assertEqual(path(tree(g,0)[0],0,1),[0,2,1])

    def test_unreachable(self):
        self.assertEqual(path({},0,1),[])

    def test_invalid_cost(self):
        with self.assertRaises(ValueError):
            connect({},0,1,-1)

    def test_identical(self):
        self.assertEqual(len(route(101,101)),1)

    def test_same_corridor(self):
        pts=route(202,203)
        self.assertEqual([p[2] for p in pts],sorted(p[2] for p in pts))
        self.assertTrue(all(p[1]==129 for p in pts[1:-1]))

    def test_direction(self):
        self.assertEqual(list(dict.fromkeys(n[0] for n in route(415,101))),[4,3,2,1])

    def test_all_pairs(self):
        self.assertEqual(len(parents),139)
        for a in parents:
            for b in parents:
                ids=path(parents[a],a,b)
                self.assertTrue(ids)
                for i,j in zip(ids,ids[1:]):
                    self.assertIn(j,graph[i])
                    if nodes[i][0]!=nodes[j][0]:
                        self.assertEqual(abs(nodes[i][0]-nodes[j][0]),1)
                        self.assertIn(nodes[i][3],list('АБВГ'))
                        self.assertEqual(nodes[i][3],nodes[j][3])

    def test_assets(self):
        for f in range(1,5):
            svg=ElementTree.parse(MAPS/f'floor-{f}.svg').getroot()
            self.assertEqual(svg.attrib['viewBox'].split()[-2:],['800','600'])
