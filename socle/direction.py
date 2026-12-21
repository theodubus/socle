"""Le dossier de la revue de cap (B-0466).

À intervalles fixes, un relecteur sans contexte juge si l'effort du projet
va vers son but écrit, et rend au plus trois suggestions que l'humain
retient ou écarte. Le moteur ne lance aucun agent : il prépare ce que le
relecteur reçoit ; la procédure vit dans le skill `socle-direction-review`.
L'entrée du journal qui consigne une revue porte le champ `revue-de-cap`,
le plus haut lot de chaque zone ; l'état compte les lots clos au-delà
(`memory.lots_clos_depuis_la_revue_de_cap`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from socle import config, language as langue, memory as memoire, utils as outils
from socle.messages import a_traduire, trad


# Les lots clos de la fenêtre que le dossier nomme, les plus récents : au-delà,
# leur nombre suffit, et la première revue d'un projet en a des dizaines.
LOTS_MONTRES = 10


@dataclass(frozen=True)
class Revue:
    """La dernière revue de cap : son entrée du journal, les lots qu'elle
    nomme, et le commit qui l'a écrite (`None` s'il est introuvable, dans un
    clone superficiel par exemple)."""

    entree: memoire.Entree
    lots: str
    commit: str | None


def derniere_revue(projet: config.Projet, mem: memoire.Memoire) -> Revue | None:
    """L'entrée du journal qui nomme le plus haut lot dans son champ
    `revue-de-cap`, la plus récente à égalité ; `None` sans revue."""
    meilleure, cle = None, None
    for e in mem.entrees("J"):
        nums = [n for t, c in e.refs("revue-de-cap") if t == "id"
                for n in [memoire._numero_de_lot(c, False), memoire._numero_de_lot(c, True)] if n is not None]
        if not nums:
            continue
        k = (max(nums), e.id)
        if cle is None or k > cle:
            meilleure, cle = e, k
    if meilleure is None:
        return None
    lots = ", ".join(c for t, c in meilleure.refs("revue-de-cap") if t == "id")
    return Revue(meilleure, lots, commit_de_l_entree(projet.racine, meilleure))


def commit_de_l_entree(racine: Path, e: memoire.Entree) -> str | None:
    """Le commit qui a écrit le titre d'une entrée, le plus ancien de
    l'historique de son fichier : son SHA entier ; `None` s'il est
    introuvable."""
    chemin = racine / e.fichier
    if not outils.est_depot(chemin.parent):
        return None
    motif = "^#+ " + re.escape(e.id) + " "
    sortie = outils.git(chemin.parent, "log", "--format=%H", "-G", motif, "--", chemin.name, check=False)
    if not sortie.strip():
        return None
    commit = sortie.split()[-1]
    # La limite d'un clone superficiel montre tout son arbre comme ajouté :
    # elle n'est pas le commit qui a écrit l'entrée.
    return None if commit in limites_superficielles(chemin.parent) else commit


def limites_superficielles(dossier: Path) -> set[str]:
    """Les commits à la limite d'un clone superficiel, que git garde dans
    son fichier `shallow` ; aucun dans un clone complet."""
    if outils.git(dossier, "rev-parse", "--is-shallow-repository", check=False).strip() != "true":
        return set()
    fichier = Path(outils.git(dossier, "rev-parse", "--absolute-git-dir", check=False).strip()) / "shallow"
    return set(fichier.read_text().split()) if fichier.is_file() else set()


def sources_du_but(projet: config.Projet, mem: memoire.Memoire) -> list[str]:
    """Où le projet écrit son but, parmi ce qui existe : le fichier
    d'instructions, la mémoire canonique, les jalons ouverts et ce que
    garde `memory/archives/` (le document de cadrage)."""
    racine, ch = projet.racine, projet.chemins
    res = []
    nom = next((n for n in (config.INSTRUCTIONS, "CLAUDE.md") if (racine / n).is_file()), None)
    if nom:
        res.append(trad("`{chemin}`, sa partie qui précède la section du socle", chemin=nom))
    if (racine / ch.canonique).is_file():
        res.append(f"`{ch.canonique}`")
    g = memoire.Graphe(mem)
    for j in memoire.jalons_ouverts(g):
        res.append(trad("le jalon ouvert {id} — {titre}", id=j, titre=g.entrees[j].titre))
    archives = racine / ch.archives
    if archives.is_dir():
        res += [f"`{ch.archives}/{f.name}`" for f in sorted(archives.iterdir()) if f.suffix == ".md"]
    return res


# Les formes du backlog, dans l'ordre où la part calculée les compte.
FORMES = ("B", "T", "L", "JA")
NOMS_DES_FORMES = {"B": a_traduire("besoins"), "T": a_traduire("tâches"), "L": a_traduire("lots"),
                   "JA": a_traduire("jalons")}
# Les identifiants qu'une mesure nomme, au plus : au-delà, son nombre.
IDS_MONTRES = 10


@dataclass(frozen=True)
class Part:
    """La part calculée de la revue de cap (T-0326) : ce qui a changé dans le
    backlog entre la mémoire du commit de la dernière revue et celle
    d'aujourd'hui, chaque mesure par identifiants."""

    ouvertes: dict[str, list[str]]
    faites: dict[str, list[str]]
    abandonnees: dict[str, list[str]]
    rouverts: list[str]
    lots_repousses: list[str]
    taches_deplacees: list[tuple[str, str, str]]
    reserve_avant: list[str]
    reserve_apres: list[str]

    @property
    def entres_en_reserve(self) -> list[str]:
        return [i for i in self.reserve_apres if i not in self.reserve_avant]

    @property
    def sortis_de_reserve(self) -> list[str]:
        return [i for i in self.reserve_avant if i not in self.reserve_apres]


def _backlog(mem: memoire.Memoire) -> dict[str, memoire.Entree]:
    """Les entrées du backlog d'une mémoire, archivées et basculées à part,
    comme la feuille de route les lit."""
    return memoire.Graphe(mem).entrees


def _lot_des_taches(entrees: dict[str, memoire.Entree]) -> dict[str, str]:
    """Le lot de chaque tâche, celui dont l'`après` la nomme."""
    return {d: i for i, e in sorted(entrees.items()) if memoire.est_lot(e)
            for d in memoire.dependances(e) if memoire.type_d_id(d) == "T"}


