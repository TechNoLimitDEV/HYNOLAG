"""Rebuild the tiny offline atlas with Debian QGIS data, GDAL and tzdata."""
import gzip, re
from pathlib import Path
from osgeo import ogr,gdal
from PIL import Image

ogr.UseExceptions()
gdal.UseExceptions()
src=ogr.Open('/usr/share/qgis/resources/data/world_map.gpkg')
dest=Path('assets')
layer=src.GetLayer('countries')
canvas=gdal.GetDriverByName('MEM').Create('',1440,720,1,gdal.GDT_Byte)
canvas.SetGeoTransform((-180,.25,0,90,0,-.25))
canvas.SetProjection(layer.GetSpatialRef().ExportToWkt())
gdal.RasterizeLayer(canvas,[1],layer,burn_values=[255])
Image.fromarray(canvas.ReadAsArray()).convert('1').save(dest/'earth.png')
rows=[]
def deg(v):
    t=v[1:]; n=2 if len(t)%2==0 else 3
    return (int(t[:n])+int(t[n:n+2])/60+int(t[n+2:] or 0)/3600)*(-1 if v[0]=='-' else 1)

for line in Path('/usr/share/zoneinfo/zone.tab').read_text().splitlines():
    if not line or line.startswith('#'):continue
    code,pos,name,*_=line.split('\t')
    lat,lon=map(deg,re.findall(r'[+-]\d+',pos))
    rows.append((name.split('/')[-1].replace('_',' '),code,lat,lon,'city',''))
for kind,tab in [('country','countries'),('region','states_provinces')]:
    layer=src.GetLayer(tab);layer.ResetReading()
    for feature in layer:
        geo=feature.geometry()
        if not geo or geo.IsEmpty():continue
        point=max(geo,key=lambda g:g.GetArea()).PointOnSurface()
        name=feature['NAME'] if kind=='country' else (feature['name'] or feature['gn_name'] or feature['admin'])
        if not name:continue
        code=feature['iso_a2'] or '—'
        extra='' if kind=='country' else ' '.join(filter(None,[feature['woe_name'],feature['gn_name'],feature['admin']]))
        rows.append((name,code,point.GetY(),point.GetX(),kind,extra))
content=''.join(f'{name}\t{cc}\t{lat:.4f}\t{lon:.4f}\t{kind}\t{extra}\n' for name,cc,lat,lon,kind,extra in rows)
(dest/'regions.tsv.gz').write_bytes(gzip.compress(content.encode(),mtime=0))
print(len(rows),len(set(x[1] for x in rows)))
