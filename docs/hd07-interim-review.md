# HD-07 — revue intermédiaire indépendante

2026-12-12. Complément à [Hardware Discovery Results](hardware-discovery-results.md), [Windows drivers](windrivers-audit.md), [GPS_TEST](gps-test-audit.md) et [GPS legacy](gps-legacy-audit.md). Mission interrompue par limite d'usage, pas de validation globale HD-07 ni de nouvelle opération matérielle.

## 1. Intégrité et état de livraison

Huit fichiers transmis et couverts par SHA256SUMS : 8/8 empreintes recalculées conformes. Le manifeste lui-même est le neuvième fichier reçu. Rapport intermédiaire SHA-256 627ca16243a8d5e475bd78f81bc68be1de961eb2f74cc8f8ba310724109f4201 ; pe_pdb.py 2792eb73aafc56fe0244fbdfce0f5b0c985632442772a966454888e3b8577d55 ; inventaire bd4ac702f67fadded636edaf3e45806325bb03e269b0bdd34d49c58628ea013d.

Le clone isolé est déclaré au commit d5bb5066. Inventaire de 451 chemins uniques, 253 empreintes distinctes (GPS_TEST 336, GPS 82, Dell 22, PN544 11). Aucun pointeur LFS selon le rapport, non vérifié sur l'ensemble des binaires par cette revue. Un fichier vide déclaré, Dell Installer/BcmGnssAtRilx86.dll, empreinte du contenu vide. Écarter cet exemplaire de l'analyse ; cause non établie.

HD-07A/B déclarés terminés, E/F entamés, C/D/G non commencés. Le rapport HD-06bis finalisé attendu (SHA-256 ee259b474520df2b271e341f150619d31db2f27f6ac5ca79f2f93d14b885d084) et le nouveau script hd07_v5_recheck.py et son test ne font pas partie des fichiers reçus. Les exemplaires HD-06bis déjà disponibles sont l'ancienne version. Clôture documentaire HD-06 non encore contre-vérifiée.

## 2. V5 reproduit indépendamment sur capture brute

Archive HD-06 antérieure, JSONL SHA-256 8256ce5c1b28563493583e9b3e07ae5ba7557c5f14e10c158951df41a7652cef. Relecture sans utiliser le script Claude ni le champ decoded : appariement URB S/C par identifiant, filtrage statut 0, setup GET/SET et longueurs/ID, comparaison des octets XYZ [3:15].

| Mesure | ts_real | t_mono |
|---|---:|---:|
| Premier rapport après soumission SET reporting=2, activation 1 (ms) | 64,644 | 64,743 |
| Idem activation 2 (ms) | 96,917 | 95,763 |
| Premier rapport après complétion SET, activation 1 (ms) | 64,410 | 64,614 |
| Idem activation 2 (ms) | 96,665 | 95,566 |
| Interruptions valides | 1234 | 1234 |
| Intervalle médian hors coupure >1 s (ms) | 99,986 | 99,934 |
| Intervalles <10 ms sur 1232 | 300 | 294 |
| GET Input avec XYZ identiques à un interrupt voisin à +/-5 ms | 477/486 | 467/486 |

Les résultats JSON transmis concordent aux arrondis près avec le calcul basé sur la soumission SET. Six Feature 02 : STM/LSM303DLHC ; 1234 interrupts état/event 2/4, 486 GET Input état/event 2/5. Ces événements sont déjà documentés dans HD-06, leur reproduction est bienvenue. Convention base 1 fortement corroborée, pas de validation du Custom Sensor. Conserver ts_real pour ces statistiques USB, ne pas confondre temps de collecte et temps URB, ni déduire une causalité de la proximité temporelle.

## 3. PN544 — résultats PE/PDB reçus

| Couple | GUID | Age RSDS / Info / DBI |
|---|---|---|
| NxpNfpProvider | 0FBABFA2-DBFF-4A86-B7FD-171D76D18805 | 1/1/1 |
| NxpNfcRM | 20F75646-C8D5-42DA-AEA2-36DF55ABCAFE | 2/2/2 |

