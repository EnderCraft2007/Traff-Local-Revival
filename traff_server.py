# -*- coding: utf-8 -*-
"""
Traff helyi szerver (a régi traff.hu szerver pótlása).

Indítás a Traff mappában:
    python traff_server.py
Majd a flashes böngészőben:
    http://127.0.0.1:8000/index.html

Csak a Python beépített moduljait használja, nem kell semmit telepíteni.
Kiszolgálja a játék fájljait ÉS a játék szerverhívásait (data_gateway.php),
a Traffok adatait pedig a traff_save.json fájlba menti.
"""

import json
import re
import os
import sys
import time
import threading
import uuid
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, unquote, parse_qs

HOST = "127.0.0.1"
PORT = 8000

# --- Beállítások ------------------------------------------------------------
# Legyen-e minden Traff "Traffkövet" (tag)? Ha False, a tagságot ki kell
# érdemelni: MEMBER_GAMES darab játékban meg kell nyerni minden olyan szintet,
# ami nem csak tagoknak szól (lásd is_member). A konzol "vip" parancsa után mindenki tag,
# a "novip" után megint csak az eredmények számítanak (beallitas.json; a mentést nem módosítja).
# Tagoknak: Traff Tuning műhely, csak tagoknak szóló játékszintek, plázás tárgyak.
EVERYONE_IS_MEMBER = False
MEMBER_GAMES = 2
TUNING_MEMBERS_ONLY_MSG = "A Traff Tuning csak Traffköveteknek érhető el."
# Ennyi Traffinttal (pénzzel) indul egy új Traff.
START_MONEY = 100
# Ennyi Traffint jár egy megnyert játékért / végignézett meséért.
MONEY_PER_WIN = 2
MONEY_PER_STORY = 2
# Ennyibe kerül az átalakító műhely (a játék is 10-zel számol).
TRANSFORMATION_PRICE = 10
# Ha True, a gondozási értékek (benzin, mosás, ...) naponta 1-gyel csökkennek.
CARE_DECAY_PER_DAY = True
# ---------------------------------------------------------------------------

ROOT = os.path.dirname(os.path.abspath(__file__))
SAVE_FILE = os.environ.get("TRAFF_SAVE") or os.path.join(ROOT, "traff_save.json")

# "uj" mód: a traff.hu 2013-2020-as (újabb) változatának fájljai a Wayback Machine-ről.
# Mind az ujabb_verzio mappában vannak; ha a mappa nincs meg, a játék a régi módon megy.
UJ_DIR = os.path.join(ROOT, "ujabb_verzio")
# Minden konzol-kapcsoló (vip, dev, mod: uj/regi, xmas) egy fájlban, a szerver mellett.
UJ_BEALLITAS = os.path.join(ROOT, "beallitas.json")


def uj_van():
    return os.path.isfile(os.path.join(UJ_DIR, "map.swf"))


def uj_mod():
    """Igaz, ha a konzolon a "new" parancs van érvényben (és megvan az ujabb_verzio mappa)."""
    if not uj_van():
        return False
    try:
        with open(UJ_BEALLITAS, encoding="utf-8") as f:
            return json.load(f).get("mod") == "uj"
    except Exception:
        return False


def uj_beallitas():
    try:
        with open(UJ_BEALLITAS, encoding="utf-8") as f:
            b = json.load(f)
            return b if isinstance(b, dict) else {}
    except Exception:
        return {}


def uj_beallitas_ment(**kw):
    if not uj_van():
        return False
    b = uj_beallitas()
    b.update(kw)
    with open(UJ_BEALLITAS, "w", encoding="utf-8") as f:
        json.dump(b, f)
    return True


def uj_mod_allit(on):
    return uj_beallitas_ment(mod="uj" if on else "regi")


def karacsonyi_idoszak():
    """December 1-jétől január 6-ig (vízkeresztig)."""
    ma = time.localtime()
    return ma.tm_mon == 12 or (ma.tm_mon == 1 and ma.tm_mday <= 6)


def xmas_most():
    """Uj módban a karácsonyi (havas) nyitóképernyő és háttér kell-e. Alapból dátum szerint;
    az "xmas" / "noxmas" parancs kényszeríti, az "autoxmas" visszaállítja."""
    x = uj_beallitas().get("xmas", "auto")
    if x == "be":
        return True
    if x == "ki":
        return False
    return karacsonyi_idoszak()

CAR_FIELDS = ["car_type", "car_color_idx", "car_hair_type", "car_hair_color_idx",
              "car_wheel_color_idx", "car_eye_color_idx", "car_logo_idx"]
CARE_FIELDS = ["tc_happy_val", "tc_fuel_val", "tc_wheels_val", "tc_wash_val", "tc_accu_val"]
# SAVECARE "name" mező -> userData mező
CARE_NAME_MAP = {
    "happy": "tc_happy_val", "fuel": "tc_fuel_val", "wheel": "tc_wheels_val",
    "wheels": "tc_wheels_val", "wash": "tc_wash_val", "accu": "tc_accu_val",
}
# Ennyi traffintba kerül a teljes feltöltés (gumis, benzinkút, szervíz/akku, mosó) –
# mindegyik gépbe bedobunk egy érmét (a ládán a szám az érme bedobásakor csökken)
CARE_PRICES = {"tc_fuel_val": 1, "tc_wheels_val": 1, "tc_accu_val": 1, "tc_wash_val": 1}
PLAZA_TYPES = ["bracket", "ceiling", "poster", "carpet", "wallpaper", "lamp"]


# --- Mentés -----------------------------------------------------------------
def load_db():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, encoding="utf-8") as f:
                db = json.load(f)
            db.setdefault("next_id", 1)
            db.setdefault("cars", {})
            db.setdefault("sessions", {})
            for car in db["cars"].values():  # régi mentés: a kupákból szintenkénti adat
                for g in (car.get("games") or {}).values():
                    if isinstance(g, dict) and not any(k.startswith("level") for k in g):
                        for lv in range(1, int(g.get("cup") or 0) + 1):
                            g["level%d" % lv] = {"played": 1, "won": 1}
            return db
        except Exception as e:  # sérült fájl: ne vesszen el, nevezzük át
            bad = SAVE_FILE + ".hibas_" + str(int(time.time()))
            os.replace(SAVE_FILE, bad)
            print("!! A mentés nem olvasható, átneveztem:", bad, e)
    return {"next_id": 1, "cars": {}, "sessions": {}}


def save_db(db):
    tmp = SAVE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=1)
    os.replace(tmp, SAVE_FILE)


DB = load_db()
LOCK = threading.Lock()  # egyszerre csak egy kérés módosítja a mentést


