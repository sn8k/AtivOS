# Windows Driver Archive — audit préalable HD-07

Date : 2026-12-11. Complément à [Hardware Discovery Results](hardware-discovery-results.md).

Source : [Documentations/WinDrivers](../Documentations/WinDrivers), branche main. Inventaire récursif Git non tronqué (392 entrées dans le dépôt au moment de la lecture). Aucun package GNSS BCM47511/4752 identifiable par nom de fichier dans cet inventaire. Aucun exécutable ni binaire propriétaire exécuté ou copié pour cette revue ; seuls noms, métadonnées et fichiers texte sélectionnés ont été examinés.

## Packages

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

INF et DrvInfo.ini lus directement : ACPI\\NXP5441, NTx86, DriverVer 09/14/2012,1.3.4.4. Notre DSDT expose NXP5440. Ne pas traiter ce package comme pilote exact de la machine. L'INF contient `SupportedUartHwIds` incluant `USB\\VID_10C4&PID_EA60&REV_0100`, un convertisseur FTDI et une chaîne SSID/SSVID. Cela corrobore l'existence d'un transport UART dans cette famille malgré le libellé SPB. Il ne prouve pas le raccordement des deux CP2104 de notre tablette. L'INF définit aussi des paramètres de polarité, radio, idle, téléchargement firmware et configuration EEPROM ; ne pas appliquer ces valeurs à notre matériel.

Artefacts intéressants (tailles en octets, SHA blob Git, pas SHA-256 du fichier) :

| Fichier | Taille | Blob |
|---|---:|---|
| NxpNfpProvider.dll | 453960 | 2d325a28410956a4257fb5089793e559bee70a11 |
| NxpNfpProvider.pdb | 5655552 | 4695755213e583519db894b5936cbb8d519c6c07 |
| NxpNfcRM.dll | 311624 | 488250d89a036f641855a58914eb583528002a74 |
| NxpNfcRM.pdb | 4451328 | 835390b40e87ef812cf5ad969240f30fddab3bdc |

Les PDB peuvent contenir des symboles, types, chemins et structures utiles à la compréhension du transport. Leur contenu et leur correspondance avec les DLL n'ont pas encore été vérifiés. Les DLL de firmware libpn544_C2fw et C3fw existent aussi ; analyse statique uniquement, aucun chargement ni flash.

## Handoff HD-07E

Récupérer le package PN544 dans un répertoire de référence isolé, sans exécuter les binaires. Calculer SHA-256 et comparer à la DLL NXP5440 déjà étudiée. Vérifier GUID/age CodeView RSDS de chaque couple DLL/PDB avant d'utiliser les symboles ; si non concordants, traiter les résultats comme références de version voisine. Examiner les symboles de transport, sélection du port, états et temporisations, DTR/RTS, distinctions SPB/UART, tramage et configuration. Ne pas reproduire de séquence active ; ne pas redistribuer de binaires supplémentaires. La présence de binaires et PDB propriétaires dans un dépôt public mérite une vérification des droits de redistribution par le mainteneur ; aucun changement de ces fichiers décidé.

La recherche du BCM47511 Samsung exact reste ouverte. Ne pas répéter V6 ni attribuer les CP2104 sans preuve. La campagne HD-06 reste clôturée ; HD-07 demeure une étude hors ligne. Aucun impact ELAN Native.
