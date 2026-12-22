from dataclasses import dataclass

@dataclass
class Location:
    latitude: float
    longitude: float

COORDS = {
    "Tunis": (36.8065, 10.1815), "Ariana": (36.8665, 10.1647), "Ben Arous": (36.7531, 10.2280),
    "Manouba": (36.8080, 10.0972), "Nabeul": (36.4561, 10.7376), "Zaghouan": (36.4029, 10.1429),
    "Bizerte": (37.2746, 9.8739), "Beja": (36.7256, 9.1817), "Jendouba": (36.5011, 8.7802),
    "Le Kef": (36.1742, 8.7049), "Siliana": (36.0849, 9.3708), "Sousse": (35.8256, 10.6369),
    "Monastir": (35.7643, 10.8113), "Mahdia": (35.5047, 11.0622), "Kairouan": (35.6781, 10.0963),
    "Kasserine": (35.1676, 8.8365), "Sidi Bouzid": (35.0382, 9.4849), "Sfax": (34.7406, 10.7603),
    "Gafsa": (34.4250, 8.7842), "Tozeur": (33.9197, 8.1335), "Kebili": (33.7044, 8.9690),
    "Gabes": (33.8815, 10.0982), "Medenine": (33.3549, 10.5055), "Tataouine": (32.9297, 10.4518),
}
def geocode_delivery_address(_db, destination):
    gov = str(destination.get("gouvernorat") or "").strip()
    lat, lon = COORDS.get(gov, (35.8256, 10.6369))
    key = "|".join(str(destination.get(k) or "") for k in ("gouvernorat", "delegation", "localite", "rue"))
    jitter = (sum(ord(c) for c in key) % 100) / 10000
    return Location(lat + jitter, lon + jitter)
def nearest_depot(latitude, longitude):
    sousse = (35.8256, 10.6369); kairouan = (35.6781, 10.0963)
    ds = (latitude-sousse[0])**2 + (longitude-sousse[1])**2
    dk = (latitude-kairouan[0])**2 + (longitude-kairouan[1])**2
    return "sousse" if ds <= dk else "kairouan"
