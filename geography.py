"""Offline geographical search and a geometry-only estimate to a relay city."""
import gzip
from language import tr
import math
import sqlite3
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from windscribe import Exit

ASSETS = Path(__file__).resolve().parent / 'assets'
COORDS = {
 'New York':(40.713,-74.006),'Toronto':(43.65,-79.38),'Montreal':(45.50,-73.57),
 'Chicago':(41.88,-87.63),'New Jersey':(40.73,-74.17),'Boston':(42.36,-71.06),
 'Washington DC':(38.91,-77.04),'Buffalo':(42.89,-78.87),'Detroit':(42.33,-83.05),
 'Cleveland':(41.5,-81.69),'Atlanta':(33.75,-84.39),'Miami':(25.76,-80.19),
 'Dallas':(32.78,-96.8),'Seattle':(47.61,-122.33),'Los Angeles':(34.05,-118.24),
 'Vancouver':(49.28,-123.12),'Calgary':(51.05,-114.07),'Denver':(39.74,-104.99),
 'San Jose':(37.34,-121.89),'Las Vegas':(36.17,-115.14),'Phoenix':(33.45,-112.07),
 'San Francisco':(37.77,-122.42),'Houston':(29.76,-95.37),'Philadelphia':(39.95,-75.16),
 'Kansas City':(39.1,-94.58),'Tampa':(27.95,-82.46),'Charlotte':(35.23,-80.84),
 'Ashburn':(39.04,-77.49),'Salt Lake City':(40.76,-111.89),'Raleigh':(35.78,-78.64),
 'South Bend':(41.68,-86.25),'Bend':(44.06,-121.31),'Santa Clara':(37.35,-121.96),
 'Ottawa':(45.42,-75.69),'Halifax':(44.65,-63.58),'Winnipeg':(49.9,-97.14),
 'Edmonton':(53.55,-113.49),'Quebec City':(46.81,-71.21),'Portland':(45.52,-122.68)}
CANADA = {'Toronto','Vancouver','Calgary','Montreal','Ottawa','Halifax','Winnipeg','Edmonton','Quebec City'}
# Unverified reference locations, never sent to the VPN client without a fresh match.
REFERENCE = [Exit(c,n) for c,n in [('New York','Empire'),('New York','Inside Job'),
    ('Toronto','The 6'),('Toronto','Comfort Zone'),('Miami','Vice'),('Miami','Snow'),
    ('Atlanta','Peachtree'),('Dallas','BBQ'),('Los Angeles','Dogg'),('Seattle','Cobain')]]
LOCAL = dict(zip('Moscow|Tokyo|Sydney|London|New York|Toronto|Singapore|Sao Paulo|Nairobi|Berlin|Paris|Vancouver|Kyiv|McMurdo|Dubai|Seoul|Singapore|Cairo|Istanbul|Moskva|City of St. Petersburg|Moskovsskaya|Russia|Canada|United States of America|Brazil|Japan|Australia|Antarctica'.split('|'),
                 'Москва|Токио|Сидней|Лондон|Нью-Йорк|Торонто|Сингапур|Сан-Паулу|Найроби|Берлин|Париж|Ванкувер|Киев|Мак-Мердо|Дубай|Сеул|Сингапур|Каир|Стамбул|Москва|Санкт-Петербург|Московская область|Россия|Канада|США|Бразилия|Япония|Австралия|Антарктида'.split('|')))


@dataclass(frozen=True)
class Place:
    name: str
    cc: str
    lat: float
    lon: float
    kind: str = 'city'
    admin: str = ''

    @property
    def title(self):
        return tr(self.name, LOCAL.get(self.name,self.name))

    @property
    def point(self):
        return self.lat,self.lon


def normalize(s):
    return ''.join(ch for ch in unicodedata.normalize('NFKD',s.casefold()) if ch.isalnum())


def km(a,b):
    lat1,lon1,lat2,lon2 = map(math.radians, (*a,*b))
    h=math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 12742*math.asin(math.sqrt(min(1,h)))


def ordered(place,nodes):
    return sorted(nodes,key=lambda node:km(place.point,COORDS[node.city]))


def cities(nodes):
    return list(dict.fromkeys(n.city for n in nodes))


class Index:
    def __init__(self):
        self.items=[]
        with gzip.open(ASSETS/'regions.tsv.gz','rt',encoding='utf8') as f:
            for row in f:
                name,cc,lat,lon,kind,alt=row.rstrip('\n').split('\t')
                place=Place(name,cc,float(lat),float(lon),kind)
                self.items.append((place,[normalize(s) for s in (name,LOCAL.get(name,name),alt)]))
        path=ASSETS/'cities.db'
        self.db=sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True) if path.exists() else None

    def search(self,text):
        try:
            lat,lon=map(float,text.split(','))
            if -90<=lat<=90 and -180<=lon<=180:
                return [Place(f'{lat:.3f}, {lon:.3f}','GPS',lat,lon,'point')]
        except ValueError:
            pass
        q=normalize(text)
        if not q:
            return [next(p for p,_ in self.items if p.name==name and p.kind=='city')
                    for name in ('Moscow','London','Toronto','Tokyo','Sao Paulo','Nairobi','Sydney','McMurdo')]
        hits=[]
        for p,fields in self.items:
            if any(k.startswith(q) for k in fields):
                hits.append((0 if q in fields else 2,p))
        if self.db and len(q)>=2:
            sql="""SELECT p.name,cc,lat,lon,admin,max(a.term=?) AS exact
                   FROM aliases a JOIN places p ON p.id=a.place
                   WHERE a.term>=? AND a.term<? GROUP BY p.id ORDER BY exact DESC,pop DESC LIMIT 25"""
            for name,cc,lat,lon,admin,exact in self.db.execute(sql,(q,q,q+chr(0x10ffff))):
                hits.append((0 if exact else 1,Place(name,cc,lat,lon,'city',str(admin or ''))))
        out=[]
        for score,p in sorted(hits,key=lambda t:(t[0],t[1].kind!='city')):
            if not any(x.kind==p.kind and normalize(x.title)==normalize(p.title) and km(x.point,p.point)<15 for x in out):
                out.append(p)
            if len(out)==40:break
        return out
