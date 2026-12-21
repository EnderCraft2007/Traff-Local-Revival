# Traff – helyi, felélesztett változat

Ez a traff.hu gyerekjáték **2013-as** változata, ami a saját gépeden, internet és az eredeti
szerver nélkül fut. (A 2014-es változat új funkciókat, meséket és térképet hozott; az nincs meg.)

## Indítás

Dupla kattintás a **`Traff.bat`** fájlra. Ez:
1. elindítja a helyi szervert egy kis, lekicsinyített ablakban („Traff szerver”), ha még nem fut;
2. megnyitja a játékot saját ablakban (Chrome, ha nincs, Edge), a **Ruffle** Flash-emulátorral.

Kell hozzá: **Python 3** (a szerver csak a beépített moduljait használja) és Chrome vagy Edge.
Kilépéskor a „Traff szerver” ablakot is zárd be.

---

## Mit csináltunk a játékkal

### Szerver és indítás
- **Új helyi szerver (`traff_server.py`)**: a régi traff.hu szervert pótolja. Kiszolgálja a játék
  fájljait és kb. 30 szerverparancsot: belépés, garázs, tankolás/mosás/kerék/akku, játékeredmények
  és kupák, mesék, pláza-vásárlás, névadás, átalakító műhely. Minden a `traff_save.json`-ba mentődik.
- **Régi mentés beolvasása**: a `Saves` mappában talált régi Flash-mentésből (`.sol`) a szerver
  induláskor beolvassa a Traffot (kinézet, rendszám, Traffint).
- **Sziréna visszarakva** a régi Traffra (tető-extra 8-as elem).
- **Rendszámos belépés**: csak létező rendszám fogadható el. Rossz rendszámnál a játék saját
  hangja szól („sajnos ez a rendszám nem jó”), és nem jön létre véletlen klón Traff.
- **`Traff.bat`**: egy kattintásos indító (szerver + játék ablak). A Ruffle a játék
  mappájában van (`_ruffle/`), nem kell hozzá internet.
- **Gyors betöltés Ruffle-ben**: a `main.swf` lassú JSON-feldolgozóját a beépítettre cseréltük
  (kb. 30 mp helyett kb. 6 mp).
- **`Traff_szerver_inditas.bat`**: csak a szervert indítja (Flash-böngészőhöz).

### A hiányzó részek kikerülése (`swf/hu/config.txt`, az eredeti: `config.txt.eredeti`)
- A hiányzó képernyők (súgó, üzenetek, impresszum, adatkezelés stb.) a garázsra mutatnak,
  a belépés és regisztráció a rendszámos belépésre.
- A játék a garázsban indul (a bevezető helyett).
- A játékteremben csak a meglévő 8 minijáték látszik (Órák, Színek és formák, Összekötő betűkkel,
  Stoptábla, Parkolás, Traffmosó, Rally, Rendrakó); a többi el van rejtve.
- **Kígyóút** beugró a térképen → a gumishoz visz (a Kígyóút játék hiányzik).
- **Traffoci-pálya** a térképen → nem indít semmit: fékcsikorgás, üzenet
  („A Traffoci pálya sajnos zárva van.”), és a Traff visszatolat az útra.
- **Fotóstúdió** a térképen → ugyanígy: fékcsikorgás, üzenet
  („A Fotóstúdió sajnos zárva van.”), és a Traff visszatolat az útra (a `photostudio.swf` hiányzik).
- **Kígyóút** (a kanyargós út a térkép jobb felső részén; eredetileg minijáték volt, a fájlja
  hiányzik) → ugyanígy: fékcsikorgás, üzenet („A Kígyóút sajnos zárva van.”), és a Traff visszatolat.
- Az „Összekötő betűkkel” játék megtalálja a saját részfájljait.

### Minijátékok
- **A szintek feloldódnak**: a szerver szintenként menti az eredményt (amit a játékok várnak),
  így egy megnyert szint után a következő kinyílik. A régi mentés kupáiból a már
  teljesített szintek automatikusan átjönnek.
