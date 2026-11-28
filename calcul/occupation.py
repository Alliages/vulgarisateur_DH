"""
============================================================
 OCCUPATION PERSONNALISÉE — semaine type + semaines d'absence
============================================================
 Un scénario d'occupation personnalisé se décrit par deux saisies :
   1. une GRILLE de présence sur une semaine type : 7 jours × 24 heures
      (lundi = 0, heure légale, True = présent) ;
   2. des SEMAINES D'ABSENCE sur l'année (numéros de 0 à 52, soit
      S1 à S53) : toutes leurs heures sont inoccupées.

 Une heure est occupée si la case de la grille est cochée ET si sa
 semaine n'est pas absente. Le résultat est un masque booléen de
 la longueur de la série, à passer à `calculer_dh(occupation=…)`.

 NUMÉROTATION DES SEMAINES
   Semaines du lundi au dimanche, la semaine S1 contenant le 1er janvier.
   Année conventionnelle Th-BCE (1er janvier = lundi) : 52 semaines
   pleines + S53 réduite au seul 31 décembre. Année réelle : S1 et la
   dernière semaine peuvent être incomplètes ; une 54e semaine
   (année bissextile commençant un dimanche) est rattachée à S53.
   Le numéro se déduit de la date de chaque heure : il convient donc aux
   fichiers de l'année conventionnelle comme aux relevés d'une année réelle.

 Ce module est indépendant de Streamlit (testé dans tests/test_occupation.py).
============================================================
"""

import numpy as np

from calcul.dh_re2020 import ABSENCES_LOGEMENT_RE2020, JOUR_DEBUT_INOCCUPATION

# ============================================================
# PARAMÈTRES
# ============================================================
HEURES_PAR_JOUR = 24
JOURS_PAR_SEMAINE = 7
NB_SEMAINES = 53                       # S1 à S53 (numéros 0 à 52)
JOURS_SEMAINE = ("Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim")
NB_JOURS_ANNEE_TYPE = 365              # année conventionnelle (1er janvier = lundi)
SEMAINES_PAR_MOIS = (4, 4, 5, 4, 5, 4, 4, 5, 4, 4, 5, 4)   # mois conventionnels des scénarios Th-BCE (fiche 4.1)

# --- Scénarios RE2020 autres que le logement (0.9.27) ---
# Source : classeur des scénarios conventionnels RE2020 (2026-04-29_scenarios_conventionnels.xlsx), feuilles BUR,
# ENS_PRI et ENS_SEC, bloc « Occupation ». Tableau horaire : la case k couvre [k-1 h ; k h[ en heure légale.
# Tableau « vacances » (semaine du mois × mois) converti en semaines de l'année par la répartition 4-4-5.
# Jour de la semaine (0 = lundi) → plages PRÉSENTES (début, fin exclue).
PRESENCES_BUREAUX_RE2020 = {j: [(8, 18)] for j in range(5)}                       # lundi-vendredi 8h-18h (50 h)
PRESENCES_ENS_PRIMAIRE_RE2020 = {j: [(8, 17)] for j in range(5)}                  # lundi-vendredi 8h-17h (45 h)
PRESENCES_ENS_SECONDAIRE_RE2020 = {**{j: [(8, 18)] for j in range(5)}, 5: [(8, 12)]}   # + samedi 8h-12h (54 h)
# Semaines inoccupées (0-based). Bureaux : aucune. Les écoles RE2020 sont OCCUPÉES en juillet et août.
#   janv. S1 ; févr. S5-S6 ; avr. S15-S16 ; fin oct. S43 ; début nov. S44 ; déc. S51-S52 (primaire) ou S52 (secondaire)
SEMAINES_ENS_PRIMAIRE_RE2020 = (0, 4, 5, 14, 15, 42, 43, 50, 51)
# --- Usage du bâtiment pour le seuil de DH (0.9.27, fiche C_BAT_Confort d'été) ---
#   « habitation » (2544) : seuil adaptatif le jour (6 < Hleg ≤ 22), θiifr+ = 26 °C fixe la nuit ;
#   « autre »      (2545) : seuil adaptatif à toute heure (bureaux, enseignement).
USAGE_HABITATION, USAGE_AUTRE = "habitation", "autre"
LIBELLES_USAGE = {USAGE_HABITATION: "logement : 26 °C fixe la nuit (22h-6h)",
                  USAGE_AUTRE: "autres usages (bureaux, enseignement) : même seuil adaptatif jour et nuit"}
