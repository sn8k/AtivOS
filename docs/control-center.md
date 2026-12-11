# ATIV Control Center — proposition

Idée du mainteneur : à terme, proposer un tableau de bord graphique local pour gérer les améliorations, pilotes, configurations et journaux d'ATIV OS.

**Statut : concept à discuter, non implémenté.** Ce chantier ne bloque pas HID-21 et la recherche matérielle. Aucun nouveau service, privilège ou dépendance n'est installé par cette proposition.

## Objectifs

- Vue d'ensemble de l'état réel du Samsung ATIV : matériel détecté, noyau, batterie, température, profils d'énergie et état des améliorations.
- Gestion du SmartPad : état du service systemd, présence du dock, présence du périphérique virtuel, confirmation du protocole natif au premier contact, version active, dernier incident, démarrage automatique, arrêt/démarrage/redémarrage autorisés, retour à Awakening.
- CPU / ACPI : affichage des fréquences, limites, état turbo et résultats de diagnostic. Les contournements expérimentaux et les correctifs noyau restent explicitement séparés des composants validés.
- Graphismes : informations Mesa, pilote graphique, capacités effectivement détectées, sélection éventuelle d'un build expérimental uniquement après validation d'une procédure de retour arrière.
- Journaux : vues filtrées par composant, par démarrage et période, export local avec suppression des identifiants sensibles. Aucune transmission automatique.
- Diagnostics : rapports reproductibles et historique des validations matérielles, distinction entre non testé, confirmé, dégradé et échec.

## Architecture proposée

Application locale légère adaptée aux 4 Go de RAM et à l'écran tactile de la tablette. Étudier une interface Qt Widgets ou Qt Quick native, en réutilisant l'environnement KDE existant lorsque pertinent. Mesurer l'empreinte avant de choisir le toolkit et le langage ; éviter un moteur de navigateur embarqué sans justification.

La GUI fonctionne avec les droits de l'utilisateur, et n'est jamais exécutée entièrement en root. Les composants restent indépendants et utilisables sans interface. La GUI lit les informations disponibles via sysfs, procfs et les interfaces système adaptées, notamment systemd D-Bus et journald selon les droits existants. Une interface d'état structurée, locale et en lecture seule pourra être ajoutée aux composants pour éviter de déduire leur état à partir de messages libres.

Les actions privilégiées passent par des interfaces systemd autorisées ou un petit médiateur privilégié avec autorisations Polkit limitées, liste explicite des opérations et validation des paramètres. Ne pas exécuter de commandes shell arbitraires depuis l'interface, ne pas élargir globalement l'accès aux journaux ou aux périphériques, ne pas exécuter du code provenant du dépôt distant directement en root.

Distinguer notamment : service installé, enabled, active, dock présent, uinput créé, protocole confirmé, échec de récupération. Un service active n'implique pas que le pavé tactile fonctionne. Aucun voyant vert de fonctionnement matériel sans preuve. Les mesures de la batterie et du CPU peuvent être rafraîchies à faible fréquence seulement lorsque la fenêtre est visible.

Chaque amélioration pourra disposer d'une fiche déclarative versionnée : identifiant, matériel compatible, dépendances, fichiers installés, provenance, état de validation, diagnostic en lecture seule, opérations autorisées, procédure de retour arrière. Les changements nécessitent une confirmation explicite, et ne doivent pas empêcher l'utilisation de la tablette sans la GUI. Aucune mise à jour automatique du firmware ou des clés UEFI.

## Feuille de route proposée

1. MVP lecture seule : vue d'ensemble, SmartPad et journaux, sans médiateur privilégié.
2. Gestion du service SmartPad et retour arrière contrôlé ; test sur matériel et contrôle des autorisations.
3. Intégration progressive des diagnostics CPU, batterie, veille et graphiques.
4. Gestion des composants et mises à jour reproductibles, avec vérification d'intégrité et retour arrière.
5. Mesure des ressources, ergonomie tactile et intégration à ATIV OS.

Nom de travail : ATIV Control Center. Les choix d'interface, de langage, de packaging et de politique d'autorisation restent à valider avec le mainteneur.