# --- Régi traff.hu mentések (Flash .sol sütik) beolvasása --------------------
def _amf3_read(d, p):
    """Minimális AMF3 olvasó a Flash SharedObject (.sol) fájlokhoz."""
    st, ob, tr = [], [], []
    pos = [p]

    def u8():
        v = d[pos[0]]
        pos[0] += 1
        return v

    def u29():
        v = 0
        for i in range(4):
            b = u8()
            if i < 3:
                v = (v << 7) | (b & 0x7f)
                if not b & 0x80:
                    return v
            else:
                return (v << 8) | b
        return v

    def rstr():
        h = u29()
        if not h & 1:
            return st[h >> 1]
        n = h >> 1
        v = d[pos[0]:pos[0] + n].decode("utf-8", "replace")
        pos[0] += n
        if v:
            st.append(v)
        return v

    def val():
        t = u8()
        if t in (0, 1):
            return None
        if t in (2, 3):
            return t == 3
        if t == 4:
            v = u29()
            return v - (1 << 29) if v & (1 << 28) else v
        if t == 5:
            import struct
            v = struct.unpack(">d", d[pos[0]:pos[0] + 8])[0]
            pos[0] += 8
            return v
        if t == 6:
            return rstr()
        if t == 9:
            h = u29()
            if not h & 1:
                return ob[h >> 1]
            arr, extra = [], {}
            ob.append(arr)
            while True:
                k = rstr()
                if k == "":
                    break
                extra[k] = val()
            for _ in range(h >> 1):
                arr.append(val())
            return extra or arr
        if t == 10:
            h = u29()
            if not h & 1:
                return ob[h >> 1]
            if h & 2:
                trait = {"dyn": bool(h & 8), "names": []}
                rstr()
                for _ in range(h >> 4):
                    trait["names"].append(rstr())
                tr.append(trait)
            else:
                trait = tr[h >> 2]
            o = {}
            ob.append(o)
            for k in trait["names"]:
                o[k] = val()
            if trait["dyn"]:
                while True:
                    k = rstr()
                    if k == "":
                        break
                    o[k] = val()
            return o
        raise ValueError("ismeretlen AMF3 típus: %d" % t)

    out = {}
    while pos[0] < len(d):
        k = rstr()
        out[k] = val()
        pos[0] += 1  # lezáró 0 bájt
    return out


def read_sol(path):
    import struct
    with open(path, "rb") as f:
        d = f.read()
    p = 16
    n = struct.unpack(">H", d[p:p + 2])[0]
    p += 2 + n
    version = struct.unpack(">I", d[p:p + 4])[0]
    if version != 3:
        return {}
    return _amf3_read(d, p + 4)


def import_old_saves():
    """A saves mappában talált régi Traffokat felveszi (ha még nincsenek meg)."""
    folder = os.environ.get("TRAFF_SAVES") or os.path.join(ROOT, "saves")  # TRAFF_SAVES: csak teszteléshez
    if not os.path.isdir(folder):
        return
    found = {}
    for dirpath, _, files in os.walk(folder):
        for fn in files:
            if fn != "traff.hu.sol":
                continue
            try:
                data = read_sol(os.path.join(dirpath, fn))
            except Exception as e:
                print("   nem olvasható:", os.path.join(dirpath, fn), e)
                continue
            for c in (data.get("cars") or {}).values():
                if isinstance(c, dict) and c.get("id"):
                    old = found.get(c["id"])
                    if old is None or str(c.get("lastlogin", "")) > str(old.get("lastlogin", "")):
                        if old is not None:  # a pénzt a legnagyobb ismert értékből vesszük
                            c = dict(c, money=max(int(c.get("money") or 0), int(old.get("money") or 0)))
                        found[c["id"]] = c
                    elif old is not None:
                        old["money"] = max(int(c.get("money") or 0), int(old.get("money") or 0))
    changed = False
    for cid, c in found.items():
        if str(cid) in DB["cars"] or str(cid) in (DB.get("torolt_traffok") or {}):
            continue  # megvan, vagy a Tuning műhelyben törölték
        car = new_car({})
        DB["cars"].pop(str(car["id"]), None)
        DB["next_id"] -= 1
        car["id"] = cid
        for k in CAR_FIELDS + CARE_FIELDS + ["money", "regmark", "email", "car_name",
                                             "newsletter", "tk_package_id", "regtime"]:
            if c.get(k) not in (None, ""):
                car[k] = c[k]
        car["surname"] = c.get("car_surname") or c.get("surname") or ""
        car["forename"] = c.get("car_forename") or c.get("forename") or ""
        car["gender"] = c.get("car_gender") or c.get("gender") or ""
        if car["gender"] == "-":
            car["gender"] = ""
        car["car_gender"] = car["gender"]
        car["last_login"] = now_str()
        DB["cars"][str(cid)] = car
        changed = True
        print("Régi Traff beolvasva: %s (rendszám: %s, Traffint: %s)"
              % (car.get("car_name"), car.get("regmark"), car.get("money")))
    if changed:
        save_db(DB)


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


_FREE_LEVELS = None


def free_levels():
    """Játékonként azok a szintek (1-10), amelyek nem csak tagoknak szólnak (config.txt: rightsNNN, "m" = csak tag).
    Ha egy játék kétszer szerepel (pl. cross), csak az számít, ami mindkettőben szabad."""
    global _FREE_LEVELS
    if _FREE_LEVELS is None:
        out = {}
        try:
            with open(os.path.join(ROOT, "swf", "hu", "config.txt"), encoding="utf-8-sig") as f:
                g = json.load(f)["module"]["game"]
            for k, name in g.items():
                if k.startswith("game") and k[4:].isdigit():
                    rights = str(g.get("rights" + k[4:], "")).split(",")
                    lv = {i + 1 for i, r in enumerate(rights[:10]) if r.strip() != "m"} or set(range(1, 11))
                    out[name] = out[name] & lv if name in out else lv
        except Exception as e:
            print("!! config.txt (játékszintek) nem olvasható:", e)
        _FREE_LEVELS = out
    return _FREE_LEVELS


def completed_games(car):
    """Azok a játékok, amelyeknek minden nem csak tagoknak szóló szintjét megnyerte."""
    done = []
    for name, g in (car.get("games") or {}).items():
        levels = free_levels().get(name, set(range(1, 11)))
        if isinstance(g, dict) and all(int((g.get("level%d" % i) or {}).get("won") or 0) > 0 for i in levels):
            done.append(name)
    return done


# A konzolparancsok kapcsolói (vip / novip, dev / nodev). A mentést nem módosítják.
SZERVER_BEALLITAS = UJ_BEALLITAS  # ugyanaz a beallitas.json


def szerver_beallitas():
    try:
        with open(SZERVER_BEALLITAS, encoding="utf-8") as f:
            b = json.load(f)
            return b if isinstance(b, dict) else {}
    except Exception:
        return {}


def szerver_beallitas_ment(**kw):
    b = szerver_beallitas()
    b.update(kw)
    with open(SZERVER_BEALLITAS, "w", encoding="utf-8") as f:
        json.dump(b, f)


def vip_mod():
    """A konzol vip / novip kapcsolója. vip: minden bejelentkező Traff Traffkövet (tag), a mentésben
    lévő értékektől függetlenül. novip: csak az eredmények számítanak."""
    b = szerver_beallitas()
    if "vip" in b:
        return bool(b["vip"])
    # régebbi változat: ott a vip parancs a Traffokra írta rá; ha ilyen van, maradjon érvényben
    return any(c.get("vip") for c in DB.get("cars", {}).values())