- **Parkolás**: Ruffle-ben nem ismerte fel, ha a Traff a helyére állt (a játék egy olyan
  rajzolási trükkel ellenőrizte, amit a Ruffle nem tud). Az ellenőrzést átírtuk
  (`swf/hu/module/parking.swf`), most már működik. Ugyanúgy képpontra pontosan dönt, mint az
  eredeti, de kíméletesen: ha semmi nem mozdult, nem számol újra (álló Traffnál nincs rajzolás),
  és ugyanazt a két munka-képet használja újra, így hosszú játéknál sem fogy el a Ruffle memóriája.

### Traff Követő (tagság)
- A tagságot **ki kell érdemelni**: két játékban meg kell nyerni minden olyan szintet, ami nem csak
  tagoknak szól (a legtöbb játékban mind a 10, a Rendrakóban és az Összekötő betűkkel játékban az első 6).
  A szerver ezt magától figyeli. (`traff_server.py` elején: `EVERYONE_IS_MEMBER = False`, `MEMBER_GAMES = 2`.)
- Tagoknak: a **Traff Tuning** műhely, a csak tagoknak szóló játékszintek és a pláza különleges tárgyai.
- Ha nem tag hajt be a Trafftuningba: fékcsikorgás, üzenet („A Traff Tuning csak Traff Követőknek
  érhető el.”), és a Traff kitolat az útra, mint a Traffoci-pályánál.
- Minden ilyen esetben (Trafftuning, csak tagoknak szóló szint vagy plázás tárgy, a fejléc táblája)
  a játék hangja is megszólal: „Ezt a tartalmat csak Traff Követek érhetik el.”
- A régi SMS-es fizetős „Traff Követ” ablak helyett egy üzenet mondja el, hogyan lehet tag lenni
  (szövege: `dat/lang.json`, `traff_kovetes_szabaly`). A fejléc „Még nem vagy Traffkövet” táblája is ezt
  hozza elő; a „Traffkövet vagy” táblára kattintva nem történik semmi.
- **Amikor valaki kiérdemli a tagságot** (megnyeri az utolsó hiányzó szintet), a fejléc táblája
  azonnal aranyra vált, felugrik egy ünnepi „Hurrá, Traffkövet lettél!” ablak (szövege: `dat/lang.json`,
  `traff_kovet_lettel`) ujjongással, a játék fölött pedig tűzijáték látszik és hallatszik
  (`tuning/overlay.js`, hang: `tuning/tuzijatek.wav`).
  Lány Traffnál a fiús ujjongás helyett a `swf/hu/sound/lany_hurra.mp3` szól (a kórus ilyenkor is megszólal), ha ez a fájl megvan
  (alapból nincs meg; ha nincs, marad a szokásos ujjongás).
- **Konzol-parancsok** a „Traff szerver” ablakban (beírás, majd Enter):
  - `vip` – kapcsoló: mindenki Traffkövet (tag), aki belép, az eredményektől függetlenül; újraindul;
  - `novip` – csak az lesz Traffkövet, aki kiérdemelte (két játék minden nem csak tagoknak szóló szintje); újraindul.
    Minden kapcsoló a szerver melletti `beallitas.json`-ba kerül, a mentést (Traffok adatait) nem módosítja;
  - `dev` / `nodev` – kiíródjanak-e a fejlesztői sorok (oldal betöltve, HIÁNYZÓ FÁJL, `>>` kérések,
    `<<` válaszok, tuning- és térkép-jelzések); azonnal hat, újraindítás nélkül (alapból: `nodev`);
  - `new` / `old` – az újabb traff.hu változat be/ki (lásd lent), újraindul;
  - `xmas` / `noxmas` / `autoxmas` – uj módban karácsonyi / normál / dátum szerinti nyitóképernyő, újraindul;
  - `help` – kiírja az összes parancsot.

