"""Les versions du socle : ce que dit un numéro, et la dernière que le dépôt
public a publiée (ADR-0164).

`X.Y.Z` : `Z` monte pour des corrections qui ne demandent rien, `Y` quand la
mise à jour vaut la peine ou qu'une de ses notes demande un geste. Un projet
en retard l'apprend au démarrage, sans clone : les étiquettes du dépôt
public (`v<numéro>`) se lisent par `git ls-remote`. Sans réponse, rien n'est
dit : une version qu'on ne sait pas lire n'est pas une version manquée.
"""

from __future__ import annotations

import os
import re
import subprocess

from socle import config
from socle.messages import trad

# Le dépôt public où chaque version se publie, sous l'étiquette `v<numéro>`.
DEPOT = "https://github.com/theodubus/socle"
# Le démarrage d'une session n'attend pas davantage, en secondes.
DELAI = 5

NUMERO = re.compile(r"(\d+)\.(\d+)\.(\d+)")
Numero = tuple[int, int, int]


def numero(texte: str | None) -> Numero | None:
    """`X.Y.Z` en trois entiers, qui se comparent ; `None` pour toute autre
    forme."""
    m = NUMERO.fullmatch(texte or "")
    return (int(m[1]), int(m[2]), int(m[3])) if m else None


def vaut_la_peine(en_place: Numero, publiee: Numero) -> bool:
    """Passer de `en_place` à `publiee` vaut-il la peine ? Oui dès que l'un
    des deux premiers chiffres a monté ; le troisième seul, des corrections
    qui peuvent attendre."""
    return publiee[:2] > en_place[:2]


def references(depot: str, motif: str, delai: float = DELAI) -> list[str] | None:
    """Les références de `depot` que `motif` désigne, lues sans clone ;
    `None` sans sa réponse dans le délai. Aucune invite d'identifiants."""
    try:
        r = subprocess.run(["git", "ls-remote", "--refs", depot, motif], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=delai,
                           env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    except (subprocess.TimeoutExpired, OSError):
        return None
    return [ligne.partition("\t")[2] for ligne in r.stdout.splitlines()] if r.returncode == 0 else None


def derniere_publiee(depot: str, delai: float = DELAI) -> Numero | None:
    """La plus haute version que `depot` porte en étiquette ; `None` sans sa
    réponse dans le délai, ou sans étiquette de version."""
    etiquettes = (r.removeprefix("refs/tags/v") for r in references(depot, "refs/tags/v*", delai) or [])
    return max((n for n in map(numero, etiquettes) if n), default=None)


def retard(projet: config.Projet) -> tuple[bool, str] | None:
    """Le retard du projet sur la dernière version publiée : si la mise à
    jour vaut la peine, et la ligne de l'état qui le dit ; `None` à jour ou
    sans réponse. Rien ne se demande au réseau en mode amont, où le moteur
    est la source, ni pour un projet dont l'origine n'est pas en ligne."""
    from socle import links as liens

    en_place = numero(projet.lock.get("version"))
    if projet.mode == config.MODE_AMONT or en_place is None or not liens.url_depot(projet):
        return None
    publiee = derniere_publiee(DEPOT)
    if publiee is None or publiee <= en_place:
        return None
    dites = {"publiee": ".".join(map(str, publiee)), "en_place": ".".join(map(str, en_place))}
    if vaut_la_peine(en_place, publiee):
        return True, trad("mise à jour du socle : la version {publiee} est sortie, ce projet a la {en_place}, et elle "
                          "vaut la peine — le dire à l'humain en une ligne, une fois dans la session, sous "
                          "« Ensuite : » et jamais sous « Pour toi : », avec la phrase qui la lance quand il le "
                          "voudra : « mets à jour le socle » ; ne pas la lancer sans lui", **dites)
    return False, trad("mise à jour du socle : la version {publiee} est sortie, ce projet a la {en_place} ; des "
                       "corrections seulement, rien à en dire à l'humain", **dites)