def vip_allit(on):
    szerver_beallitas_ment(vip=bool(on))


# dev / nodev: kiíródjanak-e a fejlesztői sorok (kérések, válaszok, hiányzó fájlok, jelzések)
DEV = bool(szerver_beallitas().get("dev", False))


def dev(*args):
    if DEV:
        print(*args)


def is_member(car):
    """Tag-e a Traff: EVERYONE_IS_MEMBER, a vip kapcsoló, vagy MEMBER_GAMES játékot végigvitt."""
    if EVERYONE_IS_MEMBER or vip_mod():
        return True
    return len(completed_games(car)) >= MEMBER_GAMES


def public_car(car):
    """Az a rész, amit a játék userData-ként kap."""
    d = {k: v for k, v in car.items() if k not in ("games", "stories", "plaza", "last_login")}
    d["tm_member"] = 1 if is_member(car) else 0
    # Saját (PNG) kozmetikumok beállításai a módosított carnew.swf-nek
    reg = load_custom()
    for slot in TUNING_SLOTS + ["logo"]:
        idx = d.get("car_logo_idx" if slot == "logo" else slot + "Index")
        item = reg["items"].get(str(idx)) if isinstance(idx, int) and idx >= 1000 else None
        if item:
            d["custom_" + slot] = {k: item.get(k) for k in CUSTOM_KEYS}
        else:
            d.pop("custom_" + slot, None)
    return d


# --- Tuning műhely (a hiányzó pimp.swf pótlása) ------------------------------
# A Traff kozmetikumai (a carnew.swf rajzolja ki)
TUNING_SLOTS = ["hair", "face", "eye", "bottom"]
# A garázs díszei (a garage2.swf rajzolja ki; a car["plaza"]-ban tárolva)
DECOR_SLOTS = ["wallpaper", "carpet", "bracket", "poster", "lamp", "ceiling"]
# A Traff jele (az ajtón; a carnew.swf LOGO eleme), a car_logo_idx-ben tárolva
ALL_SLOTS = TUNING_SLOTS + ["logo"] + DECOR_SLOTS
BUILTIN_COUNTS = {"hair": 18, "face": 7, "eye": 7, "bottom": 5, "logo": 25,
                  "wallpaper": 6, "carpet": 15, "bracket": 10, "poster": 10, "lamp": 6, "ceiling": 14}
GAME_COLORS = [6710886, 52479, 26367, 10066176, 13395456, 13434624, 16737792, 16763904,
               16777215, 16751103, 10066329, 16711680, 10027008, 6684774, 3342336, 52224,
               39321, 13369344, 16750848, 3368448, 6749952, 3381657, 6737151, 10092543,
               10027212, 13369497, 16711884, 16737996, 6697728, 10040115, 13369446,
               13408563, 0, 13421772]
# A saját képek helye: custom_kozmetikumok/<típus>/<azonosító>.png
CUSTOM_DIR = os.environ.get("TRAFF_CUSTOM") or os.path.join(ROOT, "custom_kozmetikumok")
CUSTOM_LIST = os.path.join(CUSTOM_DIR, "lista.json")
CUSTOM_KEYS = ("x", "y", "scale", "rot", "flip", "v", "frames", "cols", "fw", "fh", "fd")


def custom_png(slot, cid):
    return os.path.join(CUSTOM_DIR, slot, "%s.png" % cid)


def migrate_custom():
    """A régi custom_kozmetikumok/<típus>_<id>.png fájlokat típus szerinti mappákba rakja."""
    if not os.path.isdir(CUSTOM_DIR):
        return
    for fn in os.listdir(CUSTOM_DIR):
        base, _, ext = fn.partition(".")
        slot, _, cid = base.rpartition("_")
        if slot in ALL_SLOTS and cid.isdigit() and ext in ("png", "png.torolt"):
            os.makedirs(os.path.join(CUSTOM_DIR, slot), exist_ok=True)
            os.replace(os.path.join(CUSTOM_DIR, fn), os.path.join(CUSTOM_DIR, slot, cid + "." + ext))
            print("   Saját kép áthelyezve: %s -> %s/%s.%s" % (fn, slot, cid, ext))


def load_custom():
    if os.path.exists(CUSTOM_LIST):
        try:
            with open(CUSTOM_LIST, encoding="utf-8") as f:
                reg = json.load(f)
            reg.setdefault("next_id", 1001)
            reg.setdefault("items", {})
            return reg
        except Exception as e:
            print("!! custom_kozmetikumok/lista.json nem olvasható:", e)
    return {"next_id": 1001, "items": {}}


def save_custom(reg):
    os.makedirs(CUSTOM_DIR, exist_ok=True)
    tmp = CUSTOM_LIST + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=1)
    os.replace(tmp, CUSTOM_LIST)


def public_plaza(car):
    """A garázs díszei a garage2.swf-nek; saját képnél a beállításokkal együtt."""
    reg = load_custom()
    out = {}
    for t, v in (car.get("plaza") or {}).items():
        v = dict(v)
        try:
            idx = int(v.get("frameindex") or 0)
        except (TypeError, ValueError):
            idx = 0
        item = reg["items"].get(str(idx)) if idx >= 1000 else None
        if item:
            v["custom"] = {k: item.get(k) for k in CUSTOM_KEYS}
        out[t] = v
    return out


def tuning_car(car_id=None):
    if car_id and str(car_id) in DB["cars"]:
        return DB["cars"][str(car_id)]
    if not DB["cars"]:
        return None
    return max(DB["cars"].values(), key=lambda x: str(x.get("last_login", "")))


def _num(v, default, lo=None, hi=None):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return default
    if lo is not None:
        v = max(lo, v)
    if hi is not None:
        v = min(hi, v)
    return v


def slot_state(car, s):
    if s == "logo":
        return {"index": int(car.get("car_logo_idx") or 0), "color": 0}
    if s in TUNING_SLOTS:
        return {"index": int(car.get(s + "Index") or 0), "color": int(car.get(s + "Color") or 0)}
    p = (car.get("plaza") or {}).get(s) or {}
    try:
        return {"index": int(p.get("frameindex") or 0), "color": 0}
    except (TypeError, ValueError):
        return {"index": 0, "color": 0}


TUNING_JEL = {"open": 0, "done": 0, "dest": "garage", "modul": 0, "unnep": 0}  # unnep: ennyiszer lett valaki most Traffkövet (tűzijáték az oldalon)
BOOT_ID = str(time.time())  # minden (újra)indításkor új: a játék ablaka ebből tudja, hogy újra kell töltenie


