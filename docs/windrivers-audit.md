# Windows Driver Archive — audit préalable HD-07

Date : 2026-12-11. Complément à [Hardware Discovery Results](hardware-discovery-results.md).

Sources : [Documentations/WinDrivers](../Documentations/WinDrivers) et [Documentations/GPS_BCM4751_W8_A02-P0P15_ZPE](../Documentations/GPS_BCM4751_W8_A02-P0P15_ZPE), branche main. Le second répertoire a été signalé par le mainteneur après le premier inventaire, qui ne contenait pas de package GNSS identifiable. Aucun exécutable ni binaire propriétaire exécuté ou copié pour cette revue ; seuls noms, métadonnées et fichiers texte sélectionnés ont été examinés.

## Packages WinDrivers

| Package | Pertinence |
|---|---|
| ATMEL FW Update Driver 6.2.9200.16384_WHQL | Écran tactile ; vérifier les identifiants avant toute comparaison. Aucun flash. |
| Broadcom SDIO WLAN Driver(Win8) 5.93.97.76(WHQL) | WLAN SDIO BCM43241/4330 (fichiers firmware et configuration), pas le GNSS recherché. |
| Intel CloverTrail Sound Driver 32bits V6.2.9200.27899_Rtk53 | Plateforme Clover Trail, ne pas assimiler à l'ALC269VC/HDA de notre ATIV Ivy Bridge. |
| Nuvoton SPB Driver 8.1.111.5005 | Package à inventorier par INF si pertinent ; compatibilité non démontrée. |
| PN544 NFC Driver (SPB, Win8 x86) 1.3.4.4_WHCK | Référence comparative importante, voir ci-dessous. |
| William Drv Package + TSP WA 2 WW52 PR6 | Package composite Intel caméra ISP/DPTF/GPIO/I2C/UART/IPC/SPI etc. GpioClv.inf indique explicitement Atom Z2760 et INT33B2 ; inteli2c.inf cible INT33B1. Pas le package plateforme XE700T1C Ivy Bridge. Compatible avec la famille Clover Trail, possiblement ATIV Smart PC non-Pro XE500T1C, provenance exacte non établie. |

## PN544 : matériel voisin, symboles de débogage précieux

Répertoire : `Documentations/WinDrivers/PN544 NFC Driver (SPB, Win8 x86) 1.3.4.4_WHCK/`.

INF et DrvInfo.ini lus directement : ACPI\NXP5441, NTx86, DriverVer 09/14/2012,1.3.4.4. Notre DSDT expose NXP5440. Ne pas traiter ce package comme pilote exact de la machine. L'INF contient `SupportedUartHwIds` incluant `USB\VID_10C4&PID_EA60&REV_0100`, un convertisseur FTDI et une chaîne SSID/SSVID. Cela corrobore l'existence d'un transport UART dans cette famille malgré le libellé SPB. Il ne prouve pas le raccordement des deux CP2104 de notre tablette. L'INF définit aussi des paramètres de polarité, radio, idle, téléchargement firmware et configuration EEPROM ; ne pas appliquer ces valeurs à notre matériel.

Artefacts intéressants (tailles en octets, SHA blob Git, pas SHA-256 du fichier) :

| Fichier | Taille | Blob |
|---|---:|---|
| NxpNfpProvider.dll | 453960 | 2d325a28410956a4257fb5089793e559bee70a11 |
| NxpNfpProvider.pdb | 5655552 | 4695755213e583519db894b5936cbb8d519c6c07 |
| NxpNfcRM.dll | 311624 | 488250d89a036f641855a58914eb583528002a74 |
| NxpNfcRM.pdb | 4451328 | 835390b40e87ef812cf5ad969240f30fddab3bdc |

Les PDB peuvent contenir des symboles, types, chemins et structures utiles à la compréhension du transport. Leur contenu et leur correspondance avec les DLL n'ont pas encore été vérifiés. Les DLL de firmware libpn544_C2fw et C3fw existent aussi ; analyse statique uniquement, aucun chargement ni flash.

## BCM47511 : nouvelle référence GNSS contemporaine

