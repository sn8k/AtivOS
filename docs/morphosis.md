# Morphosis — HD-08A : mode tablette natif KWin

2026-12-12. Suite de [HD-07](hd07-final-review.md). **Validé dans les conditions M1-A/B ; aucun composant supplémentaire nécessaire à ce stade.** Plateforme de référence XE700T1C, KDE Plasma/KWin 6.3.6 Wayland, ELAN Experimental Efficiency.

## Vérification de la livraison
Archive privée reçue hd08a.tar.gz : 49 967 octets, SHA-256 ea7b467bd4785796eae5c1fd7def983a295b9809ac13696f2ecef0f49341c825 (différente de l'archive HD-08A-results.tar.gz annoncée par l'agent : 48 633 octets, SHA-256 9d241dba893a0e3e453744548b7cb827d6c708618b8a1881aa031202dc414209 ; cause non vérifiée). 12/12 empreintes internes conformes. 15/15 tests synthétiques réexécutés hors ligne. Rejeu de l'analyseur : JSON identique à la livraison. Contre-calcul distinct à partir de la capture JSONL : 432 enregistrements, séquence locale continue 1–432, MONOTONIC non décroissant, 173 événements netlink kernel et 173 udev, six signaux tabletModeChanged. La continuité locale ne démontre pas l'absence de perte en amont.

| Artefact privé | SHA-256 |
|---|---|
| HD-08A-rapport.md | 23369b67300e1cfbf8d71680a696ea2afde73344ae74b3e56a8869a64850bd84 |
| Capture JSONL | dc50c16ecab14914b9fba85fbfd16b5ff3f6336583f9cdcc04b891e95dbb608f |
| hd08a_observer.py | 7b9ea43a540c40fed95e46d8e22fe5a98ba7963fcd9d913c8a6f446f27c51990 |
| hd08a_timeline.py | a430d70223a5e091601dae439e1ec7e828f01c8709a2ab6684e80fd6037a5a89 |
| test_hd08a.py | adf36a998c3f9bd39d074af2eb6fed557dab824bb7762eec0544c774bc82b26b |

## Résultats
KWin en mode auto (clé TabletMode absente), aucun switch de mode tablette, écran tactile maXTouch reconnu, aucune souris externe. Hub dock 0424:2514 sur 1-1.3, ELAN 04f3:0740 sur 1-1.3.1. Ne pas confondre avec le hub interne 3-3. Trois pointeurs KWin au départ : souris HID du dock, Consumer Control du dock (également classé pointer), SmartPad virtuel. Les identifiants eventN sont propres à la session.

| Cycle | Retrait : signal tabletMode=true (ms) | Insertion : signal false (ms) | Insertion : deviceAdded virtuel (ms) |
|---|---:|---:|---:|
| 1 | 341.113 | 894.037 | 5031.813 |
| 2 | 339.282 | 805.803 | 4677.523 |
| 3 | 352.068 | 863.654 | 4948.940 |

Délais MONOTONIC de réception par l'observateur, ancrés au premier événement netlink kernel add/remove du hub, non temps physique de manipulation ni temps noyau. 6/6 changements de mode attendus et aucun changement supplémentaire enregistré. Retrait : les deux pointeurs physiques disparaissent avant le hub ; le virtuel est le dernier, deviceRemoved 20–22 ms après le hub. Ne pas affirmer que le virtuel ne joue aucun rôle : il compte dans l'heuristique KWin et peut retarder la bascule au retrait. Insertion : retour portable avant création du virtuel, grâce aux pointeurs physiques. Ordre des signaux reçus variable (au cycle 3 insertion, Consumer Control précède le signal de mode, la souris le suit). Aucune causalité précise entre callbacks établie. Les snapshots observent déjà tabletMode=true à 340.629 / 338.790 / 349.470 ms, avant réception du signal correspondant ; délai réel de KWin non isolable (appels D-Bus synchrones et ordonnanceur). Maximum signal reçu 352.068 ms, donc environ 0.35 s, non borne stricte de 350 ms.

M1-B : logind PrepareForSleep true puis false, delta BOOTTIME 38.571150 s, delta MONOTONIC 5.062467 s, suspension estimée 33.508683 s. Dock présent, aucune bascule enregistrée ; virtuel absent temporairement, les deux pointeurs physiques restent dans la table KWin ; deviceAdded virtuel 4.072 s après réception de PrepareForSleep(false). Service active/running, même PID et NRestarts=0 dans tous les relevés. Réapparition du périphérique virtuel ne prouve ni synchronisation des contacts ni fonctionnement des gestes. Comportement visuel et essais utilisateur détaillés non rapportés. Pas d'accès au journal système ; ordre de réception après veille ne reflète pas forcément ordre interne des pilotes.

## Revue et limites
Observateur relu, pas de commande privilégiée, lecture sysfs et D-Bus, abonnements netlink ; seuls tests hors ligne exécutés dans cette revue. Réserves pour une réutilisation : appels synchrones dans boucle GLib susceptibles de retarder les notifications ; état des périphériques mis en cache et non réconcilié à chaque snapshot ; course entre isdir et listdir dans virtual_touchpads lors du hotplug ; kwin_rule ne traite pas complètement modes forcés/switches. Aucun de ces points n'invalide les signaux et états observés dans cette session. Ne pas intégrer cet observateur tel quel au Control Center comme service permanent.

## Décision
Retenir le mode auto natif KDE : aucun pilote, mapping PS/2, démon, switch uinput ou réglage supplémentaire pour Morphosis. Le mécanisme suit les capacités d'entrée présentes plutôt que directement le hub physique. Échec isolé du virtuel sans disparition des pointeurs physiques ne déclenche pas nécessairement le mode tablette, corroboré par la reprise observée. Perte totale du clavier/dock alors que hub présent : comportement attendu, non testé. Souris externe (M1-C), démarrage docké/non docké, changement de dock pendant S3 non testés ; vérifier lors d'usages futurs si nécessaire. Ne pas modifier artificiellement ELAN pour reproduire une panne. Pas de garantie pour autres machines, versions KDE ou configurations.

Control Center : exposer séparément présence physique du dock, mode KWin, présence des pointeurs et état opérationnel SmartPad. État de mode tablette lisible via org.kde.KWin.TabletModeManager, objet /org/kde/KWin, propriété tabletMode et signal tabletModeChanged. Contrat de lecture seule à coordonner avec le chantier Control Center. Aucun code ni capture privée publié par cette revue. Suite proposée HD-08B Adaptive Light, baseline avant acquisition ALS.
