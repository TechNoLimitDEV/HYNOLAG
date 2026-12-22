"""Orthographic globe sampled from a public-domain land mask."""
from language import tr
import math
import random
from functools import lru_cache

from qt import *
from geography import ASSETS, COORDS, ANCHOR

INK='#090d1d'
MINT='#5ef6cf'
BLUE='#9693ff'


def font(px,bold=False):
    a=QFont(QApplication.font())
    a.setPixelSize(px)
    a.setBold(bold)
    return a


def shade(hexcolor,a):
    c=QColor(hexcolor)
    c.setAlpha(max(0,min(255,int(a))))
    return c


def gradient(x,y,r,stops):
    g=QRadialGradient(x,y,r)
    for pos,c in stops:g.setColorAt(pos,c if isinstance(c,QColor) else QColor(c))
    return g


def mark(size):
    pm=QPixmap(size,size)
    pm.fill(Qt.transparent)
    p=QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size/100,size/100)
    p.setPen(Qt.NoPen)
    g=QLinearGradient(0,0,85,95)
    g.setColorAt(0,QColor('#ac98ff'));g.setColorAt(1,QColor('#4834e5'))
    p.setBrush(g)
    p.drawRoundedRect(QRectF(1,1,98,98),25,25)
    for pts,col in [([(29,21),(45,21),(39,44),(58,44),(48,57),(36,57),(30,79),(14,79)],'#ffffff'),
                    ([(70,21),(86,21),(70,79),(54,79),(60,56),(45,56),(55,43),(64,43)],MINT)]:
        path=QPainterPath()
        path.moveTo(*pts[0])
        for pair in pts[1:]: path.lineTo(*pair)
        path.closeSubpath()
        p.fillPath(path,QColor(col))
    p.end()
    return pm


@lru_cache(maxsize=1)
def land():
    mask=QImage(str(ASSETS/'earth.png'))
    if mask.isNull(): raise RuntimeError('Missing earth.png')
    dots=[]
    for j in range(1,151):
        lat=90-1.2*j
        n=round(300*math.cos(math.radians(lat)))
        for k in range(n):
            lon=(k+.5*(j%2))*360/n-180
            if mask.pixelColor(int((lon+180)*4),int((90-lat)*4)).red()>100:
                dots.append((lat,lon))
    return dots