### Traffint
- A **benzinkút, gumis, szervíz (akku) és mosó** feltöltése 1 Traffintba kerül.
- Amikor az érmét bedobod a gépbe, a ládán látható Traffint-szám **azonnal** eggyel kevesebb lesz
  (a szerver a feltöltés végén vonja le).
- A pénz-ellenőrzés az eredeti játékban is megvolt (érme el sem jelenik meg 0 Traffintnál,
  pláza hibaüzenet + hang, átalakító hang); a szerver is visszautasítja a fedezet nélküli vásárlást.

### Saját Tuning műhely (mod) – a hiányzó `pimp.swf` helyett
- A térképen a **Trafftuning** épületébe behajtva megnyílik egy jelenet az Átalakító műhely
  mintájára: türkiz szaki a Trafftuning logós sapkával, a saját hangján beszél.
- A bal alsó **visszanyíllal** kilépve a Traff a Trafftuning elé tolat ki a térképen, onnan vezethetsz
  tovább (a pipával kilépve a garázsba megy).
- A jobb oldalon a **saját Traffod** áll (ugyanaz a rajz, mint a garázsban: `tuning/traff_nezo.swf`),
  és minden választás azonnal látszik rajta.
- A Traff Tuning Traffkövet-hely, itt **minden ingyen van**: a szaki köszöntőjéből kimarad a régi
  műhely „A munka tíz traffintba fog kerülni.” mondata.
- **Traff kozmetikumok**: tető, arc, szem, alja – a beépített 37 elem felrakható/levehető, színezhető.
- **Jel** (a Traff oldalán, az ajtón): a 25 beépített jel közül választható, vagy saját kép
  tölthető fel. A saját jel magától felveszi az ajtó szögét, ugyanúgy ferdén áll, mint a beépítettek.
- A jobb felső **Traff-választó** csak akkor jelenik meg, ha több Traff van a mentésben: azt lehet
  vele kiválasztani, melyiket szereljük. Mellette a **🗑** gomb törli a kiválasztott (felesleges) Traffot.
  Akivel épp bent vagy a játékban, és az utolsó Traff nem törölhető. A törlés nem végleges: a Traff a
  `traff_save.json` „torolt_traffok” részébe kerül (onnan visszatehető a „cars” alá), és a régi `saves`
  mappából sem olvasódik be újra.
- **Garázs dekoráció**: tapéta, szőnyeg, polc, plakát, csillár, dísztárgy – a beépítettek
  ingyen választhatók.
- A Trafftuning pontosan úgy jelenik meg, mint az Átalakító műhely: a fejléc és a fémkeret alatt,
  hézag nélkül, és a hangerő-panel meg az üzenetablakok fölötte látszanak (Ruffle-lel, `ruffle.html`).
- Amíg a Trafftuningban vagy, a térkép zenéje és a motorhang szünetel; kilépéskor (vissza-nyíl) újraindul.
- A **saját tapéta** a garázsban magától térhatást kap: rárajzolódnak a falak és a plafon közti
  élek (sarokvonalak), a plafon és az oldalfalak kicsit árnyékosabbak, a padló pedig az eredeti marad.
- **Saját kép (PNG, JPG, GIF)** bármelyik helyre: feltöltés, eltolás, méret, forgatás, tükrözés.
  A JPG-ből PNG lesz. Az **animált GIF mozog** a Traffon és a garázsban is (a műhely a képkockákat
  egy PNG-lapra rakja; az eredeti GIF is megmarad mellette `<szám>.gif` néven).
  A képek típusonként külön mappában vannak: `custom_kozmetikumok/<típus>/<szám>.png`.
- A saját képek **nem villognak betöltéskor**: a játék csak a kész, a helyére tett képet mutatja,
  a már betöltött képeket megjegyzi (képernyőváltáskor nem tölti újra), és a böngésző is
  gyorsítótárazza őket.
