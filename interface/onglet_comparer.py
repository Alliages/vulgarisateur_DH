"""
② COMPARER — le fichier de l'onglet Analyser (corail) face à un second fichier (bleu canard).

Chaque fichier garde sa couleur partout : cartouche, colonne du tableau, courbes.
"""

import html

import pandas as pd
import streamlit as st

from calcul.analyse import jour_le_plus_chaud, memes_dates, semaine_la_plus_chaude
from calcul.format_fr import jour_mois
from calcul.hypotheses import remplacer_reperes, valeur
from calcul.indicateurs import REGISTRE
from config.charte import COULEUR_FICHIER_1, COULEUR_FICHIER_2, GRIS
from interface import graphiques_comparaison as gc
from interface import graphiques_vagues as gv
from interface.cartes import valeur_texte
from interface.composants import cartouche, cellule_ampleur, legende_ampleur, pastille_ecart
from interface.graphiques_communs import afficher as afficher_graphique

# ============================================================
# PARAMÈTRES
# ============================================================
ANNEE = gc.ANNEE_SUPERPOSITION
ROLE_A, ROLE_B = "Fichier de l'onglet Analyser", "Second fichier"
SEUIL_FRAIS, SEUIL_CHAUD = "seuil_nuit_tropicale", "seuil_heures_chaudes"   # bandes bleu / orangé (20 / 28 °C)
REPERES_DH = ("repere_dh_bas", "repere_dh_haut")                            # repères du cumul des DH (350 / 1 250)


# ============================================================
# TABLEAU DES INDICATEURS
# ============================================================

def _tableau(res_a, res_b, nom_a, nom_b, hyp):
    """Indicateurs côte à côte ; l'écart (pastille) est « second fichier par rapport au premier »."""
    lignes = []
    for (d, ra), (_, rb) in zip(res_a, res_b):
        dec = int(d.get("decimales", 0) or 0)
        unite = html.escape(d["unite"])
        va, vb = ra.valeur, rb.valeur
        ind = REGISTRE[d["id"]]
        arrondi = None if va is None or vb is None else round(round(vb, dec) - round(va, dec), dec)
        ecart = "—" if arrondi is None else pastille_ecart(arrondi, d["unite"], dec)
        jauge = cellule_ampleur(va, vb, arrondi, ind.mode_ampleur, ind.seuil_ampleur, d["unite"])
        lignes.append(
            f"<tr><td>{html.escape(remplacer_reperes(d['libelle'], hyp))}</td>"
            f'<td style="color:{COULEUR_FICHIER_1};text-align:right"><b>{valeur_texte(va, dec)} {unite}</b></td>'
            f'<td style="color:{COULEUR_FICHIER_2};text-align:right"><b>{valeur_texte(vb, dec)} {unite}</b></td>'
            f'<td style="text-align:right">{ecart}</td>'
            f'<td style="text-align:right">{jauge}</td></tr>')
    entete = (f'<tr><th style="text-align:left">Indicateur</th>'
              f'<th style="color:{COULEUR_FICHIER_1};text-align:right">● {html.escape(nom_a)}</th>'
              f'<th style="color:{COULEUR_FICHIER_2};text-align:right">● {html.escape(nom_b)}</th>'
              f'<th style="text-align:right;color:{GRIS}">Écart<br><span class="ecart-sens">'
              f'<span style="color:{COULEUR_FICHIER_2}" title="{html.escape(nom_b)}">●</span> par rapport à '
              f'<span style="color:{COULEUR_FICHIER_1}" title="{html.escape(nom_a)}">●</span></span></th>'
              f'<th style="text-align:right;color:{GRIS}">Ampleur<br><span style="font-weight:400;font-size:.8rem">'
              f'jauge pleine = seuil à droite</span></th></tr>')
    st.markdown(f'<div class="tableau"><table>{entete}{"".join(lignes)}</table>{legende_ampleur()}</div>',
                unsafe_allow_html=True)


# ============================================================
# ONGLET
# ============================================================

