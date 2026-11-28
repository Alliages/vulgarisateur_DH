"""
============================================================
 SÉRIE MÉTÉO — chargement, contrôle, heure légale
============================================================
 Une SerieMeteo est une température fichier horaire avec :
   - ses horodatages AFFICHÉS : heure légale d'été (UTC + 2) toute
     l'année pour un fichier en UTC, base continue de 8 760 h sans
     heure manquante ni doublée (graphiques, export, alignement) ;
   - son HEURE LÉGALE DE CALCUL (0.9.20) : UTC + 1 l'hiver, UTC + 2
     l'été (`horodatage_legal`). Toutes les définitions jour / nuit /
     occupation / journées s'y appliquent. Année type : heure d'été
     du jour 80 au jour 293 (convention Th-BCE constatée sur le
     scénario d'occupation d'un moteur Th-BCE) ; relevé daté en UTC :
     heure légale française réelle (Europe/Paris) ;
   - le décalage UTC → légal (pour la méthode RE2020) ;
   - ses métadonnées (zone, type, station, source…) ;
   - sa NATURE (0.9.22) : « météo » (température extérieure) ou
     « intérieur » (température d'un logement). Un fichier intérieur
     porte la température extérieure de référence qui fixe son seuil
     de DH (`exterieur`, rattachée par calcul/interieur.py) ;
   - fichier intérieur (0.9.24) : colonnes facultatives repérées par
     leur nom (`composantes`) : température d'air (« air »), radiante
     (« rad »), limite de confort corrigée (« corr ») ; et ses
     brasseurs d'air (`brasseurs`, calcul/brasseurs.py).
 Formats lus :
   « annee_type » : heure;T  (0 → 8759, UTC, fichiers RE2020)
   « date_heure » : date;heure;T  (relevé, heure légale)
   « une colonne » : T seul, 8 760 ou 8 784 valeurs (année type, 0.9.25)
============================================================
"""

import io
import os
import re
from dataclasses import dataclass, field
from functools import cached_property

import numpy as np
import pandas as pd

from calcul.dh_re2020 import temperature_operative
from calcul.hypotheses import RACINE, lire_csv

# ============================================================
# PARAMÈTRES
# ============================================================
CHEMIN_CATALOGUE = os.path.join(RACINE, "config", "catalogue_fichiers.csv")
ANNEE_TYPE = 2018                  # année non bissextile débutant un lundi (convention Th-BCE)
HEURES_PAR_JOUR = 24
# --- Heure légale de calcul (0.9.20) : valeurs par défaut, celles de config/hypotheses.csv sont passées par app.py ---
DECALAGE_HIVER = 1                 # heure légale d'hiver = UTC + 1
JOUR_DEBUT_HEURE_ETE = 80          # année type : heure d'été du jour 80 (21 mars, 0h UTC)…
JOUR_FIN_HEURE_ETE = 293           # … au jour 293 inclus (retour à l'heure d'hiver le 21 octobre, 0h UTC)
FUSEAU_FRANCE = "Europe/Paris"     # relevé daté en UTC : heure légale française réelle
# --- Nature d'un fichier importé (0.9.22) ---
NATURE_METEO, NATURE_INTERIEUR = "météo", "intérieur"
TEMPERATURE_OPERATIVE, TEMPERATURE_AIR = "opérative", "air"
MOT_RADIANTE = "rad"               # colonne de température radiante : son nom contient « rad » (Trad, T radiante…)
MOT_AIR = "air"                    # fichier en opérative : colonne d'air facultative (Tair) (0.9.24)
MOT_LIMITE_CORRIGEE = "corr"       # limite de confort corrigée d'un moteur (Tlim_corr, limite corrigée) (0.9.24)
PERIODE_ANNEE_TYPE = "année type"
NB_HEURES_ANNEE = (8760, 8784)
T_MIN_PLAUSIBLE, T_MAX_PLAUSIBLE = -40.0, 55.0
LONGUEUR_NOM_MAX = 80              # nom d'un fichier importé (affiché dans les titres et les boutons)
CARACTERES_INTERDITS = re.compile(r"[<>\[\]{}`*#|:\\]")   # balises, mise en forme Markdown et couleurs Streamlit (:red[…])
AVERTISSEMENT_JOUR_MOIS = "Dates lues au format jour/mois/année (format français)."
COLONNE_UNIQUE = "t"               # nom donné à la colonne d'un fichier à une colonne sans en-tête (0.9.25)
AVERTISSEMENT_UNE_COLONNE = ("Une seule colonne, sans heure : lue comme une année type, heure 0 = 1er janvier "
                             "0h (base horaire choisie à l'ouverture).")


