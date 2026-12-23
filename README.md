# Socle

**Mémoire et garde-fous pour les agents de code qui entretiennent un projet
dans la durée.**

Le socle s'installe dans un dépôt qu'un agent de code (Claude Code, ou un
autre) fait évoluer de session en session. Il garde la mémoire du projet
dans le dépôt, la remet à l'agent à chaque session, et vérifie
automatiquement ce que l'agent produit. L'humain ne tranche que ce
qu'aucun contrôle ne peut trancher.

## Le problème

Un agent de code repart de zéro à chaque session. Sur un projet de
plusieurs semaines, il :

- **oublie** les décisions, les consignes et les écueils déjà rencontrés ;
- **laisse dériver** ses notes et la documentation par rapport au code ;
- **écrit des tests sans portée** : assertions tautologiques, tests
  désactivés, valeurs attendues ajustées pour passer ;
- **invente des références** : fichiers, commits ou identifiants qui
  n'existent pas ;
- **affaiblit les garde-fous** : un seuil relâché, une question tranchée à
  la place de l'humain.

Ces erreurs sont plausibles et silencieuses ; elles se découvrent tard.

## Le fonctionnement

L'agent écrit tout ; des contrôles automatiques vérifient ; l'humain
arbitre ce qui ne se vérifie pas.

**La mémoire.** Elle vit dans `memory/`, versionnée avec le code, dans un
format lisible par script :

| Couche | Contenu |
| --- | --- |
| Faits | ce qui est établi, chacun avec sa preuve |
| Chantier actif | le travail en cours et les prochaines étapes |
| Décisions | une décision par fichier, avec ses raisons |
| Journal | une entrée datée par événement, en ajout seul |
| Backlog | le travail à faire, une entrée par fichier, en quatre formes : le besoin (un défaut à corriger, une fonction à ajouter), la tâche qui le sert, le lot de tâches menées et relues ensemble, le jalon qui réunit des besoins ; chacune avec ce qu'elle attend, sa priorité et ce qui la rend faite |
| Demandes | les décisions qui attendent l'humain, puis sa réponse |

