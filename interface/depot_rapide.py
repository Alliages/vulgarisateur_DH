"""
============================================================
 OUVERTURE DIRECTE D'UN OU DEUX CSV (0.9.25)
============================================================
 - Petit bouton discret (icône seule) à droite de l'en-tête ; au clic,
   un popover avec une zone de dépôt qui accepte 1 ou 2 fichiers, sans
   passer par la fenêtre d'import (avant : bloc « Ouvrir directement »
   du menu de gauche). Le popover se referme seul après un import
   réussi. Rôle de chaque fichier et réglages devinés par
   calcul/import_rapide.py :
     1 fichier                → ouvert (onglet Analyser) ;
     température + seuil      → fichier intérieur, DH sur ce seuil ;
     2 températures           → comparaison (onglet Comparer) ;
     cas douteux              → question sous la zone (popover ouvert).
 - Au-dessus du résultat : bandeau « Réglages supposés » ; le bouton
   « Modifier » relit le fichier avec d'autres réglages (le contenu
   déposé est gardé dans la session, comme le fichier importé).
 Les fichiers ouverts ainsi rejoignent les « Importés » de la session
 (même limite de NB_IMPORTS_MAX fichiers).
============================================================
"""

import html

import streamlit as st

from calcul import import_rapide as ir
from calcul.brasseurs import MODE_LIMITE
from config.reglages import FICHIER_DEFAUT
from interface import choix_fichier as cf

# ============================================================
# PARAMÈTRES
# ============================================================
CLE_COMPTEUR = "depot_compteur"          # change la clé de la zone : elle se vide après chaque dépôt
CLE_MESSAGE = "depot_message"            # (« error » | « info », texte) affiché sous la zone
CLE_ATTENTE = "depot_attente"            # deux fichiers en attente de la réponse à la question
CLE_RAPIDES = "imports_rapides"          # {clé d'import : contenu déposé et réglages supposés}
CLE_POPOVER = "import_entete"            # bouton de l'en-tête ; son état ouvert/fermé est dans la session
ICONE_BOUTON = ":material/upload:"       # icône seule, sans libellé
TITRE_ZONE = "Importer un fichier"
LIGNE_AIDE = "5 Mo max · température + seuil, ou 2 fichiers à comparer"
AIDE_ZONE = ("Un CSV horaire (heure;T, date;heure;T ou horodatage;T), ou deux à la fois : la température d'un "
             "logement et son seuil (colonne Tlim, limite ou seuil, ou nom de fichier avec « seuil »), ou deux "
             "fichiers à comparer. Les réglages supposés s'affichent au-dessus du résultat, modifiables.")
LIBELLE_NATURE = {ir.ROLE_METEO: "météo", ir.ROLE_INTERIEUR: "intérieur"}
LIBELLE_BASE = {"UTC": "heure UTC", "légale": "heure légale"}


# ============================================================
# MÉMOIRE DES OUVERTURES DIRECTES
# ============================================================

def rapides() -> dict:
    """Ouvertures directes encore présentes dans les importés de la session (les autres sont oubliées)."""
    tous = st.session_state.setdefault(CLE_RAPIDES, {})
    for cle in [c for c in tous if c[len(cf.PREFIXE_IMPORTE):] not in cf.importes()]:
        del tous[cle]
    return tous


def _exterieur_par_defaut(src: cf.Sources) -> str:
    """Le fichier en cours s'il est une météo du catalogue (RE2020, TRACC, Observations), sinon le fichier par défaut."""
    cle = st.session_state.get(cf.CLE_COURANT, FICHIER_DEFAUT)
    lignes = src.catalogue[src.catalogue["id"] == cle]
    return cle if not lignes.empty and lignes.iloc[0]["famille"] in cf.FAMILLES_EXTERIEUR else FICHIER_DEFAUT


def _preparer(src: cf.Sources, f: ir.Fichier, seuil: ir.Fichier | None) -> dict:
    """Contenu déposé + réglages supposés d'un fichier de température."""
    options = ir.options(f, ir.ROLE_INTERIEUR if seuil else None)
    if options["nature"] == ir.ROLE_INTERIEUR:
        options.update(exterieur=_exterieur_par_defaut(src), correction=0.0)
    return {"nom": f.nom, "contenu": f.contenu, "options": options, "colonne_limite": ir.a_colonne_limite(f),
            "seuil_nom": seuil.nom if seuil else None, "seuil_contenu": seuil.contenu if seuil else None}


def _lire(src: cf.Sources, r: dict):
    """Lecture d'une ouverture directe avec ses réglages (ValueError en français)."""
    o = r["options"]
    kw = {"nature": o["nature"]}
    if o["nature"] == ir.ROLE_INTERIEUR:
        kw.update(type_temperature=o["type_temperature"], exterieur=o["exterieur"], correction=o["correction"])
        if r["seuil_nom"]:
            kw["seuil"] = (r["seuil_contenu"], r["seuil_nom"])
        elif r["colonne_limite"]:
            kw["brasseurs"] = {"mode": MODE_LIMITE}
    return src.importer(r["contenu"], r["nom"], o["base"], **kw)


