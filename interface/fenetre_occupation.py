"""
============================================================
 FENÊTRE « OCCUPATION PERSONNALISÉE » (0.9.20)
============================================================
 Ouverte depuis le menu des réglages. On y saisit :
   1. la semaine type : grille 7 jours × 24 heures, cases vertes =
      présent, grises = absent (clic ou glisser pour peindre) ;
   2. les semaines d'absence de l'année : ruban des 53 semaines sous
      les mois, mêmes couleurs et mêmes gestes.
 « Appliquer » enregistre le scénario dans la session
 (CLE_OCCUPATION_PERSO) ; le menu le recopie dans le réglage et
 tous les calculs (DH, graphiques, export) l'utilisent.
 Le calcul du masque est dans calcul/occupation.py (sans Streamlit),
 la grille cliquable dans interface/grille_cliquable.py.

 Le scénario en cours de saisie est gardé dans CLE_BROUILLON. Les
 grilles le modifient à chaque geste (rappels), les boutons
 (préréglage, copie du lundi…) aussi ; il est renvoyé aux grilles
 à chaque passage.
============================================================
"""

import streamlit as st

from calcul.occupation import (HEURES_PAR_JOUR, JOURS_SEMAINE, NB_SEMAINES, SCENARIOS_PREDEFINIS,
                               LIBELLES_USAGE, SEMAINES_PREDEFINIES, dates_semaines_annee_type, heures_annee_type,
                               heures_par_semaine, libelle, libelle_semaines, mois_des_semaines, nom_scenario,
                               scenario, scenario_logement_re2020, scenario_predefini, usage_du_scenario)
from interface.grille_cliquable import grille_cliquable, valeurs_envoyees

# ============================================================
# PARAMÈTRES
# ============================================================
CLE_OCCUPATION_PERSO = "occupation_perso"        # scénario appliqué (dict) ou None = logement conventionnel
CLE_BROUILLON = "occ_brouillon"                  # scénario en cours de saisie dans la fenêtre
CLE_GRILLE_HEURES = "occ_grille_heures"          # composant « semaine type »
CLE_GRILLE_SEMAINES = "occ_grille_semaines"      # composant « semaines de l'année »
CLE_GRILLE_CHOISIE = "occ_scenario_choisi"       # liste des scénarios prédéfinis
CLE_USAGE = "occ_usage"                          # choix du seuil de nuit (habitation / autres usages)
JOURS_COMPLETS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
JOURS_SEMAINE_TRAVAILLES = 5                     # « copier le lundi sur lundi-vendredi »
PAS_NUMEROS_SEMAINES = 5                         # numéros écrits sous les mois : S1, S5, S10…


# ============================================================
# ÉTAT : brouillon du scénario
# ============================================================

def _initialiser():
    """Au premier passage de la session : on part du scénario appliqué, sinon du logement conventionnel."""
    if CLE_BROUILLON not in st.session_state:
        st.session_state[CLE_BROUILLON] = st.session_state.get(CLE_OCCUPATION_PERSO) or scenario_logement_re2020()


def _brouillon(grille=None, semaines=None, usage=None):
    """Remplace la grille, les semaines et/ou l'usage du brouillon (le reste est gardé)."""
    sc = st.session_state[CLE_BROUILLON]
    st.session_state[CLE_BROUILLON] = scenario(sc["grille"] if grille is None else grille,
                                               sc["semaines"] if semaines is None else semaines,
                                               usage_du_scenario(sc) if usage is None else usage)


# ============================================================
# RAPPELS (grilles cliquables et boutons)
# ============================================================

def _heures_modifiees():
    grille = valeurs_envoyees(CLE_GRILLE_HEURES)
    if grille is not None:
        _brouillon(grille=grille)


def _semaines_modifiees():
    ruban = valeurs_envoyees(CLE_GRILLE_SEMAINES)
    if ruban is not None:
        _brouillon(semaines=[s for s, present in enumerate(ruban[0]) if not present])


def _usage_modifie():
    _brouillon(usage=st.session_state[CLE_USAGE])


