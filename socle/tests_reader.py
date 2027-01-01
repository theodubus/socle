"""Lecture des fonctions de test, paramétrée par l'adaptateur.

Le moteur ne connaît aucun langage : l'adaptateur déclare la forme d'une
fonction (`function`, dont le premier groupe trouvé est le nom), d'un
attribut (`attribute`), ce qui marque un test (`marker_attribute`,
`marker_name`, ou `marker_line` sur la ligne qui le définit, pour
`test("…", …)` ou `it "…" do`), ce qui précède la table d'un test
paramétré (`table`), la forme d'un bloc (`braces`, `indent` ou
`end`), ses littéraux (`strings`) et ses commentaires de fin de ligne
(`line_comment`), ce qui ouvre un module de tests dans un fichier de code
(`test_module`, le `#[cfg(test)]` de Rust), et ce qui compte comme
assertion. Le moteur fournit
seulement les mécanismes génériques : l'extraction d'un bloc et la
transitivité des assertions (un test qui appelle une aide qui affirme,
affirme).
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field


@dataclass
class Fonction:
    nom: str
    fichier: str
    ligne: int
    attributs: list[str]
    corps: str
    est_test: bool = False
    lignes_corps: list[str] = field(default_factory=list)
    fin: int = 0  # dernière ligne de la fonction, 1 pour la première du fichier
    entete: str = ""  # la ligne qui la définit, sans la table d'un test paramétré
    debut: int = 0  # première ligne, attributs et commentaires au-dessus compris
    table: str = ""  # la table de valeurs d'un test paramétré (`test.each(…)("…", …)`)


# Les littéraux et le commentaire de fin de ligne, par défaut ceux de Rust :
# une accolade dans une chaîne ne compte pas.
LITTERAUX = r'"(?:\\.|[^"\\])*"' + r"|'(?:\\.|[^'\\])'"
LITTERAUX_D_UNE_LIGNE = LITTERAUX.replace(r'[^"\\]', r'[^"\\\n]')
COMMENTAIRE = r"//.*$"
# Une chaîne de plusieurs lignes entre guillemets triples (Kotlin, Java, C#),
# qu'aucun motif de littéral d'une ligne ne suit : l'URL d'un JSON y passerait
# pour un commentaire, et la suite du fichier se lirait à l'envers.
CHAINE_TRIPLE = r'"""[\s\S]*?""""*'


def _sans_litteraux(ligne: str, litteraux: str = LITTERAUX, commentaire: str = COMMENTAIRE) -> str:
    ligne = re.sub(litteraux, '""', ligne)
    return re.sub(commentaire, "", ligne) if commentaire else ligne


def _masquer(ligne: str, litteraux: str = LITTERAUX, commentaire: str = COMMENTAIRE) -> str:
    """La ligne, ses littéraux et son commentaire de fin effacés par des
    espaces : ses colonnes restent celles de la ligne."""
    def blanc(m):
        return " " * len(m.group(0))

    ligne = re.sub(litteraux, blanc, ligne)
    return re.sub(commentaire, blanc, ligne) if commentaire else ligne


# Entre parenthèses, une accolade ouverte après l'un de ces signes ouvre une
# valeur, pas un corps : la déstructuration d'un paramètre (`({ page }) =>`)
# ou sa valeur par défaut (`= {}`), un objet passé en argument
# (`test('x', { tag }, …)`), un type (`: { page: Page }`), un élément de
# tableau. Le corps d'une fonction passée en argument suit `=>`, `)` ou un
# mot (B-0409).
AVANT_UNE_VALEUR = frozenset("(,=:[")


def _sans_chaines_longues(texte: str, cfg: dict) -> list[str]:
    """Les lignes du texte, chaque chaîne entre guillemets triples et chaque
    chaîne brute de Rust effacées par des espaces, aux mêmes colonnes : lues
    ligne par ligne, leurs guillemets s'apparient de travers, et une accolade
    de leur contenu fermerait la fonction qui les porte (B-0534). Les
    commentaires et les autres chaînes se sautent, qui peuvent en citer
    l'ouverture. Une chaîne brute n'est cherchée que sans `strings` déclaré,
    qui dit alors les chaînes du langage ; sans lui, une chaîne ordinaire
    finit à sa ligne : un guillemet mal apparié (`"${ids.joinToString(",")}"`)
    n'y coûte que la sienne. Une chaîne longue qui couvrirait l'en-tête d'une
    fonction n'en est pas une, mais le code entre deux d'entre elles, une
    fermante prise plus haut pour une ouvrante : elle reste telle quelle."""
    longues = [CHAINE_TRIPLE] if "strings" in cfg else [CHAINE_BRUTE.pattern, CHAINE_TRIPLE]
    commentaire = cfg.get("line_comment", COMMENTAIRE)
    sautes = [cfg.get("block_comment"), cfg.get("strings", LITTERAUX_D_UNE_LIGNE),
              f"(?m:{commentaire})" if commentaire else None]
    motif = re.compile(f"(?P<longue>{'|'.join(longues)})|" + "|".join(f"(?:{s})" for s in sautes if s))
    en_tete = re.compile(cfg["function"])

    def effacer(m: re.Match) -> str:
        chaine = m.group(0)
        if not m["longue"] or any(map(en_tete.match, chaine.splitlines()[1:])):
            return chaine
        return re.sub(r"\S", " ", chaine)

    return motif.sub(effacer, texte).splitlines()


def _bloc_accolades(lignes: list[str], i: int, litteraux: str = LITTERAUX,
                    commentaire: str = COMMENTAIRE, nues: list[str] | None = None) -> tuple[list[str], int]:
    """Le corps entre l'accolade qui l'ouvre et sa fermante, signature
    exclue. Une accolade ouverte entre parenthèses après un signe
    d'`AVANT_UNE_VALEUR` n'est pas le corps : elle se saute jusqu'à sa
    fermante (B-0409). Sans accolade avant la fin de l'instruction (un `;`
    hors de toute parenthèse ou crochet : `fn f(x: [u8; 4]) {` en a un
    dedans ; ou, après une flèche `=>`, une ligne qui finit par la
    parenthèse qui ferme la dernière ouverte), le corps est l'instruction
    elle-même : une flèche sans accolades de JavaScript. Les accolades se
    comptent sur `nues`, les mêmes lignes sans leurs chaînes longues
    (`_sans_chaines_longues`), quand l'appelant les donne."""
    nues = lignes if nues is None else nues
    profondeur, debut, colonne, parentheses, valeur, precedent = 0, None, 0, 0, 0, ""
    fleche = False
    for j in range(i, len(lignes)):
        if debut is None and not valeur and fleche and parentheses <= 0 and precedent == ")" and j > i:
            return lignes[i:j], j - 1  # une flèche sans accolades ni `;`, finie à sa ligne
        for k, c in enumerate(_masquer(nues[j], litteraux, commentaire)):
            if debut is not None:
                profondeur += (c == "{") - (c == "}")
                if profondeur == 0:
                    return _couper(lignes[debut : j + 1], colonne), j
                continue
            if valeur:
                valeur += (c == "{") - (c == "}")
            elif c in "([":
                parentheses += 1
            elif c in ")]":
                parentheses -= 1
            elif c == ";" and parentheses <= 0:
                return lignes[i : j + 1], j  # une instruction, sans bloc
            elif c == "{" and parentheses > 0 and precedent in AVANT_UNE_VALEUR:
                valeur = 1
            elif c == "{":
                debut, colonne, profondeur = j, k, 1
            elif c == ">" and precedent == "=":
                fleche = True
            if not c.isspace():
                precedent = c
    if debut is None and not valeur and fleche and parentheses <= 0 and precedent == ")":
        return lignes[i:], len(lignes) - 1
    return (_couper(lignes[debut:], colonne) if debut is not None else []), len(lignes) - 1


