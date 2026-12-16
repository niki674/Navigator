"""Native PyQt5 desktop client."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from PyQt5.QtCore import Qt, QPointF, QRectF, QStandardPaths
from PyQt5.QtGui import QPainter,QColor,QPen,QFont
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtGui import QIcon
ICON = Path(__file__).resolve().parents[2] / "assets" / "TNavigator.png"
from PyQt5.QtWidgets import (QApplication,QWidget,QLabel,QPushButton,QVBoxLayout,
                             QHBoxLayout,QLineEdit,QDialog,QListWidget,QListWidgetItem)
from packages.core.navigation import Camera, Navigator, MAPS


STYLE="""
QWidget {color:#172e37; font: 15px 'Arial'; background:#f2f5f6}
QWidget#card, QDialog, QListWidget {background:white;border-radius:18px}
QLabel {background:transparent}
QLabel#brand {color:#087964;font-weight:bold;font-size:23px}
QPushButton, QLineEdit {border:0; background:#edf3f4; padding: 8px; min-height:30px;
border-radius:13px;font-weight:bold}
QPushButton:hover {background:#d7eae6}
QPushButton:checked, QPushButton#go {color:white;background:#087964}
QPushButton#go:hover {background:#056450}
QPushButton:pressed {background:#b8dcd4}
QListWidget::item {padding:10px}
QListWidget::item:selected {background:#d0ede6;color:#087964}
"""


def button(text,action):
    b=QPushButton(text)
    b.clicked.connect(lambda _:action())
    b.setCursor(Qt.PointingHandCursor)
    return b


class Plan(QWidget):
    def __init__(self,parent):
        super().__init__()
        self.owner=parent
        self.cam=Camera(parent.nav)
        self.svg={f:QSvgRenderer(str(MAPS/f'floor-{f}.svg')) for f in range(1,5)}
        self.drag=None

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(),Qt.white)
        cam=self.cam
        cam.resize(self.width(),self.height())
        nav=cam.nav
        renderer=self.svg[nav.floor]
        rect=renderer.viewBoxF()
        p.setOpacity(.8)
        renderer.render(p,QRectF(*cam.screen(rect.x(),rect.y()),rect.width()*cam.k,rect.height()*cam.k))
        p.setOpacity(1)
        p.setPen(QPen(QColor('#009e82'),5,Qt.SolidLine,Qt.RoundCap))
        route=nav.local
        for a,b in zip(route,route[1:]):
            p.drawLine(QPointF(*cam.xy(a)),QPointF(*cam.xy(b)))
        p.setFont(QFont('Arial',9,QFont.Bold))
        for _,x,y,r,color,text,u,v in cam.markers():
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawEllipse(QPointF(x,y),r,r)
            if text:
                rect=QRectF(u-16,v-10,32,20)
                p.drawRoundedRect(rect,5,5)
                p.setPen(Qt.white)
                p.drawText(rect,Qt.AlignCenter,text)

    def wheelEvent(self,e):
        self.cam.scale(1.25 if e.angleDelta().y()>0 else .8,e.x(),e.y())
        self.update()

    def mousePressEvent(self,e):
        self.drag=self.origin=e.pos()

    def mouseMoveEvent(self,e):
        if self.drag is not None:
            delta=e.pos()-self.drag
            self.cam.move(delta.x(),delta.y())
            self.drag=e.pos()
            self.update()

    def mouseReleaseEvent(self,e):
        self.drag=None
        if (e.pos()-self.origin).manhattanLength()<5:
            i=self.cam.hit(e.x(),e.y())
            if i is not None:
                self.owner.nav.choose(i)
                self.owner.refresh()


class Campus(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('ТНавигатор')
        self.setWindowIcon(QIcon(str(ICON)))
        self.resize(1180,740)
        self.setMinimumSize(820,540)
        self.setStyleSheet(STYLE)
        self.nav=Navigator(Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))/'favorites.json')
        outer=QVBoxLayout(self)
        outer.setContentsMargins(22,16,22,22)
        outer.setSpacing(16)
        header=QHBoxLayout()
        badge=QLabel()
        badge.setPixmap(self.windowIcon().pixmap(36,36))
        header.addWidget(badge)
        header.addSpacing(4)
        brand=QLabel('ТНавигатор')
        brand.setObjectName('brand')
        header.addWidget(brand)
        header.addStretch()
        outer.addLayout(header)
        body=QHBoxLayout()
        body.setSpacing(16)
        outer.addLayout(body,1)
        card=QWidget()
        card.setFixedWidth(305)
        card.setObjectName('card')
        panel=QVBoxLayout(card)
        panel.setContentsMargins(18,18,18,18)
        panel.setSpacing(12)
        panel.addWidget(QLabel('<b>Маршрут</b>'))
        self.fields=[button('',lambda k=k:self.pick(k)) for k in range(2)]
        for field in self.fields:
            panel.addWidget(field)
        row=QHBoxLayout()
        row.addWidget(button('Обмен',self.swap))
        row.addWidget(button('Сброс',self.reset))
        panel.addLayout(row)
        self.info=QLabel()
        self.info.setWordWrap(True)
        self.info.setMinimumHeight(48)
        panel.addWidget(self.info)
        self.go=button('',self.advance)
        self.go.setObjectName('go')
        panel.addWidget(self.go)
        body.addWidget(card,0,Qt.AlignTop)
        area=QWidget()
        area.setObjectName('card')
        body.addWidget(area,1)
        right=QVBoxLayout(area)
        self.plan=Plan(self)
        right.addWidget(self.plan,1)
        bar=QHBoxLayout()
        right.addLayout(bar)
        self.floors=[]
        for f in range(1,5):
            b=button(str(f),lambda f=f:self.floor(f))
            b.setCheckable(True)
            b.setFixedWidth(46)
            self.floors.append(b)
            bar.addWidget(b)
        bar.addStretch()
        for name,factor in [('-',.7),('1:1',1),('+',1.45)]:
            b=button(name,lambda v=factor:self.zoom(v))
            b.setFixedWidth(46)
            bar.addWidget(b)
        self.refresh()

    def zoom(self,v):
        if v==1:
            self.plan.cam.reset()
        else:
            self.plan.cam.scale(v)
        self.plan.update()

    def refresh(self):
        for k,i in enumerate(self.nav.ends):
            self.fields[k].setText(('Откуда','Куда')[k] if i is None else self.nav.label(i))
            color=('#087964','#bf4721')[k] if i is not None else '#172e37'
            self.fields[k].setStyleSheet('color:'+color)
        for f,b in enumerate(self.floors,1):
            b.setChecked(f==self.nav.floor)
            b.setStyleSheet('background:#d3efe8' if f!=self.nav.floor and f in self.nav.levels else '')
        hint,action=self.nav.status()
        self.info.setText(hint)
        self.go.setText(action)
        self.zoom(1)

    def floor(self,f):
        self.nav.floor=f
        self.refresh()

    def swap(self):
        self.nav.swap()
        self.refresh()

    def reset(self):
        self.nav.reset()
        self.refresh()

    def advance(self):
        k=self.nav.advance()
        if k is None:
            self.refresh()
        else:
            self.pick(k)

    def pick(self,k):
        dialog=QDialog(self)
        dialog.setWindowTitle(('Откуда','Куда')[k])
        dialog.resize(380,490)
        layout=QVBoxLayout(dialog)
        query=QLineEdit()
        query.setPlaceholderText('Номер или лестница')
        layout.addWidget(query)
        items=QListWidget()
        layout.addWidget(items)
        def populate():
            items.clear()
            for i in self.nav.search(query.text()):
                item=QListWidgetItem(('★  ' if i in self.nav.stars else '')+self.nav.label(i))
                item.setData(Qt.UserRole,i)
                items.addItem(item)
            items.setCurrentRow(0)
        def choose():
            if items.currentItem():
                self.nav.choose(items.currentItem().data(Qt.UserRole),k)
                dialog.accept()
                self.refresh()
        def star():
            if items.currentItem():
                self.nav.favorite(items.currentItem().data(Qt.UserRole))
                populate()
        layout.addWidget(button('Добавить / убрать из избранного',star))
        accept=button('Выбрать',choose)
        accept.setObjectName('go')
        accept.setDefault(True)
        layout.addWidget(accept)
        items.itemDoubleClicked.connect(choose)
        query.textChanged.connect(populate)
        populate()
        dialog.exec_()


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app=QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(ICON)))
    app.setApplicationName('CampusPython')
    app.setApplicationDisplayName('ТНавигатор')
    window=Campus()
    window.show()
    sys.exit(app.exec_())


if __name__=='__main__':
    main()