def tuning_api(path, req):
    """A tuning panel kérései. Visszaad: (http_kód, válasz_dict)."""
    reg = load_custom()
    car = tuning_car(req.get("car"))
    action = path.rsplit("/", 1)[-1]

    if car is not None and not is_member(car):
        return 403, {"ok": False, "error": TUNING_MEMBERS_ONLY_MSG}

    if action == "state":
        cars = [{"id": c["id"], "name": c.get("car_name") or ("Traff #%s" % c["id"]),
                 "regmark": c.get("regmark", "")} for c in DB["cars"].values()]
        info = None
        if car:
            info = {"id": car["id"], "name": car.get("car_name", ""), "car_type": car.get("car_type"),
                    "slots": {s: slot_state(car, s) for s in ALL_SLOTS},
                    # a Traff-nézőnek (tuning/traff_nezo.swf) – csak a kinézet, személyes adat nélkül
                    "game": {k: v for k, v in public_car(car).items()
                             if k not in ("email", "surname", "forename", "regmark", "regtime")}}
        return 200, {"ok": True, "car": info, "cars": cars, "builtin": BUILTIN_COUNTS,
                     "colors": ["#%06x" % c for c in GAME_COLORS],
                     "custom": [dict(v, id=int(k)) for k, v in sorted(reg["items"].items())]}

    if car is None:
        return 400, {"ok": False, "error": "Még nincs Traff. Előbb lépj be a játékban."}

    if action == "delete_car":
        cid = str(req.get("id"))
        torlendo = DB["cars"].get(cid)
        if torlendo is None:
            return 404, {"ok": False, "error": "nincs ilyen Traff"}
        aktiv = tuning_car(None)  # akivel most bent vagy a játékban (legutóbb belépett)
        if aktiv is not None and str(aktiv["id"]) == cid:
            return 400, {"ok": False, "error": "Ezzel a Traffal vagy most bent a játékban, őt nem lehet törölni."}
        if len(DB["cars"]) <= 1:
            return 400, {"ok": False, "error": "Az utolsó Traffot nem lehet törölni."}
        DB["cars"].pop(cid)
        torlendo["torolve"] = now_str()
        DB.setdefault("torolt_traffok", {})[cid] = torlendo  # visszaállítható: innen vissza lehet tenni a "cars" alá
        for sid in [k for k, v in DB["sessions"].items() if str(v) == cid]:
            DB["sessions"].pop(sid, None)
        save_db(DB)
        print("Traff törölve a Tuning műhelyben: %s (rendszám: %s) – a mentés \"torolt_traffok\" részében megmaradt"
              % (torlendo.get("car_name"), torlendo.get("regmark")))
        return 200, {"ok": True}

    if action == "equip":
        slot = req.get("slot")
        if slot not in ALL_SLOTS:
            return 400, {"ok": False, "error": "ismeretlen hely"}
        idx = int(_num(req.get("index"), 0, 0))
        if 0 < idx < 1000 and idx > BUILTIN_COUNTS[slot]:
            return 400, {"ok": False, "error": "nincs ilyen beépített elem"}
        if idx >= 1000:
            item = reg["items"].get(str(idx))
            if not item or item.get("slot") != slot:
                return 400, {"ok": False, "error": "nincs ilyen saját kép ezen a helyen"}
        if slot == "logo":
            car["car_logo_idx"] = idx
        elif slot in TUNING_SLOTS:
            car[slot + "Index"] = idx
            if "color" in req:
                car[slot + "Color"] = int(_num(req.get("color"), 0, 0, len(GAME_COLORS) - 1))
        else:
            car.setdefault("plaza", {})
            if idx == 0:
                car["plaza"].pop(slot, None)        # alapértelmezett dísz
            else:
                car["plaza"][slot] = {"frameindex": idx}
        save_db(DB)
        return 200, {"ok": True}

    if action == "upload":
        import base64
        slot = req.get("slot")
        if slot not in ALL_SLOTS:
            return 400, {"ok": False, "error": "ismeretlen hely"}
        data = str(req.get("png") or "")
        if "," in data:
            data = data.split(",", 1)[1]
        try:
            raw = base64.b64decode(data)
        except Exception:
            return 400, {"ok": False, "error": "hibás kép"}
        if raw[:8] != b"\x89PNG\r\n\x1a\n":
            return 400, {"ok": False, "error": "csak PNG képet lehet feltölteni"}
        if len(raw) > 20 * 1024 * 1024:
            return 400, {"ok": False, "error": "a kép legfeljebb 20 MB lehet"}
        # Animált GIF: a panel képkocka-lapot (PNG) küld, mellé az eredeti GIF-et
        anim = None
        a = req.get("anim")
        if isinstance(a, dict):
            try:
                frames = int(a.get("frames")); cols = int(a.get("cols"))
                fw = int(a.get("fw")); fh = int(a.get("fh"))
                fd = ",".join(str(max(20, min(10000, int(x)))) for x in str(a.get("fd", "")).split(",")[:frames])
                if 2 <= frames <= 400 and 1 <= cols <= frames and 1 <= fw <= 2048 and 1 <= fh <= 2048:
                    anim = {"frames": frames, "cols": cols, "fw": fw, "fh": fh, "fd": fd}
            except (TypeError, ValueError):
                anim = None
        gif_raw = None
        if anim and req.get("gif"):
            g = str(req.get("gif"))
            g = g.split(",", 1)[1] if "," in g else g
            try:
                gif_raw = base64.b64decode(g)
            except Exception:
                gif_raw = None
            if gif_raw is not None and gif_raw[:4] != b"GIF8":
                gif_raw = None
        cid = reg["next_id"]
        reg["next_id"] += 1
        os.makedirs(os.path.join(CUSTOM_DIR, slot), exist_ok=True)
        with open(custom_png(slot, cid), "wb") as f:
            f.write(raw)
        if gif_raw:
            with open(custom_png(slot, cid)[:-4] + ".gif", "wb") as f:
                f.write(gif_raw)
        name = str(req.get("name") or "").strip()[:40] or ("Saját #%d" % cid)
        reg["items"][str(cid)] = {"slot": slot, "name": name, "x": 0, "y": 0, "scale": 1,
                                  "rot": 0, "flip": False, "v": 1}
        if anim:
            reg["items"][str(cid)].update(anim)
            reg["items"][str(cid)]["gif"] = bool(gif_raw)
        save_custom(reg)
        print("   Új saját kép: %s (%s, #%d)" % (name, slot, cid))
        return 200, {"ok": True, "id": cid}

    if action == "update":
        item = reg["items"].get(str(req.get("id")))
        if not item:
            return 404, {"ok": False, "error": "nincs ilyen saját kép"}
        if "name" in req:
            item["name"] = str(req["name"]).strip()[:40] or item["name"]
        item["x"] = _num(req.get("x"), item["x"], -500, 500)
        item["y"] = _num(req.get("y"), item["y"], -500, 500)
        item["scale"] = _num(req.get("scale"), item["scale"], 0.05, 10)
        item["rot"] = _num(req.get("rot"), item["rot"], -360, 360)
        item["flip"] = bool(req.get("flip", item.get("flip")))
        item["v"] = int(item.get("v", 1)) + 1
        save_custom(reg)
        return 200, {"ok": True}

    if action == "delete":
        cid = str(req.get("id"))
        item = reg["items"].pop(cid, None)
        if not item:
            return 404, {"ok": False, "error": "nincs ilyen saját kép"}
        save_custom(reg)
        png = custom_png(item["slot"], cid)
        for f in (png, png[:-4] + ".gif"):
            if os.path.exists(f):
                os.replace(f, f + ".torolt")  # nem végleges törlés: átnevezve megmarad
        for c in DB["cars"].values():
            if str(c.get(item["slot"] + "Index")) == cid:
                c[item["slot"] + "Index"] = 0
            p = c.get("plaza") or {}
            if str((p.get(item["slot"]) or {}).get("frameindex")) == cid:
                p.pop(item["slot"], None)
        save_db(DB)
        print("   Saját kép törölve: %s (%s, #%s)" % (item.get("name"), item["slot"], cid))
        return 200, {"ok": True}

    return 404, {"ok": False, "error": "ismeretlen művelet"}


