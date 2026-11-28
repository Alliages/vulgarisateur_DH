"""
============================================================
 FICHIER INTÉRIEUR — température extérieure de référence (0.9.22)
============================================================
 Un fichier intérieur (température d'un logement) n'a pas de
 température extérieure : son seuil de DH RE2020 (adaptatif entre
 26 et 28 °C le jour, 26 °C la nuit) et sa période de confort
 adaptatif viennent d'un fichier MÉTÉO du catalogue, choisi à l'import.

 rattacher_exterieur(serie_int, serie_ext, correction) :
   1. température extérieure = fichier météo + correction (altitude
      du projet, en °C, 0 par défaut) ;
   2. θrm et période de confort adaptatif calculés sur TOUT le fichier
      extérieur (ses jours = blocs de 24 h depuis son début, comme
      calculer_dh) : un relevé intérieur de quelques jours profite de
      l'historique extérieur ;
   3. alignement heure par heure sur le fichier intérieur :
        - un des deux est une année type → par mois, jour et heure
          (le 29 février reprend le 28) ;
        - deux relevés datés → par horodatage ;
      sur les horodatages AFFICHÉS des deux fichiers (même base que
      l'onglet Comparer). Une heure intérieure sans extérieur → erreur.
   4. un fichier extérieur partiel (observations) doit commencer au
      moins JOURS_HISTORIQUE_MIN jours avant le relevé intérieur :
      sinon θrm n'est pas fiable, analyser() se replie sur le DH basic.
 Le résultat est rangé dans serie_int.exterieur (dict).
 rattacher_seuil(serie_int, serie_seuil) (0.9.25) : limite de confort
 lue dans un fichier séparé (ouverture directe), alignée de la même
 façon, rangée comme la colonne « corr » (composantes["limite_corrigee"]).
 Module sans Streamlit (testé dans tests/test_interieur.py et
 tests/test_import_rapide.py).
============================================================
"""

import numpy as np
import pandas as pd

from calcul.dh_re2020 import moyenne_glissante_exterieure, periode_confort_adaptatif

# ============================================================
# PARAMÈTRES
# ============================================================
HEURES_PAR_JOUR = 24
JOURS_HISTORIQUE_MIN = 21          # 0,8²¹ ≈ 1 % : poids restant du départ de θrm après 21 jours
INIT_ANNEE = "re2020"              # extérieur année complète : θrm = 0 au 1er janvier (Th-BCE)
INIT_PARTIEL = "premier_jour"      # extérieur partiel (observations) : θrm = moyenne du premier jour


# ============================================================
# OUTILS
# ============================================================

def _est_annee_type(serie) -> bool:
    return str(serie.meta.get("periode", "")).startswith("année type")


def _cles(horodatage: pd.DatetimeIndex, par_jour_de_l_annee: bool) -> pd.Index:
    """Clé d'alignement : (mois, jour, heure) entre une année type et un autre fichier, sinon l'horodatage."""
    if not par_jour_de_l_annee:
        return pd.Index(horodatage)
    jour = np.where((horodatage.month == 2) & (horodatage.day == 29), 28, horodatage.day)
    return pd.MultiIndex.from_arrays([horodatage.month, jour, horodatage.hour])


def _periode_lisible(horodatage: pd.DatetimeIndex, manque: np.ndarray) -> str:
    h = horodatage[manque]
    return f"{h[0]:%d/%m/%Y %Hh} – {h[-1]:%d/%m/%Y %Hh}"


# ============================================================
# RATTACHEMENT
# ============================================================

