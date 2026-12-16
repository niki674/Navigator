"""Kivy entry point for Android and desktop preview."""
import sys
from pathlib import Path
if __package__ in (None, ""):
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import os
os.environ.setdefault('KIVY_NO_ARGS','1')
from functools import lru_cache, partial
from math import hypot
from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import Label as TextureLabel
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.stencilview import StencilView
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex as rgb
from packages.core.navigation import Navigator, Camera
from packages.core.vectors import walls

INK, GREEN, PALE = '#172e37','#087964','#edf3f4'
D=dp(1)


def panel(widget,shade):
    with widget.canvas.before:
        widget.tint=Color(*rgb(shade))
        shape=RoundedRectangle(radius=[dp(14)])
    def sync(*args):
        shape.pos,shape.size=widget.pos,widget.size
    widget.bind(size=sync,pos=sync)
    sync()
    return widget


def label(text,size,height):
    return Label(text=text,color=rgb(INK),font_size=sp(size),size_hint_y=None,height=dp(height))


def button(text,action,height=48,primary=False):
    b=Button(text=text,font_size=sp(16),bold=True,size_hint_y=None,height=dp(height),
             background_normal='',background_down='',background_color=(0,0,0,0),
             color=rgb('#ffffff' if primary else INK))
    panel(b,GREEN if primary else PALE)
    b.bind(on_release=lambda *_:action())
    b.bind(state=lambda w,s:setattr(w,'opacity',.68 if s=='down' else 1))
    return b


@lru_cache(maxsize=128)
def texture(text):
    item=TextureLabel(text=text,font_size=sp(12),bold=True)
    item.refresh()
    return item.texture


class Plan(StencilView):
    def __init__(self,owner):
        super().__init__()
        self.owner=owner
        self.cam=Camera(owner.nav)
        self.touches={}
        self.tap=None
        self.refresh=Clock.create_trigger(self.paint,0)
        self.bind(pos=self.refresh,size=self.refresh)
        # Keep StencilView's clipping instructions intact.
        from kivy.graphics import InstructionGroup
        self.layer=InstructionGroup()
        self.canvas.add(self.layer)

    def paint(self,*args):
        c=self.cam
        c.resize(self.width/D,self.height/D)
        self.layer.clear()
        add=self.layer.add
        def pos(x,y):
            return self.x+x*D,self.top-y*D
        def stroke(a,b,width):
            add(Line(points=(*pos(*a),*pos(*b)),width=max(1,width*D/2),cap='square'))
        add(Color(1,1,1,1))
        add(Rectangle(pos=self.pos,size=self.size))
        add(Color(*rgb('#33474f')))
        for x,y,u,v,w in walls(c.nav.floor):
            stroke(c.screen(x,y),c.screen(u,v),w*c.k)
        add(Color(*rgb('#009e82')))
        local=c.nav.local
        for a,b in zip(local,local[1:]):
            stroke(c.xy(a),c.xy(b),5)
        for i,x,y,r,color,text,u,v in c.markers():
            add(Color(*rgb(color)))
            add(Ellipse(pos=pos(x-r,y+r),size=(2*r*D,2*r*D)))
            if text:
                add(RoundedRectangle(pos=pos(u-16,v+10),size=(32*D,20*D),radius=[5*D]))
                tex=texture(text)
                a,b=pos(u,v)
                add(Color(1,1,1,1))
                add(Rectangle(texture=tex,pos=(a-tex.width/2,b-tex.height/2),size=tex.size))

    def point(self,t):
        return (t.x-self.x)/D,(self.top-t.y)/D

    def on_touch_down(self,t):
        if not self.collide_point(*t.pos):
            return False
        xy=self.point(t)
        if t.is_mouse_scrolling:
            self.cam.scale(1.25 if t.button=='scrollup' else .8,*xy)
            self.refresh()
            return True
        t.grab(self)
        self.touches[t.uid]=xy
        self.tap=xy if len(self.touches)==1 else None
        return True

    def on_touch_move(self,t):
        if t.grab_current is not self:
            return False
        x,y=self.point(t)
        a,b=self.touches[t.uid]
        if self.tap and hypot(x-self.tap[0],y-self.tap[1])>5:
            self.tap=None
        if len(self.touches)==2:
            u,v=next(p for k,p in self.touches.items() if k!=t.uid)
            self.cam.scale(hypot(x-u,y-v)/max(1,hypot(a-u,b-v)),u,v)
        elif not self.tap:
            self.cam.move(x-a,y-b)
        self.touches[t.uid]=x,y
        self.refresh()
        return True

    def on_touch_up(self,t):
        if t.grab_current is not self:
            return False
        t.ungrab(self)
        self.touches.pop(t.uid,None)
        if self.tap:
            i=self.cam.hit(*self.tap)
            if i is not None:
                self.owner.nav.choose(i)
                self.owner.update()
        self.tap=None
        return True