@dataclass
class SerieMeteo:
    id: str
    libelle: str
    t: np.ndarray                        # températures (°C), pas horaire
    horodatage: pd.DatetimeIndex         # heure légale
    decalage_utc: int = 0                # heures à ajouter à l'indice pour passer à `horodatage` (UTC + 2)
    annee_complete: bool = False
    meta: dict = field(default_factory=dict)
    avertissements: list = field(default_factory=list)
    correction_hiver: np.ndarray | None = None   # heures à ajouter à `horodatage` pour l'heure légale de calcul
                                                 # (−1 l'hiver pour un fichier en UTC, 0 sinon) ; None = aucune
    nature: str = NATURE_METEO                   # « météo » ou « intérieur » (0.9.22)
    exterieur: dict | None = None                # fichier intérieur : température extérieure de référence alignée
                                                 # (calcul/interieur.py, rattacher_exterieur)
    composantes: dict = field(default_factory=dict)   # fichier intérieur : « air », « radiante », « limite_corrigee »
                                                      # (°C, mêmes heures que t) lues dans le fichier (0.9.24)
    brasseurs: dict | None = None                # fichier intérieur : brasseurs d'air (calcul/brasseurs.py, 0.9.24)

    @property
    def est_interieur(self) -> bool:
        return self.nature == NATURE_INTERIEUR

    @cached_property
    def horodatage_legal(self) -> pd.DatetimeIndex:
        """Heure légale de calcul : UTC + 1 l'hiver, UTC + 2 l'été (une heure manque en mars, une est doublée en octobre)."""
        if self.correction_hiver is None or not np.any(self.correction_hiver):
            return self.horodatage
        return self.horodatage + pd.to_timedelta(self.correction_hiver, unit="h")

    @property
    def decalage_legal(self):
        """Décalage indice → heure légale de calcul, heure par heure (pour calculer_dh), ou un entier."""
        if self.correction_hiver is None or not np.any(self.correction_hiver):
            return self.decalage_utc
        return self.decalage_utc + self.correction_hiver

    @property
    def heure_legale(self):
        return self.horodatage_legal.hour.to_numpy()

    @property
    def jour_semaine(self):
        return self.horodatage_legal.day_of_week.to_numpy()

    @property
    def jour_annee(self):
        return self.horodatage_legal.day_of_year.to_numpy()      # 1 = 1er janvier


# ============================================================
# LECTURE
# ============================================================

def _nombres(colonne: pd.Series) -> np.ndarray:
    """Températures (virgule ou point décimal) ; cellule vide = trou (comblé ensuite), texte = erreur claire."""
    texte = colonne.astype("string").str.strip().str.replace(",", ".", regex=False)
    valeurs = pd.to_numeric(texte, errors="coerce")
    illisibles = valeurs.isna() & texte.notna() & (texte != "")
    if illisibles.any():
        ligne = int(np.flatnonzero(illisibles.to_numpy())[0])
        raise ValueError(f"Température illisible ligne {ligne + 2} : « {colonne.iloc[ligne]} » (nombre attendu).")
    return valeurs.to_numpy(dtype=float)


def _dates(texte: pd.Series, avertissements: list) -> pd.DatetimeIndex:
    """
    Dates au format ISO (2026-06-01) d'abord, sinon au format français jour/mois/année (01/06/2026), signalé.
    Un format inconnu ou des dates invalides donnent une erreur en français.
    """
    texte = texte.astype(str).str.strip()
    try:
        return pd.DatetimeIndex(pd.to_datetime(texte, format="ISO8601"))
    except (ValueError, TypeError):
        pass
    try:
        dates = pd.DatetimeIndex(pd.to_datetime(texte, dayfirst=True))
    except (ValueError, TypeError) as e:
        raise ValueError(f"Dates illisibles (ex. « {texte.iloc[0]} ») : formats acceptés 2026-06-01 ou "
                         f"01/06/2026, avec l'heure en 14:00.") from e
    avertissements.append(AVERTISSEMENT_JOUR_MOIS)
    return dates


