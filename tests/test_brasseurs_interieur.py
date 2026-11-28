"""
Brasseurs d'air d'un fichier intérieur (0.9.24) : limite corrigée importée ou brasseurs saisis (fiche 8.32 ou
simplifié), face à la sortie horaire d'un moteur Th-BCE.
Référence : tests/donnees/resultat_th_bce_H3_tracc_vdc.csv, logement avec brasseurs (séjour le jour, chambres la
nuit), météo H3 · TRACC +2,7 °C vague de chaleur sans correction d'altitude. Colonnes : T ext, occupation, T air,
T opérative, T radiante, HR, θrm, DH, limite de confort, limite corrigée (formule 2547).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
import pytest

from calcul.analyse import analyser
from calcul.brasseurs import (MAXIMAL, MODE_LIMITE, MODE_SAISIS, NIVEAU_FICHE, NIVEAU_SIMPLIFIE, appliquer_brasseurs,
                              brasseur_simplifie, preparer_brasseurs, vitesse_air, Groupe, SURFACE_SIMPLIFIEE,
                              VOLUME_SIMPLIFIE)
from calcul.hypotheses import charger_hypotheses, regle_heure_hiver, valeur
from calcul.interieur import rattacher_exterieur
from calcul.serie import charger_catalogue, charger_serie, lire_fichier_importe
from config.reglages import REGLAGE_RE2020
from export.export import FichierExport, PREFIXE_RELEVEMENT, tableau_horaire

# ============================================================
# DONNÉES
# ============================================================
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTAT = os.path.join(RACINE, "tests", "donnees", "resultat_th_bce_H3_tracc_vdc.csv")
COLONNES = ["text", "occ", "tair", "top", "trad", "hr", "trm", "dh", "limite", "limite_corrigee"]
EXTERIEUR = "H3_tracc_plus2_7_vdc"
DH_MOTEUR = 1438.031                # avec la limite corrigée des brasseurs
DH_SANS_BRASSEUR = 2442.022         # même fichier, limite non corrigée
TOLERANCE_SIMPLIFIE = 1.5           # °C.h : paramètres simplifiés déduits des paliers du moteur (≈ 0,1 %)
SIMPLIFIE = {"mode": MODE_SAISIS, "niveau": NIVEAU_SIMPLIFIE,
             "types": [{"usage": "jour", "vitesse_max": 0.85, "part_brassee": 0.33},
                       {"usage": "nuit", "vitesse_max": 1.03, "part_brassee": 1.0}]}
HYP = charger_hypotheses()
REF = pd.read_csv(RESULTAT, sep=";", decimal=",", encoding="utf-8-sig", header=0, names=COLONNES)
RELEVEMENT_MOTEUR = (REF["limite_corrigee"] - REF["limite"]).to_numpy()


def _nombre(v) -> str:
    return repr(float(v)).replace(".", ",")


def _texte(colonnes=("top", "tair", "trad", "limite_corrigee"), entete="heure;Top;Tair;Trad;Tlim_corr") -> str:
    valeurs = REF[list(colonnes)].to_numpy()
    return entete + "\n" + "\n".join(f"{i};" + ";".join(_nombre(x) for x in ligne) for i, ligne in enumerate(valeurs))


TEXTE_COMPLET = _texte()


def _exterieur():
    ligne = charger_catalogue().set_index("id").loc[EXTERIEUR].to_dict(); ligne["id"] = EXTERIEUR
    return charger_serie(ligne, int(valeur(HYP, "decalage_heure_ete")), regle_heure_hiver(HYP))


EXT = _exterieur()


def _serie(brasseurs=None, texte=TEXTE_COMPLET):
    s = lire_fichier_importe(texte.encode(), "moteur.csv", "UTC", int(valeur(HYP, "decalage_heure_ete")), 3,
                             regle_heure_hiver(HYP), nature="intérieur")
    rattacher_exterieur(s, EXT)
    appliquer_brasseurs(s, brasseurs)
    return s


def _analyse(brasseurs=None, texte=TEXTE_COMPLET):
    return analyser(_serie(brasseurs, texte), REGLAGE_RE2020, HYP)


# ============================================================
# LECTURE DES COLONNES FACULTATIVES
# ============================================================

def test_colonnes_facultatives_reperees_par_leur_nom():
    s = _serie(texte=_texte(("top", "tair", "trad", "limite_corrigee", "hr"), "heure;Top;Tair;Trad;Tlim_corr;HR"))
    assert set(s.composantes) == {"air", "radiante", "limite_corrigee"}
    assert np.allclose(s.t, REF["top"]) and np.allclose(s.composantes["radiante"], REF["trad"])
    assert any(a.startswith("Colonne(s) ignorée(s) : hr") for a in s.avertissements)


def test_temperature_d_air_garde_l_air_pour_les_brasseurs():
    s = lire_fichier_importe(_texte(("tair", "trad"), "heure;Tair;Trad").encode(), "air.csv", "UTC", 2, 3,
                             regle_heure_hiver(HYP), nature="intérieur", type_temperature="air")
    assert np.allclose(s.composantes["air"], REF["tair"]) and np.allclose(s.t, 0.5 * (REF["tair"] + REF["trad"]))


# ============================================================
# RECETTE FACE AU MOTEUR TH-BCE
# ============================================================

def test_sans_brasseur():
    a = _analyse()
    assert a.relevement is None and round(float(a.dh_h.sum()), 3) == DH_SANS_BRASSEUR


def test_limite_corrigee_importee_redonne_le_moteur():
    a = _analyse({"mode": MODE_LIMITE})
    assert round(float(a.dh_h.sum()), 3) == DH_MOTEUR and a.message_methode == ""
    occupe = REF["occ"].to_numpy().astype(bool)
    assert np.abs(a.seuil - REF["limite_corrigee"])[occupe & (RELEVEMENT_MOTEUR > 0)].max() < 1e-6


def test_brasseurs_simplifies_comme_le_moteur():
    """Marche aux mêmes heures que le moteur (8 760 h) ; relèvement à 0,05 °C près ; DH à 0,1 % près."""
    a = _analyse(SIMPLIFIE)
    assert np.array_equal(a.relevement > 1e-9, RELEVEMENT_MOTEUR > 1e-6)
    assert np.abs(a.relevement - RELEVEMENT_MOTEUR).max() < 0.05
    assert abs(float(a.dh_h.sum()) - DH_MOTEUR) < TOLERANCE_SIMPLIFIE


def test_niveau_simplifie_vitesse_et_ponderation():
    """Le type fiche 8.32 équivalent donne la vitesse saisie au débit maximal et Ratbr = part × RatUs."""
    b = brasseur_simplifie("jour", 0.85, 0.33)
    t = preparer_brasseurs(Groupe("L", SURFACE_SIMPLIFIEE, VOLUME_SIMPLIFIE, [b]))[0]
    assert vitesse_air(t, MAXIMAL, VOLUME_SIMPLIFIE) == pytest.approx(0.85)
    assert t.ratio_brasse / t.ratio_usage == pytest.approx(0.33)


def test_fiche_8_32_baisse_le_dh():
    fiche = {"mode": MODE_SAISIS, "niveau": NIVEAU_FICHE, "surface_m2": 60.0, "volume_m3": 150.0,
             "types": [{"usage": "jour", "nombre": 1, "debit_max_m3h": 6000.0, "caractere_debit": "declaree",
                        "surface_desservie_m2": 15.0},
                       {"usage": "nuit", "nombre": 1, "debit_max_m3h": 6000.0, "caractere_debit": "declaree",
                        "surface_desservie_m2": 15.0}]}
    a = _analyse(fiche)
    assert DH_MOTEUR * 0.5 < float(a.dh_h.sum()) < DH_SANS_BRASSEUR
    assert "fiche 8.32" in a.serie.brasseurs["texte"]


def test_export_colonne_relevement():
    a = _analyse(SIMPLIFIE)
    df = tableau_horaire([FichierExport("logement", a, [])])
    col = f"{PREFIXE_RELEVEMENT} logement (°C)"
    assert list(df.columns).index(col) == list(df.columns).index("seuil logement (°C)") + 1
    assert np.allclose(df[col], a.relevement)


# ============================================================
# CONTRÔLES
# ============================================================

def test_limite_demandee_sans_colonne():
    with pytest.raises(ValueError, match="corr"):
        _serie({"mode": MODE_LIMITE}, _texte(("top",), "heure;Top"))


def test_sans_air_ni_radiante_signale():
    s = _serie(SIMPLIFIE, _texte(("top",), "heure;Top"))
    assert any("radiante est supposée égale à l'air" in a for a in s.avertissements)


def test_surface_brassee_au_dela_de_la_surface_occupee():
    """Fiche 8.32 : 2 brasseurs de nuit sur 30 m² pour 60 m² → Ratbr 0,5 > RatUs nuit 0,36 : refusé."""
    fiche = {"mode": MODE_SAISIS, "niveau": NIVEAU_FICHE, "surface_m2": 60.0, "volume_m3": 150.0,
             "types": [{"usage": "nuit", "nombre": 2, "debit_max_m3h": 6000.0, "caractere_debit": "declaree",
                        "surface_desservie_m2": 30.0}]}
    with pytest.raises(ValueError, match="surface occupée"):
        _serie(fiche, _texte(("top",), "heure;Top"))


def test_brasseurs_refuses_sur_un_fichier_meteo():
    with pytest.raises(ValueError, match="intérieur"):
        appliquer_brasseurs(EXT, SIMPLIFIE)
