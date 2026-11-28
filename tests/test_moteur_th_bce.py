"""
Comparaison heure par heure avec un moteur Th-BCE (0.9.20).
Référence : tests/donnees/resultat_th_bce_H3_th_d.csv, sortie horaire d'un groupe « logement » calculé
avec la météo H3 Th-D corrigée de l'altitude du projet (− 0,5 °C). Colonnes : T ext, occupation, T air,
T opérative, T radiante, HR, θrm, DH, limite de confort chaud, limite corrigée des systèmes (brasseurs d'air).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd

from calcul.analyse import analyser
from calcul.dh_re2020 import calculer_dh
from calcul.hypotheses import charger_hypotheses, regle_heure_hiver, valeur
from calcul.serie import charger_catalogue, charger_serie
from config.reglages import REGLAGE_RE2020

# ============================================================
# DONNÉES
# ============================================================
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTAT = os.path.join(RACINE, "tests", "donnees", "resultat_th_bce_H3_th_d.csv")
COLONNES = ["text", "occ", "tair", "top", "trad", "hr", "trm", "dh", "limite", "limite_corrigee"]
CORRECTION_ALTITUDE = -0.5          # °C : météo du moteur = H3 Th-D de l'outil − 0,5 °C (altitude du projet)
DH_MOTEUR = 399.253                 # avec la limite corrigée des brasseurs d'air (propre au bâtiment)
DH_SANS_SYSTEME = 932.893           # même calcul, limite non corrigée : ce que calcule l'outil
ECART_LIMITE_SANS_ALTITUDE = 0.165  # 0,33 × 0,5 °C : limite avec le fichier H3 Th-D non corrigé
HYP = charger_hypotheses()
REF = pd.read_csv(RESULTAT, sep=";", decimal=",", encoding="utf-8-sig", header=0, names=COLONNES)
OCC = REF["occ"].to_numpy().astype(bool)


def _serie():
    ligne = charger_catalogue().set_index("id").loc["H3_th_d"].to_dict(); ligne["id"] = "H3_th_d"
    return charger_serie(ligne, int(valeur(HYP, "decalage_heure_ete")), regle_heure_hiver(HYP))


def _dh(text, serie):
    """DH RE2020 de l'outil sur la température opérative du moteur."""
    return calculer_dh(REF["top"].to_numpy(), text, occupation=OCC, decalage_heure=serie.decalage_legal,
                       seuil_bas=valeur(HYP, "seuil_nuit_dh"), seuil_haut=valeur(HYP, "seuil_jour_max"),
                       heure_debut_jour=int(valeur(HYP, "jour_debut")), heure_fin_jour=int(valeur(HYP, "jour_fin")),
                       details=True)


def test_meteo_h3_th_d_corrigee_de_l_altitude():
    assert np.allclose(_serie().t + CORRECTION_ALTITUDE, REF["text"], atol=1e-3)


def test_occupation_identique():
    assert np.array_equal(analyser(_serie(), REGLAGE_RE2020, HYP).occupe, OCC)


def test_theta_rm_et_limite_de_confort_identiques():
    """
    Même météo : θrm identique à toute heure, limite de confort identique aux 6 748 heures occupées
    (aux heures inoccupées, le moteur inscrit une limite ≥ 30 °C qui les exclut).
    """
    s = _serie()
    r = _dh(s.t + CORRECTION_ALTITUDE, s)
    assert np.abs(np.repeat(r["theta_rm"], 24) - REF["trm"]).max() < 1e-6
    assert OCC.sum() == 6748 and np.abs(r["seuil_horaire"] - REF["limite"])[OCC].max() < 1e-6
    retenue = r["heures_retenues"]
    assert round(r["dh"], 3) == DH_SANS_SYSTEME
    assert np.isclose((np.maximum(REF["top"] - REF["limite"], 0) * retenue).sum(), DH_SANS_SYSTEME, atol=1e-3)


def test_limite_avec_le_fichier_non_corrige():
    """Sans la correction d'altitude, θrm est 0,5 °C trop haut : limite jusqu'à 0,165 °C au-dessus."""
    s = _serie()
    r = _dh(s.t, s)
    ecart = (r["seuil_horaire"] - REF["limite"])[r["heures_retenues"]]
    assert np.isclose(ecart.max(), ECART_LIMITE_SANS_ALTITUDE, atol=1e-3) and ecart.min() >= -1e-6


def test_dh_du_moteur_avec_la_limite_corrigee_des_systemes():
    """DH du moteur = max(T op − limite corrigée, 0) × occupation ; la correction (brasseurs) relève la limite."""
    dh = np.maximum(REF["top"] - REF["limite_corrigee"], 0) * OCC
    assert np.allclose(dh, REF["dh"], atol=1e-6) and round(float(REF["dh"].sum()), 3) == DH_MOTEUR
    assert (REF["limite_corrigee"] >= REF["limite"] - 1e-9)[OCC].all()
