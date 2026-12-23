"""La lecture prouvée, en une seule fonction que partagent le
contrôle `memoire.lectures` et le hook de l'agent.

Une citation `ID@empreinte` vaut pour la version actuelle de l'entrée, ou
pour celle du commit de la plage où la citation paraît pour la première
fois : une demande répondue est gelée et ne peut plus suivre l'entrée
qu'elle cite. Une citation d'index (`backlog@…`, `decisions@…`) vaut pour
toute version de l'index dans la plage, sans l'entrée qui cite ni celles du
même type ajoutées après elle, ni, pour le backlog, sans celles que la
plage ajoute dans d'autres formes (ADR-0083) : l'index lu au début du
travail reste lu,
et le verdict ne dépend plus de la base choisie, sinon pour s'élargir avec
elle. Une citation déjà présente à la base dans la même
entrée (ou dans celle dont elle vient) ne se rejuge pas ; hors de toute
entrée, dans le même fichier.

La mémoire privée d'un commit public est celle que son verrou désigne
(ADR-0169) : une citation privée paraît avec le premier commit de la plage
dont la zone privée la porte. Un commit dont la zone privée ne se lit pas
ici le dit (`Plage.privee_lue`), et ce qu'il aurait prouvé ne se juge pas.
"""

from __future__ import annotations

from functools import cached_property
from pathlib import Path

from socle import config, memory as memoire, utils as outils