class Globe(QWidget):
    def __init__(self):
        super().__init__()
        self.location=None
        self.angle=-22
        self.tilt=30
        self.drag=None
        self.target=None
        self.setMinimumSize(420,340)
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip(tr('Drag to rotate. Double-click to centre the route.', 'Перетаскивай глобус мышью. Двойной щелчок возвращает маршрут в центр.'))

    def focus(self,place,city):
        self.location=place
        self.target=city
        # Centre the camera on all three points, with the relay in view.
        points=[place.point, COORDS[city], ANCHOR]
        xyz=[]
        for lat,lon in points:
            lat,lon=math.radians(lat),math.radians(lon)
            xyz.append((math.cos(lat)*math.cos(lon),math.cos(lat)*math.sin(lon),math.sin(lat)))
        x,y,z=map(sum,zip(*xyz))
        self.angle=math.degrees(math.atan2(y,x))
        self.tilt=math.degrees(math.atan2(z,math.hypot(x,y)))
        self.update()

    def mousePressEvent(self,e):
        self.drag=(e.pos(),self.angle,self.tilt)
        self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self,e):
        if self.drag:
            pos,lon,lat=self.drag
            self.angle=lon-(e.pos().x()-pos.x())*.29
            self.tilt=max(-85,min(85,lat+(e.pos().y()-pos.y())*.24))
            self.update()

    def mouseReleaseEvent(self,e):
        self.drag=None
        self.setCursor(Qt.OpenHandCursor)

    def mouseDoubleClickEvent(self,e):
        if self.location:self.focus(self.location,self.target)

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        self.draw(p)
        p.end()

    def draw(self,p):
        w,h=self.width(),self.height()
        mid=QPointF(w*.5,h*.516)
        radius=min(w*.40,h*.447)
        a=math.radians(self.tilt)
        sa,ca=math.sin(a),math.cos(a)

        def project(lat,lon):
            u,v=math.radians(lat),math.radians(lon-self.angle)
            x=math.cos(u)*math.sin(v)
            y=math.sin(u)*ca-math.cos(u)*math.cos(v)*sa
            z=math.sin(u)*sa+math.cos(u)*math.cos(v)*ca
            return mid+QPointF(x*radius,-y*radius),z

        p.fillRect(self.rect(),gradient(mid.x(),mid.y(),radius*1.65,
                 [(0,'#383d8a'),(.56,'#272654'),(.69,'#171938'),(1,INK)]))
        rng=random.Random(33)
        p.setPen(Qt.NoPen)
        for _ in range(390):
            pt=QPointF(rng.random()*w,rng.random()*h)
            p.setBrush(shade('#acbefc',rng.randrange(30,155)))
            size=rng.uniform(.3,1.15)
            p.drawEllipse(pt,size,size)
        p.setBrush(Qt.NoBrush)
        for off in (10,24,52,93):
            p.setPen(QPen(shade('#9b9cff',60 if off==10 else 25),.8))
            p.drawEllipse(mid,radius+off,radius+off)
        for off in range(16,0,-1):
            p.setPen(QPen(shade('#746bfc',64//off),1.25))
            p.drawEllipse(mid,radius+off,radius+off)
        g=gradient(mid.x(),mid.y(),radius,[(0,'#151e40'),(.74,'#141b3f'),(.91,'#202354'),
                    (.982,'#37368b'),(1,'#6466cc')])
        p.setBrush(g)
        p.setPen(QPen(QColor('#a1a1ff'),1.3))
        p.drawEllipse(mid,radius,radius)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(shade('#96abff',41),.75))
        for mode in [True,False]:
            for n in range(-90 if mode else -180,90 if mode else 180,15):
                prev=None
                for m in range(-180 if mode else -90,181 if mode else 91,3):
                    pt,z=project(n,m) if mode else project(m,n)
                    if z>0 and prev is not None:p.drawLine(prev,pt)
                    prev=pt if z>0 else None
        p.setPen(Qt.NoPen)
        for lat,lon in land():
            pt,z=project(lat,lon)
            if z<.015: continue
            c=QColor.fromRgbF(.44+.15*z,.42+.23*z,.99,.44+.5*z)
            p.setBrush(c)
            rad=max(.6,radius*.0067*math.sqrt(z))
            p.drawEllipse(pt,rad,rad)
        for city in ('Singapore','Berlin','Los Angeles','Tokyo','Dallas','London','Miami','Vancouver','Cairo','Nairobi','Sydney','Sao Paulo','Dubai'):
            pos=COORDS.get(city) or {'Singapore':(1,104),'Tokyo':(35,139),'Berlin':(52,13),
              'London':(51,0),'Cairo':(30,31),'Nairobi':(-1,37),'Sydney':(-34,151),
              'Sao Paulo':(-23,-46),'Dubai':(25,55)}[city]
            pt,z=project(*pos)
            if z>.07:
                p.setBrush(shade('#8ef7f5',60));p.drawEllipse(pt,6,6)
                p.setBrush(QColor('#aeffec'));p.drawEllipse(pt,2.1,2.1)
        if not self.location:return
        src,front=project(*self.location.point)
        dst,back=project(*COORDS[self.target])
        dest,visible=project(*ANCHOR)

        def leg(start,end,colour):
            # Project the shortest great-circle route. Hide the far side of the globe.
            def vector(point):
                u,v=map(math.radians,point)
                return math.cos(u)*math.cos(v), math.cos(u)*math.sin(v), math.sin(u)
            a,b=vector(start),vector(end)
            curve=QPainterPath()
            prev=False
            for i in range(81):
                x,y,z=(v*(80-i)+w*i for v,w in zip(a,b))
                pt,face=project(math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
                if face>0:
                    if prev:curve.lineTo(pt)
                    else:curve.moveTo(pt)
                prev=face>0
            for thick,alpha in ((16,14),(8,36),(4,84),(2,255)):
                p.setPen(QPen(shade(colour,alpha),thick));p.setBrush(Qt.NoBrush);p.drawPath(curve)
        leg(COORDS[self.target],ANCHOR,'#ffcb7c')
        leg(self.location.point,COORDS[self.target],MINT)
        boxes=[]
        for pos,z,col,label,dy in [(src,front,'#c7beff',self.location.title,-44),
                                   (dst,back,MINT,self.target,15),
                                   (dest,visible,'#ffcb7c',tr('Chicago · ref.', 'Чикаго · ориентир'),-44)]:
            if z<=0:continue
            p.setPen(Qt.NoPen)
            for r,al in ((22,28),(13,60),(7,255)):
                p.setBrush(shade(col,al));p.drawEllipse(pos,float(r),float(r))
            p.setBrush(QColor('#12152d'));p.drawEllipse(pos,3.,3.)
            p.setFont(font(13,True))
            label=p.fontMetrics().elidedText(label,Qt.ElideRight,156)
            bw=p.fontMetrics().horizontalAdvance(label)+24
            for offset in (dy,15,-44,50,-79,85,-114):
                box=QRectF(max(4,min(w-bw-4,pos.x()-bw/2)),max(2,min(h-32,pos.y()+offset)),bw,30)
                if not any(other.intersects(box) for other in boxes):break
            boxes.append(box)
            p.setBrush(QColor('#11172f'));p.setPen(QPen(shade(col,158),1));p.drawRoundedRect(box,9,9)
            p.setPen(QColor(col));p.drawText(box,Qt.AlignCenter,label)
