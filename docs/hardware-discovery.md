# Hardware Discovery — audit complémentaire
     
**11 décembre 2026 — Discovery 01, 02, 02 bis et 03.** Recherche exploratoire, hors feuille de route active. Plateforme de référence XE700T1C-A01FR, BIOS P06AAT.038.130219.dg, Debian 13 amd64, Linux 6.12.121+deb13-amd64. Voir [inventaire matériel](hardware.md), [CPU/Mesa](cpu-mesa.md) et [ELAN](elan-0740.md). Aucun changement de configuration ni nouveau pilote validé par cet audit. Les déconnexions/reconnexions volontaires du dock pendant les essais HID du 11/12 ne sont pas des incidents spontanés.

## Sources et reproductibilité

Collectes locales : inventaire PCI/USB/ACPI/input (Discovery 01), journal noyau du boot du 11/12 (02), ativ-discovery-02bis.txt (configuration et associations sysfs), ativ-discovery-03.tar.gz (tables ACPI et descripteur HID). Archives brutes conservées localement, non publiées : elles peuvent contenir des identifiants matériels et des informations privées. Aucun pilote Windows propriétaire redistribué.

Contrôle de l'archive : quatre tables ACPI, longueur d'en-tête égale à la longueur réelle, somme des octets modulo 256 nulle. Empreintes SHA-256 :

| Fichier | Taille (octets) | SHA-256 |
| --- | ---: | --- |
| DSDT.aml (SECCSD / LH43STAR) | 36703 | `d2d60b0bab601cf8a858de370a899539e07941d7b424bd858e2b5053f06dcad1` |
| SSDT1.aml (SataTabl) | 789 | `e0690fd8c09a1e5aa0cd9f566f9ec7088f4fab722edac868bc518e86e2f11a2f` |
| SSDT2.aml (Cpu0Ist) | 2234 | `90a1916831cc5b36221a4922bcc9cc7085c8bc5d6b81c1ce81c7871158991572` |
| SSDT3.aml (CpuPm) | 2686 | `b94403d17eb7b07d34e4fced99c58b69efff96fa8ac0c652eabcc3f23293bfb6` |
| stm-sensor-hub.bin | 2498 | `5dd8e6d682f15906748006725fb3a14ddb7cb9b7e14934203d17defd3eecd064` |

custom-sensor.txt (67 octets) ne contient que enable_sensor:0. L'analyse AML est un décodage ciblé des instructions binaires, pas un désassemblage ACPICA complet (iasl indisponible dans l'environnement d'analyse). Les structures ci-dessous doivent être recoupées localement avec iasl. Les tailles des rapports HID ont été recalculées à partir des items Report Size/Count/ID du descripteur.

## 1. NFC — NXP5440

**Observé :** ACPI NXP5440:00, chemin \_SB_.NFC_, status=15 (présent/activé/visible/fonctionnel selon le firmware). physical_node sur bus platform, aucun driver associé. Aucun client NFC I2C ni contrôleur NFC enregistré au relevé. Le statut ACPI n'établit pas à lui seul la présence physique.

Le bloc AML Device NFC_ (offset 0x19AA, DSDT) ne contient que _HID="NXP5440" et _STA : Return(0x0F) si LAnd(SSKU, One), sinon Return(Zero). Aucun _CRS, adresse I2C, IRQ ni ressource série dans ce bloc. SSKU non nul rend donc la déclaration visible ; son origine et sa signification restent à tracer.

Config noyau : NFC, NFC_HCI, NFC_PN544 et NFC_PN544_MEI en modules ; NFC_SHDLC désactivé ; pn544_i2c absent (modinfo). Le pilote PN544 I2C amont reconnaît NXP5440 mais dépend notamment de NFC_SHDLC. Activer cette option ne résoudrait pas à lui seul l'absence de description du transport.

**Hypothèse :** interface d'énumération pour un pilote Windows Samsung/NXP, éventuellement associée à un transport distinct. Un des CP2104 pourrait être lié au NFC, mais aucun lien physique ou protocolaire n'est établi. Rechercher les INF et services Windows d'origine, comparer identifiants et mécanisme de découverte. Ne pas forcer un bind I2C, scanner les bus, écrire les méthodes ACPI ni envoyer de commandes série à l'aveugle.