def find_car_by_regmark(regmark):
    for car in DB["cars"].values():
        if str(car.get("regmark", "")) == str(regmark):
            return car
    return None


def new_car(src):
    cid = DB["next_id"]
    DB["next_id"] += 1
    car = {
        "id": cid,
        "car_type": 1, "car_color_idx": 4, "car_hair_type": 3, "car_hair_color_idx": 4,
        "car_wheel_color_idx": 3, "car_eye_color_idx": 11, "car_logo_idx": 2,
        "newsletter": False, "name_address_present": True, "email_present": True,
        "tc_happy_val": 10, "tc_fuel_val": 10, "tc_wheels_val": 10,
        "tc_wash_val": 10, "tc_accu_val": 10,
        "money": START_MONEY, "tm_member": 1 if EVERYONE_IS_MEMBER else 0,
        "tk_package_id": 1, "car_name": "", "surname": "", "forename": "", "gender": "",
        "regmark": "", "email": "",
        "games": {}, "stories": {}, "plaza": {}, "last_login": now_str(),
    }
    for k in CAR_FIELDS:
        if isinstance(src.get(k), (int, float)):
            car[k] = int(src[k])
    if not car["car_type"]:
        car["car_type"] = 1  # 0 a demó Traff, igazi Traff 1..8 lehet
    for k in ("regmark", "email", "car_name", "surname", "forename", "gender"):
        if src.get(k):
            car[k] = src[k]
    DB["cars"][str(cid)] = car
    return car