def part_calculee(avant: memoire.Memoire, apres: memoire.Memoire) -> Part:
    """Ce qui a changé dans le backlog entre deux mémoires, `avant` celle du
    commit de la dernière revue, vide pour la première : les entrées
    ouvertes et closes, par forme ; les besoins rouverts ; les lots
    repoussés, ouverts alors et toujours ouverts ; les tâches passées d'un
    lot à un autre ; la réserve, alors et aujourd'hui."""
    a, b = _backlog(avant), _backlog(apres)
    clos = memoire.BACKLOG_CLOS

    def par_forme(ids) -> dict[str, list[str]]:
        ids = list(ids)
        return {f: sorted(i for i in ids if b[i].type == f) for f in FORMES}

    ouvertes = [i for i in b if i not in a]
    closes = [i for i in b if b[i].statut in clos and (i not in a or a[i].statut not in clos)]
    lots_a, lots_b = _lot_des_taches(a), _lot_des_taches(b)
    return Part(
        ouvertes=par_forme(ouvertes),
        faites=par_forme(i for i in closes if b[i].statut == "fait"),
        abandonnees=par_forme(i for i in closes if b[i].statut == "abandonne"),
        rouverts=sorted(i for i in b if memoire.est_besoin(b[i]) and b[i].statut not in clos
                        and i in a and a[i].statut in clos),
        lots_repousses=sorted(i for i in b if memoire.est_lot(b[i]) and b[i].statut not in clos
                              and i in a and a[i].statut not in clos),
        taches_deplacees=sorted((t, lots_a[t], lots_b[t]) for t in lots_b if t in lots_a and lots_a[t] != lots_b[t]),
        reserve_avant=sorted(e.id for e in memoire.reserve(memoire.Graphe(avant))),
        reserve_apres=sorted(e.id for e in memoire.reserve(memoire.Graphe(apres))),
    )


def _ids(ids: list[str]) -> str:
    """Un nombre, puis ses identifiants, les `IDS_MONTRES` premiers."""
    if not ids:
        return "0"
    reste = trad(", et {n} autre(s)", n=len(ids) - IDS_MONTRES) if len(ids) > IDS_MONTRES else ""
    return f"{len(ids)} — {', '.join(ids[:IDS_MONTRES])}{reste}"


def _par_forme(mesure: dict[str, list[str]]) -> str:
    total = sum(len(v) for v in mesure.values())
    detail = ", ".join(f"{trad(NOMS_DES_FORMES[f])} {len(mesure[f])}" for f in FORMES if mesure[f])
    return f"{total} ({detail})" if detail else "0"


def lignes_de_la_part(part: Part) -> list[str]:
    """La part calculée telle que le dossier la donne, une mesure par ligne."""
    return [
        trad("- entrées ouvertes : {n}", n=_par_forme(part.ouvertes)),
        trad("- entrées closes : {faites} faites, {abandonnees} abandonnées", faites=_par_forme(part.faites),
             abandonnees=_par_forme(part.abandonnees)),
        trad("- besoins rouverts, clos alors et ouverts aujourd'hui : {ids}", ids=_ids(part.rouverts)),
        trad("- lots repoussés, ouverts alors et toujours ouverts : {ids}", ids=_ids(part.lots_repousses)),
        trad("- tâches passées d'un lot à un autre : {ids}",
             ids=_ids([f"{t} ({x} → {y})" for t, x, y in part.taches_deplacees])),
        trad("- la réserve : {avant} besoin(s) alors, {apres} aujourd'hui ; entrés : {entres} ; sortis : {sortis}",
             avant=len(part.reserve_avant), apres=len(part.reserve_apres), entres=_ids(part.entres_en_reserve),
             sortis=_ids(part.sortis_de_reserve)),
    ]


