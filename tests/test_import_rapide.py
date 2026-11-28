"""
Tests de l'ouverture directe (0.9.25) : rôle deviné de chaque fichier déposé, répartition d'un dépôt de 1 ou
2 fichiers, fichier de seuil séparé (recette moteur Th-BCE), et parcours complet dans l'appli (AppTest).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from calcul import import_rapide as ir
from calcul.analyse import analyser
from calcul.brasseurs import MODE_LIMITE, appliquer_brasseurs, texte_brasseurs
from calcul.hypotheses import charger_hypotheses, regle_heure_hiver, valeur
from calcul.interieur import rattacher_exterieur, rattacher_seuil
from calcul.serie import charger_catalogue, charger_serie, lire_fichier_importe
from config.reglages import ONGLET_ANALYSER, ONGLET_COMPARER, REGLAGE_RE2020
from interface import choix_fichier as cf
from interface import depot_rapide

# ============================================================
# DONNÉES : sortie horaire d'un moteur Th-BCE (logement H3 · TRACC +2,7 °C vague de chaleur, brasseurs)
# ============================================================
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(RACINE, "app.py")
RESULTAT = os.path.join(RACINE, "tests", "donnees", "resultat_th_bce_H3_tracc_vdc.csv")
COLONNES = ["text", "occ", "tair", "top", "trad", "hr", "trm", "dh", "limite", "limite_corrigee"]
EXTERIEUR = "H3_tracc_plus2_7_vdc"
DH_MOTEUR = 1438.031                # DH du moteur sur sa limite corrigée (comme tests/test_brasseurs_interieur.py)
DELAI = 180
HYP = charger_hypotheses()
REF = pd.read_csv(RESULTAT, sep=";", decimal=",", encoding="utf-8-sig", header=0, names=COLONNES)


def _csv(entete: str, *colonnes) -> bytes:
    lignes = (f"{i};" + ";".join(repr(float(c[i])).replace(".", ",") for c in colonnes) for i in range(len(REF)))
    return (entete + "\n" + "\n".join(lignes)).encode()


TOP = _csv("heure;Top", REF["top"])
SEUIL = _csv("heure;Tlim_corr", REF["limite_corrigee"])
RELEVE = b"date;heure;T\n2026-07-01;00:00;20,1\n2026-07-01;01:00;19,8\n2026-07-01;02:00;19,5\n"


def _exterieur():
    ligne = charger_catalogue().set_index("id").loc[EXTERIEUR].to_dict(); ligne["id"] = EXTERIEUR
    return charger_serie(ligne, int(valeur(HYP, "decalage_heure_ete")), regle_heure_hiver(HYP))


# ============================================================
# RÔLE DE CHAQUE FICHIER
# ============================================================

@pytest.mark.parametrize("nom, colonnes, attendu", [
    ("logement.csv", ["top"], ir.ROLE_INTERIEUR),
    ("logement.csv", ["tair", "trad"], ir.ROLE_INTERIEUR),
    ("logement.csv", ["top", "tlim_corr"], ir.ROLE_INTERIEUR),        # colonne « corr » : limite DANS le fichier
    ("moteur.csv", ["température finale operative du groupe"], ir.ROLE_INTERIEUR),
    ("x.csv", ["tlim_corr"], ir.ROLE_SEUIL),
    ("x.csv", ["tlim"], ir.ROLE_SEUIL),
    ("x.csv", ["limite de confort"], ir.ROLE_SEUIL),
    ("seuil_H3.csv", ["t"], ir.ROLE_SEUIL),                           # colonne muette : le nom du fichier décide
    ("Tlim.csv", ["t"], ir.ROLE_SEUIL),
    ("T_Limoges.csv", ["t"], ir.ROLE_METEO),                           # « lim » pas en mot entier
    ("climat.csv", ["t"], ir.ROLE_METEO),
    ("releve_corrige.csv", ["t"], ir.ROLE_METEO),                      # « corr » ne compte pas dans le nom
    ("x.csv", ["text"], ir.ROLE_METEO),
    ("x.csv", ["t_ext"], ir.ROLE_METEO),
    ("x.csv", ["o_temp_op"], ir.ROLE_INTERIEUR),                      # le mot « op » (sortie de moteur)
    ("x.csv", ["theta_op_conf_ch_corr"], ir.ROLE_SEUIL),               # « corr » l'emporte
    ("nice_re2020_Tint.csv", ["t"], ir.ROLE_INTERIEUR),                # colonne muette : « Tint » dans le nom
    ("logement_H3.csv", ["t"], ir.ROLE_INTERIEUR),
])
def test_role_devine(nom, colonnes, attendu):
    assert ir.role(nom, colonnes) == attendu


def test_reglages_supposes():
    top, releve = ir.reconnaitre("logement.csv", TOP), ir.reconnaitre("releve.csv", RELEVE)
    assert top.annee_type and ir.base_horaire(top) == "UTC"                 # année type : UTC (fichiers RE2020, moteur)
    assert not releve.annee_type and ir.base_horaire(releve) == "légale"
    assert ir.options(top) == {"nature": "intérieur", "base": "UTC", "type_temperature": "opérative"}
    assert ir.options(releve) == {"nature": "météo", "base": "légale"}
    assert ir.options(releve, "intérieur")["nature"] == "intérieur"       # forcé quand un seuil accompagne le fichier
    assert ir.type_temperature(ir.reconnaitre("a.csv", b"heure;Tair;Trad\n0;20;21\n")) == "air"
    assert ir.a_colonne_limite(ir.reconnaitre("a.csv", b"heure;Top;Tlim_corr\n0;20;27\n"))


def test_fichier_illisible_nomme():
    with pytest.raises(ValueError, match="« vide.csv » : Le fichier est vide"):
        ir.reconnaitre("vide.csv", b"  ")


# ============================================================
# RÉPARTITION D'UN DÉPÔT
# ============================================================

def _f(nom, role):
    return ir.Fichier(nom, b"", [], False, role)


def test_repartition():
    t, s, m = _f("t.csv", ir.ROLE_INTERIEUR), _f("s.csv", ir.ROLE_SEUIL), _f("m.csv", ir.ROLE_METEO)
    assert ir.repartir([t])["action"] == ir.ACTION_OUVRIR
    for depot in ([t, s], [s, t]):                                         # l'ordre de dépôt ne compte pas
        plan = ir.repartir(depot)
        assert plan["action"] == ir.ACTION_SEUIL and plan["fichiers"] == [t, s]
    assert ir.repartir([m, _f("m2.csv", ir.ROLE_METEO)])["action"] == ir.ACTION_COMPARER
    assert ir.repartir([t, _f("t2.csv", ir.ROLE_INTERIEUR)])["action"] == ir.ACTION_COMPARER
    assert ir.repartir([t, m])["action"] == ir.ACTION_QUESTION             # intérieur + météo : seuil ou comparaison ?
    assert ir.repartir([s, _f("s2.csv", ir.ROLE_SEUIL)])["action"] == ir.ACTION_QUESTION
    with pytest.raises(ValueError, match="ressemble à un fichier de seuil"):
        ir.repartir([s])
    with pytest.raises(ValueError, match="2 au plus"):
        ir.repartir([t, s, m])


# ============================================================
# FICHIER DE SEUIL SÉPARÉ
# ============================================================

def _serie_avec_seuil(seuil: bytes, nom="seuil.csv"):
    s = lire_fichier_importe(TOP, "logement.csv", "UTC", int(valeur(HYP, "decalage_heure_ete")), 3,
                             regle_heure_hiver(HYP), nature="intérieur")
    rattacher_exterieur(s, _exterieur())
    rattacher_seuil(s, ir.lire_seuil(seuil, nom, "UTC"), nom)
    appliquer_brasseurs(s, {"mode": MODE_LIMITE, "source": nom})
    return s


def test_seuil_separe_redonne_le_moteur():
    """Température et limite corrigée en deux fichiers : même DH que la colonne « corr » et que le moteur."""
    a = analyser(_serie_avec_seuil(SEUIL), REGLAGE_RE2020, HYP)
    assert round(float(a.dh_h.sum()), 3) == DH_MOTEUR
    assert a.serie.brasseurs["texte"] == "limite de confort lue dans « seuil.csv »"


def test_seuil_plusieurs_colonnes():
    """Fichier de seuil avec limite brute et corrigée : la colonne « corr » est lue, l'autre signalée."""
    contenu = _csv("heure;limite;limite corrigée", REF["limite"], REF["limite_corrigee"])
    serie = ir.lire_seuil(contenu, "moteur_limites.csv", "UTC")
    assert np.allclose(serie.t, REF["limite_corrigee"])
    assert any("colonne « limite corrigée » lue" in a for a in serie.avertissements)


