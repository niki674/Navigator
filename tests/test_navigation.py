import tempfile
from pathlib import Path
import unittest
from packages.core.navigation import Navigator,Camera
from packages.core.vectors import walls


class NavigationTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.n=Navigator(Path(tmp.name)/'stars.json')

    def test_mobile_flow(self):
        n=self.n
        self.assertEqual(n.advance(),0)
        n.choose(n.search('101')[0])
        self.assertEqual(n.advance(),1)
        n.choose(n.search('415')[0])
        n.advance()
        self.assertEqual(n.levels,[1,2,3,4])
        for f in [2,3,4]:
            n.advance()
            self.assertEqual(n.floor,f)
        n.swap()
        self.assertEqual(n.levels,[4,3,2,1])
        for _ in range(4):
            n.advance()
        self.assertEqual(n.ends,[None,None])

    def test_favorites(self):
        n=self.n
        i=n.search('415')[0]
        n.favorite(i)
        self.assertEqual(Navigator(n.storage).search()[0],i)
        n.favorite(i)
        self.assertFalse(Navigator(n.storage).stars)
        self.assertFalse(n.search('999'))

    def test_zoom(self):
        c=Camera(self.n)
        c.resize(380,502)
        i=self.n.search('101')[0]
        x,y=c.xy(i)
        c.scale(2,x,y)
        self.assertAlmostEqual(c.xy(i)[0],x)
        self.assertAlmostEqual(c.xy(i)[1],y)
        self.assertEqual(c.hit(x,y),i)

    def test_svg(self):
        for f,count in enumerate([332,319,251,165],1):
            self.assertEqual(len(walls(f)),count)
            for x,y,u,v,width in walls(f):
                self.assertGreater(width,0)
                self.assertTrue(all(0<=a<=740 for a in (x,y,u,v)))

    def test_unreachable(self):
        n=self.n
        n.choose(n.search('101')[0])
        n.choose(n.search('415')[0])
        n.graph={}
        n.advance()
        self.assertEqual(n.route,[])
        self.assertTrue(n.error)

    def test_room_counts(self):
        for f,total in enumerate([32,45,25,23],1):
            labels=[s for floor,x,y,s in self.n.nodes if floor==f and s.isdigit()]
            self.assertEqual(labels,[str(f*100+i+1) for i in range(total)])
        for label in ('132','245','325','423'):
            self.assertEqual(len(self.n.search(label)),1)

    def test_old_favorites(self):
        from packages.core.navigation import LEGACY
        old=next(i for i,s in LEGACY.items() if s=='4:415')
        self.n.storage.write_text(f'[{old}]')
        migrated=Navigator(self.n.storage)
        self.assertEqual(migrated.stars,{migrated.search('415')[0]})

    def test_new_passage(self):
        n=self.n
        for s in ('126','130'):
            n.choose(n.search(s)[0])
        n.advance()
        self.assertTrue(n.route)
        self.assertTrue(all(n.nodes[i][2]>=107 for i in n.route))
