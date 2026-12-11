# ATIV Control Center & SmartPad Inspector — dossier de reprise

**Décision du mainteneur — 11 décembre 2026 : chantier à moyen terme, confié ultérieurement à un agent de développement.** Pour le moment : conserver les idées, les données de référence et la documentation ; ne pas développer l'interface, le médiateur privilégié ni de nouvelles fonctions de calibration. Ce chantier ne bloque ni Efficiency ni le portage noyau.

Ce dossier complète [control-center.md](https://github.com/sn8k/AtivOS/blob/main/docs/control-center.md), concept initial déjà présent dans le dépôt. La maquette sombre à navigation latérale (Accueil, SmartPad, CPU/ACPI, Graphismes, Énergie, Composants, Journaux) est la direction visuelle retenue, pas une spécification graphique définitive.

## 1. Périmètre du futur agent

- Control Center : tableau de bord local et gestion des composants ATIV OS, état réel du matériel, diagnostics, journaux et opérations autorisées, réversibles.
- SmartPad Inspector : module de diagnostic du pavé tactile, visualisation des contacts, comparaison de sessions, cartographie de réponse et calibration.
- Concevoir d'abord le mode lecture seule ; le pilote doit rester autonome et utilisable sans GUI.
- Respecter les ressources du Samsung ATIV (4 Go de RAM, écran tactile, KDE). Évaluer Qt Widgets/Qt Quick avant de choisir ; aucun choix définitif de langage ou de packaging.
- Aucune GUI root, aucune commande shell arbitraire, aucune mise à jour automatique du firmware ou des clés UEFI. Les actions privilégiées éventuelles doivent être strictement bornées et autorisées.

## 2. SmartPad Inspector : fonctions à conserver

| Fonction | Intention | Limite / garde-fou |
|---|---|---|
| Vue temps réel | Positions des cinq slots, tracking IDs, trajectoires, contacts actifs, clics et transitions | Distinguer rapports bruts, reconstruction et événements EVDEV |
| État du périphérique | Service, dock, génération USB, uinput, confirmation native, incidents | `active` n'est pas synonyme de matériel opérationnel |
| Intensité Z | Affichage brut 0–255 et historique par contact | Pas de pression physique calibrée ; valeur éventuellement ancienne en mode relatif |
| États de contact | Indicateurs 0–3, changements et corrélations avec Z | Ne pas présenter 1/2 comme des labels constructeur certains |
| Cartographie | Réactivité par zone, bords, bruit, discontinuités, décrochages | Zone non testée distincte d'une zone suspecte |
| Intégrité | Écrêtages, coordonnées impossibles, réancrages, resets et latence | Distinguer anomalie du capteur et du décodeur |
| Historique | Sessions horodatées et comparaison avec une référence | Comparer des protocoles identiques et documenter les conditions |
| Recalibrage | Assistant de calibration, aperçu avant/après, annulation et restauration | Séparer calibration logicielle et matérielle |
| Palm Rejection | Étudier une politique de filtrage expérimentale | Aucun rejet automatique de l'état 2 ; protéger les usages du pouce |

## 3. Base technique à reprendre

Fusion (HID-25/HID-25bis) est validée fonctionnellement et déployée sur la tablette. Le document [fusion.md](fusion.md) et les composants Fusion sont publiés sur la branche `main`.

- Contrôleur USB ELAN `04f3:0740`, révision `0178`, interface 1. Mode natif activé par une séquence USB validée ; ne pas inventer de commandes supplémentaires.
- Le décodeur v0.7 fonctionne en espace utilisateur via hidraw/uinput. Cinq slots EVDEV type B ; positions absolues `0..2659`, `0..1399`, géométrie déclarée 86 × 50 mm, résolution 31 × 28 unités/mm. Ne pas traiter ces valeurs comme une métrologie physique indépendante.
- `0x81` : masque des contacts (b2) ; état par slot `((b[5] >> slot) & 1) | (((b[6] >> slot) & 1) << 1)`.
- `0x82` : ancrage absolu, X = `((b[2] & 15) << 8) | b[3]`, Y brut = `((b[5] & 15) << 8) | b[6]`, Z = `(b[2] & 0xf0) | (b[5] >> 4)`. Y inversé pour la sortie virtuelle.
- `0x83` : déplacements relatifs signés de deux contacts ; multiplicateur ×5 si `b[1] & 0x10`, sinon ×1. Consulter le décodeur pour l'identification des slots et les transitions.
- Z est décodé dans les rapports absolus ; les mises à jour de Z dans les rapports relatifs ne sont pas démontrées. Les états 1/2 sont corrélés aux contacts larges ; l'état 2 apparaît aussi avec le pouce. État 3 non caractérisé.
- Les coordonnées absolues impossibles sont rejetées par Integrity. Des dérives relatives et réancrages subsistent ; ne pas masquer les anomalies par un lissage arbitraire.
- Cinq contacts indépendants ont été validés au niveau EVDEV ; gestes KDE à quatre doigts validés, gestes à cinq doigts dans libinput non démontrés.

### Références de recherche à transmettre à l'agent

Les composants Fusion et les deux documents de conception sont publiés sur GitHub ; les autres scripts de recherche ci-dessous désignent des fichiers de travail locaux du laboratoire, à archiver avec leurs empreintes. Ne pas supposer que ces scripts ou les captures ont été poussés.

| Fichier / campagne | Utilité |
|---|---|
| `docs/control-center.md` (GitHub) | Architecture initiale, sécurité, MVP |
| `fusion.md` | État du pilote, résultats, installation et rollback |
| `hid24quinquies-smartpad-v07.py` | Décodeur de référence |
| `hid25-fusion-supervisor.py`, `hid15-activate.py`, `25-fusion.conf` | Cycle de vie, activation, déploiement |
| `hid21-geometry.py` | Découverte de la géométrie |
| `hid24-precision.py` | Comparaison ancrages / reconstruction, captures hors ligne |
| `hid24quater-contact-quality.py` | Analyse des champs Z et états de contact |
| `hid24quinquies-live-trace.py` | Capture HID et trames soumises à uinput |
| HID-23bis | Validation des cinq slots et retraits non séquentiels |
| HID-24, HID-24bis, HID-24ter | Précision, anomalies, découverte du ×5 |
| HID-24quater | Expériences doigt, pouce, paume, bords |
| HID-24quinquies | Validation Integrity |

Les captures brutes privées et le pilote Windows constructeur ne doivent pas être publiés automatiquement. Prévoir des fixtures synthétiques ou des extraits anonymisés autorisés, et documenter la provenance des informations rétro-ingéniérées. Conserver les captures originales en archive privée pour les relectures.

## 4. Protocole de diagnostic d'usure (proposition)

1. Conserver une référence datée : version du pilote, matériel, géométrie, alimentation, conditions de test et scénario.
2. Rejouer les captures connues pour vérifier que le logiciel ne crée pas lui-même les anomalies.
3. Mesurer repos sans contact, doigt immobile, balayage horizontal/vertical, diagonales, bords, grille de zones, contacts indépendants et retraits.
4. Par zone : nombre de passages, continuité, échantillons, bruit au repos, dispersion, pertes de contact et anomalies absolues/relatives. Marquer explicitement les zones non parcourues.
5. Répéter à conditions comparables. Une zone irrégulière n'est pas une preuve d'usure ; pression apparente, humidité, surface du doigt, bruit électrique, position et logiciel peuvent modifier les résultats.

Une enveloppe min/max n'est pas une mesure de couverture surfacique. Les premières captures constituent des références de comportement, pas un certificat d'état physique.

## 5. Recalibrage : exigences à étudier

### Logiciel (priorité)

- Lire et sauvegarder le profil d'origine, mesurer la géométrie et les extrémités, proposer un profil candidat clairement identifié.
- Ne pas extrapoler les dimensions physiques à partir d'un balayage incomplet. Séparer limites d'axes, résolution et éventuels réglages de sensibilité/rejet.
- Prévisualiser sur des données brutes/reconstruites, comparer sur les mêmes captures, vérifier les gestes et l'absence de régression.
- N'appliquer un changement qu'avec confirmation ; conserver une restauration immédiate, sans dépendance à la GUI. Prévoir la recréation du périphérique virtuel si ses capacités changent ; ne pas modifier la géométrie pendant un geste.
- Prévoir un format de profil versionné, spécifique au matériel, avec limites strictes, origine et date. Aucun seuil de pression ou de rejet de paume prédéfini sans validation.

### Matériel (recherche séparée, non autorisée à ce stade)

Aucune procédure de recalibrage natif ELAN n'a été validée. Ne pas assimiler activation USB, réancrage ou changement de profil logiciel à un recalibrage matériel. Pas de transfert USB exploratoire, écriture persistante, reset forcé ou modification firmware depuis l'Inspector. Une fonction matérielle future exige une procédure documentée, une validation indépendante et une stratégie de restauration.

## 6. Interface de diagnostic et critères de reprise (propositions, non implémentés)

Privilégier une télémétrie locale facultative, structurée et versionnée, issue du pilote ou d'un adaptateur au pilote noyau futur. Éviter de coupler la GUI à une version précise du décodeur Python ou à un numéro `/dev/input/eventN`. Ne pas ouvrir un second lecteur actif ou arrêter le service sans vérifier les effets et l'exclusivité. La visualisation EVDEV seule ne suffit pas pour observer les champs bruts Z/état. Prévoir une capture explicite, bornée, sans télémétrie automatique ; ne pas journaliser en permanence les mouvements.

L'agent devra d'abord lire les documents et inventorier les composants effectivement installés au moment de la reprise. Critères proposés pour son premier lot :

- lecture seule, sans privilège root pour la GUI, état matériel honnête même en l'absence du dock ;
- lecteur de captures hors ligne et visualisation de cinq slots, avec distinction valeur brute/dérivée/inconnue ;
- diagnostic et export locaux reproductibles, et aucune régression du service lorsqu'on ferme la GUI ;
- empreinte CPU/RAM mesurée au repos et pendant la visualisation ;
- calibration et opérations privilégiées en lots ultérieurs, après approbation explicite.

**Hors périmètre immédiat : toute implémentation du Control Center ou du SmartPad Inspector.** Le développement principal poursuit Efficiency, puis le portage noyau. Les choix détaillés ci-dessus sont des propositions de conception pour le futur agent, et non des fonctions déjà développées.