def test_seuil_trop_court():
    court = b"date;heure;Tlim\n2018-07-01;00:00;26\n2018-07-01;01:00;26\n"
    with pytest.raises(ValueError, match="ne couvre pas 8758 heure"):
        _serie_avec_seuil(court, "court.csv")


def _une_colonne(entete: str, valeurs) -> bytes:
    fin = "\r\n"                                          # fins de ligne Windows, comme les fichiers du moteur
    return ((entete + fin) if entete else "").encode() + fin.join(repr(float(v)) for v in valeurs).encode()


def test_fichiers_a_une_colonne():
    """Sortie de moteur sans colonne d'heure (en-tête + 8 760 valeurs, ou valeurs seules) : année type, même DH."""
    top = ir.reconnaitre("nice_Tint.csv", _une_colonne("O_Temp_op", REF["top"]))
    seuil = ir.reconnaitre("nice_seuil.csv", _une_colonne("Theta_op_conf_ch_corr", REF["limite_corrigee"]))
    assert (top.role, seuil.role) == (ir.ROLE_INTERIEUR, ir.ROLE_SEUIL) and top.annee_type and seuil.annee_type
    assert ir.repartir([seuil, top])["action"] == ir.ACTION_SEUIL and ir.base_horaire(top) == "UTC"
    s = lire_fichier_importe(top.contenu, top.nom, "UTC", 2, 3, regle_heure_hiver(HYP), nature="intérieur")
    assert np.allclose(s.t, REF["top"]) and any("Une seule colonne" in a for a in s.avertissements)
    rattacher_exterieur(s, _exterieur())
    rattacher_seuil(s, ir.lire_seuil(_une_colonne("", REF["limite_corrigee"]), "seuil.csv", "UTC"))  # sans en-tête
    appliquer_brasseurs(s, {"mode": MODE_LIMITE})
    assert round(float(analyser(s, REGLAGE_RE2020, HYP).dh_h.sum()), 3) == DH_MOTEUR


