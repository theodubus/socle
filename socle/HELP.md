# Le socle, côté humain : guide d'utilisation

Ce guide suit le parcours de l'humain dans un projet équipé du socle, de la
fin de l'installation à l'usage courant. Les commandes se lancent à la
racine du projet : `python3 .socle/socle <commande>` ; ce guide s'affiche
par `python3 .socle/socle help`. Sans terminal, en session cloud, l'agent
les lance : il suffit de les lui demander.

Le parcours en bref :

1. **Démarrer**, une fois : décrire le projet, donner ses outils à
   l'agent, pousser, protéger la branche.
2. **Travailler avec l'agent** : lui confier du travail, lire ses
   récapitulatifs.
3. **Répondre à l'agent** quand une décision revient à l'humain.
4. **Les gestes occasionnels** : approuver ses propres changements, mettre
   à jour, agir là où l'agent ne peut pas.

## 1. Démarrer

En session cloud, l'agent installe le socle depuis son dépôt public, qui se
clone sans être ajouté à la session. Les hooks de l'agent se chargent
dans la session qui installe, dès l'appel d'outil qui suit l'écriture de
ses réglages par l'installeur : ensuite, un fichier protégé (l'adaptateur,
la CI, la politique) ne se corrige plus à la main. Ce qui ne va pas se
corrige en relançant l'installeur avec les bonnes options, un adaptateur
propre au projet se donnant par `--adapter <fichier.toml>` ; sur un projet
équipé, l'adaptateur en place ne se remplace ainsi que sur une demande
validée (« Remplacer l'adaptateur », section 4) ; un essai se
défait en le commitant sur sa branche, puis en revenant à la branche de
départ par `git switch`, jamais fichier par fichier, que le hook refuse :
non commités, ses fichiers suivraient, et l'installeur relancé y verrait
une mise à jour. Avant le premier commit,
`python3 .socle/socle verify --fast` lance la compilation et les tests de
l'adaptateur, que l'audit de l'installeur ne lance pas. La session qui
installe pousse sa branche et ouvre une pull request. Une fois celle-ci
fusionnée, le travail continue dans une
session neuve, qui part de la branche par défaut et reçoit l'état dès son
démarrage. Une session qui ajoute un second dépôt ne se reprend pas : à
deux dépôts, elle redémarre hors de la racine du projet, sans les hooks de
l'agent.

Un agent qui travaille dans un worktree du dépôt (un sous-agent, par
exemple) y cite les entrées qu'il vient d'y créer : le hook avant outil
lit une référence dans le worktree du fichier écrit ou du dossier
courant, ou dans la copie principale où la session a démarré. Ses refus
valent pour les deux arbres : refusée dans l'un, une action est refusée.
Les hooks de fin de tour et de démarrage jugent la copie principale.

Un projet écrit en plusieurs langages a un adaptateur par langage :
l'installeur en pose un par langage qu'il reconnaît, ou ceux qu'on lui
nomme (`--adapter python-pytest --adapter kotlin`, le premier étant le
principal), et chaque fichier est jugé par celui de son langage (la
[spécification des adaptateurs](adapters/README.md)). Un langage dont le
manifeste n'est que dans un sous-dossier ne reçoit pas d'adaptateur en
automatique. En automatique comme avec `--adapter`, tant qu'aucun
adaptateur ne le couvre et que son manifeste n'est pas sous un chemin
tiers déclaré, l'installeur le dit, avec ses deux issues : un adaptateur
propre au projet dont les commandes entrent dans le sous-dossier, ou le
sous-dossier déclaré tiers.
Un adaptateur peut se poser avant le premier fichier de son langage : la
CI ne prépare ses outils qu'une fois son fichier de build là (le cache de
Gradle attend un fichier Gradle), et ses capacités attendent le premier
fichier source, ce que `verify` dit en avertissement.

Juste après l'installation :

1. Décrire le projet :
   `python3 .socle/socle init --brief <document> --repo`. Le document de
   cadrage est archivé ; `--repo` relève ce que le dépôt contient déjà. Sans
   document, `--repo` seul ; dans un dépôt vide, sans option.
2. Donner à l'agent les outils que la CI installe pour l'adaptateur
   (pytest, par exemple), que l'installeur cite avec leurs commandes. En
   session cloud, le conteneur repart de zéro à chaque session : le hook de
   démarrage du socle les installe dans chaque session neuve, et complète
   l'historique d'un clone superficiel, dont les commits que la mémoire cite
   manqueraient ; seule la session qui installe le socle les installe
   elle-même. Tant que le projet
   n'a aucun fichier source, `verify` ne lance ni compilation ni tests, et
   le dit.
3. Commiter et pousser.
4. Protéger la branche par défaut sur GitHub (réglages du dépôt,
   « Rules ») : exiger la CI « Socle — verify, contrôles, auto-test » avant
   toute fusion. Sans cela, une CI rouge n'empêche pas de fusionner. Dans
   le même ensemble de règles, cocher « Block force pushes » et « Restrict
   deletions » : hors du hook de l'agent, seul GitHub refuse un push forcé
   sur la branche par défaut, ou sa suppression ; l'état dit s'ils sont
   refusés, et sinon vous demande de les faire refuser. La
   revue des propriétaires du code ne s'y ajoute que si un autre humain
   relit : l'auteur d'une pull request ne peut pas l'approuver, et l'agent
   ouvre les siennes au nom de l'humain. Dans les réglages généraux, cocher
   « Automatically delete head branches » : une branche fusionnée s'efface
   alors seule. Les branches de l'agent que la branche par défaut ou sa
   branche de travail poussée contiennent déjà, l'agent les supprime
   lui-même (`socle prune-branches`), après avoir vérifié sur l'origine,
   au moment même, qu'elles n'ont pas bougé et qu'aucune pull request pas
   encore fusionnée n'en part ; une ligne de la politique
   le lui retire (`prune_branches = false`, section `[irreversible]`).
   L'état vous signale les autres : les vôtres que ces branches contiennent
   déjà, et celles que l'origine a refusé à l'agent de supprimer, à
   supprimer, et celles qui ne bougent plus depuis
   une semaine sans avoir été fusionnées, à livrer ou à supprimer. Si une
   telle branche garde seule un commit que la mémoire cite, l'état donne
   d'abord la commande qui l'étiquette : sans elle, la CI ne le
   retrouverait plus. Il ne propose qu'une branche que l'origine a
   encore, et ne dit une branche gardée par la branche de travail que si
   l'origine a encore celle-ci ; quand l'origine ne répond pas, il dit que sa liste vient du
   dernier fetch, et que `git fetch --prune origin` la rafraîchit. Une
   branche à garder se dit à l'agent : il la nomme dans l'entrée du backlog
   qui dit pourquoi, et l'état ne vous la redonne plus tant que cette entrée
   est ouverte.
5. Ouvrir l'agent dans le projet. Il lit l'état au démarrage, puis donne le
   lien des questions de départ, une demande que `socle init` a posée : y
   répondre dans la conversation, `valider` pour appliquer tous les
   défauts, ou une réponse par question.

Si le projet avait déjà son propre hook `SessionStart`, l'installeur le
signale : le retirer de `.claude/settings.json`, sans quoi chaque session
reçoit deux états. Il nomme de même un hook `Stop` du projet, qui tire à
chaque fin de tour à côté de celui du socle et peut le doubler. Une
commande du projet placée dans le même bloc qu'un hook du socle est gardée
et nommée de même : l'installeur ne retire du bloc que celle du socle.

## 2. Travailler avec l'agent

