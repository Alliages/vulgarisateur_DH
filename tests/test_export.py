"""Tests de l'export (onglet ④ Exporter) : copier-coller, CSV « Excel français », Excel, alignement de 2 fichiers."""
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd

from calcul.hypotheses import charger_hypotheses, charger_indicateurs, remplacer_reperes
from calcul.analyse import analyser
from calcul.indicateurs import calculer_indicateurs
from calcul.occupation import scenario, scenario_predefini
from calcul.serie import charger_catalogue, charger_serie, serie_depuis_generateur
from config.reglages import REGLAGE_RE2020
from export.export import (COLONNE_ID, ENCODAGE_CSV, FichierExport, csv_export, excel_export, tableau_horaire,
                           texte_copier)

# ============================================================
# DONNÉES
# ============================================================
HYP, DEFS = charger_hypotheses(), charger_indicateurs()
CAT = charger_catalogue().set_index("id")
REGLAGE = dict(REGLAGE_RE2020, indicateurs=DEFS)
TEXTE_REGLAGE = "réglage RE2020"
VALEUR_PRECISE = 18.9798757918261           # température d'un fichier importé, à retrouver telle quelle dans le CSV
SEMAINE_ABSENTE = 29                         # S30 (0-based) : semaine d'absence du scénario personnalisé de test


# Relevé partiel de référence : fixture de test, hors catalogue de l'outil (retiré du catalogue en 0.9.9)
RELEVE_TEST = {"id": "releve_trappes_2026", "famille": "Observations", "zone": "H1a", "libelle": "Relevé Trappes mai 2026",
               "base_horaire": "légale", "format": "date_heure", "chemin": "tests/donnees/releve_trappes_2026.csv"}


def _fichier(identifiant, reglage=REGLAGE_RE2020):
    ligne = dict(RELEVE_TEST) if identifiant == RELEVE_TEST["id"] else CAT.loc[identifiant].to_dict()
    ligne["id"] = identifiant
    a = analyser(charger_serie(ligne), reglage, HYP)
    return FichierExport(a.serie.libelle, a, calculer_indicateurs(a, reglage, HYP, DEFS))


def _fichier_cree(t, debut="2018-01-01"):
    a = analyser(serie_depuis_generateur(t, debut, "test"), REGLAGE_RE2020, HYP)
    return FichierExport(a.serie.libelle, a, [])


def _relire_csv(octets: bytes) -> pd.DataFrame:
    """Partie horaire d'un CSV exporté (lignes « # » de tête retirées)."""
    lignes = [l for l in octets.decode(ENCODAGE_CSV).splitlines() if not l.startswith("#")]
    return pd.read_csv(io.StringIO("\n".join(lignes)), sep=";", decimal=",")


A, B, R = _fichier("H1a_th_d"), _fichier("H3_th_d"), _fichier("releve_trappes_2026")


def test_copier_coller_tableau_et_ecart():
    lignes = texte_copier([A, B], HYP, remplacer_reperes, "tableau").split("\n")
    assert lignes[0].split("\t") == ["Indicateur", A.nom, B.nom, "Écart"]
    assert lignes[1].split("\t") == ["DH (°C.h)", "887", "1606", "+719"]       # nombres lisibles par Excel
    assert len(lignes) == 1 + len(DEFS)


def test_copier_coller_texte_avec_reglage():
    texte = texte_copier([A], HYP, remplacer_reperes, "texte", texte_reglage=TEXTE_REGLAGE)
    assert texte.startswith("Météo et Chaleur v") and "Source :" in texte.splitlines()[-1]
    assert "19,2" in texte                                                        # 1 décimale, virgule


def test_csv_indicateurs_puis_horaire():
    lignes = csv_export([A, B], HYP, remplacer_reperes, TEXTE_REGLAGE).decode(ENCODAGE_CSV).splitlines()
    tete = [l for l in lignes if l.startswith("#")]
    assert len(tete) == 2 + 1 + len(DEFS)                                         # réglage, source, en-tête, indicateurs
    assert tete[3].startswith("# DH (°C.h);886,85;")
    donnees = pd.read_csv(io.StringIO("\n".join(lignes[len(tete):])), sep=";", decimal=",")
    assert len(donnees) == 8760 and list(donnees.columns[:3]) == [COLONNE_ID, "date", "heure"]
    assert abs(donnees[f"DH {A.nom} (°C.h)"].sum() - 886.850) < 0.05


def test_csv_indicateurs_seuls():
    lignes = csv_export([A], HYP, remplacer_reperes, TEXTE_REGLAGE, avec_horaire=False).decode(ENCODAGE_CSV).splitlines()
    assert lignes[2].startswith("Indicateur;") and len(lignes) == 3 + len(DEFS)