def _controler(t, avertissements, trou_max=3):
    """Plausibilité + comblement des petits trous (≤ trou_max h)."""
    t = np.asarray(t, dtype=float)
    hors = (t < T_MIN_PLAUSIBLE) | (t > T_MAX_PLAUSIBLE)
    if hors.any():
        raise ValueError(f"{int(hors.sum())} valeurs hors de la plage plausible ({T_MIN_PLAUSIBLE} / {T_MAX_PLAUSIBLE} °C).")
    trous = np.isnan(t)
    if trous.any():
        s = pd.Series(t)
        longueur_max = s.isna().astype(int).groupby(s.notna().cumsum()).sum().max()
        if longueur_max > trou_max:
            raise ValueError(f"Trou de {longueur_max} h : au-delà de {trou_max} h, la série est refusée.")
        t = s.interpolate(limit_direction="both").to_numpy()
        avertissements.append(f"{int(trous.sum())} heures manquantes comblées par interpolation.")
    return t


def lire_tableau(df: pd.DataFrame, base_horaire: str = "légale", decalage_ete: int = 2, trou_max: int = 3):
    """
    Interprète un tableau déjà lu (colonnes heure;T ou date;heure;T ou horodatage;T).
    Retourne (t, horodatage légal, décalage, année complète, avertissements).
    """
    avertissements = []
    cols = [str(c).strip().lower() for c in df.columns]
    df.columns = cols
    if len(cols) < 2:
        raise ValueError("Le fichier doit avoir au moins deux colonnes (heure;T, date;heure;T ou horodatage;T), "
                         "séparées par « ; » ou « , ».")
    # Lignes entièrement vides (« ; » exportés par Excel sous les données) : ignorées avant tout comptage.
    vides = df.apply(lambda c: c.isna() | (c.astype("string").str.strip() == "")).all(axis=1)
    if vides.any():
        df = df.loc[~vides].reset_index(drop=True)
        avertissements.append(f"{int(vides.sum()):,} lignes vides ignorées.".replace(",", " "))
    if "date" in cols and "heure" in cols:                        # relevé date;heure;T
        horo = _dates(df["date"].astype(str) + " " + df["heure"].astype(str), avertissements)
        t = _nombres(df[cols[-1]])
    elif cols[0] in ("heure", "h"):                                # année type heure;T
        if len(df) not in NB_HEURES_ANNEE:
            raise ValueError(f"Format heure;T : 8 760 ou 8 784 lignes attendues (une année), {len(df)} trouvées. "
                             "Pour une période courte, utiliser date;heure;T.")
        t = _nombres(df[cols[1]])
        horo = None
    else:                                                          # horodatage;T
        horo = _dates(df[cols[0]], avertissements)
        t = _nombres(df[cols[1]])
    t = _controler(t, avertissements, trou_max)

    if horo is None:                                               # année type en UTC
        decalage = decalage_ete if base_horaire == "UTC" else 0
        horo = pd.date_range(f"{ANNEE_TYPE}-01-01", periods=len(t), freq="h") + pd.Timedelta(hours=decalage)
        return t, horo, decalage, True, avertissements
    ordre = np.argsort(horo.to_numpy())
    horo, t = pd.DatetimeIndex(horo[ordre]), t[ordre]
    if base_horaire == "UTC":
        horo = horo + pd.Timedelta(hours=decalage_ete)
    return t, horo, 0, len(t) in NB_HEURES_ANNEE, avertissements


