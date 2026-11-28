"""
============================================================
 CHOIX DU FICHIER MÉTÉO (0.9.0)
============================================================
 - Menu de gauche : carte du fichier en cours, bouton « Changer de
   fichier », fichiers récents.
 - Fenêtre de choix (st.dialog) : recherche dans toutes les familles,
   familles en onglets ; pour chaque famille du catalogue (RE2020,
   Observations, TRACC), une mini carte de France des zones et la
   liste des fichiers par zone (interface/carte_zones.py, 0.9.10) ;
   importés et résultats de recherche en cartes ; import d'un fichier.
 - La même fenêtre choisit le second fichier de l'onglet Comparer.

 Clé d'un fichier : id du catalogue · « importe:<nom> » (fichier
 importé pendant la session) · « fichier_C » (créé dans l'onglet Créer).

 Tuiles cliquables : chaque tuile est un conteneur à clé
 (classe CSS « st-key-… ») qui contient le dessin HTML et un bouton
 Streamlit transparent posé par-dessus (CSS dans composants.py).
============================================================
"""

import html
from dataclasses import dataclass
from typing import Callable

import pandas as pd
import streamlit as st

from calcul.brasseurs import MODE_AUCUN, MODE_LIMITE, MODE_SAISIS, NIVEAU_FICHE, NIVEAU_SIMPLIFIE
from calcul.format_fr import nombre
from config.charte import COULEUR_FICHIER_1, COULEUR_FICHIER_2
from config.reglages import FAMILLE_IMPORTES, FAMILLES, FICHIER_DEFAUT, ONGLET_ANALYSER, ONGLET_COMPARER
from interface import carte_zones
from interface.couleurs import melange

# ============================================================
# PARAMÈTRES
# ============================================================
# --- Clés de l'état de session ---
CLE_COURANT = "fichier_courant"          # fichier de l'onglet Analyser
CLE_SECOND = "fichier_second"            # second fichier de l'onglet Comparer
CLE_RECENTS = "fichiers_recents"
CLE_IMPORTES = "importes"                # {nom : SerieMeteo} chargés pendant la session
CLE_FICHIER_C = "fichier_C"              # série créée dans l'onglet Créer
PREFIXE_IMPORTE = "importe:"
NB_RECENTS = 3
NB_IMPORTS_MAX = 5                       # fichiers importés gardés par session (mémoire du serveur partagé)

# --- Fenêtre de choix ---
FAMILLE_CARTE = "RE2020"                 # famille par défaut ; ses fichiers de référence colorent les zones
SCENARIO_REFERENCE = "Th-D canicule"     # teinte de chaque zone = DH de ce fichier (réglage RE2020)
UNITE_FAMILLE = {"Observations": "station"}   # mot employé dans la liste (« fichier » par défaut)
SEGMENT_IMPORTER = "+ Importer"
BASES_HORAIRES = ["légale", "UTC"]
# --- Import d'un fichier intérieur (0.9.22) ---
NATURES = {"Météo (température extérieure)": "météo", "Intérieur (température d'un logement)": "intérieur"}
TYPES_TEMPERATURE = {"Opérative": "opérative", "Air": "air"}
FAMILLES_EXTERIEUR = ("RE2020", "TRACC", "Observations")     # températures extérieures de référence proposées
PAS_CORRECTION = 0.1                                          # °C
# --- Brasseurs d'air d'un fichier intérieur (0.9.24, calcul/brasseurs.py) ---
MODES_BRASSEURS = {"Aucun": MODE_AUCUN, "À saisir": MODE_SAISIS, "Limite corrigée du fichier": MODE_LIMITE}
NIVEAUX_BRASSEURS = {"Simplifié": NIVEAU_SIMPLIFIE, "Fiche 8.32": NIVEAU_FICHE}
PIECES_BRASSEES = {"Séjour le jour + chambres la nuit": ("jour", "nuit"), "Séjour, le jour": ("jour",),
                   "Chambres, la nuit": ("nuit",), "Mêmes brasseurs jour et nuit": ("jour_et_nuit",)}
TITRES_USAGE = {"jour": "Brasseurs de jour (séjour)", "nuit": "Brasseurs de nuit (chambres)",
                "jour_et_nuit": "Brasseurs jour et nuit"}