- A műhely a játék fémkeretén belül jelenik meg, ugyanakkora, mint a többi helyszín.
- A fejléc gombjaival (garázs, térkép, játékterem, mesék) a műhelyből is el lehet menni,
  ahogy az Átalakító műhelyből: a műhely ilyenkor magától bezárul.
  Törlés a menüből (✖); a fájl nem vész el, csak `.torolt` végződést kap.
- Kilépés: a zöld pipa a garázsba visz, a bal alsó vissza-nyíl a térképre.
- Módosított játékfájlok: `swf/hu/module/map.swf`, `carnew.swf` (Traff-rajzoló),
  `garage2.swf` (garázs), valamint a gyökérben a `main.swf`.
  Új: a `tuning/` mappa (a jelenet) és a `custom_kozmetikumok/` mappa.

### „Uj” mód – a traff.hu újabb változata (`ujabb_verzio/` mappa)
- A konzolon a `new` paranccsal kapcsolható be, az `old` paranccsal vissza (alapból régi).
  Ha az `ujabb_verzio` mappát kitörlöd, a játék pontosan úgy megy, mint előtte.
- Uj módban: a Wayback-ről a nyitóképernyő (Regisztráció / Belépés zöld táblák), az új betöltőképernyő
  szétfoszló animációval, a keretezés (rajzolt háttér, tévé), a 2019-es térkép (a látogatott Traffokra
  kattintva emlékként szól a hangjuk, és kiírja, hogy „… sajnos nincs otthon.”), a garázsban az arany láda és a Traff-követség jelvénye.
- Karácsonyi időszakban (dec. 1. – jan. 6.) a havas, karácsonyi nyitóképernyő és háttér (2013),
  máskor a normál (2016-os); `xmas` / `noxmas` paranccsal kényszeríthető, `autoxmas` vissza.
- Módosított fájlok: `main.swf` (nyitóképernyő, betöltő), `swf/hu/module/garage2.swf` (láda, jelvény –
  csak uj módban), `traff_server.py`, `ruffle.html`. Részletek: `ujabb_verzio/OLVASS_EL.txt`.
- A láda és a jelvény képe NEM eredeti (egy játékvideóból kivágva; a ládáról a szám kitörölve, azt a játék írja rá),
  lásd `HIANYZO_FAJLOK.txt` 6. pont.

### Régi gépekről előkerült fájlok
- Egy régi gép böngésző-gyorsítótárából (Internet Explorer) a gyorsítótár indexe alapján
  pontosan visszaállítva, melyik fájl honnan jött:
  - **4 teljes mesekönyv** a `swf/hu/module/stories/` mappában, a könyvek ikonjaival és a
    mesék végén megjelenő `promo.swf`-fel együtt;
  - a **Traffmosó minijáték** (`swf/hu/module/games/wash.swf`). Eddig helyette a mosó
    jelenet töltődött be.
- **`extra_traff_kepek/`**: a traff.hu hivatalos háttérképei (Traffok, 1280×720) és két
  „Ne zavarj!” ajtótábla. A játék nem használja őket, csak emlékbe.

### Hiányzó játékfájlok
- Ha egy játék szintjének a fájlja hiányzik (pl. az Összekötő betűkkel 6–10. szintje), a játék ezt
  magától észreveszi: visszavisz a szintválasztóra, és kiírja, hogy „Ez a szint sajnos nem elérhető.”
- Ha egy egész játék fájlja hiányzik, üres képernyő helyett visszakerülsz oda, ahonnan jöttél
  (játékterem vagy térkép), és kiírja: „Ez a játék sajnos nem elérhető.”
- Javítva a játékterem egy eredeti hibája is: ha egy játék fölé vitted az egeret és gyorsan
  elindítottad, a háttérben minden képkockán hibát dobott, és a játék belassult/megakadt.
- 2026-12-08: a Wayback Machine-ről (web.archive.org) 9 hiányzó hang visszakerült a
  `swf/hu/sound/` mappába: `paing`, `alex`, `bendy`, `dolly`, `frici`, `lambo`, `mimi`, `nelly`, `zsiga`.
  Az archívumban talált többi, a 2013-as játékban nem használt fájl (2016–2019-es újabb buildből)
  emlékbe a `wayback_2016_2019/` mappában van.