def correction_heure_hiver(horodatage: pd.DatetimeIndex, base_horaire: str, annee_type: bool, decalage_ete: int,
                           regle=None):
    """
    Heures à ajouter à `horodatage` (UTC + decalage_ete) pour obtenir l'heure légale de calcul, ou None.
    Fichier en heure légale : None (déjà juste). Année type en UTC : heure d'hiver hors des jours d'été,
    regle = (décalage d'hiver, premier jour d'été, dernier jour d'été), jours comptés en UTC (1 = 1er janvier).
    Relevé daté en UTC : heure légale française réelle (changements d'heure officiels).
    """
    if base_horaire != "UTC":
        return None
    decalage_hiver, debut_ete, fin_ete = regle or (DECALAGE_HIVER, JOUR_DEBUT_HEURE_ETE, JOUR_FIN_HEURE_ETE)
    if annee_type:
        jour = np.arange(len(horodatage)) // HEURES_PAR_JOUR + 1
        ete = (jour >= debut_ete) & (jour <= fin_ete)
        return np.where(ete, 0, decalage_hiver - decalage_ete).astype(int)
    utc = horodatage - pd.Timedelta(hours=decalage_ete)
    legal = utc.tz_localize("UTC").tz_convert(FUSEAU_FRANCE).tz_localize(None)
    return np.asarray((legal - horodatage) // pd.Timedelta(hours=1), dtype=int)


def charger_catalogue() -> pd.DataFrame:
    return pd.DataFrame(lire_csv(CHEMIN_CATALOGUE))


def charger_serie(ligne: dict, decalage_ete: int = 2, regle_hiver=None) -> SerieMeteo:
    """Charge un fichier enregistré décrit par une ligne du catalogue. regle_hiver : voir correction_heure_hiver."""
    df = pd.read_csv(os.path.join(RACINE, ligne["chemin"]), sep=";", dtype=str)
    t, horo, decalage, complete, avert = lire_tableau(df, ligne["base_horaire"], decalage_ete)
    correction = correction_heure_hiver(horo, ligne["base_horaire"], decalage != 0, decalage_ete, regle_hiver)
    return SerieMeteo(ligne["id"], f"{ligne['zone']} · {ligne['libelle']}", t, horo, decalage, complete,
                      dict(ligne), avert, correction)


def colonnes_temps(colonnes: list) -> list:
    """Colonnes de temps d'un fichier importé (noms en minuscules) : date;heure, sinon la première colonne."""
    return ["date", "heure"] if "date" in colonnes and "heure" in colonnes else list(colonnes[:1])


def _est_nombre(texte: str) -> bool:
    try:
        float(texte.strip().replace(",", "."))
        return True
    except ValueError:
        return False


def lire_csv_importe(contenu: bytes) -> pd.DataFrame:
    """
    CSV importé en texte brut (séparateur « ; » ou « , » détecté) ; vide ou mal formé → ValueError en français.
    Une seule colonne (première ligne sans « ; » ni « , », avec ou sans en-tête) de 8 760 ou 8 784 valeurs :
    année type, colonne « heure » 0, 1, 2… ajoutée devant (0.9.25, sorties de moteur) ; df.attrs["heure_ajoutee"].
    """
    texte = contenu.decode("utf-8-sig", errors="replace")
    if not texte.strip():
        raise ValueError("Le fichier est vide.")
    premiere = texte.strip().splitlines()[0]
    if premiere.strip().lower() in ("heure", "h", "date", "horodatage"):     # le temps seul, sans température
        raise ValueError("Le fichier doit avoir au moins deux colonnes (heure;T, date;heure;T ou horodatage;T), "
                         "séparées par « ; » ou « , ».")
    if ";" not in premiere and "," not in premiere:                 # une seule colonne : rien à découper
        df = pd.read_csv(io.StringIO(texte), sep=";", dtype=str, header=None if _est_nombre(premiere) else 0,
                         names=[COLONNE_UNIQUE] if _est_nombre(premiere) else None)
        if len(df) not in NB_HEURES_ANNEE:
            raise ValueError(f"Une seule colonne : 8 760 ou 8 784 valeurs attendues (une année type), {len(df)} "
                             "trouvées. Pour une période courte, ajouter les colonnes date;heure.")
        df.insert(0, "heure", [str(i) for i in range(len(df))])
        df.attrs["heure_ajoutee"] = True
        return df
    sep = ";" if texte.count(";") >= texte.count(",") else ","
    try:
        return pd.read_csv(io.StringIO(texte), sep=sep, dtype=str)
    except pd.errors.ParserError as e:
        raise ValueError("Fichier CSV mal formé : le nombre de colonnes varie d'une ligne à l'autre.") from e


def _colonnes_interieur(df: pd.DataFrame, type_temperature: str, avertissements: list):
    """
    Fichier intérieur : (tableau temps + température, {composante : tableau temps + colonne}). Après les colonnes
    de temps (heure | date;heure | horodatage), les colonnes sont repérées par leur nom : « rad » = radiante,
    « corr » = limite de confort corrigée ; la première des autres est LA température du fichier ; en opérative,
    une autre colonne dont le nom contient « air » donne la température d'air. Le reste est ignoré, signalé.
    """
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    cols = list(df.columns)
    temps = colonnes_temps(cols)
    valeurs = [c for c in cols if c not in temps]
    trouvees = {}
    for cle, mot in (("radiante", MOT_RADIANTE), ("limite_corrigee", MOT_LIMITE_CORRIGEE)):
        c = next((c for c in valeurs if mot in c), None)
        if c is not None:
            trouvees[cle] = c
            valeurs.remove(c)
    if not valeurs:
        raise ValueError("Colonne de température introuvable : après l'heure, la première colonne doit être la "
                         "température du logement.")
    principale = valeurs.pop(0)
    if type_temperature == TEMPERATURE_OPERATIVE:
        c = next((c for c in valeurs if MOT_AIR in c), None)
        if c is not None:
            trouvees["air"] = c
            valeurs.remove(c)
    if valeurs:
        avertissements.append(f"Colonne(s) ignorée(s) : {', '.join(valeurs)}.")
    return df[temps + [principale]], {cle: df[temps + [c]] for cle, c in trouvees.items()}


def _lire_composante(df: pd.DataFrame, base_horaire, decalage_ete, trou_max) -> np.ndarray:
    """Une colonne facultative, lue comme la température (tri des dates, trous comblés) ; erreur avec son nom."""
    try:
        return lire_tableau(df, base_horaire, decalage_ete, trou_max)[0]
    except ValueError as e:
        raise ValueError(f"Colonne « {df.columns[-1]} » : {e}") from e


def lire_fichier_importe(contenu: bytes, nom: str, base_horaire: str, decalage_ete: int = 2,
                         trou_max: int = 3, regle_hiver=None, nature: str = NATURE_METEO,
                         type_temperature: str = TEMPERATURE_OPERATIVE) -> SerieMeteo:
    """
    Fichier importé dans la session (séparateur et décimale détectés). Erreur de format → ValueError en français.
    nature : « météo » ou « intérieur » ; type_temperature (intérieur) : « opérative » ou « air » (avec une colonne
    radiante facultative). La température extérieure d'un fichier intérieur est rattachée ensuite
    (calcul/interieur.py).
    """
    nom = nom_affichable(nom)
    df = lire_csv_importe(contenu)
    interieur = nature == NATURE_INTERIEUR
    annee_type = str(df.columns[0]).strip().lower() in ("heure", "h")
    avert_temperature, avert_colonnes, composantes = [], [], {}
    if df.attrs.get("heure_ajoutee"):
        avert_colonnes.append(AVERTISSEMENT_UNE_COLONNE)
    if interieur:
        df, tableaux = _colonnes_interieur(df, type_temperature, avert_colonnes)
        composantes = {cle: _lire_composante(d, base_horaire, decalage_ete, trou_max) for cle, d in tableaux.items()}
    t, horo, decalage, complete, avert = lire_tableau(df, base_horaire, decalage_ete, trou_max)
    if interieur and type_temperature == TEMPERATURE_AIR:      # air (+ radiante) → opérative, formule 371
        composantes["air"] = t
        if "radiante" in composantes:
            t = temperature_operative(t, composantes["radiante"])
            avert_temperature.append("Température opérative = moyenne de la température d'air et de la température "
                                     "radiante (colonne radiante du fichier).")
        else:
            avert_temperature.append("Pas de colonne de température radiante : la température d'air est utilisée "
                                     "comme température opérative.")
    if interieur:
        temperature = (TEMPERATURE_OPERATIVE if type_temperature != TEMPERATURE_AIR
                       else "air + radiante → opérative" if "radiante" in composantes else "air (≈ opérative)")
        meta = dict(zone="import", type="intérieur", libelle=nom, station="", periode=PERIODE_ANNEE_TYPE * annee_type,
                    base_horaire=base_horaire, source="fichier intérieur importé (session)", lien="",
                    temperature=temperature)
        libelle = f"Intérieur · {nom}"
    else:
        meta = dict(zone="import", type="importé", libelle=nom, station="", periode=PERIODE_ANNEE_TYPE * annee_type,
                    base_horaire=base_horaire, source="fichier importé (session)", lien="")
        libelle = f"Importé · {nom}"
    correction = correction_heure_hiver(horo, base_horaire, decalage != 0, decalage_ete, regle_hiver)
    return SerieMeteo(f"import_{nom}", libelle, t, horo, decalage, complete, meta,
                      avert_temperature + avert_colonnes + avert, correction, nature if interieur else NATURE_METEO,
                      composantes=composantes)


def nom_affichable(nom: str) -> str:
    """Nom d'un fichier importé sans chemin, ni balise, ni mise en forme, limité à LONGUEUR_NOM_MAX caractères."""
    propre = CARACTERES_INTERDITS.sub(" ", os.path.basename(str(nom)))
    propre = re.sub(r"\s+", " ", propre).strip()[:LONGUEUR_NOM_MAX]
    return propre or "fichier"


def serie_depuis_generateur(t, debut: str, libelle: str) -> SerieMeteo:
    """Journée / semaine créée (fichier C), en heure légale à partir de `debut`."""
    horo = pd.date_range(debut, periods=len(t), freq="h")
    meta = dict(zone="créé", type="créé", libelle=libelle, station="", periode="", base_horaire="légale",
                source="onglet Créer", lien="")
    return SerieMeteo("cree_C", f"C · {libelle}", np.asarray(t, float), horo, 0, False, meta, [])
