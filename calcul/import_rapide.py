"""
============================================================
 OUVERTURE DIRECTE — fichiers déposés dans le menu de gauche (0.9.25)
============================================================
 Un ou deux CSV déposés ensemble, sans la fenêtre d'import : l'outil
 devine leur rôle et ses réglages, que l'interface affiche ensuite
 (« Réglages supposés », modifiables).

 Rôle d'un fichier (noms de colonnes en minuscules, colonnes de temps
 exclues : date;heure, sinon la première colonne) :
   - SEUIL : la première colonne de valeurs contient « seuil », « corr »,
     « limite » ou le mot « lim » (Tlim, T_lim) ; si cette colonne ne
     dit rien (ex. « T »), le NOM DU FICHIER contient « seuil »,
     « limite » ou le mot « lim » (seuil_H3.csv, Tlim.csv ; pas
     « climat » ni « Limoges ») ;
   - INTÉRIEUR : une colonne de valeurs s'appelle Top, Tint, Trad, Tair
     (avec ou sans « _ ») ou contient « opérati », « intérieur » ou le
     mot « op » (O_Temp_op), sans « ext » ; à défaut, le nom du fichier
     contient Tint, Top, Tair, intérieur ou logement (nice_Tint.csv) ;
   - MÉTÉO sinon.
 Dépôt :
   - 1 fichier : ouvert seul (un seuil seul est refusé) ;
   - 2 fichiers dont 1 seuil : l'autre est un fichier INTÉRIEUR, le seuil
     remplace sa limite de confort (calcul/interieur.py, rattacher_seuil) ;
   - 2 températures de même rôle : comparaison (1er = onglet Analyser,
     2e = second fichier de l'onglet Comparer) ;
   - autres cas (2 seuils, 1 intérieur + 1 météo) : question posée.
 Réglages supposés :
   - base horaire : UTC pour une année type (heure;T, comme les fichiers
     RE2020 et les sorties horaires d'un moteur Th-BCE), légale pour un
     relevé daté ;
   - température : opérative, sauf si la première colonne est l'air ;
   - extérieur de référence : choisi par l'interface (fichier en cours) ;
     correction d'altitude 0 °C ;
   - limite de confort : le fichier de seuil, sinon une colonne « corr »
     du fichier intérieur, sinon calculée par l'outil.
 Module sans Streamlit (tests/test_import_rapide.py).
============================================================
"""

import os
import re
from dataclasses import dataclass

import numpy as np

from calcul.serie import (AVERTISSEMENT_UNE_COLONNE, MOT_LIMITE_CORRIGEE, NATURE_INTERIEUR, NATURE_METEO,
                          NB_HEURES_ANNEE, PERIODE_ANNEE_TYPE, TEMPERATURE_AIR, TEMPERATURE_OPERATIVE, SerieMeteo,
                          colonnes_temps, lire_csv_importe, lire_tableau, nom_affichable)

# ============================================================
# PARAMÈTRES
# ============================================================
ROLE_SEUIL, ROLE_INTERIEUR, ROLE_METEO = "seuil", NATURE_INTERIEUR, NATURE_METEO
ACTION_OUVRIR, ACTION_SEUIL, ACTION_COMPARER, ACTION_QUESTION = "ouvrir", "seuil", "comparer", "question"
NB_FICHIERS_MAX = 2
_LIM = r"limite|(^|[^a-zà-ÿ])t?[ _-]?lim($|[^a-zà-ÿ])"                  # lim, Tlim, T_lim, limite ; pas Limoges
MOTIF_SEUIL_COLONNE = re.compile(r"seuil|corr|" + _LIM)                  # + Tlim_corr, limite corrigée
MOTIF_SEUIL_NOM = re.compile(r"seuil|" + _LIM)                           # « corr » exclu : logement_corrige.csv
_MOT_OP = r"(^|[^a-zà-ÿ])op($|[^a-zà-ÿ])"                                # le mot « op » : O_Temp_op, theta_op
MOTIF_INTERIEUR = re.compile(r"^t[ _-]?(op|int|rad|air)|op[ée]rati|int[ée]rieur|" + _MOT_OP)
MOTIF_INTERIEUR_NOM = re.compile(r"(^|[^a-zà-ÿ])(tint|top|tair|int[ée]rieur|logement)($|[^a-zà-ÿ])")
MOTIF_AIR = re.compile(r"^t[ _-]?air|(^|[^a-zà-ÿ])air")
MOTIF_OPERATIVE = re.compile(r"^t[ _-]?op|op[ée]rati|" + _MOT_OP)
MOT_EXTERIEUR = "ext"
BASE_ANNEE_TYPE, BASE_RELEVE = "UTC", "légale"