def _bloc_expression(lignes: list[str], i: int, debut: str, litteraux: str = LITTERAUX,
                     commentaire: str = COMMENTAIRE, nues: list[str] | None = None) -> tuple[list[str], int]:
    """Le corps d'une fonction écrite en expression (`fun f(x: Int) = 2 * x`) :
    ce qui suit le `=` sur sa ligne, puis les lignes suivantes plus indentées
    qu'elle. Tant qu'une accolade ou une parenthèse qu'elle a ouverte reste
    ouverte (`= runTest { … }`), chaque ligne en est, vide ou non, jusqu'à
    celle qui la ferme (B-0509) ; jamais fermée jusqu'à la fin du fichier,
    elle ne compte pas. Dans une classe, l'accolade de la classe peut la
    fermer, comme pour une fonction à bloc. L'adaptateur le dit
    par `expression_body`, dont le premier groupe est ce début du corps.
    Une accolade d'une chaîne longue a pu la fermer trop tôt : lue sur `nues`
    (comme pour `_bloc_accolades`), elle va alors plus loin (B-0534)."""
    marge = len(lignes[i]) - len(lignes[i].lstrip())

    def lire(vues: list[str] | None) -> tuple[list[str], int, int]:
        def ouvertes(avant: int, ligne: str) -> int:
            nu = _masquer(ligne, litteraux, commentaire)
            return max(0, avant + sum((c in "({") - (c in ")}") for c in nu))

        corps, j, ouvert = ([debut] if debut.strip() else []), i, 0
        if vues is not None:
            ouvert = ouvertes(0, vues[i][len(lignes[i]) - len(debut):])
        while j + 1 < len(lignes):
            suite = lignes[j + 1]
            if not ouvert and not (suite.strip() and len(suite) - len(suite.lstrip()) > marge):
                break
            j += 1
            corps.append(suite)
            ouvert = ouvertes(ouvert, vues[j]) if vues is not None else 0
        return corps, j, ouvert

    corps, fin, ouvert = lire(lignes)
    if ouvert:
        corps, fin, _ = lire(None)
    elif nues is not None:
        plus_loin = lire(nues)
        if not plus_loin[2] and plus_loin[1] > fin:
            corps, fin, _ = plus_loin
    return corps, fin