# ============================================================
# DÉPÔT
# ============================================================

def _message(genre: str, texte: str):
    st.session_state[CLE_MESSAGE] = (genre, texte)


def _executer(src: cf.Sources, action: str, fichiers: list):
    """Lit les fichiers, les range dans les importés et les ouvre (Analyser, ou Comparer pour deux températures)."""
    nb = 2 if action == ir.ACTION_COMPARER else 1
    if len(cf.importes()) + nb > cf.NB_IMPORTS_MAX:
        _message("info", f"{cf.NB_IMPORTS_MAX} fichiers importés au plus pendant une session : rechargez la page pour "
                         "en ouvrir d'autres.")
        return
    if action == ir.ACTION_COMPARER:
        prepares = [_preparer(src, f, None) for f in fichiers]
    else:
        prepares = [_preparer(src, fichiers[0], fichiers[1] if action == ir.ACTION_SEUIL else None)]
    try:
        series = [_lire(src, r) for r in prepares]               # tout lire avant de ranger : pas d'import à moitié
    except ValueError as e:
        _message("error", str(e))
        return
    except Exception as e:                                     # autre cas : message clair, détail dans la console
        print(f"Ouverture directe impossible : {e!r}", flush=True)
        _message("error", "Ce fichier n'a pas pu être lu. Formats acceptés : heure;T (une année), date;heure;T ou "
                          "horodatage;T, séparateur « ; » ou « , ».")
        return
    st.session_state[CLE_POPOVER] = False                      # import réussi : le popover de l'en-tête se referme
    cles = []
    for s, r in zip(series, prepares):
        cle = cf.ajouter_importe(s)
        rapides()[cle] = r
        cles.append(cle)
    cf.choisir("analyser", cles[0])
    if len(cles) == 2:
        cf.choisir("comparer", cles[1])


def _deposer(src: cf.Sources, cle_zone: str):
    """Rappel de la zone : reconnaît les fichiers, ouvre, ou pose la question."""
    fichiers = st.session_state.get(cle_zone) or []
    st.session_state[CLE_COMPTEUR] = st.session_state.get(CLE_COMPTEUR, 0) + 1     # zone vidée au passage suivant
    st.session_state.pop(CLE_ATTENTE, None)
    st.session_state.pop(CLE_MESSAGE, None)
    if not fichiers:
        return
    try:
        plan = ir.repartir([ir.reconnaitre(f.name, f.getvalue()) for f in fichiers])
    except ValueError as e:
        _message("error", str(e))
        return
    if plan["action"] == ir.ACTION_QUESTION:
        st.session_state[CLE_ATTENTE] = plan["fichiers"]
        return
    _executer(src, plan["action"], plan["fichiers"])


def _repondre(src: cf.Sources, action: str, ordre: tuple):
    """Réponse à la question : action (« seuil » ou « comparer ») et ordre des deux fichiers en attente."""
    fichiers = st.session_state.pop(CLE_ATTENTE, None)
    if fichiers and action:
        _executer(src, action, [fichiers[i] for i in ordre])


def _question(src: cf.Sources):
    a, b = st.session_state[CLE_ATTENTE]
    with st.container(key="depot_question"):
        st.markdown(f'<div class="depot-question">Comment ouvrir <b>{html.escape(a.nom)}</b> et '
                    f'<b>{html.escape(b.nom)}</b> ?</div>', unsafe_allow_html=True)
        choix = [(f"« {b.nom} » est le seuil de « {a.nom} »", ir.ACTION_SEUIL, (0, 1)),
                 (f"« {a.nom} » est le seuil de « {b.nom} »", ir.ACTION_SEUIL, (1, 0)),
                 ("Comparer les deux", ir.ACTION_COMPARER, (0, 1)), ("Annuler", None, (0, 1))]
        for n, (texte, action, ordre) in enumerate(choix):
            st.button(texte, key=f"depot_reponse_{n}", on_click=_repondre, args=(src, action, ordre), width="stretch",
                      type="tertiary" if action is None else "secondary")


def bouton(src: cf.Sources):
    """Bouton d'import de l'en-tête : icône seule, infobulle ; au clic, popover avec la zone de dépôt.
    on_change="rerun" : l'état ouvert/fermé est suivi dans la session, ce qui permet de refermer le popover
    après un import réussi (_executer). Le contenu est construit même fermé (le rappel du dépôt en a besoin)."""
    with st.popover("", icon=ICONE_BOUTON, type="tertiary", help=TITRE_ZONE, key=CLE_POPOVER, on_change="rerun"):
        zone(src)


def zone(src: cf.Sources):
    """Zone de dépôt (1 ou 2 fichiers), message et question éventuelle : contenu du popover de l'en-tête."""
    cle = f"depot_{st.session_state.get(CLE_COMPTEUR, 0)}"
    with st.container(key="depot_rapide"):
        st.markdown(f"**{TITRE_ZONE}**", help=AIDE_ZONE)
        st.file_uploader(TITRE_ZONE, type=["csv", "txt"], accept_multiple_files=True, key=cle,
                         label_visibility="collapsed", on_change=_deposer, args=(src, cle))
        st.markdown(f'<div class="depot-aide">{LIGNE_AIDE}</div>', unsafe_allow_html=True)
        if CLE_MESSAGE in st.session_state:
            genre, texte = st.session_state[CLE_MESSAGE]
            (st.error if genre == "error" else st.info)(texte)
        if CLE_ATTENTE in st.session_state:
            _question(src)


