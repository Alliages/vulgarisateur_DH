"""
============================================================
 ANALYSE — contexte de calcul commun à tous les indicateurs
============================================================
 `analyser(serie, reglage, hyp)` calcule une fois pour toutes les
 grandeurs horaires et journalières d'une série (seuil, DH horaire,
 températures par jour, Tmin des nuits, masques jour / nuit / été).
 Les indicateurs (calcul/indicateurs/) et les graphiques lisent
 ce contexte au lieu de refaire le calcul.

 Fichier intérieur avec brasseurs d'air (0.9.24) : le seuil est
 relevé de ΔθopBA (formule 2547, calcul/brasseurs.py), ou remplacé
 par la limite corrigée lue dans le fichier ; le DH suit.

 Heures, jours et nuits sont comptés en heure légale de calcul
 (serie.horodatage_legal : UTC + 1 l'hiver, UTC + 2 l'été, 0.9.20) ;
 le jour du changement d'heure compte 23 ou 25 heures.

 On trouve aussi ici les recherches partagées : journée et semaine
 les plus chaudes, plus longue suite de nuits, tranche horaire
 d'une période, agrégats par mois des mini-graphiques.
 Aucune dépendance à Streamlit.
============================================================
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from calcul.brasseurs import relevement_du_fichier
from calcul.dh_re2020 import calculer_dh
from calcul.hypotheses import masque_jour, masque_occupation, valeur
from calcul.occupation import usage_du_scenario

# ============================================================
# PARAMÈTRES
# ============================================================
DEMI_SEMAINE = 3                         # semaine « pointe max » centrée sur le jour de la pointe
JOURS_ETE_MINIMUM = 30                   # en deçà, la série « ne couvre pas l'été » : moyennes sur toute la série
HEURES_PAR_JOUR = 24


@dataclass
class Analyse:
    serie: object
    methode_effective: str
    message_methode: str
    seuil: np.ndarray
    dh_h: np.ndarray
    est_jour: np.ndarray
    jours: pd.DataFrame                  # une ligne par jour légal complet
    nuits: pd.Series                     # Tmin de la nuit commençant le jour J
    nuits_detail: pd.DataFrame           # par nuit : tmin, tmoy, horodatage du minimum
    est_nuit: np.ndarray                 # heures de nuit (nuits caniculaires, T moyenne nocturne)
    est_ete: np.ndarray                  # heures de la période « été » (moyennes)
    ete_couvert: bool                    # la série couvre-t-elle l'été ?
    theta_rm: np.ndarray | None
    periode_adaptative: np.ndarray | None
    occupe: np.ndarray                   # True = logement occupé ; masque exact passé à calculer_dh (export « occupé »)
    avec_occupation: bool                # réglage « DH en occupation » (sinon occupe vaut True partout)
    relevement: np.ndarray | None = None  # fichier intérieur avec brasseurs : relèvement du seuil (°C, 0.9.24)


# ============================================================
# CONTEXTE DE CALCUL
# ============================================================

def analyser(serie, reglage: dict, hyp: dict) -> Analyse:
    t = serie.t
    hl, js = serie.heure_legale, serie.jour_semaine           # heure légale de calcul (UTC + 1 l'hiver)
    legal = serie.horodatage_legal
    correction = np.zeros(len(t), int) if serie.correction_hiver is None else serie.correction_hiver
    est_jour = masque_jour(hl, hyp)
    occ = masque_occupation(hl, js, serie.jour_annee, reglage.get("occupation_perso")) if reglage["occupation"] \
        else np.ones(len(t), dtype=bool)
    bas, haut = valeur(hyp, "seuil_nuit_dh"), valeur(hyp, "seuil_jour_max")
    # usage (0.9.27) : bureaux, enseignement → seuil adaptatif aussi la nuit (2545) ; logement → 26 °C la nuit (2544)
    usage = usage_du_scenario(reglage.get("occupation_perso")) if reglage["occupation"] else "habitation"

    theta_rm = periode = None
    methode, message = reglage["methode"], ""
    ext = serie.exterieur                                      # fichier intérieur : extérieur de référence (0.9.22)
    re2020_possible = ext["fiable"] if ext else serie.annee_complete
    if methode == "RE2020" and re2020_possible:
        if ext:   # seuil fixé par la température extérieure de référence (θrm déjà aligné heure par heure)
            source_ext = dict(theta_rm_horaire=ext["theta_rm"], periode_horaire=ext["periode"],
                              decalage_heure=hl - np.arange(len(t)))     # (indice + décalage) mod 24 = heure légale
        else:     # fichier météo : il fixe lui-même son seuil
            source_ext = dict(t_exterieure=t, decalage_heure=serie.decalage_legal)
        res = calculer_dh(t, seuil_bas=bas, seuil_haut=haut, heure_debut_jour=int(valeur(hyp, "jour_debut")),
                          heure_fin_jour=int(valeur(hyp, "jour_fin")), occupation=occ, usage=usage, details=True,
                          **source_ext)
        seuil, dh_h = res["seuil_horaire"], res["dh_horaire"]
        theta_rm, periode = res["theta_rm"], res["periode_adaptative"]
        retenue = res["heures_retenues"]
    else:
        if methode == "RE2020":
            message = ("Fichier extérieur trop court avant le relevé : température extérieure lissée non fiable, "
                       "DH basic affiché." if ext else
                       "Série de moins d'un an : DH RE2020 non calculable (moyenne glissante), DH basic affiché.")
            methode = "basic"
        seuil = np.where(est_jour, haut, bas)
        dh_h = np.maximum(t - seuil, 0.0) * occ
        retenue = occ

    # --- Brasseurs d'air d'un fichier intérieur (2547) : seuil relevé, DH recalculé aux mêmes heures ---
    relevement = None
    if serie.brasseurs:
        actif = periode if periode is not None and np.size(periode) == len(t) else np.ones(len(t), dtype=bool)
        relevement, alerte = relevement_du_fichier(serie, seuil, retenue, actif, occ, hl, bas)
        seuil = seuil + relevement
        dh_h = np.maximum(t - seuil, 0.0) * retenue
        message = " ".join(m for m in (message, alerte) if m)

    # --- Agrégats journaliers (jours légaux complets uniquement : 23 ou 25 h le jour du changement d'heure) ---
    df = pd.DataFrame({"t": t, "dh": dh_h, "h": hl, "c": correction}, index=legal)
    groupe = df.groupby(df.index.normalize())
    jours = pd.DataFrame({"tmoy": groupe["t"].mean(), "tmax": groupe["t"].max(), "tmin": groupe["t"].min(),
                          "dh": groupe["dh"].sum(), "n": groupe["t"].size()})
    jours = jours[jours["n"] == HEURES_PAR_JOUR + groupe["c"].first() - groupe["c"].last()]

    # --- Nuits : de nuit_debut (jour J) à nuit_fin (jour J+1), heure légale ---
    debut_n, fin_n = int(valeur(hyp, "nuit_debut")), int(valeur(hyp, "nuit_fin"))
    est_nuit = (hl >= debut_n) | (hl < fin_n)
    jour_nuit = df.index.normalize() - pd.to_timedelta(np.where(hl < fin_n, 1, 0), unit="D")
    dn = df[est_nuit].assign(nuit=jour_nuit[est_nuit])
    g = dn.groupby("nuit")["t"]
    nuits_detail = pd.DataFrame({"tmin": g.min(), "tmoy": g.mean(), "quand": g.idxmin(), "n": g.size()})
    attendu = (HEURES_PAR_JOUR - debut_n) + fin_n + dn.groupby("nuit")["c"].first() - dn.groupby("nuit")["c"].last()
    nuits_detail = nuits_detail[nuits_detail["n"] == attendu]

    # --- Période « été » pour les moyennes (repli : toute la série si elle ne couvre pas l'été) ---
    mmjj = serie.horodatage.strftime("%m-%d")
    est_ete = np.asarray((mmjj >= str(valeur(hyp, "ete_debut"))) & (mmjj <= str(valeur(hyp, "ete_fin"))))
    ete_couvert = bool(est_ete.sum() >= HEURES_PAR_JOUR * JOURS_ETE_MINIMUM)
    if not ete_couvert:
        est_ete = np.ones(len(t), dtype=bool)

    return Analyse(serie, methode, message, seuil, dh_h, est_jour, jours, nuits_detail["tmin"], nuits_detail,
                   est_nuit, est_ete, ete_couvert, theta_rm, periode, occ, bool(reglage["occupation"]), relevement)


# ============================================================
# RECHERCHES PARTAGÉES (indicateurs, graphiques, onglet Créer)
# ============================================================

def jour_le_plus_chaud(a: Analyse, critere: str):
    """Jour (minuit) de la journée la plus chaude selon « moyenne » ou « max », ou None."""
    if a.jours.empty:
        return None
    return a.jours["tmoy" if critere == "moyenne" else "tmax"].idxmax()


def semaine_la_plus_chaude(a: Analyse, critere: str, nb_jours: int = 7):
    """Premier jour de la semaine la plus chaude, ou None (moins de nb_jours jours complets consécutifs)."""
    j = a.jours.asfreq("D")                               # trous de dates → NaN
    if j["tmoy"].notna().sum() < nb_jours:
        return None
    if critere == "pointe_max":
        d = j["tmax"].idxmax()
        debut = max(j.index[0], d - pd.Timedelta(days=DEMI_SEMAINE))
        debut = min(debut, j.index[-1] - pd.Timedelta(days=nb_jours - 1))
        return debut
    col = "tmoy" if critere == "moyenne" else "tmax"
    glissante = j[col].rolling(nb_jours, min_periods=nb_jours).mean()   # fenêtre se terminant au jour J
    if glissante.notna().sum() == 0:
        return None
    return glissante.idxmax() - pd.Timedelta(days=nb_jours - 1)


def memes_dates(a: Analyse, debut, nb_jours: int = 1):
    """
    Premier jour, dans le fichier `a`, de la période qui tombe aux mêmes jours et mois que `debut` (réglage
    « même journée / même semaine » de l'onglet Comparer), ou None si `a` n'a pas ces nb_jours jours complets.
    Deux fichiers d'années différentes : on cherche le même jour et mois dans l'année de `debut`, puis dans les
    années de `a` (la première qui convient) ; un 29 février introuvable devient le 28.
    """
    debut = pd.Timestamp(debut)
    jours = a.jours.index
    for annee in dict.fromkeys([debut.year, *jours.year]):
        try:
            d = debut.replace(year=int(annee))
        except ValueError:                                 # 29 février → 28 février
            d = debut.replace(year=int(annee), day=28)
        if all((d + pd.Timedelta(days=k)) in jours for k in range(nb_jours)):
            return d
    return None


def plus_longue_suite(chaudes: pd.Series):
    """
    (début, fin, longueur) de la plus longue suite de jours consécutifs à True, ou None.
    `chaudes` : une valeur par jour, sans trou de dates (sinon la suite est coupée là où il manque des jours).
    À égalité, la première suite l'emporte.
    """
    v = chaudes.to_numpy(dtype=bool)
    if not v.any():
        return None
    bloc = np.cumsum(np.r_[True, v[1:] != v[:-1]])        # un numéro par bloc de valeurs identiques
    longueurs = np.bincount(bloc, weights=v)               # nombre de True par bloc (0 pour un bloc de False)
    jours = np.flatnonzero(bloc == int(np.argmax(longueurs)))   # argmax : la première suite la plus longue
    return chaudes.index[jours[0]], chaudes.index[jours[-1]], len(jours)


def _heures(a: Analyse, debut, nb_heures: int) -> slice:
    """Indices de nb_heures à partir de `debut` (heure légale de calcul, celle des jours de a.jours)."""
    i0 = int(np.searchsorted(a.serie.horodatage_legal.to_numpy(), np.datetime64(pd.Timestamp(debut))))
    return slice(i0, i0 + nb_heures)


def tranche(a: Analyse, debut, nb_heures: int):
    """Températures, seuil, DH et horodatage affiché d'une période de nb_heures à partir de `debut`."""
    s, sl = a.serie, _heures(a, debut, nb_heures)
    return s.t[sl], a.seuil[sl], a.dh_h[sl], s.horodatage[sl]


def occupation_periode(a: Analyse, debut, nb_heures: int):
    """Masque d'occupation de la même période que tranche() (fond gris des graphiques), ou None si 24h/24."""
    return a.occupe[_heures(a, debut, nb_heures)] if a.avec_occupation else None


def occupation_affichee(horodatage: pd.DatetimeIndex, avec_occupation: bool, scenario=None):
    """Masque d'occupation d'une période (logement conventionnel, ou scénario personnalisé), ou None si 24h/24."""
    if not avec_occupation:
        return None
    return masque_occupation(horodatage.hour.to_numpy(), horodatage.day_of_week.to_numpy(),
                             horodatage.day_of_year.to_numpy(), scenario)


def occupation_du_reglage(horodatage: pd.DatetimeIndex, reglage: dict):
    """Masque d'occupation d'une période selon le réglage (logement, personnalisé ou 24h/24 → None)."""
    return occupation_affichee(horodatage, reglage["occupation"], reglage.get("occupation_perso"))


def journees_de_la_periode_chaude(a: Analyse, critere: str, nb_jours: int, jours_semaine: int):
    """
    Pour l'onglet Créer : [(date, T à minuit, T max, T min)] des nb_jours premiers jours de la semaine la
    plus chaude (arrondis à 0,1 °C), ou None s'il n'y a pas de semaine complète.
    """
    debut = semaine_la_plus_chaude(a, critere, jours_semaine)
    if debut is None:
        return None
    t = pd.Series(a.serie.t, index=a.serie.horodatage_legal)
    sortie = []
    for k in range(nb_jours):
        d = debut + pd.Timedelta(days=k)
        jour = t.loc[d:d + pd.Timedelta(hours=HEURES_PAR_JOUR - 1)]
        sortie.append((d, round(float(jour.iloc[0]), 1), round(float(jour.max()), 1), round(float(jour.min()), 1)))
    return sortie


# ============================================================
# AGRÉGATS DES MINI-GRAPHIQUES (cartes)
# ============================================================

def heures_ete(a: Analyse) -> pd.DatetimeIndex:
    """Horodatage restreint à l'été (si couvert), sinon toute la série."""
    return a.serie.horodatage[a.est_ete]


def par_mois(a: Analyse, valeurs, agregat: str) -> pd.Series:
    """Agrégat (« sum », « mean »…) par mois des valeurs horaires, sur l'été si la série le couvre."""
    x = pd.Series(np.asarray(valeurs, dtype=float)[a.est_ete], index=heures_ete(a))
    return getattr(x.groupby(x.index.month), agregat)()


def nuits_ete(a: Analyse) -> pd.Series:
    """Tmin des nuits complètes, restreint à l'été si la série le couvre."""
    n = a.nuits
    if a.ete_couvert and not n.empty:
        jours_ete = set(heures_ete(a).normalize())
        n = n[n.index.isin(jours_ete)]
    return n
