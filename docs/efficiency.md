# Efficiency — HID-26

**11 décembre 2026 — Version expérimentale de référence déployée et validée sur le Samsung XE700T1C.** Fusion reste le retour arrière. Pas de nouveau pilote noyau ni de promesse d'économie de batterie.

## Composants et changements

- `hid26c-smartpad-v08.py` : construction des trames et encodage optimisés, sans modification de la logique HID ou de la géométrie.
- `hid26cquinquies-efficiency-supervisor.py` : attente de 1 s au repos, 200 ms en cas de contact, clic ou confirmation partielle ; recherche sysfs complète accélérée pendant le pont, contrôle original conservé à l'activation et en cas d'anomalie. Délai de contrôle effectif au repos potentiellement plus long que Fusion ; watchdog, budget de récupération et séquence USB conservés.
- `26-efficiency.conf` : surcharge systemd permanente qui prévaut sur `25-fusion.conf` et `20-autonomy.conf`.

## Mesures sur la tablette

| Variante | CPU repos (% d'un CPU logique) | CPU actif (%) | Contextes/s repos | PSS active (Kio) |
|---|---:|---:|---:|---:|
| Fusion | 0,800 | 3,783 | 5,033 | 11374 |
| HID-26B | 0,467 | 4,366 | 1,083 | 10540 |
| HID-26C ter | 0,417 | 3,517 | 1,100 | 10721 |
| HID-26C quinquies | 0,333 | 3,667 | 1,083 | 10636 |

Fenêtres de 60 s ; gestes manuels, volume de rapports non normalisé. L'alimentation exacte de cette série n'est pas consignée. Réduction mesurée au repos : 58,4 % de CPU et 78,5 % de contextes. La cible initiale de 0,20 % CPU au repos n'est pas atteinte. RSS et PSS sont des métriques distinctes de la mémoire cgroup ; pas de garantie de stabilité mémoire à long terme.

### Rejeu reproductible

Sur Ivy Bridge, cinq répétitions, deux captures (16 890 rapports / 16 769 trames) : v0.7 -> v0.8, décodage 372,475 -> 253,280 ms (-32,0 %), décodage + émission vers /dev/null 479,024 -> 357,766 ms (-25,3 %). SHA-256 des octets émis : `39d005ca85d1597798d0d5957ab3c28edd7cbd18a28894c1ee68a8f2a807a415`.

Rejeu hors matériel réexécuté le 11 décembre : neuf captures, 62 357 rapports et 61 032 trames identiques ; comparaison état interne et octets, plus 6 388 rapports synthétiques et 4 552 trames identiques. SHA-256 des événements EVDEV encodés issus des neuf captures dans l'ordre lexicographique des noms : `13c5c6dafe9bc582a80e889edc429c7fb6db5207063c90578049194f74bbd940`. Les captures privées ne sont pas redistribuées. Le rejeu ne vérifie pas la temporalité matérielle, ni les appels USB réels.

Recherche sysfs : médiane 957,913 -> 693,062 µs (-27,65 %), 1 000 identités concordantes et 12 cas synthétiques réussis sur la tablette. Ne garantit pas l'équivalence pour toutes les courses de déconnexion.

## Énergie — A-B-B-A, 300 s par mesure sur batterie

| Mesure | Pilote | CPU (s) | Batterie estimée (W) | Médiane des échantillons de puissance (W) | RAPL package (W) | CPU global (%) |
|---|---|---:|---:|---:|---:|---:|
| A1 | Efficiency | 1,15 | 6,376411 | 8,881520 | 2,575458 | 5,191 |
| B1 | Fusion | 2,53 | 6,340754 | 7,999024 | 2,240740 | 2,951 |
| B2 | Fusion | 2,50 | 6,318373 | 8,044618 | 2,247990 | 2,919 |
| A2 | Efficiency | 1,19 | 6,276791 | 7,976848 | 2,241174 | 1,612 |

Luminosité 29 constante, ADP1=0. CPU moyen du service 2,515 -> 1,170 s (-53,5 %). Compteur charge_now : un seul palier de 64 000 µAh par fenêtre, environ 0,525 Wh à 8,2 V. Activité système différente, notamment A1. Gain électrique non démontré, ni dégradation démontrée. Pas d'extrapolation d'autonomie.

## Validation matérielle

HID-26B bis 10/10, HID-26C ter 9/9, HID-26C quinquies 6/6, HID-26E 7/7 : 32/32 contrôles fonctionnels rapportés. Les quatre mesures Energy sont des essais de mesure distincts.

Dernier démarrage : 13:17:14 service démarré ; 13:17:19 uinput créé ; 13:18:28 mode natif confirmé. Déconnexion 13:20:02, nouvelle génération 001/009 détectée 13:20:06, uinput recréé 13:20:13, confirmation native à la même seconde. Réveil détecté 13:21:05 (+13,967 s BOOTTIME-MONOTONIC), uinput recréé 13:21:15, confirmation native 13:21:18. Deux sessions closes dans ce journal : 1 936 rapports, 1 862 trames, 5 écrêtages et 1 réancrage important. Pas d'arrêt de sécurité inattendu. Le journal ne donne pas les compteurs de la dernière session encore ouverte. Les lignes systemctl show sont tronquées, mais le journal du démarrage confirme la version lancée.

Des dérives résiduelles et réancrages persistent. La validation concerne un seul appareil, sans garantie de stabilité prolongée. La confirmation native par trois rapports ne prouve pas qu'un contact est déjà synchronisé.

## Installation / retour arrière

Sur une installation Fusion existante, depuis le répertoire contenant les fichiers :

```sh
systemctl stop ativ-smartpad.service
install -o root -g root -m 0644 hid26c-smartpad-v08.py hid26cquinquies-efficiency-supervisor.py /opt/ativ-smartpad/
install -o root -g root -m 0644 26-efficiency.conf /etc/systemd/system/ativ-smartpad.service.d/26-efficiency.conf
systemctl daemon-reload
systemctl start ativ-smartpad.service
```

Conserver le service de base, les modules Fusion/Autonomy et leurs surcharges. Si une surcharge expérimentale de même nom existe dans /run, la retirer après vérification ; ne pas effacer d'autres surcharges. Retour à Fusion : retirer uniquement `26-efficiency.conf` dans /etc (et /run si présente), daemon-reload puis restart. Utiliser un clavier/SSH pour les opérations de maintenance.

## Retour utilisateur — visibilité du premier contact (Control Center, moyen terme)

Le mainteneur signale qu'il n'a pas d'indication de quand toucher puis relâcher le SmartPad pour synchroniser le premier geste. Proposer une notification non bloquante, éventuellement via un agent de session non privilégié : attendre la création du périphérique, inviter à toucher puis relâcher en cas de besoin, signaler la confirmation native et, séparément, la synchronisation effective si elle est observable. Ne pas imposer de contact manuel systématique : le superviseur rejoue les trois premiers rapports ; un geste normal peut suffire. Si le premier rapport de masque 0x81 manque, les positions 0x82/0x83 sans masque sont ignorées ; le code confirme le mode indépendamment des trames émises. Ne pas présenter cette hypothèse comme un diagnostic certain de l'expérience observée. Ne pas lancer un second lecteur HID, ne pas interroger en boucle les journaux ; privilégier des transitions d'état structurées, dédupliquées par génération. Les écrans SDDM/verrouillés nécessitent une étude distincte de la session utilisateur. Aucun développement graphique ni protocole de notification implémenté ici.

## Empreintes des fichiers locaux vérifiés

Les empreintes correspondent aux fichiers disponibles dans le laboratoire ; leur identité exacte avec les copies installées sur la tablette peut être confirmée par sha256sum sur celle-ci.

- `c33125f5fe82c9e9e83d202470732a8dd2d90131a6fb5eede887a0d69243cbca` — `hid26c-smartpad-v08.py`
- `e52be078caa02b772eb268861ddd17060caf3516d6e2c1dfcfbeec069c761238` — `hid26cquinquies-efficiency-supervisor.py`
- `bd84e1004a7b8a815c45575ee2665248414a656ebe59d3f04ffea37587c8ab92` — `hid26c-compare.py`
- `75374467fb8685e8602329269f4c4c8ee9c51ce3f7e2c518eb5ec3e357eefc5c` — `hid26c-processing-bench.py`
- `a4919fc981d3cc02370e8bbe065a9e23b54c5af280bb9a8e63c26276b271c106` — `hid26cquater-sysfs-bench.py`
- `604fe3b380b1ecd12678e2a6f87b56d89dc32d9788b4389ce42d8b118def0340` — `hid26cquinquies-measure.py`
- `859ec8e41edbbea431babd4bd8d3852848eafd6ff8ea4d1c70b2f5d18ae0c832` — `hid26d-energy.py`
- `88c7f33871d9ae09969001d4311c4b076358d8b1882258c3309ee320a2e21267` — `hid15-activate.py`
- `9edb8d1afaa7f5a71dd1a1f16c9671848a15ca80dd159c7f4f4957f8dc5148d9` — `26-efficiency.conf`
