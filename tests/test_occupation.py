"""Tests de l'occupation personnalisée (0.9.20) : grille 7 × 24 + semaines d'absence."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
import pytest

from calcul.analyse import analyser, occupation_du_reglage
from calcul.hypotheses import charger_hypotheses, libelle_occupation, masque_occupation
from calcul.occupation import (MOIS_COURTS, SCENARIOS_RE2020, grille_depuis_presences, libelle, libelle_court,
                               nom_scenario, scenario_predefini, NB_SEMAINES, SEMAINE_INOCCUPEE_LOGEMENT,
                               SEMAINES_AOUT, SEMAINES_ETE_SCOLAIRE, SEMAINES_NOEL,
                               dates_semaines_annee_type, description, heures_annee_type, heures_par_semaine,
                               libelle_semaines, masque_personnalise, mois_des_semaines, numero_semaine,
                               plages_de_semaines, scenario, scenario_logement_re2020, semaines_depuis_plages)
from calcul.serie import charger_catalogue, charger_serie
from config.reglages import REGLAGE_RE2020

# ============================================================
# DONNÉES
# ============================================================
PLEINE = np.ones((7, 24), dtype=bool)                                           # 24h/24
BUREAUX_9_18 = grille_depuis_presences({j: [(9, 18)] for j in range(5)})        # grille d'essai (45 h)
HYP = charger_hypotheses()
CAT = charger_catalogue().set_index("id")
ANNEE_CONVENTION = pd.date_range("2018-01-01", periods=8760, freq="h")     # 1er janvier = lundi
TOUTES = tuple(range(NB_SEMAINES))


def _arrays(horodatage):
    return horodatage.hour.to_numpy(), horodatage.day_of_week.to_numpy(), horodatage.day_of_year.to_numpy()


def _masque(sc, horodatage=ANNEE_CONVENTION):
    return masque_personnalise(*_arrays(horodatage), sc)


def _serie_h1a():
    ligne = CAT.loc["H1a_th_d"].to_dict(); ligne["id"] = "H1a_th_d"
    return charger_serie(ligne)


def _dh(**reglage):
    return float(analyser(_serie_h1a(), dict(REGLAGE_RE2020, **reglage), HYP).dh_h.sum())


# ============================================================
# NUMÉROS DE SEMAINE
# ============================================================

def test_semaines_annee_conventionnelle():
    """1er janvier = lundi : S1 = jours 1 à 7, S52 = jours 358 à 364, S53 = le 31 décembre seul."""
    ja = np.array([1, 7, 8, 358, 364, 365])
    js = (ja - 1) % 7
    assert list(numero_semaine(js, ja)) == [0, 0, 1, 51, 51, 52]


def test_semaines_annee_reelle():
    """2026 : le 1er janvier est un jeudi → S1 = 1er-4 janvier, S2 commence le lundi 5, S53 = 28-31 décembre."""
    h = pd.DatetimeIndex(["2026-01-01", "2026-01-04", "2026-01-05", "2026-12-27", "2026-12-28", "2026-12-31"])
    assert list(numero_semaine(h.day_of_week, h.day_of_year)) == [0, 0, 1, 51, 52, 52]


def test_54e_semaine_rattachee_a_la_53e():
    """2012 (bissextile, 1er janvier = dimanche) : le 31 décembre tomberait en 54e semaine → S53."""
    h = pd.DatetimeIndex(["2012-12-31"])
    assert list(numero_semaine(h.day_of_week, h.day_of_year)) == [NB_SEMAINES - 1]


# ============================================================
# MASQUE
# ============================================================

def test_logement_re2020_ecrit_comme_scenario_identique_au_masque_historique():
    """Grille du logement + S52 absente = le masque conventionnel de la 0.9.18, heure par heure."""
    attendu = masque_occupation(*_arrays(ANNEE_CONVENTION))
    assert np.array_equal(_masque(scenario_logement_re2020()), attendu)


def test_24h_sans_absence_tout_occupe_et_toutes_semaines_absentes_rien_d_occupe():
    pleine = scenario(PLEINE, ())
    assert _masque(pleine).all()
    assert not _masque(scenario(PLEINE, TOUTES)).any()


def test_semaine_absente_vide_toutes_ses_heures_et_rien_d_autre():
    sc = scenario(BUREAUX_9_18, SEMAINES_AOUT)
    avec, sans = _masque(sc), _masque(scenario(BUREAUX_9_18, ()))
    sem = numero_semaine(ANNEE_CONVENTION.day_of_week, ANNEE_CONVENTION.day_of_year)
    en_absence = np.isin(sem, SEMAINES_AOUT)
    assert not avec[en_absence].any() and sans[en_absence].any()
    assert np.array_equal(avec[~en_absence], sans[~en_absence])


def test_bureaux_9h_18h():
    sc = scenario(BUREAUX_9_18, ())
    m = _masque(sc).reshape(365, 24)
    assert m[0].sum() == 9 and m[0, 9] and not m[0, 8] and not m[0, 18]       # lundi 1er janvier
    assert m[5].sum() == 0 and m[6].sum() == 0                                  # samedi, dimanche


def test_heures_retenues_sur_une_serie_reelle_partielle():
    """Relevé de mai 2026 (1er mai = vendredi) : le masque suit les dates réelles."""
    h = pd.date_range("2026-05-01", periods=24 * 14, freq="h")
    sc = scenario(BUREAUX_9_18, ())
    m = _masque(sc, h).reshape(14, 24)
    assert [int(x.sum()) for x in m] == [9, 0, 0, 9, 9, 9, 9, 9, 0, 0, 9, 9, 9, 9]


# ============================================================
# RÉSUMÉS ET PÉRIODES
# ============================================================

def test_resumes():
    sc = scenario(BUREAUX_9_18, SEMAINES_AOUT)
    assert heures_par_semaine(sc) == 45
    # 52 semaines pleines + le 31 décembre (un lundi) ; 5 semaines retirées
    assert heures_annee_type(sc) == 45 * (52 - 5) + 9
    assert description(sc) == "45 h par semaine · 5 semaines absentes (S31-S35)"
    assert description(scenario(PLEINE, ())).endswith("aucune semaine d'absence")


def test_periodes_de_semaines():
    assert plages_de_semaines([30, 31, 32, 40, 51, 52]) == [(30, 32), (40, 40), (51, 52)]
    assert libelle_semaines([30, 31, 32, 40]) == "S31-S33, S41"
    assert libelle_semaines([]) == "aucune"
    assert semaines_depuis_plages([(31, 33), (41, 41), (None, 5)]) == [30, 31, 32, 40]
    assert semaines_depuis_plages([(35, 31)]) == [30, 31, 32, 33, 34]           # bornes inversées
    assert semaines_depuis_plages([(50, 99)]) == [49, 50, 51, 52]               # plafonné à S53
    assert set(SEMAINES_NOEL) == {51, 52}


def test_scenario_refuse_une_grille_ou_une_semaine_invalide():
    with pytest.raises(ValueError):
        scenario(np.ones((7, 23)))
    with pytest.raises(ValueError):
        scenario(np.ones((7, 24)), (NB_SEMAINES,))


# ============================================================
# DH ET RÉGLAGE
# ============================================================

def test_dh_logement_en_scenario_personnalise_egal_au_dh_de_reference():
    """Le logement RE2020 passé par l'éditeur redonne le DH de référence (H1a Th-D : 886,850 °C.h)."""
    assert round(_dh(occupation_perso=scenario_logement_re2020()), 3) == round(_dh(), 3) == 886.850