def test_une_colonne_trop_courte():
    with pytest.raises(ValueError, match="8 760 ou 8 784 valeurs attendues .* 3 trouvées"):
        ir.reconnaitre("court.csv", _une_colonne("T", [20, 21, 22]))


def test_texte_limite_sans_source():
    assert texte_brasseurs({"mode": MODE_LIMITE}) == "brasseurs d'air · limite corrigée lue dans le fichier"


# ============================================================
# PARCOURS DANS L'APPLI
# ============================================================

@pytest.fixture
def appli(monkeypatch):
    monkeypatch.setenv("METEO_SANS_MEMOIRE", "1")
    at = AppTest.from_file(APP, default_timeout=DELAI)
    at.session_state[cf.CLE_COURANT] = EXTERIEUR          # extérieur supposé = fichier en cours
    at.session_state["onglet"] = ONGLET_ANALYSER
    at.run()
    return at


def _deposer(at, *fichiers):
    at.file_uploader[0].set_value([(nom, contenu, "text/csv") for nom, contenu in fichiers]).run()
    assert not at.exception, [e.value for e in at.exception]


def test_appli_temperature_et_seuil(appli):
    _deposer(appli, ("seuil.csv", SEUIL), ("logement.csv", TOP))
    assert appli.session_state[cf.CLE_COURANT] == "importe:Intérieur · logement.csv"
    html = " ".join(m.value for m in appli.markdown)
    assert "Réglages supposés" in html and "seuil « seuil.csv »" in html and "heure UTC" in html
    assert "1 438" in html.replace(" ", " ").replace("\xa0", " ")           # DH du moteur, carte principale
    assert len(appli.file_uploader) == 1 and not appli.file_uploader[0].value   # zone vidée après le dépôt
    assert appli.session_state[depot_rapide.CLE_POPOVER] is False             # popover de l'en-tête refermé


def test_appli_deux_fichiers_compares(appli):
    _deposer(appli, ("a.csv", RELEVE), ("b.csv", RELEVE))
    assert appli.session_state["onglet"] == ONGLET_COMPARER
    assert appli.session_state[cf.CLE_COURANT] == "importe:Importé · a.csv"
    assert appli.session_state[cf.CLE_SECOND] == "importe:Importé · b.csv"


def test_appli_question_puis_reponse(appli):
    _deposer(appli, ("logement.csv", TOP), ("meteo.csv", _csv("heure;T", REF["text"])))
    assert depot_rapide.CLE_ATTENTE in appli.session_state
    appli.button(key="depot_reponse_0").click().run()                        # « meteo.csv » est le seuil de « logement.csv »
    assert not appli.exception and depot_rapide.CLE_ATTENTE not in appli.session_state
    assert appli.session_state[cf.CLE_COURANT] == "importe:Intérieur · logement.csv"


def test_appli_erreur_affichee(appli):
    _deposer(appli, ("seuil.csv", SEUIL))
    assert any("ressemble à un fichier de seuil" in e.value for e in appli.error)


def test_appli_modifier_les_reglages(appli):
    """« Modifier » relit le fichier déposé : base horaire UTC, puis nature intérieur (nouvelle clé suivie)."""
    _deposer(appli, ("releve.csv", RELEVE))
    cle = appli.session_state[cf.CLE_COURANT]
    assert cle == "importe:Importé · releve.csv"
    appli.radio(key=f"rapide_{cle}_base").set_value("UTC")
    appli.button(key=f"rapide_{cle}_ok").click().run()
    assert not appli.exception
    assert appli.session_state[depot_rapide.CLE_RAPIDES][cle]["options"]["base"] == "UTC"
    assert "heure UTC" in " ".join(m.value for m in appli.markdown)
    appli.button_group(key=f"rapide_{cle}_nature").set_value("Intérieur (température d'un logement)").run()
    appli.button(key=f"rapide_{cle}_ok").click().run()
    assert not appli.exception
    assert appli.session_state[cf.CLE_COURANT] == "importe:Intérieur · releve.csv"
    assert list(appli.session_state[depot_rapide.CLE_RAPIDES]) == ["importe:Intérieur · releve.csv"]
