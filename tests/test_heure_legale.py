"""
Heure légale de calcul (0.9.20) : UTC + 1 l'hiver, UTC + 2 l'été.
Référence : scénario d'occupation logement exporté heure par heure par un moteur Th-BCE
(tests/donnees/occupation_th_bce_logement.csv, 8 760 h, 1 = occupé, indice = heure UTC de l'année type).
"""
import dataclasses, io, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
import pytest

from calcul.analyse import analyser
from calcul.hypotheses import charger_hypotheses, regle_heure_hiver
from calcul.serie import (JOUR_DEBUT_HEURE_ETE, JOUR_FIN_HEURE_ETE, charger_catalogue, charger_serie,
                          lire_fichier_importe)
from config.reglages import REGLAGE_RE2020

# ============================================================
# DONNÉES
# ============================================================
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OCCUPATION_TH_BCE = os.path.join(RACINE, "tests", "donnees", "occupation_th_bce_logement.csv")
HYP = charger_hypotheses()
CAT = charger_catalogue().set_index("id")
HEURE_PASSAGE_ETE = (JOUR_DEBUT_HEURE_ETE - 1) * 24       # indice UTC du 21 mars, 0h
HEURE_RETOUR_HIVER = JOUR_FIN_HEURE_ETE * 24              # indice UTC du 21 octobre, 0h


def _serie(identifiant="H1a_th_d"):
    ligne = CAT.loc[identifiant].to_dict(); ligne["id"] = identifiant
    return charger_serie(ligne, int(HYP["decalage_heure_ete"]["valeur"]), regle_heure_hiver(HYP))


def test_regle_des_hypotheses_egale_aux_valeurs_par_defaut():
    assert regle_heure_hiver(HYP) == (1, JOUR_DEBUT_HEURE_ETE, JOUR_FIN_HEURE_ETE)


def test_occupation_logement_identique_au_moteur_th_bce():
    """Les 8 760 heures du masque d'occupation logement RE2020 = celles du moteur Th-BCE (0 écart ; 208 avant)."""
    reference = pd.read_csv(OCCUPATION_TH_BCE)["occupe"].to_numpy().astype(bool)
    a = analyser(_serie(), REGLAGE_RE2020, HYP)
    assert len(reference) == len(a.occupe) == 8760
    assert int((a.occupe != reference).sum()) == 0


def test_heure_legale_hiver_et_ete():
    s = _serie()
    h = s.horodatage_legal
    assert h[0] == pd.Timestamp("2018-01-01 01:00")                            # 0h UTC → 1h l'hiver
    assert s.horodatage[0] == pd.Timestamp("2018-01-01 02:00")                 # affichage inchangé : UTC + 2
    assert h[HEURE_PASSAGE_ETE - 1] == pd.Timestamp("2018-03-21 00:00")        # dernière heure d'hiver
    assert h[HEURE_PASSAGE_ETE] == pd.Timestamp("2018-03-21 02:00")            # 1h n'existe pas
    assert h[HEURE_RETOUR_HIVER - 1] == h[HEURE_RETOUR_HIVER] == pd.Timestamp("2018-10-21 01:00")   # 1h doublée
    assert (s.horodatage[HEURE_PASSAGE_ETE:HEURE_RETOUR_HIVER] == h[HEURE_PASSAGE_ETE:HEURE_RETOUR_HIVER]).all()


def test_jours_du_changement_d_heure_complets():
    """Le jour du passage à l'heure d'été compte 23 h, celui du retour 25 h : ils restent des jours complets."""
    jours = analyser(_serie(), REGLAGE_RE2020, HYP).jours
    assert jours.loc[pd.Timestamp("2018-03-21"), "n"] == 23
    assert jours.loc[pd.Timestamp("2018-10-21"), "n"] == 25
    assert len(jours) == 364                                                   # 1er janvier incomplet (0h manque)


def test_dh_inchanges_par_l_heure_d_hiver():
    """Période de confort adaptatif en heure d'été : l'heure d'hiver ne change pas le DH de référence."""
    s = _serie()
    sans_hiver = dataclasses.replace(s, correction_hiver=None)
    dh = [round(float(analyser(x, REGLAGE_RE2020, HYP).dh_h.sum()), 3) for x in (s, sans_hiver)]
    assert dh == [886.850, 886.850]


def test_releve_date_en_utc_heure_francaise_reelle():
    """Relevé daté en UTC : changement d'heure officiel (25 mars 2018, 1h UTC)."""
    dates = pd.date_range("2018-03-24 22:00", periods=6, freq="h")
    texte = "date;heure;T\n" + "\n".join(f"{d:%Y-%m-%d};{d:%H}:00;20" for d in dates)
    s = lire_fichier_importe(texte.encode(), "releve.csv", "UTC")
    assert list(s.horodatage_legal.hour) == [23, 0, 1, 3, 4, 5]                # UTC + 1, puis UTC + 2 (2h manque)
    assert list(s.horodatage.hour) == [0, 1, 2, 3, 4, 5]                       # affichage : UTC + 2


def test_fichier_en_heure_legale_sans_correction():
    texte = "heure;T\n" + "\n".join(f"{i};20" for i in range(8760))
    s = lire_fichier_importe(texte.encode(), "legal.csv", "légale")
    assert s.correction_hiver is None and s.horodatage_legal.equals(s.horodatage)