SEMAINES_ENS_SECONDAIRE_RE2020 = (0, 4, 5, 14, 15, 42, 43, 51)

# --- Semaines d'absence prédéfinies (numéros 0-based, année conventionnelle ; approximatifs en année réelle) ---
SEMAINES_AOUT = tuple(range(30, 35))                  # S31 à S35
SEMAINES_ETE_SCOLAIRE = tuple(range(26, 35))          # S27 à S35 (6 juillet - 31 août environ)
SEMAINES_NOEL = (51, 52)                              # S52 et S53
SEMAINE_INOCCUPEE_LOGEMENT = (JOUR_DEBUT_INOCCUPATION - 1) // JOURS_PAR_SEMAINE   # S52 (jours 358 à 364)
SEMAINES_PREDEFINIES = {
    "Août (S31-S35)": SEMAINES_AOUT,
    "Vacances d'été scolaires (S27-S35)": SEMAINES_ETE_SCOLAIRE,
    "Noël (S52-S53)": SEMAINES_NOEL,
}


# ============================================================
# CONSTRUCTION D'UN SCÉNARIO
# ============================================================

def grille_depuis_presences(presences: dict) -> np.ndarray:
    """{jour: [(début, fin), …]} → tableau booléen 7 × 24 (True = présent)."""
    grille = np.zeros((JOURS_PAR_SEMAINE, HEURES_PAR_JOUR), dtype=bool)
    for jour, plages in presences.items():
        for debut, fin in plages:
            grille[jour, debut:fin] = True
    return grille


def grille_logement_re2020() -> np.ndarray:
    """Grille du logement conventionnel : occupé 24h/24 sauf les plages d'absence de ABSENCES_LOGEMENT_RE2020."""
    grille = np.ones((JOURS_PAR_SEMAINE, HEURES_PAR_JOUR), dtype=bool)
    for jour, (debut, fin) in ABSENCES_LOGEMENT_RE2020.items():
        grille[jour, debut:fin] = False
    return grille


TOUJOURS_PRESENT = "24h/24 toute l'année"

# Scénarios prédéfinis : nom → (grille 7 × 24, semaines d'absence). Les quatre premiers sont ceux de la RE2020.
SCENARIOS_RE2020 = {
    "Logement RE2020": lambda: (grille_logement_re2020(), (SEMAINE_INOCCUPEE_LOGEMENT,), USAGE_HABITATION),
    "Bureaux RE2020": lambda: (grille_depuis_presences(PRESENCES_BUREAUX_RE2020), (), USAGE_AUTRE),
    "Enseignement primaire RE2020": lambda: (grille_depuis_presences(PRESENCES_ENS_PRIMAIRE_RE2020),
                                             SEMAINES_ENS_PRIMAIRE_RE2020, USAGE_AUTRE),
    "Enseignement secondaire RE2020": lambda: (grille_depuis_presences(PRESENCES_ENS_SECONDAIRE_RE2020),
                                               SEMAINES_ENS_SECONDAIRE_RE2020, USAGE_AUTRE),
}
SCENARIOS_PREDEFINIS = {
    **SCENARIOS_RE2020,
    TOUJOURS_PRESENT: lambda: (np.ones((JOURS_PAR_SEMAINE, HEURES_PAR_JOUR), dtype=bool), (), USAGE_HABITATION),
}