Le travail se confie à l'agent comme d'habitude. Au démarrage de chaque
session, il reçoit l'état du projet, le chantier actif, les titres des faits
et les dix dernières décisions ; il travaille, et les contrôles le vérifient
à chaque étape. Ce démarrage tient sous `[startup] max_bytes` des
garde-fous, borne posée sous ce que Claude Code remet entier à l'agent,
dont chaque partie a sa part : une partie qui dépasse la sienne perd des
lignes entières (l'état, d'abord ce qui se relit ailleurs, jamais ce qui
demande d'agir avant ; les autres, depuis leur fin), et la dernière ligne
dit laquelle, de combien, et comment lire le reste. Le budget du chantier
actif tient dans sa part : à sa taille permise, il n'est jamais coupé.

**Planifier.** Depuis le cadrage, l'agent écrit une spécification et une
architecture courtes dans la documentation du projet : chaque choix en
ADR, chaque question ouverte en demande (en questions de cadrage quand
votre intention manque, section 3). Le backlog a quatre formes d'entrée,
chacune son préfixe : un **besoin** (`B-`), un défaut à corriger ou une
fonction à ajouter, avec ce qui le satisfait (« Satisfait quand », un
résultat) ; une **tâche** (`T-`), un livrable qui sert un besoin, avec ce
qui la rend faite (« Fait quand », qu'un test vérifie ; une case qui
livre une demande posée, un relevé écrit ou une entrée de la mémoire
récrite se vérifie par ce qu'elle produit, que la case nomme : la
demande et votre réponse, le fichier du relevé, ce qu'en montre
`socle show`) ; un **lot**
(`L-`), les tâches qui touchent les mêmes fichiers, menées et relues
ensemble ; un **jalon** (`JA-`), les besoins qui servent un même but.
Chacune dit ce qu'elle attend (`après` : une autre entrée, ou une demande
jusqu'à sa réponse), et ses cases sont toutes cochées avant de la clore ;
l'agent la clôt alors d'un geste, `socle close`, qui pose son statut, sa
référence (par défaut, le commit qui la clôt) et son rangement.
Un besoin naît rangé, dans un jalon (`socle new need "…" --milestone
JA-NNNN`) ou dans la réserve, hors des jalons, avec sa raison et le lot
de son tri (`--reserve "<raison>"`) : l'agent trie à la clôture d'un lot
ceux que l'état dit à placer, sans raison ou sans tri depuis quinze lots
clos, et retrie toute la réserve avant de clore un jalon, chaque besoin
rejoignant un jalon à venir, gardé avec sa raison, ou proposé à
l'abandon dans une demande.
Il soumet chaque document en demande. Il suffit de le lui demander ;
l'état donne ensuite le prochain jalon, le prochain lot et l'avancement
de ses tâches, les tâches prêtes, et les besoins à découper en tâches ou
à fermer. La suite entière, d'un coup d'œil, se lit dans un terminal par
`python3 .socle/socle roadmap`, sur la page de chaque exécution de la CI, et
dans la conversation : demandez « la suite » à l'agent.

Elle a une seule forme, en quatre parties. **Maintenant** : chaque lot en
cours, marqué ▶, puis chaque besoin qu'il mène, avec ses premières tâches
ouvertes ; sans lot en cours, la première tâche prête, sous son besoin, avec le nombre des autres prêtes
de ce besoin. **Ensuite** : les jalons ouverts, dans leur
ordre d'exécution, numérotés, chacun avec ses besoins clos sur leur
total, entre des crochets de même largeur qui alignent les titres ; seul
le premier, l'étape suivante, est déplié en ses besoins : les clos
comptés sur une ligne ✓, puis ▶ servi par un lot en cours, · autre (`--all` les déplie tous). **Pour toi** : ce
qui vous revient, les gestes à faire et les demandes en attente ; une ligne
« Pour toi, plus tard » dit les gestes que vous ne pouvez pas encore faire, et
après quoi ils viendront. **En
réserve** : les besoins d'aucun jalon, comptés, et combien sont à placer. Une ligne « Attention : »
dit une entrée bloquée, ou deux lots dont l'ordre n'est pas déduit. Un titre se lit jusqu'à son premier deux-points. Dans le
terminal, chaque titre est suivi de son identifiant, une ligne passe à
la suivante sous sa colonne, à la largeur d'un téléphone, et aucune
demande n'est désignée par le sien. Par exemple, les identifiants écrits
ici `X-NNNN` :

```text
La suite de Fou — 27 novembre

Maintenant
 ▶ Finir l'adoption du socle (L-NNNN)
   besoin : L'adoption du socle (B-NNNN)
     reste : Passer CLAUDE.md dans
             AGENTS.md (T-NNNN)

Ensuite
1. [1/4] Embarquer le réseau N10 (JA-NNNN)
         ✓ 1 besoin clos
         · Mesurer N10 contre N8 (B-NNNN)
         · Embarquer N10 dans le
           binaire (B-NNNN)
         · Situer le moteur sur la liste
           CCRL (B-NNNN)
2. [0/3] Régler la recherche par SPSA (JA-NNNN)
3. [0/2] Accélérer la recherche (JA-NNNN)
4. [0/3] Nouvelle architecture de
         réseau (JA-NNNN)

Pour toi : Copier les données d'entraînement sur
           un disque dur (B-NNNN)
En réserve : 12 besoins, dont 2 prioritaires
```

Avec `--format markdown`, le même texte vient dans un bloc de code marqué
`diff`, qu'un téléphone fait défiler, quand il recoupe un bloc marqué
`text` à sa largeur : chaque entrée y tient sur sa ligne, sans coupure,
et les besoins d'un jalon y viennent à 3 espaces, sous le crochet de son
compte, au lieu de s'aligner sous son titre. C'est ainsi que la
conversation et le résumé de chaque exécution de la CI le donnent.
L'agent vous la donne telle quelle, sans que vous ayez à la réclamer :
la fin de tour refuse un message qui en recopie les étapes sous une
autre forme, sans sa ligne de titre (un compte `[1/4]` à côté d'un
identifiant, ou trois étapes nommées sur des lignes numérotées ; nommées
en prose, pour en discuter l'ordre, elles passent), et, après la clôture d'un lot par
`socle close`, une fois, celui qui ne la donne pas.

**Spécifications et cas d'essai.** Le projet déclare où vivent ses
spécifications (`[specs] paths` des garde-fous) : l'état vous signale
celle qu'aucune demande ne vous a soumise. Il déclare aussi ses fichiers
de cas (`[tests] case_paths`), des données où ses tests lisent leurs
résultats attendus : y ajouter un cas est libre, mais changer ou retirer
un cas existant exige votre validation, comme une valeur attendue écrite
dans un test.

**Prioriser.** Un besoin ou une tâche peut porter `priorité : haute` ou
`priorité : basse` ; la normale ne s'écrit pas, et une tâche prend celle
de son besoin. Le dire à l'agent suffit, et il ne change pas une priorité
que l'humain a donnée. Les tâches prêtes se rangent par priorité, et
celles de priorité basse restent à part :
l'agent ne les prend que s'ils sont commodes, et le dit en annonçant le
lot. Un jalon porte un rang, `rang : 1`, que vous posez : entre deux
jalons qu'aucun `après` n'ordonne, le plus petit passe d'abord, sans
bloquer l'autre. Deux jalons rangés par leur seul numéro, la feuille de
route le dit, et l'agent vous en demande l'ordre.

**Enchaîner.** Tant que rien ne revient à l'humain, l'agent enchaîne les
tâches prêtes sans attendre de message. Avant de s'y lancer, il annonce le
lot qu'il va traiter : l'arrêter ou le réorienter se fait d'un message.
À la fin du lot, il enchaîne le suivant si la session le permet (plus
bas, « L'enchaînement des sessions »), et s'arrête dès qu'une décision
revient à l'humain.
Un lot ouvert qui attend encore plus de tâches qu'une session n'en mène,
`[batches] max_tasks` des garde-fous (9 par défaut), l'état et le rappel
de fin de tour le disent, sans rien refuser : le couper en lots, ou en
faire un jalon, ses lots dessous. Baisser le seuil est libre ; le relever
exige une demande validée.

**Faire relire.** Avant de livrer un lot qui pose ou change un garde-fou
(un contrôle, un refus, un hook), un format que d'autres parties du
projet lisent, ou plus de 150 lignes de code et de tests, l'agent le fait
relire par un relecteur sans contexte, qui reçoit le dossier complet
(`python3 .socle/socle review`) et cherche à le prendre en défaut contre
le critère « Fait quand » des tâches du lot et, pour un garde-fou, son
modèle de menace, écrit avant le code : ce que le garde-fou arrête, ce
qu'il laisse passer. Un autre lot qui change du code ou un test, l'agent
le relit lui-même, son diff et les fichiers touchés, contre les critères
de ses tâches (`python3 .socle/socle review --short`, qui refuse un lot
qui touche un garde-fou), et son récap le dit. Une spécification, de la
documentation ou de la mémoire seules n'ont pas de revue : c'est vous
qui en jugez l'intention.
L'agent corrige dans le lot les constats bloquants (un critère contredit,
une régression, une perte de données, un contournement dans le modèle de
menace) ; il envoie au backlog, où vous les voyez, ceux qui sont
importants et ont été vus en usage réel, ou dont l'effet serait
irréversible, en tâche si leur correction est claire, en besoin sinon,
et écarte tous les autres, dont un cas imaginé et jamais vu, une légère
gêne ou un constat infondé ; un écarté revient s'il se voit. Son récap dit combien, et
pourquoi chacun est écarté.

**L'historique des revues.** L'agent garde, dans l'entrée de chaque lot,
ses passes de revue et leurs bloquants : une session neuve qui reprend le
lot y lit où en est sa revue.

**La revue de cap.** Le suivi du backlog dit si les tâches avancent, pas
si elles servent le but du projet. Tous les cinq lots clos, réglage
`[direction_review] every_batches` des garde-fous, l'état dit la revue de
cap due ; elle se tient aussi à la clôture d'un jalon, ou quand vous la
demandez. Un relecteur sans contexte reçoit son dossier
(`python3 .socle/socle direction`) : la fenêtre depuis la dernière revue,
ce qui a changé depuis dans le backlog (les entrées ouvertes et closes,
les besoins rouverts, les lots repoussés, la réserve), les fichiers où le
projet écrit son but, ses entrées propres, et les commandes du reste. Les
entrées propres sont des mesures du domaine du projet, la force d'un
moteur de jeu ou la précision d'un modèle, que son adaptateur déclare,
chacune une
commande qui lit des mesures déjà faites ou un fichier à lire (la
[spécification des adaptateurs](adapters/README.md), « Les entrées de la
revue de cap ») : seul l'humain les écrit, comme tout l'adaptateur. Il
juge si l'effort va vers ce but, et le fond : les boucles d'un lot à
l'autre, les angles morts, les améliorations que personne ne propose. Il
rend au plus trois suggestions, preuves à l'appui, que l'agent vérifie
puis vous donne : vous retenez ou écartez chacune, et rien n'entre au
backlog sans votre accord. L'entrée du journal de la revue porte le champ
`revue-de-cap`, d'où l'état compte les lots de la suivante. Baisser le
rythme est libre ; le relever exige une demande validée.

**Livrer.** Par défaut, l'agent fait tout sur une branche de
développement et garde une seule pull request ouverte, à laquelle chaque
lot fini s'ajoute : la fusionner quand on veut, une fois sa CI verte. Une
pull request par tâche, chacune à fusionner, se choisit aux questions de
départ, ou plus tard en le disant à l'agent, qui l'écrit en fait de la
mémoire.

**La fusion par l'agent.** Par défaut, c'est vous qui fusionnez la pull
request de l'agent : le hook lui refuse la fusion, comme les autres
actions externes. Pour qu'il fusionne lui-même la sienne, décommentez la
ligne `tools` que la section `[irreversible]` de la politique
(`.socle/policy.toml`) porte en commentaire : la liste des outils externes
que le moteur refuse, moins la fusion. Une politique posée avant cette
option ne l'a pas ; le diff de la politique, montré à la mise à jour qui
l'apporte, la donne. Seul l'humain écrit la politique, et approuve ce changement comme
tout changement protégé : l'agent ne s'en donne pas le droit. Il ne
fusionne alors qu'à quatre conditions : sa propre pull request
seulement, jamais celle d'une autre session ; la CI verte sur son commit
de tête, qu'il donne ; la revue du dernier lot faite et ses constats
traités ; aucune demande en attente sur son contenu. Après la fusion, il
vérifie les workflows qu'elle lance sur la branche par défaut (un
déploiement, une publication…), et son récap dit s'ils ont réussi. Il
fusionne par l'outil GitHub de sa session, ou, mieux, par `gh api -X
PUT repos/<propriétaire>/<dépôt>/pulls/<n>/merge -f sha=<sa tête>` : le
dépôt de l'origine, en toutes lettres, et le commit de tête de sa pull
request, qu'il a poussé, même s'il a commité le travail suivant depuis ;
GitHub ne fusionne alors que la pull request dont c'est la tête. En
session cloud, le hook le laisse aussi armer la fusion automatique de
GitHub, quand cette tête est encore son dernier commit, par `gh api -X PUT
repos/<propriétaire>/<dépôt>/pulls/<n>/ccr/auto_merge`, et la désarmer par
`-X DELETE`. `gh pr merge`, tout autre `PUT`, `PATCH` ou `DELETE` par
`gh api`, le push forcé et le push sur la branche par défaut restent
refusés, sauf la correction du titre et de la description d'une pull
request du dépôt, permise sous toute politique : `gh api -X PATCH
repos/<propriétaire>/<dépôt>/pulls/<n>`, avec les seuls champs `title` et
`body`. Sous cette politique, l'installeur autorise aussi cette seule
commande de fusion, pour ce dépôt, dans les réglages de Claude Code, dont le
mode automatique la redemanderait parfois à l'humain ; la politique changée
après l'installation, la mise à jour suivante l'ajoute ou la retire. Une
session cloud ne lit pas ces réglages : en mode automatique, le hook autorise
donc lui-même la fusion, à la place du juge de Claude Code, quand cette
commande est seule dans son appel, sous cette forme exacte, au plus suivie de
`-f merge_method=<méthode>`, et que GitHub dit finis et réussis tous les
contrôles du commit. Au moindre doute, un contrôle en cours, sauté ou
illisible, il se tait, et Claude Code juge comme sans lui. Ni la revue ni les
demandes en attente ne se vérifient là : l'agent en répond. La ligne
fige la liste : un outil que le moteur ajoutera à la sienne n'est pas refusé au
projet tant que vous ne l'avez pas recopié dans la ligne, ce que dira la
note de version qui l'ajoute. Retirer la ligne rend la fusion à
l'humain.

**L'enchaînement des sessions.** La session est l'unité de budget : à la
fin d'un lot, l'agent enchaîne le suivant si son coût estimé tient dans
ce qui reste de la fenêtre de cinq heures et de la semaine, et si
changer de session ne paie pas encore : une session neuve relit moins de
contexte à chaque appel, mais sa reprise et la passation coûtent environ
5 millions de jetons relus. L'agent compare, sur la taille estimée du
lot suivant, ce que le contexte de sa conversation, lu dans la
transcription de la session, lui ferait relire de plus (le skill
`socle-batch`, « La consommation ») ; deux lots au plus sans message de
votre part. Sinon, comme près d'une limite d'usage ou avant une longue
attente, il range, puis passe la main à une session neuve, selon l'un de
deux modes. Par
défaut, en session cloud de Claude Code, la **session programmée** : il
crée lui-même la session suivante, qui paraît aussitôt dans votre liste
de sessions avec son titre et son heure de départ, et programme son
prompt ; jamais si le coût de son lot ne tient pas dans ce qui reste de
la fenêtre de cinq heures, ni sur une semaine à 75 % : elle attend alors
la remise à zéro. Ce plafond de la semaine se règle dans la politique
(`[handoff] week_ceiling`) ; à 100, la semaine ne borne pas, si vous
changez vous-même de compte quand le quota manque. Cette heure, la commande qui écrit la passation la
calcule elle-même, sur l'utilisation des deux fenêtres que l'agent lit
dans Claude Code et le coût mesuré des derniers lots : l'agent inscrit
l'utilisation de chaque fenêtre au départ et à la clôture d'un lot
(`socle start`, `socle close`), et note au journal ce qu'il a coûté ; la
passation dit sur quels chiffres elle part. Une heure que vous lui demandez
(« après la remise à zéro ») s'écrit telle quelle à la place de la sienne. La chaîne s'arrête sans
vous, et le récap vous dit de demander la reprise, quand rien n'avance
sans vous (une décision vous revient, par exemple), après
deux lots menés sans message de votre part, ou si Claude Code refuse de
créer la session. Une session qui finit son tour en attendant votre
réponse prépare d'abord sa passation : vous répondez dans la session
même, ou dans une session neuve, en y écrivant « reprends » puis votre
réponse. Le **prompt à copier** : vous ouvrez une session neuve
quand vous voulez, d'un compte comme d'un autre, et y demandez la
reprise : « reprends », « continue », ou tout autre message qui le dise ;
c'est le mode de qui a plusieurs comptes ou veut garder la main. Pour changer de mode, dites-le à l'agent (« passe au prompt à
copier », « reprends la session programmée ») : il l'écrit dans les
consignes, et passer au prompt à copier annule ce qui est programmé, en vous
donnant le lien de chaque session annulée. Pour demander l'autre mode une
seule fois, dites « manuel » ou « auto », et votre mode ne change pas :
« manuel » annule la session programmée, dont la passation se reprend telle
quelle, depuis un autre compte par exemple ; « auto » fait enchaîner les
sessions jusqu'à votre prochain message, deux lots au plus. Pour arrêter
vous-même une session programmée : écrire « arrête » dans la session qui
l'a programmée, ou supprimer sa tâche de la liste des tâches programmées
de votre compte et archiver la session. Dans les deux modes, l'agent
écrit sa passation dans la mémoire (`python3 .socle/socle handoff write`),
la commite et la pousse, avant toute fusion : quand il fusionne
lui-même sa pull request, la passation en est le dernier commit, et rien
ne se pousse après, si bien qu'aucune branche de session ne vous reste à
supprimer ; la session neuve la trouve et juge sa garde
(`python3 .socle/socle handoff check`) : elle ne travaille pas si
quelqu'un a poussé sur sa branche depuis, si une autre session a écrit la
mémoire du projet depuis, ou si une autre l'a déjà reprise, et le dit ;
sans passation, elle le dit aussi. Une mise à jour du socle, ou un autre
travail, déjà fusionnée dans la branche par défaut sans toucher au lot de
la passation, ne l'arrête pas : elle la fusionne d'abord dans sa branche.
Acceptée, elle continue la pull request ouverte de sa branche, qui
devient la sienne : elle la fusionne si la politique le permet à
l'agent ; sinon, vous la fusionnez.

Le même calcul vaut au début d'un tour qui reprend un lot ouvert sur
votre message, en déduisant ce qu'une session neuve relirait pour finir
le lot : les fichiers que le lot a déjà lus, elle les relirait aussi. La
fin de tour vous dit la taille du contexte dès qu'un tour de travail y
coûte plus que dans une session neuve, et le dit une fois à l'agent.
Un lot mené sans vous tient en un seul tour : au-delà du même seuil, le
hook avant commit le redit à l'agent à chaque commit, sans rien refuser.
Le contexte se lit dans la transcription : `get_session` le donne en
retard.

En session cloud, le nom de chaque session dit ce que vous avez à y
faire : `<statut> <JJ/MM HHhMM> · <dépôt> · <lot> · <sujet>`, l'heure de
son départ à la vôtre (`[sessions] timezone` des garde-fous, que l'agent
règle), et l'un de quatre statuts : ⏳ programmée, pas encore partie ;
▶️ le travail continue sans vous ; ✋ rien ne repart sans vous, une
décision, une action ou un blocage que le sujet nomme ; ✅ terminée,
suivi de « → <heure> » quand une suite est programmée. L'agent le pose à
la fin de chaque tour qui agit (`python3 .socle/socle session-title`).
Une session réveillée par sa passation programmée archive les sessions
terminées qui l'ont précédée dans la chaîne : votre liste garde la
session finie juste avant une session programmée. Quand vous demandez
vous-même la reprise (« reprends »), la session neuve archive la chaîne
qui a écrit la passation, celle qui attendait votre geste comprise. Une
session qui a passé la main s'archive aussi quand la plateforme lui prête
du travail non poussé, ou quand elle attend encore une CI ou un rappel,
que la suivante reprend ; un tour ou un calcul qui y tourne encore la
garde jusqu'à sa fin. Dans
les deux cas, elle archive ensuite les autres sessions finies du projet,
même si une question vous y attendait : la session qui reprend vous la
redonne. Une session que vous ouvrez sans passation à reprendre, en y
collant un compte rendu par exemple, archive elle aussi les sessions
terminées du projet, à son premier tour qui agit ; elle laisse celles où
une réponse de votre part est attendue.

Un prototype qu'on ne compte pas fusionner se fait sur une branche
jetable, nommée `proto/…` (ou d'un autre préfixe déclaré dans
`[branches] disposable` des garde-fous). La CI du socle ne la juge pas aux
envois, et les références mortes (liens, identifiants, chemins cités) d'un
fichier qu'elle ajoute n'y sont qu'un avertissement ; les autres contrôles
avant commit et ceux de la session de l'agent restent. Jetée, elle ne laisse rien dans la branche
par défaut ; poussée, sa suppression sur GitHub vous revient, et l'état
la liste parmi les branches à examiner après une semaine sans activité.
Fusionnée, elle passe par une pull request, dont la CI la juge en entier.

Chaque intervention de l'agent qui a agi se termine par deux lignes :

- **« Pour toi : »** — ce qui revient à l'humain : une demande à lire, une
  action à faire, ou rien ;
- **« Ensuite : »** — la suite prévue, et ce que l'agent attend.

Chaque point de « Pour toi » se comprend seul : ce que c'est, pourquoi,
et ce que change votre réponse. L'agent écrit ses deux lignes en texte :
une ligne dans un bloc de code ne compte pas, et une sortie qu'il y
colle, comme la suite du projet et sa propre ligne « Pour toi : », ne
tient pas lieu de récap.

À tout moment, `python3 .socle/socle state` donne l'état du projet : le
commit, la CI, le backlog et ce qui vient ensuite (le prochain jalon, le
prochain lot, les tâches prêtes), les demandes en attente, ce qui revient à l'humain. La mémoire se lit dans `memory/`.

Une procédure du projet qui revient, l'agent l'écrit en skill dans
`.claude/skills/`, avec une entrée au journal : il la charge ensuite à la
demande au lieu de la reconstituer. Ses skills sont contrôlés comme le
reste ; ceux du socle, posés par l'installeur, sont protégés.

## 3. Répondre à l'agent

**Une demande.** Quand une décision revient à l'humain (relâcher un seuil,
supprimer un test, une décision coûteuse à défaire, une action
irréversible), l'agent écrit une demande et en donne le lien. Elle se lit
seule, même après des semaines loin du projet : son contexte commence par
le projet, le chantier en cours et la question. Une demande longue, au-delà
de la moitié de son budget, l'agent qui a des sous-agents la fait relire
à froid, par l'un d'eux qui n'a que son texte, avant de vous la poser, et
son récap en donne le bilan. Elle se termine par
la liste des réponses possibles. Répondre dans la
conversation ; l'agent consigne la réponse mot pour mot.

- Les réponses de base sont les mêmes dans toute demande : `valider` (la
  recommandation), `refuser`, `contexte-insuffisant` ; une demande de choix
  y ajoute ses options.
- `valider` est la seule réponse qui autorise un geste réservé à l'humain.
- Un test qu'elle nomme, supprimé ou dont la valeur attendue change, un
  fichier protégé qu'elle cite, ou un garde-fou assoupli dont elle cite la
  clé, peut précéder votre réponse : si la branche par défaut
  exige la CI du socle, il se commite et se pousse sous la demande poussée
  telle quelle, la CI le refusant jusqu'à votre réponse, et vous le lisez
  dans la pull request ; sinon, il l'attend dans l'arbre de l'agent.
- `contexte-insuffisant` renvoie la demande à l'agent, qui la réécrit.
- Depuis un terminal :
  `python3 .socle/socle answer D-NNNN <réponse> --text "<texte>"`.

**Une question en séance.** Une question courte, que l'agent pose dans
le texte de sa réponse, se répond dans la conversation ; l'agent la
consigne aussitôt, mot pour mot, comme une demande. Ce qui demande du
contexte, approuver un document compris, arrive en demande, avec son
lien ; jamais dans le widget de questions de l'agent, que le hook refuse.
Ce que vous décidez de vous-même, sans qu'il l'ait demandé (une règle, une
interdiction, « supprime ce test »), il le consigne de même, votre texte
exact, sans question ni réponse à choisir (`socle decision --unprompted`) :
la décision vaut validée pour ce qu'elle nomme.

**Une consigne durable.** Une règle, une préférence ou une interdiction qui
vaut au-delà du tour, l'agent l'écrit aussitôt dans les consignes
(`memory/directives.md`, par `socle new directive`) : une ligne de résumé,
que chaque session reçoit au démarrage, votre texte exact, qui ne change
jamais, et sa source au journal. Avant de s'appuyer sur une consigne, il en
relit le texte exact (`socle show C-NNNN`), et toute citation d'une
consigne dans la mémoire le prouve par son empreinte. Pour en lever une,
dites-le : l'agent consigne votre parole en séance, puis note la consigne
« levée », avec la décision qui la lève (`levée-par`) ; seule votre parole
la lève, et `socle archive` la range ensuite dans le journal. Une consigne
que vous changez en devient une nouvelle, et votre parole lève l'ancienne.
Une décision sur le projet s'écrit en décision, une attente en besoin
`bloqué` (skill `socle-request`) : rangée en consigne, elle pèserait sur
chaque démarrage, et ne se lèverait que par une parole de plus. De même ce
que vous dites « pour cette session » : l'agent le tient jusqu'à sa fin, au
chantier actif, puis le retire ; seul le journal le garde.

**La question d'intention.** Quand la conception d'un besoin n'est pas
tranchée, l'agent vous pose d'abord, dans la conversation, en quelques
lignes, le besoin tel qu'il le comprend, le choix qui reste et sa
recommandation. Il consigne votre réponse, puis écrit la spécification et
le code dans le même lot, la spécification d'abord ; ce qui reste coûteux
à défaire vous arrive ensuite en demande, courte.

**Des questions de cadrage.** Quand votre intention manque sur plusieurs
points, l'agent pose des questions ouvertes, chacune avec son hypothèse,
dans une demande dont il donne le lien. Y répondre librement, en un ou
plusieurs messages (`reponses`), ou `valider` ses hypothèses : il
consigne le texte tel quel, puis écrit la spécification qui en découle. Lui dire « pose-moi tes questions sur ce
besoin » suffit à en demander.

## 4. Les gestes occasionnels

**Approuver ses propres changements protégés.** La politique, les seuils,
l'adaptateur, les hooks et la CI sont protégés : un commit qui les change
sans validation est refusé. Quand le changement vient de l'humain :
`python3 .socle/socle approve --text "<raison>"`, puis commiter. Cette
commande est réservée à l'humain. L'agent, lui, n'écrit jamais dans un
fichier protégé, sauf pour le remettre à son état du dernier commit quand
il l'a changé par erreur, hors des réglages de Claude Code, que
l'humain garde pour lui : `git restore --source=HEAD --staged
--worktree -- <chemin>` ou `git checkout HEAD -- <chemin>`, chaque chemin
écrit en toutes lettres, ou `rm <chemin>` pour un fichier apparu sous un
chemin protégé que git ne suit pas. Le reste lui est refusé : un autre
commit, avec ou sans `--`, un dossier entier, un motif ou une variable du
shell, des chemins lus dans un fichier, une variable ou un préfixe devant
`git`, une redirection vers un autre fichier protégé, et un fichier que
cite, lui ou son dossier, une demande validée dont ce qu'elle approuve
n'est pas commité, ou en attente et déjà poussée, sur n'importe quelle
branche : jamais poussée, vous n'avez pas pu la lire, et l'agent peut
défaire ce qu'elle cite, comme une mise à jour qui ne part pas, sauf dans
un dépôt sans branche distante connue. Pour
corriger une demande dont les fichiers sont déjà commités sans être
poussés, il défait ce commit (`git reset --soft HEAD~1`, puis `git restore
--staged .`, qui ne touche que l'index), corrige et pousse la demande,
puis recommite les fichiers. Un dossier qui n'est qu'un mot d'un
texte recopié entre accents graves, une valeur attendue ou une sortie,
n'y est pas cité. Le risque accepté : effacer une
modification de l'humain dans l'arbre de travail qu'il n'a ni commitée ni
soumise par une demande. Un chemin que le shell écrit, le hook le
développe, au mieux, comme le shell (variables, motifs, accolades, `~`,
`cd`, `pushd`), depuis le dossier courant de l'agent, en supposant qu'un
sous-shell, une substitution ou un pipeline ne transmettent rien à la
suite. Un chemin qu'il ne sait pas développer (une variable qu'il ne
connaît pas, `$(…)`) est refusé si le dossier qu'écrit en toutes lettres
la part qui le précède, remonté des `..` qui le suivent, est dans le
projet ou le contient : l'écrire en toutes lettres, ou sous un dossier
hors du projet (`/tmp/…`). Une commande qu'il ne sait pas juger (plus de
10 000 caractères hors du corps de ses heredocs, plus de 32 parenthèses
ou accolades ouvertes à la fois, un jugement qui plante ou passe
5 secondes) est refusée si elle peut écrire : la découper. Le script d'un
`python3 -c`, et celui qu'un heredoc donne à python (`python3 - <<'EOF'`),
se jugent par les fichiers protégés qu'ils citent en toutes lettres ou
que nomment les arguments qui les suivent, s'ils les lisent (`sys.argv`),
et un tel argument qu'il ne sait pas développer (`"$X"`), comme un chemin
écrit ; un script que python lit d'un fichier ne se juge pas. Il refuse
aussi la suppression d'un dossier qui contient le projet (`rm -rf ..`, un
`mv`, un `git clean` ou un `find` qui supprime depuis un tel dossier, ou
qui en donne la liste à `xargs rm` (`find .. -maxdepth 0 | xargs rm
-rf`), la
destination d'un `rsync --delete`, les sources d'un `rsync
--remove-source-files`, le chemin d'un `git worktree remove`, un `python3
-c` ou le script d'un heredoc qui le passent en toutes lettres à
`shutil.rmtree`), celle du projet
lui-même par ces autres programmes (un sous-agent qui retire son propre
worktree, `git worktree remove .`, ou par la fin de son chemin, que git
cherche d'abord parmi ses worktrees : `git worktree remove agent-x`), et
celle du projet par un `find` qui
part de sa racine sans qu'un filtre de nom ou de chemin garde ce qu'il
supprime (`find . -delete`, `find . -type f -delete`, `find . -delete
-name '*.pyc'`, dont le filtre vient après l'action) ; un dossier voisin
du projet, et un dossier du projet, restent libres (l'orchestrateur, à la
racine, retire le worktree d'un sous-agent). Un `git push` se juge de même
sur ses arguments développés : `F=--force; git push $F origin x` est un
push forcé, et un argument qu'il ne sait pas développer (une variable
qu'il ne connaît pas, une substitution, les arguments d'une fonction) est
refusé : écrire la branche en toutes lettres. Trois substitutions font
exception, `$(git branch --show-current)`, `$(git rev-parse --abbrev-ref
HEAD)` et `$(git symbolic-ref --short HEAD)`, nues, entre guillemets,
entre accents graves ou passées par une variable : elles valent la
branche courante, que le push vise alors (`git push -u origin "$(git
branch --show-current)"` passe depuis une branche de travail, et est
refusé depuis la branche par défaut), sauf si la même commande change de
dossier, de dépôt ou de branche avant le push (`cd`, `git -C`, `git
checkout`, `git switch`).

