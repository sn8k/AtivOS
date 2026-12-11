# Hardware Discovery — consolidation HD-04 à HD-06

**Date : 2026-12-11.** Samsung XE700T1C-A01FR, DMI 700T1C, UEFI P06AAT.038.130219.dg, Debian 13, Linux 6.12.121+deb13-amd64.

Complément à [Hardware Discovery 01–03](hardware-discovery.md). Les précisions et corrections de ce document prévalent sur les hypothèses initiales. Campagne HD-06 clôturée techniquement après contre-vérification des données brutes V5/V6 ; finalisation du rapport local encore attendue. Aucun nouveau projet ni pilote approuvé par ce document.

## Provenance et limites

- HD-04-rapport.md : analyse statique AML/HID et sources Linux, puis revue croisée.
- HD-05 et HD-06 : rapports et utilitaires locaux ; analyse statique des pilotes Windows NXP/Broadcom rapportée par l'agent local, sans exécution des binaires.
- HD-06bis-rapport.md : les deux exemplaires transmis le 11/12 sont identiques (SHA-256 4e695c41c9044baa858ac4f1ddae818c33cbd8ed9a8c46efd0f3e23cd3464921), s'arrêtent à V2/V3 et contiennent encore l'ancienne procédure et empreinte du script shell. L'archive HD-06 actualisée contient cependant toutes les captures V2–V6, le script révisé, les résultats des tests et les sorties ACPICA. V5/V6 ont donc été contre-vérifiées indépendamment ; le rapport local doit être finalisé en HD-07B.
- Sources locales dans ~/ativ-lab/other-hard/hd06/results/. Conserver les données brutes sur la tablette ; anonymiser toute publication.
- Aucun binaire Windows, firmware brut, journal de trafic USB ou identifiant unique publié.
- Les validations de code hors ligne ne remplacent pas une validation matérielle. Les limites et les expériences négatives font partie des résultats.

## 1. Campagne de validation

| ID | Expérience | Résultat |
|---|---|---|
| V1 | ACPICA (iasl) | Concordance de l'inventaire des objets et champs des quatre tables avec amldis.py ; externes non résolus à conserver comme réserve |
| V2 | Custom Sensor Feature 01 | Succès : 56 octets, 0,3 ms, enable_sensor=0 avant/après, aucune erreur noyau |
| V3 | Dock PS/2 + USB | 3 cycles complets, 6 transitions reconnues |
| V4 | USBMon temporaire | Absent au départ selon sortie terminal ; chargé manuellement, déchargé en fin de campagne selon confirmation explicite du mainteneur |
| V5 | Capture STM 300 s | Données brutes vérifiées indépendamment, aucune perte signalée, seul l'accéléromètre observé |
| V6 | Métadonnées GPIO CP2104 | Données brutes vérifiées, deux configurations exposées identiques, non discriminant |

Outils HD-04 : amldis.py, hiddesc.py. Outils HD-06 : hd06b_custom_sensor_probe.py, hd06c_dock_capture.py, hd06d_usbmon_capture.py, hd06d_usbmon_ctl.sh, hd06f_cp2104_gpio_probe.py. Les suites hors ligne USBMon (13/13) et GPIO (6/6) ont été revues avant les expériences. Le passage d'un pointeur entier à fcntl.ioctl a été remplacé par libc.ioctl typé ; aucune lecture IIO déclenchant GET_REPORT n'est conservée ; corrélation URB soumission/complétion, contrôle d'identité du hub et arrêt sur renumérotation.

Le script shell initial sourçait un fichier d'état utilisateur en root : ne pas utiliser cette version. Révision 2 inspectée : état dans /run/ativ-hd06/ (0700, fichier 0600, root), contrôles de type/propriétaire/mode et refus des liens symboliques, parseur sans évaluation shell, déchargement sans force et seulement si chargé par l'outil et refcnt=0. Syntaxe bash -n et 10 cas de parseur reproduits indépendamment (2 valides acceptés, 8 invalides rejetés). Injection via sourçage corrigée. Branches privilégiées non testées ; pas de verrou interprocessus couvrant load/unload, état écrit après modprobe donc interruption possible entre les deux. Ne pas considérer le script comme validé pour production ; procédure manuelle utilisée pour V4. Si réutilisation, ajouter sérialisation et gestion de l'interruption, vérifier le code exécuté en root.