CARACTERES_DEBIT = {"Déclaré (× 0,8)": "declaree", "Justifié (× 0,9)": "justifiee", "Certifié (× 1)": "certifiee"}
DEFAUT_SIMPLIFIE = {"jour": (0.85, 33), "nuit": (1.03, 100), "jour_et_nuit": (0.85, 50)}   # v max (m/s), part (%)
DEFAUT_FICHE = {"jour": (1, 6000.0, 15.0), "nuit": (1, 6000.0, 15.0), "jour_et_nuit": (2, 6000.0, 30.0)}
DEFAUT_LOGEMENT = (60.0, 150.0)                               # surface (m²), volume (m³)
COULEUR_ROLE = {"analyser": COULEUR_FICHIER_1, "comparer": COULEUR_FICHIER_2}
TEXTE_RECHERCHE = "Rechercher une zone, une station, un type de fichier… (ex. « Agen », « canicule », « aéroport »)"
DESCRIPTION_IMPORTE = "fichier importé pendant la session"
DESCRIPTION_FICHIER_C = "semaine ou journée créée dans l'onglet Créer"

# --- Clés internes de la fenêtre ---
D_FAMILLE, D_ZONE, D_FICHIER, D_RECHERCHE = "dlg_famille", "dlg_zone", "dlg_fichier", "dlg_recherche"
D_FERMER, D_APRES_IMPORT = "dlg_fermer", "dlg_apres_import"


# ============================================================
# SOURCES DES FICHIERS (fournies par app.py)
# ============================================================

@dataclass
class Sources:
    catalogue: pd.DataFrame                          # config/catalogue_fichiers.csv
    charger: Callable[[str], object]                 # clé → SerieMeteo
    resume: Callable[[str], dict]                    # clé → {"dh", "nuits_20", "tmax"} (réglage RE2020)
    importer: Callable[..., object]                  # (contenu, nom, base horaire, **intérieur) → SerieMeteo


def importes() -> dict:
    return st.session_state.setdefault(CLE_IMPORTES, {})


def ajouter_importe(s) -> str:
    """Range une série importée (deux imports du même nom : le second devient « (2) ») ; renvoie sa clé."""
    nom, n = s.libelle, 2
    while nom in importes():
        nom, n = f"{s.libelle} ({n})", n + 1
    s.libelle = nom
    importes()[nom] = s
    return PREFIXE_IMPORTE + nom


def remplacer_importe(ancienne_cle: str, s) -> str:
    """Remplace un fichier importé par sa nouvelle lecture (réglages modifiés, 0.9.25) ; le fichier en cours, le
    second fichier et les récents qui le désignaient suivent. Renvoie la nouvelle clé."""
    importes().pop(ancienne_cle[len(PREFIXE_IMPORTE):], None)
    cle = ajouter_importe(s)
    for c in (CLE_COURANT, CLE_SECOND):
        if st.session_state.get(c) == ancienne_cle:
            st.session_state[c] = cle
    st.session_state[CLE_RECENTS] = [cle if r == ancienne_cle else r for r in st.session_state.get(CLE_RECENTS, [])]
    return cle


def cles_disponibles(src: Sources) -> list:
    """Toutes les clés de fichiers : catalogue, importés, fichier C."""
    cles = list(src.catalogue["id"]) + [PREFIXE_IMPORTE + n for n in importes()]
    return cles + ([CLE_FICHIER_C] if CLE_FICHIER_C in st.session_state else [])


def _ligne(cle: str, src: Sources):
    lignes = src.catalogue[src.catalogue["id"] == cle]
    return None if lignes.empty else lignes.iloc[0]


def infos(cle: str, src: Sources) -> dict:
    """Nom, description, famille, zone et station d'un fichier (pour les cartes et la recherche)."""
    r = _ligne(cle, src)
    if r is not None:
        return {"nom": r["libelle"], "titre": f"{r['zone']} · {r['libelle']}", "desc": r["description"],
                "famille": r["famille"], "zone": r["zone"], "station": r["station"], "periode": r["periode"],
                "base": r["base_horaire"]}
    s = src.charger(cle)
    desc = DESCRIPTION_FICHIER_C if cle == CLE_FICHIER_C else DESCRIPTION_IMPORTE
    return {"nom": s.libelle, "titre": s.libelle, "desc": desc, "famille": FAMILLE_IMPORTES, "zone": "",
            "station": s.meta.get("station", ""), "periode": s.meta.get("periode", ""),
            "base": s.meta.get("base_horaire", "")}


