"""
============================================================
 GRILLE CLIQUABLE (composant Streamlit v2, 0.9.20)
============================================================
 Tableau de cases présent / absent qu'on peint à la souris :
   - clic sur une case : l'inverse ;
   - clic maintenu et glissé : peint toutes les cases survolées
     dans l'état de la première (vert = présent, gris = absent) ;
   - clic sur un libellé de ligne ou de colonne : toute la ligne
     ou la colonne (cochée si elle ne l'était pas entièrement).
 Sert à la semaine type (7 jours × 24 heures) et au ruban des
 53 semaines de l'année (fenetre_occupation.py).

 Le tableau complet est renvoyé à Python à la fin du geste
 (trigger « valeurs ») ; Python le range dans son brouillon et le
 renvoie par `data` au passage suivant. Les couleurs viennent de
 config/charte.py.
============================================================
"""

from collections.abc import Callable

import streamlit as st

from config.charte import GRIS, GRIS_DOUX, TRAIT, VERT

# ============================================================
# PARAMÈTRES
# ============================================================
COULEUR_PRESENT = VERT
COULEUR_ABSENT = "#E6E4DF"       # gris chaud, même famille que le fond gris des absences dans les graphiques
HAUTEUR_CASE = 24                # px

_HTML = """
<div class="legende" hidden></div>
<div class="grille" role="grid"></div>
"""

_CSS = """
:host { display: block; }
.grille {
  display: grid;
  gap: 2px;
  font-family: var(--st-font);
  font-size: 11px;
  color: var(--g-texte);
  user-select: none;
  -webkit-user-select: none;
  touch-action: none;
}
.groupe { font-weight: 600; color: var(--g-texte); white-space: nowrap; padding-left: 1px;
          border-left: 1px solid var(--g-trait); line-height: 16px; }
.entete, .libelle {
  border: none; background: none; padding: 0; margin: 0;
  font: inherit; color: var(--g-doux); cursor: pointer; border-radius: 3px;
}
.entete { text-align: center; line-height: 16px; }
.libelle { text-align: left; font-weight: 600; color: var(--g-texte); padding-right: 6px; }
.entete:hover, .libelle:hover { background: var(--g-absent); color: var(--g-texte); }
.inerte { cursor: default; }
.inerte:hover { background: none; }
.case {
  height: var(--g-hauteur);
  border: none; padding: 0; margin: 0;
  border-radius: 3px;
  background: var(--g-absent);
  cursor: pointer;
  transition: background-color 60ms;
}
.case.on { background: var(--g-present); }
.case:hover { box-shadow: inset 0 0 0 2px rgba(39, 41, 50, 0.35); }
.case:focus-visible, .entete:focus-visible, .libelle:focus-visible {
  outline: 2px solid var(--st-primary-color); outline-offset: 1px;
}
.legende { font-family: var(--st-font); font-size: 12px; color: var(--st-text-color); margin-bottom: 6px;
            display: flex; flex-wrap: wrap; gap: 4px 14px; align-items: center; }
.legende i { display: inline-block; width: 12px; height: 12px; border-radius: 3px; vertical-align: -2px;
             margin-right: 5px; }
.legende .aide { color: var(--st-text-color); opacity: 0.7; }
.total { color: var(--g-doux); padding-left: 6px; white-space: nowrap; text-align: right; }
"""

