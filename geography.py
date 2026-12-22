"""Offline geography, node coverage, and an explicit two-leg latency model."""
import gzip
from language import tr
import math
import sqlite3
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from tunnel import Exit

ASSETS = Path(__file__).resolve().parent / 'assets'
COORDS = {'Chicago':(41.88,-87.63),'Los Angeles':(34.05,-118.24),
          'Dallas':(32.78,-96.8),'Miami':(25.76,-80.19),'Vancouver':(49.28,-123.12)}
COUNTRY = {}
with gzip.open(ASSETS/'regions.tsv.gz','rt',encoding='utf8') as atlas:
    for row in atlas:
        name,cc,lat,lon,kind,_=row.rstrip('\n').split('\t')
        if kind=='country':
            name = 'United States' if cc=='US' else name
            COORDS[name]=(float(lat),float(lon))
            COUNTRY[name]=cc
# Country previews have no address. They can never be dialled.
REFERENCE = [Exit(name,'') for name in ('United States','Canada','Japan','South Korea','Germany',
             'France','United Kingdom','Netherlands','Vietnam','Singapore','Thailand','Taiwan')]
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


# Chicago is a geographic reference only. The actual ingress can differ.
ANCHOR = COORDS['Chicago']


@dataclass(frozen=True)
class Estimate:
    first_km: float
    second_km: float
    ms: float


def estimate(place, node, baseline=None):
    """RTT at 200,000 km/s, with an assumed path stretch and access overhead."""
    point = COORDS[node.city]
    first, second = km(place.point, point), km(point, ANCHOR)
    direct = km(place.point, ANCHOR) / 100
    stretch = 1.35
    if baseline is not None and direct >= 5:
        stretch = max(1.0, min(2.0, (baseline - 8) / direct))
    return Estimate(first, second, 8 + (first + second) / 100 * stretch)


def by_ping(place, nodes, baseline=None):
    def rank(node):
        path = estimate(place, node, baseline)
        return path.ms, -node.mbps, node.sessions, path.first_km, node.nickname
    return sorted(nodes, key=rank)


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
