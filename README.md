# Socle

**Confier un projet de code à un agent IA sur la durée, comme à un
développeur qui ne perd jamais le fil.**

Un agent de code travaille bien sur une tâche, et mal sur la durée. Chaque
session repart de zéro. Dans une longue conversation, les consignes du début
se perdent quand elle est résumée pour faire de la place (le « compactage »).
Au fil des semaines, il refait un choix déjà écarté, oublie une règle répétée
dix fois, dit « corrigé » sans l'avoir vérifié. C'est à vous de vous souvenir
de tout, et de tout relire.

Avec le socle, l'agent se souvient de ce qui a été décidé et fait, sait où en
est le projet et ce qui vient ensuite, vérifie son propre travail, et ne vient
vous chercher que pour les vraies décisions. Vous gardez la direction sans
avoir à surveiller chaque pas.

Il s'installe dans un dépôt git. Il se compose d'une mémoire, des fichiers
versionnés avec le code, et d'un moteur qui la remet à l'agent et contrôle ce
qu'il produit.

## Ce qu'il change

| Un agent de code seul | Avec le socle |
| --- | --- |
| repart de zéro à chaque session | reçoit au démarrage l'état du projet, les décisions et vos consignes |
| affirme ce qu'il n'a pas vérifié | donne la preuve de ce qu'il dit mesuré, et marque le reste « supposé » ; un fichier ou un commit inventé est refusé |
| ajuste un test pour qu'il passe | se voit refuser un résultat attendu changé sans votre accord |
| dit « corrigé » | le prouve : le test du correctif doit échouer sur le commit précédent, et passer sur le nouveau |
| laisse ses notes et la documentation dériver | est renvoyé au travail tant que la mémoire, et les documents que le projet a liés à ce code, ne suivent pas |
| peut pousser, publier ou effacer par erreur | est arrêté avant l'action irréversible |
| demande trop, ou ne demande pas | décide ce qui est réversible, et pose le reste en une demande qui se lit seule |
| s'arrête avec la conversation | passe la main à une session neuve, qui reprend au même point ; dans le cloud de Claude Code, elle part même seule |

## Un exemple

```mermaid
flowchart TD
    M(["Vous : « ajoute l'export en PDF »"]) --> L["<b>L'agent annonce le travail</b><br/>et s'y met"]
    L --> T["code, tests, documentation, mémoire"]
    T --> C{"les contrôles<br/>du socle"}
    C -->|"refusé : une fonction<br/>sans test"| T
    C -->|vert| P["pull request, puis CI"]
    P --> R["<b>Le compte rendu</b><br/>ce qui est fait,<br/>ce qu'il vous reste à faire,<br/>ce que l'agent fera ensuite"]
    R --> S["<b>La session suivante</b><br/>continue au même point,<br/>sans rien réexpliquer"]
```

## Est-ce pour vous ?

**Oui**, pour un projet qui dure des semaines, où l'agent écrit l'essentiel du
code et où vous décidez.

**Non**, pour un script d'un soir, ou si vous écrivez ou relisez vous-même
chaque ligne : la mémoire et les contrôles prennent une part du temps et des
jetons de l'agent.

**Ce qu'il faut** : git, et Python 3.11 ou plus récent, même si le projet
n'est pas en Python. Claude Code et GitHub donnent la protection entière ; un
autre agent n'a que les hooks git et la CI.

**Votre langage.** Python, JavaScript, TypeScript, Rust, Go, Java, Kotlin,
Ruby, PHP et C# sont reconnus seuls. Un autre langage n'est pas un obstacle :
l'agent écrit lui-même l'*adaptateur*, un petit fichier qui dit comment lancer
et reconnaître les tests ; le socle en contrôle la forme, et vous l'acceptez
avec l'installation. [Comment l'écrire](socle/adapters/README.md).

## Tout ce qu'il fait

**Se souvenir**