def apply_care_decay(car):
    if not CARE_DECAY_PER_DAY:
        return
    try:
        last = datetime.strptime(car.get("last_login", now_str()), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return
    days = (datetime.now() - last).days
    if days > 0:
        for k in CARE_FIELDS:
            car[k] = max(0, int(car.get(k, 10)) - days)


def start_session(car):
    sid = uuid.uuid4().hex
    DB["sessions"][sid] = car["id"]
    return sid


def ok(req, car=None, **extra):
    """Sikeres válasz. A sessid/userid-t a játék minden OK válaszból átveszi."""
    r = {"result": "OK", "sessid": req.get("sessid") or "", "userid": req.get("userid") or 0}
    if car is not None:
        r["userid"] = car["id"]
    r.update(extra)
    return r


def err(req, code):
    return {"result": "ERROR", "error": code,
            "sessid": req.get("sessid") or "", "userid": req.get("userid") or 0}


def current_car(req):
    uid = req.get("userid")
    try:
        uid = int(uid)
    except (TypeError, ValueError):
        return None
    return DB["cars"].get(str(uid)) if uid else None


def plaza_catalog():
    cat = {}
    for t in PLAZA_TYPES:
        cat[t] = {"frame_%d" % i: {"price": 5 + (i % 5) * 5, "memberonly": 1 if i % 4 == 0 else 0}
                  for i in range(1, 101)}
    return cat


# --- Parancsok --------------------------------------------------------------
def handle(req):
    cmd = req.get("command", "")
    car = current_car(req)

    if cmd in ("LOGIN", "LOGINWITHNAME"):
        data = req.get("data") or req
        regmark = data.get("regmark", "")
        car = find_car_by_regmark(regmark) if regmark else None
        if car is None and cmd == "LOGINWITHNAME" and data.get("car_name"):
            car = next((c for c in DB["cars"].values()
                        if c.get("car_name") == data.get("car_name")), None)
        if car is None:
            # Ismeretlen rendszám. Új Traff csak az "új Traff" módban jön létre
            # (index.html?userid=uj -> a betöltött Traff azonosítója 0); különben
            # a játék kiírja, hogy "Sajnos ez a rendszám nem jó".
            try:
                betoltott = int(data.get("id") or 0)
            except (TypeError, ValueError):
                betoltott = 0
            if betoltott != 0 or not regmark:
                print("   Ismeretlen rendszám, elutasítva:", regmark)
                return err(req, "err_wrong_regmark")
            car = new_car(data)
            print("   Új Traff létrehozva, rendszám:", regmark, "id:", car["id"])
        apply_care_decay(car)
        car["last_login"] = now_str()
        sid = start_session(car)
        save_db(DB)
        r = ok(req, car, data=public_car(car))
        r["sessid"] = sid
        return r

    if cmd == "GETCARDATA":
        # A rendszám-képernyő csak igazi (nem demó) Traffal működik, ezért
        # index.html?userid=... esetén innen kapja meg a Traff kinézetét.
        c = DB["cars"].get(str(req.get("id")))
        if c is None and str(req.get("id")) == "auto" and DB["cars"]:
            c = max(DB["cars"].values(), key=lambda x: str(x.get("last_login", "")))
        if c is None:  # pl. userid=uj: egy alap Traff, új rendszámhoz
            c = {"id": 0, "car_type": 1, "car_color_idx": 4, "car_hair_type": 3,
                 "car_hair_color_idx": 4, "car_wheel_color_idx": 3, "car_eye_color_idx": 11,
                 "car_logo_idx": 2, "money": START_MONEY}
            return ok(req, data=dict(c))
        d = public_car(c)
        d.pop("regmark", None)  # a rendszámot be kell írni
        return ok(req, data=d)

    if cmd == "LOGOUT":
        DB["sessions"].pop(req.get("sessid") or "", None)
        return {"result": "OK", "sessid": "", "userid": 0}

    if cmd in ("OCCUPIED_EYE_COLORS", "OCCUPIED_LOGOS", "OCCUPIED_NAMES"):
        return ok(req, car, data=[])  # helyben semmi sem foglalt

    if cmd == "NAMES":
        return ok(req, car, forenames={"male": [], "female": []}, surnames=[])

    # Innentől bejelentkezett Traff kell
    if car is None:
        if cmd in ("GARAGEDATA", "GET_PLAZA"):
            r = ok(req, data={}, games={}, stories={}, plaza={}, time="")
            if cmd == "GET_PLAZA":
                r["plaza"] = plaza_catalog()
            return r
        if cmd in ("SAVEGAMESTART", "SAVESTORYSTART", "SAVESTORYSCENE", "VOTE"):
            return ok(req)
        return err(req, "err_not_logged_in")

    if cmd == "GARAGEDATA":
        return ok(req, car, data=public_car(car), games=car["games"],
                  stories=car["stories"], plaza=public_plaza(car), time=car.get("last_login", ""))

    if cmd == "GET_PLAZA":
        return ok(req, car, data=public_car(car), plaza=plaza_catalog())

    if cmd == "SAVE_PLAZA":
        d = req.get("data") or {}
        t, frame = d.get("typeid"), d.get("frameindex")
        item = plaza_catalog().get(t, {}).get("frame_%s" % frame)
        if item is None:
            return err(req, "err_unknown_item")
        if (car["plaza"].get(t) or {}).get("frameindex") == frame:
            return err(req, "err_already_selected")
        if item["memberonly"] and not is_member(car):
            return err(req, "err_not_member")
        if car["money"] < item["price"]:
            return err(req, "err_not_enough_money")
        car["money"] -= item["price"]
        car["plaza"][t] = {"frameindex": frame}
        save_db(DB)
        return ok(req, car, data=public_car(car))

    if cmd == "SAVECARE":
        field = CARE_NAME_MAP.get(str(req.get("name")), str(req.get("name")))
        if field in CARE_FIELDS:
            uj = int(req.get("value", 10))
            regi = int(car.get(field) or 0)
            ar = CARE_PRICES.get(field, 0)
            if ar and uj >= 10 and regi < 10:
                if int(car.get("money") or 0) < ar:
                    dev("   Nincs elég traffint a feltöltéshez:", field)
                    return err(req, "err_not_enough_money")
                car["money"] = int(car.get("money") or 0) - ar
                dev("   Feltöltés: %s, -%d traffint (maradt: %d)" % (field, ar, car["money"]))
            car[field] = uj
            save_db(DB)
        return ok(req, car, data=public_car(car))

    if cmd == "SAVEGAMESTART":
        return ok(req, car)

    if cmd == "SAVEGAMEEND":
        name = str(req.get("name"))
        volt_tag = is_member(car)
        g = car["games"].setdefault(name, {"cup": 0, "played": 0, "won": 0})
        try:
            level = max(1, min(10, int(float(req.get("level") or 1))))
        except ValueError:
            level = 1
        # A játékok szintenként nézik: games[név]["levelN"].won > 0 -> a következő szint nyitva
        lv = g.setdefault("level%d" % level, {"played": 0, "won": 0})
        g["played"] += 1
        lv["played"] += 1
        if req.get("win") in (True, 1, "1", "true"):
            g["won"] += 1
            lv["won"] += 1
            g["cup"] = max(int(g.get("cup") or 0), level)  # a garázs polcán a legnagyobb kupa
            car["money"] += MONEY_PER_WIN
        save_db(DB)
        extra = {}
        if not volt_tag and is_member(car):
            # Most lett Traffkövet: a main.swf ünnepi ablakot nyit és a fejléc aranyra vált,
            # az oldal (tuning/overlay.js) pedig tűzijátékot mutat.
            extra["new_member"] = 1
            # Lány Traffnak lány-ujjongás, ha megvan a hangfájl (swf/hu/sound/lany_hurra.mp3)
            lany = (car.get("car_gender") or car.get("gender") or "") == "female"
            if lany and os.path.isfile(os.path.join(ROOT, "swf", "hu", "sound", "lany_hurra.mp3")):
                extra["hurra"] = "lany"
            TUNING_JEL["unnep"] += 1
            print("   *** %s most lett Traffkövet! (kész játékok: %s)" % (
                car.get("car_name") or car.get("regmark", ""), ", ".join(completed_games(car))))
        return ok(req, car, data=public_car(car), games=car["games"], **extra)

    if cmd in ("SAVESTORYSTART", "SAVESTORYSCENE"):
        return ok(req, car)

    if cmd == "SAVESTORYEND":
        sid = str(req.get("id"))
        car["stories"][sid] = int(car["stories"].get(sid, 0)) + 1
        car["money"] += MONEY_PER_STORY
        save_db(DB)
        return ok(req, car, data=public_car(car))

    if cmd == "SAVECARNAME":
        for k_req, k_car in (("car_name", "car_name"), ("surname", "surname"),
                             ("forename", "forename"), ("gender", "gender")):
            if req.get(k_req) is not None:
                car[k_car] = req[k_req]
        car["car_gender"] = car.get("gender", "")  # a garázs car_gender néven olvassa
        save_db(DB)
        return ok(req, car, data=public_car(car))

    if cmd == "TRANSFORMATION_TRAFF":
        d = req.get("data") or {}
        if car["money"] < TRANSFORMATION_PRICE:
            return err(req, "err_not_enough_money")
        for k in CAR_FIELDS:
            if isinstance(d.get(k), (int, float)):
                car[k] = int(d[k])
        car["money"] -= TRANSFORMATION_PRICE
        save_carimg(car, d.get("carimg"))
        save_db(DB)
        return ok(req, car, data=public_car(car))

    tjel = (req.get("data") or {}) if cmd == "SAVEPIMP" else {}
    if isinstance(tjel, dict) and tjel.get("tuning"):
        # A térkép a Trafftuning behajtónál ezen a csatornán jelez (lásd /tuning/jel/)
        kind = str(tjel.get("tuning"))
        if kind == "open" and not is_member(car):
            dev("-- tuning műhely: nem tag, nem nyílik meg")
            return ok(req, car, tuning=dict(TUNING_JEL, kind="denied", msg=TUNING_MEMBERS_ONLY_MSG))
        if kind == "open":
            TUNING_JEL["open"] += 1
            dev("-- tuning műhely: behajtás a térképen")
        elif kind == "log":
            dev("-- térkép jelzés:", tjel.get("m"))
        return ok(req, car, tuning=dict(TUNING_JEL, kind=kind))

    if cmd in ("SAVEPIMP", "SAVECARPHOTO"):
        save_carimg(car, (req.get("data") or {}).get("carimg"))
        return ok(req, car, data=public_car(car))

    if cmd == "REGISTRATION":
        return ok(req, car, data=public_car(car))

    if cmd in ("SENDEMAIL", "REMINDER", "SUBSCRIBE", "UNSUBSCRIBE", "SUBSCRIBE_MODIFY", "VOTE"):
        return ok(req, car)  # helyben nincs e-mail küldés

    if cmd == "PAYMENT_SMS_CODE":
        return err(req, "err_payment_sms_system_disabled")

    dev("   !! Ismeretlen parancs:", cmd)
    return err(req, "err_command_unknown")


def save_carimg(car, b64):
    """A játék által küldött Traff-képet elmenti a traff_kepek mappába."""
    if not b64:
        return
    import base64
    try:
        folder = os.path.join(ROOT, "traff_kepek")
        os.makedirs(folder, exist_ok=True)
        raw = base64.b64decode(b64)
        ext = ".png" if raw[:4] == b"\x89PNG" else ".jpg" if raw[:2] == b"\xff\xd8" else ".bin"
        with open(os.path.join(folder, "traff_%s_%s%s" % (car["id"], int(time.time()), ext)), "wb") as f:
            f.write(raw)
    except Exception as e:
        print("   kép mentése nem sikerült:", e)


# --- HTTP -------------------------------------------------------------------
CROSSDOMAIN = b"""<?xml version="1.0"?>
<cross-domain-policy><allow-access-from domain="*" /></cross-domain-policy>"""


class Handler(SimpleHTTPRequestHandler):
    extensions_map = dict(SimpleHTTPRequestHandler.extensions_map,
                          **{".wasm": "application/wasm", ".js": "text/javascript",
                             ".swf": "application/x-shockwave-flash", ".png": "image/png"})

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, fmt, *args):
        msg = fmt % args
        if '" 404 ' in msg:
            dev("   HIÁNYZÓ FÁJL:", unquote(self.path))
        elif self.command == "GET" and urlparse(self.path).path.endswith((".html", "/")):
            dev("-- oldal betöltve:", unquote(self.path))
        elif self.command == "POST":
            pass  # a POST-okat külön írjuk ki

    def _send(self, body, ctype="text/plain; charset=utf-8", code=200):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        # Ne tárolja a böngésző a régi index.html-t / config.txt-t
        up = urlparse(self.path).path
        if self.command == "GET" and up.startswith("/custom_kozmetikumok/"):
            # A saját képek címe verziószámot kap (?v=), módosításkor új a cím: tárolható
            self.send_header("Cache-Control", "public, max-age=31536000, immutable")
        elif self.command == "GET" and up.endswith((".html", ".txt", ".json", "/", ".swf", ".png", ".js", ".mp3")):
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        super().end_headers()

    def translate_path(self, path):
        up = unquote(urlparse(path).path)
        if up.startswith("/custom_kozmetikumok/"):
            # saját képek: custom_kozmetikumok/<típus>/<id>.png (a régi <típus>_<id>.png név is megy)
            rest = up[len("/custom_kozmetikumok/"):]
            parts = [x for x in rest.split("/") if x not in ("", ".", "..")]
            if len(parts) == 1 and "_" in parts[0]:
                slot, _, fn = parts[0].rpartition("_")
                parts = [slot, fn]
            return os.path.join(CUSTOM_DIR, *parts) if parts else CUSTOM_DIR
        if up in ("/swf/hu/module/intro_uj.swf", "/swf/hu/module/intro_uj_xmas.swf"):
            # a nyitóképernyő (Regisztráció / Belépés): uj módban az újabb változaté, különben a régi helyettesítő
            if uj_mod() and os.path.isfile(os.path.join(UJ_DIR, "intro.swf")):
                return os.path.join(UJ_DIR, "intro.swf")
            return os.path.join(ROOT, "swf", "hu", "module", "footer.swf")
        if up == "/swf/hu/module/map.swf" and uj_mod():
            return os.path.join(UJ_DIR, "map.swf")
        p = super().translate_path(path)
        override = os.environ.get("TRAFF_OVERRIDE")  # csak teszteléshez
        if override:
            o = os.path.join(override, os.path.basename(p))
            if os.path.isfile(o):
                return o
        if not os.path.exists(p):
            # A minijátékok a module mappában vannak, nem a module/games-ben
            alt = p.replace(os.sep + "module" + os.sep + "games" + os.sep, os.sep + "module" + os.sep)
            if os.path.exists(alt):
                return alt
            # pl. module/games//connect_points_2/connect01.swf -> module/connect01.swf
            mod = os.path.join(ROOT, "swf", "hu", "module", os.path.basename(p))
            if os.sep + "games" + os.sep in p and os.path.exists(mod):
                return mod
        return p

    def do_GET(self):
        path = urlparse(self.path).path
        if path.startswith("/swf/") and path.endswith(".swf"):
            # a játék új képernyőt tölt (pl. a fejléc gombjával): a tuning műhely ebből tudja, hogy be kell zárnia
            TUNING_JEL["modul"] += 1
        if path.endswith("crossdomain.xml"):
            return self._send(CROSSDOMAIN, "text/xml")
        if path.endswith("rss.php"):
            rss = b'<?xml version="1.0" encoding="utf-8"?><rss version="2.0"><channel>' \
                  b'<title>Traff</title><link>http://127.0.0.1/</link><description></description>' \
                  b'</channel></rss>'
            return self._send(rss, "application/rss+xml")
        if urlparse(self.path).path.startswith("/tuning/jel/"):
            return self._tuning_jel(urlparse(self.path).path)
        if path == "/ujverzio/allapot":
            body = json.dumps({"uj": uj_mod(), "van": uj_van(), "xmas": xmas_most()})
            return self._send(body.encode("utf-8"), "application/json; charset=utf-8")
        if path == "/ujverzio/keret.js":
            # az új keretezés csak uj módban; különben üres
            body = b""
            if uj_mod() and os.path.isfile(os.path.join(UJ_DIR, "keret.js")):
                with open(os.path.join(UJ_DIR, "keret.js"), "rb") as f:
                    body = ("window.traffXmas = %s;\n" % ("true" if xmas_most() else "false")).encode() + f.read()
            return self._send(body, "application/javascript; charset=utf-8")
        if path == "/swf/hu/config.txt" and uj_mod():
            # uj módban a "intro" képernyő az újabb változat nyitóképernyője
            with open(os.path.join(ROOT, "swf", "hu", "config.txt"), encoding="utf-8-sig") as f:
                cfg = f.read()
            # karácsonyi időszakban (vagy "xmas" paranccsal) a havas, karácsonyi nyitóképernyő
            intro = "intro_uj_xmas.swf" if xmas_most() else "intro_uj.swf"
            cfg = re.sub(r'("intro"\s*:\s*)"footer\.swf"', r'\1"%s"' % intro, cfg, count=1)
            return self._send(cfg.encode("utf-8"), "text/plain; charset=utf-8")
        return super().do_GET()

    def _tuning_jel(self, path):
        # Jelzések a térkép (Flash) és a tuning panel (weboldal) között a szerveren
        # keresztül, így nem kell hozzá a Flash<->JavaScript híd (ExternalInterface).
        action = path.rsplit("/", 1)[-1]
        with LOCK:
            if action == "open":
                TUNING_JEL["open"] += 1
                dev("-- tuning műhely: behajtás a térképen")
            elif action == "done":
                TUNING_JEL["done"] = TUNING_JEL["open"]
                dest = parse_qs(urlparse(self.path).query).get("dest", ["garage"])[0]
                TUNING_JEL["dest"] = "map" if dest == "map" else "garage"
            elif action == "cancel":
                dev("-- tuning műhely: bezárva a fejléc gombjával")
            elif action.startswith("log_"):
                dev("-- térkép jelzés:", action[4:])
        body = json.dumps({"ok": True, "open": TUNING_JEL["open"], "done": TUNING_JEL["done"],
                           "modul": TUNING_JEL["modul"], "unnep": TUNING_JEL["unnep"],
                           "boot": BOOT_ID})
        return self._send(body.encode("utf-8"), "application/json; charset=utf-8")

    def do_POST(self):
        path = urlparse(self.path).path
        if path.startswith("/tuning/jel/"):
            return self._tuning_jel(path)
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8", "replace")
        if path.startswith("/tuning/api/"):
            try:
                req = json.loads(raw) if raw.strip() else {}
                with LOCK:
                    code, resp = tuning_api(path, req)
            except Exception as e:
                import traceback
                traceback.print_exc()
                code, resp = 500, {"ok": False, "error": str(e)}
            return self._send(json.dumps(resp, ensure_ascii=False).encode("utf-8"),
                              "application/json; charset=utf-8", code)
        if path.endswith("clientlog.php"):
            dev("   [játék napló]", unquote(raw)[:300])
            return self._send(b"OK")
        if not path.endswith("data_gateway.php"):
            return self._send(b"not found", code=404)
        try:
            req = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            req = {}
        try:
            with LOCK:
                resp = handle(req)
        except Exception as e:
            import traceback
            traceback.print_exc()
            resp = err(req, "server_error: %s" % e)
        shown = {k: v for k, v in req.items() if k not in ("sessid",)}
        if isinstance(shown.get("data"), dict) and "carimg" in shown["data"]:
            shown["data"] = dict(shown["data"], carimg="<kép>")
        if not (isinstance(req.get("data"), dict) and req["data"].get("tuning")):  # a tuning-jelzéseket nem írjuk ki
            dev(">> %-16s %s" % (req.get("command"), json.dumps(shown, ensure_ascii=False)[:200]))
            dev("<< %s" % json.dumps(resp, ensure_ascii=False)[:200])
        self._send(json.dumps(resp, ensure_ascii=False).encode("utf-8"), "text/plain; charset=utf-8")