_JS = """
const ETATS = new WeakMap()

function egal(a, b) { return JSON.stringify(a) === JSON.stringify(b) }

export default function (component) {
  const { data, parentElement, setTriggerValue } = component
  const racine = parentElement.querySelector(".grille")
  if (!racine || !data) return

  let etat = ETATS.get(parentElement)
  if (!etat) {
    etat = { valeurs: null, structure: null, peinture: null, envoye: null, envoyeA: 0, cases: [] }
    ETATS.set(parentElement, etat)
    const fin = () => {
      if (etat.peinture === null) return
      etat.peinture = null
      etat.envoyer()
    }
    const survol = (e) => {
      if (etat.peinture === null) return
      const source = parentElement.elementFromPoint ? parentElement : document
      const el = source.elementFromPoint(e.clientX, e.clientY)
      if (el && el.classList && el.classList.contains("case")) etat.peindreJusque(el)
    }
    racine.addEventListener("pointermove", survol)
    window.addEventListener("pointerup", fin)
    window.addEventListener("pointercancel", fin)
    etat.nettoyer = () => {
      racine.removeEventListener("pointermove", survol)
      window.removeEventListener("pointerup", fin)
      window.removeEventListener("pointercancel", fin)
    }
  }

  function envoyer() {
    etat.envoye = etat.valeurs.map((l) => l.slice())
    etat.envoyeA = Date.now()
    setTriggerValue("valeurs", etat.envoye)
  }

  function afficher(btn) {
    const v = etat.valeurs[+btn.dataset.l][+btn.dataset.c]
    btn.classList.toggle("on", v)
    btn.setAttribute("aria-pressed", v ? "true" : "false")
    btn.title = btn.dataset.titre + " · " + (v ? data.mot_vrai : data.mot_faux)
  }

  function totaux() {
    if (!data.totaux) return
    racine.querySelectorAll(".total").forEach((el) => {
      const n = etat.valeurs[+el.dataset.l].filter(Boolean).length
      el.textContent = n + " " + data.unite_total
    })
  }

  function peindre(btn, v) {
    const l = +btn.dataset.l, c = +btn.dataset.c
    if (etat.valeurs[l][c] === v) return
    etat.valeurs[l][c] = v
    afficher(btn)
    totaux()
  }
  function peindreJusque(btn) {          // souris rapide : on peint aussi les cases sautées depuis la précédente
    const l1 = +btn.dataset.l, c1 = +btn.dataset.c
    const [l0, c0] = etat.derniere || [l1, c1]
    const pas = Math.max(Math.abs(l1 - l0), Math.abs(c1 - c0), 1)
    for (let i = 1; i <= pas; i++) {
      const l = Math.round(l0 + (l1 - l0) * i / pas), c = Math.round(c0 + (c1 - c0) * i / pas)
      peindre(etat.cases[l * etat.nbC + c], etat.peinture)
    }
    etat.derniere = [l1, c1]
  }
  etat.peindreJusque = peindreJusque
  etat.envoyer = envoyer
  etat.peindre = peindre
  etat.regler = regler

  function regler(positions) {          // ligne ou colonne entière : cochée si elle ne l'était pas toute
    const v = !positions.every(([l, c]) => etat.valeurs[l][c])
    positions.forEach(([l, c]) => { etat.valeurs[l][c] = v })
    etat.cases.forEach(afficher)
    totaux()
    envoyer()
  }

  // --- Données reçues de Python : ignorées tant qu'un geste envoyé n'est pas revenu (sauf après 3 s) ---
  const attente = etat.envoye !== null && !egal(data.valeurs, etat.envoye) && Date.now() - etat.envoyeA < 3000
  if (egal(data.valeurs, etat.envoye)) etat.envoye = null
  if (!attente && etat.peinture === null) etat.valeurs = data.valeurs.map((l) => l.slice())

  const legende = parentElement.querySelector(".legende")
  if (legende) {
    legende.hidden = !data.legende
    if (data.legende) {
      legende.replaceChildren()
      const puce = (couleur, texte) => {
        const s = document.createElement("span")
        const i = document.createElement("i")
        i.style.background = couleur
        s.append(i, texte)
        legende.appendChild(s)
      }
      puce(data.couleurs.present, data.legende_vrai)
      puce(data.couleurs.absent, data.legende_faux)
      const aide = document.createElement("span")
      aide.className = "aide"
      aide.textContent = data.legende
      legende.appendChild(aide)
    }
  }

  const nbC = data.colonnes.length
  etat.nbC = nbC
  racine.style.setProperty("--g-present", data.couleurs.present)
  racine.style.setProperty("--g-absent", data.couleurs.absent)
  racine.style.setProperty("--g-texte", data.couleurs.texte)
  racine.style.setProperty("--g-doux", data.couleurs.doux)
  racine.style.setProperty("--g-trait", data.couleurs.trait)
  racine.style.setProperty("--g-hauteur", data.hauteur + "px")
  racine.style.gridTemplateColumns = "max-content repeat(" + nbC + ", minmax(0, 1fr))" + (data.totaux ? " max-content" : "")
  racine.setAttribute("aria-label", data.titre)

  // --- Construction (seulement si la forme ou les libellés changent) ---
  const structure = JSON.stringify([data.lignes, data.colonnes, data.groupes, data.titres, data.totaux])
  if (structure !== etat.structure) {
    etat.structure = structure
    racine.replaceChildren()
    etat.cases = []
    const ajouter = (el) => { racine.appendChild(el); return el }
    const vide = () => ajouter(document.createElement("span"))

    if (data.groupes.length) {                               // ligne des groupes (mois)
      vide()
      data.groupes.forEach(([texte, debut, fin]) => {
        const g = ajouter(document.createElement("span"))
        g.className = "groupe"
        g.textContent = texte
        g.style.gridColumn = (debut + 2) + " / " + (fin + 2)
      })
      if (data.totaux) vide()
    }

    vide()                                                     // ligne des en-têtes de colonnes
    data.colonnes.forEach((texte, c) => {
      const b = ajouter(document.createElement("button"))
      b.type = "button"
      b.className = "entete" + (data.colonnes_cliquables ? "" : " inerte")
      b.textContent = texte
      if (data.colonnes_cliquables) {
        b.title = data.aide_colonne.replace("{}", data.noms_colonnes[c])
        b.onclick = () => etat.regler(data.lignes.map((_, l) => [l, c]))
      } else {
        b.tabIndex = -1
      }
    })
    if (data.totaux) vide()

    data.lignes.forEach((texte, l) => {
      const lib = ajouter(document.createElement("button"))
      lib.type = "button"
      lib.className = "libelle" + (data.lignes_cliquables ? "" : " inerte")
      lib.textContent = texte
      if (data.lignes_cliquables) {
        lib.title = data.aide_ligne.replace("{}", texte)
        lib.onclick = () => etat.regler(data.colonnes.map((_, c) => [l, c]))
      } else {
        lib.tabIndex = -1
      }
      for (let c = 0; c < nbC; c++) {
        const b = ajouter(document.createElement("button"))
        b.type = "button"
        b.className = "case"
        b.dataset.l = l
        b.dataset.c = c
        b.dataset.titre = data.titres[l][c]
        b.onpointerdown = (e) => {
          if (e.button !== 0) return
          e.preventDefault()
          etat.peinture = !etat.valeurs[l][c]
          etat.derniere = [l, c]
          etat.peindre(b, etat.peinture)
        }
        b.onclick = (e) => {                                   // clavier (Entrée / Espace) : e.detail = 0
          if (e.detail !== 0) return
          etat.peindre(b, !etat.valeurs[l][c])
          etat.envoyer()
        }
        etat.cases.push(b)
      }
      if (data.totaux) {
        const t = ajouter(document.createElement("span"))
        t.className = "total"
        t.dataset.l = l
      }
    })
  }

  etat.cases.forEach(afficher)
  totaux()
  return etat.nettoyer
}
"""

