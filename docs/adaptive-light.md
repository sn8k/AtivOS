# Adaptive Light — HD-08B : caractérisation ALS

2026-12-12. Suite de [HD-07](hd07-final-review.md) et [revue intermédiaire HD-08B](hd08b-interim-review.md). Caractérisation nocturne validée ; aucune politique de luminosité ni agent permanent déployé. XE700T1C, Debian 13, Linux 6.12.121+deb13-amd64, KDE Plasma/KWin 6.3.6 Wayland.

## Livraison et revue
Archive privée HD-08B-final.tar.gz, 144038 octets, SHA-256 0b66e64a95c2fadb26505909874bf57793dc00cb18ee10b36fccb61316bcc761. 34/34 empreintes internes conformes. V1 et v2 identiques aux empreintes de revue intermédiaire ; v3 SHA-256 06ff3895dfd3c53468e986c93f4ec7bec9cfbdcfadcd008d96e258cf7e9ee869 ; analyseur 527eaba725c4c3b64a029337b433ea51d396dcd481819a7be23006027c09f530. 35/35 tests réexécutés avec Python -I -W error (12 cycle de vie, 17 v3, 6 analyseur). 13 mutations détectées par rejeu du script ; le script global atteint le timeout de revue avant la dernière, testée séparément avec la mutation exacte stdin-no-select : échec attendu par alarme de garde. 14/14 défauts détectés au total. Rejeu de l'analyseur : les cinq sorties (JSON, Markdown et trois CSV) identiques octet pour octet. Contre-calcul distinct des compteurs et durées par valeur à partir du JSONL.

## Matériel et accès
ACPI0008/acpi-als sous EC PNP0C09, iio-sensor-proxy 3.7, mode udev iio-poll-als. Identifier par nom, pas numéro iio:device. ClaimLight autorisé depuis Konsole locale, refusé en SSH ; ne pas modifier Polkit ni utiliser root. Exposer HasAmbientLight, LightLevel, LightLevelUnit avec état fraîcheur/acquisition. Localisation physique rapportée par Yann après campagne : sur la tranche de l'écran entre Rotation Lock et Power ; non démontrée par les notes de capture. Source renforcée : lampe annulaire LED pour vidéo, trois modes d'éclairage ; mode et intensité non quantifiés. Correction de l'indication antérieure près de la caméra.

## Résultats
Capture complète 033945 : 478 enregistrements, 422 polls, séquence continue, intervalle maximal 1,033141 s, ClaimLight/ReleaseLight OK, 420,855091 s entre réponses. 40 notifications LightLevel, 2–29 lux observés, pas de saturation établie. Acquisition interrompue 033723 : 171 enregistrements, 138 polls, ReleaseLight OK. Deux références complètes. V1 030553 avec trou de 123,100331 s reste exploitable seulement par segments justifiés ; durée totale compteurs 204,175702 s (141 s du tableau final est erroné). Acquisition SSH refusée inexploitable.

Valeurs maintenues entre notifications, pondérées par durée. Conditions stables au sens des confirmations, pas éclairage physiquement contrôlé :
| Condition | Durée s | Médiane lux | Moyenne lux |
|---|---:|---:|---:|
| Normal 1 | 60,094 | 4 (cache avant claim) | 4 |
| Masque | 40,397 | 2 | 2 |
| Normal 2 | 54,133 | 4 | 3,701 |
| Renforcé | 47,040 | 12 | 12 |
| Normal 3 | 64,410 | 5 | 5,071 |

Normal 1 : cache 4 lux avant claim, aucune notification pendant 62,47 s ; pas de preuve indépendante de fraîcheur de la valeur. Lire la propriété après claim et traiter explicitement la fraîcheur inconnue ; ne pas confondre absence de notification et absence de lecture. 38/39 intervalles entre notifications sont compatibles avec des multiples de 0,801 s à 0,045 période près : cadence d'interrogation probable, pas observation directe de chaque interrogation ni preuve d'absence de polling sans claim. Normal 3 : 6 lux à +235,460 s, confirmation +235,684 s, dernier plateau 5 lux à +240,262 s, soit 4,578 s après confirmation. Corrige le tableau de réponse qui retient un passage antérieur à 5 lux. Latence intrinsèque et convergence 0,8–1,6 s non démontrées : début/fin réels des gestes non horodatés. Réflexions de la main/l'écran possibles, non démontrées. Pas de calibration, plage de jour à explorer.