def _charger_scenario():
    """Charge le scénario prédéfini choisi : heures de présence ET semaines d'absence (0.9.27)."""
    st.session_state[CLE_BROUILLON] = scenario_predefini(st.session_state[CLE_GRILLE_CHOISIE])


def _copier_lundi():
    """Le lundi est recopié sur mardi, mercredi, jeudi et vendredi."""
    grille = [list(ligne) for ligne in st.session_state[CLE_BROUILLON]["grille"]]
    for jour in range(1, JOURS_SEMAINE_TRAVAILLES):
        grille[jour] = list(grille[0])
    _brouillon(grille=grille)


def _ajouter_semaines(semaines):
    """Ajoute les semaines d'un préréglage (août, Noël…) aux semaines d'absence."""
    _brouillon(semaines=set(st.session_state[CLE_BROUILLON]["semaines"]) | set(semaines))


def _vider_semaines():
    _brouillon(semaines=())


def _appliquer():
    """Enregistre le brouillon ; le logement RE2020 inchangé redevient le réglage par défaut (None)."""
    sc = st.session_state[CLE_BROUILLON]
    st.session_state[CLE_OCCUPATION_PERSO] = None if nom_scenario(sc) == "Logement RE2020" else sc


def revenir_logement():
    """Retour au logement conventionnel : le scénario personnalisé est oublié, la fenêtre repart de zéro."""
    st.session_state[CLE_OCCUPATION_PERSO] = None
    st.session_state.pop(CLE_BROUILLON, None)


# ============================================================
# LIBELLÉS DES GRILLES
# ============================================================

def _heure(h: int) -> str:
    return f"{h}h-{h + 1}h"


def _grille_heures(sc: dict):
    grille_cliquable(
        sc["grille"], key=CLE_GRILLE_HEURES, on_change=_heures_modifiees,
        titre="Semaine type : heures de présence",
        lignes=JOURS_SEMAINE, colonnes=[str(h) for h in range(HEURES_PAR_JOUR)],
        noms_colonnes=[_heure(h) for h in range(HEURES_PAR_JOUR)],
        titres=[[f"{JOURS_COMPLETS[j].capitalize()} {_heure(h)}" for h in range(HEURES_PAR_JOUR)]
                for j in range(len(JOURS_SEMAINE))],
        totaux=True, legende="Cliquer sur une case pour l'inverser, ou cliquer et glisser pour en peindre "
                             "plusieurs. Un clic sur un jour ou une heure : toute la ligne ou la colonne.",
        aide_ligne="{} : toute la journée (cocher / décocher)",
        aide_colonne="{} : tous les jours (cocher / décocher)")


def _grille_semaines(sc: dict):
    dates = dates_semaines_annee_type()
    numeros = [str(s + 1) if s == 0 or (s + 1) % PAS_NUMEROS_SEMAINES == 0 or s == NB_SEMAINES - 1 else ""
               for s in range(NB_SEMAINES)]
    grille_cliquable(
        [[s not in sc["semaines"] for s in range(NB_SEMAINES)]], key=CLE_GRILLE_SEMAINES,
        on_change=_semaines_modifiees, titre="Semaines de l'année : présence ou absence",
        lignes=["Sem."], colonnes=numeros, groupes=mois_des_semaines(),
        titres=[[f"S{s + 1} · {dates[s]}" for s in range(NB_SEMAINES)]],
        lignes_cliquables=False, colonnes_cliquables=False,
        mot_vrai="semaine de présence", mot_faux="semaine d'absence",
        legende="Cliquer sur une semaine, ou glisser sur plusieurs, pour la griser (absence).",
        legende_vrai="semaine de présence", legende_faux="semaine d'absence")


# ============================================================
# CONTENU DE LA FENÊTRE
# ============================================================

