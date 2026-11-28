"""
Fichier intérieur (0.9.22) : température d'un logement dont le seuil de DH est fixé par une température
extérieure de référence (fichier météo du catalogue + correction d'altitude).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
import pytest

from calcul.analyse import analyser
from calcul.hypotheses import charger_hypotheses, regle_heure_hiver, valeur
from calcul.interieur import JOURS_HISTORIQUE_MIN, rattacher_exterieur, texte_exterieur
from calcul.serie import charger_catalogue, charger_serie, lire_fichier_importe
from calcul.vagues_chaleur import vagues_du_fichier
from config.reglages import REGLAGE_RE2020
from export.export import FichierExport, PREFIXE_T_EXTERIEURE, tableau_horaire

# ============================================================
# DONNÉES
# ============================================================
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTAT_MOTEUR = os.path.join(RACINE, "tests", "donnees", "resultat_th_bce_H3_th_d.csv")
HYP = charger_hypotheses()
CAT = charger_catalogue().set_index("id")
CORRECTION_ALTITUDE = -0.5          # cas du moteur Th-BCE (H3 Th-D, altitude du projet)
DH_MOTEUR_SANS_SYSTEME = 932.893
DH_H1A_TH_D = 886.850
OBSERVATIONS = "Obs_trappes_ville_2026"   # 1er mai – 30 septembre 2026, UTC


def _catalogue(identifiant):
    ligne = CAT.loc[identifiant].to_dict(); ligne["id"] = identifiant
    return charger_serie(ligne, int(valeur(HYP, "decalage_heure_ete")), regle_heure_hiver(HYP))


def _nombre(v) -> str:
    return repr(float(v)).replace(".", ",")


def _interieur(lignes: str, base="UTC", **options):
    return lire_fichier_importe(lignes.encode(), "logement.csv", base, int(valeur(HYP, "decalage_heure_ete")), 3,
                                regle_heure_hiver(HYP), nature="intérieur", **options)


def _annee(valeurs, entete="heure;T") -> str:
    return entete + "\n" + "\n".join(f"{i};" + ";".join(_nombre(x) for x in np.atleast_1d(v))
                                     for i, v in enumerate(valeurs))


def _releve(debut, jours, t=29.0) -> str:
    dates = pd.date_range(debut, periods=24 * jours, freq="h")
    return "date;heure;T\n" + "\n".join(f"{d:%Y-%m-%d};{d:%H}:00;{_nombre(t)}" for d in dates)


MOTEUR = pd.read_csv(RESULTAT_MOTEUR, sep=";", decimal=",", encoding="utf-8-sig")
T_AIR, T_OP, T_RAD = (MOTEUR.iloc[:, k].to_numpy() for k in (2, 3, 4))
OCC_MOTEUR = MOTEUR.iloc[:, 1].to_numpy().astype(bool)
LIMITE_MOTEUR = MOTEUR.iloc[:, 8].to_numpy()


# ============================================================
# TESTS
# ============================================================

def test_moteur_th_bce_retrouve_par_l_import():
    """T opérative du moteur importée en fichier intérieur, H3 Th-D − 0,5 °C en extérieur : DH et limite du moteur."""
    s = _interieur(_annee(T_OP))
    rattacher_exterieur(s, _catalogue("H3_th_d"), CORRECTION_ALTITUDE)
    a = analyser(s, REGLAGE_RE2020, HYP)
    assert a.methode_effective == "RE2020" and round(float(a.dh_h.sum()), 3) == DH_MOTEUR_SANS_SYSTEME
    assert np.abs(a.seuil - LIMITE_MOTEUR)[OCC_MOTEUR].max() < 1e-6
    assert texte_exterieur(s) == "H3 · Th-D canicule (− 0,5 °C)"


def test_interieur_egal_a_sa_meteo_donne_le_meme_dh():
    meteo = _catalogue("H1a_th_d")
    s = _interieur(_annee(meteo.t))
    rattacher_exterieur(s, meteo)
    assert round(float(analyser(s, REGLAGE_RE2020, HYP).dh_h.sum()), 3) == DH_H1A_TH_D


def test_temperature_d_air_avec_et_sans_radiante():
    s = _interieur(_annee(np.c_[T_AIR, T_RAD], "heure;Tair;Trad"), type_temperature="air")
    assert np.allclose(s.t, 0.5 * (T_AIR + T_RAD)) and s.meta["temperature"] == "air + radiante → opérative"
    seul = _interieur(_annee(T_AIR), type_temperature="air")
    assert np.allclose(seul.t, T_AIR) and seul.meta["temperature"] == "air (≈ opérative)"
    assert seul.avertissements[0].startswith("Pas de colonne de température radiante")


def test_exterieur_qui_ne_couvre_pas_la_periode():
    s = _interieur(_annee(T_OP))
    with pytest.raises(ValueError, match="ne couvre pas"):
        rattacher_exterieur(s, _catalogue(OBSERVATIONS))


def test_releve_date_face_aux_observations():
    """Relevé de juillet : 69 jours d'observations avant, DH RE2020 ; début mai : trop peu d'historique, DH basic."""
    juillet = _interieur(_releve("2026-07-10", 5), base="légale")
    rattacher_exterieur(juillet, _catalogue(OBSERVATIONS))
    assert juillet.exterieur["historique_jours"] >= JOURS_HISTORIQUE_MIN
    assert analyser(juillet, REGLAGE_RE2020, HYP).methode_effective == "RE2020"
    mai = _interieur(_releve("2026-05-05", 3), base="légale")
    rattacher_exterieur(mai, _catalogue(OBSERVATIONS))
    a = analyser(mai, REGLAGE_RE2020, HYP)
    assert a.methode_effective == "basic" and "Fichier extérieur trop court" in a.message_methode


def test_releve_date_face_a_une_annee_type():
    """Relevé daté face à une année type : alignement par mois, jour et heure, θrm de l'année type complète."""
    s = _interieur(_releve("2024-07-10", 7), base="légale")
    rattacher_exterieur(s, _catalogue("H1a_th_d"))
    assert analyser(s, REGLAGE_RE2020, HYP).methode_effective == "RE2020"