def scenario(grille, semaines=(), usage=USAGE_HABITATION) -> dict:
    """
    Scénario normalisé et comparable : {"grille": 7 tuples de 24 booléens, "semaines": numéros triés,
    "usage": "habitation" ou "autre" (seuil de DH la nuit, 0.9.27)}.
    Les valeurs sont immuables (tuples), donc utilisables comme clé de cache.
    """
    if usage not in LIBELLES_USAGE:
        raise ValueError(f"usage doit valoir {tuple(LIBELLES_USAGE)}.")
    g = np.asarray(grille, dtype=bool)
    if g.shape != (JOURS_PAR_SEMAINE, HEURES_PAR_JOUR):
        raise ValueError(f"La grille de présence doit faire {JOURS_PAR_SEMAINE} jours × {HEURES_PAR_JOUR} heures.")
    numeros = sorted({int(s) for s in semaines})
    hors = [s for s in numeros if not 0 <= s < NB_SEMAINES]
    if hors:
        raise ValueError(f"Numéro de semaine hors de S1-S{NB_SEMAINES} : {[s + 1 for s in hors]}.")
    return {"grille": tuple(tuple(bool(x) for x in ligne) for ligne in g), "semaines": tuple(numeros),
            "usage": usage}


def usage_du_scenario(sc) -> str:
    """Usage pour le seuil de DH : celui du scénario, « habitation » par défaut (logement RE2020, ancien scénario)."""
    return USAGE_HABITATION if sc is None else sc.get("usage", USAGE_HABITATION)


def scenario_predefini(nom: str) -> dict:
    """Scénario prédéfini (grille + semaines d'absence) de SCENARIOS_PREDEFINIS."""
    return scenario(*SCENARIOS_PREDEFINIS[nom]())


def scenario_logement_re2020() -> dict:
    """Le logement conventionnel écrit comme un scénario (point de départ de l'éditeur)."""
    return scenario_predefini("Logement RE2020")


def nom_scenario(sc) -> str | None:
    """
    Nom du scénario RE2020 identique à `sc` (« Bureaux RE2020 »…), ou None s'il a été modifié.
    sc = None : logement RE2020 (réglage par défaut).
    """
    if sc is None:
        return "Logement RE2020"
    return next((nom for nom in SCENARIOS_RE2020 if scenario_predefini(nom) == sc), None)


def libelle_court(sc) -> str:
    """« logement RE2020 », « bureaux RE2020 »… ou « modifiée (hors RE2020) » (carte du DH)."""
    nom = nom_scenario(sc)
    return nom[0].lower() + nom[1:] if nom else "modifiée (hors RE2020)"


def libelle(sc) -> str:
    """
    Occupation en clair, pour le menu, le bandeau des hypothèses et l'export (0.9.27) :
    « logement RE2020 », « bureaux RE2020 », ou « modifiée, hors RE2020 : 132 h par semaine · … ».
    """
    nom = nom_scenario(sc)
    return nom[0].lower() + nom[1:] if nom else f"modifiée, hors RE2020 : {description(sc)}"


# ============================================================
# MASQUE D'OCCUPATION
# ============================================================