### Empreintes des artefacts examinés

| Fichier | SHA-256 |
|---|---|
| tools/hd06d_usbmon_capture.py | 03475b44aba7193358abab4944d32a6436db54d63a623f64bdf9b2e5d6edaf61 |
| tools/hd06d_usbmon_ctl.sh (rev. 2) | dcb81e2a9f4f810eda783a1d9187b08ccbdf6b3b85759cd0b750870e190ede33 |
| tools/hd06f_cp2104_gpio_probe.py | 17713fda384e76b0a1d3f16254d4bfa049539d862e5f5b26c8bc1c3d14c542f0 |
| results/hd06d-usbmon-20261211T221048.jsonl | 8256ce5c1b28563493583e9b3e07ae5ba7557c5f14e10c158951df41a7652cef |
| results/hd06f-cp2104-gpio-20261211T220905.json | 5356780f2dbd24cf7b07197289a196900ccf991fa2052ff0de63c35b3e3eb1b2 |

## 2. Compass — STM Sensor Hub

### Structure et historique

0483:91d1, USB 3-1, un endpoint interrupt IN 0x81, aucun endpoint OUT. Le rapport propriétaire Output 0E et les Feature empruntent les transferts de contrôle. Les rapports 01–06 ont 30 octets Input / 55 Feature hors ID ; rapport 0E 16 octets dans chaque sens hors ID. Les cinq capteurs IIO du hub sont distincts de l'ALS ACPI (six périphériques IIO au total). Rapport 02 : axes et Motion State (0x200451) ; rapport 04 : axes, nord compensé, Custom Values 5–7 ; rapport 01 : Custom Value 2. Les champs constructeur et modèle du Feature sont 4 et 12 mots UTF-16LE. Les chaînes USB du hub ne fournissent pas de métadonnées utiles.