def _couper(bloc: list[str], colonne: int) -> list[str]:
    """Le bloc sans ce qui précède son accolade ouvrante, à `colonne` de sa
    première ligne."""
    if not bloc:
        return bloc
    premiere = bloc[0][colonne + 1:]
    return ([premiere] if premiere.strip() else []) + bloc[1:]


# Un bloc fermé par `end` (Ruby, Lua, Elixir…) : ce qui l'ouvre, en tête de
# ligne ou en `do` de fin de ligne ; ce qui le ferme.
OUVRE_FIN = re.compile(r"^\s*(?:def|class|module|if|unless|while|until|case|begin|for|function)\b"
                       r"|\bdo\s*(?:\|[^|]*\|)?\s*$"
                       # `r = if a … end` : une expression ouvre aussi un bloc
                       #.
                       r"|(?:[=(,]|\|\||&&|\breturn)\s*(?:if|unless|case|begin|while|until)\b")
FERME_FIN = re.compile(r"\bend\b")


def _bloc_fin(lignes: list[str], i: int, litteraux: str = LITTERAUX,
              commentaire: str = COMMENTAIRE) -> tuple[list[str], int]:
    """Le corps d'un bloc ouvert sur la ligne `i` et fermé par son `end`."""
    profondeur = 0
    for j in range(i, len(lignes)):
        ligne = _sans_litteraux(lignes[j], litteraux, commentaire)
        profondeur += len(OUVRE_FIN.findall(ligne)) - len(FERME_FIN.findall(ligne))
        if profondeur <= 0:
            return lignes[i + 1 : j], j
    return lignes[i + 1 :], len(lignes) - 1


def _bloc_indentation(lignes: list[str], i: int) -> tuple[list[str], int]:
    retrait = len(lignes[i]) - len(lignes[i].lstrip())
    res, fin = [], i
    j = i + 1
    # La signature peut continuer sur plusieurs lignes jusqu'au `:` ; un
    # corps écrit sur la même ligne (`def test_x(self): …`) est le seul corps
    #.
    while j < len(lignes) and j - i < 20:
        signature = re.sub(r"\s+#.*$", "", lignes[j - 1]).rstrip()
        if signature.endswith(":"):
            break
        une_ligne = re.search(r"\)\s*(?:->[^:]*)?:\s*(\S.*)$", signature)
        if une_ligne:
            return [une_ligne.group(1)], j - 1
        j += 1
    for k in range(j, len(lignes)):
        l = lignes[k]
        if not l.strip():
            res.append(l)
            continue
        if len(l) - len(l.lstrip()) <= retrait:
            break
        res.append(l)
        fin = k
    while res and not res[-1].strip():
        res.pop()
    return res, fin


def texte_nu(texte: str, cfg: dict) -> list[str]:
    """Les lignes du texte, ses chaînes et ses commentaires, même de plusieurs
    lignes, effacés par des espaces aux mêmes colonnes : une parenthèse qui y
    reste est du code."""
    longues = [CHAINE_TRIPLE] if "strings" in cfg else [CHAINE_BRUTE.pattern, CHAINE_TRIPLE]
    commentaire = cfg.get("line_comment", COMMENTAIRE)
    motifs = [cfg.get("block_comment"), *longues, cfg.get("strings", LITTERAUX_D_UNE_LIGNE),
              f"(?m:{commentaire})" if commentaire else None]
    return re.sub("|".join(f"(?:{m})" for m in motifs if m), lambda m: re.sub(r"\S", " ", m.group(0)),
                  texte).splitlines()


def _fermante(nu: list[str], i: int, k: int, ouverts: int = 0, chevrons: bool = False) -> tuple[int, int] | None:
    """Où se ferme, dans un texte nu, ce qu'ouvre le signe de la ligne `i` à la
    colonne `k`, ou ce qui reste déjà ouvert là (`ouverts`) : la ligne et la
    colonne qui suit la fermante ; `None` si rien ne le ferme. Dans un type,
    les `chevrons` ouvrent et ferment aussi, sauf celui d'une flèche (`=>`)."""
    for j in range(i, len(nu)):
        for n in range(k if j == i else 0, len(nu[j])):
            signe = nu[j][n]
            ouverts += (signe in "([{") - (signe in ")]}")
            if chevrons:
                ouverts += (signe == "<") - (signe == ">" and nu[j][n - 1:n] != "=")
            if ouverts <= 0:
                return j, n + 1
    return None


