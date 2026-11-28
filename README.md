<div align="center">

<img src="interface/favicon.svg" alt="Logo" width="120">

[![Tests](https://github.com/Alliages/vulgarisateur_DH/actions/workflows/tests.yml/badge.svg)](https://github.com/Alliages/vulgarisateur_DH/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776ab.svg)](requirements.txt)
[![Version](https://img.shields.io/badge/version-0.9.27-0f7173.svg)](CHANGELOG.md)
[![Licence](https://img.shields.io/github/license/Alliages/vulgarisateur_DH.svg)](LICENSE)

# Météo et Chaleur

**Lire un fichier météo sous l'angle de l'inconfort d'été : degrés-heures RE2020, nuits tropicales, journée et semaine les plus chaudes.**

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://vulgarisateurdh.streamlit.app/)

[Utiliser l'outil](https://vulgarisateurdh.streamlit.app/) · [Utilisateurs](#partie-1--pour-les-utilisateurs) · [Développeurs](#partie-2--pour-les-développeurs-et-les-relecteurs) · [Installation](#installer-et-lancer-en-local) · [Vérifier le calcul](#vérifier-le-calcul) · [Versions](#versions)

> Document non officiel. Version 0.9.27, version de test.

</div>

Un outil en ligne pour lire un fichier météo sous l'angle de l'inconfort d'été : degrés-heures (DH)
selon la méthode RE2020, nuits tropicales, journée et semaine les plus chaudes. Il compare deux
fichiers, crée des journées ou des semaines types, et exporte les résultats. Rien à installer : il se
lance aussi sur votre ordinateur (« Installer et lancer en local », partie 2).

> Les DH sont calculés sur la **température du fichier**, prise comme si c'était la température
> intérieure. L'outil est fait, en base, pour des fichiers de températures extérieures (fichiers
> météo) : c'est alors un indicateur de sévérité du climat, pas le DH d'un bâtiment. Il peut aussi
> s'utiliser avec n'importe quel fichier horaire, y compris des résultats de simulation de
> températures intérieures.

> Avec l'aide du [Hub des Prescripteurs Bas Carbone](https://www.ifpeb.fr/travaux/le-hub-des-prescripteurs-bas-carbone/)

![Capture d'écran de l'outil](docs/capture-accueil.png)

---

# Partie 1 : pour les utilisateurs

## À quoi ça sert

Vous choisissez un fichier météo horaire (8 760 heures). L'outil affiche aussitôt ses indicateurs
d'inconfort d'été, l'année entière heure par heure, puis la semaine et la journée les plus chaudes.
Il sert à comparer des climats : une zone avec une autre, le fichier « moyen » de la RE2020 avec le
fichier « canicule », ou une année type avec un épisode de chaleur réellement mesuré.

Par défaut, tout suit la méthode RE2020 (arrêté du 4 août 2021, annexe III, méthode Th-BCE 2020).

## Comment l'utiliser en quatre étapes

1. **Choisir le fichier météo** : dans le menu de gauche, bouton « Changer de fichier ».
   La fenêtre de choix propose une recherche et les familles de fichiers (RE2020, Observations…) : pour
   chacune, une mini carte de France des zones (clic sur une zone pour filtrer) et les fichiers par zone,
   avec leur DH et leurs nuits ≥ 20 °C. Pour votre propre fichier, cliquez sur la petite icône d'import
   à droite de l'en-tête et glissez-le dans la zone qui s'ouvre (voir « Importer votre fichier »).
2. **Lire l'onglet ① Analyser** : dix cartes d'indicateurs, l'année heure par heure (zoom à la
   molette ou avec le curseur ; en bas, une barre bleue par nuit ≥ 20 °C, bleu nuit si ≥ 24 °C), puis la
   semaine et la journée les plus chaudes. La pastille « i » de
   chaque carte donne la définition.
3. **Comparer dans l'onglet ②** : le fichier en cours face à un second fichier (bouton « Changer le
   second fichier »). Tableau des écarts, été superposé, nuits chaudes nuit par nuit, journées et
   semaines les plus chaudes, cumul des DH.
4. **Garder une trace** : voir « Sauvegarder et exporter » ci-dessous.

L'onglet **③ Créer** fabrique une journée ou une semaine type à partir de quelques températures, et
peut l'envoyer dans Comparer. Les **réglages** (seuils RE2020 ou 26/28 °C, DH en occupation ou non,
critères de la journée et de la semaine, lignes horizontales, ordre des cartes) sont repliés en bas
du menu de gauche ; « Revenir au réglage RE2020 » les remet par défaut.

## Les indicateurs

| Indicateur | Ce qu'il compte |
|---|---|
| DH (°C.h) | somme, heure par heure, des degrés au-dessus du seuil d'inconfort |
| Heures > 28 °C | nombre d'heures où la température dépasse 28 °C |
| DH nuit (°C.h) | part des DH tombée la nuit (22 h – 6 h) |
| Nuits tropicales ≥ 20 °C | nuits où la température ne descend pas sous 20 °C |
| Nuits tropicales consécutives | plus longue suite de nuits tropicales |
| Nuits ≥ 24 °C | nuits où la température ne descend pas sous 24 °C |
| Température moyenne | moyenne de l'été (1er juin – 30 septembre) |
| Température moyenne nocturne | moyenne des nuits de l'été |
| Sévérité des vagues de chaleur (°C.j) | somme, sur tous les jours de vague, de l'écart de la température moyenne journalière au seuil de début de la station |
| Vagues de chaleur | nombre de vagues du fichier (méthode Météo-France) |

Les deux indicateurs de vague de chaleur demandent les seuils de la station (`config/seuils_vague_chaleur.csv`,
produit par l'Action « Seuils vagues de chaleur ») : ils existent pour les 8 stations de référence. Les fichiers
RE2020 et TRACC prennent ceux de la station de leur zone, les observations ceux de leur station si elle en fait partie.
Sans station associée (autres observations, fichiers importés), la carte affiche « — ». Un graphique en bas
des onglets Analyser et Comparer montre les vagues du fichier, jour par jour, face aux seuils de sa station.

Le détail de chaque méthode est dans l'onglet **Méthode & sources**.

## Hypothèses à connaître

- **Occupation** : scénario conventionnel du logement (annexe III, fiche 4.1) : absents de 9h à 17h du lundi au
  vendredi (de 9h à 13h le mercredi), présents le week-end, logement inoccupé la 4e semaine de décembre.
- **Nuits ≥ 24 °C** : seuil proposé, source à préciser.
- **Heure** : les fichiers RE2020 sont en heure UTC. Pour les calculs (occupation, jour et nuit, journées),
  l'outil les passe en heure légale : UTC + 2 du 21 mars au 20 octobre, UTC + 1 le reste de l'année, comme
  un moteur Th-BCE. Les dates affichées et exportées restent en UTC + 2 toute l'année.
- **Relevés courts** (quelques jours) : le DH RE2020 a besoin d'une année complète ; l'outil calcule
  alors le DH à seuils fixes 26/28 °C et le signale.

## Sauvegarder et exporter

- **Mémoire du navigateur** : le dernier fichier ouvert, les fichiers récents, les lignes horizontales
  et l'ordre des cartes sont gardés dans votre navigateur d'une visite à l'autre. Rien n'est envoyé
  sur un serveur ; en navigation privée, l'outil repart simplement des réglages RE2020.
- **Onglet ④ Exporter** : pour un fichier ou pour les deux fichiers de Comparer,
  - copier-coller des indicateurs, en tableau (Excel, Word) ou en texte (mail) ;
  - fichier CSV prêt pour Excel (séparateur « ; », virgule décimale) ou classeur Excel : indicateurs
    et 8 760 heures, avec le réglage, la version et les sources. Colonnes horaires : `id` (numéro de
    ligne, 1 à 8 760), `date`, `heure`, puis pour chaque fichier la température, le seuil, le DH et
    `occupé` (1 = occupé, 0 = absent). Valeurs horaires en pleine précision, sans arrondi.

## Importer votre fichier

Fenêtre « Changer de fichier » › « + Importer » : un CSV horaire (5 Mo au plus, 5 fichiers par visite),
séparateur « ; » ou « , », virgule ou point décimal. Trois formes sont reconnues :

| Colonnes | Exemple de ligne | Pour |
|---|---|---|
| `heure;T` | `0;14,2` | une année type de 8 760 ou 8 784 heures |
| `date;heure;T` | `2026-06-01;14:00;31,5` ou `01/06/2026;14:00;31,5` | un relevé, même de quelques jours |
| `horodatage;T` | `01/06/2026 14:00;31,5` | idem |
| `T` seul (une colonne, avec ou sans en-tête) | `18,97` | une année type de 8 760 ou 8 784 valeurs, sortie de moteur (heure 0 = 1er janvier 0h, signalé) |

Les dates `01/06/2026` sont lues au format français (1er juin) et l'outil le signale. Un trou de 3 heures
au plus est comblé ; un fichier mal formé est refusé avec un message qui dit ce qui ne va pas.

**Météo ou intérieur ?** L'import demande la nature du fichier :

- **Météo** (température extérieure) : le fichier fixe lui-même son seuil de DH, comme les fichiers du catalogue.
- **Intérieur** (température d'un logement, mesurée ou simulée) : le seuil de DH RE2020 (adaptatif entre 26 et
  28 °C le jour, 26 °C la nuit) dépend de la température EXTÉRIEURE. Il faut choisir :
  - la **température du fichier** : opérative, ou air. Pour l'air, une colonne dont le nom contient « rad »
    (ex. `heure;Tair;Trad`) donne la température radiante et l'outil calcule l'opérative = moyenne des deux ;
    sans elle, l'air sert d'approximation de l'opérative (signalé) ;
  - la **température extérieure de référence** : un fichier météo du catalogue (RE2020, TRACC ou Observations) ;
  - une **correction d'altitude** en °C (0 par défaut), ajoutée à chaque heure du fichier extérieur.

  Le fichier extérieur doit couvrir toutes les heures du fichier intérieur. Un relevé intérieur de quelques
  jours face aux Observations 2026 demande au moins 21 jours d'observations avant le relevé ; sinon l'outil
  calcule le DH à seuils fixes 26/28 °C et le signale. L'export ajoute la colonne `T extérieure`.

**Brasseurs d'air (fichier intérieur).** Quand ils tournent, les brasseurs relèvent la limite de confort : le DH
baisse. Trois choix :

- **Aucun** (par défaut) ;
- **À saisir** : pièces brassées (séjour le jour, chambres la nuit, ou les mêmes brasseurs jour et nuit), puis
  - **simplifié** : vitesse d'air maximale (m/s) et part brassée de la surface occupée (%) pour chaque usage ;
  - **fiche 8.32** : nombre, débit maximal, caractère du débit (déclaré, justifié, certifié), surface desservie,
    plus la surface et le volume du logement : les données de l'étude RE2020.

  L'outil applique la gestion manuelle conventionnelle de la RE2020 : marche quand la température opérative de
  l'heure précédente atteint 27 °C, arrêt sous 25 °C, vitesse maximale à 31 °C ; la nuit, vitesse intermédiaire.
  Le gain dépend de l'écart entre radiante et air : ajoutez si possible les colonnes d'air et de radiante
  (ex. `heure;Top;Tair;Trad`), sinon la radiante est supposée égale à l'air (signalé) ;
- **Limite corrigée du fichier** : une colonne dont le nom contient « corr » (ex. `heure;Top;Tlim_corr`) donne la
  limite de confort corrigée d'un moteur RE2020 ; le DH se calcule sur cette limite.

Le bandeau des hypothèses rappelle les brasseurs ; l'export ajoute la colonne `relèvement brasseurs` après le seuil.

**Ouvrir directement (sans la fenêtre d'import).** Cliquez sur la petite icône d'import, à droite de
l'en-tête, et glissez-y un ou deux CSV : le fichier s'ouvre aussitôt, l'outil devine les réglages.

| Vous déposez | L'outil |
|---|---|
| un fichier | l'ouvre dans ① Analyser |
| la température d'un logement + un fichier de seuil | ouvre le logement en fichier intérieur et calcule le DH sur ce seuil |
| deux fichiers de température | ouvre le premier dans ① Analyser et le compare au second dans ② Comparer |
| un cas douteux (ex. un logement et une météo) | demande sous la zone : « … est le seuil de … » ou « Comparer les deux » |

Comment il reconnaît les fichiers :

- **un seuil** : la colonne s'appelle `Tlim`, `limite…`, `seuil…` ou contient « corr » (`heure;Tlim_corr`) ; si
  elle s'appelle juste `T`, le nom du fichier contient « seuil » ou « lim » (`seuil_H3.csv`). Dans un fichier
  de seuil avec plusieurs colonnes, la colonne « corr » est lue ;
- **un logement** (fichier intérieur) : une colonne `Top`, `Tint`, `Tair` ou `Trad`, ou un nom contenant
  « opérative », « intérieur » ou le mot « op » (`O_Temp_op`) ; si la colonne ne dit rien, le nom du fichier
  contient `Tint`, `Top`, `Tair`, « intérieur » ou « logement » (`nice_Tint.csv`) ; un fichier accompagné d'un
  seuil est toujours un logement ;
- **une météo** dans les autres cas.

Réglages supposés : base horaire **UTC pour une année type** (`heure;T`, comme les fichiers RE2020 et les sorties
d'un moteur RE2020), **légale pour un relevé daté** ; température opérative (air si la première colonne est
`Tair`) ; température extérieure de référence = le fichier météo ouvert à ce moment (s'il vient du catalogue,
sinon H1a Th-D) ; pas de correction d'altitude ; seuil = le fichier de seuil, sinon la colonne « corr », sinon
calculé par l'outil. Un bandeau **« Réglages supposés »** les rappelle au-dessus du résultat ; **« Modifier »**
relit le fichier avec d'autres réglages. Le fichier de seuil doit couvrir toutes les heures du logement. Les
brasseurs d'air à saisir restent dans la fenêtre d'import.

## Ce que l'outil ne fait pas encore

- **Proposer un fichier au catalogue** : un fichier importé ne dure que le temps de la session.
- **Version anglaise**.

## Pour en savoir plus

- [Site officiel de la RE2020](https://rt-re-batiment.developpement-durable.gouv.fr/re2020-r320.html)
- [Carte des zones climatiques de la RE2020](https://alliages.github.io/zones-climatiques-re2020/)
- [pythermalcomfort](https://pythermalcomfort.readthedocs.io/) (confort adaptatif, norme EN 16798-1) :
  la référence des tests de l'outil (voir « pythermalcomfort » dans la partie 2)

## Remerciements

Merci à Claude, l'assistant d'Anthropic, pour son aide dans le passage du classeur Excel
« Vulgarisation_DH » à cette application.

---

# Partie 2 : pour les développeurs et les relecteurs

## Comment l'outil est construit

```mermaid
flowchart TB
    textes["<b>Méthode Th-BCE 2020</b><br/>arrêté du 4 août 2021, annexe III"]
    sources["<b>docs/sources/</b><br/>documentation.docx · hypotheses.xlsx"]
    meteo["<b>donnees/meteo/</b><br/>fichiers horaires + catalogue"]
    config["<b>config/</b><br/>hypothèses, indicateurs, catalogue (CSV)"]
    tests["<b>tests/</b><br/>non-régression, import, export, interface"]
    subgraph moteur["Moteur Python : calcul/"]
        serie["<b>serie.py</b><br/>lecture, heure légale"]
        dh["<b>dh_re2020.py</b><br/>DH RE2020 (autonome)"]
        analyse["<b>analyse.py</b><br/>contexte de calcul commun"]
        indicateurs["<b>indicateurs/</b><br/>un fichier par indicateur"]
    end
    app["<b>app.py + interface/ + export/</b><br/>Streamlit : onglets, graphiques, export"]
    navigateur["<b>Navigateur</b><br/>vulgarisateurdh.streamlit.app<br/>ou localhost:8501"]

    textes --> dh
    sources -- "outils/convertir_docs.py" --> config
    meteo --> serie
    config --> moteur
    tests -.-> moteur
    moteur --> app
    app --> navigateur

    classDef source fill:#efefea,stroke:#bdbea9,stroke-width:2px,color:#272932
    classDef donnee fill:#fde3c4,stroke:#f7b267,stroke-width:2px,color:#272932
    classDef code fill:#cfeef0,stroke:#0f7173,stroke-width:2px,color:#272932
    classDef ecran fill:#48BEFF,stroke:#2e294e,stroke-width:2px,color:#2e294e
    classDef enligne fill:#2e294e,stroke:#2e294e,color:#ffffff
    class textes,sources source
    class meteo,config,tests donnee
    class serie,dh,analyse,indicateurs code
    class app ecran
    class navigateur enligne
    style moteur fill:#ffffff,stroke:#bdbea9,stroke-width:2px,stroke-dasharray:6 4,color:#272932
```

## Installer et lancer en local

Il faut Python 3.10 ou plus récent ([python.org](https://www.python.org/downloads/)).
Ouvrir un terminal dans le dossier du projet, puis :

**Windows (PowerShell ou invite de commandes)**

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

Si `python` n'est pas reconnu, remplacer le premier `python` par `py`. Il n'y a pas besoin
d'« activer » l'environnement : les commandes appellent directement le Python de `.venv`. Cet
environnement à part évite les conflits avec Anaconda (notamment l'erreur pyarrow
« DLL load failed »).

**macOS et Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

L'application s'ouvre sur http://localhost:8501. Pour l'arrêter : `Ctrl + C`.

pyarrow ne sert qu'aux tableaux interactifs : s'il ne se charge pas, l'outil le remplace par un
formulaire simple (onglet Créer) et des tableaux fixes.

Variables d'environnement utiles (valeur `1`) :

| Variable | Effet |
|---|---|
| `METEO_DEBUG` | en cas d'erreur, affiche la trace Python complète à l'écran (sinon : une courte référence, la trace restant dans la console) |
| `METEO_SANS_PYARROW` | force le mode sans tableaux interactifs, pour le tester |
| `METEO_SANS_MEMOIRE` | désactive la mémoire du navigateur (tests) |

## Utiliser le moteur sans interface

Le calcul est indépendant de Streamlit et s'utilise directement en Python :

```python
from calcul.serie import charger_catalogue, charger_serie
from calcul.hypotheses import charger_hypotheses
from calcul.analyse import analyser
from calcul.indicateurs import REGISTRE
from config.reglages import REGLAGE_RE2020

hyp = charger_hypotheses()
ligne = charger_catalogue().set_index("id").loc["H1a_th_d"].to_dict() | {"id": "H1a_th_d"}
analyse = analyser(charger_serie(ligne), REGLAGE_RE2020, hyp)
print(round(analyse.dh_h.sum(), 3))                                           # 886.85 °C.h
print(REGISTRE["nuits_20"].calculer(analyse, REGLAGE_RE2020, hyp).valeur)    # 16 nuits ≥ 20 °C
```

`calcul/dh_re2020.py` est autonome (seule dépendance : numpy) et se réutilise dans d'autres projets :
`calculer_dh(temperatures)` donne le DH à seuils fixes, `calculer_dh(t, t_exterieure=t_ext,
occupation="logement_re2020", details=True)` le DH RE2020 détaillé. La méthode est décrite en tête
du fichier, avec les numéros de formule de l'annexe III.

## Heure légale, jour et nuit, occupation et export (0.9.20)

### Deux horloges

Une `SerieMeteo` (`calcul/serie.py`) porte deux horodatages :

| Horodatage | Valeur pour un fichier en UTC | Sert à |
|---|---|---|
| `horodatage` (affiché) | UTC + 2 toute l'année, base continue de 8 760 h | graphiques, export (`date`, `heure`), alignement de deux fichiers |
| `horodatage_legal` (calcul) | UTC + 1 l'hiver, UTC + 2 l'été : une heure manque en mars, une est doublée en octobre | occupation, jour / nuit des DH, journées, semaines et nuits |

`heure_legale`, `jour_semaine` et `jour_annee` lisent `horodatage_legal`. `decalage_legal` (tableau heure par
heure) est passé à `calculer_dh(decalage_heure=…)`. `correction_hiver` vaut −1 l'hiver et 0 l'été (None pour un
fichier en heure légale). Règle, dans `correction_heure_hiver()` :

- **année type en UTC** : heure d'été du jour `jour_debut_heure_ete` = 80 (21 mars, 0h UTC) au jour
  `jour_fin_heure_ete` = 293 inclus (retour à l'heure d'hiver le 21 octobre, 0h UTC), UTC + `decalage_heure_hiver`
  = 1 sinon. Valeurs dans `docs/sources/hypotheses.xlsx`, passées par `app.py` (`regle_heure_hiver(hyp)`) ; les mêmes
  valeurs sont les défauts de `calcul/serie.py` ;
- **relevé daté en UTC** : heure française réelle (`Europe/Paris`, changements d'heure officiels) ;
- **fichier en heure légale** : aucune correction.

Dans `analyser()`, jours et nuits sont groupés en heure de calcul. Le jour du passage à l'heure d'été compte 23 h,
celui du retour 25 h : ils restent complets (`n = 24 + correction du début − correction de la fin`). `tranche()` et
`occupation_periode()` situent une journée de `a.jours` en heure de calcul et rendent l'horodatage affiché.

### Pourquoi cette règle

Le scénario d'occupation logement exporté heure par heure par un moteur Th-BCE (8 760 h) a servi de référence.
Il est gardé dans `tests/donnees/occupation_th_bce_logement.csv` (1 = occupé, indice = heure UTC). Heures
différentes du masque de l'outil :

| Heure légale | Écarts |
|---|---|
| UTC + 2 toute l'année (avant la 0.9.20) | 208 |
| UTC + 1 toute l'année | 306 |
| UTC sans décalage | 820 |
| Changements d'heure officiels 2018 (25 mars, 28 octobre) | 16 |
| **Heure d'été du jour 80 au jour 293** | **0** |

Le passage à l'heure d'été est fixé à l'heure près (début du 21 mars en UTC). Le retour tombe sur un week-end
sans absence : les jours 292 à 294 donnent tous 0 écart, 293 est retenu (hypothèse).

**Effet sur les DH : aucun.** Les 84 fichiers du catalogue × 3 réglages (RE2020 en occupation, RE2020 24h/24,
basic) donnent les mêmes DH à 0,0005 °C.h près. La période
de confort adaptatif est presque entièrement en heure d'été. Pour 26 fichiers, elle déborde après le 20 octobre
(4 à 20 heures d'occupation différentes), sans DH à ces heures. Avec des températures intérieures simulées
chaudes fin octobre, un petit écart resterait possible.

Le module autonome `calcul/dh_re2020.py` n'a pas changé : appelé avec un `decalage_heure` entier, il garde un
décalage constant (c'est ce que font `outils/construire_excel_dh.py` et `outils/comparer_excel_python.py`). Pour
l'heure d'hiver, lui passer un tableau de 8 760 décalages, comme le fait `analyser()`.

### Jour et nuit (2544)

`Hleg(h) = (h + décalage) mod 24`, avec h l'indice de la série (0 à 8 759), comme `Hleg = IHJ + EHLO` dans un
moteur Th-BCE. Le jour est « 6 < Hleg ≤ 22 », soit Hleg de 7 à 22. C'est le même test dans `calculer_dh()`
(`calcul/dh_re2020.py`) et `masque_jour()` (`calcul/hypotheses.py`), et la même formule dans le classeur de
`outils/construire_excel_dh.py`. Les scénarios d'occupation se lisent sur le même Hleg.

Jusqu'à la 0.9.20, l'outil lisait Hleg comme une heure de fin de pas et comptait le jour de 6 à 21. Le seuil
différait alors d'une heure de celui du moteur, le matin et le soir. L'alignement baisse les DH de 0,6 à 3,9 % :

| Fichier | DH avant | DH 0.9.20 |
|---|---|---|
| H1a Th-D, RE2020 en occupation | 908,464 | **886,850** |
| H1a Th-D, basic 26/28 °C sans occupation | 1 074,935 | **1 052,795** |
| H3 Th-D, RE2020 en occupation | 1 659,722 | 1 606,095 |

La part de nuit des DH de H1a Th-D passe de 17 % à 10 %, parce que l'heure Hleg 22 compte désormais comme du jour
et l'heure Hleg 6 comme de la nuit.

### Comparaison avec un moteur Th-BCE

`tests/test_moteur_th_bce.py` compare l'outil, heure par heure, à la sortie d'un moteur Th-BCE pour un groupe
« logement » (`tests/donnees/resultat_th_bce_H3_th_d.csv`). Colonnes : T ext, occupation, T air, T opérative,
T radiante, HR, θrm, DH, limite de confort chaud, limite corrigée.

| Grandeur | Résultat |
|---|---|
| Température extérieure | H3 Th-D de l'outil − 0,5 °C à toutes les heures : correction d'altitude du projet faite par le moteur (fichier `te0` identique à celui de l'outil) |
| Occupation | identique (8 760 h) |
| θrm | identique à toute heure |
| Limite de confort chaud | **identique aux 6 748 heures occupées** (écart ≤ 10⁻⁸ °C), avec la même température extérieure. Aux heures inoccupées, le moteur inscrit une limite ≥ 30 °C |
| Limite avec le fichier H3 Th-D non corrigé de l'altitude | θrm plus haut de 0,5 °C, limite jusqu'à 0,165 °C au-dessus (0,33 × 0,5) |
| DH avec la limite non corrigée | 932,893 °C.h : `calculer_dh` sur la T opérative du moteur |
| DH du moteur | 399,253 °C.h = max(T op − limite corrigée, 0) × occupation |

La **limite corrigée** est la limite de confort relevée par un système d'amélioration du confort du bâtiment
(formule 2547 ; brasseurs d'air, formule 1659 : la vitesse d'air implicite est d'environ 0,62 m/s la nuit). Elle
vaut de +0,55 à +0,96 °C le jour et de +2,2 à +2,5 °C la nuit, sur 894 heures, et s'active après environ deux heures
au-dessus de la limite. C'est une donnée du bâtiment simulé : pour un fichier météo, l'outil ne la calcule pas ;
pour un fichier intérieur, voir « Brasseurs d'air (0.9.24) » plus bas.

L'outil ne corrige pas l'altitude : ses DH sont ceux de la station météo de la zone.

### Fichier intérieur (0.9.22)

Un fichier importé a une **nature** (`SerieMeteo.nature`) : `météo` ou `intérieur`. Un fichier intérieur porte sa
température extérieure de référence dans `SerieMeteo.exterieur`, rangée par `rattacher_exterieur()`
(`calcul/interieur.py`, sans Streamlit) :

1. température extérieure = fichier météo du catalogue + correction d'altitude (°C, 0 par défaut) ;
2. θrm et période de confort adaptatif calculés sur **tout** le fichier extérieur, en jours de 24 h depuis son
   début comme `calculer_dh`. Année complète : θrm = 0 au premier jour (Th-BCE). Relevé partiel (Observations) :
   θrm = moyenne du premier jour (`moyenne_glissante_exterieure(initialisation="premier_jour")`) ;
3. alignement heure par heure sur le fichier intérieur, par les horodatages affichés : par mois, jour et heure si
   l'un des deux est une année type (le 29 février reprend le 28), par horodatage pour deux relevés datés. Une heure
   intérieure sans extérieur → `ValueError` en français ;
4. fichier extérieur partiel : il doit commencer au moins `JOURS_HISTORIQUE_MIN` = 21 jours avant le relevé
   intérieur (0,8²¹ ≈ 1 % de poids pour le départ de θrm) ; sinon `exterieur["fiable"]` = False et `analyser()`
   se replie sur le DH basic, avec un message.

`analyser()` passe alors à `calculer_dh` le θrm et la période **heure par heure** (`theta_rm_horaire`,
`periode_horaire`, paramètres ajoutés en 0.9.22) au lieu de `t_exterieure` ; la série intérieure peut avoir
n'importe quelle longueur. Le décalage horaire passé est `heure légale − indice`, pour qu'un relevé qui ne commence
pas à minuit garde ses heures de jour et de nuit.

| Élément | Fichier intérieur |
|---|---|
| DH, heures > 28 °C, nuits, moyennes | sur la température intérieure |
| Seuil RE2020, période de confort adaptatif | sur la température extérieure de référence |
| Vagues de chaleur | détectées sur la température intérieure, avec les seuils de la station du fichier extérieur |
| Bandeau des hypothèses | « fichier intérieur · température … » et « seuil calculé sur … (± correction) » |
| Export | colonne `T extérieure {fichier} (°C)` après `T` ; nature, fichier extérieur et correction dans la feuille `reglage_et_fichiers` de l'Excel |

Température d'air : `lire_fichier_importe(..., type_temperature="air")` cherche une colonne dont le nom contient
« rad ». Si elle existe, θop = 0,5·(θair + θrad) (`temperature_operative`, formule 371). Sinon, l'air est gardé et
signalé. Dans la sortie du moteur Th-BCE comparée, la « température finale opérative du groupe » n'est pas la
moyenne de l'air et de la radiante du groupe (elle sort de leur intervalle 2 798 h sur 8 760) : pour retrouver le
moteur, importer directement sa température opérative.

**Vérification** (`tests/test_interieur.py`) : la T opérative du moteur Th-BCE, importée en fichier intérieur face
à H3 Th-D − 0,5 °C, redonne 932,893 °C.h et la limite de confort du moteur aux 6 748 heures occupées.

### Brasseurs d'air (0.9.24)

`calcul/brasseurs.py` (sans Streamlit) reprend `explorateur_Bbio_DH/moteur/brasseurs.py`, rendu autonome : les
valeurs de la fiche 8.32 (tableaux 257 et 258) sont dans `HYPOTHESES_BRASSEURS`, les structures `Brasseur` et
`Groupe` dans le module. Chaîne de la fiche 8.32 : paramètres corrigés (débit × 1 / 0,9 / 0,8), Ratbr =
min(15 Nbr ; surface desservie) / surface du logement, contrôle Ratbr ≤ RatUs (logement collectif : 0,54 le jour,
0,36 la nuit), hystérésis sur θop(h−1), vitesse v = 0,0032 × Q × Nbr / (Vol × Ratbr), gain (formule 1659) sur
θrad(h−1) − θair(h−1), moyenne pondérée Ratbr / RatUs (formules 1660-1661), relèvement ΔθopBA (formule 2547).

**Une correction par rapport à la lecture de la fiche**, trouvée sur la sortie d'un moteur Th-BCE : en gestion
manuelle, le déclenchement est V1 = θiifr+ + 1 °C = 27 °C fixe, sans Δθconf_adapt (arrêt 25 °C, maximal 31 °C).
Avec Δθconf_adapt, 243 heures de marche manquaient ; sans, la marche est identique heure par heure. Le décalage
de déclenchement de nuit (+1 °C, cellule fusionnée du tableau 258) est confirmé. Seule la gestion manuelle est
proposée dans l'interface (`thermostat` et `automatique` restent dans le module).

Branchement :

1. `lire_fichier_importe` (fichier intérieur) repère les colonnes par leur nom, après les colonnes de temps :
   « rad » = radiante, « corr » = limite corrigée, la première des autres = la température du fichier, puis (en
   opérative) une colonne contenant « air ». Elles sont lues comme la température (tri, trous comblés) et rangées
   dans `SerieMeteo.composantes` (`air`, `radiante`, `limite_corrigee`). En air, `composantes["air"]` garde l'air.
2. `appliquer_brasseurs(serie, saisie)` contrôle la saisie et range `SerieMeteo.brasseurs` : mode `saisis`
   (`groupe_depuis_saisie`, niveau `fiche 8.32` ou `simplifié`) ou `limite du fichier`.
   Niveau simplifié (`brasseur_simplifie`) : un type fiche 8.32 équivalent sur un logement fictif de 100 m² et
   250 m³, avec Ratbr = part × RatUs et le débit qui donne la vitesse saisie au maximum.
3. `analyser()` appelle `relevement_du_fichier()` après le calcul du seuil : brasseurs saisis → `simuler_brasseurs`
   (case = heure légale de calcul, 0 → 24 ; actif = période de confort adaptatif heure par heure ; θair et θrad
   des colonnes, sinon déduits de θop = moyenne des deux, ou égaux à θop) ; limite du fichier → limite − seuil aux
   heures retenues (message si la limite importée passe sous le seuil calculé). Le seuil est relevé
   (`Analyse.relevement`) et le DH recalculé aux mêmes heures retenues.

**Vérification** (`tests/test_brasseurs_interieur.py`, sortie Th-BCE d'un logement avec brasseurs, H3 · TRACC
+2,7 °C vague de chaleur, `tests/donnees/resultat_th_bce_H3_tracc_vdc.csv`) :

| Mode | DH (°C.h) | Moteur |
|---|---|---|
| Sans brasseur | 2 442,022 | limite non corrigée : 2 442,022 |
| Limite corrigée importée | 1 438,031 | 1 438,031 |
| Simplifié : jour 0,85 m/s, 33 % ; nuit 1,03 m/s, 100 % | 1 438,705 | marche identique aux 8 760 heures, relèvement à 0,05 °C près |

Les valeurs simplifiées sont déduites des paliers du relèvement du moteur (séjour brassé au tiers environ, chambres
entièrement, vitesse intermédiaire de nuit 0,62 m/s) : ce sont les valeurs par défaut de la fenêtre d'import.
Les tests d'origine du module sont repris dans `tests/test_brasseurs.py`.

### Ouverture directe (0.9.25)

Zone de dépôt dans le popover du petit bouton d'import de l'en-tête depuis la 0.9.27, avant dans le menu de gauche
(`interface/depot_rapide.py` : `bouton()` → `st.popover(on_change="rerun", key="import_entete")`, refermé après un
import réussi en passant `st.session_state["import_entete"]` à False dans `_executer` ; puis
`st.file_uploader(accept_multiple_files=True)`) ; la
reconnaissance est dans `calcul/import_rapide.py`, sans Streamlit :

1. `reconnaitre(nom, contenu)` lit l'en-tête (`lire_csv_importe`, séparateur détecté comme à l'import) et devine
   le rôle (`role`) d'après la première colonne de valeurs (colonnes de temps exclues, `colonnes_temps`) :
   seuil (`MOTIF_SEUIL_COLONNE` : seuil, corr, limite, le mot lim), intérieur (`MOTIF_INTERIEUR` : Top, Tint,
   Trad, Tair, opérative, intérieur, le mot op, sans « ext »), puis d'après le nom du fichier : seuil
   (`MOTIF_SEUIL_NOM`, sans « corr » ; « Limoges » ou « climat » ne comptent pas), intérieur
   (`MOTIF_INTERIEUR_NOM` : Tint, Top, Tair, intérieur, logement), sinon météo.
   Un fichier à **une seule colonne** (première ligne sans « ; » ni « , », en-tête facultatif) de 8 760 ou 8 784
   valeurs reçoit une colonne `heure` 0, 1, 2… (`lire_csv_importe`, aussi pour la fenêtre d'import) : c'est le
   format des sorties d'un moteur (`O_Temp_op`, `Theta_op_conf_ch_corr`).
2. `repartir(fichiers)` : `ouvrir` (1 fichier), `seuil` (température + seuil, quel que soit l'ordre), `comparer`
   (deux températures de même rôle), `question` (deux seuils, intérieur + météo). Un seuil seul, zéro ou plus de
   deux fichiers → `ValueError` en français.
3. Le fichier de seuil est lu par `lire_seuil` (mêmes formats et contrôles que la température ; colonne « corr »,
   sinon la première colonne de seuil), puis aligné par `rattacher_seuil` (`calcul/interieur.py`) comme la
   température extérieure : mois, jour, heure si l'un est une année type, horodatage sinon. Il est rangé dans
   `composantes["limite_corrigee"]` et les brasseurs passent en mode `limite du fichier` avec `source` = nom du
   fichier : le DH se calcule sur cette limite, sans autre changement du calcul (`relevement_du_fichier`).
4. `app._importer_fichier(..., seuil=(contenu, nom))` enchaîne température extérieure, seuil et brasseurs. Le
   contenu déposé et les réglages supposés restent dans `st.session_state["imports_rapides"]` tant que le
   fichier est dans les importés : « Modifier » relit le fichier (`remplacer_importe` met à jour le fichier en
   cours, le second fichier et les récents).

Base horaire supposée : UTC pour une année type (le DH du moteur Th-BCE n'est retrouvé qu'en UTC), légale pour un
relevé daté. Les deux fichiers d'un dépôt comptent dans la limite de `NB_IMPORTS_MAX` = 5 imports par session.

### Occupation

- `Analyse.occupe` est le masque exact passé à `calculer_dh` : logement RE2020 (`masque_occupation`) ou scénario
  personnalisé (`calcul/occupation.py` : grille 7 × 24 ET semaines d'absence). Si « DH en occupation » est désactivé,
  il vaut True partout (`Analyse.avec_occupation` = False). Il n'est jamais recalculé à part : graphiques (fond gris,
  `occupation_periode()`) et export le lisent.
- Saisie du scénario : `interface/fenetre_occupation.py` (brouillon dans `st.session_state["occ_brouillon"]`, appliqué
  dans `"occupation_perso"`). La grille 7 × 24 et le ruban des 53 semaines sont un composant Streamlit v2
  (`interface/grille_cliquable.py`, HTML/JS inline) : cases vertes = présent, grises = absent, clic ou glisser.
  Chaque geste renvoie le tableau entier à Python (trigger `valeurs`), qui le range dans le brouillon puis le renvoie
  par `data`.
- Mois du ruban (0.9.27) : `mois_des_semaines()` suit les mois conventionnels des scénarios Th-BCE
  (`SEMAINES_PAR_MOIS` = 4-4-5-4-5-4-4-5-4-4-5-4, fiche 4.1), S53 (31 décembre) rattachée à décembre. La semaine
  inoccupée du logement (4e de décembre, jours 358 à 364) est donc S52, dernière semaine pleine de décembre.
  Le masque du logement RE2020 est identique, heure par heure, à la sortie d'un moteur Th-BCE et au scénario de
  l'explorateur Bbio/DH déroulé sur 8 760 h (`tests/test_heure_legale.py`).
- Scénarios prédéfinis (0.9.27) : `SCENARIOS_RE2020` (logement, bureaux, enseignement primaire et secondaire, repris
  du bloc « Occupation » du classeur des scénarios conventionnels : case k = [k-1 h ; k h[ légal, tableau des
  vacances converti par la répartition 4-4-5) et « 24h/24 toute l'année ». `nom_scenario(sc)` rend le nom du
  scénario RE2020 identique, sinon None ; `libelle(sc)` / `libelle_court(sc)` écrivent « bureaux RE2020 » ou
  « modifiée, hors RE2020 … » (menu, bandeau, carte DH, export).
- Usage (0.9.27) : `scenario(grille, semaines, usage)`, usage « habitation » (2544 : 26 °C fixe la nuit) ou « autre »
  (2545 : seuil adaptatif à toute heure, bureaux et enseignement). `analyser()` passe `usage_du_scenario()` à
  `calculer_dh(usage=…)` quand « DH en occupation » est activé (sinon « habitation »).
- « Appliquer » appelle `st.rerun()` : un rappel `on_click` dans un `st.dialog` ne relance que la fenêtre (fragment),
  la page ne se recalculait donc pas.

### Même journée / même semaine (0.9.27)

Réglages `meme_journee` et `meme_semaine` (False par défaut), onglet Comparer seulement : la période la plus chaude
est cherchée dans le premier fichier (onglet Analyser), puis `memes_dates(analyse_b, debut, nb_jours)`
(`calcul/analyse.py`) donne le premier jour de la même période dans le second, aux mêmes jour et mois (dans l'année
du premier, sinon dans celle du second ; 29 février absent → 28), ou None si le second n'a pas ces jours complets
(message à la place du graphique). Les deux courbes et leur écart restent affichés.

### Export horaire

`export/export.py`, `tableau_horaire()` : colonnes `id; date; heure;` puis, par fichier,
`T; seuil; DH; occupé` (fichier intérieur : `T extérieure` après `T` ; avec brasseurs : `relèvement brasseurs`
après `seuil`, le seuil étant alors la limite corrigée).

- `id` : `COLONNE_ID`, de `PREMIER_ID` = 1 à N, entier, une seule colonne même avec deux fichiers, ajoutée après le
  tri chronologique (8 784 pour une année bissextile, nombre de lignes pour un relevé).
- `occupé {fichier}` : `Analyse.occupe` en entier 1 / 0 (type `Int64` : cellule vide hors des jours d'un relevé court).
  Une colonne par fichier, car l'occupation dépend des jours de la semaine propres à chaque fichier.
- `date` et `heure` sont l'heure **affichée** ; `occupé` suit l'heure de **calcul**. En hiver, pour un fichier en UTC,
  la colonne `heure` est donc en avance d'une heure : le logement apparaît absent de 10h à 18h.
- CSV : `DECIMALES_CSV_HORAIRE = None` (pandas écrit la représentation la plus courte qui redonne exactement le
  flottant : `18,9798757918261`) ; `DECIMALES_CSV_INDICATEURS = 3` pour les lignes d'indicateurs (`839,145`).
  L'Excel garde les valeurs exactes.

## Ajouter un indicateur

Chaque indicateur est un petit fichier de `calcul/indicateurs/`, découvert automatiquement au démarrage :
rien d'autre à modifier dans l'outil (cartes, tableau de Comparer, export suivent).

1. Copier `calcul/indicateurs/_modele.py` sous le nom de l'identifiant, par exemple `heures_32.py`.
2. Y écrire la fonction `calculer` (et `profil` pour un mini-graphique), puis la déclaration
   `INDICATEUR = Indicateur(id="heures_32", calculer=calculer, teinte="chaud", icone="horloge")`.
   Teintes : `chaud` (rouge), `nuit` (foncé), `moyenne` (bleu canard). Un seuil nouveau va dans
   l'onglet « hypotheses » du classeur et se lit avec `valeur(hyp, "<id>")`, jamais en dur.
3. Ajouter la ligne `heures_32` dans `docs/sources/hypotheses.xlsx`, onglet « indicateurs » : libellé,
   unité, ordre, affiché ou non, bulle « i », décimales. Puis `python outils/convertir_docs.py`.
4. `python -m pytest` : les tests vérifient que chaque fichier a sa ligne dans l'Excel (et inversement),
   et que l'indicateur se calcule.

Le contexte de calcul (`calcul/analyse.py`) donne déjà les températures, seuils et DH heure par heure,
les jours, les nuits et les masques jour / nuit / été : un indicateur tient en général en quelques lignes.

## pythermalcomfort

Depuis la 0.9.8, l'outil **n'installe plus** la librairie [pythermalcomfort](https://pythermalcomfort.readthedocs.io/)
(licence MIT, CBE Berkeley). Elle ne servait qu'à la droite de confort adaptatif (0,33 × température lissée
+ 18,8 + Δ), une formule d'une ligne déjà écrite dans `calcul/confort_ptc.py`, et son chargement (numba,
scipy) retardait d'environ 11 secondes chaque démarrage de l'outil en ligne. Les résultats ne changent pas
(non-régression 839,145 °C.h à l'époque ; 908,464 °C.h depuis la 0.9.18).

Elle reste la **référence** : `requirements-dev.txt` l'installe et `tests/test_confort_ptc.py` vérifie que la
formule de l'outil donne les mêmes valeurs que la librairie. Partager les indicateurs de l'outil avec la
librairie reste un objectif.

## Organisation du dépôt

```
app.py                  point d'entrée Streamlit : chargement des données (en cache) et aiguillage des onglets
calcul/                 moteur de calcul, sans dépendance à Streamlit
  serie.py              lecture des fichiers (catalogue et imports), heure affichée et heure légale de calcul, contrôles
  interieur.py          fichier intérieur : température extérieure de référence, θrm et alignement, fichier de seuil
  import_rapide.py      ouverture directe : rôle de chaque fichier déposé (température, seuil), réglages supposés
  brasseurs.py          brasseurs d'air (fiche 8.32) : gestion manuelle, relèvement de la limite de confort
  dh_re2020.py          DH selon l'annexe III (module autonome)
  analyse.py            contexte de calcul commun : DH horaire, jours, nuits, semaine et journée les plus chaudes
  indicateurs/          UN FICHIER PAR INDICATEUR (dh.py, nuits_20.py…), modèle _modele.py, socle base.py
  confort_ptc.py        droite de confort adaptatif (pythermalcomfort en référence des tests)
  hypotheses.py         lecture des hypothèses et des indicateurs, masque d'occupation logement
  occupation.py         occupation personnalisée : grille 7 × 24, semaines d'absence, masque
  generateur.py         journées et semaines types (onglet Créer)
  format_fr.py          dates et nombres en français
config/                 reglages.py (version, réglage par défaut, libellés), charte.py (couleurs, dimensions),
                        catalogue des fichiers, CSV générés depuis hypotheses.xlsx
interface/              onglets, menu des réglages, fenêtre de choix, ouverture directe (depot_rapide.py),
                        fenêtre d'occupation et sa grille cliquable
                        (composant Streamlit v2), cartes, graphiques (communs / analyse / comparaison), style.css,
                        mémoire du navigateur
export/                 copier-coller, CSV et Excel
docs/sources/           À MODIFIER : documentation.docx (textes) et hypotheses.xlsx (valeurs)
docs/pages/             pages Markdown générées depuis le Word (onglet Méthode & sources)
donnees/meteo/<zone>/   fichiers météo du catalogue (TRACC : donnees/meteo/TRACC/<zone>/)
outils/                 convertir_docs.py, comparaison Excel ↔ Python
tests/                  tests automatiques (lancés aussi par GitHub à chaque envoi : .github/workflows/tests.yml)
CHANGELOG.md            journal des versions
```

## Données et sources

Aucune hypothèse n'est écrite en dur dans le code : les seuils, les heures de nuit, l'été, les
indicateurs (ordre, libellés, décimales) viennent de `docs/sources/hypotheses.xlsx`, et chaque
hypothèse porte sa source et son statut (sourcé, provisoire, à préciser).

- **Fichiers RE2020** : 8 zones × fichier « Th-BC » (climat moyen) et « Th-D » (canicule), scénarios
  météo RE2020, DHUP / Météo-France (mesures 2000-2018), repris de
  [zones-climatiques-re2020](https://github.com/Alliages/zones-climatiques-re2020).
- **Observations** : 20 stations Météo-France, 1er mai – 30 septembre 2026, observations horaires
  (heure UTC), au moins une par zone. Le nom dit où est la station : « (ville) », « (centre-ville) »,
  « (périphérie) », « (aéroport) » ou « (aérodrome) » ; une station d'aéroport sous-estime la chaleur urbaine,
  surtout la nuit. Coordonnées, altitude et emplacement : API Météo-France (synthèse du 03/11/2026). À Trappes, la température du 6/07 7h au 17/07 8h UTC est reconstituée.
- **Fichiers TRACC** (trajectoire de réchauffement de référence) : 8 zones × 3 niveaux (+2, +2,7 et +4 °C),
  avec ou sans vague de chaleur, années types en heure UTC, données climatiques prospectives de
  [data.ademe.fr](https://data.ademe.fr/datasets?q=climatique&topics=fJZXrdcRGP). `outils/convertir_tracc.py`
  les produit depuis le dossier `TRACC/` (non publié). Valeurs non corrigées : 4 fichiers « vague de chaleur »
  dépassent le record français de 46 °C (jusqu'à 54,8 °C à Rennes en +4 °C), ils le disent dans leur description.
- **Catalogue** : `config/catalogue_fichiers.csv` (famille, zone, station, base horaire, source ; facultatif :
  `departement`, `latitude`, `longitude` pour placer la station sur la carte de la fenêtre de choix).
- **Carte des zones** : `config/carte_france.json`, contours des départements et projection repris de
  [zones-climatiques-re2020](https://github.com/Alliages/zones-climatiques-re2020).

Après une modification du Word ou du classeur, régénérer les fichiers puis relancer les tests :

```
python outils/convertir_docs.py
python -m pytest
```

Dans les textes du Word, `[[hyp:identifiant]]` affiche la valeur à jour d'une hypothèse.

## Vérifier le calcul

- **Non-régression** : DH RE2020 du fichier H1a Th-D (Trappes, canicule) = **886,850 °C.h** ; DH à
  seuils fixes 26/28 °C sans occupation = 1 052,795 °C.h (908,464 et 1 074,935 avant l'alignement du jour sur le
  moteur Th-BCE en 0.9.20).
- **Moteur Th-BCE** : limite de confort chaud identique aux 6 748 heures occupées d'un logement H3 Th-D, θrm et
  occupation identiques (`tests/test_moteur_th_bce.py`).
- **Comparaison Excel ↔ Python** : `outils/construire_excel_dh.py` reconstruit le calcul en formules
  Excel ; `outils/comparer_excel_python.py` compare heure par heure (écart ≤ 10⁻¹⁴).
- **Occupation** : le masque logement RE2020 est identique, heure par heure, au scénario exporté par un moteur
  Th-BCE (`tests/test_heure_legale.py`).
- **Brasseurs d'air** : limite corrigée d'un moteur Th-BCE retrouvée (1 438,031 °C.h) ; brasseurs simplifiés en
  marche aux mêmes heures que le moteur (`tests/test_brasseurs_interieur.py`). Même DH avec la limite dans un
  fichier de seuil séparé (`tests/test_import_rapide.py`).
- **Tests** : 223 tests (méthode DH, fichiers intérieurs, brasseurs d'air, indicateurs et leur registre, occupation et heure légale, import de
  fichiers, ouverture directe, fenêtre de choix, export, ouverture de chaque onglet, référence pythermalcomfort). GitHub les relance à chaque envoi,
  avec la recherche de failles connues dans les dépendances (pip-audit).

```
python -m pip install -r requirements-dev.txt
python -m pytest
```

**Fichiers à relire en priorité** : `docs/sources/hypotheses.xlsx` (valeurs et sources),
`calcul/dh_re2020.py` (méthode DH) et `calcul/indicateurs/` (un fichier par indicateur).

## Limites connues

- **Seuil de nuit à 24 °C** : hypothèse provisoire (voir Partie 1).
- **Heure légale** : les calculs passent en UTC + 1 l'hiver, mais les dates affichées et exportées restent en
  UTC + 2 toute l'année (colonne « heure » de l'export en avance d'une heure l'hiver). Date du retour à l'heure
  d'hiver de l'année type : jour 293 retenu, 292 à 294 possibles.
- **Occupation personnalisée** : gardée pour la session, pas dans la mémoire du navigateur.
- **Altitude** : pas de correction de la température extérieure selon l'altitude du projet (un moteur Th-BCE
  l'applique : − 0,5 °C dans le cas comparé) ; une correction peut être saisie pour la température extérieure
  d'un fichier intérieur.
- **Brasseurs d'air** : fichier intérieur seulement, logement collectif (tableau 257), gestion manuelle ; les
  autres systèmes d'amélioration du confort ne sont pas pris en compte. Leur chaleur dégagée n'est pas réinjectée
  dans la température du fichier (elle vient déjà du moteur qui l'a calculée).
- **Années bissextiles** : le 29 février est écarté quand deux fichiers sont mis côte à côte.

## Versions

Versions 0.8.x tant que l'outil ne fonctionnait pas bien, 0.9.x en version de test, puis 1.0.0.
Chiffre pair = évolution importante, chiffre impair = correction. Détail dans `CHANGELOG.md`.

## Licence et crédits

GNU GPL v3 (fichier `LICENSE`). Bibliothèque pythermalcomfort en référence du confort adaptatif ;
fichiers météo RE2020 de la DHUP et de Météo-France ; relevés Infoclimat.

Guillaume Meunier, d'après son classeur Excel « Vulgarisation_DH ».
Code source : [github.com/Alliages/vulgarisateur_DH](https://github.com/Alliages/vulgarisateur_DH).