def afficher(analyse_a, res_a, serie_b, analyser_b, reglage, hyp, ouvrir_choix_second):
    """
    serie_b : second fichier (choisi dans la fenêtre de choix, par défaut le même scénario dans une autre zone).
    ouvrir_choix_second : ouvre la fenêtre de choix en mode « second fichier ».
    """
    nom_a = analyse_a.serie.libelle
    col_a, col_b = st.columns(2)
    with col_a, st.container(key="cartouche_a"):
        cartouche(ROLE_A, analyse_a.serie, COULEUR_FICHIER_1)
        st.caption("Pour le changer : « Changer de fichier » dans le menu de gauche.")
    with col_b, st.container(key="cartouche_b"):
        cartouche(ROLE_B, serie_b, COULEUR_FICHIER_2)
        if st.button("⌕  Changer le second fichier", key="ouvrir_choix_second"):
            ouvrir_choix_second()
    analyse_b, res_b = analyser_b(serie_b)
    nom_b = analyse_b.serie.libelle
    if analyse_b.message_methode:
        st.caption(f"⚠ {nom_b} : {analyse_b.message_methode}")

    _tableau(res_a, res_b, nom_a, nom_b, hyp)
    sources = " · ".join(dict.fromkeys(filter(None, [analyse_a.serie.meta.get("source"), analyse_b.serie.meta.get("source")])))
    bas, haut = valeur(hyp, SEUIL_FRAIS), valeur(hyp, SEUIL_CHAUD)

    # 1. L'été superposé
    fenetre = [pd.Timestamp(f"{ANNEE}-{valeur(hyp, 'ete_debut')}"), pd.Timestamp(f"{ANNEE}-{valeur(hyp, 'ete_fin')} 23:00")]
    afficher_graphique(gc.ete_superpose(analyse_a, analyse_b, nom_a, nom_b, reglage["lignes"], fenetre, sources))
    # 2. Les nuits chaudes, nuit par nuit (dont la plus longue suite de nuits tropicales)
    afficher_graphique(gc.nuits_comparees(analyse_a, analyse_b, nom_a, nom_b, fenetre, bas,
                                          valeur(hyp, "seuil_nuit_tres_chaude"), sources))
    # 3. Journées les plus chaudes, 4. semaines les plus chaudes (chacune selon le critère des réglages).
    # Réglage « même journée / même semaine » : le second fichier est montré aux dates trouvées dans le premier.
    meme_j, meme_s = bool(reglage.get("meme_journee")), bool(reglage.get("meme_semaine"))
    ja = jour_le_plus_chaud(analyse_a, reglage["critere_journee"])
    if meme_j:
        jb = None if ja is None else memes_dates(analyse_b, ja)
    else:
        jb = jour_le_plus_chaud(analyse_b, reglage["critere_journee"])
    if ja is not None and jb is not None:
        afficher_graphique(gc.journees_superposees(analyse_a, analyse_b, nom_a, nom_b, ja, jb, bas, haut, sources,
                                                   meme_j))
    elif meme_j and ja is not None:
        st.caption(f"Même journée : « {nom_b} » n'a pas le {jour_mois(ja)} complet.")
    n = int(valeur(hyp, "semaine_jours"))
    sa = semaine_la_plus_chaude(analyse_a, reglage["critere_semaine"], n)
    if meme_s:
        sb = None if sa is None else memes_dates(analyse_b, sa, n)
    else:
        sb = semaine_la_plus_chaude(analyse_b, reglage["critere_semaine"], n)
    if sa is not None and sb is not None:
        afficher_graphique(gc.semaines_superposees(analyse_a, analyse_b, nom_a, nom_b, sa, sb, n, bas, haut, sources,
                                                   meme_s))
    elif meme_s and sa is not None:
        st.caption(f"Même semaine : « {nom_b} » n'a pas les {n} jours complets à partir du {jour_mois(sa)}.")
    else:
        st.caption(f"Semaine la plus chaude : il faut au moins {n} jours complets dans chaque fichier.")
    # 5. Cumul des DH (repères RE2020 lus dans les hypothèses)
    afficher_graphique(gc.cumul_dh(analyse_a, analyse_b, nom_a, nom_b, sources, *(valeur(hyp, r) for r in REPERES_DH)))
    # 6. Vagues de chaleur : les deux fichiers sur un graphique, avec les seuils de leur station
    fenetre_vdc, bornes = gv.echelle((analyse_a, analyse_b), hyp, fenetre, ANNEE)
    if bornes:
        afficher_graphique(gv.vagues_comparees(analyse_a, analyse_b, hyp, nom_a, nom_b, fenetre_vdc, bornes, ANNEE))
    for a, nom in ((analyse_a, nom_a), (analyse_b, nom_b)):
        if gv.sans_seuils(a):
            st.caption(f"Vagues de chaleur · {nom} : {gv.TEXTE_SANS_SEUILS}.")
    st.caption("Les deux fichiers sont ramenés sur une même année pour être superposés jour par jour.")
