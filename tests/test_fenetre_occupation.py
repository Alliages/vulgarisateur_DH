"""Test de la fenêtre d'occupation personnalisée (Streamlit AppTest) et de son effet dans l'application."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from streamlit.testing.v1 import AppTest

from calcul.occupation import SEMAINES_AOUT, scenario, scenario_logement_re2020, scenario_predefini
from config.reglages import ONGLET_ANALYSER
from interface.fenetre_occupation import CLE_OCCUPATION_PERSO

# ============================================================
# PARAMÈTRES
# ============================================================
APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
DELAI = 180
PLEINE = scenario_predefini("24h/24 toute l'année")["grille"]


@pytest.fixture(autouse=True)
def _sans_memoire(monkeypatch):
    monkeypatch.setenv("METEO_SANS_MEMOIRE", "1")


def _contenu_fenetre():
    """Script d'essai : le contenu de la fenêtre, sans le décorateur st.dialog."""
    from interface import fenetre_occupation
    fenetre_occupation._contenu()


def _metriques(at):
    return {m.label: m.value for m in at.metric}


def _bouton(at, libelle):
    return next(b for b in at.button if b.label == libelle)


def test_fenetre_depart_logement_puis_ajout_d_aout_puis_application():
    at = AppTest.from_function(_contenu_fenetre, default_timeout=DELAI).run()
    assert not at.exception, [e.value for e in at.exception]
    m = _metriques(at)
    assert m["Heures de présence par semaine"] == "132 h" and m["Semaines absentes"] == "1"   # logement + S52

    _bouton(at, "+ Août (S31-S35)").click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert _metriques(at)["Semaines absentes"] == "6"

    _bouton(at, "Appliquer").click().run()
    appliquee = at.session_state[CLE_OCCUPATION_PERSO]
    assert appliquee == scenario(scenario_logement_re2020()["grille"], (51,) + SEMAINES_AOUT)


def test_fenetre_charge_un_scenario_predefini_et_copie_le_lundi():
    at = AppTest.from_function(_contenu_fenetre, default_timeout=DELAI).run()
    at.selectbox[0].select("Enseignement primaire RE2020")
    _bouton(at, "Charger").click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert _metriques(at)["Heures de présence par semaine"] == "45 h"
    assert _metriques(at)["Semaines absentes"] == "9"                          # semaines et heures chargées ensemble
    assert "Enseignement primaire RE2020" in at.success[0].value and not at.warning
    _bouton(at, "Copier le lundi sur lundi-vendredi").click().run()
    assert _metriques(at)["Heures de présence par semaine"] == "45 h"
    _bouton(at, "Aucune").click().run()
    assert _metriques(at)["Semaines absentes"] == "0"


def test_retour_au_logement_efface_le_scenario():
    at = AppTest.from_function(_contenu_fenetre, default_timeout=DELAI)
    at.session_state[CLE_OCCUPATION_PERSO] = scenario(PLEINE, ())
    at.run()
    assert _metriques(at)["Heures de présence par semaine"] == "168 h"        # la fenêtre repart du scénario appliqué
    _bouton(at, "Revenir au logement RE2020").click().run()
    assert at.session_state[CLE_OCCUPATION_PERSO] is None


def test_application_avec_scenario_24h_donne_le_dh_sans_occupation():
    """H1a Th-D : le logement RE2020 affiche 887 °C.h ; un scénario 24h/24 change la carte DH ; toutes semaines absentes → 0."""
    def dh_affiche(scenario_perso):
        at = AppTest.from_file(APP, default_timeout=DELAI)
        at.session_state["onglet"] = ONGLET_ANALYSER
        at.session_state[CLE_OCCUPATION_PERSO] = scenario_perso
        at.run()
        assert not at.exception, [e.value for e in at.exception]
        html = " ".join(m.value for m in at.markdown)
        assert "occupation modifiée, hors RE2020" in html or scenario_perso is None
        return html

    assert ">887<" in dh_affiche(None)
    assert ">887<" not in dh_affiche(scenario(PLEINE, ()))
    assert ">0<" in dh_affiche(scenario(PLEINE, tuple(range(53))))


def test_fenetre_ecrit_hors_re2020_des_la_premiere_modification():
    """0.9.27 : bandeau vert « scénario RE2020 », orange dès qu'on modifie ; « Appliquer » d'un logement RE2020
    inchangé garde le réglage par défaut (None)."""
    at = AppTest.from_function(_contenu_fenetre, default_timeout=DELAI).run()
    assert "Logement RE2020" in at.success[0].value and not at.warning
    _bouton(at, "+ Août (S31-S35)").click().run()
    assert not at.success and "plus un scénario RE2020" in at.warning[0].value
    _bouton(at, "Charger").click().run()                                         # logement RE2020 rechargé
    assert at.success and not at.warning
    _bouton(at, "Appliquer").click().run()
    assert at.session_state[CLE_OCCUPATION_PERSO] is None


def test_fenetre_seuil_de_nuit_suit_le_scenario_et_se_modifie():
    """0.9.27 : « Bureaux RE2020 » charge le seuil des autres usages ; le changer rend le scénario hors RE2020."""
    at = AppTest.from_function(_contenu_fenetre, default_timeout=DELAI).run()
    assert at.radio[0].value == "habitation"
    at.selectbox[0].select("Bureaux RE2020")
    _bouton(at, "Charger").click().run()
    assert at.radio[0].value == "autre" and at.success
    at.radio[0].set_value("habitation").run()
    assert not at.exception, [e.value for e in at.exception]
    assert not at.success and at.warning
    _bouton(at, "Appliquer").click().run()
    assert at.session_state[CLE_OCCUPATION_PERSO]["usage"] == "habitation"