**Ce que juge le hook de l'agent.** Le hook de l'agent arrête les erreurs
d'un agent coopératif avant qu'elles agissent. Il juge les formes du shell
qu'un agent écrit dans son travail, pour tout effet ; pour ce que rien ne
rattrape ensuite (supprimer le projet ou un dossier qui le contient, une
action externe irréversible), il refuse aussi ce qu'il ne sait pas lire.
Un agent coopératif ne cherche pas à contourner ses garde-fous.

Le hook ne modélise pas tout bash : une écriture d'un fichier protégé
sous une forme qu'on n'écrit que pour contourner (un `eval`, `IFS`, un
chemin construit au vol dans un autre langage) est hors de son modèle,
comme des formes qui lui échappent (une part inconnue qui vaut elle-même
`..`, une option posée par le profil du shell, une variable que Claude
Code ne pose que pour ses hooks…) ; la garantie est alors le contrôle
des fichiers protégés, à la fin du tour, au commit et dans la CI.

**Faire ce que l'agent ne peut pas faire.** Pousser sur la branche par
défaut, publier, régler un service, supprimer une branche distante, poser
une étiquette (en session cloud, l'agent ne pousse que sa propre branche) : l'agent l'inscrit au backlog avec son
mode d'emploi, et l'état le liste dans « ce qui revient à l'humain ».
Supprimer la branche distante d'un travail non fusionné ne remet pas sa
plage à neuf : le hook avant envoi du clone qui l'a poussée juge la suite
depuis le dernier commit qu'il y a poussé.

**Commiter soi-même.** Les mêmes contrôles s'appliquent : une fonction
publique ajoutée est nommée par un test, ou dispensée dans le message du
commit (`Dispense-test: f — <raison>`) ; un correctif apporte un test qui
échoue sur le commit précédent.

**Ce que jugent les hooks git.** Le hook avant commit juge chaque `git
commit` ; commit-msg, son message. `git revert`, `git cherry-pick` et
`git merge` ne lancent pas le hook avant commit :
pour un commit d'agent, prepare-commit-msg rend le même jugement, puis,
sauf pour `git merge`, que git fait suivre de commit-msg, celui de son
message ; refusé, le commit laisse ses changements dans l'index, et `git
commit` le reprend. Un commit de fusion se juge contre la base qu'il aura
une fois fait. Pendant un `git rebase`, prepare-commit-msg ne juge rien,
et `git am` ne lance aucun de ces hooks : leurs commits se jugent au push, par le hook avant envoi, qui
juge la plage qui part, puis en CI. Chacun juge avec les garde-fous et les
adaptateurs de ce qu'il juge, l'index ou le commit qui part, et non avec ceux que le dossier
de travail garde sans les commiter. Les commits de l'humain ne passent
que par les hooks que git lance.

**Mesurer ce qu'une session a coûté.** Quand une session de Claude Code
a vidé ses limites d'usage plus vite que prévu, ou avant de changer la
façon de mener un lot : `python3 .socle/socle consumption` lit les
transcriptions que Claude Code tient pour le projet (sous
~/.claude/projects/, un dossier par projet ; un autre dossier se donne
en argument), et dit ce que la session a coûté, par jour et par modèle,
la conversation principale et les sous-agents à part, et ce qui l'a
fait coûter : la taille du contexte relu à chaque appel, les reprises
après une pause, les compactages, et ce que le socle y injecte.
`--session <id>` garde une session (le nom de son fichier `.jsonl`),
`--day AAAA-MM-JJ` un jour. Le coût est pondéré au tarif public, une
hypothèse que des options changent ; des relevés de la fenêtre de cinq
heures, donnés par `--point INSTANT,PART`, disent ce que vaut un point
de la limite. Le rapport ne porte que des agrégats, jamais un texte de
la conversation. Sous un autre agent que Claude Code, la commande ne
trouve rien à lire.

**Savoir s'il faut mettre à jour.** Le numéro de la version le dit : le
dernier chiffre monte pour des corrections qui ne demandent rien, et peuvent
attendre ; le deuxième, quand la mise à jour vaut la peine ou demande un
geste. Au démarrage d'une session, l'état lit les versions publiées ; quand
l'une d'elles vaut la peine, l'agent vous le dit en une ligne, et ne la pose
que si vous le demandez : « mets à jour le socle ». Rien ne s'affiche à jour,
sans réseau, ou dans un projet dont l'origine n'est pas en ligne. La version
d'un projet se lit dans `.socle/engine.lock`, sur GitHub aussi.

**Mettre à jour le socle.** Relancer la commande d'installation depuis un
clone à jour du moteur (`git clone --depth 1
https://github.com/theodubus/socle /tmp/socle`). Les fichiers du projet ne sont jamais écrasés ; le
diff de la politique est montré, en une ligne quand chacune de ses lignes
était déjà dans son diff au gabarit de la copie remplacée, montré à la
mise à jour précédente (les lignes que l'humain a écrites exprès). Entre ce qu'il a posé et l'audit,
l'installeur imprime les [notes de version](CHANGES.md) que la copie du
moteur du projet n'avait pas, toutes si elle n'en avait aucune : ce que
chaque changement fait au projet, et ce que l'agent doit faire. Il
n'imprime en entier que celles qui demandent quelque chose ; de celles
dont « À faire » est « rien », le titre seul, leur texte restant dans le
fichier qu'il nomme. Le message
de commit qu'il propose nomme leurs identifiants, pour l'agent qui n'a pas
vu passer la mise à jour. Le hook de l'agent refuse l'installeur visé
sur un projet équipé dans un autre mode que celui de son verrou, ou sur
une cible écrite par une variable : la mise à jour garde le mode, et sa
cible s'écrit en toutes lettres. Seule exception, une copie d'un adaptateur
maintenu que le projet n'a pas adaptée se rafraîchit ; une copie adaptée se
garde, et l'installeur dit quand son adaptateur maintenu a changé : l'agent
propose alors d'y reporter les corrections, par une demande. Approuver ensuite les fichiers protégés
changés (`socle approve`), puis commiter. En session cloud, sans terminal,
l'agent pose une demande qui cite chaque fichier protégé changé avec son
empreinte (`socle new request "<décision>" --protected` les y écrit), et
l'humain la valide dans la conversation ; chaque fichier y
tient sur une ligne, son chemin et son empreinte sans rien d'autre, que le
budget de la demande ne compte pas. Un fichier protégé que l'humain a
commité lui-même sur une branche à lui, depuis l'éditeur web de GitHub par
exemple, se demande avant la fusion de cette branche, à son empreinte
là-bas : `--protected --from origin/<branche>`. Poussée seule d'abord, la demande est
jugée par la CI avec le moteur d'avant, qui peut encore compter ces lignes
et la refuser : ce refus cesse une fois les fichiers protégés commités,
avec le moteur nouveau. Si la branche par
défaut exige la CI du socle, l'agent commite et pousse ces fichiers dès la
demande poussée : la CI reste rouge jusqu'à la validation, et l'humain les
lit dans la pull request avant de répondre. Un garde-fou que la mise à jour
oblige à assouplir, un budget par exemple, part de même si la demande cite
sa clé. Le dépôt public du
moteur se clone sans être ajouté à la session. Une mise à jour garde les
garde-fous du projet tels quels, et nomme les réglages apparus depuis dans
le gabarit : l'agent y déclare ceux qui servent au projet, comme ses
spécifications et ses fichiers de cas (section 2), une fois le moteur
nouveau commité. Avant, la CI juge avec l'ancien moteur, qui ne les connaît
pas et les compte pour un assouplissement. Si la section du socle, qui se
régénère, fait dépasser à `AGENTS.md` son budget, l'installeur le dit :
resserrer la partie propre au projet, ou relever le budget par une demande
validée, puisque le relever assouplit un garde-fou.

Le skill `socle-update` mène la mise à jour, du clone à la pull
request : il suffit de dire à l'agent « mets à jour le
socle ». Une copie du moteur qui n'a pas encore ce skill le lit dans le
clone du socle :

```text
Mets à jour le socle de ce dépôt : clone son dépôt public sans l'ajouter à la session (git clone --depth 1 https://github.com/theodubus/socle /tmp/socle), puis lis /tmp/socle/socle/templates/skills/socle-update/SKILL.md et suis-le.
```

**Signaler un défaut du socle.** Ce que le socle fait mal dans votre projet,
l'agent le note dans le backlog dès qu'il le voit (`python3 .socle/socle new
defect "…"`), ou quand vous le lui dites. À la fin du lot ou d'une mise à
jour, tout de suite si le défaut bloque, il vous donne sous « Pour toi » un
seul lien, qui ouvre une issue déjà remplie dans le dépôt où le socle se
corrige : relisez-la, elle est publique, et envoyez-la. Vous n'avez pas à le
lui dire : ce dépôt marque chaque défaut reçu, et l'agent le voit ; d'ici
là, l'état redonne le lien à chaque session. Dites-le-lui seulement si le
défaut tenait en plusieurs liens, si votre projet n'est pas en ligne ou si
son nom est privé. Un nom de la liste privée du projet n'entre dans aucun lien. Si rien n'a
gêné, il n'y a rien à transmettre.

**Remplacer l'adaptateur.** L'adaptateur principal, `.socle/adapter.toml`,
est protégé. Relancé sur un projet équipé avec `--adapter <fichier.toml>`
de son langage et d'un autre texte, l'installeur le garde, et dit chaque
fichier protégé que le remplacement changera, l'adaptateur et les
workflows du socle qui s'en génèrent, avec son empreinte nouvelle.
L'agent pose une demande qui cite chacun sur sa ligne et donne à lire le
fichier, commité avec elle ou recopié ; vous la validez dans la
conversation. Relancé ensuite depuis le projet avec le même `--adapter`
(`python3 .socle/socle install --target . --adapter <fichier.toml>` : le
même moteur, donc les mêmes empreintes), l'installeur trouve la demande
validée qui cite son chemin et l'empreinte du fichier, et le remplace ;
la fin de tour, le commit et la CI le reconnaissent sous elle. L'agent
n'écrit aucun fichier protégé, et la CI ne rougit pas entre deux gestes.
Une copie d'un autre langage, `.socle/adapters/<nom>.toml`, se remplace
autrement : vous la retirez, puis l'agent relance l'installeur.

**Garder un nom privé hors du code.** Dans un dépôt privé dont le code peut
devenir public, donner à l'agent les noms à ne jamais y écrire (un client,
un nom de code) : il les ajoute à `.socle/private-terms.txt`, et les
contrôles refusent un fichier qui en contient un. La mémoire peut les citer.
En retirer un vous revient. Dans un dépôt public, cette liste publierait
elle-même ces noms. Un projet à copie publique (ci-dessous) dit ce qui part :
la liste ne juge alors que cela.

**Une copie publique pour la CI d'un projet privé.** GitHub compte les minutes
de CI d'un dépôt privé (2 000 par mois sur un compte gratuit, pour tous ses
dépôts privés), pas celles d'un dépôt public. Quand elles ne suffisent pas, le
projet peut rester privé, mémoire et historique compris, et faire tourner ses
tests dans un dépôt public qui ne reçoit que son code. À choisir si ce code
peut être lu par tous ; un dépôt privé dont la CI tient dans ses minutes n'y
gagne rien.