# ============================================================
# BANDEAU « RÉGLAGES SUPPOSÉS »
# ============================================================

def _nom_exterieur(cle: str, src: cf.Sources) -> str:
    i = cf.infos(cle, src)
    return f"{i['famille']} · {i['zone']} · {i['nom']}" if i["zone"] else i["nom"]


def texte_reglages(r: dict, src: cf.Sources) -> list:
    """Puces du bandeau : nature, base horaire, extérieur et correction, seuil."""
    o = r["options"]
    puces = [LIBELLE_NATURE[o["nature"]] + (f" ({o['type_temperature']})" if o["nature"] == ir.ROLE_INTERIEUR else ""),
             LIBELLE_BASE.get(o["base"], o["base"])]
    if o["nature"] == ir.ROLE_INTERIEUR:
        puces.append(f"extérieur {_nom_exterieur(o['exterieur'], src)}")
        puces.append(f"correction {o['correction']:+.1f} °C".replace(".", ",") if o["correction"] else "sans correction")
        puces.append(f"seuil « {r['seuil_nom']} »" if r["seuil_nom"] else
                     "limite de la colonne « corr »" if r["colonne_limite"] else "seuil calculé par l'outil")
    return puces


def _formulaire(cle: str, r: dict, src: cf.Sources):
    """Contenu de « Modifier » : mêmes réglages que la fenêtre d'import, relecture du fichier déposé."""
    o, k = r["options"], f"rapide_{cle}_"
    natures = list(cf.NATURES)
    if r["seuil_nom"]:                                         # un seuil n'a de sens que pour un fichier intérieur
        nature = ir.ROLE_INTERIEUR
        st.caption(f"Fichier intérieur : seuil lu dans « {r['seuil_nom']} ».")
    else:
        defaut = next(n for n in natures if cf.NATURES[n] == o["nature"])
        nature = cf.NATURES[st.segmented_control("Nature du fichier", natures, default=defaut, required=True,
                                                 key=k + "nature")]
    base = st.radio("Base horaire du fichier", cf.BASES_HORAIRES, index=cf.BASES_HORAIRES.index(o["base"]),
                    horizontal=True, key=k + "base")
    nouvelles = {"nature": nature, "base": base}
    if nature == ir.ROLE_INTERIEUR:
        types = list(cf.TYPES_TEMPERATURE)
        type_t = o.get("type_temperature", ir.TEMPERATURE_OPERATIVE)
        nouvelles["type_temperature"] = cf.TYPES_TEMPERATURE[st.segmented_control(
            "Température du fichier", types, default=next(t for t in types if cf.TYPES_TEMPERATURE[t] == type_t),
            required=True, key=k + "type")]
        cat = src.catalogue[src.catalogue["famille"].isin(cf.FAMILLES_EXTERIEUR)]
        noms = dict(zip(cat["id"], cat["famille"] + " · " + cat["zone"] + " · " + cat["libelle"]))
        ids = list(noms)
        exterieur = o.get("exterieur") or _exterieur_par_defaut(src)
        nouvelles["exterieur"] = st.selectbox("Température extérieure de référence", ids, format_func=noms.get,
                                              index=ids.index(exterieur) if exterieur in ids else 0, key=k + "ext")
        nouvelles["correction"] = st.number_input("Correction d'altitude (°C)", value=float(o.get("correction", 0.0)),
                                                  step=cf.PAS_CORRECTION, format="%.1f", key=k + "corr")
    if st.button("Recalculer", type="primary", key=k + "ok"):
        modifie = {**r, "options": nouvelles}
        try:
            s = _lire(src, modifie)
        except ValueError as e:
            st.error(str(e))
            return
        nouvelle = cf.remplacer_importe(cle, s)
        rapides().pop(cle, None)
        rapides()[nouvelle] = modifie
        st.rerun()


def bandeau(cles: list, src: cf.Sources):
    """« Réglages supposés » des fichiers affichés qui viennent d'une ouverture directe, avec « Modifier »."""
    connus = rapides()
    for n, cle in enumerate(dict.fromkeys(cles)):
        r = connus.get(cle)
        if r is None:
            continue
        puces = "".join(f'<span class="puce">{html.escape(p)}</span>' for p in texte_reglages(r, src))
        nom = cf.infos(cle, src)["nom"]
        col_texte, col_bouton = st.columns([8, 1.3], vertical_alignment="center")
        col_texte.markdown(f'<div class="hypos supposes"><b>Réglages supposés</b> <i>{html.escape(nom)}</i>{puces}</div>',
                           unsafe_allow_html=True)
        with col_bouton.popover("Modifier", key=f"modifier_rapide_{n}"):
            _formulaire(cle, r, src)
