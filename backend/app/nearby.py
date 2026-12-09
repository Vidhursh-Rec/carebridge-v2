"""Live nearby places for the demo map, from OpenStreetMap's search service (Nominatim). No key, free.

Usage policy: at most 1 request per second, an identifying User-Agent, results cached (10 min here).
Privacy: the phone's position is rounded to 2 decimals (about 1 km) before it leaves our server,
and nothing about the patient is sent.
The hospital group's own places come first ("<GROUP_BRAND> hospital", ...); if there are none within
about 10 km, ordinary nearby places are returned and the answer says brand_match = false.
"""
import logging
import math
import threading
import time

import httpx

from app.config import GROUP_BRAND

log = logging.getLogger("nearby")
URL = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "CareBridge-demo/1.0 (hospital follow-up demo)"}
BOX_DEG = 0.09           # ~10 km each way
_CACHE: dict[tuple, tuple[float, dict]] = {}
_TTL = 600
_lock = threading.Lock()  # one request at a time, 1 per second
_last = [0.0]

KINDS = {  # our kind -> search words
    "hospital": ["hospital"],
    "clinic": ["clinic"],
    "pharmacy": ["pharmacy"],
    "lab": ["diagnostics"],
}
_TYPE_OF = {"hospital": "hospital", "clinic": "clinic", "doctors": "clinic", "pharmacy": "pharmacy",
            "chemist": "pharmacy", "laboratory": "lab", "dentist": "clinic"}


def _km(lat1, lng1, lat2, lng2) -> float:
    p = math.pi / 180
    a = 0.5 - math.cos((lat2 - lat1) * p) / 2 + math.cos(lat1 * p) * math.cos(lat2 * p) * (1 - math.cos((lng2 - lng1) * p)) / 2
    return 12742 * math.asin(math.sqrt(a))


def _search(q: str, lat: float, lng: float) -> list[dict]:
    with _lock:
        wait = 1.1 - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        try:
            r = httpx.get(URL, headers=HEADERS, timeout=15, params={
                "q": q, "format": "jsonv2", "limit": 40, "bounded": 1, "extratags": 1,
                "viewbox": f"{lng - BOX_DEG},{lat + BOX_DEG},{lng + BOX_DEG},{lat - BOX_DEG}"})
        finally:
            _last[0] = time.time()
    r.raise_for_status()
    return r.json()


def _collect(results: list[dict], kind: str, lat: float, lng: float, seen: set, out: list, brand: str | None = None) -> None:
    for e in results:
        name = e.get("name")
        if not name or (brand and brand.casefold() not in name.casefold()):
            continue
        key = (name.casefold(), round(float(e["lat"]), 3), round(float(e["lon"]), 3))
        if key in seen:
            continue
        seen.add(key)
        tags = e.get("extratags") or {}
        plat, plng = float(e["lat"]), float(e["lon"])
        out.append({
            "id": f"osm:{e.get('osm_type', 'x')}/{e.get('osm_id')}", "name": name,
            "type": _TYPE_OF.get(e.get("type", ""), kind), "specialty": tags.get("healthcare:speciality", ""),
            "address": ", ".join((e.get("display_name") or "").split(", ")[1:4]),
            "phone": tags.get("phone") or tags.get("contact:phone") or "",
            "lat": plat, "lng": plng, "distance_km": round(_km(lat, lng, plat, plng), 1),
            "open_24h": tags.get("opening_hours") == "24/7",
        })


def nearby(lat: float, lng: float, kinds: list[str]) -> dict:
    lat, lng = round(lat, 2), round(lng, 2)  # ~1 km: never send the exact position
    kinds = [k for k in kinds if k in KINDS] or list(KINDS)
    key = (lat, lng, tuple(sorted(kinds)))
    hit = _CACHE.get(key)
    if hit and time.time() - hit[0] < _TTL:
        return hit[1]

    places, seen = [], set()
    for k in kinds:
        for word in KINDS[k]:
            _collect(_search(f"{GROUP_BRAND} {word}", lat, lng), k, lat, lng, seen, places, GROUP_BRAND)
    brand_match = bool(places)
    if not brand_match:  # none of the group's places nearby: show ordinary ones
        for k in kinds:
            _collect(_search(KINDS[k][0], lat, lng), k, lat, lng, seen, places)

    places.sort(key=lambda p: p["distance_km"])
    out = {"source": "openstreetmap", "brand": GROUP_BRAND, "brand_match": brand_match, "places": places[:60]}
    _CACHE[key] = (time.time(), out)
    return out