RESTART = threading.Event()


def set_vip(on):
    """A konzol vip / novip parancsa: csak a kapcsolót állítja (beallitas.json), a mentéshez nem nyúl."""
    vip_allit(on)
    with LOCK:
        for car in DB["cars"].values():
            print("   %s (%s): %s" % (car.get("car_name") or car.get("id"), car.get("regmark", ""),
                                     "Traffkövet" if is_member(car) else "nem Traffkövet"))


def console(get_srv):
    """A szerver ablakába írt parancsok."""
    while True:
        try:
            line = input()
        except (EOFError, OSError):
            return  # nincs konzol (pl. háttérben fut)
        cmd = line.strip().lower()
        if cmd in ("help", "?", "segitseg", "segítség", "parancsok"):
            print()
            parancs_lista()
            continue
        if cmd in ("new", "old"):
            print()
            uj = cmd == "new"
            if not uj_mod_allit(uj):
                print(">> Nincs meg az ujabb_verzio mappa, ezért csak a régi mód van.")
                continue
            print(">> %s: %s; a szerver és a játék újraindul..." % (
                cmd, "az újabb traff.hu (új térkép, nyitóképernyő, betöltő, keretezés)" if uj else "a régi, 2013-as játék"))
            RESTART.set()
            get_srv().shutdown()
        elif cmd in ("xmas", "noxmas", "autoxmas"):
            print()
            x = "be" if cmd == "xmas" else ("auto" if "auto" in cmd else "ki")
            if not uj_beallitas_ment(xmas=x):
                print(">> Nincs meg az ujabb_verzio mappa, ezért ez a parancs nem működik.")
                continue
            print(">> %s: %s; a szerver és a játék újraindul..." % (cmd, {
                "be": "mindig a karácsonyi (havas) nyitóképernyő és háttér",
                "ki": "mindig a normál (tavaszi) nyitóképernyő és háttér",
                "auto": "december 1. és január 6. között karácsonyi, máskor normál"}[x]))
            if not uj_mod():
                print("   (ez csak az újabb változatban látszik: írd be a new parancsot is)")
            RESTART.set()
            get_srv().shutdown()
        elif cmd in ("dev", "nodev", "no dev"):
            global DEV
            DEV = cmd == "dev"
            szerver_beallitas_ment(dev=DEV)
            print(">> %s: a fejlesztői sorok (kérések, válaszok, hiányzó fájlok, jelzések) %s." % (
                cmd, "kiíródnak" if DEV else "nem íródnak ki"))
        elif cmd in ("vip", "novip"):
            print()
            print(">> %s: %s; a szerver és a játék újraindul..." % (cmd,
                  "mindenki Traffkövet, aki belép" if cmd == "vip"
                  else "csak az lesz Traffkövet, aki kiérdemelte (két játék minden nem csak tagoknak szóló szintje)"))
            set_vip(cmd == "vip")
            RESTART.set()
            get_srv().shutdown()
        elif cmd:
            print("Ismeretlen parancs: %s  (a parancsok listája: help)" % cmd)