def _texte_recherche(cle: str, src: Sources) -> str:
    i = infos(cle, src)
    return " ".join(str(v) for v in i.values()).lower()


# ============================================================
# FICHIER EN COURS, SECOND FICHIER, RÉCENTS
# ============================================================

def cle_courante(src: Sources) -> str:
    cle = st.session_state.setdefault(CLE_COURANT, FICHIER_DEFAUT)
    if cle not in cles_disponibles(src):                  # import perdu, fichier retiré du catalogue…
        cle = st.session_state[CLE_COURANT] = FICHIER_DEFAUT
    return cle


def second_par_defaut(cle_a: str, src: Sources) -> str:
    """Même scénario dans une autre zone (le dernier du catalogue), sinon le premier autre fichier."""
    cat = src.catalogue
    a = _ligne(cle_a, src)
    if a is not None:
        memes = cat[(cat["libelle"] == a["libelle"]) & (cat["id"] != cle_a)]
        if not memes.empty:
            return memes.iloc[-1]["id"]
    return next(c for c in cles_disponibles(src) if c != cle_a)


def cle_seconde(src: Sources) -> str:
    cle_a = cle_courante(src)
    cle = st.session_state.get(CLE_SECOND)
    if cle is None or cle == cle_a or cle not in cles_disponibles(src):
        cle = second_par_defaut(cle_a, src)
    return cle


def _ajouter_recent(cle: str):
    recents = [c for c in st.session_state.get(CLE_RECENTS, []) if c != cle]
    st.session_state[CLE_RECENTS] = [cle] + recents[:NB_RECENTS * 2]


def _choisir_recent(cle: str):
    """Clic sur un récent : il devient le fichier en cours ; l'ancien reste dans les récents."""
    ancien = st.session_state.get(CLE_COURANT)
    if ancien and ancien != cle:
        _ajouter_recent(ancien)
    st.session_state[CLE_COURANT] = cle
    _ajouter_recent(cle)


# ============================================================
# MENU DE GAUCHE
# ============================================================

def _etiquettes(serie, i: dict) -> str:
    morceaux = [(i["famille"], "famille"), (i["periode"], ""), (f"heure {i['base']}" if i["base"] else "", ""),
                (f"{nombre(len(serie.t), 0)} h", "")]
    return "".join(f'<span class="tag {c}">{html.escape(str(t))}</span>' for t, c in morceaux if t)


def menu(src: Sources, serie, ouvrir_choix: Callable[[], None]):
    """Carte du fichier en cours + bouton « Changer de fichier » + récents (barre latérale)."""
    cle = cle_courante(src)
    i = infos(cle, src)
    st.sidebar.markdown('<div class="titre-menu">Fichier météo</div>', unsafe_allow_html=True)
    recents = [c for c in st.session_state.get(CLE_RECENTS, []) if c != cle and c in cles_disponibles(src)]
    with st.sidebar.container(key="panneau_fichier"):          # panneau bleu clair : fichier en cours + récents
        with st.container(key="fichier_actuel"):
            st.markdown(f'<div class="nom-actuel">{html.escape(serie.libelle)}</div>'
                        f'<div class="meta-actuel">{html.escape(" · ".join(x for x in (i["station"], i["desc"]) if x))}'
                        f'</div><div class="etiquettes">{_etiquettes(serie, i)}</div>', unsafe_allow_html=True)
            if st.button("⌕  Changer de fichier", key="ouvrir_choix", width="stretch"):
                ouvrir_choix()
        if recents:
            with st.container(key="recents"):
                st.markdown('<div class="lib-recents">Récents</div>', unsafe_allow_html=True)
                for n, c in enumerate(recents[:NB_RECENTS]):
                    st.button(f":gray[●] {infos(c, src)['titre']}", key=f"recent_{n}", on_click=_choisir_recent,
                              args=(c,))


# ============================================================
# FENÊTRE DE CHOIX
# ============================================================

def preparer(role: str, cle: str, src: Sources):
    """État initial de la fenêtre : famille, zone et fichier du fichier déjà choisi."""
    i = infos(cle, src)
    st.session_state[D_FAMILLE] = i["famille"] if i["famille"] in FAMILLES else FAMILLE_IMPORTES
    st.session_state[D_ZONE] = i["zone"]
    st.session_state[D_FICHIER] = cle
    st.session_state[D_RECHERCHE] = ""


def _choisir_fichier(cle: str):
    st.session_state[D_FICHIER] = cle