def derniere_ligne(nu: list[str], i: int, k: int) -> int:
    """La ligne où se ferme ce que la ligne `i` d'un texte nu laisse ouvert à
    partir de la colonne `k` : elle-même si elle n'ouvre rien, ou si rien ne
    le ferme."""
    ouverts = 0
    for j in range(i, len(nu)):
        reste = nu[j][k if j == i else 0:]
        ouverts += sum(c in "([{" for c in reste) - sum(c in ")]}" for c in reste)
        if ouverts <= 0:
            return j
    return i


def _annotations_longues(lignes: list[str], nu: list[str], attribut: re.Pattern, fonction: re.Pattern,
                         dans_une_chaine: set[int]) -> dict[int, int]:
    """Les attributs écrits sur plusieurs lignes (`@CsvSource(`, puis une
    valeur par ligne), la dernière ligne de chacun vers sa première (B-0567).
    Un attribut va jusqu'à la fermeture de ce qu'il ouvre, seul sur sa
    dernière ligne ; un autre se lit sur sa première, comme un attribut
    qu'une fonction couperait, signe d'une parenthèse mal lue."""
    res = {}
    for i, ligne in enumerate(lignes):
        m = attribut.match(ligne)
        if not m or i in dans_une_chaine:
            continue
        debut = nu[i][:m.end()]
        ouverts = sum(c in "([{" for c in debut) - sum(c in ")]}" for c in debut)
        j, k = i, m.end()
        if ouverts > 0:
            ou = _fermante(nu, j, k, ouverts)
        else:
            k += len(re.match(r"[\w.:]*", nu[i][k:]).group(0))
            ou = _fermante(nu, j, k) if nu[i][k:k + 1] in ("(", "[") else None
        if ou is None:
            continue
        j, k = ou
        if j > i and not nu[j][k:].strip() and not any(
                fonction.match(lignes[n]) for n in range(i + 1, j + 1) if n not in dans_une_chaine):
            res[j] = i
    return res


def _apres_la_table(lignes: list[str], nu: list[str], i: int, table: re.Pattern,
                    litteraux: str) -> tuple[str, str, int, int] | None:
    """Un test paramétré dont la table précède la description
    (`test.each([…])("…", …)`, la table sur une ligne ou plusieurs, entre
    parenthèses ou en gabarit, après son type entre chevrons s'il y en a un) :
    sa ligne sans sa table, la table, puis la ligne et la colonne où reprend
    l'appel. `None` pour une autre ligne.
    L'adaptateur le dit par `table`, ce qui précède la table, dont le premier
    groupe est ce qui reste de la ligne."""
    m = table.match(lignes[i])
    if not m:
        return None

    def suivant(j: int, k: int) -> tuple[int, int] | None:
        """Le premier signe à partir de là, blancs et fins de ligne sautés."""
        while j < len(lignes):
            reste = lignes[j][k:]
            if reste.strip():
                return j, k + len(reste) - len(reste.lstrip())
            j, k = j + 1, 0
        return None

    ou = suivant(i, m.end())
    if ou and lignes[ou[0]][ou[1]] == "<":
        fin = _fermante(nu, *ou, chevrons=True)
        ou = suivant(*fin) if fin else None
    if ou is None:
        return None
    j, k = ou
    if lignes[j][k] == "(":
        fin = _fermante(nu, j, k)
    else:
        gabarit = re.compile(litteraux).match("\n".join([lignes[j][k:], *lignes[j + 1:]]))
        sauts = gabarit.group(0).split("\n") if gabarit else []
        fin = (j + len(sauts) - 1, len(sauts[-1]) + (k if len(sauts) == 1 else 0)) if sauts else None
    appel = suivant(*fin) if fin else None
    if appel is None or lignes[appel[0]][appel[1]] != "(":
        return None
    description = suivant(appel[0], appel[1] + 1)
    if description is None:
        return None
    morceaux = [lignes[j][k:], *lignes[j + 1:fin[0]], lignes[fin[0]][:fin[1]]] if fin[0] > j else \
        [lignes[j][k:fin[1]]]
    return f"{m.group(1)}({lignes[description[0]][description[1]:]}", "\n".join(morceaux), *appel


