"""
============================================================
 EXPORT — copier-coller, CSV et Excel (onglet ④ Exporter)
============================================================
 - Copier-coller : indicateurs arrondis comme à l'écran, en tableau
   (tabulations, pour Excel / Word) ou en texte aligné (mail).
 - CSV « Excel français » : séparateur « ; », virgule décimale,
   UTF-8 avec BOM ; indicateurs en tête (lignes « # ») puis les
   8 760 heures : id, date, heure, puis pour chaque fichier T, seuil,
   DH et occupé (1 = occupé, 0 = absent).
 - Excel .xlsx : une feuille par contenu + hypothèses et réglage.
 Valeurs horaires en pleine précision (CSV et Excel), indicateurs
 du CSV au millième ; version, réglage et sources toujours inscrits,
 pour rester traçable.
 La colonne « heure » est l'heure affichée (UTC + 2 toute l'année
 pour un fichier en UTC) ; « occupé » suit l'heure légale de calcul
 (UTC + 1 l'hiver), comme les DH.
============================================================
"""

import io
from dataclasses import dataclass

import numpy as np
import pandas as pd

from config.reglages import VERSION

# ============================================================
# PARAMÈTRES
# ============================================================
SEPARATEUR_CSV = ";"
DECIMALE_CSV = ","
ENCODAGE_CSV = "utf-8-sig"              # BOM : Excel lit correctement les accents
DECIMALES_CSV_HORAIRE = None            # CSV horaire : pas d'arrondi. None → pandas écrit la représentation la plus
                                        # courte qui redonne exactement le flottant (18,9798757918261), sans bruit
DECIMALES_CSV_INDICATEURS = 3           # CSV, indicateurs : au millième, sans zéros inutiles (839,145 · 218)
COLONNE_ID = "id"                       # numéro de ligne de l'export horaire (identifiant stable : tris, jointures)
PREFIXE_T_EXTERIEURE = "T extérieure"    # fichier intérieur : colonne de sa température extérieure de référence
PREFIXE_RELEVEMENT = "relèvement brasseurs"   # fichier intérieur avec brasseurs : relèvement du seuil (0.9.24)
PREMIER_ID = 1
ANNEE_COMMUNE = 2018                    # deux fichiers : dates ramenées sur une même année
UNITES_SANS_PARENTHESE = {"nuits"}      # « Nuits ≥ 24 °C » se lit sans « (nuits) »
COLONNE_INDICATEUR = "Indicateur"
COLONNE_ECART = "Écart"


@dataclass
class FichierExport:
    """Un fichier à exporter : son nom, son analyse et ses indicateurs [(définition, Resultat)]."""
    nom: str
    analyse: object
    resultats: list

    @property
    def source(self) -> str:
        return self.analyse.serie.meta.get("source", "")


# ============================================================
# OUTILS
# ============================================================

def libelle(d: dict, hyp: dict, remplacer) -> str:
    """« DH (°C.h) », « Heures > 28 °C (h) », « Nuits ≥ 24 °C »."""
    texte = remplacer(d["libelle"], hyp)
    return texte if d["unite"] in UNITES_SANS_PARENTHESE else f"{texte} ({d['unite']})"


def _nombre(v, decimales: int, milliers: bool) -> str:
    """Virgule décimale ; espace des milliers seulement pour la lecture (pas pour Excel)."""
    if v is None:
        return "—"
    texte = f"{v:,.{decimales}f}" if milliers else f"{v:.{decimales}f}"
    return texte.replace(",", " ").replace(".", ",")


def _ecart(va, vb, decimales: int, milliers: bool) -> str:
    if va is None or vb is None:
        return "—"
    e = round(vb, decimales) - round(va, decimales)
    signe = "+" if e > 0 else "−" if e < 0 else ""
    return signe + _nombre(abs(e), decimales, milliers)


def _sources(fichiers) -> str:
    return " · ".join(dict.fromkeys(f.source for f in fichiers if f.source))


# ============================================================
# 1. COPIER-COLLER
# ============================================================

def tableau_copier(fichiers, hyp, remplacer, noms=True, ecart=True) -> list:
    """Lignes [[cellule, …], …] des indicateurs, valeurs arrondies comme à l'écran."""
    avec_ecart = ecart and len(fichiers) == 2
    lignes = []
    if noms:
        lignes.append([COLONNE_INDICATEUR] + [f.nom for f in fichiers] + ([COLONNE_ECART] if avec_ecart else []))
    for rangs in zip(*(f.resultats for f in fichiers)):
        d = rangs[0][0]
        dec = int(d.get("decimales", 0) or 0)
        valeurs = [r.valeur for _, r in rangs]
        lignes.append([libelle(d, hyp, remplacer)] + [_nombre(v, dec, milliers=False) for v in valeurs]
                      + ([_ecart(valeurs[0], valeurs[1], dec, milliers=False)] if avec_ecart else []))
    return lignes


