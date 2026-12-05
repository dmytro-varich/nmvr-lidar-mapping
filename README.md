# Letecké mapovanie pomocou LiDAR-u

PX4 SITL a Gazebo simulujú dron. ROS 2 filtruje body z LiDAR-u a OctoMap z nich vytvára 3D mapu. Poloha dronu pochádza zo simulátora.

## Spustenie na Windows

Potrebuješ **WSL 2 s Ubuntu a WSLg**, **Docker Desktop 4.34 alebo novší** a **QGroundControl** vo Windows. V Docker Desktop zapni integráciu WSL pre Ubuntu a **Settings → Resources → Network → Enable host networking**. V QGroundControl nechaj zapnuté automatické pripojenie cez UDP (port 14550).

Klonuj repozitár do domovského priečinka Ubuntu vo WSL, aby mal projekt prístup ku grafike cez WSLg a k súborom kontajnera:

```bash
cd ~
git clone https://github.com/dmytro-varich/nmvr-lidar-mapping.git
cd nmvr-lidar-mapping
docker compose -f compose.wsl.yaml up -d --build
```

Prvá zostava stiahne ROS 2 Jazzy s Gazebo a RViz a skompiluje PX4 SITL. Lokálna inštalácia ROS nie je potrebná.

Gazebo načíta svety z priečinka `worlds/`. Tráva a stromy pre les sú súčasťou `models/`, takže hotový kontajner pri otvorení scény nepotrebuje sťahovať modely z Fuel. Zdroje a licencie sú uvedené v [prehľade prevzatých zdrojov](worlds/THIRD_PARTY.md).

## Let a uloženie mapy

Spusti jeden z príkazov z koreňového priečinka projektu vo WSL:

```bash
./scripts/scan.sh start default  --plan default_mission          --output default_01
./scripts/scan.sh start forest   --plan forest_footprint         --output forest_01
./scripts/scan.sh start walls    --plan walls_footprint          --output walls_01
./scripts/scan.sh start Silverton --plan silverton_terrain_survey --output silverton_01
```

1. Počkaj na pripojenie QGroundControl. V **Plan Flight → File → Open** otvor súbor `.plan` podľa cesty v termináli a stlač **Upload**.
2. Keď QGroundControl zobrazí **Ready To Fly**, stlač **Exit Plan → Start Mission**. Zber bodov sa spustí pri vzlete.
3. Po pristátí počkaj na `Saved: maps/<názov>.ot` a otvorenie RViz. Pred ďalším letom ukonči simuláciu cez **Ctrl+C**. Pre ďalšiu mapu použi nový názov v `--output`.

`default_mission` je pôvodná misia. `forest_footprint` sleduje tvar lesnej scény po ôsmich pásoch. `walls_footprint` prechádza plochou 100 × 100 m po jedenástich pásoch. `silverton_terrain_survey` prechádza približne 192 × 84 m veľkou časťou terénu po siedmich pásoch s výškou bodov podľa reliéfu. V Silverton môžeš použiť ručné **Land**. Ak je cieľ na teréne a dron je ešte nad ním, simulátor pri cieli vytvorí rovnú pristávaciu plošinu.

Vlastnú trasu môžeš vytvoriť v QGroundControl po spustení bez `--plan`, uložiť do `missions/` a vybrať pri ďalšom lete. Pri prehliadke scény pomôže:

```bash
docker exec nmvr_mapping python3 /workspace/scripts/inspect_world.py \
  /workspace/worlds/forest.sdf --summary
```

## Zobrazenie hotovej mapy

```bash
./scripts/scan.sh view forest_01
```

V RViz vyber jeden režim zobrazenia. **OctoMap** ukazuje stredy buniek a **Voxel Boxes (0.20 m)** zobrazuje kocky s pevnou hranou 0,20 m a farbou podľa výšky. **Occupied Voxels** používa skutočné rozmery obsadených buniek. Všetky režimy čítajú rovnaký súbor `.ot`.

Mapy sa ukladajú do miestneho priečinka `maps/`. Plány, skripty a scény sú v kontajneri dostupné cez `/workspace`. Aktualizácia týchto súborov nevyžaduje novú zostavu obrazu.

### Ukážkové mapy

V `examples/maps/` sú uložené výsledky celého letu v lese a v scéne so stenami. Rozbaľ vybranú mapu a otvor ju bez spustenia simulácie:

```bash
gzip -dc examples/maps/forest_footprint_01.ot.gz > maps/forest_example.ot
./scripts/scan.sh view forest_example

gzip -dc examples/maps/walls_demo_01.ot.gz > maps/walls_example.ot
./scripts/scan.sh view walls_example
```