def test_dh_24h_en_scenario_personnalise_egal_au_dh_sans_occupation():
    pleine = scenario(PLEINE, ())
    assert _dh(occupation_perso=pleine) == pytest.approx(_dh(occupation=False))


def test_dh_nul_si_toutes_les_semaines_sont_absentes():
    assert _dh(occupation_perso=scenario(PLEINE, TOUTES)) == 0.0


def test_occupation_perso_ignoree_si_occupation_desactivee():
    sc = scenario(PLEINE, TOUTES)
    assert _dh(occupation=False, occupation_perso=sc) == pytest.approx(_dh(occupation=False))


def test_absence_hors_periode_adaptative_sans_effet():
    """H1a : la période adaptative va des jours 145 à 292 (S21-S42) ; une absence en janvier ne change pas le DH."""
    logement = scenario_logement_re2020()
    hiver = scenario(logement["grille"], logement["semaines"] + (0, 1, 2, 3))
    assert _dh(occupation_perso=hiver) == pytest.approx(_dh(occupation_perso=logement))


def test_occupation_du_reglage_et_libelles():
    h = pd.date_range("2018-07-02", periods=24, freq="h")                       # un lundi
    assert occupation_du_reglage(h, dict(REGLAGE_RE2020, occupation=False)) is None
    assert occupation_du_reglage(h, REGLAGE_RE2020).sum() == 16                  # logement : absents 9h-17h
    bureaux = scenario(BUREAUX_9_18, ())
    assert occupation_du_reglage(h, dict(REGLAGE_RE2020, occupation_perso=bureaux)).sum() == 9
    assert libelle_occupation(REGLAGE_RE2020) == "occupation logement RE2020"
    assert libelle_occupation(dict(REGLAGE_RE2020, occupation=False)) == "24h/24, sans occupation"
    assert libelle_occupation(dict(REGLAGE_RE2020, occupation_perso=bureaux)).startswith(
        "occupation modifiée, hors RE2020 : 45 h")
    re2020 = scenario_predefini("Bureaux RE2020")
    assert libelle_occupation(dict(REGLAGE_RE2020, occupation_perso=re2020)) == "occupation bureaux RE2020"