def extraire(texte: str, fichier: str, cfg: dict) -> list[Fonction]:
    fn_re = re.compile(cfg["function"])
    attr_re = re.compile(cfg["attribute"]) if cfg.get("attribute") else None
    comm_re = re.compile(cfg["comment"]) if cfg.get("comment") else None
    marque_attr = re.compile(cfg["marker_attribute"]) if cfg.get("marker_attribute") else None
    marque_nom = re.compile(cfg["marker_name"]) if cfg.get("marker_name") else None
    marque_ligne = re.compile(cfg["marker_line"]) if cfg.get("marker_line") else None
    expression = re.compile(cfg["expression_body"]) if cfg.get("expression_body") else None
    table_re = re.compile(cfg["table"]) if cfg.get("table") else None
    litteraux, commentaire = cfg.get("strings", LITTERAUX), cfg.get("line_comment", COMMENTAIRE)
    lignes = texte.splitlines()
    dans_une_chaine = _lignes_dans_une_chaine(texte, cfg)
    nues = _sans_chaines_longues(texte, cfg) if cfg.get("block", "braces") == "braces" else lignes
    nu = texte_nu(texte, cfg) if attr_re or table_re else []
    longues = _annotations_longues(lignes, nu, attr_re, fn_re, dans_une_chaine) if attr_re else {}
    res = []
    for i, ligne in enumerate(lignes):
        if i in dans_une_chaine:
            continue
        sans_table = _apres_la_table(lignes, nu, i, table_re, litteraux) if table_re else None
        entete, table, d, colonne = sans_table or (ligne, "", i, 0)
        m = fn_re.match(entete)
        if not m:
            continue
        nom = next((g for g in m.groups() if g), None) if m.groups() else m.group(0)
        if not nom:
            continue
        attributs, j = [], i - 1
        while j >= 0:
            l = lignes[j]
            if j in longues:
                attributs.insert(0, "\n".join(lignes[longues[j]:j + 1]).strip())
                j = longues[j]
            elif attr_re and attr_re.match(l):
                attributs.insert(0, l.strip())
            elif comm_re and comm_re.match(l):
                pass
            else:
                break
            j -= 1
        bloc = cfg.get("block", "braces")
        # Le corps d'un test paramétré se cherche après sa table, dont les
        # accolades et les parenthèses ne comptent pas.
        vues, vues_nues = lignes, nues
        if colonne:
            vues, vues_nues = ([*ls[:d], " " * colonne + ls[d][colonne:], *ls[d + 1:]] for ls in (lignes, nues))
        en_expression = expression.search(ligne) if expression else None
        if en_expression:
            corps, fin = _bloc_expression(lignes, i, ligne[en_expression.start(1):], litteraux, commentaire,
                                           nues)
        elif bloc == "indent":
            corps, fin = _bloc_indentation(vues, d)
        elif bloc == "end":
            corps, fin = _bloc_fin(vues, d, litteraux, commentaire)
        else:
            corps, fin = _bloc_accolades(vues, d, litteraux, commentaire, vues_nues)
        f = Fonction(nom=nom, fichier=fichier, ligne=i + 1, attributs=attributs,
                     corps="\n".join(corps), lignes_corps=corps, fin=fin + 1, entete=entete, debut=j + 2, table=table)
        f.est_test = bool(
            (marque_attr and any(marque_attr.search(a) for a in attributs))
            or (marque_nom and marque_nom.search(nom))
            or (marque_ligne and marque_ligne.search(entete))
        )
        res.append(f)
    return res


def attribut_nu(attribut: str, cfg: dict) -> str:
    """L'attribut, tel que se cherche ce qu'il fait (désactiver, affirmer) :
    sa première ligne entière, et les suivantes sans leurs chaînes, qui sont
    les valeurs d'une table."""
    premiere, *suite = attribut.split("\n")
    return "\n".join([premiere, *(re.sub(cfg.get("strings", LITTERAUX), '""', l) for l in suite)])




def _lignes_dans_une_chaine(texte: str, cfg: dict) -> set[int]:
    """Les lignes (à partir de 0) qui commencent à l'intérieur d'une chaîne
    ou d'un commentaire de plusieurs lignes : un `def` qui s'y trouve n'est
    pas une fonction, mais du texte (un banc peut garder le code de ses
    projets d'essai dans des chaînes). Les chaînes ne comptent que si
    l'adaptateur déclare aussi ses commentaires de fin de ligne, sautés
    d'abord : une apostrophe y ouvrirait une chaîne fantôme, qui cacherait
    les vraies fonctions jusqu'à la suivante. Sans rien de déclaré, rien
    n'est caché."""
    sures = cfg.get("strings") and cfg.get("line_comment")
    morceaux = [f"(?:{cfg['block_comment']})" if cfg.get("block_comment") else None,
                f"(?:{cfg['strings']})" if sures else None,
                f"(?P<fin>{cfg['line_comment']})" if sures else None]
    if not any(morceaux):
        return set()
    motif = re.compile("|".join(x for x in morceaux if x), re.M)
    debuts, n = [], 0
    for ligne in texte.splitlines(keepends=True):
        debuts.append(n)
        n += len(ligne)
    res = set()
    for m in motif.finditer(texte):
        if m.lastgroup == "fin" or "\n" not in m.group(0):
            continue
        a, b = m.span()
        res.update(i for i, d in enumerate(debuts) if a < d < b)
    return res


