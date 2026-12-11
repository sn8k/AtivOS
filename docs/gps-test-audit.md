# GPS_TEST — audit de la ressource Broadcom récupérée

2026-12-11. Complément à [l'audit des pilotes Windows](windrivers-audit.md), [CP210x Runtime](cp210x-runtime-reference.md) et [Hardware Discovery Results](hardware-discovery-results.md).

## Provenance et périmètre

Le mainteneur a ajouté [Documentations/GPS_TEST](../Documentations/GPS_TEST) au dépôt. Le répertoire comporte un exécutable GLMap, GPS_TEST.cmd et le package Windows_Location_20.20.2502.18_16.19.13.179780_NoWHCK/20.20.2502.18_16.19.13.179780/. L'inventaire Git récursif du package (354 entrées, non tronqué) confirme la présence des fichiers recherchés après la piste GPD Pocket. Aucune vérification SHA-256 indépendante contre le manifeste GPD, ni examen PE/PDB effectué à ce stade. Seuls l'arborescence et des fichiers texte sélectionnés ont été lus ; aucun outil Windows, script de test ou fichier .reg exécuté.

## 1. Artefacts prioritaires

Les variantes Win32 et x64 possèdent le moteur GNSS, le plug-in CP210x et sa bibliothèque Runtime, ainsi que leurs symboles. ARM contient le moteur et ses symboles mais pas ces deux DLL CP210x. Extrait de l'inventaire Win32 (tailles en octets, SHA blob Git, non SHA-256) :

| Fichier | Taille | Blob |
|---|---:|---|
| BcmGnss.dll | 7208008 | 5c06dde0c00e1ed01629f4855da14cb31a219feb |
| BcmGnss.pdb | 3943424 | 924ede51ba3b86f1eedd79af4dea7aa1886af722 |
| BcmGnssGpioCp210x.dll | 66120 | f17c2701fbe7d3945e9dd217c8403fe219b16829 |
| bcmgnssgpiocp210x.pdb | 1585152 | f6282ea9609db2715a8d1d8a380de9e6f645f8fa |
| CP210xRuntime.dll | 66632 | 4b64b38d90608483832490b08b4e973241c82dde |
| CP210xRuntime.pdb | 723968 | 3c3a33fc210beaa011f0f54716424e828daf07c7 |

Présence également des PDB du bus, du capteur Windows et de la couche RIL, de Docs/Windows_Location_Sensor.pdf, acpi.txt, bringup.txt, cp210x.txt, traceview.txt, UserManual.zip et notes de version. Les PDF et l'archive UserManual n'ont pas été ouverts. Vérifier GUID/Age RSDS de chaque couple DLL/PDB avant d'interpréter les symboles ; leur présence seule ne garantit pas qu'ils sont complets ni concordants.

## 2. Limite de compatibilité déterminante

Readme.txt §2.1 annonce les ASIC BCM4752 et BCM47521. MicrosoftWindowsLocationReleaseNotes.txt, version 19.16.4103.11 du 31/03/2013 (lignes 125–141), indique explicitement l'abandon des ASIC antérieurs au BCM4752 dans BcmGnss.dll et le retrait des sections INF correspondantes ; une distribution séparée est annoncée pour BCM47511 et plus anciens. La version 19.16.1742.11 du 12/03/2013 (lignes 145–167) comportait encore des sections pour BCM4751, BCM47511, BCM4752 et CP21x. Les PDB CP210x sont indiqués comme ajoutés en 19.17.1900.12 (10/06/2013).

La distribution récupérée est donc une référence du transport et du moteur de génération 4752/47521, **pas** un remplacement du moteur 47511 de Dell 19.14.6362.4. Les mentions historiques BCM47511 dans README ne prouvent pas le support du moteur courant. BCM47511.reg n'a pas été retrouvé dans l'arborescence malgré sa mention au README.

| Référence | Utilisation |
|---|---|
| Dell 19.14.6362.4, INF 2012 | Référence moteur BCM47511, paramètres et analyse du protocole ancien |
| 19.16.1742.11 (mars 2013) | Version intermédiaire à rechercher si possible, non acquise |
| GPS_TEST 20.20.2502.18 / 16.19.13.179780 | Référence symbolisée CP210x, architecture, logs et comparaison des générations |

## 3. Configuration et sélection de port

Win32/cp210x.reg (blob 05462a8c41bf3014d2ed370d4872331605d94bec) définit HKLM SOFTWARE Broadcom Location HAL, PortName=auto:cp210x. Il ne contient pas de numéro de port physique, de GPIO, de numéro de série ou d'identifiant d'instance discriminant les deux convertisseurs.

Docs/cp210x.txt (blob e6b05ce7f4a7ee0b5ea4a5dbb7ea1bf5903d34c0) contient uniquement les prérequis de connexion USB et du pilote VCP Silicon Labs, pas de schéma ni de séquence GPIO.

Win32/install_cp210x.bat sélectionne ConnectivityBus=CP21x ; install.bat utilise un chemin d'installation du capteur distinct de celui ACPI. Les notes de version du 16/07/2012 décrivent l'ajout d'une détection automatique du port CP210x qui ouvre puis referme un port. Étudier son algorithme hors ligne ; ne pas reproduire ce comportement sur l'ATIV avant attribution et validation des risques.

BcmGnssConfig.xml : PortName=BCMGNSS1, BaudRate=921600, RfType=GL_RF_4752_BRCM_EXT_LNA, FrqPlan=FRQ_PLAN_26MHZ_2PPM. À comparer aux 115200 du package 47511 Dell : paramètres différents, ni l'un ni l'autre mesuré sur l'ATIV. Ne pas appliquer ces valeurs à l'aveugle.

## 4. Nouvelle piste protocolaire : SerialLog.py

Win32/Tests/SerialLog.py (blob 16c67198714de911bf474f2a1479ba6dc5139e3e ; identique dans ARM/x64) est un analyseur Python 2 de journaux texte Hôte/ASIC, non un pilote. Il distingue explicitement le mode Sardine (BCM4752 et plus récents) et le mode Barracuda (BCM47511 et plus anciens, option -b/--barracuda). Le mode ancien découpe les journaux sur la transition FC FE. Le code comporte aussi une table CRC sur 8 bits, une transformation finale par échange de demi-octets et des règles d'échappement et de découpage pour les autres formats. La fonction de calcul CRC n'est pas appelée par le chemin principal de ce script ; ne pas conclure que toutes ses règles s'appliquent au BCM47511. Reconstituer la grammaire à partir du moteur ancien et d'exemples fiables, tester sur données synthétiques, sans recopier de code propriétaire dans un futur pilote.

Win32/Tests/LogRawByteStreamOn.reg et Debug_HAL.reg montrent la présence de mécanismes de journalisation brute UART et HAL. Les notes de version documentent des paquets, numéros de séquence, CRC et erreurs de format. Il reste à déterminer quelles données sont produites sur UART et lesquelles (NMEA notamment) sont générées par le moteur hôte. Aucun dialogue matériel encore établi.

## 5. Handoff HD-07 — Horizon

1. Vérifier la provenance et les empreintes des fichiers contre le manifeste GPD déjà consigné ; signaler les divergences et les éventuels pointeurs LFS.
2. Examiner les couples PE/PDB concordants Win32/x64 du moteur, du plug-in GPIO et de CP210xRuntime ; extraire noms/types et signatures utiles. Comparer à l'ancien moteur Dell, pas d'hypothèse de compatibilité de commandes par défaut.
3. Étudier la sélection auto:cp210x, les accès GPIO, l'alimentation/reset et la préservation NVRAM ; différencier le comportement générique de la bibliothèque et celui spécifique à un ASIC.
4. Analyser SerialLog.py, les docs et notes de version ; chercher des descriptions ou traces de protocole BCM47511. Déterminer ce qui est transport, données de navigation et moteur de calcul hôte. Proposer une faisabilité argumentée, non un pilote prématuré.
5. Le package Samsung exact et l'attribution des deux CP2104 restent inconnus. La recherche d'une version intermédiaire reste utile, non bloquante.

Analyse statique exclusivement. Aucun .reg importé, outil GLMap ou GPS_TEST.cmd lancé, accès UART/GPIO, effacement NVRAM, installation de pilotes ou modification ELAN. Ne pas exécuter les tests constructeurs, notamment Delete_NVRAM.reg. Les fichiers propriétaires (y compris les scripts) comportent des conditions de licence restrictives ; vérifier les droits de détention, analyse et redistribution applicables, éviter toute publication supplémentaire et privilégier une documentation de comportement indépendante. Aucun binaire ajouté par cette revue.