## Activité EC et CPU
Calcul indépendant sur premier/dernier relevé de compteurs (avant claim/après release pour les acquisitions complètes, donc petite marge hors claim) :
| Capture | Durée s | Delta GPE17 / SCI | GPE17/s | CPU proxy total ms (start/stop) |
|---|---:|---:|---:|---:|
| 025703 baseline SSH | 300,085950 | 190 / 190 | 0,633152 | 2,962 |
| 030553 baseline locale | 300,107781 | 200 / 200 | 0,666427 | 3,707 |
| 030553 acquire avant masque | 59,017710 | 330 / 330 | 5,592 | non isolable |
| 033723 acquire | 136,386308 | 849 / 849 | 6,224965 | 151,898 |
| 033945 acquire | 420,886896 | 2527 / 2527 | 6,003988 | 454,395 |

Taux de l'acquisition complète ~9,01 fois la référence locale ; CPU service ~64,75 ms/min (~0,108 % d'un coeur) sur la durée start/stop 421,086 s, référence locale ~0,741 ms/min. Les fenêtres retenues diffèrent légèrement du rapport agent (419,1 s/135 s). Retour 0,63 GPE17/s après libération rapporté par l'agent, pas de série brute 30 s incluse ; inventaire final disponible. Egalité des deltas SCI/GPE17, ne démontre pas à elle seule une source exclusive. Association répliquée, pas démonstration causale, pas mesure de watts, pas de conclusion autonomie. _ALI (facteur 59/68 et plancher) et _Q70 (Notify conditionnel ALSE=2 et IGDS) décrits dans rapport à partir de DSDT, non réaudités ici. Ne pas supposer notification active et utilisable sans claim. _ALR 0–100 lux et ajustements relatifs 5–118 %, pas une courbe absolue de luminosité.

## Outil v3
ALS-LC-09 et ALS-LC-10 corrigés, ReleaseLight non confirmé retourne 4, nettoyage en erreur 5, claim refusé 3, interruption 130/143. Tests simulés, aucun essai réel v3. Risque résiduel select/read concurrent ; agent sans stdin. Un callback GLib/D-Bus qui lève pendant l'exécution peut encore être traité par la bibliothèque sans propagation à run ; futur agent doit assurer erreurs fatales explicites et réconciliation du propriétaire D-Bus. Stop écrit avant fermeture : une erreur de fermeture peut modifier le statut final après écriture du stop. Ne pas employer ce script comme agent permanent. V2 utilisée sur les captures matérielles, aucune écriture de luminosité ni changement de services observé. 

## Décision et suite
HD-08B clôturé comme caractérisation initiale. Adaptive Light faisable via agent de session séparé et lecture iio-sensor-proxy ; Control Center peut afficher lux, mode, qualité/fraîcheur, disponibilité et état d'acquisition, sans devenir propriétaire de la réclamation. Ne pas écrire la luminosité avant arbitrage PowerDevil (manuel, dim, écran éteint, veille) et spécification de politique. Libération lorsque inutile, surveillance NameOwnerChanged, reprise uniquement dans contexte autorisé. Hystérésis/filtrage et intermittence à évaluer, aucun seuil adopté. Etudier chemin événementiel existant en lecture de sources, pas EC/WMI/SMI ni activation de notifications non documentées.

Proposer HD-08B complément : court essai réel v3 supervisé, puis A-B-B-A sous éclairage fixe et secteur, quatre fenêtres séparées de 240 s et pauses 30 s, mêmes conditions et activité utilisateur standardisée entre blocs, vérifier absence d'atténuation, aucune interaction pendant blocs. Répétition séparée B-A-A-B ou A-B-B-A si nécessaire. Vérifier état des autres clients si observable ; mesurer deltas GPE17/SCI/CPU, pas énergie sur secteur. Annulation/échec non nul arrête série. Acquisition en session KDE locale, pas SSH ; aucun privilège ni changement de configuration. L'agent local prépare commandes et tests hors ligne, mainteneur lance la campagne après accord. Une campagne de jour séparée avant définition de courbe. Mesure électrique ultérieure à coordonner avec Autonomy, pas de conclusion à partir des seuls compteurs. Aucun code ni capture privée publié.
