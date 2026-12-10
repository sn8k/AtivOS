# CPU, ACPI et Mesa

État au 10/12/2026 : expériences CPU réalisées sur le matériel ; patch ACPI préparé, compilation interrompue ; aucun noyau modifié installé. Variantes Mesa non validées.

## Turbo CPU — deux mécanismes distincts

Plateforme : i5-3317U, un paquet physique, 2c/4t, Linux Debian 6.12.121-1, intel_pstate passif (intel_cpufreq), schedutil, min/max_perf_pct 30/100. Fréquences sysfs en kHz.

| Test | Résultat matériel |
|---|---|
| Boot secteur | no_turbo=0, cpuinfo_max=scaling_max=2600000 |
| T3 secteur→batterie→secteur | plafonds constants, EPB 6→8→6 |
| T4 boot batterie, puis secteur sans veille | no_turbo=1, plafonds 1600000 malgré MSR bit 38=0 sur secteur |
| T5 passive→active→passive | no_turbo=0 et plafonds 2600000 restaurés ; transition peut réinitialiser les réglages |
| T6-A boot batterie sans veille, secteur puis no_turbo=0 | les deux plafonds remontent à 2600000 |
| T6-B boot batterie + veille batterie, secteur puis no_turbo=0 | cpuinfo_max=2600000, scaling_max reste 1600000, cooling devices Processor à 0 |
| T6a réécriture contrôlée du premier cdev Processor déjà à 0 | les quatre scaling_max remontent immédiatement à 2600000 |
| T6-C veille secteur rapportée, AC→batterie→AC | plafonds 2600000, no_turbo=0, EPB 6→8→6 |

Le retour du plafond à 2,6 GHz (+62,5 %) n'est pas un gain applicatif mesuré. La lecture des fréquences instantanées ne démontre pas à elle seule une limite turbo sur batterie.

### D1 — désynchronisation intel_pstate

Le firmware peut libérer IA32_MISC_ENABLE bit 38 au branchement secteur alors que le pilote a conservé l'état logiciel no_turbo du boot batterie. Analyse du code : commit 0940f1a8011f (mars 2024) et 350cbb5d2f67 (juin 2024), lecture rétablie dans store_no_turbo. T6-A confirme la récupération par écriture de 0 dans no_turbo sur secteur dans ce scénario. Respecter EPERM, choix de l'utilisateur, profil et températures ; ne jamais contourner la décision matérielle.

### D2 — QoS thermique ACPI

drivers/acpi/processor_thermal.c, cpufreq_set_cur_state : state 0 peut fixer thermal_req à policy->cpuinfo.max_freq. Si la reprise intervient pendant que le turbo est désactivé, cette valeur peut rester à 1600000 malgré la remontée ultérieure de cpuinfo.max_freq. Les mesures T6-B/T6a et l'analyse du code convergent vers cette cause. Une seule réécriture manuelle sur un Processor du paquet physique a suffi ici. Ne pas généraliser à d'autres paquets ni coder cooling_device0 en dur.

Patch minimal proposé : à reduction_step(i)==0, max_freq = FREQ_QOS_MAX_DEFAULT_VALUE, au lieu de policy->cpuinfo.max_freq ; conserver strictement le calcul existant aux états thermiques non nuls. L'état zéro cesse ainsi d'imposer un ancien plafond. D1 reste indépendant. Application du patch sur source 6.12.121 vérifiée selon la revue de laboratoire ; build et tests matériels manquants, authenticité du .dsc à vérifier indépendamment, branche amont à réauditer.

### Contournements et sécurité

S1 : resynchronisation no_turbo sur secteur après boot batterie connu, uniquement avec autorisation et contrôles. S2 : réécriture de state 0 uniquement comme secours manuel en situation saine, après vérification de tous les cdev concernés. Une course avec le gouverneur thermique existe : ne jamais forcer zéro si protection active ou doute. S3 : transition du pilote en dernier recours manuel, sauvegarde et vérification des réglages. Aucun service automatique installé.

Audit des prototypes : 41 contrôles simulés rapportés PASS, mais garde-fous insuffisants : capteurs manquants doivent bloquer, respecter limites et intention utilisateur, udev SYSTEMD_WANTS ne garantit pas chaque changement secteur sur périphérique déjà actif, courses thermiques, restauration S3 et installation/désinstallation à traiter. Ne pas automatiser S2/S3. Simulation insuffisante pour valider QoS réelle.

## Construction du noyau — ATIV-Build