@dataclass
class Fichier:
    """Un fichier déposé : nom, contenu brut, colonnes de valeurs (minuscules), rôle deviné."""
    nom: str
    contenu: bytes
    colonnes: list
    annee_type: bool
    role: str


# ============================================================
# RECONNAISSANCE
# ============================================================

def colonnes(contenu: bytes) -> tuple[list, bool]:
    """(colonnes de valeurs en minuscules, année type ?) d'un CSV importé ; ValueError en français."""
    df = lire_csv_importe(contenu)
    cols = [str(c).strip().lower() for c in df.columns]
    if len(cols) < 2:
        raise ValueError("Le fichier doit avoir au moins deux colonnes (heure;T, date;heure;T ou horodatage;T), "
                         "séparées par « ; » ou « , ».")
    temps = colonnes_temps(cols)
    annee_type = temps == [cols[0]] and cols[0] in ("heure", "h")
    return [c for c in cols if c not in temps], annee_type


def _est_interieure(colonne: str) -> bool:
    return MOT_EXTERIEUR not in colonne and bool(MOTIF_INTERIEUR.search(colonne))


def role(nom: str, valeurs: list) -> str:
    """« seuil », « intérieur » ou « météo » d'après les noms des colonnes de valeurs, puis le nom du fichier."""
    if not valeurs:
        return ROLE_METEO
    premiere = valeurs[0]
    if MOTIF_SEUIL_COLONNE.search(premiere):
        return ROLE_SEUIL
    if any(_est_interieure(c) for c in valeurs):
        return ROLE_INTERIEUR
    nom = os.path.splitext(nom)[0].lower()
    if MOTIF_SEUIL_NOM.search(nom):
        return ROLE_SEUIL
    if MOTIF_INTERIEUR_NOM.search(nom):
        return ROLE_INTERIEUR
    return ROLE_METEO


def reconnaitre(nom: str, contenu: bytes) -> Fichier:
    """Fichier déposé → Fichier (colonnes lues, rôle deviné). Erreur de lecture → ValueError avec le nom du fichier."""
    try:
        valeurs, annee_type = colonnes(contenu)
    except ValueError as e:
        raise ValueError(f"« {nom} » : {e}") from e
    return Fichier(nom, contenu, valeurs, annee_type, role(nom, valeurs))


def type_temperature(f: Fichier) -> str:
    """« air » si la première colonne de valeurs est l'air (Tair), sinon « opérative »."""
    premiere = f.colonnes[0] if f.colonnes else ""
    return TEMPERATURE_AIR if MOTIF_AIR.search(premiere) and not MOTIF_OPERATIVE.search(premiere)         else TEMPERATURE_OPERATIVE


def base_horaire(f: Fichier) -> str:
    """UTC pour une année type (fichiers RE2020, sorties de moteur), heure légale pour un relevé daté."""
    return BASE_ANNEE_TYPE if f.annee_type else BASE_RELEVE


def a_colonne_limite(f: Fichier) -> bool:
    """Fichier intérieur avec une colonne de limite corrigée (« corr ») : le DH se calcule sur elle."""
    return any(MOT_LIMITE_CORRIGEE in c for c in f.colonnes[1:])


def options(f: Fichier, nature: str | None = None) -> dict:
    """Réglages supposés d'un fichier de température (nature forcée à « intérieur » s'il a un seuil)."""
    nature = nature or (ROLE_INTERIEUR if f.role == ROLE_INTERIEUR else ROLE_METEO)
    o = {"nature": nature, "base": base_horaire(f)}
    if nature == ROLE_INTERIEUR:
        o["type_temperature"] = type_temperature(f)
    return o