def test_dates_et_mois_du_ruban_des_semaines():
    """Ruban des semaines (0.9.20) : dates de l'année conventionnelle (1er janvier = lundi), mois au-dessus."""
    dates = dates_semaines_annee_type()
    assert len(dates) == NB_SEMAINES
    assert dates[0] == "1 janv. – 7 janv." and dates[30] == "30 juil. – 5 août" and dates[-1] == "31 déc."
    mois = mois_des_semaines()
    assert mois[0] == ("janv.", 0, 4) and mois[7] == ("août", 30, 35) and mois[-1] == ("déc.", 48, NB_SEMAINES)
    assert all(m[2] == n[1] for m, n in zip(mois, mois[1:]))                 # mois contigus


def test_mois_du_ruban_comme_les_scenarios_th_bce():
    """
    0.9.27 : les mois du ruban suivent la répartition 4-4-5 des scénarios Th-BCE
    (explorateur_Bbio_DH/donnees/scenarios/logement_collectif_semaine.csv : colonnes = mois, lignes = semaine du mois).
    La semaine inoccupée du logement (4e de décembre) est la dernière semaine pleine de décembre, et chaque préréglage
    tombe dans ses mois : août = S31-S35, juillet-août = S27-S35.
    """
    mois = {nom: set(range(debut, fin)) for nom, debut, fin in mois_des_semaines()}
    assert [len(mois[m]) for m in MOIS_COURTS] == [4, 4, 5, 4, 5, 4, 4, 5, 4, 4, 5, 5]    # déc. : 4 + S53
    assert sorted(mois["déc."])[3] == SEMAINE_INOCCUPEE_LOGEMENT == 51
    assert set(SEMAINES_AOUT) == mois["août"]
    assert set(SEMAINES_ETE_SCOLAIRE) == mois["juil."] | mois["août"]
    # chaque semaine est dans le mois où tombent au moins 4 de ses 7 jours (année 2018, 1er janvier = lundi)
    import datetime as dt
    for nom, semaines in mois.items():
        for s in semaines - {NB_SEMAINES - 1}:
            jours = [dt.date(2018, 1, 1) + dt.timedelta(days=7 * s + k) for k in range(7)]
            assert sum(MOIS_COURTS[j.month - 1] == nom for j in jours) >= 4, (nom, s + 1)


# ============================================================
# SCÉNARIOS RE2020 (0.9.27)
# ============================================================
CLASSEUR_SCENARIOS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                                  "explorateur_Bbio_DH", "_sources", "2026-04-29_scenarios_conventionnels (2).xlsx")
FEUILLES_RE2020 = {"Logement RE2020": "LC", "Bureaux RE2020": "BUR", "Enseignement primaire RE2020": "ENS_PRI",
                   "Enseignement secondaire RE2020": "ENS_SEC"}


def test_scenarios_re2020_heures_et_semaines():
    bur, pri, sec = (scenario_predefini(n) for n in ("Bureaux RE2020", "Enseignement primaire RE2020",
                                                     "Enseignement secondaire RE2020"))
    assert (heures_par_semaine(bur), heures_par_semaine(pri), heures_par_semaine(sec)) == (50, 45, 54)
    assert bur["semaines"] == () and libelle_semaines(pri["semaines"]) == "S1, S5-S6, S15-S16, S43-S44, S51-S52"
    assert libelle_semaines(sec["semaines"]) == "S1, S5-S6, S15-S16, S43-S44, S52"
    assert not set(pri["semaines"]) & set(SEMAINES_ETE_SCOLAIRE)                 # écoles RE2020 occupées l'été
    m = _masque(bur).reshape(365, 24)
    assert m[0].sum() == 10 and m[0, 8] and m[0, 17] and not m[0, 7] and not m[0, 18]   # lundi 8h-18h