- [La mémoire du projet](socle/HOW-IT-WORKS.md#pourquoi-se-fier-à-la-mémoire) :
  ce qui est établi et sa preuve, les décisions et leurs raisons, le journal
  de ce qui s'est passé, le travail en cours.
- [Vos consignes](socle/HELP.md#2-confier-du-travail) : une règle dite une
  fois est gardée mot pour mot, et rappelée à chaque session.
- [Les noms à garder privés](socle/HELP.md#6-entretenir) : celui d'un client,
  d'un projet secret. Vous les donnez à l'agent, et tout fichier de code qui en
  contient un est refusé : le code peut devenir public sans les trahir.

**Avancer**

- [La feuille de route](socle/HELP.md#3-savoir-où-en-est-le-projet) : ce qui
  se fait, ce qui vient, ce qui vous revient. Elle se calcule depuis la liste
  du travail à faire (le backlog), que l'agent tient à jour.
- [Des lots de travail](socle/HOW-IT-WORKS.md#comment-le-travail-avance) :
  l'agent réunit les tâches qui vont ensemble, les annonce, les mène, les
  relit, ou les fait relire par un autre agent si l'enjeu le demande, et les
  livre en une pull request.
- [L'enchaînement des sessions](socle/HELP.md#lenchaînement-des-sessions) :
  avant qu'une conversation ne devienne trop longue, l'agent passe la main à
  une session neuve. Dans le cloud de Claude Code, elle part seule, et une
  session coupée par une limite d'usage reprend seule.
- [Des noms de session](socle/REFERENCE.md#le-nom-des-sessions-et-leur-archivage) :
  dans ce cloud, votre liste de sessions montre celles qui travaillent (▶️),
  vous attendent (✋) ou sont finies (✅).
- [Des prototypes](socle/HELP.md#2-confier-du-travail) : pour essayer une idée
  sans s'y engager, l'agent travaille sur une branche à part, que la CI ne juge
  pas et qui peut se jeter.
- [Des skills](socle/HELP.md#faire-écrire-un-skill) : une procédure qui
  revient, publier une version par exemple, s'écrit une fois ; l'agent la suit
  ensuite.

**Vérifier**

- [Une quarantaine de contrôles](socle/REFERENCE.md#les-contrôles) : des
  programmes qui refusent une référence inventée, une fonction sans test, une
  mémoire en retard sur le code ; pendant le travail, au commit et en CI.
- [Des tests eux-mêmes
  surveillés](socle/HOW-IT-WORKS.md#pourquoi-se-fier-aux-tests) : un test qui
  ne vérifie rien est refusé, et chaque semaine le code est abîmé exprès, pour
  voir si les tests le remarquent.
- [Des seuils qui ne se relâchent pas](socle/HOW-IT-WORKS.md#pourquoi-se-fier-aux-garde-fous) :
  l'agent peut rendre un contrôle plus strict ; en relâcher le seuil demande
  votre accord.
- [Une revue de cap](socle/HOW-IT-WORKS.md#comment-le-travail-avance) : tous
  les cinq lots, un agent neuf juge si l'effort sert encore le but du projet,
  et vous fait au plus trois suggestions.

**Décider**

- [Des demandes](socle/HELP.md#4-répondre-à-lagent) : une décision qui vous
  revient arrive avec son contexte, ses options et une recommandation ; elle se
  tranche sans rien se rappeler.
- [Une politique d'autonomie](socle/REFERENCE.md#la-politique-dautonomie) : ce
  que l'agent a le droit de faire seul, et ce qui vous revient. Il décide de ce
  qui se défait sans peine ; supprimer un test ou relâcher un seuil demande
  votre accord ; publier, c'est vous. Vous seul modifiez cette politique.
- [La fusion par l'agent](socle/HELP.md#la-fusion-par-lagent) : refusée au
  départ. Si vous la permettez, il fusionne ses propres pull requests, leur CI
  verte.

**S'adapter à votre projet**

- [Un projet existant](socle/HELP.md#1-démarrer) : les défauts qu'il a déjà
  sont notés et n'empêchent pas de travailler ; seuls les nouveaux sont
  refusés. Les anciens se corrigent à votre rythme, en le demandant à l'agent.
- [Plusieurs langages](socle/REFERENCE.md#les-langages-du-projet) : dans un
  même dépôt, les tests de chacun sont lancés et surveillés à sa manière.
- [Un dépôt privé](socle/HELP.md#6-entretenir) : GitHub y limite les minutes de
  CI gratuites. Si le code peut être lu de tous, ses tests tournent dans une
  copie publique, qui ne reçoit jamais la mémoire.
- [Le français ou l'anglais](socle/REFERENCE.md#la-commande-dinstallation),
  pour la mémoire et les messages.

**S'entretenir**

- [Les mises à jour](socle/HELP.md#6-entretenir) : l'agent vous signale une
  version qui en vaut la peine. Vous lui demandez de l'installer, il fait le
  reste, et vos réglages sont gardés.
- [Les défauts du socle](socle/HELP.md#6-entretenir) : si un contrôle se trompe,
  l'agent le note et vous prépare le signalement ; il ne reste qu'à l'envoyer.
- [Le ménage des branches](socle/REFERENCE.md#les-branches) : l'agent supprime
  ses branches une fois fusionnées, et vous signale celles qui traînent.
- [Le coût d'une session](socle/HELP.md#6-entretenir) : une commande dit ce
  qu'une session de Claude Code a consommé, et pourquoi.

## Ses limites

- Il vérifie que ce qui est affirmé existe, pas que c'est juste ; que les
  tests éprouvent le code, pas que le besoin est le bon.
- Il arrête les erreurs d'un agent qui coopère, pas un agent qui chercherait
  à le contourner.
- Seule la CI ne se contourne pas, et à condition que GitHub l'exige avant
  toute fusion, un réglage qu'il n'offre pas à un dépôt privé d'un compte
  gratuit.

Chaque protection et ce qu'elle laisse passer :
[le fonctionnement](socle/HOW-IT-WORKS.md).

## Installation

Donner ce prompt à l'agent, dans une session ouverte sur le dépôt du projet,
avec votre compte GitHub et votre prénom à la place des chevrons :

```text
Installe le socle dans ce projet. Son dépôt public se clone sans être ajouté à la session :
1. git clone --depth 1 https://github.com/theodubus/socle /tmp/socle
2. Sur ta branche de travail, depuis la racine du dépôt : PYTHONPATH=/tmp/socle python3 -m socle install --target . --owner @<compte GitHub> --human <prénom> (ajoute --adoption si le projet a déjà du code).
3. Suis les étapes « Et maintenant » de l'installeur, puis commite, pousse et ouvre la pull request.
4. Dis-moi ce qui me revient : fusionner la pull request, protéger la branche par défaut. Le travail continuera dans une session neuve.
```

Dans un terminal, `--adoption` de même si le projet a déjà du code :

```sh
git clone --depth 1 https://github.com/theodubus/socle /tmp/socle
cd <projet>
PYTHONPATH=/tmp/socle python3 -m socle install --target . --owner @<compte GitHub> --human <prénom>
```

**Un dépôt neuf.** Si le dépôt est vide sur GitHub, créez-y d'abord `main`, par
un premier fichier : votre document de cadrage, ou un README. Sans elle, la
pull request n'aurait pas de base, et l'installeur, lancé par l'agent sur sa
branche, refuse. Tant que le projet n'a pas de code, rien ne dit son
langage : ajoutez-le à la commande, par exemple `--adapter python-pytest`
([les langages](socle/adapters/README.md)).

L'installation ajoute `.socle/` (le moteur et ses réglages), `memory/` (la
mémoire, vide), `AGENTS.md`, les hooks et les skills de Claude Code, et sa CI
sous `.github/`, à côté de la vôtre. Un `AGENTS.md` déjà là garde son texte ;
un `CLAUDE.md` devient `AGENTS.md`, sauf si un autre fichier du projet le
nomme. La suite, étape par étape : [le guide](socle/HELP.md#1-démarrer). Les
options : [la référence](socle/REFERENCE.md#1-installer-et-initialiser).

## Documentation

| Document | Répond à |
| --- | --- |
| [Le guide](socle/HELP.md) | Que faire, et que dire à l'agent ? |
| [Le fonctionnement](socle/HOW-IT-WORKS.md) | Comment ça marche, et jusqu'où s'y fier ? |
| [La référence](socle/REFERENCE.md) | Que fait exactement ce contrôle, ce réglage, ce cas rare ? |
| [Le format de la mémoire](socle/FORMAT.md) | Comment s'écrit chaque fichier de `memory/` ? |
| [Les adaptateurs](socle/adapters/README.md) | Comment décrire un langage ? |
| [Les notes de version](socle/CHANGES.md) | Qu'est-ce qui a changé ? |

In English: [the guide](socle/HELP.en.md), [how it works](socle/HOW-IT-WORKS.en.md),
[the reference](socle/REFERENCE.en.md), [the release notes](socle/CHANGES.en.md).

Version <!-- valeur:version -->0.7.1<!-- /valeur -->, en développement : des projets réels
s'en servent, et chaque version dit ce qu'elle change pour eux. Ce
dépôt ne contient que le produit, publié à chaque version sous une étiquette
à son numéro.

[Licence MIT](https://github.com/theodubus/socle/blob/main/LICENSE).
