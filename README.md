# Letecké mapovanie pomocou LiDAR-u

PX4 SITL a Gazebo simulujú dron. ROS 2 filtruje body a OctoMap z nich vytvára 3D mapu. Poloha dronu pochádza zo simulátora, preto nejde o SLAM.

## Spustenie na Windows

Potrebuješ **WSL 2 s Ubuntu a WSLg**, Docker Desktop s integráciou WSL a QGroundControl vo Windows s automatickým pripojením cez UDP 14550. ROS 2 Jazzy, Gazebo, PX4 SITL a RViz sú v obraze. Lokálna inštalácia ROS nie je potrebná.

V koreňovom priečinku projektu vo WSL spusti:

```bash
docker compose -f compose.wsl.yaml up -d --build
./scripts/scan.sh start forest --plan forest_survey --output forest_01
```

Prvá zostava sťahuje závislosti a kompiluje PX4. Gazebo môže pri prvom otvorení lesa stiahnuť jeho modely. Pri ďalšom lete stačí príkaz `scan.sh start` s novým názvom mapy.

1. Počkaj na `Ready. Waiting for PX4 takeoff.` a pripojenie QGroundControl.
2. V **Plan View → Open** otvor plán z cesty v termináli. Cez **Upload** ho nahraj do SITL a vo **Fly View → Start Mission** spusti let.
3. Záznam začne pri vzlete. Po pristátí počkaj na `Saved: maps/forest_01.ot` a otvorenie RViz. Po prehliadke ukonči simuláciu cez **Ctrl+C**.

## Výber trasy a otvorenie mapy

- Hotové plány: `forest_survey` a `forest_grid` pre `forest`, `walls_survey` pre `walls`, `default_mission` pre `default`. Použi `--plan názov`.
- Vlastný plán: spusti bez `--plan`, vytvor trasu v QGroundControl a ulož ju do `missions/`. Pri ďalšom spustení ju môžeš vybrať podľa mena.
- Už uloženú mapu otvoríš príkazom `./scripts/scan.sh view forest_01`. Snímku počas letu uložíš z druhého terminálu cez `./scripts/scan.sh save forest_partial`.

Pri vlastnej trase pomôže prehľad scény a odporúčania pre QGroundControl:

```bash
docker exec nmvr_mapping python3 /workspace/scripts/inspect_world.py \
  /PX4-Autopilot/Tools/simulation/gz/worlds/forest.sdf --summary
```

Analyzátor pri externých modeloch nepočíta výšku korún ani bezpečnú výšku letu. Over ju v Gazebe. Po zmene ROS kódu zopakuj `docker compose -f compose.wsl.yaml up -d --build`.
