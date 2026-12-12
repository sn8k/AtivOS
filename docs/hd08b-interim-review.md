# HD-08B — revue intermédiaire du correctif ALS

2026-12-12. Suite de [HD-07](hd07-final-review.md) et [Morphosis](morphosis.md). Campagne ALS incomplète ; aucune politique de luminosité ni agent permanent validé.

## Livraison et vérification
Archive privée HD-08B-correctif.tar.gz, 61 012 octets, SHA-256 463f13e63660a3532346cecd2033852fd6563ac36b454f9593f1ccc6804da62f ; 15/15 empreintes internes conformes. Outil v1 SHA-256 88e930e29f071680046cc08ce955c03e97e3306c8cd1509682e53f938c80051d ; v2 fbd11c058fedc7f1ffaa9adff91c1835115d67be527d0ca48095159df379444a. Revue des deux versions et du correctif. 12/12 tests simulés réexécutés ; les huit mutations réexécutées font toutes échouer la suite. Essai matériel court rapporté par l'agent et captures vérifiées : référence 2,008 s et acquisition 3,058 s, ClaimLight et ReleaseLight ok, 4 lux, luminosité inchangée. Aucun essai matériel effectué par cette revue.

## Autorisation et cycle de vie
ClaimLight refusé depuis SSH, y compris monitor-sensor ; réussi depuis Konsole local, sans changement Polkit ni root. Ne pas confondre état logind active d'une session SSH et session locale autorisée. Le v1 laisse sources GLib et abonnements D-Bus actifs entre les deux Run ; fermeture du fichier de référence avant retrait des producteurs. Double readline plausible et cohérent avec capture, pas une preuve indépendante de l'ordre exact des callbacks. Trou de 123,100331 s (03:12:15.444931 à 03:14:18.545264), note masque tardive, mesures de transitions non exploitables. V2 conserve identifiants, retire les producteurs, protège les callbacks résiduels, utilise os.read, libère seulement après claim réussi, empêche l'écrasement de fichiers. Correction principale acceptée pour une acquisition seule supervisée.

Deux défauts résiduels reproduits sur interfaces simulées :
- ALS-LC-09 : exception de SignalMatch.remove() dans close(), avant le try/finally de libération, interrompt le nettoyage : 0 ReleaseLight, fichier encore ouvert, trois matches restants dans le test. Isoler chaque retrait, garantir tentative de libération et fermeture par finally externe, consigner erreurs et statut de sortie non nul. Si ReleaseLight échoue, l'enregistrement ok=false existe mais main retourne 0 ; distinguer tentative de libération et libération confirmée. Fin de processus et disparition de la connexion D-Bus normalement nettoient une réclamation liée à celle-ci ; ne pas supposer cela équivalent à un ReleaseLight confirmé ni réutiliser la connexion en cas d'échec.
- ALS-LC-10 : interruption de baseline en mode campaign n'empêche pas main de lancer acquire ; reproduction par run_mode simulé retournant interrupted=2, phases baseline puis acquire, code 0. Propager interruption, ne pas lancer phase suivante, retourner statut adéquat. Ne pas utiliser campaign avant correction.
Autres réserves : os.read est encore bloquant si disponibilité consommée par un autre lecteur ; une seule surveillance suffit pour cette acquisition normale, étudier nonblocking avec restauration des flags pour réutilisation durable. Tests simulés ne reproduisent pas tout GLib/D-Bus. Ne pas utiliser tel quel comme agent de session permanent. Localisation note horodatée à l'entrée, pas début automatique de masquage ; noter début/fin explicitement si nécessaire. Documentation d'en-tête 330 s obsolète (300 s effectifs).

## Mesures indépendantes des captures
Calcul sur premiers/derniers relevés de compteurs, horloge monotone. Séquences continues. Deux références 302 relevés chacune, intervalle maximal ~1,0032 s ; secteur, balanced, luminosité PowerDevil 3000/10000 (29/95 sysfs) inchangés aux extrémités, aucune notification de changement enregistrée. Absence de nouveaux claims par cet outil n'est pas preuve d'absence de tout client ALS. CPUUsageNSec du service aux extrémités.

| Capture | Durée (s) | Delta GPE17 / SCI | Taux GPE17 (/s) | CPU proxy (ms) |
|---|---:|---:|---:|---:|
| 025703 baseline SSH | 300,085950 | 190 / 190 | 0,633 | 2,962 |
| 030553 baseline locale | 300,107781 | 200 / 200 | 0,666 | 3,707 |
| 030553 acquire, avant trou | 81,056001 | 464 / 464 | 5,724 | non isolable via CPUUsageNSec |
| 030553 acquire, strictement avant consigne masque | 59,017710 | 330 / 330 | 5,592 | non isolable via CPUUsageNSec |

Acquisition totale interrompue 204,175702 s (dont trou de 123,100331 s), CPU proxy +218,953 ms ; ne pas comparer cette valeur brute à une référence de 300 s sans normaliser ni l'attribuer au seul segment stable. Une seule notification LightLevel=6 lux dans acquisition v1 locale ; pas de preuve que l'éclairage reste inchangé pendant les 81 s (consigne masque émise vers 60 s). Segment strict avant consigne préférable. Taux environ 8,4 fois la référence locale, association préliminaire, pas de causalité ni mesure électrique. SCI suit GPE17 dans ces relevés. Hypothèse ACPI _Q70/_ALI et interrogation périodique à examiner en campagne A-B-B-A stable séparée, avec état clients et activité utilisateur documentés. Capture SSH acquire inexploitable pour ALS ; quatre enregistrements, aucun claim réussi enregistré.

## Suite
Autoriser seulement acquire --localise en session locale, sous surveillance, sans root ni modification système. Préserver références et captures d'échec. Ne pas relancer campaign ; vérifier ClaimLight OK, régularité des enregistrements, ReleaseLight OK et sortie finale ; si anomalie interrompre et transmettre logs. Une acquisition guidée caractérise réponse lumineuse mais ne constitue pas un test causal de GPE17. Revue finale HD-08B après capture, correction des réserves avant réutilisation permanente. Aucun code ni capture privée publié.