class CampusApp(App):
    title='ТНавигатор'
    icon=str(Path(__file__).resolve().parents[2]/"assets"/"TNavigator.png")
    popup=None

    def build(self):
        Window.clearcolor=rgb('#f2f5f6')
        Window.softinput_mode='resize'
        Window.bind(on_keyboard=self.back)
        self.nav=Navigator(Path(self.user_data_dir)/'favorites.json')
        root=BoxLayout(orientation='vertical',padding=dp(10),spacing=dp(8))
        top=BoxLayout(orientation='vertical',spacing=dp(6))
        header=BoxLayout(size_hint_y=None,height=dp(38))
        header.add_widget(Widget())
        header.add_widget(Image(source=self.icon,size_hint_x=None,width=dp(34)))
        header.add_widget(Widget(size_hint_x=None,width=dp(10)))
        title=label('ТНавигатор',21,38)
        title.bold=True
        title.size_hint_x=None
        title.bind(texture_size=lambda w,s:setattr(w,"width",s[0]))
        title.color=rgb(GREEN)
        header.add_widget(title)
        header.add_widget(Widget())
        top.add_widget(header)
        self.plan=Plan(self)
        top.add_widget(self.plan)
        nav=BoxLayout(size_hint_y=None,height=dp(46),spacing=dp(4))
        self.floors=[]
        for f in range(1,5):
            b=button(str(f),partial(self.change_floor,f),46)
            self.floors.append(b)
            nav.add_widget(b)
        for caption,factor in [('-',.7),('1:1',1),('+',1.45)]:
            nav.add_widget(button(caption,partial(self.zoom,factor),46))
        top.add_widget(nav)
        root.add_widget(top)
        controls=panel(BoxLayout(orientation='vertical',spacing=dp(6),padding=dp(10)),'#ffffff')
        row=BoxLayout(spacing=dp(6),size_hint_y=None,height=dp(102))
        fields=BoxLayout(orientation='vertical',spacing=dp(6))
        self.fields=[]
        for k in range(2):
            b=button('',partial(self.pick,k))
            self.fields.append(b)
            fields.add_widget(b)
        row.add_widget(fields)
        actions=BoxLayout(orientation='vertical',size_hint_x=None,width=dp(88),spacing=dp(6))
        actions.add_widget(button('Обмен',self.swap))
        actions.add_widget(button('Сброс',self.clear))
        row.add_widget(actions)
        controls.add_widget(row)
        self.info=label('',13,32)
        controls.add_widget(self.info)
        self.go=button('',self.advance,52,True)
        controls.add_widget(self.go)
        root.add_widget(controls)
        def layout(*_):
            wide=root.width>root.height and root.width>dp(570)
            root.orientation='horizontal' if wide else 'vertical'
            controls.size_hint=(None,None) if wide else (1,None)
            controls.height=dp(218)
            controls.width=dp(310) if wide else root.width-dp(20)
            controls.pos_hint={'center_y':.5} if wide else {}
        root.bind(size=layout)
        layout()
        self.update()
        return root

    def update(self):
        for k,b in enumerate(self.fields):
            i=self.nav.ends[k]
            b.text=('Откуда','Куда')[k] if i is None else self.nav.label(i)
            b.color=rgb((GREEN,'#bf4721')[k] if i is not None else INK)
        for f,b in enumerate(self.floors,1):
            active=f==self.nav.floor
            b.tint.rgba=rgb(GREEN if active else '#d3efe8' if f in self.nav.levels else '#ffffff')
            b.color=rgb('#ffffff' if active else INK)
        self.info.text,self.go.text=self.nav.status()
        self.plan.cam.reset()
        self.plan.refresh()

    def pick(self,k):
        box=BoxLayout(orientation='vertical',spacing=dp(6))
        search=TextInput(hint_text='Номер или лестница',multiline=False,size_hint_y=None,
                         height=dp(48),font_size=sp(17),padding=dp(11))
        box.add_widget(search)
        box.add_widget(label('Избранное    + добавить     − убрать',13,24))
        scroll=ScrollView()
        items=BoxLayout(orientation='vertical',spacing=dp(4),size_hint_y=None)
        items.bind(minimum_height=items.setter('height'))
        scroll.add_widget(items)
        box.add_widget(scroll)
        popup=Popup(title=('Откуда','Куда')[k],title_color=rgb(INK),separator_color=rgb(GREEN),
                    background='',background_color=rgb('#ffffff'),content=box,size_hint=(.96,.94))
        self.popup=popup
        box.add_widget(button('Закрыть',popup.dismiss))
        def select(i):
            self.nav.choose(i,k)
            popup.dismiss()
            self.update()
        def star(i):
            self.nav.favorite(i)
            populate()
        def populate(*_):
            items.clear_widgets()
            for i in self.nav.search(search.text):
                row=BoxLayout(size_hint_y=None,height=dp(48),spacing=dp(4))
                row.add_widget(button(self.nav.label(i),partial(select,i)))
                fav=button('−' if i in self.nav.stars else '+',partial(star,i),48,i in self.nav.stars)
                fav.size_hint_x=None
                fav.width=dp(52)
                row.add_widget(fav)
                items.add_widget(row)
            if not items.children:
                items.add_widget(label('Ничего не найдено',16,48))
            scroll.scroll_y=1
        search.bind(text=populate)
        popup.bind(on_dismiss=lambda *_:setattr(self,'popup',None))
        populate()
        popup.open()

    def change_floor(self,f):
        self.nav.floor=f
        self.update()

    def zoom(self,factor):
        if factor==1:
            self.plan.cam.reset()
        else:
            self.plan.cam.scale(factor)
        self.plan.refresh()

    def swap(self):
        self.nav.swap()
        self.update()

    def clear(self):
        self.nav.reset()
        self.update()

    def advance(self):
        slot=self.nav.advance()
        if slot is not None:
            self.pick(slot)
        else:
            self.update()

    def back(self,window,key,*args):
        if key!=27:
            return False
        if self.popup:
            self.popup.dismiss()
        elif self.plan.cam.zoom>1:
            self.zoom(1)
        elif self.nav.route:
            self.clear()
        else:
            return False
        return True


if __name__=='__main__':
    CampusApp().run()