def sans_commentaires(texte: str, cfg: dict) -> str:
    """Le texte sans ses commentaires : les lignes de commentaire
    (`comment`), les commentaires de bloc (`block_comment` : `/* … */`, une
    docstring de Python) et de fin de ligne (`line_comment`, s'il est
    déclaré), les littéraux gardés. Un mot cité en commentaire n'appelle rien
    ni n'affirme rien."""
    litteraux = cfg.get("strings", LITTERAUX)
    if cfg.get("block_comment"):
        # Un commentaire de fin de ligne se saute ici en entier, comme un
        # littéral : une apostrophe y ouvrirait une chaîne fantôme jusqu'à la
        # suivante, et le code entre deux docstrings partirait avec elles. Les
        # chaînes de plusieurs lignes d'abord, qui peuvent porter un `//`.
        gardes = [CHAINE_TRIPLE, litteraux]
        if "strings" not in cfg:
            gardes.insert(0, CHAINE_BRUTE.pattern)
        if cfg.get("line_comment"):
            gardes.append(f"(?m:{cfg['line_comment']})")
        texte = re.sub(f"(?:{cfg['block_comment']})|({'|'.join(gardes)})", lambda m: m.group(1) or "", texte)
    comm_re = re.compile(cfg["comment"]) if cfg.get("comment") else None
    fin = re.compile(f"({litteraux})|(?:{cfg['line_comment']})") if cfg.get("line_comment") else None
    res = []
    for ligne in texte.splitlines():
        if comm_re and comm_re.match(ligne):
            continue
        res.append(fin.sub(lambda m: m.group(1) or "", ligne) if fin else ligne)
    return "\n".join(res)


# Les mots qui sont des valeurs, dans tous les langages des adaptateurs.
MOTS_VALEURS = r"\b(?:true|false|True|False|None|nil|null)\b"
NOMBRE = r"(?<![\w.])-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?(?![\w.])"


def litteraux(texte: str, cfg: dict) -> Counter:
    """Les valeurs écrites dans un texte, hors de ses commentaires : chaînes,
    nombres, booléens et nul, chacune autant de fois qu'elle y figure. Une
    valeur attendue vit aussi hors de la ligne d'assertion : dans une
    variable, une table, un paramètre."""
    motif = re.compile(f"({cfg.get('strings', LITTERAUX)})|({NOMBRE})|({MOTS_VALEURS})")
    return Counter(m.group(0) for m in motif.finditer(sans_commentaires(texte, cfg)))

def enonces(lignes: list[str], debut: re.Pattern, cfg: dict) -> dict[str, list[str]]:
    """Les énoncés qui commencent sur une ligne de `debut` (une assertion), en
    entier : prolongés tant qu'une parenthèse ou un crochet reste ouvert, et
    normalisés hors des littéraux (blancs retirés, virgule finale ôtée) ;
    pour chacun, sa première ligne, autant de fois qu'il vient. Une assertion
    reformatée garde son énoncé ; une valeur écrite sur une ligne de
    continuation en fait partie."""
    # Les commentaires restent : le commentaire par défaut, `//`, est une
    # division en Python, et l'ôter cacherait une valeur.
    litteraux = cfg.get("strings", LITTERAUX)
    blancs = re.compile(f"({litteraux})|\\s+")
    res: dict[str, list[str]] = {}
    for i, ligne in enumerate(lignes):
        if not debut.search(ligne):
            continue
        morceaux, profondeur = [], 0
        for suite in lignes[i : i + 50]:
            nu = re.sub(litteraux, '""', suite)
            morceaux.append(suite)
            profondeur += nu.count("(") + nu.count("[") - nu.count(")") - nu.count("]")
            if profondeur <= 0:
                break
        texte = blancs.sub(lambda m: m.group(1) or "", " ".join(morceaux))
        res.setdefault(re.sub(r",(?=[)\]])", "", texte), []).append(ligne.strip())
    return res

# Entre un `}` et la suite de l'item qu'il ne finit pas : un appel enchaîné,
# un séparateur, un `else`. Une autre ligne en commence un nouveau.
SUITE_D_UN_BLOC = re.compile(r"\s*(?:[;,?=]|\.(?!\.)|else\b)")
# Ce qui précède le `|` qui ouvre les paramètres d'une fermeture.
AVANT_UNE_FERMETURE = re.compile(r"(?:[=>:&]|\b(?:move|mut))\s*$")
# Une chaîne brute de Rust, dont les littéraux sont ceux par défaut : elle
# finit au guillemet suivi d'autant de `#` qu'à son début.
CHAINE_BRUTE = re.compile(r'\b[bc]?r(?P<dieses>#*)"[\s\S]*?"(?P=dieses)')
FIN_DE_CHAINE = re.compile(r'(?:\\[\s\S]|[^"\\])*"')