def choisir(action: str, cle: str):
    """« analyser » : cle devient le fichier en cours (onglet Analyser) ; « comparer » : le second fichier."""
    if action == "analyser":
        ancien = st.session_state.get(CLE_COURANT)
        if ancien and ancien != cle:
            _ajouter_recent(ancien)
        st.session_state[CLE_COURANT] = cle
        _ajouter_recent(cle)
        st.session_state["onglet"] = ONGLET_ANALYSER
    else:
        st.session_state[CLE_SECOND] = cle
        st.session_state["onglet"] = ONGLET_COMPARER


def _valider(action: str, cle: str):
    """Bouton final de la fenêtre : « analyser » (fichier de l'onglet 1) ou « comparer » (second fichier)."""
    choisir(action, cle)
    st.session_state[D_FERMER] = True                      # fermeture au passage suivant (st.rerun)


def _fermer():
    st.session_state[D_FERMER] = True


def _etape(numero: str, texte: str, petit: str = ""):
    st.markdown(f'<div class="etape"><span class="num">{numero}</span>{html.escape(texte)}'
                f'{f"<small>{html.escape(petit)}</small>" if petit else ""}</div>', unsafe_allow_html=True)


def _dh_reference(src: Sources) -> dict:
    """Zone → DH de son fichier de référence (« Th-D canicule », réglage RE2020) : teinte des zones de la carte."""
    cat = src.catalogue
    ref = cat[(cat["famille"] == FAMILLE_CARTE) & (cat["libelle"] == SCENARIO_REFERENCE)]
    return {r.zone: src.resume(r.id)["dh"] for r in ref.itertuples()}


def _carte_et_liste(famille: str, src: Sources, couleur: str, cle_en_cours: str):
    """Une famille du catalogue : mini carte des zones (clic = filtre) et liste des fichiers par zone."""
    lignes = src.catalogue[src.catalogue["famille"] == famille].to_dict("records")
    unite = UNITE_FAMILLE.get(famille, "fichier")
    titre = f"{len(lignes)} {unite}s · {len({l['zone'] for l in lignes})} zones · clic sur une zone pour filtrer"
    donnees = carte_zones.donnees_famille(
        lignes, {l["id"]: src.resume(l["id"]) for l in lignes}, carte_zones.couleurs_zones(_dh_reference(src)),
        st.session_state.get(D_FICHIER), cle_en_cours, couleur, unite, titre)
    carte_zones.afficher(f"carte_{famille}", donnees, _choisir_fichier)


def _cartes_fichiers(cles: list, src: Sources, couleur: str, cle_en_cours: str, titre_long: bool,
                     nb_colonnes: int = 1):
    """Fichiers en cartes : nom, usage, 3 chiffres clés ; la carte choisie est encadrée de la couleur du rôle."""
    choisi = st.session_state.get(D_FICHIER)
    colonnes = st.columns(nb_colonnes, gap="small")
    for n, cle in enumerate(cles):
        i, r = infos(cle, src), src.resume(cle)
        badges = ("".join(['<span class="badge defaut">par défaut</span>' if cle == FICHIER_DEFAUT else "",
                           '<span class="badge encours">en cours</span>' if cle == cle_en_cours else ""]))
        chiffres = (f'<div><b class="rouge">{"—" if r["dh"] is None else nombre(r["dh"], 0)}</b>DH (°C.h)</div>'
                    f'<div><b class="nuit">{"—" if r["nuits_20"] is None else nombre(r["nuits_20"], 0)}</b>'
                    f'nuits ≥ 20 °C</div><div><b>{nombre(r["tmax"], 1)} °C</b>T max</div>')
        precision = " · ".join(x for x in (i["station"] if titre_long else "", i["periode"],
                                           f"heure {i['base']}" if i["base"] else "") if x)
        with colonnes[n % nb_colonnes], st.container(key=f"tuile_fichier_{n}", gap=None):
            st.markdown(
                f'<div class="tuile fichier{" choisie" if cle == choisi else ""}" style="--c:{couleur};'
                f'--fond-choisi:{melange(couleur, 0.07)}"><div class="haut"><span class="point" '
                f'style="background:{couleur if cle == choisi else "#B9B7B0"}"></span>'
                f'<span class="nom">{html.escape(i["titre"] if titre_long else i["nom"])}</span>{badges}</div>'
                f'<div class="desc">{html.escape(" · ".join(x for x in (i["desc"], precision) if x))}</div>'
                f'<div class="chiffres">{chiffres}</div></div>', unsafe_allow_html=True)
            st.button(f"Choisir {i['titre']}", key=f"b_fichier_{n}", on_click=_choisir_fichier, args=(cle,),
                      width="stretch")