Les deux JSON sont cohérents (GUID et trois âges égaux). Le chemin RSDS du provider désigne SPB_Win8Release ; cible INF NXP5441, pas NXP5440. Les symboles privés et compteurs sont rapportés, pas encore contre-vérifiés sur les PDB eux-mêmes. La récupération brute des quatre fichiers depuis le conteneur a échoué (résolution DNS), donc pas de validation binaire indépendante à ce stade. Ne pas assimiler concordance de build à compatibilité matérielle.

## 4. Revue du parseur pe_pdb.py (version intermédiaire)

Lecture seule et bibliothèque standard : bonne base pour les données connues. Tests hors ligne encore attendus. Quatre défauts reproduits sur entrées synthétiques, sans accès matériel ni exécution de binaire Windows :

- fieldlist (lignes 269–271) : padding 0xF0 n'avance pas l'offset ; entrée F0 F1 => timeout. Rejeter padding de longueur nulle et vérifier limites.
- fieldlist (lignes 299–301) : LF_INDEX cyclique => RecursionError. Ajouter ensemble des indices visités et limite de profondeur.
- PE.off (lignes 50–56) : accepte une RVA dans la queue virtuelle sans données fichier. Exemple section VA 0x1000, vsize 0x400, rsize 0x100, rptr 0x200 ; RVA 0x1150 donne 0x350, hors données brutes de cette section. Borner par SizeOfRawData et fichier ; fallback direct réservé aux headers valides.
- match (ligne 367) : vérifie Age DBI à la place d'Age Info quand DBI présent. Cas synthétique RSDS age 1, Info age 2, DBI age 1 et GUID identique => match true. Exiger cohérence stricte pour cette étude, signaler tout écart ; considérer tous les RSDS valides et renvoyer code d'échec si non concordant.

Autres réserves statiques : rva ne vérifie pas le match PE/PDB avant mapping et suppose l'ordre des sections sans traitement OMAP ; imports/exports et MSF ont peu de contrôles de limites ; version_strings recherche des chaînes, pas une lecture structurée des ressources ; compléter par tests PE32/PE32+, fichiers tronqués, tailles/indices/records invalides, mismatch GUID/Age, cas positifs et comparaison avec un lecteur de référence si déjà disponible. Ne pas utiliser les RVA ni déduire des structures complètes à partir de sorties partielles avant correction. Les résultats NFC reçus ne sont pas invalidés par le défaut Age car les trois valeurs rapportées coïncident.

## 5. Provenance GPS_TEST — première vérification

Comparaison des empreintes déclarées dans l'inventaire local avec le [manifeste GPD historique](https://gist.github.com/whid-injector/defe34a110493ed4c645d40c86bd099f) : Win32 BcmGnss.dll et BcmGnss.pdb, plug-in GPIO et cp210x.reg concordent avec les valeurs du manifeste consulté ou précédemment consignées. Plusieurs fichiers texte diffèrent. Pour Docs/cp210x.txt, vérification indépendante à partir du texte Git : 468 octets LF, SHA-256 713607d0fec184a363f8b2fbc78001662b12ca9ee5d970e57636c4e14e8a3d55 et SHA blob Git e6b05ce7f4a7ee0b5ea4a5dbb7ea1bf5903d34c0. Reconstitution CRLF de 475 octets donne exactement le SHA-256 du manifeste GPD, 327fbb4768678e36494e316c5e0d91d84dddfe7a859c8118046645f88e47e5e0. Différence de fins de ligne expliquée pour ce fichier ; ne pas généraliser à tous les écarts sans contrôle. Comparaison exhaustive reste HD-07F1.

## 6. Reprise

Corriger et tester pe_pdb.py avant exploitation de types/RVA, puis reprendre les sous-missions restantes du rapport. Fournir à la fin le rapport HD-06bis finalisé, hd07_v5_recheck.py et son test, pe_pdb.py corrigé et tests, résultats PE/PDB détaillés et études de faisabilité, manifeste actualisé. Aucune nouvelle interrogation du matériel, aucune modification ELAN. Aucun binaire ou capture privée publié par cette revue.