_COMPOSANT = st.components.v2.component("grille_cliquable", html=_HTML, css=_CSS, js=_JS)


# ============================================================
# API
# ============================================================

def grille_cliquable(valeurs, *, key: str, on_change: Callable[[], None], titre: str, lignes, colonnes,
                     titres, noms_colonnes=None, groupes=(), totaux=False, unite_total="h",
                     lignes_cliquables=True, colonnes_cliquables=True, mot_vrai="présent", mot_faux="absent",
                     aide_ligne="Tout le {} : cocher / décocher", aide_colonne="{} : cocher / décocher",
                     legende="", legende_vrai="présent", legende_faux="absent"):
    """
    Affiche la grille. `valeurs` : liste de lignes de booléens (True = présent, en vert).
    `titres` : infobulle de chaque case. `groupes` : [(texte, première colonne, colonne après la dernière)]
    affichés au-dessus des en-têtes (les mois). `legende` : phrase d'aide après les deux pastilles (vide = pas de légende). À chaque geste, `on_change` est appelé ; le nouveau tableau
    se lit avec `valeurs_envoyees(key)`.
    """
    data = {
        "titre": titre, "valeurs": [[bool(v) for v in ligne] for ligne in valeurs],
        "lignes": list(lignes), "colonnes": list(colonnes), "titres": [list(t) for t in titres],
        "noms_colonnes": list(noms_colonnes or colonnes), "groupes": [list(g) for g in groupes],
        "totaux": totaux, "unite_total": unite_total,
        "lignes_cliquables": lignes_cliquables, "colonnes_cliquables": colonnes_cliquables,
        "mot_vrai": mot_vrai, "mot_faux": mot_faux, "aide_ligne": aide_ligne, "aide_colonne": aide_colonne,
        "legende": legende, "legende_vrai": legende_vrai, "legende_faux": legende_faux,
        "hauteur": HAUTEUR_CASE,
        "couleurs": {"present": COULEUR_PRESENT, "absent": COULEUR_ABSENT, "texte": GRIS, "doux": GRIS_DOUX,
                     "trait": TRAIT},
    }
    return _COMPOSANT(key=key, data=data, on_valeurs_change=on_change, width="stretch")


def valeurs_envoyees(key: str):
    """Tableau renvoyé par le dernier geste (dans le rappel `on_change`), ou None."""
    resultat = st.session_state.get(key)
    return None if resultat is None else resultat.get("valeurs") if isinstance(resultat, dict) \
        else getattr(resultat, "valeurs", None)