def _importer(src: Sources):
    """Import d'un CSV horaire : il rejoint la famille « Importés » et devient le fichier choisi."""
    _etape("+", "Importer un fichier CSV horaire", "colonnes heure;T ou date;heure;T · gardé pendant la session")
    if len(importes()) >= NB_IMPORTS_MAX:
        st.info(f"{NB_IMPORTS_MAX} fichiers déjà importés pendant cette session : rechargez la page pour en importer "
                "d'autres.")
        return
    fichier = st.file_uploader("Fichier", type=["csv", "txt"], label_visibility="collapsed", key="dlg_fichier_import")
    nature = NATURES[st.segmented_control("Nature du fichier", list(NATURES), default=list(NATURES)[0], required=True,
                                          key="dlg_nature_import")]
    base = st.radio("Base horaire du fichier", BASES_HORAIRES, horizontal=True, key="dlg_base_import")
    options = _options_interieur(src) if nature == "intérieur" else {}
    if fichier is not None and st.button("Charger ce fichier", type="primary", key="dlg_charger"):
        try:
            s = src.importer(fichier.getvalue(), fichier.name, base, nature=nature, **options)
        except ValueError as e:                            # format reconnu mais incorrect : message en français
            st.error(str(e))
            return
        except Exception as e:                             # autre cas : message clair, détail dans la console
            print(f"Import de « {fichier.name} » impossible : {e!r}", flush=True)
            st.error("Ce fichier n'a pas pu être lu. Formats acceptés : heure;T (une année), date;heure;T ou "
                     "horodatage;T, séparateur « ; » ou « , ».")
            return
        st.session_state[D_APRES_IMPORT] = ajouter_importe(s)
        st.rerun(scope="fragment")


def _options_interieur(src: Sources) -> dict:
    """Fichier intérieur : type de température, température extérieure de référence (catalogue) et correction."""
    with st.container(border=True):
        st.caption("Le seuil de DH RE2020 (entre 26 et 28 °C le jour) se calcule sur une température EXTÉRIEURE : "
                   "choisir le fichier météo qui correspond au logement.")
        type_t = TYPES_TEMPERATURE[st.segmented_control(
            "Température du fichier", list(TYPES_TEMPERATURE), default=list(TYPES_TEMPERATURE)[0], required=True,
            key="dlg_type_temperature", help="Air : une colonne dont le nom contient « rad » (ex. Trad) donne la "
            "température radiante ; l'outil calcule alors l'opérative = moyenne de l'air et de la radiante.")]
        cat = src.catalogue[src.catalogue["famille"].isin(FAMILLES_EXTERIEUR)]
        noms = dict(zip(cat["id"], cat["famille"] + " · " + cat["zone"] + " · " + cat["libelle"]))
        ids = list(noms)
        exterieur = st.selectbox("Température extérieure de référence", ids, format_func=noms.get,
                                 index=ids.index(FICHIER_DEFAUT) if FICHIER_DEFAUT in ids else 0,
                                 key="dlg_exterieur_import")
        correction = st.number_input("Correction d'altitude de la température extérieure (°C)", value=0.0,
                                     step=PAS_CORRECTION, format="%.1f", key="dlg_correction_import",
                                     help="Ajoutée à chaque heure du fichier extérieur (ex. −0,5 °C).")
        brasseurs = _options_brasseurs()
    return dict(type_temperature=type_t, exterieur=exterieur, correction=correction, brasseurs=brasseurs)


