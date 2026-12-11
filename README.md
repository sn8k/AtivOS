# ATIV OS

Projet expérimental de restauration, d'optimisation et de prise en charge Linux du Samsung ATIV Smart PC Pro XE700T1C, un convertible x86 de génération Ivy Bridge.

L'objectif est de prolonger la durée de vie de cette machine avec des solutions reproductibles, et, lorsque les correctifs sont suffisamment validés, de préparer des contributions aux projets Linux concernés.

**État au 11 décembre 2026 : Fusion déployée et validée sur la machine de référence ; recherche et développement en cours.** Ce dépôt ne contient pas encore une distribution installable ni un pilote noyau ELAN finalisé.

## Plateforme de référence

- Samsung XE700T1C-A01FR, BIOS P06AAT.038.130219.dg.
- Intel Core i5-3317U (2 cœurs, 4 threads), Intel HD Graphics 4000, 4 Go de RAM, SSD mSATA.
- Debian 13 amd64, noyau 6.12.121+deb13-amd64, KDE Plasma 6.3.6 / Wayland.
- Dock clavier / SmartPad ELAN USB 04f3:0740, révision 1.78.

## Avancement

| Chantier | État |
|---|---|
| Batterie et restauration générale | Batterie remplacée, système Linux opérationnel |
| Rétroéclairage, écran tactile, stylet, rotation, ZRAM | Fonctionnalités de base testées |
| Veille S3 | Fonctionnelle lors de plusieurs essais ; récupération SmartPad autonome validée ; autres problèmes du dock à surveiller |
| Turbo CPU / ACPI | Deux mécanismes identifiés ; contournement manuel validé ; patch noyau à compiler et tester |
| SmartPad ELAN | Activation propriétaire découverte et validée ; v0.2 souris virtuelle conservée en secours |
| Pincement / multitouch natif | **Integrity v0.7** : cinq slots EVDEV, gestes KDE à trois et quatre doigts, décodage relatif ×1/×5, protection des ancrages |
| Intégration SmartPad | **Fusion (HID-25/HID-25bis)** : activation au repos, hotplug, réveil S3 et démarrage automatique validés, 18/18 contrôles fonctionnels |
| Efficiency — HID-26 | Prochaine mission : mesures CPU, mémoire, réveils et énergie |
| Native — HID-27 | Portage noyau à étudier après Efficiency |
| Mesa / accélération graphique | Stratégie de comparaison préparée ; builds expérimentaux non validés |
| Environnement de compilation | VM Debian interrompue par un crash de l'invité ; diagnostic nécessaire |
| ATIV Control Center et SmartPad Inspector | Moyen terme, confiés à un agent de développement ; documentation uniquement à ce stade |

## SmartPad — jalons expérimentaux

- **First Contact** : décodeur multitouch v0.3.0 (conservé).
- **Awakening** : activation USB contrôlée, supervision hotplug et S3, service systemd ; interaction initiale requise.
- **Autonomy** : activation et création du pavé virtuel sans interaction, récupération proactive au réveil, déploiement par drop-in systemd. La confirmation native reste effectuée au premier contact naturel.
- **Full Hand** : cinq contacts indépendants validés au niveau EVDEV.
- **Precision (v0.6)** : décodage des deux échelles de déplacement relatif.
- **Integrity (v0.7)** : rejet des ancrages absolus impossibles et récupération conservatrice.
- **Fusion** : superviseur Autonomy associé à Integrity, déploiement permanent réversible par surcharge systemd.

Les sept checklists antérieures à Fusion totalisent 61/61 contrôles réalisés avec succès, plus les validations HID-15, HID-19 et HID-20 A/B. Deux contrôles KDE non réalisés dans HID-20bis sont exclus. Fusion ajoute 18/18 contrôles fonctionnels (HID-25 et HID-25bis). Le bilan de rejeu Integrity porte sur neuf captures disponibles, 62 357 rapports et 61 032 trames. Résultats rapportés sur la machine de référence, non reproduits sur d'autres machines.

[Documentation Fusion, empreintes, installation et retour arrière](docs/fusion.md). Autonomy reste disponible comme solution de secours.

La stabilité prolongée, la précision physique, les petites dérives résiduelles, les gestes libinput à cinq doigts, la consommation de ressources et le portage noyau restent à étudier. Le service peut être actif avant que le pavé virtuel soit prêt ou que le protocole natif soit confirmé. Les derniers tests Fusion ne constituent pas une nouvelle validation spécifique à cinq doigts après veille. Les champs Z et les états de contact restent expérimentaux ; aucun rejet de paume ni recalibrage matériel n'est activé.

## Documentation

- [SmartPad ELAN 0740 : protocole, résultats et feuille de route (HID-01 à HID-09)](docs/elan-0740.md)
- [First Contact : validation HID-10 à HID-14](docs/hid11-hid14-validation.md)
- [Awakening : validation HID-15 à HID-19](docs/awakening.md)
- [Autonomy : validation HID-20 à HID-20quater](docs/autonomy.md)
- [Fusion : validation, déploiement et limites](docs/fusion.md)
- [Code source de référence First Contact](tools/elan/hid11-smartpad-v03.py)
- [Activation USB](tools/elan/hid15-activate.py)
- [Superviseur Awakening](tools/elan/hid17-supervisor.py)
- [Superviseur Autonomy (secours)](tools/elan/hid20ter-supervisor.py)
- [Décodeur Integrity v0.7](tools/elan/hid24quinquies-smartpad-v07.py)
- [Superviseur Fusion (actuel)](tools/elan/hid25-fusion-supervisor.py)
- [Service systemd](tools/elan/ativ-smartpad.service)
- [Drop-in Autonomy](tools/elan/20-autonomy.conf)
- [Drop-in Fusion](tools/elan/25-fusion.conf)
- [Restauration et configuration matérielle](docs/hardware.md)
- [CPU, ACPI et construction graphique](docs/cpu-mesa.md)
- [Proposition ATIV Control Center](docs/control-center.md)
- [Dossier de reprise Control Center / SmartPad Inspector](docs/control-center-handoff.md)

Les documents distinguent les mesures sur le matériel des hypothèses et des résultats de simulation. Une réussite ponctuelle n'est pas une garantie de compatibilité universelle.

## Principes

- Préserver les protections thermiques et un noyau de secours.
- Ne pas installer de service automatique ni de correctif noyau non validé.
- Isoler les expériences, documenter les échecs et prévoir une récupération.
- Ne pas redistribuer les pilotes Windows propriétaires, les firmwares ni les archives de conversations privées.
- Les prototypes ne doivent pas être considérés comme des pilotes de production.

La licence des futurs composants originaux reste à définir par le mainteneur. Les composants tiers restent soumis à leurs licences respectives.