def rattacher_exterieur(serie_int, serie_ext, correction: float = 0.0, identifiant: str = "") -> list:
    """
    Range dans serie_int.exterieur la température extérieure de référence alignée (t), θrm et période de confort
    adaptatif heure par heure. Retourne les avertissements ; ValueError en français si l'extérieur ne couvre pas
    toutes les heures du fichier intérieur.
    """
    if not serie_int.est_interieur:
        raise ValueError("Seul un fichier intérieur reçoit une température extérieure de référence.")
    if serie_ext.est_interieur:
        raise ValueError("La température extérieure de référence doit venir d'un fichier météo.")
    correction = float(correction)
    t_ext = np.asarray(serie_ext.t, float) + correction

    # --- θrm et période adaptative sur tout le fichier extérieur (jours de 24 h depuis son début) ---
    complet = bool(serie_ext.annee_complete)
    theta_jour = moyenne_glissante_exterieure(t_ext, initialisation=INIT_ANNEE if complet else INIT_PARTIEL)
    periode_jour = periode_confort_adaptatif(theta_jour)
    n_ext = len(t_ext)
    ext = pd.DataFrame({"t": t_ext, "theta_rm": np.repeat(theta_jour, HEURES_PAR_JOUR)[:n_ext],
                        "periode": np.repeat(periode_jour, HEURES_PAR_JOUR)[:n_ext]})

    # --- Alignement sur les heures du fichier intérieur ---
    par_jour = _est_annee_type(serie_int) or _est_annee_type(serie_ext)
    ext.index = _cles(serie_ext.horodatage, par_jour)
    ext = ext[~ext.index.duplicated(keep="first")]
    aligne = ext.reindex(_cles(serie_int.horodatage, par_jour))
    manque = aligne["t"].isna().to_numpy()
    if manque.any():
        raise ValueError(f"Le fichier extérieur « {serie_ext.libelle} » ne couvre pas {int(manque.sum())} heure(s) du "
                         f"fichier intérieur ({_periode_lisible(serie_int.horodatage, manque)}). Choisir un fichier "
                         "extérieur qui couvre toute la période.")

    # --- Historique avant le relevé (extérieur partiel seulement) ---
    avertissements = []
    historique = None if (complet or par_jour) else (serie_int.horodatage[0] - serie_ext.horodatage[0]).days
    fiable = historique is None or historique >= JOURS_HISTORIQUE_MIN
    if not fiable:
        avertissements.append(f"Le fichier extérieur commence {historique} jour(s) avant le relevé intérieur "
                              f"(au moins {JOURS_HISTORIQUE_MIN} pour une température extérieure lissée fiable) : "
                              "DH à seuils fixes 26/28 °C.")

    serie_int.exterieur = {
        "id": identifiant or serie_ext.id, "libelle": serie_ext.libelle, "correction": correction,
        "t": aligne["t"].to_numpy(float), "theta_rm": aligne["theta_rm"].to_numpy(float),
        "periode": aligne["periode"].to_numpy(bool), "meta": dict(serie_ext.meta), "fiable": fiable,
        "historique_jours": historique,
    }
    serie_int.avertissements = list(serie_int.avertissements) + avertissements
    return avertissements


def rattacher_seuil(serie_int, serie_seuil, nom: str = "") -> list:
    """
    Limite de confort lue dans un fichier SÉPARÉ (ouverture directe, 0.9.25), alignée heure par heure sur le fichier
    intérieur comme la température extérieure (année type : mois, jour, heure ; deux relevés : horodatage). Rangée
    dans serie_int.composantes["limite_corrigee"] : même rôle que la colonne « corr » du fichier intérieur (le DH se
    calcule sur cette limite, calcul/brasseurs.py, mode « limite du fichier »). Retourne les avertissements ;
    ValueError en français si une heure intérieure n'a pas de seuil.
    """
    if not serie_int.est_interieur:
        raise ValueError("Un fichier de seuil ne s'applique qu'à un fichier intérieur.")
    nom = nom or serie_seuil.libelle
    par_jour = _est_annee_type(serie_int) or _est_annee_type(serie_seuil)
    seuil = pd.Series(np.asarray(serie_seuil.t, float), index=_cles(serie_seuil.horodatage, par_jour))
    seuil = seuil[~seuil.index.duplicated(keep="first")]
    aligne = seuil.reindex(_cles(serie_int.horodatage, par_jour))
    manque = aligne.isna().to_numpy()
    if manque.any():
        raise ValueError(f"Le fichier de seuil « {nom} » ne couvre pas {int(manque.sum())} heure(s) du fichier "
                         f"intérieur ({_periode_lisible(serie_int.horodatage, manque)}) : les deux fichiers doivent "
                         "avoir les mêmes heures.")
    avertissements = []
    if "limite_corrigee" in serie_int.composantes:
        avertissements.append(f"Colonne « corr » du fichier intérieur remplacée par le fichier de seuil « {nom} ».")
    serie_int.composantes = {**serie_int.composantes, "limite_corrigee": aligne.to_numpy(float)}
    serie_int.avertissements = list(serie_int.avertissements) + avertissements
    return avertissements


def texte_exterieur(serie) -> str:
    """« H3 · Th-D canicule (− 0,5 °C) » : température extérieure de référence d'un fichier intérieur, ou ""."""
    e = serie.exterieur
    if not e:
        return ""
    corr = f" ({'+' if e['correction'] > 0 else '−'} {abs(e['correction']):g} °C)".replace(".", ",") \
        if e["correction"] else ""
    return f"{e['libelle']}{corr}"
