"""Generate an offline indexed city database from the pinned GeoNames snapshot."""
import sqlite3
import sys
from pathlib import Path
import geonamescache

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from geography import normalize

dest=root/'assets'/'cities.db'
cache=geonamescache.GeonamesCache(min_city_population=500)
cities=cache.get_cities()
countries=cache.get_countries()
assert len(cities)>100000
with sqlite3.connect(dest) as db:
    db.executescript('''DROP TABLE IF EXISTS places; DROP TABLE IF EXISTS aliases;
    CREATE TABLE places(id INTEGER PRIMARY KEY,name,cc,lat,lon,admin,pop);
    CREATE TABLE aliases(term TEXT,place INTEGER);''')
    for city in cities.values():
        code=city['countrycode']
        db.execute('INSERT INTO places VALUES(?,?,?,?,?,?,?)',(city['geonameid'],city['name'],code,
                   float(city['latitude']),float(city['longitude']),city.get('admin1code',''),city['population']))
        aliases={normalize(s) for s in [city['name'],*(city.get('alternatenames') or [])] if s}
        db.executemany('INSERT INTO aliases VALUES(?,?)',((s,city['geonameid']) for s in aliases if s))
    db.execute('CREATE INDEX by_alias ON aliases(term,place)')
    print('GeoNames cities:',len(cities))