def test_export_colonne_temperature_exterieure():
    s = _interieur(_annee(T_OP))
    rattacher_exterieur(s, _catalogue("H3_th_d"), CORRECTION_ALTITUDE)
    f = FichierExport("logement", analyser(s, REGLAGE_RE2020, HYP), [])
    df = tableau_horaire([f])
    col = f"{PREFIXE_T_EXTERIEURE} logement (°C)"
    assert list(df.columns[3:8]) == ["T logement (°C)", col, "seuil logement (°C)", "DH logement (°C.h)",
                                     "occupé logement"]
    assert np.allclose(df[col], _catalogue("H3_th_d").t + CORRECTION_ALTITUDE)
    meteo = FichierExport("météo", analyser(_catalogue("H3_th_d"), REGLAGE_RE2020, HYP), [])
    assert not any(c.startswith(PREFIXE_T_EXTERIEURE) for c in tableau_horaire([meteo]).columns)


def test_vagues_sur_l_interieur_avec_les_seuils_de_la_station_exterieure():
    s = _interieur(_annee(T_OP))
    rattacher_exterieur(s, _catalogue("H3_th_d"), CORRECTION_ALTITUDE)
    vagues, seuils = vagues_du_fichier(analyser(s, REGLAGE_RE2020, HYP), HYP)
    assert seuils is not None and seuils["zone"] == "H3"


def test_seul_un_fichier_interieur_recoit_un_exterieur():
    with pytest.raises(ValueError):
        rattacher_exterieur(_catalogue("H1a_th_d"), _catalogue("H3_th_d"))