def numero_semaine(jour_semaine, jour_annee) -> np.ndarray:
    """
    Numéro de semaine (0 = S1) de chaque heure, d'après son jour de la semaine (0 = lundi) et son jour de
    l'année (1 = 1er janvier). Le jour de la semaine du 1er janvier se déduit de ces deux données.
    """
    js = np.asarray(jour_semaine, dtype=np.int64)
    ja = np.asarray(jour_annee, dtype=np.int64)
    jour_semaine_1er_janvier = (js - (ja - 1)) % JOURS_PAR_SEMAINE
    return np.minimum((ja - 1 + jour_semaine_1er_janvier) // JOURS_PAR_SEMAINE, NB_SEMAINES - 1)


def masque_personnalise(heure_legale, jour_semaine, jour_annee, sc: dict) -> np.ndarray:
    """Masque d'occupation (True = occupé) d'un scénario ; les trois tableaux ont la longueur de la série."""
    grille = np.asarray(sc["grille"], dtype=bool)
    occupe = grille[np.asarray(jour_semaine), np.asarray(heure_legale)]
    if sc["semaines"]:
        occupe &= ~np.isin(numero_semaine(jour_semaine, jour_annee), sc["semaines"])
    return occupe


# ============================================================
# RÉSUMÉS (affichage)
# ============================================================

def heures_par_semaine(sc: dict) -> int:
    """Heures de présence d'une semaine présente."""
    return int(np.asarray(sc["grille"], dtype=bool).sum())


def heures_annee_type(sc: dict) -> int:
    """Heures occupées sur l'année conventionnelle (365 jours, 1er janvier = lundi), semaines absentes retirées."""
    par_jour = np.asarray(sc["grille"], dtype=bool).sum(axis=1)
    return int(sum(par_jour[j % JOURS_PAR_SEMAINE] for j in range(NB_JOURS_ANNEE_TYPE)
                   if j // JOURS_PAR_SEMAINE not in sc["semaines"]))


def plages_de_semaines(semaines) -> list:
    """Numéros de semaines → périodes consécutives [(début, fin)] en numéros 0-based, fin incluse."""
    plages = []
    for s in sorted(set(semaines)):
        if plages and s == plages[-1][1] + 1:
            plages[-1][1] = s
        else:
            plages.append([s, s])
    return [(d, f) for d, f in plages]


def semaines_depuis_plages(plages) -> list:
    """Périodes [(début, fin)] en numéros 1-based (S1 = 1), fin incluse → numéros 0-based ; plages invalides ignorées."""
    semaines = set()
    for debut, fin in plages:
        if debut is None or fin is None:                                     # cellule vide
            continue
        debut, fin = int(debut), int(fin)
        semaines |= set(range(max(min(debut, fin), 1) - 1, min(max(debut, fin), NB_SEMAINES)))
    return sorted(semaines)


def libelle_semaines(semaines) -> str:
    """(30, 31, 32, 40) → « S31-S33, S41 »."""
    morceaux = [f"S{d + 1}" if d == f else f"S{d + 1}-S{f + 1}" for d, f in plages_de_semaines(semaines)]
    return ", ".join(morceaux) if morceaux else "aucune"


MOIS_COURTS = ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc.")
ANNEE_LUNDI_1ER_JANVIER = 2018         # année non bissextile commençant un lundi : dates de l'année conventionnelle


def _date_courte(d) -> str:
    return f"{d.day} {MOIS_COURTS[d.month - 1]}"


def dates_semaines_annee_type() -> list:
    """Dates de chaque semaine de l'année conventionnelle : ['1 janv. – 7 janv.', …, '31 déc.'] (53 libellés)."""
    import datetime as dt
    premier = dt.date(ANNEE_LUNDI_1ER_JANVIER, 1, 1)
    dernier = dt.date(ANNEE_LUNDI_1ER_JANVIER, 12, 31)
    libelles = []
    for s in range(NB_SEMAINES):
        debut = premier + dt.timedelta(days=JOURS_PAR_SEMAINE * s)
        fin = min(debut + dt.timedelta(days=JOURS_PAR_SEMAINE - 1), dernier)
        libelles.append(_date_courte(debut) if debut == fin else f"{_date_courte(debut)} – {_date_courte(fin)}")
    return libelles


def mois_des_semaines() -> list:
    """
    Mois au-dessus du ruban des semaines : [(« janv. », première semaine, semaine après la dernière)], 0-based.
    Mois conventionnels des scénarios Th-BCE (fiche 4.1) : 4-4-5-4-5-4-4-5-4-4-5-4 semaines, chaque semaine
    rangée dans le mois où tombent la plupart de ses jours ; S53 (le 31 décembre) termine décembre (0.9.27).
    """
    debuts = np.concatenate(([0], np.cumsum(SEMAINES_PAR_MOIS)))
    debuts[-1] = NB_SEMAINES
    return [(MOIS_COURTS[m], int(debuts[m]), int(debuts[m + 1])) for m in range(12)]


def description(sc: dict) -> str:
    """« 40 h par semaine · 5 semaines absentes (S31-S35) » (bandeau des hypothèses, export)."""
    n = len(sc["semaines"])
    absentes = f"{n} semaine{'s' if n > 1 else ''} absente{'s' if n > 1 else ''} ({libelle_semaines(sc['semaines'])})" \
        if n else "aucune semaine d'absence"
    seuil = " · seuil adaptatif jour et nuit" if usage_du_scenario(sc) == USAGE_AUTRE else ""
    return f"{heures_par_semaine(sc)} h par semaine · {absentes}{seuil}"
