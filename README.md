# Traff – helyi újjáépítés

A gyerekkori Flash-játék, a Traff helyi, Ruffle-alapú változatának forrása és fájlkészlete.

A projekt egy önálló Python-szerverből, a Flash (`.swf`) fájlokból, hangokból, képekből és egy saját Trafftuning-műhelyből áll. Minden a saját gépen fut; külső játékszerverre nincs szükség.

## Indítás Windows-on

### Ajánlott mód

1. Telepítsd a [Python 3](https://www.python.org/) alkalmazást.
2. Indítsd el a `Traff_Ruffle.bat` fájlt.
3. Várd meg, amíg megnyílik a játék Chrome-ban vagy Edge-ben.

A fájl automatikusan elindítja a helyi szervert, majd megnyitja a játékot a saját Ruffle-ablakban.

### Kézi indítás

A szervert indítsd így:

```bat
python traff_server.py
```

Ezután nyisd meg ezt a címet:

- Ruffle játék: http://127.0.0.1:8000/ruffle.html
- Játékcímke: http://127.0.0.1:8000/index.html

A szerver alapértelmezetten az `127.0.0.1:8000` címen fut.

## Főbb részek

- `traff_server.py` – helyi szerver, mentés, vásárlások és Traffkövet-ellenőrzés.
- `main.swf` – a játék fő Flash-fájlja.
- `swf/hu/module/` – garázs, térkép, játékok és egyéb modulok.
- `swf/hu/sound/` – magyar beszédek és hanghatások.
- `tuning/` – a saját Trafftuning-műhely.
- `custom_kozmetikumok/` – egyedi tuning- és dekorációs képek.
- `ujabb_verzio/` – a későbbi, Wayback Machine-ről helyreállított verzió anyagai.
- `_ruffle/` – a helyi Ruffle-lejátszó.

## Személyes adatok és mentések

Soha ne töltsd fel a következőket GitHubra vagy nyilvános release-be:

- `traff_save.json` és `traff_save.json.bak`
- a `Saves/` mappa tartalma
- a `traff_kepek/` mappa
- `_backup_*` biztonsági másolatok
- saját nevű vagy más személyes mentési adatok

A `.gitignore` ezek nagy részét kizárja a verziókövetésből.

## Helyreállított és módosított funkciók

- működő rendszámos belépés, egyedi játékszerveres mentéssel;
- Trafftuning-műhely türkiz mesterbácsival és saját képekkel;
- saját Traffok, kozmetikumok, jelképek és garázsdekorációk;
- 1 Traffintos benzintöltés, gumis és szervízes gondozás;
- pénz- és Traffkövet-ellenőrzések szerveren és játékon belül;
- a hiányzó fotóstúdió, Kígyóút és Traffoci-helyek visszatolatással és üzenettel zárnak;
- helyi Ruffle-indító, gyors betöltéssel;
- újabb és régebbi Traff-verzió közötti választás szerverparancsokkal.

## Hiányzó eredeti fájlok

Néhány régi Flash-játék, képernyő, mesekönyv-oldal és hang továbbra sem található meg.

A részletes lista: [HIANYZO_FAJLOK.txt](HIANYZO_FAJLOK.txt).

Egy hiányzó minijáték vagy képernyő üres képernyő helyett a térképre vagy a játékterembe tér vissza, és tájékoztatást jelenít meg.

## Szerverparancsok

A futó `Traff szerver` ablakba gépelve:

- `vip` – mindenki Traffkövet;
- `novip` – csak a kiérdemelt Traffkövetek;
- `dev` – fejlesztői üzenetek bekapcsolása;
- `nodev` – fejlesztői üzenetek kikapcsolása;
- `new` – újabb Traff-verzió;
- `old` – régi Traff-verzió;
- `xmas` – karácsonyi nyitóképernyő és háttér;
- `noxmas` – normál nyitóképernyő és háttér;
- `autoxmas` – automatikus évszakváltás;
- `help` – parancslista.

## Verziófrissítés

A játék egy release ZIP-fájlból telepíthető. Csomagold ki a ZIP-et, majd futtasd a `Traff_Ruffle.bat` fájlt.

A ZIP-be ne kerüljenek bele mentések, személyes adatok, saját képadatbázis vagy korábbi biztonsági másolatok.