Répertoire : `Documentations/GPS_BCM4751_W8_A02-P0P15_ZPE/`. Le fichier Version.txt identifie BCM47511 Standalone GPS Solution, A02, version 19.14.6362.4, Tablet ST2, Windows 8/8.1 32 bits, créé le 15/10/2013. Desc.xml confirme la version. Le [pilote Dell P0P15](https://www.dell.com/support/home/en-ca/drivers/driversdetails?driverid=p0p15) correspond au nom de l'archive et à la version. DriverVer des INF : 04/10/2012, 19.14.6362.4. Package Dell, pas Samsung ; référence du composant candidat identique, transport et câblage de l'ATIV non confirmés.

### Fichiers et preuves textuelles

| Fichier (Win32/) | Information |
|---|---|
| BcmGnss.dll | Moteur GNSS, 4510792 octets, blob 333c3d9ee0bf291bbfd99b6b0076cbe717bf1326 |
| BcmGnssBus.sys | Transport ACPI/UART/GPIO, 77384 octets, blob 3f2557d76e98f66938e3ac1bed0196c9d65445df |
| BcmGnssGpioAcpi.dll | Plug-in GPIO ACPI, 54344 octets |
| BcmGnssBus.inf | ACPI BRCMGPS, BCMGNSS, BCM4750, BCM4751, BCM4752 ; aucun identifiant CP210x dans les modèles INF |
| BcmGnssConfig.xml | acPortName BCMGNSS1, lBaudRate 115200, RfType GL_RF_47511_BRCM_EXT_LNA, FrqPlan FRQ_PLAN_26MHZ_2PPM |
| install_47511.bat / install_4751.bat | Sélection CoreId 47511 / 4751 |
| install.bat | CoreId par défaut 47511 ; chemin ACPI et branche conditionnelle CP210x |
| Readme.txt | Documentation des transports, tests, historique de développement |

Installer/ contient How.to.install.pdf et broadcom_Location_x86_ACPI_LTO_19.14.6362.4.msi. Le PDF n'a pas été analysé. Le mainteneur a fourni une capture du contenu visible du MSI : BcmGnssAtRilx86.dll, BcmGnssBusx86.cat/.inf/.sys, BcmGnssConfigx86.xml, BcmGnssGpioAcpix86.dll, BcmGnssLocationSensorx86.cat/.dll/.inf, BcmGnssx86.dll et devcon.exe. Cet inventaire est cohérent avec la variante ACPI ; devcon.exe est présent, mais aucun plug-in GPIO CP210x, CP210xRuntime.dll ou fichier de registre CP210x n'apparaît dans cette liste. Les tables internes du MSI et les empreintes des fichiers extraits n'ont pas été vérifiées indépendamment ; identité binaire avec Win32/ non établie.

Readme.txt §2 décrit le moteur BcmGnss.dll, le wrapper BcmGnssBus.sys, le transport ACPI/UART et BcmGnssGpioAcpi.dll. I2C non pris en charge dans cette version décrite. Le README qualifie sa version d'évaluation ; ne pas confondre ce texte générique avec une certification du package Dell complet. BCM47511 = nom de kit Beluga, BCM4751 = Thames (§4.2.3).

Point majeur : install.bat contient une branche INSTALL_CP210X, qui prévoit BcmGnssGpioCp210x.dll, CP210xRuntime.dll, cp210x.reg et Docs/cp210x.txt. Ces fichiers ne figurent pas dans l'arborescence Win32/ inspectée ni dans la liste du contenu du MSI fournie par le mainteneur. Les scripts font également référence à Tests/BCM47511.reg et Tools/devcon.exe absents de l'arborescence Win32/ (devcon.exe est toutefois visible dans le MSI). Le README §4.2.3 mentionne install_cp210x.bat pour les kits d'évaluation USB ; historique du 13/09/2012 : procédure de mise hors tension CP210x préservant la NVRAM du récepteur. Ces preuves montrent une variante CP210x prévue dans la famille logicielle BCM47511, pas une preuve de câblage Samsung. Le débit 115200 est une valeur de configuration du package, pas une mesure sur l'ATIV.

### Conséquences pour Horizon

Le moteur 47511 de 2012 devient la référence comparative prioritaire avec le pilote générique 4752 de 2014 précédemment étudié. Rechercher statiquement la sélection du transport, les chemins HAL, les messages d'initialisation et d'arrêt, le framing propriétaire, les checksums et la séparation entre NMEA produit par le moteur hôte et données réellement échangées sur UART. Ne pas présumer un flux NMEA directement accessible sur ttyUSB. Comparer les commandes GPIO avec le plug-in CP210x du package 2014, sans transposer automatiquement les valeurs du plug-in ACPI.

Retrouver les fichiers CP210x et registres de la même version si possible ; pas de nouvelle extraction du MSI nécessaire pour le seul inventaire visible. Une extraction hors ligne et une comparaison SHA-256 restent utiles si l'analyse nécessite de déterminer l'identité des binaires x86 du MSI avec ceux de Win32/. Le package Samsung exact et l'identité physique des deux convertisseurs restent inconnus. Ne pas ouvrir les ttyUSB, modifier DTR/RTS/GPIO ou envoyer de commande sur la base de cette seule analyse. Tenir compte de la préservation NVRAM dans tout futur protocole.

## Handoff HD-07E/F

Récupérer les références GPS et PN544 dans un répertoire isolé, sans exécuter les binaires. Calculer SHA-256 et comparer les versions aux pilotes déjà étudiés. Pour PN544, vérifier GUID/age CodeView RSDS de chaque couple DLL/PDB avant d'utiliser les symboles ; si non concordants, traiter les résultats comme références de version voisine. Examiner transport, sélection du port, états et temporisations, DTR/RTS, distinctions SPB/UART, tramage et configuration. Pour GNSS, analyser en priorité la version 19.14.6362.4, rechercher les dépendances CP210x manquantes et documenter les différences ACPI/USB. Ne pas reproduire de séquence active ; ne pas redistribuer de binaires supplémentaires.

La présence de binaires et PDB propriétaires dans un dépôt public mérite une vérification des droits de redistribution par le mainteneur ; aucun changement de ces fichiers décidé. La recherche du BCM47511 Samsung exact reste ouverte. Ne pas répéter V6 ni attribuer les CP2104 sans preuve. La campagne HD-06 reste clôturée ; HD-07 demeure une étude hors ligne. Aucun impact ELAN Native.
