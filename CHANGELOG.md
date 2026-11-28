# Journal des versions — Météo et Chaleur

Règle : `0.8.x` tant que l'outil ne fonctionnait pas bien, `0.9.x` depuis qu'il approche d'une version finale.
Dernier chiffre **pair** = gros changement, **impair** = correction.

## 0.9.27 — correction (19/11/2026), même journée / même semaine, mois du ruban d'occupation

- **Réglages › « Afficher la même journée »** (sous « Journée la + chaude selon ») et **« Afficher la même
  semaine »** (sous « Semaine la + chaude selon »), éteints par défaut, pour l'onglet **Comparer** seulement :
  allumés, la journée (ou la semaine) la plus chaude est cherchée dans le fichier de l'onglet Analyser, et le second
  fichier est montré aux mêmes dates (les deux courbes et leur écart restent affichés). Titre « Journée la plus
  chaude de … , heure par heure, dans les deux fichiers », dates en sous-titre. Fichiers d'années différentes :
  mêmes jour et mois dans l'année du second (un 29 février absent devient le 28) ; second fichier sans ces jours :
  message à la place du graphique. « Revenir au réglage RE2020 » éteint les deux boutons.
- **Ruban des semaines d'absence** (fenêtre « Modifier l'occupation… ») : les mois au-dessus du ruban suivent
  désormais les mois conventionnels des scénarios Th-BCE (fiche 4.1, `logement_collectif_semaine.csv` de
  l'explorateur Bbio/DH) : 4-4-5-4-5-4-4-5-4-4-5-4 semaines, chaque semaine dans le mois où tombent la plupart de
  ses jours. Avant, le mois commençait à la semaine contenant son 1er jour : août couvrait S31-S34 alors que le
  préréglage « Août » grise S31-S35, et la semaine inoccupée du logement (4e semaine de décembre, S52) apparaissait
  comme la 5e de décembre. **Affichage seulement** : les masques d'occupation ne changent pas.
- **« Appliquer » fermait mal la fenêtre d'occupation** : le scénario était enregistré, mais la fenêtre restait
  ouverte et la page n'était pas recalculée (le DH ne changeait qu'à l'action suivante). « Appliquer » et
  « Revenir au logement RE2020 » relancent maintenant toute la page : la fenêtre se ferme, les résultats suivent.
- **Scénarios RE2020 prédéfinis** (« Partir d'un scénario prédéfini », qui charge les heures ET les semaines) :
  logement, **bureaux** (lundi-vendredi 8h-18h, 50 h, aucune semaine d'absence ; remplace « Bureaux 9h-18h »),
  **enseignement primaire** (lundi-vendredi 8h-17h, 45 h) et **enseignement secondaire** (lundi-vendredi 8h-18h
  et samedi 8h-12h, 54 h) ; écoles absentes S1, S5-S6, S15-S16, S43-S44 et S51-S52 (primaire) ou S52
  (secondaire), **occupées en juillet et août** comme dans la RE2020. Remplacent « École ». Source : classeur des
  scénarios conventionnels RE2020, feuilles BUR, ENS_PRI, ENS_SEC, bloc « Occupation ». « 24h/24 toute l'année »
  reste proposé.
- **Occupation RE2020 ou modifiée, écrite partout** : dans la fenêtre, bandeau vert « Scénario … RE2020 » ou
  orange « Occupation modifiée : ce n'est plus un scénario RE2020 » dès la première modification ; menu, bandeau
  des hypothèses, carte DH, légende des graphiques et export : « occupation logement RE2020 », « occupation
  bureaux RE2020 »… ou « occupation modifiée, hors RE2020 : 132 h par semaine · … ». Un logement RE2020 remis à
  l'identique redevient le réglage par défaut.
- **Texte sous le ruban des semaines** réécrit : « Semaines grisées : S31, S52. Pendant ces semaines, personne
  n'est là, du lundi 0h au dimanche 24h… ».
- **Seuil de DH la nuit selon l'usage** (fiche C_BAT_Confort d'été) : logement (2544), 26 °C fixe la nuit ;
  bureaux et enseignement (2545), seuil adaptatif (26 à 28 °C) à toute heure. Chaque scénario porte son usage
  (logement et 24h/24 : logement ; bureaux et enseignement RE2020 : autres usages), modifiable dans la fenêtre
  (« 3. Seuil de DH la nuit ») ; le changer rend le scénario « hors RE2020 ». Bandeau des hypothèses et export :
  « seuil adaptatif aussi la nuit (bureaux, enseignement) ». Sans effet sur le DH des scénarios bureaux et
  enseignement RE2020, jamais occupés la nuit (6 < Hleg ≤ 22) : H1a Th-D bureaux 332,3 °C.h, primaire 255,1,
  secondaire 340,0, avec l'un ou l'autre seuil. « DH en occupation » désactivé : seuil du logement. Méthode
  « basic 26/28 » : inchangée.
- **Vérification de l'occupation sur l'année** : le logement RE2020 de l'outil, le scénario de l'explorateur
  déroulé sur 8 760 h et la sortie du moteur Th-BCE (`occupation_th_bce_logement.csv`) sont identiques heure par
  heure (6 748 h occupées, 0 écart), pour les années types RE2020 et TRACC ; le préréglage « Logement RE2020 » de
  l'éditeur donne le même masque.
- Code : `memes_dates` dans `calcul/analyse.py` ; clés `meme_journee` et `meme_semaine` de `REGLAGE_RE2020`
  (`config/reglages.py`) ; boutons dans `interface/menu_reglages.py` ; `interface/onglet_comparer.py` et
  `interface/graphiques_comparaison.py` ; `SEMAINES_PAR_MOIS` et `mois_des_semaines` dans `calcul/occupation.py` ;
  légende du ruban (`interface/fenetre_occupation.py`) ; `SCENARIOS_RE2020`, `SCENARIOS_PREDEFINIS`,
  `scenario_predefini`, `nom_scenario`, `libelle`, `libelle_court` dans `calcul/occupation.py` (remplacent
  `GRILLES_PREDEFINIES`, `PRESENCES_BUREAUX`, `PRESENCES_ECOLE`) ; `libelle_occupation` (`calcul/hypotheses.py`),
  carte DH (`calcul/indicateurs/dh.py`), légende de l'onglet Analyser ; « Appliquer » par `st.rerun()`.
- Logo du HUB des Prescripteurs Bas Carbone dans l'en-tête et lien sur la page d'accueil, repris du dépôt GitHub
  (commits du 15/11/2026).
- **Bouton d'import discret dans l'en-tête** (28/11/2026) : la zone « Ouvrir directement » quitte le menu de
  gauche. À sa place, une petite icône d'import, sans libellé, à droite de l'en-tête (infobulle « Importer un
  fichier ») ; au clic, un popover avec la même zone de dépôt (un ou deux CSV, « 5 Mo max · température + seuil,
  ou 2 fichiers à comparer »). Le popover se referme seul après un import réussi ; il reste ouvert sur un message
  d'erreur ou sur la question « Comment ouvrir … ? ». Lecture, réglages supposés et bandeau « Modifier » : inchangés.
  Code : `bouton()` dans `interface/depot_rapide.py` (`st.popover(on_change="rerun", key="import_entete")`, fermé
  par `st.session_state` dans `_executer`) ; paramètre `bouton_import` de `haut_de_page`
  (`interface/composants.py`) ; styles `.st-key-import_entete` et `.st-key-ligne_entete`.
- Tests : `memes_dates` (`tests/test_analyse.py`) ; `test_mois_du_ruban_comme_les_scenarios_th_bce`,
  `test_scenarios_re2020_heures_et_semaines`, `test_scenarios_re2020_identiques_au_classeur` (lu dans le classeur
  de l'explorateur, sauté s'il est absent), `test_nom_du_scenario_et_libelles` (`tests/test_occupation.py`) ;
  `test_usage_seuil_de_nuit_des_scenarios`, `test_usage_autre_seuil_adaptatif_la_nuit_dans_le_calcul` ;
  `test_fenetre_ecrit_hors_re2020_des_la_premiere_modification`,
  `test_fenetre_seuil_de_nuit_suit_le_scenario_et_se_modifie` (`tests/test_fenetre_occupation.py`).
- Les 6 erreurs de `tests/test_import_fichiers.py::test_erreurs_en_francais` sous Windows viennent de pytest
  (identifiant de test de plus de 32 767 caractères, trop long pour une variable d'environnement), pas du code.

## 0.9.25 — (13/11/2026), ouverture directe d'un ou deux CSV

- **Zone « Ouvrir directement »** dans le menu de gauche : on y glisse un ou deux CSV, le fichier s'ouvre aussitôt
  sans la fenêtre d'import. Un fichier → onglet Analyser ; la température d'un logement + un fichier de seuil →
  fichier intérieur, DH calculé sur ce seuil ; deux fichiers de température → onglet Comparer (le premier en
  fichier 1, le second en fichier 2) ; cas douteux (deux seuils, un logement et une météo) → question sous la zone.
- **Reconnaissance** par le nom des colonnes : seuil = `Tlim`, `limite…`, `seuil…` ou « corr » (sinon nom du
  fichier avec « seuil » ou « lim ») ; logement = `Top`, `Tint`, `Tair`, `Trad`, « opérative », « intérieur » ;
  météo sinon. Un fichier accompagné d'un seuil est un logement.
- **Réglages supposés** : UTC pour une année type, heure légale pour un relevé daté ; opérative (air si la première
  colonne est `Tair`) ; extérieur de référence = fichier météo en cours (catalogue), sinon H1a Th-D ; pas de
  correction d'altitude. Bandeau **« Réglages supposés »** au-dessus du résultat, bouton **« Modifier »** pour
  relire le fichier avec d'autres réglages (nature, base horaire, température, extérieur, correction).
- **Fichiers à une seule colonne** (sortie d'un moteur : en-tête `O_Temp_op` ou `Theta_op_conf_ch_corr` puis 8 760
  valeurs, sans heure) : lus comme une année type, heure 0 = 1er janvier 0h (signalé), aussi dans la fenêtre
  d'import. Une colonne `…op` (mot « op ») ou un nom de fichier avec `Tint`, `Top`, `Tair`, « intérieur » ou
  « logement » désigne un logement. Vérification sur la sortie d'un moteur Th-BCE (logement H3 Th-D, deux fichiers
  à une colonne) : **399,253** °C.h, comme le moteur ; le message « limite importée inférieure au seuil calculé »
  disparaît avec la correction d'altitude de −0,5 °C du moteur.
- **Fichier de seuil séparé** : même rôle que la colonne « corr » d'un fichier intérieur (0.9.24) ; il doit
  couvrir toutes les heures du logement. Bandeau des hypothèses : « limite de confort lue dans « seuil.csv » ».
  Vérification : température et limite corrigée du moteur Th-BCE en deux fichiers → **1 438,031** °C.h, comme le
  moteur.
- Code : `calcul/import_rapide.py` (nouveau : `reconnaitre`, `role`, `repartir`, `options`, `lire_seuil`) ;
  `rattacher_seuil` dans `calcul/interieur.py` ; `lire_csv_importe` et `colonnes_temps` sortis de
  `lire_fichier_importe` (`calcul/serie.py`) ; `source` du mode « limite du fichier » (`calcul/brasseurs.py`) ;
  `interface/depot_rapide.py` (nouveau : zone, question, bandeau, « Modifier ») ; `choisir`, `ajouter_importe`,
  `remplacer_importe` dans `interface/choix_fichier.py` ; paramètre `seuil` de `_importer_fichier` (`app.py`).
- Tests : `tests/test_import_rapide.py` (32, nouveau : rôles, répartition, seuil séparé face au moteur, parcours
  dans l'appli avec dépôt, question, erreur et « Modifier », fichiers à une colonne). Suite complète : 223 tests.

## 0.9.24 — gros changement (12/11/2026), brasseurs d'air

- **Brasseurs d'air (fichier intérieur).** La fenêtre d'import propose « Brasseurs d'air » : aucun (par défaut),
  à saisir, ou limite corrigée du fichier. Quand ils tournent, la limite de confort est relevée de ΔθopBA
  (formule 2547) et le DH baisse ; les autres indicateurs (températures, nuits, vagues) ne changent pas.
  - **À saisir** : pièces brassées (séjour le jour, chambres la nuit, ou les mêmes brasseurs jour et nuit), puis
    niveau **simplifié** (vitesse d'air maximale, part brassée de la surface occupée) ou **fiche 8.32** (nombre,
    débit maximal et son caractère, surface desservie, surface et volume du logement). Gestion manuelle
    conventionnelle : marche à 27 °C, arrêt sous 25 °C, vitesse maximale à 31 °C sur la température opérative de
    l'heure précédente ; la nuit, vitesse intermédiaire et position de 23h gardée. Logement collectif (tableau 257).
  - **Limite corrigée du fichier** : une colonne dont le nom contient « corr » ; le DH se calcule sur cette limite
    (message si elle passe sous le seuil calculé).
- **Colonnes facultatives d'un fichier intérieur**, repérées par leur nom : « rad » (radiante), « air » (air, pour
  un fichier en opérative), « corr » (limite corrigée). La première autre colonne est la température du fichier ;
  le reste est ignoré, signalé. Le gain des brasseurs utilise l'air et la radiante de l'heure précédente ; sans
  elles, radiante = air (signalé).
- **Bandeau** : « brasseurs d'air (simplifié) · jour 0,85 m/s (33 %), nuit 1,03 m/s (100 %) ». **Export** : colonne
  `relèvement brasseurs {fichier} (°C)` après le seuil (le seuil est la limite corrigée) ; ligne « brasseurs
  d'air » dans la feuille `reglage_et_fichiers` de l'Excel.
- **Vérification** sur la sortie d'un moteur Th-BCE (logement H3 · TRACC +2,7 °C vague de chaleur, sans correction
  d'altitude) : sans brasseur 2 442,022 °C.h ; limite corrigée importée **1 438,031** °C.h, comme le moteur ;
  brasseurs simplifiés (jour 0,85 m/s et 33 %, nuit 1,03 m/s et 100 %, valeurs par défaut) **1 438,705** °C.h,
  en marche aux mêmes heures que le moteur sur les 8 760, relèvement à 0,05 °C près.
- **Correction de la méthode reprise** : en gestion manuelle, le déclenchement est θiifr+ + 1 °C (27 °C fixe), sans
  Δθconf_adapt, comme le moteur (243 heures de marche manquaient avec Δθconf_adapt).
- Code : `calcul/brasseurs.py` (nouveau, repris de `explorateur_Bbio_DH/moteur/brasseurs.py`, rendu autonome :
  `HYPOTHESES_BRASSEURS`, `Brasseur`, `Groupe` ; ajouts `brasseur_simplifie`, `groupe_depuis_saisie`,
  `appliquer_brasseurs`, `relevement_du_fichier`, `texte_brasseurs`) ; `SerieMeteo.composantes` et
  `SerieMeteo.brasseurs`, `_colonnes_interieur` dans `calcul/serie.py` ; `Analyse.relevement` dans
  `calcul/analyse.py` ; `_options_brasseurs` dans `interface/choix_fichier.py` ; `_importer_fichier` dans `app.py` ;
  bandeau et export.
- Tests : `tests/test_brasseurs.py` (21, tests d'origine du module) et `tests/test_brasseurs_interieur.py` (12,
  nouveau : recette moteur, colonnes facultatives, niveau simplifié, fiche 8.32, export, contrôles). Donnée :
  `tests/donnees/resultat_th_bce_H3_tracc_vdc.csv`. Suite complète : 191 tests.

## 0.9.22 — gros changement (12/11/2026), fichiers intérieurs

- **Import : météo ou intérieur.** La fenêtre d'import demande la nature du fichier. Un fichier **intérieur**
  (température d'un logement) demande en plus :
  - la **température** : opérative, ou air (avec une colonne radiante facultative, dont le nom contient « rad » :
    l'outil calcule alors l'opérative = 0,5·(air + radiante), formule 371 ; sans elle, l'air sert d'approximation,
    signalé) ;
  - la **température extérieure de référence** : un fichier météo du catalogue (RE2020, TRACC, Observations) ;
  - une **correction d'altitude** (°C, 0 par défaut) ajoutée au fichier extérieur.
- **Seuil de DH** : θrm, seuil adaptatif (26 → 28 °C le jour, 26 °C la nuit) et période de confort adaptatif sont
  calculés sur la température extérieure de référence, sur tout le fichier extérieur, puis alignés heure par heure
  sur le fichier intérieur (par mois, jour et heure si l'un des deux est une année type, par horodatage sinon).
  Un extérieur qui ne couvre pas toutes les heures intérieures est refusé avec un message. Un relevé intérieur de
  quelques jours peut avoir un DH RE2020 s'il a au moins 21 jours d'observations extérieures avant lui ; sinon,
  DH à seuils fixes 26/28 °C, signalé.
- **Indicateurs sur l'intérieur**, y compris les **vagues de chaleur**, détectées sur la température intérieure
  avec les seuils de la station du fichier extérieur. Bandeau des hypothèses : nature, type de température,
  « seuil calculé sur … (correction) ». Graphique de l'année : « Températures intérieures ».
- **Export** : colonne `T extérieure {fichier} (°C)` après `T` pour un fichier intérieur (CSV et Excel) ; feuille
  `reglage_et_fichiers` de l'Excel : nature, fichier extérieur et correction.
- **Vérification** : la T opérative du moteur Th-BCE importée en fichier intérieur, face à H3 Th-D − 0,5 °C, redonne
  932,893 °C.h et la limite de confort du moteur aux 6 748 heures occupées. Les fichiers météo ne changent pas
  (H1a Th-D : 886,850 °C.h).
- Les fichiers importés sous la forme `heure;T` sont notés « année type » (dates sans année dans l'export).
- Code : `calcul/interieur.py` (nouveau : `rattacher_exterieur`, `texte_exterieur`) ; `SerieMeteo.nature`,
  `exterieur`, `est_interieur` et `lire_fichier_importe(..., nature, type_temperature)` dans `calcul/serie.py` ;
  `calculer_dh(theta_rm_horaire=…, periode_horaire=…)` et `moyenne_glissante_exterieure(initialisation=
  "premier_jour")` dans `calcul/dh_re2020.py` ; `analyser()` ; `vagues_du_fichier()` ; fenêtre d'import
  (`_options_interieur` dans `interface/choix_fichier.py`, `_importer_fichier` dans `app.py`) ; export.
- Tests : `tests/test_interieur.py` (9, nouveau) : moteur Th-BCE retrouvé, intérieur égal à sa météo, air et
  radiante, couverture insuffisante, relevés datés face aux observations et à une année type, colonne
  d'export, vagues, refus d'un extérieur sur un fichier météo. Suite complète : 158 tests.

## 0.9.20 — gros changement (12/11/2026), occupation personnalisée, heure d'hiver, jour/nuit Th-BCE, export complet

### Occupation personnalisée

- **Réglages › « Modifier l'occupation… »** (visible quand « DH en occupation » est activé) ouvre une fenêtre de saisie :
  1. **semaine type** : grille 7 jours × 24 heures, en heure légale. Cases **vertes = présent**, **grises = absent**
     (comme le fond gris des absences dans les graphiques). Clic = inverser une case ; clic maintenu et glissé = peindre
     les cases survolées dans l'état de la première (les cases sautées par une souris rapide sont comblées) ; clic sur
     un jour ou une heure = toute la ligne ou la colonne. Total d'heures par jour, légende, infobulle par case
     (« Lundi 9h-10h · présent »). Préréglages : logement RE2020, bureaux 9h-18h, école, 24h/24 ; bouton « Copier le
     lundi sur lundi-vendredi » ;
  2. **semaines d'absence** : ruban des 53 semaines sous les mois, mêmes couleurs et mêmes gestes, infobulle avec les
     dates (« S31 · 30 juil. – 5 août », année conventionnelle). Préréglages août, vacances d'été scolaires
     (≈ 6 juillet - 31 août), Noël ; bouton « Aucune » ; liste des semaines absentes sous le ruban.
  Un résumé se met à jour en direct (heures par semaine, semaines absentes, heures occupées sur l'année type).
- **Effet** : une heure est occupée si sa case est verte ET si sa semaine n'est pas absente. Le scénario remplace le
  logement conventionnel dans les DH, les graphiques (fond gris des absences), l'onglet Comparer (même scénario pour
  les deux fichiers), l'onglet Créer, le bandeau des hypothèses et l'export. Il n'agit que si « DH en occupation » est
  activé. « Revenir au réglage RE2020 » le supprime.
- **Semaines** : du lundi au dimanche, S1 contient le 1er janvier ; année conventionnelle (1er janvier = lundi) : S53 se
  réduit au 31 décembre. Le numéro se déduit de la date de chaque heure, donc le scénario convient aussi aux relevés
  d'une année réelle (S1 et S53 peuvent y être incomplètes ; une 54e semaine éventuelle est rattachée à S53).
- **Pas de changement du calcul des DH** : le scénario est converti en masque booléen passé à `calculer_dh(occupation=…)`.
  La température extérieure lissée et la période de confort adaptatif ne dépendent pas de l'occupation : une absence
  hors de cette période (en hiver, par exemple) ne change aucun DH.
- Limite connue : le scénario personnalisé est gardé pour la session, pas dans la mémoire du navigateur.

### Heure légale de calcul : UTC + 1 l'hiver, UTC + 2 l'été

- **Constat** : le scénario d'occupation logement exporté heure par heure par un moteur Th-BCE (8 760 h, deux groupes
  identiques) différait du masque de l'outil sur **208 heures**, toutes hors de l'été : l'outil plaçait les absences en
  UTC + 2 toute l'année, le moteur en UTC + 1 l'hiver. Écarts selon l'hypothèse : UTC + 2 toute l'année 208 ;
  UTC + 1 toute l'année 306 ; UTC 820 ; changements d'heure officiels 2018 (25 mars, 28 octobre) 16 ; **heure d'été
  du 21 mars au 20 octobre : 0**.
- **Règle retenue** (hypothèses `decalage_heure_hiver` = 1, `jour_debut_heure_ete` = 80, `jour_fin_heure_ete` = 293) :
  année type en UTC → UTC + 2 du jour 80 (21 mars, 0h UTC) au jour 293 inclus (retour à l'heure d'hiver le 21 octobre
  à 0h UTC), UTC + 1 sinon. Le passage d'été est fixé à l'heure près par le scénario ; le retour d'hiver tombe sur un
  week-end sans absence (jours 292 à 294 possibles), 293 retenu. Relevé daté en UTC → heure française réelle
  (Europe/Paris). Fichier en heure légale → inchangé.
- **Portée : les calculs seulement** (choix du 12/11/2026). L'occupation, le jour / la nuit des DH, les journées
  (journée et semaine les plus chaudes) et les nuits utilisent l'heure légale de calcul ; le jour du changement
  d'heure compte 23 ou 25 heures et reste un jour complet. Les dates **affichées et exportées** restent sur une base
  continue de 8 760 h en UTC + 2 (pas d'heure manquante ni doublée) : en hiver, la colonne « heure » de l'export est
  donc en avance d'une heure sur l'heure légale de la colonne « occupé ».
- **Effet sur les DH : aucun** : les 84 fichiers du catalogue × 3 réglages (RE2020 en occupation, RE2020 24h/24,
  basic) donnent les mêmes DH à 0,0005 °C.h près (vérifié avant l'alignement du jour ci-dessous). La période de
  confort adaptatif est presque entièrement en heure d'été ; pour 26 fichiers elle déborde après le 20 octobre (4 à
  20 heures d'occupation différentes), sans DH à ces heures. Bandeau des hypothèses : « heure légale = UTC + 1 l'hiver,
  UTC + 2 l'été ».

### Jour et nuit alignés sur un moteur Th-BCE : les DH baissent de 1 à 4 %

- **Constat** : sortie horaire d'un moteur Th-BCE (logement, météo H3 Th-D) comparée à l'outil. θrm et occupation
  identiques ; la limite de confort chaud différait d'une heure le matin et le soir. Le moteur compte le jour pour
  « 6 < Hleg ≤ 22 » avec Hleg = heure légale de l'indice horaire (Hleg = IHJ + EHLO), soit les heures 7 à 22 ;
  l'outil lisait Hleg comme une heure de fin de pas et comptait 6 à 21.
- **Changement** : jour = `heure_debut_jour < Hleg ≤ heure_fin_jour` dans `calculer_dh()` et `masque_jour()`, et dans
  la formule du classeur `outils/construire_excel_dh.py`. Hypothèses `jour_debut` et `jour_fin` réécrites.
- **Résultat** : avec la même température extérieure, la limite de confort chaud de l'outil est **identique à celle du
  moteur aux 6 748 heures occupées** (écart ≤ 10⁻⁸ °C). DH sans système : 932,893 °C.h, égal au calcul du moteur avec
  sa limite non corrigée.
- **Nouvelles valeurs de référence** : H1a Th-D **886,850 °C.h** (avant 908,464) ; basic 26/28 °C sans occupation
  **1 052,795** (avant 1 074,935) ; H3 Th-D 1 606,095 (avant 1 659,722). Baisse de 0,6 à 3,2 % pour les fichiers
  RE2020, de 1,0 à 3,9 % pour les TRACC. Part de nuit des DH de H1a Th-D : 10 % (avant 17 %).
- **Ce que l'outil ne reprend pas** (données du bâtiment ou du projet) :
  - la **correction d'altitude** de la température extérieure : le moteur utilise H3 Th-D − 0,5 °C. Avec le fichier
    non corrigé, θrm est 0,5 °C plus haut et la limite jusqu'à 0,165 °C au-dessus ;
  - la **limite corrigée des systèmes** (2547, brasseurs d'air) : de +0,55 à +0,96 °C le jour et de +2,2 à +2,5 °C la
    nuit sur 894 heures. Le DH du moteur (399,253 °C.h) = max(T op − limite corrigée, 0) × occupation.

### Export

- **CSV horaire en pleine précision** : les valeurs horaires ne sont plus arrondies au millième. Pandas écrit la
  représentation la plus courte qui redonne exactement le flottant (`18,9798757918261`, sans bruit). Les indicateurs
  du CSV restent au millième (`839,145`). L'Excel était déjà exact.
- **Colonne `occupé`** (une par fichier, après `DH`) : 1 = logement occupé, 0 = absent, selon le scénario du réglage
  utilisé (semaine type et semaines d'absence comprises). C'est le masque exact passé au calcul des DH ; il vaut 1
  partout si « DH en occupation » est désactivé. Une colonne par fichier, car l'occupation dépend des jours de la
  semaine propres à chaque fichier. Cellule vide hors des jours d'un relevé court.
- **Colonne `id`** (première colonne, une seule même avec deux fichiers) : numéro de la ligne, 1 à 8 760 (8 784 pour
  une année bissextile, nombre de lignes pour un relevé), entier, dans l'ordre chronologique du tableau. Sert
  d'identifiant stable (tri dans Excel, jointures).
- Ordre des colonnes : `id; date; heure; T; seuil; DH; occupé` (T, seuil, DH, occupé répétés par fichier). Même tableau
  dans la feuille `horaire` de l'Excel. Onglet Exporter : description des colonnes sous l'aperçu.

### Code

- `calcul/occupation.py` (nouveau, sans Streamlit) : grilles, semaines, `dates_semaines_annee_type()`,
  `mois_des_semaines()` ; `masque_occupation(…, scenario=None)` dans `calcul/hypotheses.py` ;
  `reglage["occupation_perso"]` (None = logement).
- `interface/grille_cliquable.py` (nouveau composant Streamlit v2, HTML/JS inline, couleurs de `config/charte.py`) ;
  `interface/fenetre_occupation.py` (nouveau) : scénario en cours dans `occ_brouillon`.
- `calcul/serie.py` : `SerieMeteo.correction_hiver`, `horodatage_legal`, `decalage_legal` ; `heure_legale`,
  `jour_semaine` et `jour_annee` en heure de calcul ; `correction_heure_hiver()` ; `charger_serie()` et
  `lire_fichier_importe()` reçoivent `regle_hiver` (app.py : `regle_heure_hiver(hyp)` de `calcul/hypotheses.py`).
- `calcul/analyse.py` : `Analyse.occupe` (masque exact passé à `calculer_dh`) et `Analyse.avec_occupation` ; jours et
  nuits groupés en heure de calcul ; `occupation_periode()` pour le fond gris des graphiques (remplace
  `occupation_du_reglage()` dans les onglets Analyser et Créer).
- `export/export.py` : `DECIMALES_CSV_HORAIRE = None`, `DECIMALES_CSV_INDICATEURS = 3`, `COLONNE_ID`, `PREMIER_ID`.
- `calcul/dh_re2020.py` et `calcul/hypotheses.py` : jour = « début < Hleg ≤ fin » ; convention horaire réécrite en
  tête de `dh_re2020.py`.
- `docs/sources/hypotheses.xlsx` : 3 hypothèses ajoutées, `decalage_heure_ete`, `jour_debut` et `jour_fin` réécrites ; `config/hypotheses.csv`
  et les pages regénérés par `outils/convertir_docs.py` ; note de version dans `documentation.docx`.

### Tests

- `tests/test_occupation.py` (18), `tests/test_fenetre_occupation.py` (4) : le logement écrit comme scénario redonne le
  masque historique et le DH de référence ; dates et mois du ruban.
- `tests/test_heure_legale.py` (7, nouveau) : occupation logement **identique au moteur Th-BCE heure par heure**
  (`tests/donnees/occupation_th_bce_logement.csv`), heures du changement d'heure, jours de 23 et 25 h, DH inchangés,
  relevé daté en UTC, fichier en heure légale.
- `tests/test_moteur_th_bce.py` (5, nouveau) : sortie horaire d'un moteur Th-BCE
  (`tests/donnees/resultat_th_bce_H3_th_d.csv`) : météo = H3 Th-D − 0,5 °C, occupation et θrm identiques, limite de
  confort identique aux 6 748 heures occupées, écart de 0,165 °C sans la correction d'altitude, DH du moteur avec la
  limite corrigée.
- Valeurs de référence mises à jour (886,850 ; 1 052,795 ; part de nuit ; ampleurs ; conventions de jour des tests
  du module DH).
- `tests/test_export.py` (+6) : aller-retour CSV exact (`18,9798757918261`), ordre des colonnes, `occupé` (0/1,
  cohérent avec les DH, 1 partout sans occupation, 168 zéros consécutifs pour une semaine d'absence, une colonne par
  fichier), `id` (1 à 8 760, 8 784, relevé partiel, une seule colonne, relu en entier).
- Suite complète : 149 tests.

## 0.9.19 — correction (12/11/2026), import de fichiers exportés d'Excel

- **Lignes vides ignorées à l'import** : un CSV enregistré par Excel peut garder des milliers de lignes `;` sous les
  données (cas rencontré : 8 760 lignes utiles + 1 031 725 lignes vides, refusé comme « 1040485 trouvées »). Ces lignes
  sont retirées avant le comptage, avec l'avertissement « N lignes vides ignorées ». Une heure dont la température est
  vide reste un trou à combler (≤ 3 h), pas une ligne vide.
- Code : `lire_tableau()` dans `calcul/serie.py`. Tests : 2 cas ajoutés dans `tests/test_import_fichiers.py`.

## 0.9.18 — correction (10/11/2026), occupation du logement

- **Occupation conventionnelle du logement alignée sur les textes** : absents de 9h à 17h les lundis, mardis, jeudis et
  vendredis, de 9h à 13h le mercredi (avant : 10h à 18h et 10h à 14h, d'après un webinaire CEREMA). Source : annexe III
  de l'arrêté du 4 août 2021, fiche 4.1, et classeur des scénarios conventionnels du 29/04/2026 (usages 1 et 2).
- **Semaine inoccupée de décembre** : 4e semaine de décembre, soit les jours 358 à 364 de l'année. Sans effet sur le DH
  RE2020, compté pendant la période de confort adaptatif.
- **Les DH en occupation changent** pour tous les fichiers. Référence H1a Th-D : **908,464 °C.h** (avant : 839,145),
  retrouvée par un recalcul indépendant du module. Les DH 24h/24 et les autres indicateurs ne changent pas.
- Hypothèse `occupation_logement` : statut « sourcé » ; la mention « provisoire » disparaît de l'interface et de l'export.
- Code : `ABSENCES_LOGEMENT_RE2020`, `JOUR_DEBUT_INOCCUPATION`, `JOUR_FIN_INOCCUPATION` et `semaine_inoccupee()` dans
  `calcul/dh_re2020.py` ; `masque_occupation()` reçoit le jour de l'année. Classeur de `outils/construire_excel_dh.py` :
  paramètres `ABS_*` corrigés, `INOCC_DEBUT` et `INOCC_FIN` ajoutés.
- Tests : scénario comparé case par case au classeur, semaine de décembre, valeurs de référence recalculées (106 tests).

## 0.9.15 — correction (05/11/2026), colonne Ampleur de l'onglet Comparer

- Onglet Comparer : colonne **Ampleur** dans le tableau des indicateurs : valeur de l'écart, jauge et seuil. Écart en %
  ou dans l'unité selon l'indicateur, jauge aux couleurs de la pastille (hausse en rouge, baisse en bleu, trois
  intensités). Mode et seuils : `AMPLEUR_INDICATEURS` dans `config/reglages.py`.
- En-tête de la colonne Écart : deux points aux couleurs des fichiers, noms au survol, pour une colonne plus étroite.

## 0.9.14 — version de test (05/11/2026), indicateurs de vague de chaleur

- **2 nouveaux indicateurs** (cartes, Comparer, Exporter) : `vdc_severite` (somme des sévérités de toutes les vagues
  du fichier, °C.j) et `vdc_nombre` (nombre de vagues ; détail : jours de vague et plus longue vague). Calcul dans
  `calcul/vagues_chaleur.py`, méthode Météo-France (seuils Spic, Sdeb, Sint de la station).
- Fichiers concernés : RE2020 et TRACC (station de la zone) et observations de la même station (numéro de poste) ; les
  autres restent à « — ».
- **Graphique des vagues de chaleur** tout en bas des onglets Analyser et Comparer (`interface/graphiques_vagues.py`) :
  température moyenne du jour, seuils Spic / Sdeb / Sint de la station, vagues sur fond teinté, sévérité en aire
  colorée, durée et sévérité de chaque vague. Comparer : les deux fichiers sur un seul graphique, seuils en gris
  s'ils sont communs, sinon dans la couleur de chaque fichier.
- Mémoire du navigateur : un nouvel indicateur s'ajoute à la fin de l'ordre des cartes gardé d'une visite à l'autre
  (les cartes de vague de chaleur n'apparaissaient pas pour qui avait déjà ouvert l'outil) ; un indicateur retiré reste
  retiré.
- **Logo et favicon** : hexagone indigo en 6 triangles à la place du rond, onde blanche conservée
  (`interface/composants.py`, `interface/favicon.svg`, `interface/favicon.png`).
- Documentation Word à jour (fichiers TRACC, versions 0.9.11 à 0.9.14) : le contrôle « Documentation à jour » de GitHub
  repasse.
- Seuils des 8 stations calculés par l'Action « Seuils vagues de chaleur » (normales 1991-2020) :
  `config/seuils_vague_chaleur.csv` et onglet `stations_vague_chaleur` de `hypotheses.xlsx`.
- Fusion du dossier de travail `vulgarisateur_DH 9.11 vague de chaleur` : indicateurs ajoutés à `hypotheses.xlsx` et
  `config/indicateurs.csv`, tests et TODO repris ; le code de calcul était déjà en place.

## 0.9.12 — version de test (04/11/2026), fichiers TRACC

- **48 fichiers TRACC** au catalogue : 8 zones × +2, +2,7 et +4 °C, avec ou sans vague de chaleur
  (`donnees/meteo/TRACC/<zone>/tracc_plus2_0.csv` … `tracc_plus4_0_vdc.csv`), format `heure;T` en UTC, température à 2 m.
- `outils/convertir_tracc.py` les produit depuis le dossier `TRACC/` (non publié, ajouté au `.gitignore`).
- Valeurs de la source non corrigées : maxima au-dessus de 46 °C signalés dans la description de 4 fichiers.
  Coordonnées reprises des lignes RE2020 (longitude de Carpentras fausse dans la source).

## 0.9.11 — correction (04/11/2026), onglet Accueil et favicon

- Nouvel onglet **Accueil**, ouvert au démarrage : à quoi sert l'outil, trois notions (8760 heures, météo ou
  climat, degrés-heures), les données, les limites et les liens utiles (carte des zones climatiques, wiki des
  données météo, fichiers RE2020 officiels, code). Bouton vers l'onglet Méthode & sources.
- Texte dans `docs/accueil.md` (modifiable sans toucher au code) ; affichage `interface/onglet_accueil.py` ;
  titres sur fond coloré et notions en encadrés caramel (`interface/style.css`). Pas de nom de fichier dans le
  haut de page de l'Accueil, aucun calcul lancé.
- **Favicon** : le logo de l'en-tête (onde blanche sur rond indigo) remplace le soleil ☀
  (`interface/favicon.png`, source `interface/favicon.svg`).
- Test de l'interface : le DH de référence est vérifié dans l'onglet Analyser (l'app s'ouvre sur l'Accueil).

## 0.9.10 — version de test (03/11/2026), fenêtre de choix en carte

**Fenêtre « Changer de fichier »**, pour toutes les familles du catalogue (RE2020, Observations, puis TRACC) :
- mini carte de France des zones climatiques, teintées du vert au corail selon le DH du fichier « Th-D canicule »
  de la zone (réglage RE2020) ; étiquette « zone · nombre de fichiers » ; un point par station ;
- clic sur une zone (étiquette ou département) : la liste ne garde que cette zone ; nouveau clic ou
  « ✕ Toutes les zones » : tout revoir ;
- fichiers listés par zone : nom, barre et chiffre du DH, nuits ≥ 20 °C ; clic = fichier choisi ;
- barres de DH sur une échelle commune (0 à 3 300 °C.h, `DH_ECHELLE_CHOIX`), dégradé vert → caramel → corail
  (nouvelle couleur `VERT` dans la charte) ; légende discrète.
- Pastilles « zone · n » légèrement transparentes, placées automatiquement dans leur zone sans recouvrir un point
  ni une autre pastille (au plus près de leur place habituelle).
- Remplace la grille schématique des zones RE2020 et les cartes de fichiers (gardées pour la recherche et les
  fichiers importés). Composant `interface/carte_zones.py` (`st.components.v2`).

**Catalogue** : colonnes facultatives `departement`, `latitude`, `longitude` (position du point ; à défaut,
centre du département puis de la zone). Coordonnées renseignées pour les 8 stations de la carte
zones-climatiques-re2020 ; département renseigné pour tous les fichiers.

**Observations** (20 stations) :
- 5 stations ajoutées : Strasbourg-Botanique (centre-ville, H1b), Clermont-Ferrand (aéroport, H1c),
  Toulouse-Blagnac (aéroport, H2c), Montpellier et Perpignan (aéroport, H3).
- Noms clairs « Station (emplacement) » : ville, centre-ville, périphérie, aéroport ou aérodrome ; nouvelle colonne
  `emplacement` ; fichiers et identifiants renommés en conséquence (ex. `lille_lesquin_aeroport_2026.csv`).
- Coordonnées, altitude, emplacement et distance au centre-ville de toutes les stations repris de la synthèse
  Météo-France du 03/11/2026 (description du fichier).

## 0.9.9 — correction (03/11/2026), fichiers météo

- Famille « Relevés » renommée **« Observations »** ; dossier `donnees/meteo/Observations/`.
- 15 observations ajoutées, 1er mai – 30 septembre 2026, horaires, Météo-France, heure UTC, au moins une par
  zone : **Trappes**, **Paris-Montsouris**, Roubaix, Lille-Lesquin (H1a), Nancy-Essey (H1b), Lyon Tête d'Or,
  Mâcon (H1c), Rennes (H2a), Tours, Angers, Nantes (H2b), Agen, Bordeaux-Paulin (H2c), Carpentras (H2d),
  Marignane (H3). Trappes : température reconstituée du 6/07 7h au 17/07 8h UTC (trou de mesure).
- Onglet Comparer : le haut de page affiche les deux fichiers, chacun dans sa couleur (fichier 1 à gauche,
  second fichier à droite).
- Relevés Trappes et Paris-Montsouris de mai 2026 **retirés du catalogue** : 16 fichiers RE2020 restent.
  Le relevé Trappes reste dans `tests/donnees/` comme jeu de test d'un relevé partiel (tests inchangés).

## 0.9.8 — version de test (01/11/2026), audit du code

Résultats inchangés : les 10 indicateurs des 18 fichiers du catalogue, sous 4 réglages, et les 8 graphiques ont
été comparés avant / après (valeurs, textes, mini-graphiques et graphiques identiques ; non-régression
839,145 °C.h). Seul ajout visible : la bulle « i » des cartes de nuit signale que les heures de nuit (22h-6h)
sont une hypothèse de l'outil.

**Indicateurs « en plugin »**
- Un fichier par indicateur dans `calcul/indicateurs/` (`dh.py`, `nuits_20.py`…), découvert automatiquement ;
  la teinte, l'icône et la carte principale sont déclarées dans le fichier. Modèle commenté : `_modele.py`.
  Marche à suivre dans le README (« Ajouter un indicateur »).
- Le contexte de calcul commun (DH horaire, jours, nuits, journée et semaine les plus chaudes, plus longue suite
  de nuits) est dans `calcul/analyse.py` ; le calcul qui était dans l'interface y a été déplacé.

**Import de fichiers plus sûr**
- Dates `01/06/2026` lues au format français (1er juin), avec un avertissement : elles étaient lues comme le
  6 janvier, sans message.
- Messages clairs en français pour un fichier vide, d'une seule colonne, de longueur inattendue, avec une
  température ou une date illisible (un fichier d'une colonne faisait planter la page).
- Taille limitée à 5 Mo, 5 imports par visite ; nom du fichier nettoyé ; deux imports du même nom ne
  s'écrasent plus.

**Rapidité**
- `pythermalcomfort` n'est plus installé avec l'outil : son chargement retardait d'environ 11 s chaque
  démarrage en ligne. La formule (identique) est dans `calcul/confort_ptc.py` ; la librairie reste la
  référence des tests (`requirements-dev.txt`, `tests/test_confort_ptc.py`).
- Graphiques gardés en mémoire (cache) : un graphique déjà construit se réaffiche en ≈ 15 ms au lieu de
  ≈ 200 ms (annuel, cumul des DH…).
- Les caches se renouvellent quand un CSV de `config/` est régénéré, sans redémarrer l'outil.

**Sécurité, robustesse**
- En ligne, une erreur n'affiche plus la trace Python (chemins du serveur) mais une courte référence ;
  `METEO_DEBUG=1` remet la trace complète en local.
- `.gitignore` complété (`.venv/`, `.env`, `.streamlit/secrets.toml`, paquets Git…).
- Versions de pandas, numpy et openpyxl bornées ; `requirements-dev.txt` pour les tests et la documentation.
- Séries du catalogue partagées entre visiteurs en lecture seule.

**Lisibilité**
- `config/charte.py` : couleurs, police et dimensions (retirées de `config/reglages.py`) ;
  `interface/style.css` : la feuille de style, sortie du code Python.
- `graphiques.py` découpé en `graphiques_communs.py`, `graphiques_analyse.py` et `graphiques_comparaison.py` ;
  cartes d'indicateurs dans `interface/cartes.py` ; menu des réglages dans `interface/menu_reglages.py`.
- Valeurs écrites en dur passées dans `hypotheses.xlsx` : repères 350 / 1 250 °C.h du cumul des DH (statut
  « à préciser » : article de l'arrêté à citer), heures de nuit et période d'été des textes des cartes,
  durée de la semaine de l'onglet Créer.
- Un seul scénario d'occupation (celui de `calcul/dh_re2020.py`) au lieu de deux copies.
- README : lien vers l'outil en ligne, formats d'import, « Ajouter un indicateur », « pythermalcomfort ».

**Tests**
- 57 tests (33 avant) : registre des indicateurs, import de fichiers mal formés, plus longue suite de nuits,
  ouverture de chaque onglet (Streamlit AppTest), référence pythermalcomfort.
- GitHub Actions (`.github/workflows/tests.yml`) : documentation à jour, tests et pip-audit à chaque envoi.

## 0.9.7 — version de test (01/11/2026), corrections

- Graphique de l'année (Analyser) simplifié : plus de bandes ni de points violets, ni d'étiquette « nuit la plus
  chaude » ; les nuits ≥ 20 °C sont des barres bleu clair dans une bande sous les DH (bleu nuit foncé, plus
  hautes, si ≥ 24 °C), étiquetées à gauche. Titre « Températures fichier · <fichier> », sous-titre = les trois
  indicateurs. Axe des DH du jour jusqu'à 300 °C.h (plus si un jour dépasse), graduations de 50.
- Axe des DH de la couleur des barres (caramel) sur tous les graphiques.
- « Température(s) extérieure(s) » devient « température(s) fichier » dans le code et la documentation
  (sauf `calcul/dh_re2020.py`, où le paramètre `t_exterieure` est bien la température extérieure de la
  formule RE2020). L'outil est fait, en base, pour des températures extérieures, mais accepte tout fichier
  horaire, y compris des températures intérieures simulées (README, page « Ce que mesure l'outil »).

## 0.9.5 — version de test (01/11/2026), corrections

- Fenêtre de choix : les tuiles de zone et de fichier sont cliquables sur toute leur surface (le bouton
  transparent n'avait que la largeur de son texte : seule la partie gauche réagissait).
- Menu : retour à la carte du fichier en cours de la 0.9.2 (seul le bouton « Changer de fichier » l'ouvre),
  sans pastille rouge.
- Graphique de l'année (Analyser) : nuits ≥ 20 °C en bandes violettes claires, avec un point au minimum de
  chaque nuit (plus foncé pour les nuits ≥ 24 °C).
- Console Windows : le message sans conséquence « ConnectionResetError [WinError 10054] » (connexion fermée
  par le navigateur) n'est plus affiché.
- **Réglage d'occupation** : à la première ouverture après le démarrage, l'outil pouvait passer en « 24h/24 »
  (DH 1 133 au lieu de 839 pour H1a Th-D) : la mémoire du navigateur relançait la page pendant le premier calcul
  et Streamlit perdait l'état du bouton replié. Le réglage est maintenant gardé à part des boutons (8 premières
  ouvertures sur 8 correctes) ; « Revenir au réglage RE2020 » remet aussi l'affichage des boutons.

## 0.9.4 — version de test (01/11/2026)

- Bouton de repli du menu toujours visible, flèche blanche ; survol de « Réglages » : indigo éclairci.
- Sources retirées sous les graphiques (elles restent dans l'export et l'onglet Méthode & sources).
- Toute la carte du fichier en cours (menu de gauche) ouvre la fenêtre de choix, pas seulement son bouton.
- Pastilles rouges retirées devant le nom du fichier (menu et en-tête).
- Nouveau pied de page : « Indicateurs calculés sur la base de fichiers climatiques - Météo & Chaleur
  version … - Guillaume Meunier - Code Source » (lien vers le dépôt GitHub).
- README réécrit (partie utilisateurs / partie développeurs, schéma, installation sans activation sous
  Windows) avec une capture `docs/capture-accueil.png`.

## 0.9.2 — version de test (01/11/2026)

Retours du 31/10 et du 01/11, avec le style de l'image envoyée (logo en onde, titres de menu en pastilles indigo,
onglets cerclés).

- **Onglet ④ Exporter** (`interface/onglet_exporter.py`, `export/export.py`) : 1 ou 2 fichiers (le 2ᵉ = second
  fichier de Comparer), avec ou sans indicateurs, avec ou sans données horaires ; copier-coller en tableau (Excel,
  Word) ou en texte (mail) ; CSV « Excel français » (indicateurs en tête, 8 760 heures, valeurs au millième) ou
  Excel .xlsx. Réglage, version et sources inscrits. L'export du menu de gauche est retiré.
- **Haut de page fixe** jusqu'au nom du fichier (en-tête, barre des onglets, nom du fichier).
- **Plus rapide** : seul l'onglet ouvert est calculé ; la navigation dans Méthode & sources ne recalcule que la page
  de documentation (fragment).
- Menu : réglages dans une partie repliée par défaut ; titres « Fichier météo » / « Réglages » en pastilles indigo.
- Ordre par défaut des cartes : DH, heures > 28 °C, DH nuit, nuits tropicales, nuits tropicales consécutives,
  nuits ≥ 24 °C, température moyenne, température moyenne nocturne (hypotheses.xlsx).
- Semaine la plus chaude : sans légende (couleurs expliquées dans le sous-titre) ; semaine et journée : axe des DH
  plus bas, barres plus hautes.
- Comparer : **graphique des nuits chaudes, nuit par nuit**, avec la plus longue suite de nuits tropicales encadrée.
- Mémoire du navigateur (`streamlit-extras` local_storage_manager) : dernier fichier, récents, lignes, ordre des cartes.
- Erreurs lisibles : message en français + détail copiable (try/except natif ; l'extra « exception_handler »
  ne fonctionne plus avec Streamlit 1.66).
- Tests : `tests/test_export.py`.
- requirements.txt : Plotly 7.1.0 (Plotly 5.22.0 bloquait l'installation de streamlit-extras, qui exige 5.23 ou plus).

## 0.9.0 — version de test (29/10/2026)

On approche d'une version finale. Validé : fond teinté des cartes, DH par jour sur l'année, heure légale des maximums.

- **Choix du fichier météo dans une fenêtre dédiée** (`interface/choix_fichier.py`) :
  - menu de gauche allégé : carte du fichier en cours, bouton « Changer de fichier », fichiers récents ;
  - recherche dans toutes les familles ; familles en onglets (RE2020, Relevés, TRACC à venir, Importés, + Importer) ;
  - zones RE2020 sur une carte schématique, barre = DH du fichier « Th-D canicule » (réglage RE2020) ;
  - fichiers en cartes cliquables avec usage et 3 chiffres clés (DH, nuits ≥ 20 °C, T max) ;
  - « Analyser ce fichier » / « Comparer avec le fichier en cours » ; la même fenêtre choisit le second fichier de Comparer.
- Créer : « + Comparer comme fichier C » ouvre directement l'onglet Comparer avec le fichier créé.
- Tests : `tests/test_choix_fichier.py` (carte des zones, second fichier par défaut, recherche).

## 0.8.4 — version non fonctionnelle (29/10/2026)

Retours des 24 (soir), 26 et 28 octobre ; style inspiré d'un tableau de bord épuré (cartes blanches arrondies
sur fond gris chaud, carte principale en couleur pleine, mini-graphiques et jauge dans les cartes, pastilles d'écart).

- Graphiques : titre des axes (« °C », « °C.h ») à l'horizontale au-dessus de la graduation la plus haute ;
  dates en français au format long sur tous les axes ; DH de chaque jour en barres jaunes sur l'année.
- Nom du fichier en gros sous la barre des onglets ; « Méthode DH » devient « Seuils d'inconfort pour le DH ».
- Cartes : ordre au choix (menu « Indicateurs affichés »), fond teinté de la couleur de la carte, DH en rouge,
  nuit en foncé, températures moyennes à 1 décimale, mini-graphique par mois, jauge « part des DH la nuit ».
- Comparer : fichier de l'onglet Analyser en corail, second fichier en bleu canard (cartouches, tableau, courbes) ;
  écarts en pastilles ; nuits les plus chaudes annotées ; journée **et** semaine les plus chaudes superposées avec
  traits 20 / 28 °C, fond orangé au-dessus de 28 °C, bleu en dessous de 20 °C.
- Fichiers météo classés par famille (RE2020, TRACC à venir, Relevés, Importés) : famille → zone → fichier.
- Windows : pyarrow figé dans requirements.txt ; l'outil fonctionne sans pyarrow (formulaire simple dans Créer).

## 0.8.0 — version non fonctionnelle (23/10/2026)

- Remplacement de l'ancienne app Dash par l'interface Streamlit « Météo et Chaleur ».
- Onglets Analyser, Comparer, Créer jour / semaine, Méthode & sources.
- 18 fichiers météo : 8 zones × Th-BC et Th-D (RE2020) + relevés Trappes et Paris-Montsouris mai 2026.
- Indicateurs : DH (RE2020 ou basic 26/28, avec ou sans occupation), DH nuit, nuits ≥ 20 °C et ≥ 24 °C,
  journée la plus chaude (T moyenne / T max), semaine la plus chaude (T moyenne / moyenne des T max / pointe T max).
- Droite de confort adaptatif via pythermalcomfort 4.6.2 ; non-régression H1a Th-D = 839,145 °C.h.
- Documentation éditable : `docs/sources/documentation.docx` et `hypotheses.xlsx`, convertis par `outils/convertir_docs.py`.
- Export CSV (série horaire) et Excel (indicateurs, horaire, journalier, hypothèses, réglage).
- Retours du 24/10 intégrés (toujours 0.8.0, à la demande) :
  - menu de gauche à nouveau rappelable une fois replié ; lien « Méthode & sources » actif ;
  - année : moyenne journalière + bande min-max rouge clair + horaire fin, Tmax et nuit la plus chaude annotées ;
  - semaine / journée : date complète et DH de la période dans le titre, jours de la semaine, heures d'absence
    grisées (scénario provisoire), axe DH jaune foncé, pas de lignes horizontales ajoutées ;
  - « θrm » renommé « température extérieure lissée » ;
  - nouveaux indicateurs : heures > 28 °C, nuits tropicales consécutives (max), température moyenne et
    température moyenne nocturne (été 1/06-30/09) ; DH semaine / jour retirés des cartes ;
  - Comparer : noms des fichiers à la place de A / B, colonne « Écart … par rapport à … », colonne barres
    supprimée, été superposé plus haut avec maximums annotés, journées les plus chaudes superposées ;
  - style inspiré du graphique de référence H1a Trappes (titre + sous-titre, source en pied, mois en gras).
- Pas encore fait : boîte aux lettres GitHub et Actions, import multi-séries, version anglaise.
