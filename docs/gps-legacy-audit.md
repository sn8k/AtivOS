# GPS — audit de la distribution historique 19.14.8401.4

Complément à [windrivers-audit.md](windrivers-audit.md), [gps-test-audit.md](gps-test-audit.md) et [cp210x-runtime-reference.md](cp210x-runtime-reference.md).

Source : [Documentations/GPS](../Documentations/GPS), branche main, ressource signalée par le mainteneur. Inventaire du dossier et des sous-arbres Tests/ et Tools/ non tronqués ; fichiers texte sélectionnés lus directement. Provenance OEM exacte non établie. Aucun binaire analysé ou exécuté.

## 1. Version et artefacts

Les deux INF indiquent DriverVer=10/29/2012,19.14.8401.4, NTx86. Cette distribution est postérieure de 25 jours au pilote Dell 19.14.6362.4 (date INF du 04/10/2012), mais antérieure au retrait du support des ASIC avant BCM4752 dans la branche commune de mars 2013.

| Fichier | Taille (octets) | SHA blob Git |
|---|---:|---|
| BcmGnss.dll | 4510792 | 069c95a0c7771ed951ad6018622ffa0550a820b3 |
| BcmGnssBus.sys | 77384 | 289119056431e4c97680323a65e7801b62a49031 |
| BcmGnssBus.pdb | 1436672 | 32b8ecef54ec7fc80c63dedb1f8be5da4bee4915 |
| BcmGnssLocationSensor.dll | 214600 | 4ffedfba8a29556c42573b1c5fcdf60331241d |
| BcmGnssLocationSensor.pdb | 5327872 | 0b684b8dd35c2f56b947e14a176515f690a14fd3 |
| BcmGnssGpioAcpi.dll | 54344 | 9df1b5a1e048b080f5b78127c01e55d4cdba361a |

Le moteur et le pilote de bus ont les mêmes tailles que leurs équivalents Dell, mais des blobs différents : contenus distincts, pas nécessairement code fonctionnel différent. Vérifier les sections PE et signatures RSDS, comparer hors ligne. Les deux PDB présents concernent le bus et le capteur Windows, pas le moteur GNSS. Aucun BcmGnss.pdb, plug-in CP210x ou Runtime CP210x présent dans cet arbre. L'installateur principal n'a qu'un chemin ACPI, contrairement au script Dell. Les wrappers install_4751/47511 définissent CoreId mais le script principal lu ne l'exploite pas explicitement.

## 2. BCM47511.reg retrouvé

Tests/BCM47511.reg (blob 6e173512abc43b428183e704a48e7c7f0a66795c) définit, sous HKLM SOFTWARE Broadcom Location GLL, la suppression de la valeur CoreId, RfType=GL_RF_47511_BRCM_EXT_LNA et FrqPlan=FRQ_PLAN_26MHZ_2PPM. Tests/BCM4751.reg efface également CoreId mais sélectionne GL_RF_4751_DANUBE_EXT_LNA ; BCM4752.reg fixe CoreId=4752 et GL_RF_4752_BRCM_EXT_LNA. Ce sont des profils logiciels de sélection, pas une configuration de câblage GPIO.

BcmGnssConfig.xml confirme acPortName=BCMGNSS1, lBaudRate=115200, RfType et FrqPlan identiques au profil BCM47511. Concordance avec Dell, sans preuve que ce soit la configuration Samsung effective.

## 3. Protocole et diagnostic ancien

Tests/SerialLog.py (1586 octets, blob b55cb50d61d25e55db2f76f0bc910f7894aad405) est la version historique de l'analyseur Python 2. Le code extrait les lignes du journal par direction puis sépare le flux aux transitions FC FE. Cela corrobore indépendamment le mode Barracuda de la version GPS_TEST, sans établir le framing intégral ni un checksum. Aucun calcul CRC dans cette version.

Tests/LogRawByteStreamOn.reg fixe LogRawByteStreamPerLine=0x1000 dans HAL. Tests/Serial_Validate*.bat, LOG_NMEA.reg, NetworkIoOn/Off.reg et les autres scripts fournissent des pistes de diagnostic. Tools/GlgpsRunDll.exe, SensorDiagnosticTool.exe, udpclient.exe, traceview.exe sont présents. Tools/Start_IRM_Single.bat montre une interface de commande IRM sur UDP localhost port 18724, avec une demande de position unique. Ce canal est côté hôte et ne doit pas être confondu avec le protocole UART physique.

## 4. Handoff Horizon

Trois références complémentaires : Dell 19.14.6362.4 (moteur ancien et branche CP210x prévue), GPS 19.14.8401.4 (moteur ancien distinct, profils ASIC et PDB bus/capteur, outil de diagnostic ancien), GPS_TEST 20.20.2502.18 (moteur génération 4752/47521, symboles moteur/GPIO/runtime et documentation). Exploiter les deux versions anciennes pour le protocole BCM47511 ; utiliser la version récente pour annoter les couches communes seulement après vérification des correspondances. Priorités : PE/PDB GUID/Age, comparaison des fonctions, chemin HAL et sélection du port, distinction IRM/NMEA hôte versus UART, framing ancien et fonctions moteur nécessaires à un fix.

Le package Samsung exact, le câblage des deux CP2104, les symboles du moteur 47511 et la version du plug-in CP210x contemporaine restent non établis. Recherche complémentaire non bloquante. Aucun nouveau test matériel autorisé ; ne pas exécuter les scripts, importer les fichiers reg, démarrer les outils de diagnostic ni accéder UART/GPIO. Conditions restrictives de licence présentes : ne pas redistribuer davantage de binaires ni recopier de code propriétaire dans un pilote. Vérifier les droits applicables au dépôt public.