def _options_brasseurs() -> dict:
    """Brasseurs d'air du logement (0.9.24) : aucun, saisis (simplifié ou fiche 8.32), ou limite corrigée du fichier."""
    mode = MODES_BRASSEURS[st.segmented_control(
        "Brasseurs d'air", list(MODES_BRASSEURS), default=list(MODES_BRASSEURS)[0], required=True,
        key="dlg_brasseurs", help="Les brasseurs relèvent la limite de confort quand ils tournent (formule 2547) : "
        "le DH baisse. Gestion manuelle conventionnelle de la RE2020 : marche à 27 °C, arrêt sous 25 °C, vitesse "
        "maximale à 31 °C (température opérative de l'heure précédente) ; la nuit, vitesse intermédiaire.")]
    if mode == MODE_AUCUN:
        return {"mode": mode}
    if mode == MODE_LIMITE:
        st.caption("Le fichier doit avoir une colonne dont le nom contient « corr » (ex. `heure;Top;Tlim_corr`) : "
                   "la limite de confort corrigée d'un moteur RE2020. Le DH se calcule sur cette limite.")
        return {"mode": mode}
    st.caption("Pour un gain exact, ajouter au fichier les colonnes d'air et de radiante (ex. `heure;Top;Tair;Trad`) ; "
               "sinon la radiante est supposée égale à l'air.")
    col_niveau, col_pieces = st.columns(2)
    niveau = NIVEAUX_BRASSEURS[col_niveau.segmented_control(
        "Saisie", list(NIVEAUX_BRASSEURS), default=list(NIVEAUX_BRASSEURS)[0], required=True,
        key="dlg_brasseurs_niveau", help="Simplifié : vitesse d'air et part brassée. Fiche 8.32 : les données de "
        "l'étude RE2020 (nombre, débit, surface desservie, surface et volume du logement).")]
    usages = PIECES_BRASSEES[col_pieces.selectbox("Pièces brassées", list(PIECES_BRASSEES),
                                                  key="dlg_brasseurs_pieces")]
    saisie = {"mode": mode, "niveau": niveau, "types": []}
    if niveau == NIVEAU_FICHE:
        c1, c2 = st.columns(2)
        saisie["surface_m2"] = c1.number_input("Surface du logement (m²)", min_value=1.0, value=DEFAUT_LOGEMENT[0],
                                               step=1.0, key="dlg_brasseurs_surface")
        saisie["volume_m3"] = c2.number_input("Volume du logement (m³)", min_value=1.0, value=DEFAUT_LOGEMENT[1],
                                              step=1.0, key="dlg_brasseurs_volume")
    for usage in usages:
        st.markdown(f"**{TITRES_USAGE[usage]}**")
        if niveau == NIVEAU_SIMPLIFIE:
            v, part = DEFAUT_SIMPLIFIE[usage]
            c1, c2 = st.columns(2)
            vitesse = c1.number_input("Vitesse d'air maximale (m/s)", min_value=0.05, value=v, step=0.05,
                                      format="%.2f", key=f"dlg_brasseurs_v_{usage}",
                                      help="Vitesse moyenne dans la zone brassée, au débit maximal. Vitesse "
                                      "intermédiaire = 0,6 × maximale ; sans effet en dessous de 0,2 m/s.")
            part = c2.number_input("Part brassée de la surface occupée (%)", min_value=1, max_value=100, value=part,
                                   step=1, key=f"dlg_brasseurs_part_{usage}",
                                   help="Surface brassée / surface occupée pour cet usage (séjour le jour : 54 % "
                                   "du logement ; chambres la nuit : 36 %). Le relèvement est pondéré par cette part.")
            saisie["types"].append({"usage": usage, "vitesse_max": vitesse, "part_brassee": part / 100})
        else:
            n, debit, surface = DEFAUT_FICHE[usage]
            c1, c2, c3, c4 = st.columns(4)
            saisie["types"].append({
                "usage": usage,
                "nombre": c1.number_input("Nombre", min_value=1, value=n, step=1, key=f"dlg_brasseurs_n_{usage}"),
                "debit_max_m3h": c2.number_input("Débit max. (m³/h)", min_value=1.0, value=debit, step=100.0,
                                                 key=f"dlg_brasseurs_q_{usage}", help="Débit d'un brasseur."),
                "caractere_debit": CARACTERES_DEBIT[c3.selectbox("Débit", list(CARACTERES_DEBIT),
                                                                 key=f"dlg_brasseurs_c_{usage}")],
                "surface_desservie_m2": c4.number_input("Surface desservie (m²)", min_value=1.0, value=surface,
                                                        step=1.0, key=f"dlg_brasseurs_s_{usage}",
                                                        help="Surface des pièces équipées ; 15 m² au plus par "
                                                        "brasseur sont pris en compte.")})
    return saisie


def _libelle_famille(f: str, src: Sources) -> str:
    if f == SEGMENT_IMPORTER:
        return f
    n = len(importes()) + (CLE_FICHIER_C in st.session_state) if f == FAMILLE_IMPORTES \
        else int((src.catalogue["famille"] == f).sum())
    return f"{f} · {n}" if n else f"{f} · bientôt" if f != FAMILLE_IMPORTES else f"{f} · 0"