À chaque session, l'agent reçoit l'état du projet, calculé depuis git et la
mémoire (commit, CI, backlog, ce qui attend l'humain), puis le chantier et
les faits.

**Les contrôles, à trois étages.** Près de quarante contrôles vérifient que
toute référence citée existe, que la documentation suit le code, que les
tests affirment quelque chose et qu'aucun n'est affaibli en silence, que la
mémoire est tenue à jour. Ils s'exécutent pendant le travail de l'agent, au
commit, et en CI :

```mermaid
flowchart LR
    A(["L'agent<br/>travaille"]) --> E1
    E1["<b>1. Pendant le tour</b><br/>hooks de l'agent<br/><br/>refuse une action<br/>irréversible, une référence<br/>inventée, une fin de tour<br/>aux contrôles rouges"] --> E2
    E2["<b>2. Au commit, au push</b><br/>hooks git<br/><br/>juge ce qui part,<br/>trace les hooks de l'agent,<br/>arrête une fuite du privé"] --> E3
    E3["<b>3. Sur GitHub</b><br/>la CI<br/><br/>rejoue tout contre la base,<br/>et l'auto-test du socle<br/>si son moteur a changé"] --> F(["Fusion"])
```

**Les décisions réservées à l'humain.** Une politique, modifiée par
l'humain seul, fixe ce que l'agent décide et ce qu'il demande. Ce qui est
coûteux à défaire, irréversible, ou qui affaiblirait un garde-fou (relâcher
un seuil, supprimer un test, changer un résultat attendu) fait l'objet
d'une **demande** : un document qui se lit sans le contexte de la session,
avec les options et une recommandation. L'humain répond dans la
conversation ; la réponse est consignée mot pour mot. Quand son intention
manque pour spécifier un besoin, l'agent lui pose des questions ouvertes
plutôt que de deviner ; chaque spécification lui est soumise avant son
code.

**Le cliquet.** Chaque seuil peut être durci librement, jamais relâché sans
validation. Les fichiers qui encadrent l'agent (politique, hooks, CI) ne
changent qu'avec l'accord de l'humain.

**Le rythme.** Tant que rien n'attend l'humain, l'agent enchaîne les tâches
prêtes, par lots qu'il annonce avant de s'y mettre. Avant de livrer un lot,
il le fait relire par un autre agent, qui n'a pas sa conversation et
cherche ce que les contrôles ne voient pas : un code qui passe ses tests
mais contredit la décision qu'il applique. Un lot garde l'historique de ses revues :
quand il tourne en rond, l'agent s'en aperçoit lui-même et soumet à
l'humain une proposition pour en sortir. Il livre sur une seule
pull request ouverte à la fois, que l'humain fusionne quand il veut. Chaque
intervention se termine par ce qui revient à l'humain, chaque point
compréhensible seul, et par la suite prévue.

Une session, de bout en bout :

```mermaid
%%{init: {"sequence": {"mirrorActors": false}}}%%
sequenceDiagram
    actor H as L'humain
    participant A as L'agent
    participant S as Le socle
    participant G as La CI
    A->>S: ouvre une session
    S-->>A: l'état du projet, le chantier en cours, les faits
    Note over A: écrit le code, les tests, la doc, la mémoire
    A->>S: termine son tour
    S-->>A: refusé : « F-0003 ne désigne aucune entrée »
    Note over A: corrige la référence
    A->>S: commite
    S-->>A: contrôles rapides : rien à signaler
    A->>G: pousse
    G-->>A: tous les contrôles : vert
    Note over A: voudrait relâcher un seuil : ce n'est pas à lui
    A->>H: une demande : la question, les options, sa recommandation
    H-->>A: « valider », consigné mot pour mot
```

## Ce que l'installation ajoute à un projet

```text
.socle/               le moteur, sa politique, ses seuils, son adaptateur, ses hooks git
memory/               la mémoire du projet, vide au départ
AGENTS.md             les instructions de l'agent (CLAUDE.md l'importe)
.claude/settings.json les hooks de Claude Code
.claude/skills/       les procédures rares du socle, que l'agent charge à la demande
.github/              la CI, CODEOWNERS, et le balayage de mutation hebdomadaire si l'adaptateur le permet
```

Le moteur est en Python 3.11+, sans dépendance. Il ne connaît ni le langage
du projet, décrit par un adaptateur, ni l'agent, branché par ses hooks.

## Installation

Prérequis : Python 3.11+ et git ; un projet en Rust, Python, JavaScript ou
TypeScript, Go, Java, Kotlin, Ruby, PHP ou C# (un autre langage se décrit par un
adaptateur) ; les outils de son adaptateur là où l'agent travaille (pytest,
cargo…), que l'installeur cite ; Claude Code et GitHub pour les trois
étages de contrôles.

```sh
git clone --depth 1 https://github.com/theodubus/socle /tmp/socle
cd <projet>
PYTHONPATH=/tmp/socle python3 -m socle install --target . --owner @<propriétaire>
```

| Option | Effet |
| --- | --- |
| `--adoption` | équipe un projet existant : les constats présents des contrôles qui échouent sont consignés et passent en avertissement, tout constat nouveau échoue, et la liste ne peut que se réduire |
| `--mutation-caps <fichier>` | reprend des plafonds de mutation déjà mesurés (une table `[mutation.caps]` en TOML) au lieu de poser ces modules « à mesurer » |
| `--private compagnon` | ajoute une mémoire privée, dans un dépôt privé à part |
| `--review lots` | exige la relecture de l'humain avant toute publication |
| `--language en` | mémoire et messages en anglais |
| `--adapter <nom>` | impose le langage au lieu de le déduire : un adaptateur maintenu, ou le chemin du fichier d'un adaptateur propre au projet (`.toml`), jugé par le contrat des adaptateurs avant d'être posé |
| `--human <nom>` | le nom de l'humain, qui signe les réponses que l'agent relaie ; par défaut son nom git, sauf en session cloud, où l'identité git est celle de l'agent |

