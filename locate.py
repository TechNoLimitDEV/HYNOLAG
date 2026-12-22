"""A single opt-in city lookup. Never send launcher account fields or keep the returned IP."""
import json
import re
from urllib.request import build_opener, HTTPRedirectHandler, Request

from geography import Place
from version import VERSION

URL = 'https://free.freeipapi.com/api/v1/json/'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def parse(data):
    def clean(key):
        value = data.get(key)
        if isinstance(value, str) and value.isprintable() and len(value) <= 90:
            return value.strip()
        return ''

    if not isinstance(data, dict):
        raise ValueError('invalid location')
    cc = clean('countryCode').upper()
    city, region = clean('cityName'), clean('regionName')
    lat, lon = data.get('latitude'), data.get('longitude')
    if (not re.fullmatch('[A-Z]{2}', cc) or not (city or region) or
            type(lat) not in (int, float) or type(lon) not in (int, float) or
            not (-90 <= lat <= 90 and -180 <= lon <= 180)):
        raise ValueError('incomplete location')
    return Place(city or region, cc, round(lat, 2), round(lon, 2),
                 'city' if city else 'region', region if city and city != region else '')


def lookup():
    req = Request(URL, headers={'User-Agent': 'HYNOLAG/'+VERSION, 'Accept':'application/json'})
    with build_opener(NoRedirect).open(req, timeout=6) as response:
        raw = response.read(16385)
        if len(raw) > 16384:
            raise ValueError('oversize response')
        return parse(json.loads(raw))