def _contenu(src: Sources, role: str):
    """Corps commun des deux fenêtres (« analyser » ou « comparer »)."""
    if st.session_state.pop(D_FERMER, False):
        st.rerun()                                         # passage complet : ferme la fenêtre
    if D_APRES_IMPORT in st.session_state:                 # après un import : montrer le fichier importé
        st.session_state[D_FAMILLE] = FAMILLE_IMPORTES
        st.session_state[D_FICHIER] = st.session_state.pop(D_APRES_IMPORT)
    couleur = COULEUR_ROLE[role]
    cle_en_cours = cle_courante(src) if role == "analyser" else cle_seconde(src)

    recherche = st.text_input("Rechercher", key=D_RECHERCHE, placeholder=TEXTE_RECHERCHE,
                              label_visibility="collapsed").strip().lower()
    if recherche:
        trouves = [c for c in cles_disponibles(src) if recherche in _texte_recherche(c, src)]
        _etape("⌕", f"{len(trouves)} fichier{'s' if len(trouves) > 1 else ''} trouvé{'s' if len(trouves) > 1 else ''}",
               "toutes familles")
        if trouves:
            _cartes_fichiers(trouves, src, couleur, cle_en_cours, titre_long=True, nb_colonnes=2)
        else:
            st.info("Aucun fichier ne correspond.")
    else:
        options = FAMILLES + [FAMILLE_IMPORTES, SEGMENT_IMPORTER]
        famille = st.segmented_control("Famille", options, key=D_FAMILLE, label_visibility="collapsed", required=True,
                                       format_func=lambda f: _libelle_famille(f, src)) or FAMILLE_CARTE
        if famille == SEGMENT_IMPORTER:
            _importer(src)
        elif famille != FAMILLE_IMPORTES and (src.catalogue["famille"] == famille).any():
            _carte_et_liste(famille, src, couleur, cle_en_cours)       # RE2020, Observations, TRACC…
        else:
            cles = [c for c in cles_disponibles(src) if infos(c, src)["famille"] == famille]
            if not cles:
                st.info(f"Pas encore de fichier « {famille} » : ils seront ajoutés quand la source et le format "
                        f"seront connus." if famille != FAMILLE_IMPORTES else
                        "Aucun fichier importé pendant cette session : onglet « + Importer ».")
            else:
                _etape("✓", f"Fichiers « {famille} »")
                _cartes_fichiers(cles, src, couleur, cle_en_cours, titre_long=True, nb_colonnes=2)
    _pied(src, role)


def _pied(src: Sources, role: str):
    choisi = st.session_state.get(D_FICHIER)
    nom = infos(choisi, src)["titre"] if choisi in cles_disponibles(src) else None
    st.markdown(f'<div class="pied-fenetre">{"Choisi : <b>" + html.escape(nom) + "</b>" if nom else "Aucun fichier choisi"}'
                f' · la recherche cherche dans toutes les familles</div>', unsafe_allow_html=True)
    with st.container(key="boutons_fenetre", horizontal=True, horizontal_alignment="right"):
        st.button("Annuler", key="dlg_annuler", type="tertiary", on_click=_fermer)
        if role == "analyser":
            st.button("Comparer avec le fichier en cours", key="dlg_comparer", on_click=_valider,
                      args=("comparer", choisi), disabled=nom is None or choisi == cle_courante(src))
            st.button("Analyser ce fichier", key="dlg_analyser", type="primary", on_click=_valider,
                      args=("analyser", choisi), disabled=nom is None)
        else:
            st.button("Comparer ce fichier", key="dlg_comparer_second", type="primary", on_click=_valider,
                      args=("comparer", choisi), disabled=nom is None or choisi == cle_courante(src))


@st.dialog("Choisir un fichier météo", width="large")
def fenetre_analyser(src: Sources):
    _contenu(src, "analyser")


@st.dialog("Choisir le second fichier (onglet Comparer)", width="large")
def fenetre_comparer(src: Sources):
    _contenu(src, "comparer")


def ouvrir(role: str, src: Sources):
    """Ouvre la fenêtre de choix, positionnée sur le fichier déjà choisi pour ce rôle."""
    preparer(role, cle_courante(src) if role == "analyser" else cle_seconde(src), src)
    (fenetre_analyser if role == "analyser" else fenetre_comparer)(src)