def dossier(projet: config.Projet) -> str:
    """Ce que reçoit le relecteur de la revue de cap, qui n'a pas la
    conversation, en Markdown."""
    mem = memoire.Memoire.charger(projet.racine)
    champ = langue.mot(langue.CHAMPS, "revue-de-cap", langue.du_projet(projet))
    revue = derniere_revue(projet, mem)
    clos = memoire.lots_clos_depuis_la_revue_de_cap(mem)
    s = [trad("# Le dossier de la revue de cap"), ""]
    s += [trad("## La fenêtre"), ""]
    if revue is None:
        s.append(trad("Première revue : aucune entrée du journal ne porte le champ `{champ}` ; la fenêtre est tout "
                      "l'historique.", champ=champ))
    else:
        commit = revue.commit[:10] if revue.commit else trad("introuvable : l'entrée n'est pas encore commitée, "
                                                              "ou le clone est superficiel (`git fetch --unshallow`)")
        s.append(trad("Depuis la dernière revue de cap, {id} « {titre} », tenue à {lots} ; le commit qui l'a "
                      "écrite : {commit}.", id=revue.entree.id, titre=revue.entree.titre, lots=revue.lots,
                      commit=commit))
    ids = [e.id for e in clos]
    liste = ", ".join(ids[-LOTS_MONTRES:])
    if len(ids) > LOTS_MONTRES:
        liste = trad("… {liste}", liste=liste)
    s.append(trad("Lots clos depuis : {n}{liste}.", n=len(clos), liste=f" — {liste}" if ids else ""))
    s += ["", trad("## La part calculée"), ""]
    avant = memoire.Memoire(projet.racine, None)
    if revue is None:
        s.append(trad("Le backlog d'aujourd'hui, comparé à une mémoire vide : c'est la première revue."))
    elif revue.commit is None:
        s.append(trad("Le backlog d'aujourd'hui, comparé à une mémoire vide : le commit de la dernière revue est "
                      "introuvable."))
    else:
        avant = memoire.Memoire.charger(projet.racine, rev=revue.commit)
        s.append(trad("Le backlog d'aujourd'hui, comparé à celui du commit de la dernière revue ({commit}). Si les "
                      "ouvertures rattrapent les fermetures, c'est la première suggestion.", commit=revue.commit[:10]))
    s += [""] + lignes_de_la_part(part_calculee(avant, mem))
    s += ["", trad("## Le but écrit"), "",
          trad("La mesure de tout le reste. Un projet qui ne l'a écrit nulle part reçoit d'abord cette suggestion : "
               "l'écrire."), ""]
    s += [f"- {x}" for x in sources_du_but(projet, mem)] or [trad("- rien : aucun de ces fichiers n'existe")]
    depuis = f"{revue.commit[:10]}..HEAD " if revue is not None and revue.commit else ""
    s += ["", trad("## Les commandes du reste"), "",
          trad("Le reste se lit par ses commandes, pas en entier :"), "",
          trad("- la feuille de route : `python3 .socle/socle roadmap --format markdown` ;"),
          trad("- l'index du backlog, et l'`origine` de chaque entrée : `python3 .socle/socle show --index "
               "backlog` ;"),
          trad("- l'effort, par dossier : `git log --shortstat --format='%h %ad %s' --date=short {depuis}-- "
               "<dossier>` ;", depuis=depuis),
          trad("- le journal, par mot : `grep -rn \"<mot>\" {journal}/` ;", journal=projet.chemins.journal),
          trad("- les décisions : `python3 .socle/socle show --index decisions` ; une entrée : `python3 "
               ".socle/socle show <ID>`."),
          "", trad("## Ce que tu rends"), "",
          trad("Au plus trois suggestions, la plus utile d'abord, chacune avec ce qu'elle propose, sa preuve "
               "(chiffrée, avec les identifiants, commits et commandes qui la redonnent) et ce qu'elle changerait. "
               "« Rien à suggérer » est une réponse. Puis, en quelques lignes, ce que tu as regardé sans rien "
               "trouver. Interdits : écrire dans le dépôt, ouvrir une entrée, une suggestion sans preuve."),
          "", trad("## Le champ de l'entrée du journal"), ""]
    valeur = memoire.valeur_de_revue_de_cap(mem)
    if valeur:
        s.append(trad("L'entrée du journal de cette revue porte, sur sa ligne de métadonnées, `{champ} : {valeur}`.",
                      champ=champ, valeur=valeur))
    else:
        s.append(trad("Aucun lot au backlog : l'entrée du journal de cette revue n'a pas de champ `{champ}`.",
                      champ=champ))
    return "\n".join(s) + "\n"