class Plage:
    """Les versions de la mémoire qu'une citation a pu lire : la base, chaque
    commit de la plage, dans l'ordre, et l'arbre. Les commits se chargent au
    besoin seulement."""

    def __init__(self, racine: Path, base: memoire.Memoire | None, courante: memoire.Memoire,
                 commits: list[str], privee_lue: bool = True):
        self.racine, self.base, self.courante, self.commits = racine, base, courante, commits
        # La zone privée s'est-elle lue à la base et à chaque commit chargé ?
        self.privee_lue = privee_lue
        self._charges: dict[str, memoire.Memoire] = {}
        self._rang = {sha: k for k, sha in enumerate(commits)}
        self._changeants: dict[str, list[str]] = {}

    def _log(self, *args: str) -> list[str]:
        """Les commits de la plage que `git log` retient, dans l'ordre."""
        if not self.commits:
            return []
        sortie = outils.git(self.racine, "log", "--format=%H", "--reverse", *args, self.commits[-1],
                            "--not", f"{self.commits[0]}^", check=False) if \
            outils.git_reussit(self.racine, "rev-parse", "--verify", "--quiet", f"{self.commits[0]}^") else \
            outils.git(self.racine, "log", "--format=%H", "--reverse", *args, self.commits[-1], check=False)
        return [sha for sha in sortie.split() if sha in self._rang]

    def a(self, sha: str) -> memoire.Memoire:
        if sha not in self._charges:
            from socle import private as prive

            self._charges[sha], lue = prive.memoire_entiere(config.Projet.charger(self.racine), sha)
            self.privee_lue = self.privee_lue and lue
        return self._charges[sha]

    @cached_property
    def _zone_privee(self) -> tuple[dict[tuple[str, str], tuple[int, bool]], dict[str, list[str]]]:
        """La zone privée au fil de la plage, en un seul passage qui n'analyse
        à chaque commit que les fichiers qu'il y change : pour chaque citation,
        par le fichier et par l'entrée qui la portent, le rang où elle paraît,
        et si elle y donne l'empreinte d'une entrée privée d'alors ; par type
        d'entrée, les commits qui en changent une. Le dépôt public n'a pas
        cette histoire, ou l'a chiffrée ; charger la mémoire de chaque commit
        coûterait des secondes et des centaines de mégaoctets."""
        from socle import private as prive

        projet, parutions, changeants = config.Projet.charger(self.racine), {}, {}
        avant: dict[str, str] = {}
        versions: dict[str, set[str]] = {}
        for sha in self._log("--", config.FORMAT_ACTUEL.prive_lock, config.FORMAT_ACTUEL.prive):
            zone = prive.zone_a(projet, sha)
            if zone is None:
                self.privee_lue = False
                continue
            changes = {c for c in {*zone, *avant}
                       if zone.get(c) != avant.get(c) and memoire.couche_attendue(c) is not None}
            for type_ in {e.type for c in changes if c not in zone for e in memoire.analyser(c, avant[c]).entrees}:
                changeants.setdefault(type_, []).append(sha)
            fichiers = [memoire.analyser(c, zone[c]) for c in changes if c in zone]
            versions.update((e.id, memoire.empreintes_entree(e)) for f in fichiers for e in f.entrees)
            for type_ in {e.type for f in fichiers for e in f.entrees}:
                changeants.setdefault(type_, []).append(sha)
            for porteur, texte in ((p, t) for f in fichiers
                                   for p, t in ((f.chemin, f.texte), *((e.id, e.texte) for e in f.entrees))):
                for cible, h, _ in memoire.citations(texte) + memoire.citations_index(texte):
                    parutions.setdefault((porteur, f"{cible}@{h}"), (self._rang[sha], h in versions.get(cible, ())))
            avant = zone
        return parutions, changeants

    def parution_privee(self, chemin: str, citation: str, soi: memoire.Entree | None) -> tuple[int, bool] | None:
        """Pour une citation de la zone privée, le rang du commit où elle
        paraît, comme `parution`, et si elle y donnait bien l'empreinte d'une
        entrée privée."""
        parutions = self._zone_privee[0]
        return min((parutions[p, citation] for p in (chemin, soi.id if soi else chemin) if (p, citation) in parutions),
                   default=None)

    def parution(self, chemin: str, citation: str, soi: memoire.Entree | None) -> int | None:
        """Le rang du commit où la citation paraît pour la première fois :
        dans ce fichier, ou dans l'entrée qui la porte, où qu'elle soit alors
        (un sujet créé puis rangé avec les clos sur la même branche)."""
        if memoire.est_prive(chemin):
            privee = self.parution_privee(chemin, citation, soi)
            return privee[0] if privee else None
        # `git log -S` trouve les commits où le nombre d'occurrences change,
        # sans charger la mémoire de chacun. Un déplacement renomme le
        # fichier sans suivre son histoire : l'entrée qui porte la citation,
        # cherchée partout, donne la parution la plus ancienne.
        rangs = []
        for sha in self._log(f"-S{citation}", "--", chemin):
            texte = outils.lire_a(self.racine, sha, chemin)
            if texte and citation in texte:
                rangs.append(self._rang[sha])
                break
        if soi is not None:
            for sha in self._log(f"-S{citation}"):
                if rangs and self._rang[sha] >= rangs[0]:
                    break
                porteuse = self.a(sha).entree(soi.id)
                if porteuse is not None and citation in porteuse.texte:
                    rangs.append(self._rang[sha])
                    break
        return min(rangs) if rangs else None

    def changeant(self, type_: tuple[str, ...]) -> list[str]:
        """Les commits de la plage qui touchent un fichier où vivent des
        entrées de ce type : l'index ne change qu'avec eux."""
        if type_ not in self._changeants:
            self._changeants[type_] = self._changeant(type_)
        return self._changeants[type_]

    def _changeant(self, type_: tuple[str, ...]) -> list[str]:
        # Les décisions et les sujets du backlog vivent un par fichier : leur
        # dossier entier, pour ceux ajoutés en route.
        lieux = sorted({memoire.dossier_propre(c) or c for m in (self.courante, self.base) if m is not None
                        for c, f in m.fichiers.items() if any(e.type in type_ for e in f.entrees)})
        if not lieux:
            return []
        res = self._log("--", *lieux)
        if any(memoire.est_prive(c) for c in lieux):
            res += [sha for t in type_ for sha in self._zone_privee[1].get(t, ())]
        return sorted(set(res), key=self._rang.__getitem__)


def entree_englobante(mem: memoire.Memoire, chemin: str, ligne: int) -> memoire.Entree | None:
    """L'entrée qui porte la ligne : la plus profonde de celles qui l'englobent."""
    f = mem.fichiers.get(chemin)
    if f is None:
        return None
    dedans = [e for e in f.entrees if e.ligne <= ligne <= e.ligne + e.texte.count("\n")]
    return max(dedans, key=lambda e: e.ligne) if dedans else None


