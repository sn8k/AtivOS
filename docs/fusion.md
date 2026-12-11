# ATIV SmartPad — Fusion (HID-25 / HID-25bis)

**Validation sur Samsung ATIV Smart PC Pro, 11 décembre 2026.**

Fusion associe le superviseur HID-20ter (Autonomy) au décodeur Integrity v0.7. Il s’agit d’un pilote expérimental en espace utilisateur, utilisant hidraw et uinput, et non d’un module noyau. Matériel testé : ELAN USB `04f3:0740`, révision `0178`, interface 1.

## Composants

| Fichier | Rôle |
|---|---|
| `tools/elan/hid15-activate.py` | Identification et activation USB (inchangé) |
| `tools/elan/hid24quinquies-smartpad-v07.py` | Décodeur cinq slots, intégrité des ancrages |
| `tools/elan/hid25-fusion-supervisor.py` | Activation au repos, hotplug et récupération après suspension |
| `tools/elan/25-fusion.conf` | Surcharge systemd réversible |

Le superviseur conserve la logique de HID-20ter : 3 s de silence HID avant la séquence USB connue, quatre réponses attendues, création du périphérique virtuel avant le premier contact, confirmation native par trois rapports, surveillance de la génération USB et de BOOTTIME−MONOTONIC. Le budget de récupération reste limité à trois tentatives sur 300 s avec un intervalle minimal de 15 s. Aucun reset USB forcé.

Le décodeur exploite les rapports `0x81` (masque), `0x82` (ancrages absolus) et `0x83` (déplacements relatifs signés). Le bit `0x10` de b1 du rapport relatif sélectionne l’échelle ×5 pour les deux paires. Cinq slots EVDEV type B sont exposés. Les limites absolues natives retenues sont 2660/1400 ; la sortie virtuelle est bornée à 2659/1399, pour 86 × 50 mm déclarés (31 × 28 unités/mm). Un ancrage impossible libère la session et impose de nouveaux ancrages. Un réancrage N→1 dépassant 100 unités sur un axe recrée la session de tracking.

## Validation hors ligne

Rejeux exécutés avec Integrity v0.7 le 11 décembre 2026 :

| Capture | Rapports | Trames | Invariants EVDEV |
|---|---:|---:|---|
| HID-06bis | 8325 | 8230 | PASS |
| HID-10 | 4910 | 4888 | PASS |
| HID-22 | 3798 | 3769 | PASS |
| HID-22quater | 6805 | 6733 | PASS |
| HID-24 | 14977 | 14919 | PASS |
| HID-24bis | 2801 | 2668 | PASS |
| HID-24ter | 5781 | 5183 | PASS |
| HID-24quater | 13047 | 12792 | PASS |
| HID-24quinquies | 1913 | 1850 | PASS |
| **Total** | **62357** | **61032** | **9/9** |

Les rejeux vérifient notamment les bornes, les tracking IDs, le nombre de contacts et la libération finale. HID-24ter est une capture partielle ; les résultats concernent uniquement les rapports disponibles. Les captures brutes privées ne sont pas incluses dans cette publication.

## Validation matérielle

- HID-24quinquies : 6/6 tests fonctionnels, 1913 rapports, 1850 trames, 35 rapports ×5, un écrêtage, aucun réancrage au-delà du seuil.
- HID-25 : 12/12 tests fonctionnels, 4849 rapports, 4682 trames réparties sur trois sessions ; cinq écrêtages et aucun réancrage au-delà du seuil. Activation initiale et reconnexion en environ 5 s ; récupération après suspension de 18,509 s en environ 9 s. Arrêt volontaire propre.
- HID-25bis : 6/6 tests confirmés par l’utilisateur (service, multitouch, hotplug, S3, reboot, disponibilité automatique). Au reboot du 11/12/2026, service démarré à 11:32:06, périphérique créé à 11:32:12, confirmation native à 11:32:22. Aucune intervention d’activation manuelle.

Les cinq slots indépendants avaient été confirmés lors de HID-23bis. Les dernières campagnes de Fusion ne contiennent pas de trames à cinq contacts ; elles ne constituent donc pas une nouvelle validation spécifique de cinq doigts après veille.

## Installation sur une installation Autonomy existante

Depuis le répertoire contenant les deux scripts Fusion et `25-fusion.conf`, en root :

```sh
systemctl stop ativ-smartpad.service
install -o root -g root -m 0644 hid24quinquies-smartpad-v07.py hid25-fusion-supervisor.py /opt/ativ-smartpad/
install -d /etc/systemd/system/ativ-smartpad.service.d
install -o root -g root -m 0644 25-fusion.conf /etc/systemd/system/ativ-smartpad.service.d/25-fusion.conf
systemctl daemon-reload
systemctl start ativ-smartpad.service
systemctl is-enabled ativ-smartpad.service
journalctl -b -u ativ-smartpad.service --no-pager
```

Conserver le service original, `20-autonomy.conf`, HID-20ter, HID-11 et HID-15. Le fichier `25-fusion.conf` surcharge ExecStart. L’installation suppose Autonomy déjà installée et activée au démarrage.

Retour arrière :

```sh
systemctl stop ativ-smartpad.service
rm /etc/systemd/system/ativ-smartpad.service.d/25-fusion.conf
systemctl daemon-reload
systemctl start ativ-smartpad.service
```

## Limites et suites

- Pas de mesure indépendante de précision physique ; petites dérives et écrêtages subsistent.
- Gestes KDE à quatre doigts validés ; gestes à cinq doigts dans libinput non démontrés.
- Z et états de contact décodés à titre expérimental, sans rejet de paume ni pression EVDEV activés. Recalibrage matériel non établi.
- La description systemd et le message final du superviseur restent hérités des prototypes précédents ; ils ne changent pas le fonctionnement.
- Le coût CPU au repos, les réveils périodiques et la consommation énergétique doivent être mesurés dans HID-26 (Efficiency). Le portage noyau et le SmartPad Inspector restent des travaux distincts.
- Validation sur un seul exemplaire matériel ; pas de garantie de compatibilité universelle.

## Empreintes SHA-256 des fichiers locaux préparés

- `88c7f33871d9ae09969001d4311c4b076358d8b1882258c3309ee320a2e21267` — `hid15-activate.py`
- `8ab3335a0e00ce951d3720bd0dc35844188b7fd0f8e5c731ad57dd23d229c77a` — `hid24quinquies-smartpad-v07.py`
- `5b6f886aafca20528cf5bdb5f391491e1530a6beafeace63674c1792709d0a5c` — `hid25-fusion-supervisor.py`
- `970f00c4597e8e49ac91799741286d3af50f95e31d2efaa56c0580dcc2a517c7` — `25-fusion.conf`
