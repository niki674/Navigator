"""One navigation state machine and map coordinate system for both toolkits."""
import json
from pathlib import Path
from packages.core.generate import build, MAPS
from packages.core.routing import path, tree


# Legacy 1.1 favorites used transient graph indices.
LEGACY = {0: '1:101', 2: '1:102', 4: '1:103', 6: '1:104', 8: '1:105', 10: '1:106', 12: '1:107', 14: '1:108', 16: '1:109', 18: '1:110', 20: '1:111', 22: '1:112', 24: '1:А', 26: '1:В', 28: '1:Б', 32: '1:Г', 40: '2:201', 42: '2:202', 44: '2:203', 46: '2:204', 48: '2:205', 50: '2:206', 52: '2:207', 54: '2:208', 56: '2:209', 58: '2:210', 60: '2:211', 62: '2:212', 64: '2:213', 66: '2:214', 68: '2:215', 70: '2:216', 72: '2:217', 74: '2:218', 76: '2:219', 78: '2:А', 80: '2:В', 82: '2:Б', 84: '2:Г', 88: '3:301', 90: '3:302', 92: '3:303', 94: '3:304', 96: '3:305', 98: '3:306', 100: '3:307', 102: '3:308', 104: '3:309', 106: '3:310', 108: '3:311', 110: '3:312', 112: '3:313', 114: '3:314', 116: '3:А', 118: '3:В', 120: '3:Б', 122: '3:Г', 128: '4:401', 130: '4:402', 132: '4:403', 134: '4:404', 136: '4:405', 138: '4:406', 140: '4:407', 142: '4:408', 144: '4:409', 146: '4:410', 148: '4:411', 150: '4:412', 152: '4:413', 154: '4:414', 156: '4:415', 158: '4:А', 162: '4:Б'}

class Navigator:
    def __init__(self, storage):
        self.nodes, self.graph = build()
        self.points = [i for i,n in enumerate(self.nodes) if n[3]]
        self.storage = Path(storage)
        try:
            saved = json.loads(self.storage.read_text(encoding="utf8"))
            keys = {LEGACY.get(v,v) for v in saved}
            self.stars = {i for i in self.points if self.key(i) in keys}
        except (OSError, ValueError, TypeError):
            self.stars = set()
        self.floor = 1
        self.reset()

    def key(self,i):
        f,_,_,s = self.nodes[i]
        return f'{f}:{s}'

    def favorite(self, i):
        self.stars ^= {i}
        self.storage.parent.mkdir(parents=True, exist_ok=True)
        self.storage.write_text(json.dumps(sorted(self.key(i) for i in self.stars)),encoding="utf8")

    def label(self,i):
        f,_,_,s = self.nodes[i]
        return 'Кабинет '+s if s.isdigit() else f'Лестница {s} · {f} эт.'

    def search(self,query=''):
        return sorted((i for i in self.points if query.strip().casefold() in self.label(i).casefold()),
                      key=lambda i:(i not in self.stars,self.label(i)))

    def reset(self):
        self.ends = [None,None]
        self.route = []
        self.error = ''

    def choose(self,i,slot=None):
        if slot is None:
            if None not in self.ends:
                self.reset()
            slot = self.ends.index(None)
        self.ends[slot] = i
        self.route = []
        self.error = ''
        self.floor = self.nodes[i][0]

    def swap(self):
        self.ends.reverse()
        if self.route:
            self.route.reverse()
        if self.ends[0] is not None:
            self.floor = self.nodes[self.ends[0]][0]

    @property
    def levels(self):
        return list(dict.fromkeys(self.nodes[i][0] for i in self.route))

    @property
    def local(self):
        return [i for i in self.route if self.nodes[i][0]==self.floor]

    def next_floor(self):
        fs = self.levels
        if self.floor not in fs:
            return fs[0] if fs else None
        index = fs.index(self.floor)+1
        return fs[index] if index<len(fs) else None

    def status(self):
        if not self.route:
            return self.error or 'Выберите точки на плане или в списке', 'Построить маршрут'
        if not self.local:
            return 'Этаж вне маршрута','Вернуться к началу'
        f = self.next_floor()
        if f:
            code = self.nodes[self.local[-1]][3]
            direction = 'Поднимитесь' if f>self.floor else 'Спуститесь'
            return f'Лестница {code}  ·  {direction} на {f} этаж', f'Показать {f} этаж'
        return ('Вы уже на месте' if len(self.route)==1 else 'Идите до оранжевой точки'), 'Завершить маршрут'

    def advance(self):
        if None in self.ends:
            return self.ends.index(None)
        if self.route:
            f = self.next_floor()
            if f:
                self.floor = f
            else:
                self.reset()
        else:
            a,b = self.ends
            self.route = path(tree(self.graph,a)[0],a,b)
            self.floor = self.nodes[a][0]
            self.error = '' if self.route else 'Нет доступного пути'