@pytest.mark.skipif(not os.path.exists(CLASSEUR_SCENARIOS), reason="classeur des scénarios RE2020 absent")
def test_scenarios_re2020_identiques_au_classeur():
    """Bloc « Occupation » de chaque feuille : tableau horaire 7 × 24 (case k = [k-1 h ; k h[) et tableau des
    vacances (semaine du mois × mois, répartition 4-4-5)."""
    from openpyxl import load_workbook
    classeur = load_workbook(CLASSEUR_SCENARIOS, read_only=True, data_only=True)
    debuts = np.concatenate(([0], np.cumsum((4, 4, 5, 4, 5, 4, 4, 5, 4, 4, 5, 4))))
    for nom, feuille in FEUILLES_RE2020.items():
        lignes = [list(r) for r in classeur[feuille].iter_rows(values_only=True)]
        i = next(k for k, r in enumerate(lignes) if any(isinstance(v, str) and v.strip() == "Occupation" for v in r))
        grille = np.array([[lignes[i + 2 + j][2 + h] == 1 for h in range(24)] for j in range(7)])
        absentes = tuple(int(debuts[m] + s) for m in range(12) for s in range(debuts[m + 1] - debuts[m])
                         if lignes[i + 12 + s][2 + m] == 0)
        usage = "habitation" if feuille == "LC" else "autre"                   # (2544) logement, (2545) autres
        assert scenario_predefini(nom) == scenario(grille, absentes, usage), nom


def test_nom_du_scenario_et_libelles():
    assert nom_scenario(None) == "Logement RE2020" and libelle_court(None) == "logement RE2020"
    for nom in SCENARIOS_RE2020:
        assert nom_scenario(scenario_predefini(nom)) == nom
    modifie = scenario(scenario_logement_re2020()["grille"], (51,) + SEMAINES_AOUT)
    assert nom_scenario(modifie) is None and libelle_court(modifie) == "modifiée (hors RE2020)"
    assert libelle(modifie) == "modifiée, hors RE2020 : 132 h par semaine · 6 semaines absentes (S31-S35, S52)"
    assert nom_scenario(scenario_predefini("24h/24 toute l'année")) is None


def test_usage_seuil_de_nuit_des_scenarios():
    """0.9.27 : bureaux et enseignement → seuil adaptatif aussi la nuit (2545) ; logement, 24h/24 → 26 °C la nuit."""
    assert [scenario_predefini(n)["usage"] for n in SCENARIOS_RE2020] == ["habitation", "autre", "autre", "autre"]
    assert scenario_predefini("24h/24 toute l'année")["usage"] == "habitation"
    with pytest.raises(ValueError):
        scenario(PLEINE, (), "bureau")
    # usage changé sur un scénario RE2020 → hors RE2020, écrit dans le libellé
    bur = scenario_predefini("Bureaux RE2020")
    assert nom_scenario(scenario(bur["grille"], bur["semaines"], "habitation")) is None
    assert libelle(scenario(PLEINE, (), "autre")).endswith("seuil adaptatif jour et nuit")


def test_usage_autre_seuil_adaptatif_la_nuit_dans_le_calcul():
    """H1a Th-D, 24h/24 : la nuit, le seuil reste 26 °C pour un logement et suit le seuil adaptatif (jusqu'à 28 °C)
    pour les autres usages ; le DH baisse. Bureaux RE2020 (jamais occupés la nuit) : DH inchangé."""
    serie = _serie_h1a()
    habitation = analyser(serie, dict(REGLAGE_RE2020, occupation_perso=scenario(PLEINE, (), "habitation")), HYP)
    autre = analyser(serie, dict(REGLAGE_RE2020, occupation_perso=scenario(PLEINE, (), "autre")), HYP)
    nuit = ~habitation.est_jour
    assert habitation.seuil[nuit].max() == 26 and autre.seuil[nuit].max() == 28
    assert np.array_equal(habitation.seuil[~nuit], autre.seuil[~nuit])
    assert autre.dh_h.sum() < habitation.dh_h.sum()
    bur = scenario_predefini("Bureaux RE2020")
    bur_logement = analyser(serie, dict(REGLAGE_RE2020, occupation_perso=scenario(bur["grille"], (), "habitation")), HYP)
    assert analyser(serie, dict(REGLAGE_RE2020, occupation_perso=bur), HYP).dh_h.sum() == pytest.approx(
        bur_logement.dh_h.sum())
    # « DH en occupation » désactivé : 24h/24 au seuil du logement, quel que soit le scénario
    sans = analyser(serie, dict(REGLAGE_RE2020, occupation=False, occupation_perso=bur), HYP)
    assert sans.seuil[nuit].max() == 26