- *Ce qui part* : les fichiers que nomme la liste de la politique, le moteur du
  socle et les adaptateurs, à chaque push, en un commit sans historique,
  d'auteur et de message fixes. Tout le reste reste, un dossier nouveau
  compris. Rien ne part tant que vous n'avez pas approuvé la politique telle
  qu'elle est ; la changer redemande votre accord.
- *Ce qui ne part jamais*, même nommé : la mémoire, les instructions de
  l'agent, la politique, les workflows. Une clé reconnaissable ou un nom de la
  liste privée arrête la copie, comme un fichier qui ne se relit pas.
- *Ce que tout le monde lit* : ce code, et le journal des tests, avec ce qu'ils
  impriment. Un contenu privé écrit dans un fichier de code partirait avec lui,
  et ce qui a été lu ne se reprend pas : le hook avant envoi dit chaque fichier
  qui part pour la première fois. D'un fichier binaire (une image, un son), rien
  ne cherche les noms privés.
- *Ce qui y tourne* : les étapes de l'adaptateur, et rien d'autre. Un test
  qu'il désigne et que la liste oublie arrête la copie : aucune CI ne le
  lancerait plus. Des tests qu'un autre workflow du projet lance restent dans le
  dépôt privé, avec leurs minutes.
- *Ce que cela coûte* : une à deux minutes privées par push, pour les
  contrôles. Le balayage de mutation, trop long, ne se planifie plus. La copie
  part de la CI du dépôt privé : minutes épuisées, ou paiement refusé, elle ne
  part plus. La page de facturation dit lequel
  (https://github.com/settings/billing).
- *Au quotidien* : rien ne change. L'agent lit le verdict des deux moitiés par
  `python3 .socle/socle public-copy result --wait` ; la page de la pull request
  ne montre que les contrôles, pas les tests.

L'agent mène la mise en place ; trois gestes vous reviennent, un par un :

1. Créer le dépôt public, vide, sans README : https://github.com/new
2. Lui donner la liste de ce qui part. Il l'écrit dans la politique par
   l'installeur, vous montre chaque fichier concerné, et vous validez dans la
   conversation :

```sh
python3 .socle/socle install --target . --public-copy <propriétaire>/<nom> --public-copy-paths "src/**,tests/**"
python3 .socle/socle public-copy files
```

3. Créer une clé, sur un ordinateur, que l'agent ne voit jamais :

```sh
ssh-keygen -t ed25519 -N "" -C "socle, copie publique" -f socle-copie
```

   Le contenu de `socle-copie.pub` se colle dans les clés de déploiement du
   dépôt **public** (`https://github.com/<propriétaire>/<nom>/settings/keys/new`),
   « Allow write access » coché. Celui de `socle-copie` se colle dans les
   secrets du dépôt **privé**
   (`https://github.com/<propriétaire>/<projet>/settings/secrets/actions/new`),
   sous le nom `SOCLE_PUBLIC_COPY_KEY`. Puis effacer les deux fichiers. Cette
   clé n'ouvre que la copie.

Le premier push le vérifie : sans clé, ou avec une clé en lecture seule, la CI
échoue et le dit. Pour arrêter : retirer la section `[public_copy]` de la
politique, relancer l'installeur, puis supprimer le dépôt public et le secret
du dépôt privé.

## Quand un contrôle refuse

Chaque refus dit ce qu'il a vu et comment en sortir. La plupart s'adressent
à l'agent, qui corrige seul. Ceux qui concernent l'humain :

| Refus | Signification | Que faire |
| --- | --- | --- |
| `protege.fichiers` | un fichier protégé a changé sans validation | changement de l'humain : `socle approve` ; de l'agent : il doit le demander |
| `cliquet.garde-fous` | un seuil a été relâché | le rétablir, ou valider une demande qui le cite |
| `tests.attendus` | une valeur attendue a changé, dans un test ou un fichier de cas, ou un test a disparu | valider une demande qui nomme le test ou cite le fichier de cas, ou rétablir |
| `tests.code-teste` | une fonction publique sans test | écrire le test, ou `Dispense-test:` dans le commit |
| `tests.regression` | un correctif sans test qui le prouve | pas encore poussé, l'agent refait le commit : le hook avant envoi le lui dit à temps ; déjà poussé, valider une demande qui nomme le commit |
| `docs.correspondance` | du code a changé sans sa documentation | mettre la documentation à jour, ou `Dispense-doc:` dans le commit |
| `mutation.vivante` | le balayage hebdomadaire ne tourne plus | le réactiver dans l'onglet Actions de GitHub |
| `prive.fuites` | un nom de la liste privée est entré dans un fichier qui peut devenir public | l'agent reformule ; vous seul retirez un nom de la liste |
| `copie.perimetre`, `copie.fuites`, `copie.envoi` | rien n'est parti dans la copie publique : la politique n'est pas approuvée telle qu'elle est, sa liste couvre ce qui reste privé ou oublie un test, un fichier porte un secret ou un nom privé, ou la clé manque | l'agent corrige le fichier ; la liste, votre accord et la clé vous reviennent |
| `prive.mode-retire` | le projet garde une mémoire privée d'une version d'avant, que le socle ne lit plus | choisir avec l'agent : la garder en restant à la version 0.3.2, ou s'en passer |

## Référence

### La politique d'autonomie

`.socle/policy.toml`, modifiée par l'humain seul :

1. Assouplir un garde-fou exige une demande validée ; le durcir est libre.
2. Supprimer un test ou changer une valeur attendue, dans un test ou un
   fichier de cas, exige une demande validée.
3. L'agent prend les décisions réversibles et mesurables ; il demande
   celles qui sont coûteuses à défaire.
4. Une action irréversible ou externe est toujours demandée, hors la
   fusion de sa pull request quand la politique la permet (« La fusion
   par l'agent »).
5. La mémoire est en ajout seul.
6. Un défaut voisin du travail en cours va au backlog.
7. Après trois échecs de suite, l'agent s'arrête et écrit une demande.
8. L'agent ne devine jamais une validation : il attend la réponse.

### Les commandes

| Pour l'humain | |
| --- | --- |
| `help` | ce guide |
| `install` | installer ou mettre à jour le socle |
| `init` | décrire le projet |
| `state` | l'état du projet |
| `roadmap` | la suite du projet : maintenant, les étapes qui suivent, ce qui vous revient |
| `consumption` | ce qu'une session de Claude Code a coûté, et ce qui l'a fait coûter |
| `answer`, `decision` | répondre à une demande, consigner une décision en séance |
| `approve` | approuver ses propres changements protégés |

Les autres commandes servent à l'agent et aux hooks ; `python3 .socle/socle
--help` les liste toutes, et `python3 .socle/socle checks` liste les
contrôles.

### Les seuils

`.socle/guardrails.toml` porte les seuils des contrôles : budgets de taille
de la mémoire, plafonds de mutation, correspondances entre code et
documentation, fichiers tiers (ceux d'un outil installé dans le projet),
fichiers de cas et spécifications du projet. Les durcir est
libre ; les relâcher exige une demande validée.

**La durée des étapes.** Chaque vérification qui lance une étape de
l'adaptateur (`verify`, `verify --fast`, la CI) imprime sa durée au bout
de sa ligne, puis le total. Celui des étapes rapides a un seuil,
`[verify] fast_max_seconds`, 300 secondes par défaut : au-delà de cinq
minutes d'attente, un sous-agent perd le cache de sa conversation. Quand
un passage les lance toutes et qu'elles passent (`verify --fast`, la fin
de tour, le hook avant envoi), il garde leur total et la plus longue dans
un fichier local, sous `.socle/trace/`. Au-delà du seuil, un
avertissement, jamais un échec, donne le total, le seuil et l'étape la
plus longue avec sa durée : au bout de ce passage, sur la ligne d'une
vérification qui ne relance pas les étapes, et dans l'état, tant que le
dernier passage complet dépasse le seuil. Le hook avant envoi laisse
partir le push et le dit sur sa sortie d'erreur, que l'agent lit dans
celle de `git push`. La fin de tour ne bloque pas pour lui : elle le dit
à l'humain, et à l'agent seulement quand elle bloque déjà pour une autre
raison ; l'agent le lit sinon au `verify --fast` suivant et dans l'état.
Un passage où une étape échoue ne remplace pas le précédent. La CI
imprime les durées, sans seuil : elle tourne sur une autre machine.
Baisser le seuil est libre ; le relever, ou y écrire `nan`, qu'aucun
ordre ne compare, exige une demande validée.

**Quand la CI tourne.** Le workflow du socle juge chaque pull request, à
chaque push de sa branche, et chaque push sur la branche par défaut ou
d'une étiquette. Une branche sans pull request n'est donc jugée que par les
hooks, jusqu'à ce qu'elle en ouvre une : la juger aussi au push jouait la CI
deux fois sur le même commit, et un projet privé en payait les minutes en
double. GitHub ne lance rien pour une pull request en conflit avec sa base,
tant que le conflit reste. Il n'admet pas d'expression pour la branche par
défaut : l'installeur en écrit le nom, que l'origine lui donne. Si elle
change de nom, relancer l'installeur ; d'ici là, un push direct sur elle
n'est pas jugé. L'installeur qui ne peut pas connaître ce nom le dit, et
laisse la CI juger chaque push. De même avec une copie publique, dont le
seul travail part au push.

**L'auto-test en CI.** L'auto-test du socle injecte des défauts connus dans
un projet d'essai, et vérifie que les contrôles les attrapent : son verdict
ne dépend pas du projet. La CI le joue donc quand le moteur, son verrou ou
le workflow du socle a changé, et sur la branche par défaut ; sinon, elle
dit en une ligne qu'elle ne le joue pas. Le travail garde son nom, que la
protection de la branche exige. Un push plus récent annule les exécutions du
précédent, jamais sur la branche par défaut.

**Un projet adopté** (installé avec `--adoption`). Les contrôles qui
échouaient sur l'existant sont nommés dans `[adoption] warn_only`, et les
constats présents à l'installation dans `[adoption.tolerated]`, par
contrôle, sous une clé qui ne dépend ni du numéro de ligne ni de la
langue : le fichier et ce que le constat cite (`"LISEZMOI.md — absent.md"`
pour un lien mort). Ceux-là restent en avertissement ; tout constat
nouveau de ces contrôles échoue. Renommer un fichier qui en porte se règle
dans la pull request qui le renomme : le contrôle échoue et dit de renommer
la clé dans la liste, de l'ancienne à la nouvelle, ce que le cliquet laisse
faire dans la même pull request. Seul un renommage que git reconnaît se
suit : commiter le renommage seul, avant de modifier le fichier ; à défaut,
corriger le constat, ou le tolérer par une demande validée. Un constat que
la CI ne voit plus se signale : le retirer de la liste est libre, en
ajouter un exige une demande validée qui le cite. L'état dit, par contrôle, combien de constats
l'adoption tolère encore ; à zéro, le contrôle peut sortir de `warn_only`.
Un projet adopté avant cette règle reçoit sa liste à la mise à jour du
moteur, faite des constats de la branche par défaut (ceux nés sur la
branche ne sont pas tolérés, l'installeur les nomme) ; tant qu'elle manque, l'état dit le contrôle désarmé en entier.
Quand l'adoption ne trouve aucun contrôle en échec, ou que la liste
`warn_only` est vide à la mise à jour, l'installeur le dit d'une ligne :
rien à inscrire.

**Un journal d'avant le socle.** Un projet qui tenait déjà un journal
dont les entrées ont la forme de celles du socle (`J-`, une date et une
lettre) le migre dans `memory/journal/`, chaque entrée dans le fichier
de son mois, au format du socle ; dès l'installation, une entrée
nouvelle ne s'écrit qu'au journal du socle. Une entrée importée garde
son identifiant, sauf un jour où le journal du socle a déjà les siennes
(celui de l'installation, qui l'ouvre) : les entrées importées de ce
jour y prennent, dans leur ordre, les lettres qui suivent la dernière
du journal du socle, et leurs citations se récrivent dans le même
commit, sauf dans le journal, les décisions et les demandes, qui ne se
récrivent pas : l'entrée du journal qui consigne la migration y donne
la correspondance des lettres de ce jour. L'ancien journal se retire
dans ce commit, ou n'y garde qu'un renvoi vers `memory/journal/` : ses
titres d'un jour renuméroté désigneraient sinon d'autres entrées. En
attendant la migration, le contrôle des références refuse l'identifiant
d'une entrée ancienne, sauf un jour qui se heurte, où il désigne en
silence l'entrée du socle de même lettre : les citations que le projet
a déjà sont tolérées à l'adoption (paragraphe précédent), et celles que
la migration résout se retirent ensuite de la liste ; une citation
nouvelle, quel que soit son jour, la nomme sans la forme d'un
identifiant, par son fichier, sa date et sa lettre (« l'entrée B du
3 mars 2026 de l'ancien journal »).

**Un sous-dossier travaillé par d'autres agents.** Quand d'autres sessions
d'agents, qui n'ont ni les hooks ni les règles du socle, travaillent un
sous-dossier sur leurs propres branches (une interface, par exemple),
le déclarer tiers dans les garde-fous (`[thirdparty] paths = ["ui/**"]`),
puis l'approuver : c'est un assouplissement
(`python3 .socle/socle approve --keys thirdparty.paths --text "<raison>"`).
Un commit qui ne touche que des chemins tiers n'est alors pas un commit du
projet : déclarer un chemin tiers dispense aussi de la trace des hooks les
commits qui ne touchent que lui ; une dispense de test qu'il porte n'est ni
jugée ni lue (elle ne dispense aucune fonction du projet), et un correctif
n'y est qu'averti. Leurs pull requests passent le travail de CI du socle.
Rien n'est à régler côté GitHub, ni au hook avant push, que ces sessions
n'ont pas : le travail de CI du socle, exigé ou non avant fusion, les juge
ainsi. Deux limites, chacune avec son réglage :

- un commit qui touche aussi un fichier du projet (la mémoire, la
  documentation, un fichier à la racine) est jugé en entier, et refusé sans
  la trace des hooks : ces sessions restent dans leur sous-dossier ;
- les capacités de l'adaptateur (compilation, tests) tournent comme il les
  déclare : si elles couvrent le sous-dossier, il doit compiler et ses
  tests passer, ou l'humain l'exclut des sources de l'adaptateur, fichier
  protégé.

### Pourquoi ces règles

La section du socle d'`AGENTS.md` et les skills du socle se chargent en
entier à chaque usage : ils disent la règle, et ce qui la justifie se lit
ici.

**La section du socle d'`AGENTS.md`.** Si l'état n'a pas été injecté au
démarrage d'une session de Claude Code, ses hooks ne sont pas chargés (la
session a démarré hors de la racine du projet ; `socle state` le dit en
tête, et le hook avant commit refuse alors le commit). Une consigne de
l'humain s'écrit aussi au journal : un compactage peut la perdre. Une
décision qui demande du contexte ne se pose jamais dans le widget de
questions de l'agent, où l'humain lit un texte brut sans liens à suivre
(le hook le refuse). Un prototype qu'on ne compte pas fusionner se fait
sur une branche jetable : la CI ne la juge pas aux envois. Avant de
conclure, `python3 .socle/socle verify --fast` passe (le hook `Stop` le
vérifie). L'état calcule ce qui revient à l'humain ; le hook `Stop` refuse
de conclure sans les deux lignes. Un fichier à lire, ou une pull request,
se donne par son lien : l'humain lit dans la conversation ou sur GitHub,
pas dans le conteneur de l'agent. La fin de tour le rappelle aussi pour
ce que « Pour toi » donne à faire : une branche à supprimer, avec la page
des branches du dépôt, un fichier, avec son permalien ou sa page de
modification (`socle url --edit <chemin>`). Ce que l'agent ne fait jamais, des hooks
le refusent : compléter un SHA de tête, inventer un identifiant ou une
référence : le hook les refuse ; contourner un hook (`--no-verify`) : le
hook de l'agent le refuse sur le dépôt du projet, et la CI exécute tout ;
poser une question à l'humain dans le widget de questions de l'agent : le
hook le refuse.

**Le skill `socle-batch`.** Un lot ne part qu'après la correction de ses
bloquants : une fois poussées, une décision et une entrée de journal ne se
réécrivent plus. L'agent attend la CI du commit poussé
(`gh run list --commit <sha>`) : la ligne « CI » de l'état suit la tête. Il l'attend en
arrière-plan, la main rendue : au premier plan, un message de l'humain
resterait en file tout le temps qu'elle dure.

**Le skill `socle-resume`.** Une limite d'usage, sur cinq heures ou sept
jours, coupe la session jusqu'au message suivant de l'humain : deux
réveils font reprendre l'agent à la levée. Un réveil ne s'arme jamais dans
le passé : il tirerait aussitôt. Une remise à zéro lue à moins d'une
minute dans l'avenir date d'une fenêtre close : le réveil s'arme à la
borne. Pendant une attente à heure bornée, les réveils restent, chacun
repoussé après cette heure s'il tombait avant : refusé, ce tour se reprend
à la levée. Un tour coupé ou refusé ne retire rien : c'est ce qui le fait
reprendre. Les réveils restent d'un tour à l'autre : les armer au début de
chaque tour et les retirer à sa fin coûtait environ un appel d'outil sur
dix d'une séance ; un réveil qui tire sans objet coûte moins, une
vérification et une ligne, et la vérification au réveil le rend sans
danger. Un tour qui finit en attendant l'humain, sans lot en cours ni
attente bornée, retire pourtant les siens : gardés, ils tiraient des
jours plus tard dans une session finie, et la session suivante ne pouvait
que les signaler ; et un tour n'en arme qu'en laissant du travail à
reprendre : un lot en cours, un sous-agent, une commande en arrière-plan,
une CI attendue. Les réveils qu'a laissés une session archivée du même
dépôt, une session les désactive d'elle-même, et le dit. Au réveil d'un travail que l'humain avait interrompu, l'agent
dit en une ligne que le contrôle de fin de tour refuse sur des contrôles
en échec, sans y toucher ni réarmer : relancé sur le même arbre, il laisse
conclure. L'humain arrête tout en écrivant « arrête » dans la session, ou
supprime les réveils de la liste des tâches programmées de son compte
(claude.ai/code/routines).

**Le skill `socle-request`.** Une demande est lue quand le contexte est
perdu : elle se suffit à elle-même. Les lignes de ses éléments cités qui
ne portent qu'un fichier protégé à faire approuver, son chemin et son
empreinte nouvelle, n'ont pas à être décrites et ne comptent pas dans le
budget de la demande. La réponse de l'humain se consigne, se commite et se
pousse aussitôt : l'humain ne la voit plus en attente. Une réponse ne se
relaie qu'à une demande poussée telle quelle : l'humain doit avoir pu la
lire. Une demande que renvoie la réponse `contexte-insuffisant` se
réécrit en une demande nouvelle, qui la cite ; l'état ne la dit plus alors
à réécrire. Un contenu que l'humain valide en séance s'écrit d'abord dans
le dépôt, et la décision le désigne : sans lui, la décision ne garde que
la question et la réponse, et le contenu se perd.

**Le skill `socle-handoff`.** La passation se commite et se pousse ; la
session suivante, d'un compte comme d'un autre, la trouve et juge sa
garde. Le prompt à copier est le mode de qui a plusieurs comptes ou veut
garder la main. La session programmée reçoit la branche de travail pour
`outcome_branch`, sans quoi la session neuve n'a pas où pousser. La
session créée paraît aussitôt dans la liste des sessions de l'humain, sous
son titre, prête à relire tant qu'elle attend son réveil. Les réveils de
`socle-resume` restent, dans les deux modes : une session coupée avant
d'avoir rangé reprend à la levée.