Sources Debian linux_6.12.121.orig.tar.xz, linux_6.12.121-1.debian.tar.xz, linux_6.12.121-1.dsc. Vérifier signature et SHA-256 avant compilation. Construire hors tablette, utilisateur normal. VM Debian 13 amd64 sur hôte de construction, proposition initiale 6 vCPU/8 Gio/100 Gio dynamique/4 Gio swap, 4 jobs. Configuration effective à relever.

Incident : freeze après environ 15 min de compilation ; trace noyau invité avec exc_page_fault, early_xen_iret_patch, APIC timer interrupt, origine inconnue. Le patch n'était pas en cours d'exécution dans le noyau invité. Ne pas attribuer le crash au patch ni à un manque de RAM sans preuve. Préserver arbre et journaux ; relever uname, systemd-detect-virt, cmdline, free, swap, df, nproc, journalctl --list-boots, journal noyau du boot précédent, pstore, log build, hyperviseur/backend et état hôte. Ne pas relancer test-patches à l'aveugle (nettoyage possible).

Debian Kernel Handbook, debian/bin/test-patches : options -f amd64 -s none -j à vérifier sur sources. Garantir ABI distincte et conservation du noyau Debian original, vérifier paquets/image/modules/initramfs et SHA-256. Aucune installation avant validation. GRUB : vérifier effectivement le noyau original par défaut et accès physique de secours, sélection expérimentale one-shot.

## T7 — protocole comparatif à exécuter

Ordre noyau original O / patché P / retour O (au moins B). Même conditions, mécanismes automatiques neutralisés.

| Cas | O attendu | P attendu |
|---|---|---|
| A boot batterie sans veille, secteur puis S1 | 2600000 | 2600000 |
| B boot batterie + veille batterie, secteur puis S1 | cpuinfo 2600000, scaling 1600000 | deux plafonds 2600000 |
| C veille secteur et transition AC/batterie/AC | 2600000 | 2600000 |
| D contrôle thermique état non nul puis zéro | réduction effective puis plafond restauré | même protection |
| E benchmark secteur sain | référence | pas de régression au-delà de dispersion |
| F journaux noyau | référence | pas de nouvelle anomalie pertinente |

D nécessite protocole contrôlé, surveillance thermique et retour sûr, sans annuler un bridage réel. Arrêt si anomalie, EPERM ou température paquet >85 °C dans le protocole. Trois répétitions minimum pour benchmark. T7 non exécuté.

## Mesa spécialisé Ivy Bridge

Base : Mesa 25.0.7-2+deb13u1, Crocus, OpenGL 4.2/GLES 3.0, VA-API i965, Vulkan hasvk fonctionnel selon rapport (API 1.2). Objectif : mesurer coût mémoire, démarrage et performances, sans présumer que retirer LLVM améliore le résultat.

- A : témoin expérimental avec LLVM ; options exactes à revérifier dans les sources des scripts.
- C-llvm-nopipe : Crocus + softpipe, LLVM lié à libgallium, sans llvmpipe ; constructibilité à démontrer.
- B : sans LLVM, clang, z3, y compris dépendances transitives et bibliothèques chargées.

Compiler A/C/B amd64 séquentiellement hors tablette, préfixes distincts, ne pas écraser Mesa système. Vérifier renderer Crocus, Vulkan hasvk et VA-API i965 ; refuser renderer logiciel pour la validation matérielle. Vérifier maps des clients, ldd récursif, ELF/ICD/EGL, absence de mélange système/préfixe, caches shader isolés. Exiger tous les tests obligatoires PASS ; SKIP obligatoire invalide. Les scripts préparatoires ont été testés sur faux préfixes, pas sur builds réels. Préserver sources, VERSION et logs ; build non destructif et manifestes, contrôle de version et retard de sécurité. i386 seulement après validation amd64.

Mesures sur CPU stable, secteur/profil identiques, processus parasites fermés, au moins deux campagnes de sept répétitions selon protocole préparé. Timeout ou rc non nul, process disparu, changement CPU ou préchauffage échoué invalident la campagne. Pas de valeur mémoire zéro inventée pour processus absent. Vérifier les performances et la fonctionnalité, pas seulement la taille de bibliothèque. Aucun gain chiffré établi à ce stade.

## Contribution

Revérifier sur sources amont avant soumission, valider protection thermique et régression, respecter conventions de contribution et choix de Signed-off-by par mainteneur. Aucun envoi amont effectué. Ce dépôt expose pour l'instant la synthèse technique, pas les archives sources, scripts de build, patchs non vérifiés ni journaux de travail privés.