L'installeur termine par les étapes suivantes, chacune avec sa commande.
Il rend 0 quand l'installation a réussi, même si un geste de l'humain
l'attend (l'approbation de ses fichiers protégés, la mise en place d'un
dépôt privé), 1 quand un autre contrôle échoue, et 2 quand il refuse
d'installer (un langage qu'il ne reconnaît pas, par exemple). Son audit
lance les contrôles, pas la compilation ni les tests de l'adaptateur :
`python3 .socle/socle verify --fast` les lance, avant le premier commit.
Un langage dont le manifeste n'est que dans un sous-dossier ne reçoit
pas d'adaptateur en automatique, ses commandes se lançant à la racine ;
en automatique comme avec `--adapter`, tant qu'aucun adaptateur ne le
couvre et que son manifeste n'est pas sous un chemin tiers déclaré,
l'installeur le dit, avec ses deux issues.
Une mise à jour relance les mêmes commandes depuis un clone à jour : les
fichiers du projet ne sont jamais écrasés, hors une copie d'un adaptateur
maintenu que le projet n'a pas adaptée, et l'installeur donne à l'agent
les [notes de version](socle/CHANGES.md) que la copie du moteur du projet
n'avait pas, chacune avec ce qu'il doit faire. La suite, étape par étape : [le
guide d'utilisation](socle/HELP.md), copié dans le projet et affiché par
`python3 .socle/socle help`.

**En session cloud de Claude Code**, l'agent fait tout, installation
comprise : ce dépôt, public, se clone sans être ajouté à la session, qui
reste ainsi sur le seul dépôt du projet. L'installation prend `--human
<nom>`, l'identité git du conteneur étant celle de l'agent. Les hooks de
l'agent se chargent dans la session qui installe, dès l'appel d'outil qui
suit l'écriture de ses réglages : un fichier protégé, l'adaptateur compris,
ne s'y corrige plus à la main. Un adaptateur propre au projet se donne donc
à l'installeur (`--adapter <fichier.toml>`) ; pour revenir d'un essai, on
le commite sur sa branche, puis on change de branche, jamais fichier par
fichier, et on relance l'installeur avec les bonnes options : non commités,
ses fichiers suivraient, et l'installeur y verrait une mise à jour. La session qui installe pousse sa branche et
ouvre une pull request ; une fois celle-ci fusionnée, le travail continue
dans une session neuve, qui reçoit l'état du projet dès son démarrage. La
mise à jour sans
terminal, et la session qui ajoute un second dépôt, sont dans le guide.

Le prompt à donner à l'agent, ses deux noms remplacés :

```text
Installe le socle dans ce dépôt depuis son dépôt public, sans ajouter ce dépôt à la session :
1. git clone --depth 1 https://github.com/theodubus/socle /tmp/socle
2. Sur ta branche de travail, depuis la racine du dépôt : PYTHONPATH=/tmp/socle python3 -m socle install --target . --owner @<ton compte GitHub> --human <ton prénom> (ajoute --adoption si le projet a déjà du code).
3. Suis les étapes « Et maintenant » de l'installeur, puis commite, pousse et ouvre la pull request.
4. Dis-moi ce qui me revient : fusionner la pull request, protéger la branche par défaut. Le travail continuera dans une session neuve.
```

Un autre agent qui a un terminal et git suit le même prompt ; seuls les
hooks git et la CI le contrôlent alors.

## État

Version <!-- valeur:version -->0.3.2<!-- /valeur -->, en développement.
Le numéro dit s'il faut mettre à jour : le dernier chiffre monte pour des
corrections qui peuvent attendre, le deuxième quand la mise à jour vaut la
peine ; un projet en retard le dit au démarrage d'une session.
L'étage de l'agent n'existe que pour Claude Code. Ce dépôt ne contient que
le produit, publié depuis son atelier à chaque version, sous une étiquette
à son numéro.

## Documentation

| Document | Portée |
| --- | --- |
| Cette page | ce qu'est le socle, son fonctionnement, son installation |
| [Le guide d'utilisation](socle/HELP.md) | l'usage d'un projet équipé, étape par étape, et la référence des commandes |
| [Le format de la mémoire](socle/FORMAT.md) | la spécification de la mémoire |
| [Les notes de version](socle/CHANGES.md) | ce que chaque changement fait à un projet installé, et ce que son agent doit faire |
| [La spécification des adaptateurs](socle/adapters/README.md) | comment décrire un langage |

## Licence

[MIT](https://github.com/theodubus/socle/blob/main/LICENSE).