def _apres_les_attributs(lignes: list[str], i: int, cfg: dict) -> tuple[int, int]:
    """Où commence l'item que marque l'attribut de la ligne `i` : la ligne et
    la colonne, une fois passés ses attributs, sur une ou plusieurs lignes,
    et les commentaires qui les séparent."""
    attribut = re.compile(cfg["attribute"])
    bloc = re.compile(cfg["block_comment"]) if cfg.get("block_comment") else None
    litteraux, commentaire = cfg.get("strings", LITTERAUX), cfg.get("line_comment", COMMENTAIRE)
    j, k = i, 0
    while j < len(lignes):
        reste = lignes[j][k:]
        nu = _masquer(reste, litteraux, commentaire)
        blancs = len(reste) - len(reste.lstrip())
        long = bloc.match("\n".join([reste[blancs:], *lignes[j + 1:]])) if bloc else None
        m = attribut.match(nu)
        if long:
            sauts = long.group(0).count("\n")
            k = len(long.group(0).rsplit("\n", 1)[-1]) if sauts else k + blancs + long.end()
            j += sauts
        elif not nu.strip():
            j, k = j + 1, 0
        elif m:
            ouverts = sum(m.group(0).count(c) for c in "([") - sum(m.group(0).count(c) for c in ")]")
            k += m.end()
            while ouverts > 0 and j < len(lignes):
                for n, c in enumerate(_masquer(lignes[j][k:], litteraux, commentaire)):
                    ouverts += (c in "([") - (c in ")]")
                    if ouverts == 0:
                        k += n + 1
                        break
                else:
                    j, k = j + 1, 0
        else:
            return j, k
    return len(lignes) - 1, 0


def _fin_de_l_item(lignes: list[str], i: int, cfg: dict) -> int:
    """La dernière ligne de l'item que marque l'attribut de la ligne `i`
    (B-0490). Un module, une fonction, un `impl` finissent avec leur bloc ;
    un champ, une variante, une instruction, un `use`, à leur virgule ou à
    leur point-virgule, ou avant la fermante de ce qui les contient. Une
    virgule entre chevrons, dans une clause `where`, dans les paramètres
    d'une fermeture ou dans une chaîne, même de plusieurs lignes, ne finit
    rien."""
    litteraux, commentaire = cfg.get("strings", LITTERAUX), cfg.get("line_comment", COMMENTAIRE)
    bloc = re.compile(cfg["block_comment"]) if cfg.get("block_comment") else None
    brutes = "strings" not in cfg

    def nue(ligne: str) -> str:
        """La ligne, colonnes gardées : un littéral y reste visible, sans
        rien qui se lise, car il commence aussi bien un item (`"a" => …`)."""
        motif = f"{CHAINE_BRUTE.pattern}|{litteraux}" if brutes else litteraux
        ligne = re.sub(motif, lambda m: "\0" * len(m.group(0)), ligne)
        return _masquer(ligne, r"(?!)", commentaire)

    def finit_au_bloc(j: int, reste: str) -> bool:
        """Rien ne prolonge l'item après le `}` qui ferme son bloc."""
        if (bloc.sub("", reste) if bloc else reste).strip():
            return False
        suite = next((l for l in map(nue, lignes[j + 1:]) if l.strip()), "")
        return not SUITE_D_UN_BLOC.match(suite)

    j, k = _apres_les_attributs(lignes, i, cfg)
    groupes, accolades, chevrons = 0, 0, 0
    clause = fermeture = False
    derniere = j
    while j < len(lignes):
        nu = "\0" * k + nue(lignes[j][k:])
        while k < len(nu):
            c, avant, ici = nu[k], nu[:k], j
            k += 1
            if c.isspace():
                continue
            if accolades:  # dans le bloc, seules les accolades comptent
                accolades += (c == "{") - (c == "}")
                derniere = j
                if accolades == 0 and finit_au_bloc(j, nu[k:]):
                    return j
                continue
            brute = brutes and c in "bcr" and not re.search(r"\w$", avant) and re.match(r'[bc]?r#*"', lignes[j][k - 1:])
            if brute or c == '"':  # une chaîne que sa ligne ne ferme pas
                m = (CHAINE_BRUTE.match("\n".join([lignes[j][k - 1:], *lignes[j + 1:]])) if brute else
                     FIN_DE_CHAINE.match("\n".join([lignes[j][k:], *lignes[j + 1:]])))
                if m and "\n" in m.group(0):
                    j += m.group(0).count("\n")
                    k = len(m.group(0).rsplit("\n", 1)[-1])
                    nu = "\0" * k + nue(lignes[j][k:])
            elif fermeture:
                fermeture = c != "|"
            elif groupes:
                groupes += (c in "([{") - (c in ")]}")
            elif c in "([":
                groupes = 1
            elif c in ")]}":
                return derniere
            elif c == "{":
                accolades, chevrons = 1, 0
            elif c == ";" or (c == "," and not chevrons and not clause):
                return ici
            elif c == "|" and AVANT_UNE_FERMETURE.search(avant):
                fermeture = True
            elif c == "<" and (re.search(r"[\w:]$", avant) or (chevrons and nu[k:k + 1].strip(" ="))):
                chevrons += 1  # `Vec<`, `::<` ; entre chevrons, aussi `<I as Iterator>::Item`
            elif c == ">" and chevrons and avant[-1:] not in ("-", "="):
                chevrons -= 1
            elif c == "w" and re.match(r"where\b", nu[k - 1:]) and not re.search(r"\w$", avant):
                clause = True
            derniere = j
        j, k = j + 1, 0
    return derniere