def _contenu():
    _initialiser()
    sc = st.session_state[CLE_BROUILLON]

    # --- Scénario RE2020 ou modifié : écrit dès la première modification (0.9.27) ---
    nom = nom_scenario(sc)
    if nom:
        st.success(f"Scénario **{nom}**, tel que défini par la RE2020.", icon=":material/verified:")
    else:
        st.warning("**Occupation modifiée : ce n'est plus un scénario RE2020.** Les résultats l'indiqueront "
                   "(« occupation modifiée, hors RE2020 »).", icon=":material/edit:")

    # --- 1. Semaine type ---
    st.markdown("**1. Semaine type** · heures de présence, en heure légale")
    with st.container(horizontal=True, vertical_alignment="bottom"):
        st.selectbox("Partir d'un scénario prédéfini", list(SCENARIOS_PREDEFINIS), key=CLE_GRILLE_CHOISIE,
                     width=280, help="Charge les heures de présence ET les semaines d'absence du scénario. "
                                     "Scénarios RE2020 : classeur des scénarios conventionnels (bloc « Occupation »).")
        st.button("Charger", on_click=_charger_scenario)
        st.button("Copier le lundi sur lundi-vendredi", icon=":material/content_copy:", on_click=_copier_lundi)
    _grille_heures(sc)

    # --- 2. Semaines d'absence ---
    st.markdown("**2. Semaines d'absence** · griser les semaines où le bâtiment est vide (toutes leurs heures)")
    with st.container(horizontal=True):
        for nom, semaines in SEMAINES_PREDEFINIES.items():
            st.button(f"+ {nom}", key=f"occ_plus_{nom}", on_click=_ajouter_semaines, args=(semaines,))
        st.button("Aucune", on_click=_vider_semaines)
    _grille_semaines(sc)
    st.caption(f"**Semaines grisées : {libelle_semaines(sc['semaines'])}.** Pendant ces semaines, personne n'est "
               "là, du lundi 0h au dimanche 24h. Survolez une case pour voir ses dates. Les mois sont ceux des "
               "scénarios RE2020 (4 ou 5 semaines chacun) ; S53 n'est que le 31 décembre.")

    # --- 3. Seuil de DH la nuit (usage du bâtiment, 0.9.27) ---
    st.markdown("**3. Seuil de DH la nuit** · fixé par l'usage du bâtiment (RE2020)")
    st.session_state[CLE_USAGE] = usage_du_scenario(sc)         # suit le brouillon (scénario chargé, retour…)
    st.radio("Seuil de DH la nuit", list(LIBELLES_USAGE), format_func=lambda u: LIBELLES_USAGE[u].capitalize(),
             key=CLE_USAGE, on_change=_usage_modifie, label_visibility="collapsed",
             help="Logement : la nuit (22h-6h), le seuil est la consigne de 26 °C. Autres usages : le seuil "
                  "adaptatif du jour (26 à 28 °C) s'applique à toute heure. Seules les heures occupées comptent.")

    # --- Résumé en direct ---
    col1, col2, col3 = st.columns(3)
    col1.metric("Heures de présence par semaine", f"{heures_par_semaine(sc)} h")
    col2.metric("Semaines absentes", len(sc["semaines"]), help=libelle_semaines(sc["semaines"]))
    col3.metric("Heures occupées sur l'année", f"{heures_annee_type(sc):,}".replace(",", " ") + " h",
                help="Année conventionnelle de 365 jours. Seules comptent les heures de la période de confort "
                     "adaptatif (méthode RE2020).")

    # --- Validation ---
    # st.rerun() relance toute la page : la fenêtre se ferme et les résultats prennent le nouveau scénario
    # (un rappel on_click seul ne relançait que la fenêtre : rien ne changeait à l'écran, 0.9.27).
    col_ok, col_retour = st.columns([1, 2])
    if col_ok.button("Appliquer", type="primary"):
        _appliquer()
        st.rerun()
    if col_retour.button("Revenir au logement RE2020", type="tertiary"):
        revenir_logement()
        st.rerun()


@st.dialog("Occupation", width="large")
def fenetre():
    _contenu()


def resume_applique() -> str:
    """Phrase du menu : scénario en cours."""
    sc = st.session_state.get(CLE_OCCUPATION_PERSO)
    return f"Occupation : {libelle(sc)}"