# ============================================================
# RÉPARTITION D'UN DÉPÔT
# ============================================================

def repartir(fichiers: list) -> dict:
    """
    Fichiers reconnus → que faire :
      {"action": "ouvrir", "fichiers": [f]}                       un fichier de température ;
      {"action": "seuil", "fichiers": [temperature, seuil]}       température + fichier de seuil ;
      {"action": "comparer", "fichiers": [a, b]}                  deux températures de même rôle ;
      {"action": "question", "fichiers": [a, b]}                  à demander (2 seuils, intérieur + météo).
    Zéro, plus de deux fichiers ou un seuil seul → ValueError en français.
    """
    if not fichiers:
        raise ValueError("Aucun fichier déposé.")
    if len(fichiers) > NB_FICHIERS_MAX:
        raise ValueError(f"{len(fichiers)} fichiers déposés : {NB_FICHIERS_MAX} au plus (la température du logement "
                         "et son seuil, ou deux fichiers à comparer).")
    if len(fichiers) == 1:
        f = fichiers[0]
        if f.role == ROLE_SEUIL:
            raise ValueError(f"« {f.nom} » ressemble à un fichier de seuil : le déposer en même temps que la "
                             "température du logement.")
        return {"action": ACTION_OUVRIR, "fichiers": [f]}
    a, b = fichiers
    seuils = [f for f in fichiers if f.role == ROLE_SEUIL]
    if len(seuils) == 1:
        temperature = b if a.role == ROLE_SEUIL else a
        return {"action": ACTION_SEUIL, "fichiers": [temperature, seuils[0]]}
    if not seuils and a.role == b.role:
        return {"action": ACTION_COMPARER, "fichiers": [a, b]}
    return {"action": ACTION_QUESTION, "fichiers": [a, b]}


# ============================================================
# LECTURE DU FICHIER DE SEUIL
# ============================================================

def colonne_seuil(valeurs: list) -> str:
    """Colonne lue dans un fichier de seuil : celle qui contient « corr », sinon la première qui ressemble à un
    seuil, sinon la première colonne de valeurs."""
    return (next((c for c in valeurs if MOT_LIMITE_CORRIGEE in c), None)
            or next((c for c in valeurs if MOTIF_SEUIL_COLONNE.search(c)), None) or valeurs[0])


def lire_seuil(contenu: bytes, nom: str, base: str, decalage_ete: int = 2, trou_max: int = 3) -> SerieMeteo:
    """
    Fichier de seuil (limite de confort heure par heure, °C) → SerieMeteo (t = limite), mêmes formats et mêmes
    contrôles que la température (heure;T, date;heure;T, horodatage;T). Une colonne est lue (colonne_seuil) ;
    les autres sont ignorées, signalé. ValueError en français, avec le nom du fichier.
    """
    nom = nom_affichable(nom)
    try:
        df = lire_csv_importe(contenu)
        df.columns = [str(c).strip().lower() for c in df.columns]
        cols = list(df.columns)
        temps = colonnes_temps(cols)
        valeurs = [c for c in cols if c not in temps]
        if not valeurs:
            raise ValueError("colonne de seuil introuvable (heure;Tlim attendu).")
        col = colonne_seuil(valeurs)
        t, horo, decalage, complete, avert = lire_tableau(df[temps + [col]].copy(), base, decalage_ete, trou_max)
    except ValueError as e:
        raise ValueError(f"Fichier de seuil « {nom} » : {e}") from e
    if df.attrs.get("heure_ajoutee"):
        avert.append(AVERTISSEMENT_UNE_COLONNE)
    ignorees = [c for c in valeurs if c != col]
    if ignorees:
        avert.append(f"Fichier de seuil : colonne « {col} » lue, colonne(s) ignorée(s) : {', '.join(ignorees)}.")
    annee_type = temps == [cols[0]] and cols[0] in ("heure", "h") and len(t) in NB_HEURES_ANNEE
    meta = dict(zone="import", type="seuil", libelle=nom, periode=PERIODE_ANNEE_TYPE * annee_type, base_horaire=base)
    return SerieMeteo(f"seuil_{nom}", nom, np.asarray(t, float), horo, decalage, complete, meta, avert)