def test_releve_et_annee_type_alignes():
    """Un relevé de 9 jours à côté d'une année type : 8 760 lignes, le relevé n'occupe que ses jours."""
    df = tableau_horaire([A, R])
    assert len(df) == 8760
    assert df[f"T {R.nom} (°C)"].notna().sum() == len(R.analyse.serie.t)


def test_excel_feuilles():
    classeur = pd.ExcelFile(io.BytesIO(excel_export([A, B], HYP, remplacer_reperes, REGLAGE, TEXTE_REGLAGE)))
    assert classeur.sheet_names == ["indicateurs", "horaire", "hypotheses", "reglage_et_fichiers"]


# ============================================================
# 0.9.20 : PLEINE PRÉCISION, COLONNES « id » ET « occupé »
# ============================================================

def test_csv_horaire_en_pleine_precision():
    """Aller-retour CSV : égalité exacte des températures, 18,9798757918261 écrit en entier."""
    t = 18 + np.random.default_rng(1).random(48) * 10
    t[0] = VALEUR_PRECISE
    octets = csv_export([_fichier_cree(t)], HYP, remplacer_reperes, TEXTE_REGLAGE, avec_indicateurs=False)
    assert "18,9798757918261" in octets.decode(ENCODAGE_CSV)
    relu = _relire_csv(octets)
    assert np.array_equal(relu[[c for c in relu.columns if c.startswith("T ")][0]].to_numpy(), t)


def test_colonnes_dans_l_ordre():
    assert list(tableau_horaire([A]).columns) == [COLONNE_ID, "date", "heure", f"T {A.nom} (°C)", f"seuil {A.nom} (°C)",
                                                   f"DH {A.nom} (°C.h)", f"occupé {A.nom}"]


def test_occupe_un_fichier_et_coherence_avec_les_dh():
    df = tableau_horaire([A])
    occ, dh = df[f"occupé {A.nom}"], df[f"DH {A.nom} (°C.h)"]
    assert set(occ.unique()) == {0, 1} and occ.sum() < 8760
    assert (dh[occ == 0] == 0).all()                                            # absent → aucun DH
    assert np.array_equal(occ.to_numpy(dtype=bool), A.analyse.occupe)           # masque exact du calcul


def test_occupe_sans_occupation_vaut_1_partout():
    f = _fichier("H1a_th_d", dict(REGLAGE_RE2020, occupation=False))
    assert (tableau_horaire([f])[f"occupé {f.nom}"] == 1).all()


def test_occupe_scenario_personnalise_semaine_absente():
    """Scénario 24h/24 avec une semaine d'absence : exactement 168 zéros consécutifs."""
    sc = scenario(scenario_predefini("24h/24 toute l'année")["grille"], (SEMAINE_ABSENTE,))
    f = _fichier("H1a_th_d", dict(REGLAGE_RE2020, occupation_perso=sc))
    zeros = np.flatnonzero(tableau_horaire([f])[f"occupé {f.nom}"].to_numpy() == 0)
    assert len(zeros) == 168 and zeros[-1] - zeros[0] == 167


def test_deux_fichiers_une_colonne_occupe_chacun_et_un_seul_id():
    df = tableau_horaire([A, R])
    assert list(df.columns).count(COLONNE_ID) == 1
    assert {f"occupé {A.nom}", f"occupé {R.nom}"} <= set(df.columns)
    assert np.array_equal(df[COLONNE_ID].to_numpy(), np.arange(1, len(df) + 1))
    occ_r = df[f"occupé {R.nom}"]
    assert occ_r.notna().sum() == df[f"T {R.nom} (°C)"].notna().sum() == len(R.analyse.serie.t)   # mêmes lignes


def test_id_annee_bissextile_releve_partiel_et_csv():
    assert tableau_horaire([A])[COLONNE_ID].dtype == np.int64
    assert tableau_horaire([A])[COLONNE_ID].tolist() == list(range(1, 8761))
    bissextile = tableau_horaire([_fichier_cree(np.full(8784, 20.0), "2020-01-01")])
    assert bissextile[COLONNE_ID].tolist() == list(range(1, 8785))
    assert tableau_horaire([R])[COLONNE_ID].tolist() == list(range(1, len(R.analyse.serie.t) + 1))
    relu = _relire_csv(csv_export([A], HYP, remplacer_reperes, TEXTE_REGLAGE, avec_indicateurs=False))
    assert relu[COLONNE_ID].dtype == np.int64 and relu[f"occupé {A.nom}"].dtype == np.int64   # ni « 1,0 » ni « .0 »


if __name__ == "__main__":
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            f(); print("OK ", nom)