def deja_citee(soi: memoire.Entree | None, citation: str, avant: memoire.Memoire | None, texte_avant: str) -> bool:
    """La citation était là avant, dans la même entrée ou dans celle dont
    elle vient (une entrée basculée en privé, un sujet archivé) ; hors de
    toute entrée, dans le même fichier. Recopiée d'une autre entrée du
    fichier, elle se juge."""
    if soi is None:
        return citation in texte_avant
    if avant is None:
        return False
    defs = avant.definitions()
    # Une entrée renumérotée (ADR-0083) garde ce qu'elle citait sous son
    # ancien numéro.
    return any(ident in defs and citation in defs[ident][0].texte
               for ident in (soi.id, *soi.depuis, *soi.anciens))


def entree_lue(plage: Plage, chemin: str, soi: memoire.Entree | None, ident: str, h: str) -> bool:
    """`ident@h` désigne la version actuelle de l'entrée, ou celle du commit
    où la citation paraît : son empreinte sans la ligne de métadonnées, ou
    celle du texte entier, que portent les citations d'avant D-0086. Un
    ancien numéro (ADR-0083) se résout : son empreinte se juge contre
    l'entrée qui le porte, comme celle de l'identifiant actuel."""
    e = plage.courante.resoudre(ident)
    if e is not None and h in memoire.empreintes_entree(e):
        return True
    if memoire.est_prive(chemin) and (plage.parution_privee(chemin, f"{ident}@{h}", soi) or (0, False))[1]:
        return True
    k = plage.parution(chemin, f"{ident}@{h}", soi)
    if k is None:
        return False
    e = plage.a(plage.commits[k]).resoudre(ident)
    return e is not None and h in memoire.empreintes_entree(e)


def _empreintes(m: memoire.Memoire, index: str, soi: memoire.Entree | None,
                base: memoire.Memoire | None = None, en_public: bool = False) -> set[str]:
    """L'index d'une version tel qu'affiché, sans l'entrée qui cite, et sans
    les entrées du même type ajoutées après elle : elle ne pouvait pas les
    lire, et elles ne périment pas sa lecture. Pour le backlog, aussi sans
    les entrées que la plage ajoute à la base dans une ou plusieurs formes,
    chacune toutes ensemble : un besoin, sa tâche et leur lot s'écrivent dans
    un ordre que leurs numéros ne disent pas d'une forme à l'autre
    (ADR-0083) ; une entrée renumérotée n'est pas ajoutée. `en_public`, une
    citation d'un fichier public : l'index sans ses entrées privées vaut
    aussi, le seul que voie une session sans accès à elles (ADR-0169)."""
    prives = frozenset(e.id for e in m.entrees(memoire.INDEX_TYPES[index]) if e.prive) if en_public else frozenset()
    if soi is None:
        return {memoire.empreinte_index(m, index, set(s)) for s in {frozenset(), prives}}
    sauf = {soi.id}
    apres = {n for n, d in m.definitions().items() if d[0].type == soi.type and n > soi.id}
    variantes = {frozenset(), frozenset(sauf), frozenset(apres), frozenset(sauf | apres)}
    if base is not None and index == "backlog":
        connus = set(base.definitions())
        neufs: dict[str, set[str]] = {}
        for e in m.entrees(memoire.BACKLOG):
            if e.id not in connus and not any(a in connus for a in e.anciens):
                neufs.setdefault(e.type, set()).add(e.id)
        # Chaque partie des formes ajoutées, de proche en proche.
        for forme in sorted(neufs):
            variantes |= {v | frozenset(neufs[forme]) for v in variantes}
    variantes |= {v | prives for v in variantes}
    return {memoire.empreinte_index(m, index, set(s)) for s in variantes}


def index_lu(plage: Plage, chemin: str, soi: memoire.Entree | None, index: str, h: str) -> bool:
    """`index@h` désigne une version de l'index dans la plage : la base, un
    commit de la plage ou l'arbre. Une lecture de l'index prouve qu'il a
    été consulté, pas une version de son contenu : celle d'un commit
    postérieur à la citation, relue en route, vaut aussi."""
    en_public = not memoire.est_prive(chemin)
    for m in (plage.courante, plage.base):
        if m is not None and h in _empreintes(m, index, soi, plage.base, en_public):
            return True
    # Du plus récent au plus ancien : la version lue est le plus souvent la
    # dernière.
    return any(h in _empreintes(plage.a(sha), index, soi, plage.base, en_public)
               for sha in reversed(plage.changeant(memoire.INDEX_TYPES[index])))