def texte_copier(fichiers, hyp, remplacer, format_="tableau", noms=True, ecart=True, texte_reglage=None) -> str:
    """
    format_ = « tableau » : cellules séparées par des tabulations (collage direct dans Excel ou Word) ;
              « texte »   : colonnes alignées par des espaces (mail).
    texte_reglage : si donné, ligne de réglage en tête et ligne de source en pied.
    """
    lignes = tableau_copier(fichiers, hyp, remplacer, noms, ecart)
    if format_ == "tableau":
        corps = ["\t".join(l) for l in lignes]
    else:
        largeurs = [max(len(l[k]) for l in lignes) for k in range(len(lignes[0]))]
        corps = ["  ".join(c.ljust(largeurs[k]) if k == 0 else c.rjust(largeurs[k]) for k, c in enumerate(l)).rstrip()
                 for l in lignes]
    if texte_reglage:
        corps = [f"Météo et Chaleur v{VERSION} · {texte_reglage}"] + corps
        if _sources(fichiers):
            corps.append(f"Source : {_sources(fichiers)}")
    return "\n".join(corps)


# ============================================================
# 2. DONNÉES HORAIRES
# ============================================================

def _date_commune(horodatage: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Même année pour tous (29 février écarté) : sert à mettre deux fichiers côte à côte."""
    garde = ~((horodatage.month == 2) & (horodatage.day == 29))
    h = horodatage[garde]
    return pd.DatetimeIndex(pd.to_datetime(dict(year=ANNEE_COMMUNE, month=h.month, day=h.day, hour=h.hour))), garde


def tableau_horaire(fichiers) -> pd.DataFrame:
    """
    Une ligne par heure : id (1 à N), date, heure, puis pour chaque fichier T, seuil, DH et occupé (1 / 0).
    Fichier intérieur (0.9.22) : colonne « T extérieure » après T (fichier météo de référence, correction comprise) ;
    avec brasseurs d'air (0.9.24) : colonne « relèvement brasseurs » après le seuil (seuil = limite corrigée).
    Un fichier : sa propre date (avec l'année pour un relevé). Deux fichiers : dates ramenées
    sur une même année et alignées (un relevé court n'occupe que ses jours ; ses autres lignes restent vides).
    « occupé » : une colonne par fichier, car l'occupation dépend des jours de la semaine propres à chaque
    fichier ; c'est le masque exact passé au calcul des DH (Analyse.occupe), semaines d'absence comprises.
    """
    blocs, colonnes_occupe = [], []
    for f in fichiers:
        a = f.analyse
        horo, garde = _date_commune(a.serie.horodatage) if len(fichiers) > 1 else (a.serie.horodatage,
                                                                                   np.ones(len(a.serie.t), bool))
        col_occupe = f"occupé {f.nom}"
        colonnes_occupe.append(col_occupe)
        colonnes = {f"T {f.nom} (°C)": a.serie.t[garde]}
        if a.serie.exterieur:                                  # fichier intérieur : température extérieure de référence
            colonnes[f"{PREFIXE_T_EXTERIEURE} {f.nom} (°C)"] = a.serie.exterieur["t"][garde]
        colonnes[f"seuil {f.nom} (°C)"] = a.seuil[garde]
        if a.relevement is not None:                           # brasseurs d'air : relèvement compris dans le seuil
            colonnes[f"{PREFIXE_RELEVEMENT} {f.nom} (°C)"] = a.relevement[garde]
        colonnes.update({f"DH {f.nom} (°C.h)": a.dh_h[garde], col_occupe: a.occupe[garde].astype(int)})
        blocs.append(pd.DataFrame(colonnes, index=horo))
    df = pd.concat(blocs, axis=1, sort=True)
    df[colonnes_occupe] = df[colonnes_occupe].astype("Int64")      # 1 / 0, cellule vide hors d'un relevé court
    seul_annee_type = len(fichiers) == 1 and fichiers[0].analyse.serie.meta.get("periode", "").startswith("année type")
    format_date = "%d/%m" if (len(fichiers) > 1 or seul_annee_type) else "%d/%m/%Y"
    df.insert(0, "heure", df.index.hour)
    df.insert(0, "date", df.index.strftime(format_date))
    df = df.reset_index(drop=True)
    df.insert(0, COLONNE_ID, np.arange(PREMIER_ID, len(df) + PREMIER_ID, dtype=np.int64))   # une seule colonne
    return df


def tableau_indicateurs(fichiers, hyp, remplacer) -> pd.DataFrame:
    """Indicateurs, valeurs exactes : une colonne par fichier (+ écart pour deux fichiers)."""
    lignes = []
    for rangs in zip(*(f.resultats for f in fichiers)):
        d = rangs[0][0]
        ligne = {COLONNE_INDICATEUR: libelle(d, hyp, remplacer)}
        ligne.update({f.nom: r.valeur for f, (_, r) in zip(fichiers, rangs)})
        if len(fichiers) == 2:
            va, vb = (r.valeur for _, r in rangs)
            ligne[f"{COLONNE_ECART} ({fichiers[1].nom} − {fichiers[0].nom})"] = None if va is None or vb is None else vb - va
        lignes.append(ligne)
    return pd.DataFrame(lignes)


# ============================================================
# 3. FICHIERS À TÉLÉCHARGER
# ============================================================

def _valeur_csv(v) -> str:
    """Cellule de CSV : vide si absente, virgule décimale pour les nombres."""
    if v is None or (isinstance(v, (float, np.floating)) and np.isnan(v)):
        return ""
    if isinstance(v, (int, float, np.integer, np.floating)):
        texte = f"{float(v):.{DECIMALES_CSV_INDICATEURS}f}".rstrip("0").rstrip(".")     # 839,145 · 218 · 150,555
        return (texte if texte not in ("-0", "") else "0").replace(".", DECIMALE_CSV)
    return str(v)


def csv_export(fichiers, hyp, remplacer, texte_reglage, avec_indicateurs=True, avec_horaire=True) -> bytes:
    """CSV « Excel français ». Avec les deux contenus : indicateurs en tête (lignes « # »), puis l'horaire."""
    tete = [f"# Météo et Chaleur v{VERSION} · {texte_reglage}"]
    if _sources(fichiers):
        tete.append(f"# Source : {_sources(fichiers)}")
    texte = ""
    if avec_indicateurs:
        ind = tableau_indicateurs(fichiers, hyp, remplacer)
        prefixe = "# " if avec_horaire else ""
        lignes = [SEPARATEUR_CSV.join(ind.columns)] + [SEPARATEUR_CSV.join(_valeur_csv(v) for v in r)
                                                         for r in ind.itertuples(index=False)]
        tete += [prefixe + l for l in lignes] if avec_horaire else []
        texte = "" if avec_horaire else "\n".join(lignes) + "\n"
    if avec_horaire:
        format_horaire = None if DECIMALES_CSV_HORAIRE is None else f"%.{DECIMALES_CSV_HORAIRE}f"
        texte = tableau_horaire(fichiers).to_csv(sep=SEPARATEUR_CSV, decimal=DECIMALE_CSV, index=False,
                                                 float_format=format_horaire)
    return ("\n".join(tete) + "\n" + texte).encode(ENCODAGE_CSV)


def excel_export(fichiers, hyp, remplacer, reglage, texte_reglage, avec_indicateurs=True, avec_horaire=True) -> bytes:
    """Classeur : indicateurs, horaire, hypothèses, réglage et fichiers (valeurs exactes)."""
    tampon = io.BytesIO()
    with pd.ExcelWriter(tampon, engine="openpyxl") as xl:
        if avec_indicateurs:
            tableau_indicateurs(fichiers, hyp, remplacer).to_excel(xl, sheet_name="indicateurs", index=False)
        if avec_horaire:
            tableau_horaire(fichiers).to_excel(xl, sheet_name="horaire", index=False)
        pd.DataFrame(list(hyp.values())).to_excel(xl, sheet_name="hypotheses", index=False)
        infos = [("outil", f"Météo et Chaleur v{VERSION}"), ("réglage", texte_reglage),
                 ("indicateurs (ordre)", ", ".join(d["id"] for d in reglage.get("indicateurs", [])))]
        for n, f in enumerate(fichiers, 1):
            infos += [(f"fichier {n}", f.nom), (f"fichier {n} · méthode DH", f.analyse.methode_effective),
                      (f"fichier {n} · source", f.source)]
            if f.analyse.serie.exterieur:                      # fichier intérieur
                e = f.analyse.serie.exterieur
                infos += [(f"fichier {n} · nature", "intérieur, température " + f.analyse.serie.meta.get("temperature", "")),
                          (f"fichier {n} · température extérieure", e["libelle"]),
                          (f"fichier {n} · correction d'altitude (°C)", e["correction"]),
                          (f"fichier {n} · brasseurs d'air", (f.analyse.serie.brasseurs or {}).get("texte", "aucun"))]
        pd.DataFrame(infos, columns=["clé", "valeur"]).to_excel(xl, sheet_name="reglage_et_fichiers", index=False)
    return tampon.getvalue()


def nom_de_fichier(fichiers, extension: str) -> str:
    """meteo_et_chaleur_H1a-th-d_H3-th-d_v0.9.2.csv"""
    morceaux = [f.analyse.serie.id.replace("_", "-") for f in fichiers]
    return f"meteo_et_chaleur_{'_'.join(morceaux)}_v{VERSION}.{extension}"