Références : [Kconfig PN544](https://github.com/torvalds/linux/blob/v6.12/drivers/nfc/pn544/Kconfig), [pilote I2C](https://github.com/torvalds/linux/blob/v6.12/drivers/nfc/pn544/i2c.c).

## 2. Interfaces série et GNSS

Deux CP2104 (USB 10c4:ea60, bcdDevice 1.00), numéros de série consécutifs (non publiés) ; tous deux associés à cp210x. Le pilote de transport est opérationnel, le circuit derrière chaque UART reste inconnu.

| Chemin physique | tty au boot observé | tty après S3 observé |
| --- | --- | --- |
| 2-1.6 (EHCI 00:1d.0) | ttyUSB0 | ttyUSB1 |
| 3-3.1 (xHCI 00:14.0, hub 3-3) | ttyUSB1 | ttyUSB0 |
| 2-1.5 (Huawei MU733 12d1:1570) | ttyUSB2–4 | ttyUSB2–4 |

Les deux CP2104 perdent puis retrouvent leur association au pilote à chacune des trois reprises observées ; le modem se réénumère quelques secondes après. Utiliser /dev/serial/by-path/ plutôt que les numéros ttyUSB. Le GPS Broadcom BCM47511 via CP21x est une piste issue d'inventaires Windows d'autres 700T1C et de témoignages historiques, pas une identification certaine sur cette machine. L'absence de /sys/class/gnss ne suffit pas à exclure un récepteur série. Deux ports consécutifs ne prouvent pas deux fonctions distinctes ni un même circuit. Aucune commande UART, lecture active ou activation GNSS effectuée.

## 3. Sensor Hub STMicroelectronics 0483:91d1

USB 3-1, firmware bcdDevice 0.20, hid-sensor-hub. Cinq périphériques IIO standard avec pilote associé : accel_3d (200073), gyro_3d (200076), magn_3d (200083), incli_3d (200086), dev_rotation (20008A). La rotation KDE a déjà été validée. acpi-als est indépendant du hub. Un angle de boussole de ~370° a été relevé auparavant : précision, normalisation et axes à vérifier, pas une preuve de défaut matériel.

Autres enfants platform :
- 200001 : collection de capteurs, sans pilote dédié ; pas nécessairement anormal.
- 2000E1 : Custom Sensor, associé à hid_sensor_custom, enable_sensor=0.
- FF000001 : collection vendor-defined, aucun pilote spécialisé associé.

Descripteur HID : 2498 octets, sept Report ID. Tailles **hors Report ID**, padding inclus :

| ID | Fonction | Input | Feature | Output |
| --- | --- | ---: | ---: | ---: |
| 01 | Custom Sensor | 30 | 55 | — |
| 02 | Accéléromètre | 30 | 55 | — |
| 03 | Gyroscope | 30 | 55 | — |
| 04 | Magnétomètre | 30 | 55 | — |
| 05 | Inclinomètre | 30 | 55 | — |
| 06 | Rotation | 30 | 55 | — |
| 0E | Interface propriétaire | 16 | — | 16 |

Report 01 Input (31 octets avec ID) : ID (1), état (1), événement (1), Custom Value 2 / usage 0x200545 (4), padding (24). Valeur physique et unité non établies. Feature : fabricant (200305), modèle (200306), intervalle minimal (200304), intervalle de reporting (20030E), état de reporting (200316), état énergétique (200319), seuils/sensibilité associés au custom value (à confirmer). Les chaînes fabricant/modèle n'ont pas été collectées. Le premier script de collecte des métadonnées n'a pas trouvé les noms exacts des attributs sysfs.

Report 0E : collection 0xFF000001, Input 0xFF000002, Output 0xFF000003, 16 octets dans chaque sens (17 avec ID). Interface bidirectionnelle confirmée par descripteur, mais aucun échange ni commande décodée. Diagnostic, calibration ou configuration sont des hypothèses seulement. Ne pas envoyer de rapports Output ou Feature inconnus. Priorité à l'inventaire des attributs et au décodage statique ; les lectures Feature et l'activation d'un capteur constituent des étapes distinctes, à autoriser.

Référence : [hid-sensor-custom.c](https://github.com/torvalds/linux/blob/v6.12/drivers/hid/hid-sensor-custom.c).

## 4. WMI Samsung

Deux périphériques WMI sans pilote associé :
- C16C47BA-50E3-444A-AF3A-B1C348380000 (bloc de données)
- C16C47BA-50E3-444A-AF3A-B1C348380001 (bloc de méthodes)

DSDT : \_SB.PCI0.AMW0, _WDG à l'offset 35978, objet "00" pour les deux entrées, une instance chacune, flags 0x01 et 0x02. WQ00 retourne 0x10. WM00 (3 arguments) utilise un tampon de commande ; MFUN/SFUN (16 bits chacun), COMF (8 bits), PAR0–PARF (16 octets), région mémoire SAWB. SAWS emploie le mutex MSEC et déclenche un mécanisme firmware. Le détail des copies entrée/sortie, le catalogue des commandes et leur effet ne sont pas encore validés. Des interfaces de même GUID ont été observées sur d'autres Samsung ; aucune compatibilité fonctionnelle garantie.

Pistes à rechercher : charge limitée, profils constructeur, événements, ventilation. Ne pas affirmer que ces fonctions sont présentes via WMI. Ne pas appeler WM00, SAWS, méthodes SMI ou sonder les sélecteurs MFUN/SFUN. Aucun accès EC direct, aucune écriture de registre ni modification UEFI. Ne pas contourner la protection EFI de samsung-laptop (risque firmware historique). Le BIOS documente une option Battery Life Cycle Extension sur la famille XE700T1C ; vérifier disponibilité dans notre configuration.

## 5. Thermique / ventilation

Deux périphériques ACPI FAN0 et FAN1 (PNP0C0B), cooling_device4/5, max_state=1, cur_state=0 au relevé ; indices variables. Pas de RPM dans hwmon. Deux objets ACPI ne prouvent pas deux ventilateurs physiques.

Décodage AML : PowerResource FN00/FN01, _STA retourne VFN0/VFN1, _ON et _OFF modifient ces champs de GNVS à 1 ou 0. Aucun accès direct au moteur/EC dans ces méthodes ; le firmware peut lire ces champs. Fonction physique et indépendance des deux niveaux non démontrées.

TZ00 : _AC0 et _AC1 calculés depuis ACTT/ACT1, _AL0 = FAN0, _AL1 = FAN1 ; _AC2/_AC3/_AC4 retournent 2732 (dixièmes de kelvin), aucune méthode/objet _AL2/_AL3/_AL4 identifié dans le DSDT. Cela explique probablement le log "_AL2 evaluation failure" : vestige d'une description générique, pas preuve d'un ventilateur perdu.

Seuils exposés au relevé : actif 55/71 °C, passif 102 °C, critique 104 °C ; TZ00/TZ01 à 54 °C, package CPU à 56 °C. Les seuils x86_pkg_temp à -274000 m°C sont des valeurs invalides/non configurées, non des mesures. Cartographier cdev*_trip_point et vérifier ventilation réelle sans forcer cur_state ni modifier les protections. Priorité réduite faute de symptôme physique. Chantier distinct du correctif Turbo/QoS existant.

## 6. Dock et boutons physiques

MSF0001:00 a pour chemin \_SB_.PCI0.LPCB.PS2K, modalias MSF0001:PNP0303 et nœud physique PNP clavier PS/2 ; pas une interface constructeur indépendante.

Journal du 11/12 : atkbd reçoit e057 à 13:20:01 en même temps que retrait USB du dock ; e056 à 13:20:05 en même temps que réinsertion. Linux les signale comme inconnus. Le mainteneur confirme que les déconnexions/reconnexions proviennent des essais HID volontaires, pas de pannes spontanées. Hypothèse de notification matérielle d'insertion/retrait indépendante du protocole ELAN ; vérifier la reproductibilité, les codes de relâchement, les événements après boot/S3, l'absence de doublons et les mécanismes input appropriés (SW_TABLET_MODE notamment). Pas de setkeycodes ni de mapping installé dans cet audit.

Lid Switch, Power Button, Video Bus, événements jack audio et plusieurs collections ELAN sont exposés. Inventorier boutons physiques indépendants et ne pas dupliquer les missions HID-27 en cours.

## 7. Wi-Fi et autres constats

Intel AC 7260 : firmware 17.bfb58538.0 (7260-17.ucode), trois déconnexions GROUP_KEY_HANDSHAKE_TIMEOUT (reason 16) à 13:24:18, 13:27:24, 13:55:34 ; reconnexion en 3–5 s. Causes possibles : AP, renouvellement WPA, économie d'énergie, interopérabilité ; aucune cause établie. Les déconnexions volontaires liées à la veille (reason 3) ne sont pas comptées. iw power_save=on, iwlwifi.power_save=N, bt_coex_active=Y, iwlmvm.power_scheme=2. Paramètres distincts, pas une contradiction nécessaire. Futur test A/B sur alimentation et AP identiques, puis autre AP, avec journal NetworkManager/wpa_supplicant ; pas de changement permanent ni d'affaiblissement de la sécurité Wi-Fi.

- SATA : liaison 6 Gbit/s au boot et après S3, NCQ profondeur 32, caches lecture/écriture actifs, discard annoncé. UDMA/133 n'est pas le débit réel SATA. Vérifier fstrim et performances sans benchmark destructif.
- Intel MEI : messages ponctuels "less data available than length" lors de deux reprises, impact non démontré. Surveiller, ne pas désactiver.
- RAPL : domaines package, core et uncore/PP1 GPU sur Ivy Bridge ; utiles aux benchmarks Mesa/CPU mais ne mesurent pas la consommation totale de la tablette.
- Bluetooth : firmware Intel chargé, patch 0x57 activé au boot et en reprise ; appairage réel reste à valider.
- Audio ALC269VC : autoconfiguration speaker 0x14, casque 0x15, micro interne 0x12, micro externe 0x18 ; événements jack disponibles. speaker_outs=0 ne signifie pas absence de haut-parleur (line_outs type speaker). Audit fonctionnel puis comparaison des pin configs si anomalie.
- TPM 1.2 reconnu ; microcode CPU 0x17 → 0x21 au boot. Pas de modification proposée.
- Deux webcams UVC détectées : 2232:1034 et 2232:1036 ; modes connus, contrôles et performances à vérifier. Pas de nouveau pilote justifié à ce stade.
- Lecteur microSD absent de l'inventaire sans carte ; vérifier avec insertion, sans écrire sur la carte.
- Atmel 03eb:8411 et Wacom 056a:00ec : pilotes natifs actifs. Audit capacité/latence/pression/survol et calibration au-delà des tests déjà planifiés si besoin.
- ALS ACPI : mesures déjà disponibles, luminosité adaptative non validée ; étudier intégration Plasma ou service utilisateur avec hystérésis, override manuel, limites et restauration. Pas de chasse aux milliwatts réouverte.

## 8. Priorités proposées — pas de nouveaux projets approuvés

| Piste | Nature | Prochain jalon |
| --- | --- | --- |
| Sensor Hub custom/vendor | Rétro-ingénierie | Métadonnées exactes, descripteur, sources noyau et documentation Windows |
| NFC/GNSS/CP2104 | Identification | INF d'origine, topologie, transport réel, aucune commande inconnue |
| Dock Events | Intégration input | Corrélation reproductible et recherche de quirks amont |
| Adaptive Light | Fonction utilisateur | Vérifier support KDE et politique de luminosité |
| Wi-Fi Stability | Anomalie fonctionnelle | Test contrôlé si gêne confirmée |
| Samsung WMI Platform | Analyse statique sensible | Désassemblage complet, catalogue de commandes documenté |
| Thermal ACPI | Vérification | Cartographie des liaisons et observation passive |
| Ink / Vision / Acoustic / Connectivity | Validation | Tests ciblés, ne développer qu'en présence d'un écart réel |

## 9. Reprise locale (Claude sur SamsungTab) — Discovery 04 proposé

Mission préparatoire, aucune exécution confirmée. Ne pas perturber HID-27 ni les services existants.

1. Vérifier l'archive locale /tmp/ativ-discovery-03.tar.gz et ses empreintes ; travailler dans un répertoire dédié non privilégié. Si iasl est déjà installé, désassembler DSDT et SSDT hors ligne, avec références croisées si nécessaire. Si absent, signaler le blocage et proposer l'installation séparément ; aucune installation sans accord. Fournir extraits ASL complets de NFC_, SSKU (définition et références), AMW0/_WDG/WQ00/WM00/SAWS/SAWB, FAN0/FAN1/FN00/FN01, TZ00/_ACx/_ALx et GNVS/VFNx. Ne pas exécuter l'AML.
2. Inventorier les attributs du périphérique HID-SENSOR-2000e1.* (find -H, maxdepth 2, noms uniquement), les nœuds /dev/hid-sensor*, le hidraw associé au 0483:91d1, les liaisons thermiques cdev et cdev*_trip_point. Lire enable_sensor uniquement. Ne pas lire automatiquement les attributs value (certains déclenchent GET_REPORT), ne pas activer le capteur ni ouvrir les UART.
3. Examiner les sources du noyau local si disponibles : Kconfig PN544, transport ACPI/I2C, hid-sensor-custom, hid-sensor-hub, quirks atkbd/input et WMI. Rechercher les usages exacts et les noms d'attributs générés. Consigner versions, chemins et références.
4. Retour attendu : résultats observés vs hypothèses, extraits anonymisés, erreurs et limites, proposition d'une prochaine expérience isolée avec risque/rollback. Ne pas installer, compiler, charger de module, modifier les dépôts, écrire sysfs, appeler WMI/ACPI, envoyer de rapport HID ou commande série. Ne pas lire les registres EC, /dev/mem ni scanner I2C. Aucun nouveau chantier lancé automatiquement.

Les analyses ultérieures devront distinguer récupération d'une fonctionnalité, simple validation et optimisation mesurée. Ne pas publier les fichiers firmware bruts, journaux privés ou identifiants uniques. Les projets actifs ELAN Native, CPU/ACPI, Mesa et Control Center restent inchangés.