def parancs_lista():
    """Az összes konzolparancs (induláskor és a "help" parancsra)."""
    print("Parancsok (írd be ide, majd Enter):")
    print("   help     - kiírja ezt a listát")
    print("   vip      - mindenki Traffkövet (tag), aki belép, az eredményektől függetlenül; újraindul")
    print("   novip    - csak az eredmények alapján Traffkövet (két játék minden nem csak tagoknak szóló")
    print("              szintje megnyerve); újraindul (most: %s)" % ("vip" if vip_mod() else "novip"))
    print("   dev      - kiírja a fejlesztői sorokat (kérések, válaszok, hiányzó fájlok, jelzések)")
    print("   nodev    - nem írja ki őket (most: %s)" % ("dev" if DEV else "nodev"))
    if uj_van():
        print("   new      - az újabb traff.hu: új térkép, nyitóképernyő, betöltő, keretezés, arany láda")
        print("   old      - a régi, 2013-as játék (most: %s mód)" % ("új" if uj_mod() else "régi"))
        print("   xmas     - az újabb változatban mindig a karácsonyi (havas) nyitóképernyő és háttér")
        print("   noxmas   - az újabb változatban mindig a normál (tavaszi) nyitóképernyő és háttér")
        print("   autoxmas - dátum szerint: dec. 1. - jan. 6. karácsonyi, máskor normál (most: %s)"
              % {"be": "xmas", "ki": "noxmas"}.get(uj_beallitas().get("xmas", "auto"), "autoxmas"))
    else:
        print("   (new / old / xmas / noxmas / autoxmas: csak ha megvan az ujabb_verzio mappa)")
    print("Leállítás: Ctrl+C")


def main():
    global DB, BOOT_ID
    # A Windows konzol nem mindig tud ékezetet kiírni: inkább '?' legyen, mint hiba.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace", line_buffering=True)
        except Exception:
            pass
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    holder = {}
    threading.Thread(target=console, args=(lambda: holder["srv"],), daemon=True).start()
    first = True
    while True:
        if not first:  # újraindítás: a mentést újra beolvassuk, mintha most indulna
            DB = load_db()
            TUNING_JEL.update({"open": 0, "done": 0, "dest": "garage"})
            BOOT_ID = str(time.time())
        import_old_saves()
        migrate_custom()
        srv = ThreadingHTTPServer((HOST, port), Handler)
        holder["srv"] = srv
        print("Traff szerver fut:  http://%s:%d/index.html" % (HOST, port))
        print("Mentés helye:       %s" % SAVE_FILE)
        parancs_lista()
        first = False
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            print()
            print("Leállítva.")
            return
        srv.server_close()
        if not RESTART.is_set():
            return
        RESTART.clear()
        print()
        print("--- Újraindítás ---")


if __name__ == "__main__":
    main()