class Camera:
    """Screen coordinates, top left origin. Width and height in logical pixels."""
    def __init__(self,nav):
        self.nav = nav
        self.reset()

    def reset(self):
        self.cx,self.cy,self.zoom = 368,212 if self.nav.floor==4 else 245,1

    def resize(self,w,h):
        self.w,self.h = w,h
        self.k = self.zoom*min(w/800,h/(475 if self.nav.floor==4 else 540))

    def screen(self,x,y):
        return self.w/2+(x-self.cx)*self.k,self.h/2+(y-self.cy)*self.k

    def move(self,dx,dy):
        if self.k>0:
            self.cx = min(730,max(5,self.cx-dx/self.k))
            self.cy = min(470,max(10,self.cy-dy/self.k))

    def scale(self,factor,x=None,y=None):
        old = self.zoom
        self.zoom = min(8,max(1,old*factor))
        if self.zoom==1:
            self.reset()
        elif x is not None:
            self.move((x-self.w/2)*(old/self.zoom-1),(y-self.h/2)*(old/self.zoom-1))
        self.resize(self.w,self.h)

    def xy(self,i):
        return self.screen(*self.nav.nodes[i][1:3])

    def markers(self):
        active=set(self.nav.local+self.nav.ends)
        boxes = []
        output = []
        for i in sorted(self.nav.points,key=lambda i:(i not in active,self.nav.nodes[i][3].isdigit())):
            f,x,y,text = self.nav.nodes[i]
            if f!=self.nav.floor:
                continue
            hot = i in active
            color = ('#d65429' if i==self.nav.ends[1] else '#087964' if hot
                     else '#7152ad' if not text.isdigit() else '#286485')
            px,py = self.xy(i)
            dx,dy = 0,-20
            if text.isdigit() and 65<=y<=133:
                dy = 20
            if y>=135:
                dx = 23 if x<100 or 135<=x<200 or x>610 else -23
                dy = 0
            visible = hot or not text.isdigit() or self.k>=1.05
            if visible:
                for a,b in [(dx,dy),(-dx,-dy),(0,22),(0,-22)]:
                    u,v = px+a,py+b
                    if 16<=u<=self.w-16 and 10<=v<=self.h-10 and all(
                            abs(u-oldx)>=33 or abs(v-oldy)>=21 for oldx,oldy in boxes):
                        boxes.append((u,v))
                        dx,dy = a,b
                        break
                else:
                    visible=False
            output.append((i,px,py,7 if hot else min(4,max(2,self.k*5)),color,
                           text if visible else '',px+dx,py+dy))
        yield from reversed(output)

    def hit(self,x,y):
        hits=[]
        badge=None
        for i,a,b,_,_,s,u,v in self.markers():
            if s and abs(u-x)<16 and abs(v-y)<10:
                badge=i
            hits.append(((a-x)**2+(b-y)**2,i))
        d,i = min(hits)
        return i if d<=5**2 or (badge is None and d<17**2) else badge