def zones_de_test(texte: str, fichier: str, cfg: dict) -> list[tuple[int, int]]:
    """Les lignes de test d'un fichier, comptées depuis zéro, fin exclue :
    chaque fonction de test, attributs et commentaires au-dessus compris, et
    chaque module de tests (`test_module`) en entier, ses aides comprises. Un
    `test_module` qui est un attribut ne couvre que l'item qu'il marque : un
    champ ou une instruction, pas le bloc qui les suit (B-0490)."""
    zones = [(f.debut - 1, f.fin) for f in extraire(texte, fichier, cfg) if f.est_test]
    if not cfg.get("test_module"):
        return zones
    ouvre = re.compile(cfg["test_module"])
    litteraux, commentaire = cfg.get("strings", LITTERAUX), cfg.get("line_comment", COMMENTAIRE)
    attribut = re.compile(cfg["attribute"]) if cfg.get("attribute") else None
    lignes = texte.splitlines()
    for i, ligne in enumerate(lignes):
        if ouvre.search(ligne):
            bloc = cfg.get("block", "braces")
            if bloc == "indent":
                fin = _bloc_indentation(lignes, i)[1]
            elif bloc == "end":
                fin = _bloc_fin(lignes, i, litteraux, commentaire)[1]
            elif attribut and attribut.match(ligne):
                fin = _fin_de_l_item(lignes, i, cfg)
            else:
                fin = _bloc_accolades(lignes, i, litteraux, commentaire)[1]
            zones.append((i, fin + 1))
    return zones


def aides_qui_affirment(fonctions: list[Fonction], assertion: re.Pattern, cfg: dict | None = None) -> set[str]:
    """Les fonctions non-tests qui affirment, directement ou par une autre
    aide ; hors de leurs commentaires quand la configuration est donnée."""
    def corps(f):
        return sans_commentaires(f.corps, cfg) if cfg else f.corps

    aides = {f.nom for f in fonctions if not f.est_test and assertion.search(corps(f))}
    for _ in range(5):
        appel = _appel_re(aides)
        if appel is None:
            break
        nouvelles = {
            f.nom for f in fonctions
            if not f.est_test and f.nom not in aides and appel.search(corps(f))
        }
        if not nouvelles:
            break
        aides |= nouvelles
    return aides


def _appel_re(noms: set[str]) -> re.Pattern | None:
    if not noms:
        return None
    return re.compile(r"\b(?:" + "|".join(re.escape(n) for n in sorted(noms)) + r")\s*[(!]")


def affirme(f: Fonction, assertion: re.Pattern, aides: set[str], cfg: dict | None = None) -> bool:
    """Le test affirme, directement ou par une aide qui affirme ; hors de ses
    commentaires quand la configuration du langage est donnée. La table d'un
    test paramétré peut porter l'assertion, ou nommer l'aide, que le corps
    appelle sous le nom d'un paramètre ; ses chaînes, elles, sont des valeurs."""
    cfg = cfg or {}
    corps = sans_commentaires(f.corps, cfg) if cfg else f.corps
    table = attribut_nu("\n" + sans_commentaires(f.table, cfg), cfg) if f.table else ""
    if assertion.search(corps) or assertion.search(table) or any(
            assertion.search(attribut_nu(a, cfg)) for a in f.attributs):
        return True
    noms = aides - {f.nom}
    appel = _appel_re(noms)
    return bool(appel and appel.search(corps)) or bool(noms & set(re.findall(r"\w+", table)))