Le noyau a historiquement corrigé les sélecteurs de ce hub, précisément identifié par 0483:91d1, dans le commit [467669c5740a](https://github.com/torvalds/linux/commit/467669c5740a). Le commit [b0f847e16c1e](https://github.com/torvalds/linux/commit/b0f847e16c1e) généralise le minimum logique 1 dans les attributs IIO pour compatibilité firmware. Les descripteurs déclarant 0 ne prouvent donc pas un défaut off-by-one du noyau. Aucun changement global recommandé.

### V2 (résultat brut vérifié)

Feature 01 : fabricant STM, modèle V0020 (possiblement révision firmware, non démontré), Connection=1, Reporting=1, Power=6, Sensor State=2. En base 1 : intégré, aucun événement, D4 off, Ready. Power=6 hors plage 0..5 du descripteur : forte corroboration de la base 1 pour les valeurs retournées. Min interval=16 ms, intervalle configuré=1000 ms, max/min/sensibilité bruts=1/65535/1000 ; leur sémantique n'est pas établie. Le capteur reste désactivé.

### V5 (contre-analyse indépendante du JSONL)

- Durée 300,057 s ; 3472 enregistrements URB (1736 soumissions + 1736 complétions), 322 événements d'autres périphériques écartés. 6 GET Feature valides (56 octets), 486 GET Input valides (31 octets), 8 SET Feature avec statut 0, 1234 complétions interrupt IN valides (31 octets), 2 complétions interrupt IN annulées (statut -2, sans donnée, au moment des deux désactivations). Aucune transaction orpheline, pending ou évincée ; aucune perte usbmon signalée. Vérification des longueurs et Report ID à partir des octets setup/data, corrélation par urb_id indépendante du décodeur local.
- Deux activations du seul accéléromètre : Linux lit puis écrit Power=2 et Reporting=2 ; relecture de vérification. Désactivation : 6/2 puis 6/1. Firmware accepte 6 et répète les sélecteurs. Premiers rapports environ 64 et 97 ms après les deux SET de reporting=2 (horodatage URB ts_real).
- Intervalle de reporting Feature=100 ms ; médiane des intervalles entre rapports interrupt (en excluant les coupures >1 s) = 99,986 ms, mais cadence non uniforme : 300 intervalles <10 ms sur 1232. Ne pas confondre intervalle configuré, rythme des interruptions et fréquence d'échantillonnage interne du MEMS.
- 1234 interruptions : Sensor State=2, Sensor Event=4 (Ready/Data Updated en base 1) ; 486 GET Input : 2/5 (Ready/Poll Response en base 1). 477 des 486 réponses GET Input ont un rapport interrupt voisin à moins de 5 ms, avec exactement les mêmes octets XYZ (recherche parmi les voisins temporels). Forte association entre polling synchrone et rapports interrupt supplémentaires ; causalité et identité du client non établies. Ne pas assimiler chaque interruption à un échantillon indépendant.
- L'hôte interrompt la lecture avant D4 : on ne peut pas mesurer l'effet réel de D4 à partir de cette capture. Écho des sélecteurs ≠ preuve de leur interprétation interne. Base 1 fortement corroborée pour les états retournés des rapports observés, pas pour l'ensemble des usages.
- Motion State = 0 dans 1233/1234 rapports malgré rotations : non exploitable dans les conditions testées ; déprioriser sans conclure que le champ est définitivement inutilisable.
- Rafales de lectures synchrones X/Y/Z environ toutes les 700 ms selon analyse locale ; client possiblement iio-sensor-proxy, identification non établie.
- Magnétomètre, gyroscope, inclinomètre, quaternion et custom non observés ; aucune conclusion de fonctionnalité ni de défaut à partir de V5.

### Nouvelle identification du composant MEMS (revue finale)

Les six réponses Feature 02 contiennent, aux offsets 16–23 et 24–47 (ID inclus), les chaînes UTF-16LE **STM / LSM303DLHC**, absentes du résumé local. La [fiche produit STMicroelectronics](https://www.st.com/en/mems-and-sensors/lsm303dlhc.html) identifie un composant combinant accéléromètre 3 axes et magnétomètre 3 axes, avec générateurs d'interruptions de mouvement/chute libre. Le firmware annonce donc cette référence pour l'accéléromètre ; présence du magnétomètre dans le même boîtier fortement plausible, à confirmer via Feature 04 ou documentation physique. Le modèle du gyroscope et du custom restent inconnus. La capacité de détection de mouvement du composant ne garantit pas son exposition fonctionnelle par le firmware USB. Pas d'accès direct au bus interne du Sensor Hub, pas de registre écrit.

### Pistes

Le chemin hid-sensor-custom utilise le minimum logique du descripteur, contrairement aux attributs IIO qui forcent 1 (constat du code rapporté). Activation du custom potentiellement incorrecte sur ce hub ; effet non testé. Ne pas modifier le pilote IIO standard ni activer le custom à l'aveugle. Préparer une validation isolée avec état initial, séquence observée et restauration avant toute expérience. Étudier une lecture Feature ciblée des autres capteurs pour identifier leurs composants sans les activer (préparer uniquement). Le rôle du Custom Value 2, les champs 5–7 et le protocole 0E restent inconnus. Aucun Output propriétaire autorisé.

## 3. Morphosis — dock et mode tablette

V3 : 3 retraits, 3 insertions, aucune répétition ou break observés. e057 (atkbd d7) = retrait ; e056 (d6) = insertion. L'absence de break est observée sur ces cycles, pas prouvée pour toute situation. Si mapping de touches utilisé, prévoir force-release (préfixe ! hwdb) ; aucun mapping installé.

L'insertion PS/2 précède le début d'énumération du hub d'environ 116–139 ms et le début d'énumération du clavier d'environ 0,5 s selon la timeline de l'agent. La présence sysfs observée du clavier survient environ 634–659 ms après e056. Ce sont deux jalons différents ; ne pas mélanger horloges kmsg/evdev sans calibration. Au retrait, ordre variable (environ -78 à +70 ms dans la timeline). Le polling sysfs est plus tardif que les notifications du noyau.

Architecture candidate : présence du hub physique 0424:2514@1-1.3 comme état de référence, transitions PS/2 comme indication rapide, resynchronisation au démarrage/reprise et en cas d'événement manqué, exposition SW_TABLET_MODE (1=tablette). Ne pas confondre avec le hub interne 3-3. La présence du clavier ELAN est un second indice, pas la seule source : dissocier dock physique et panne de périphérique USB. Tester dock présent/absent au boot, S3, cycles rapides, désaccord des signaux, perte du seul clavier, et comportement réel de KDE. Architecture à décider ; comparer d'abord la simple solution udev/libinput/uinput et l'intégration noyau. Ne pas créer un pilote inutile.

ELAN est déjà fonctionnel via implémentation expérimentale Python/USB/uinput (voir [ELAN](elan-0740.md), [Efficiency](efficiency.md)). HID-27 Native est un chantier distinct. L'erreur usbfs -71 pendant le troisième retrait est compatible avec une transaction interrompue ; signature 0xC1/bRequest 7 identique à ack(0x07) du superviseur ELAN local, d'après la vérification de l'agent. PID absent : attribution très probable, non certaine. Ce n'est pas une nouvelle panne démontrée ni une raison d'arrêter/modifier les composants ELAN. Morphosis doit coexister avec leurs cycles de vie.

GPE17/SCI +515 sur 38,1 s ; activité concentrée sur environ 27 s de manipulations et après (environ 19/s ; au repos antérieur environ 19/min). Cause inconnue, pas de diagnostic d'interruption excessive sans mesure reproductible. Éventuelle observation passive au repos, pas d'accès EC.

## 4. Proximity et Horizon — NFC/GNSS

### Transport NFC fortement corroboré

SSKU est dans SNVS à l'offset 0x76, testé avec LAnd(SSKU, One) : ET logique, valeur non nulle, **pas** test du bit 0. Le nœud NFC_ NXP5440 ne contient aucune ressource _CRS ; pas de client I2C ni de client NFC MEI observé. Activer NFC_SHDLC/PN544 I2C ne suffit pas.

Analyse statique rapportée de NxpNfpProvider.dll (pilote Microsoft Update 2012, ACPI NXP5440) : CP210x 10c4:ea60, API série Win32, PN544, transport 115200 8N1 sans contrôle de flux demandé ; commande RTS/DTR à l'initialisation, tramage CRC/longueur/RSET/UA cohérent avec SHDLC Linux. Le pilote étudié sélectionne le premier CP210x de la classe Ports ; pas de preuve que son mécanisme sélectionne correctement les deux convertisseurs du modèle cible. Aucune dépendance GPIO Silicon Labs identifiée. Aucun échange avec le PN544 sur la tablette à ce stade. Ne pas transposer les séquences de reset avant identification physique.

Serdev classique ne lie pas directement les ttyUSB selon l'analyse des sources 6.12 ; nci_uart ne correspond pas au protocole HCI du PN544. Architecture à étudier après identification : discipline de ligne, espace utilisateur, autre transport adapté. HCI/SHDLC amont à réutiliser si possible. Pas de nouveau pilote engagé.

### V6 (résultat brut vérifié)

Les deux CP2104 10c4:ea60, chemins 2-1.6 (EHCI, côté WWAN) et 3-3.1 (xHCI, hub interne côté Wacom), ont des métadonnées GPIO identiques : offsets 0,1,3 INPUT (flags 4), offset 2 OUTPUT (flags 8), tous sans nom ni consommateur, aucun attribut supplémentaire. Selon cp210x, INPUT correspond à l'émulation open-drain avec latch de reset=1 ; OUTPUT ne distingue pas push-pull et latch de reset=0. Ce n'est pas une lecture électrique ni une comparaison complète des OTP. GPIO 1 et 3 disponibles sur les deux. Lecture de métadonnées par GPIO_GET_CHIPINFO et GPIO_V2_GET_LINEINFO, pas de demande de ligne, lecture électrique ou ouverture UART. Le pilote Broadcom 4752 de 2014 étudié commande GPIO1 POWERON et GPIO3 ; les deux convertisseurs sont compatibles avec ce schéma. Ce pilote n'est pas celui du BCM47511 présumé de l'ATIV. V6 ne discrimine rien. Ne pas attribuer l'un des chemins au NFC ou GNSS sur cette seule base.

Prochaine piste hors ligne : retrouver le package Samsung exact BCM47511 et les INF/configurations de la tablette ; chercher liens entre ports physiques, instance IDs, sélection de périphérique et éventuelles configurations d'usine. Inventaire Windows existant hors ligne si disponible, schémas/photos du PCB ou documentation constructeur. Pas de réinstallation Windows ni manipulation matérielle décidée. Aucun scan I2C, écriture GPIO, ouverture UART ou impulsion DTR/RTS sans revue et accord distinct.

## 5. Platform — interface Samsung WMI

HD-04 confirme : AMW0, bloc de données GUID ...0000 et méthodes ...0001. Aucun GUID d'événement ni _WED dans la DSDT : ne pas supposer de notifications WMI. WQ00 retourne 0x10. WM00 ignore Arg0/Arg1, utilise un tampon de 21 octets (MFUN/SFUN u16, COMF u8, PAR0–PARF). COMF d'entrée non recopié en SAWB : initialiser le tampon ne garantit pas la fraîcheur de COMF en sortie. SAWS déclenche un SMI réel ; une supposée commande Get n'est pas une lecture passive.

Correspondance structurelle forte avec SABI SwSmi et samsung-galaxybook : main function candidate 0x5843, fonctions candidates BLE, performance, USB charging, luminosité, radios, couvercle. Compatibilité des sélecteurs sur cette génération non validée. Pas d'appel WMI/SMI expérimental, accès mémoire/EC ou contournement de la protection EFI samsung-laptop. Recherche hors ligne de Samsung Settings original en priorité si chantier poursuivi.

## 6. Thermique et ALS

Les deux objets FAN0/FAN1 ne modifient directement que des champs GNVS ; le SMM peut les consommer. Ne pas conclure qu'ils sont sans effet physique. TZ00/TZ01 lisent le même registre EC CTMP. Les seuils actifs valides de TZ00 correspondent à FAN0/FAN1 ; _AC2..4 sans _AL correspondant expliquent probablement _AL2 evaluation failure. Aucun effet thermique démontré ; pas de forçage de cur_state ni modification des protections. ALS ACPI0008 distinct du hub STM, déjà exposé comme acpi-als ; candidat à une fonction de luminosité adaptative.

## 7. Suite proposée, non engagée

| Projet candidat | État | Jalon suivant |
|---|---|---|
| Morphosis | Transitions validées, état stable non validé | Note d'architecture et matrice de tests, sans installation |
| Compass | Base 1 corroborée, custom inconnu, LSM303DLHC annoncé | Analyse ciblée des différences IIO/custom, identification des autres capteurs et plan de mesure contrôlée |
| Proximity / Horizon | Transport NFC fortement corroboré, attribution non résolue | Pilotes Samsung exacts / provenance physique |
| Platform | Protocole candidat solide, commandes non validées | Analyse hors ligne du logiciel constructeur |
| Adaptive Light | Capteur ALS disponible | Évaluation intégration KDE et politique utilisateur |
| Vision / Ink / Acoustic / Connectivity | Tests fonctionnels à compléter | Mesures ciblées seulement si besoin |

Prioriser ELAN Native ; aucun changement du superviseur expérimental, du pilote existant ou du Control Center. Les missions Discovery sont indépendantes. Le document ne constitue pas une autorisation d'installer un paquet, d'exécuter un script privilégié, ni de modifier le matériel.

Handoff : fournir à l'agent local les documents publics [ELAN](https://github.com/sn8k/AtivOS/blob/main/docs/elan-0740.md), [Efficiency](https://github.com/sn8k/AtivOS/blob/main/docs/efficiency.md), [hardware](https://github.com/sn8k/AtivOS/blob/main/docs/hardware.md), les deux notes Discovery et les références HID-27 à jour si disponibles. Le dépôt n'est pas présent localement selon l'agent : ne pas supposer que ~/ativos est un clone Git. Conserver les sources de référence séparément du code de travail.

Règle de collaboration : demander tout rapport, script ou résultat brut manquant nécessaire à la validation ; ne pas assimiler un résumé à une contre-vérification. Mettre à jour et vérifier la documentation AtivOS à chaque jalon significatif. HD-07 peut commencer en analyse uniquement, avec consolidation du rapport local et prise en compte des nouvelles observations V5.