### Biztonsági mentések
A `_backup_2026-12-06_*` mappákban minden módosítás előtti állapot megvan
(`tuning_elott`, `muhely_elott`, `dekor_elott`, `foci_elott`, `cache_elott`, `parkolo_elott`, `fejlec_elott`, `jel_elott`, `hip_torles_elott`, `tagsag_elott`, `foto_elott`, `nem_elott`, `unnep_elott`, `lanyhurra_elott`, 2026-12-08: `parkolo2_elott`, `tuning_elott`, `traffint_elott`, `terkep_elott`, `tapeta_elott`, `zene_szint_elott`, `tuning_retegek_elott`, `wayback_elott`, `wayback_map_elott`, `uj_regi_mod_elott`, `garazs_lada_elott`, `parancsnev_elott`, `vip_kapcsolo_elott`).

---

## Mi hiányzik a játékból

A teljes, fájlnév szerinti lista: **[HIANYZO_FAJLOK.txt](HIANYZO_FAJLOK.txt)**.
Ha régi gépen, pendrive-on, böngésző-gyorsítótárban ezek közül bármi előkerül, az hasznos.
Röviden:

- **Minijátékok:** 32-ből 24 fő fájlja hiányzik, pl. Memória, Kirakó, Traffelismerő,
  Különbségkereső, Elsőbbségadás, Közlekedési lámpa, Kígyóút (`snakeroad.swf`),
  Traffoci (`traff_pong.swf`), Betűfelismerő, Színező, Kvíz, Lambo szökése, Labirintus,
  Traff-építő. A legtöbbnek az ikonja megvan, csak maga a játék nincs.
- **Mesekönyvek:** 28-ból 4 könyv teljes és olvasható (Bendy és a sár, Rejtély Traff Parkban,
  Alex megérkezik, Tornádó). A másik 24 könyv oldalai hiányoznak
  (`swf/hu/module/stories/<könyv>/`). A könyvek ikonjai és a címüket mondó hangok megvannak.
- **Képernyők:** tuning-műhely (`pimp.swf`, helyette a saját mod), fotóstúdió (`photostudio.swf`),
  eredeti belépés/regisztráció (`login.swf`, `registration.swf`), súgó, üzenetek,
  impresszum, adatkezelés, ajándék tagság, emlékeztető e-mail, reklám (`stopit.swf`).
- **Hangok:** 658 hangfájl hiányzik, főleg a hiányzó játékokéi (betűk, számok 61–100,
  traffelismerő, kvíz, Traffoci, Lambo), a „mycar” garázs-mondatok és a Traff-építés narrációja.
- **Apróságok:** a belépő képernyő reklámképei, `assets/tk_package_garage_icon_1.swf`.

---

## Feltöltés előtt – fontos!

Ezeket **ne töltsd fel**, mert személyes adat van bennük (név, e-mail-cím, régi azonosító):
- `Saves/` mappa
- `traff_save.json` és `traff_save.json.bak`
- a `_backup_*` mappákban lévő mentésfájlok (`traff_save*.json`)

Feltöltés előtt érdemes a `traff_save.json`-t törölni: a szerver induláskor újat készít.
Ilyenkor a játék egy alap Traffal indul, és az új játékos bármilyen rendszámot választhat,
abból lesz a saját Traffja (100 Traffinttal). Később már csak ezzel a rendszámmal lehet belépni.
Újabb Traffot az `index.html?userid=uj` (vagy `ruffle.html?userid=uj`) címmel lehet létrehozni.
(Ha a `Saves` mappa nincs ott, a szerver nem tölt be régi Traffot.)

A játék a traff.hu (ABCmill) szellemi tulajdona; nyilvános megosztás előtt ezt érdemes
végiggondolni.
