# Banc de recette partagé (lot 6B)

Recette réelle des installeurs et des mises à jour, en CI (`.github/workflows/recette.yml`, lancement manuel) ou sur
une machine de recette jetable. Une compilation réussie n'est jamais une recette réussie : seuls comptent les contrôles
exécutés sur l'application installée, chacun **réussi**, **échoué**, **partiel** ou **non couvert**.

## Règles

- Aucun secret ni aucune clé de production : clé de signature de test créée par `preparer.py --cle`, transmise à la
  seule commande `tauri build`, supprimée par `compiler.sh` ; garde contre toute variable `TAURI_SIGNING_*` ou
  `APPLE_*` préexistante ; identifiant de la clé de test comparé à celui de la production (`A8FB709CA44EBE03`).
- Configuration de recette hors du dépôt (versions `1.6.0-recette.1` et `.2` sous Linux, `1.6.0-1` et `1.6.1-1` sous
  Windows, adresse `https://localhost:8443/updates/latest.json`, clé publique de test), passée à `tauri build --config`
  et à `updater-manifest.mjs --config` ; le dépôt, `tauri.conf.json` et la version officielle restent intacts.
- Versions Windows contrôlées avant toute clé (`preparer.py --versions`) : pré-version numérique (65535 au plus) et
  troisième champ différent, seul moyen d'obtenir une véritable montée de version pour Windows Installer (il ignore
  le quatrième champ).
- Clé supprimée à la sortie de `compiler.sh` quelle qu'elle soit ; à l'écran, extraits de journaux passés par
  `masquer.py` seulement (aucune matière de clé affichée, même si un outil l'imprimait en cas d'erreur).
- Autorité HTTPS de recette par job (`preparer.py --tls`). Linux : transmise par `SSL_CERT_FILE`, jamais installée.
  Windows (le vérificateur TLS de l'application ne lit que le magasin du système) : `--contraintes-nom` (nom unique,
  contraintes de noms critiques `localhost` et `127.0.0.1`, un jour, clé de l'autorité supprimée dès le certificat du
  serveur signé), importée dans le magasin racine de la machine du runner par le scénario, retirée par son bloc final
  puis par `nettoyage_windows.py` (étape `always()`, en échec si elle subsiste). Les contraintes de noms limitent
  l'usage de l'autorité sans constituer une garantie absolue : seul son retrait met fin à la confiance. Aucune
  vérification TLS n'est désactivée.
- Dépôt d'artefact : journaux masqués, puis `garde_artefact.sh <source> <dossier validé>` (aucune clé, aucun
  certificat privé, aucun fichier de clé) ; le dossier validé, seul déposé, n'existe que si le garde a réussi, et
  chaque `upload-artifact` est conditionné à la réussite de l'étape de son garde.
- Validation locale des témoins généraux (`temoins.py`) : sous root ET sous un compte non-root, dans les conditions
  du job « plan » (voir « Exécution locale ») ; validée seulement si les deux exécutions réussissent avec les mêmes
  témoins. Root passe outre les permissions et masque les défauts de restauration (recette nº 5).
- Rapports stricts (`resume.py`) : un rapport interrompu, incomplet, en double ou à statut inconnu n'est jamais
  réussi ; une campagne sans scénario est refusée.
- `voie_linux.sh` modifie le système (compte, règle polkit ou sudoers) : machine jetable seulement. De même, le
  scénario Windows installe Fontshift, importe puis retire une autorité et active le temps du scénario la
  journalisation détaillée de Windows Installer : runner ou machine jetable seulement.
- Prévalidation Windows (case `windows_prevalidation`, et obligatoire dès qu'un scénario Windows est coché) : témoins
  des gardes (`temoins.py --garde-windows`) sur un vrai runner `windows-2025`, sans compilation, sans clé, sans secret
  ni artefact, bornée dans le temps ; toute compilation Windows l'attend et n'a pas lieu si elle échoue (campagne en
  échec). Une prévalidation réussie ne valide pas la recette native : rien n'y est installé ni lancé. Seule, elle ne
  produit aucun résumé (aucun scénario attendu) ; l'issue de la campagne est la sienne. Niveau 1 validé
  définitivement par la recette nº 8 : gardes et témoins des gardes ne changent plus sans incident réel.
- Banc Windows à vide (case `windows_a_vide`, niveau 2, `banc_windows.py`) : après une prévalidation réussie, sur un
  vrai runner `windows-2025`, outils du banc éprouvés par les fonctions de la recette native, sans compiler, installer
  ni lancer Fontshift, sans session WebDriver ni installeur ; chaque contrôle exige une valeur relue égale à
  l'attendue. Succès seulement si chacun des contrôles attendus figure une seule fois avec un statut admis (jamais de
  succès par omission). Rapport et artefact distincts (`banc-windows-a-vide`, scénario inconnu du résumé,
  « recette-native » toujours non couvert) : un banc réussi ne valide pas la recette native. Shell de session absent :
  partiel accepté au niveau 2, arbitrage obligatoire avant toute campagne NSIS. Nettoyage après un échec provoqué :
  seuls les processus identifiés comme ceux du banc (parent, date de création, exécutable) sont arrêtés, quoi qu'il
  arrive (même si `nettoyage_windows.py` échoue ou dépasse son délai), un par un, identité revérifiée sur un relevé
  récent et valide de l'observateur avant chaque arrêt, et de nouveau par le nettoyage final (identification refaite
  si elle est absente ou partielle, identités établies conservées, défauts rapportés) ; l'absence de processus résiduels n'est conclue que
  sur un tel relevé. Banc réussi : son rapport doit figurer dans le dossier validé par le garde, avant le dépôt
  (`banc_windows.py --verifier-depot`).
- Lectures impossibles sous Windows : sur le runner (administrateur, jeton élevé), Git Bash active les privilèges
  de sauvegarde et lit à travers toute ACL (recette nº 4). Les témoins éprouvent donc le refus d'une ACL avec le garde
  lancé sans ces privilèges (`--sans-sauvegarde --delai=N` : absence prouvée par une sortie de `whoami` concluante,
  sinon code 125 sans rien exécuter ; commande bornée, 124 au-delà), et le refus d'un fichier ou dossier verrouillé
  (ouverture exclusive) avec le garde lancé comme dans le workflow. L'ACL est levée par restauration exacte des
  descripteurs sauvegardés (SetSecurityInfo, héritage maîtrisé, fixtures des témoins seulement), vérifiée par
  relecture. Un fichier tenu en lecture seule reste lisible par Git Bash (intention de sauvegarde) : copie validée
  identique octet pour octet, ou refus attribuable ; tenu en écriture : refus exigé. Précondition relevée par les lecteurs du garde
  (lisible avant, illisible pendant, lisible après), établie seulement par la sonde elle-même (toute erreur
  d'exécution est indéterminée) ; refus reconnu seulement s'il est prononcé par le garde ; restriction levée en
  `finally` et contrôlée.
- Windows : Python en mode UTF-8 (`PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`, posés par les quatre jobs Windows) ; sans
  eux, chaque script du banc s'arrête au démarrage avec la cause (`commun.exiger_utf8`), au lieu d'échouer au premier
  caractère hors de cp1252. Sorties lues en UTF-8 explicite (Node, PowerShell sans BOM) ; un octet invalide est une
  erreur, jamais remplacé ; `masquer.py` en filtre conserve à l'identique les octets d'un journal non UTF-8.
- Windows : Selenium et ses 16 dépendances installés par empreintes seulement (`exigences-windows.txt`,
  `pip --require-hashes --only-binary :all: --no-deps`) ; msedgedriver de la version exacte du moteur WebView2 (celui
  de l'image, sinon téléchargé depuis `msedgedriver.microsoft.com` et accepté avec une signature Authenticode valide
  de Microsoft) ; jamais `Win32_Product` (registre de désinstallation et interface de Windows Installer, en lecture).

## Fichiers

| Fichier | Rôle |
|---|---|
| `preparer.py` | `--cle --formats deb,appimage,rpm` (workflow, R1-a) : clé de test, configurations A et B ; `--tls` : autorité et certificat. Le `.rpm` est un format de recette interne, non distribué en 1.6.0 (arbitrage O5). |
| `compiler.sh` | Compilations de publication A puis B signées par la clé de test ; installeurs dans `builds/A` et `B` ; clé supprimée. |
| `publier.py` | Lot de B sous les noms fixes, manifeste fabriqué puis validé (`--config`, `--targets`). |
| `serveur_https.py` | Serveur `https://localhost:8443` du site de recette, journal des requêtes (`/_log`). |
| `voie_linux.sh` | Compte « recette » sans droit sudo ; voie `pkexec` (règle polkit limitée à `dpkg -i` du paquet de mise à jour) ou `sudo` (règle sudoers limitée à la même commande, journalisée). |
| `parcours.py` | Parcours commun A → B : manifeste, lancement, vérification automatique, préférences, conversion, artefact altéré refusé, installation, voie, redémarrage, B relancée. |
| `scenario_deb.py` | `.deb`, voie `pkexec` ou `sudo` ; preuves : journal polkit ou pkexec, journal sudo, empreinte de `/usr/bin/fontshift` comparée au binaire extrait de B, version du paquet. |
| `scenario_appimage.py` | AppImage : réutilisation du banc, parcours essentiel (campagne complète acquise au lot 5). |
| `parcours_windows.py` | Parcours A → B sous Windows : langue française choisie dans Réglages, rien d'installé avant le clic sur « Installer et redémarrer », A fermée d'elle-même, pilotes arrêtés, relance par l'installeur prouvée avant toute nouvelle session WebDriver, B (version, préférences, à jour). |
| `scenario_windows.py` | `--format nsis` (par utilisateur) ou `msi` (par machine) : contexte, empreintes de référence extraites des installeurs (7-Zip, installation administrative), autorité (refus attribuable à la validation du certificat, puis acceptation), installation de A, pilote de la version du moteur relue après elle, parcours ; sessions en mode d'attachement documenté par Microsoft (recette nº 12) : le banc lance l'application installée avec le seul commutateur de recette `--edge-webview-switches=--remote-debugging-port=9223` (référence du processus conservée), attend `/json/version`, valide la réponse (moteur de la version exacte du pilote, point d'accès local) et son attribution (écoute limitée à la boucle locale, tenue par le navigateur WebView2 enfant de l'application lancée), puis ouvre la session sur `debuggerAddress` ; aucun dossier imposé : sessions A et B et relance native partagent le profil réel de l'application ; en fin de scénario, succès ou échec, applications lancées encore actives arrêtées et absence de toute écoute sur le port relue en IPv4 et IPv6 (un relevé en échec ne vaut jamais absence ; contrôle obligatoire `port-debogage-ferme`) ; preuves au rapport (registre, produits Windows Installer, événements, processus, dont ceux de WebView2) ; session non créée : erreur et ses notes, terminaison des pilotes sur relevé frais, processus rattachés au banc (ligne de commande des seuls processus du banc), DevToolsActivePort relevé après l'arrêt des pilotes (absence non probante), requêtes du serveur ; limites déclarées (UAC, compte standard, SmartScreen et Authenticode, Windows client). |
| `windows.py` | Outils Windows : registre (HKLM et HKCU, vues 64 et 32 bits), Windows Installer (lecture seule), observateur de processus, preuve de la relance, unicité, pilote Edge, autorité, extraction. |
| `nettoyage_windows.py` | Fin de job Windows, quoi qu'il arrive : autorité de recette retirée (échec si elle subsiste), journalisation de Windows Installer retirée. |
| `banc_windows.py` | Banc Windows à vide (niveau 2, ne valide pas la recette native) : environnement, privilèges, shell de session, Selenium épinglé (pip check limité aux paquets épinglés), tauri-driver 2.1.0, moteur WebView2 et pilote exact, `/status` des deux pilotes, observateur sur leurs processus réels, registre et Windows Installer en lecture seule, journalisation de Windows Installer, TLS (refus, acceptation, retrait, refus de nouveau), nettoyage après un échec provoqué, nettoyage final ; verdict strict, rapport distinct ; `--verifier-depot` : rapport réussi exigé dans le dossier validé. |
| `exigences-windows.txt` | Selenium 4.54.0 et ses dépendances pour CPython 3.13 Windows x64, versions et empreintes. |
| `resume.py` | Rapports JSON → tableau Markdown (`GITHUB_STEP_SUMMARY`) ; marqueur de fin, contrôles obligatoires et limites déclarées (`commun.SCENARIOS`), doublons, statuts ; verdict sur le périmètre, non couverts à part ; réussite seulement si chaque scénario attendu est réussi. |
| `garde_artefact.sh` | Contrôle un dossier (clé PEM ou minisign, fichier de clé Tauri, fichiers de clé par leur nom, sans distinction de casse) et ne crée le dossier validé à déposer qu'en cas de succès ; structure de la source contrôlée, copie dans un dossier neuf et privé, inspection complète de cette copie, seule validée (les octets inspectés sont les octets déposés, recette nº 6) ; refuse toute inspection incomplète (code de grep autre que 0 et 1, erreur de find, lien symbolique, fichier spécial ; sous Windows, tout point d'analyse — lien, jonction — et toute erreur du parcours PowerShell) ; noms de fichiers seulement dans ses messages. |
| `masquer.py` | Masque toute suite de type clé et tout en-tête de clé secrète dans un texte ou des fichiers : suite base64 de 40 caractères ou plus à casse mêlée et à chiffres, quel que soit son nombre de « / », sauf chemin lisible (éléments en forme de mots, 4 caractères en moyenne au moins) ; empreintes hexadécimales conservées (recette nº 12). |
| `temoins.py` | Témoins négatifs du banc (garde, masquage, compilation simulée, conditions du workflow, plan et graphe des jobs, résumé, contrôle de publication, versions, autorité, unicité, preuve de la relance) ; lancés par le job « plan » avant toute compilation ; `--garde-windows` : gardes éprouvés sur le runner Windows (jonctions, liens, lectures impossibles par ACL et par verrous en lecture et en écriture, casse, espaces, Unicode ; diagnostics masqués), dans le job de prévalidation, avant toute compilation Windows. |
| `../../scripts/controle-publication.py` | Avant un push : inspection de tous les commits, de chaque chemin ajouté ou modifié (même objet dédupliqué) et des nouveaux objets (fichiers supprimés ensuite compris), sans afficher de valeur. |

Dossier de travail : `RECETTE_DIR`, sinon `$RUNNER_TEMP/fontshift-recette`, sinon `/tmp/fontshift-recette`.

## Limites assumées

Lot 6B.1 :

- Voie `pkexec` : la règle polkit de recette remplace le dialogue de mot de passe ; ce dialogue réel (agent de
  GNOME ou KDE) reste à valider à la main sur un bureau Linux (lot 6C).
- Voie `sudo` : sudo sans mot de passe pour la seule commande de mise à jour ; zenity et kdialog non exercés (lot 6C).
- Le runner n'est pas une session de bureau : pas de gestionnaire de fenêtres, d'agent polkit ni de lanceur.
- Campagne finale de non-régression (recette nº 18, `cd71155`) : `.deb` pkexec 19, `.deb` sudo 19, AppImage 18,
  56 sur 56 ; avec la campagne Windows nº 17, lot 6B clos sur son périmètre automatisé (112 sur 112).
- Les versions A et B de recette sont deux compilations de recette de la 1.6.0 : elles ne valent pas migration depuis
  la 1.5.5, version interne jamais publiée (contrôle ciblé de non-régression : fait sur macOS Apple Silicon au lot
  6C.1).

Lot 6C.3 (bureaux Linux émulés, sessions manuelles avec le kit de la recette nº 22, détail dans `RECETTE.md`) :

- U1, Ubuntu 24.04.5 : dialogue polkit réel et mise à jour `.deb` A → B réussis.
- F1, Fedora 45 : installation du `.rpm` par `dnf` réussie (O-L4) ; mise à jour intégrée refusée par rpm faute de
  signature OpenPGP (O-L5 en échec).
- F2, Fedora 45 : AppImage, mise à jour A → B sans privilège réussie.
- Arbitrage O5 : le `.rpm` reste compilé par ce banc (R1-a) et sa cible `linux-x86_64-rpm` reste admise par
  `publier.py --cibles`, qui la transmet à `updater-manifest.mjs --targets` ; il n'est pas distribué en 1.6.0.

Lot 6B.2 (Windows, déclarées « non couvert » dans chaque rapport) :
- Dialogue du contrôle de compte d'utilisateur : sur le runner, UAC est actif (`EnableLUA` 1), mais le compte
  (Administrateur intégré) s'exécute avec un jeton déjà élevé et l'élévation des administrateurs est sans invite
  (`ConsentPromptBehaviorAdmin` 0) : aucun dialogue n'y est présenté (recette nº 9) ; dialogue réel reporté au lot 6C.
- Compte standard : reporté au lot 6C.
- SmartScreen et signature Authenticode des installeurs : installeurs de recette non signés ; lot 6C.
- Windows client (10, 11) sur un poste réel : runner `windows-2025` (Windows Server 2025) seulement ; lot 6C.

Lot 6B.2, points établis par les recettes natives (hors des quatre limites déclarées) :
- Session WebDriver sous Windows (recettes nº 11 et nº 12) : en mode lancement, msedgedriver n'a transmis aucun port de
  débogage au navigateur WebView2 (aucun argument sur la ligne de commande de l'application, aucun commutateur de
  pilotage sur celle du navigateur) ; son canal interne n'est pas observable sur le runner. Le banc utilise désormais le
  mode d'attachement, avec un commutateur de recette passé par le seul banc ; l'application distribuée n'en contient aucun.
- Relance de B par l'installeur : le greffon des mises à jour transmet les arguments de A à l'installeur (NSIS `/ARGS`,
  MSI `LAUNCHAPPARGS`) ; B relancée reprend donc le commutateur de recette et rouvre le port. La preuve de relance
  native, sans intervention du banc, n'en dépend pas. La relance d'une application lancée sans débogage, comme sur un
  poste client, reste à confirmer au lot 6C.
- Preuve de relance en mode d'attachement (recette nº 13) : l'installeur NSIS relance B sans attendre l'arrêt des
  pilotes, dont la fin peut suivre la relance de quelques dixièmes de seconde. La preuve exige donc : aucun pilote lancé
  après le clic ; tous les pilotes terminés au moment de la preuve, avant toute nouvelle session ; aucun processus
  observé lancé par le banc ou par un pilote après le clic ; filiation de B inchangée ; relevé de l'observateur
  confirmé frais juste avant la preuve, sans quoi aucun succès. Aucune tolérance temporelle. Relance native NSIS
  validée en conditions réelles par la recette nº 14.
- Relance MSI par le service Windows Installer (recette nº 15) : le client msiexec du greffon peut disparaître des
  relevés avant la création de B, et sa fin observée n'est qu'une borne supérieure. Faute de le savoir certainement
  actif, la preuve examine, en MSI seulement et après confirmation de fraîcheur, la transaction Windows Installer de ce
  client (1040 puis 1042 pour son paquet, encadrant la création de B, commencée après la création du client, aucune
  autre transaction entre les deux) et son journal détaillé (`CLIENTPROCESSID`, `OriginalDatabase`, `AUTOLAUNCHAPP =
  True`, LaunchApplication exécutée). Le journal ne donne que l'octet faible du PID serveur : la preuve n'est admise
  que si aucun autre msiexec observé pendant la transaction ne le partage avec le parent de B, et le journal ne vaut
  jamais identification du PID complet. Seuls les msiexec observés (relevés échantillonnés, séparés par une pause de
  150 ms à laquelle s'ajoute la durée du relevé) peuvent révéler une ambiguïté. La recette nº 16 a réussi par le
  critère historique (client certainement actif) ; la campagne combinée nº 17 a exercé et validé la preuve
  complémentaire en conditions réelles.
- Clôture du lot 6B.2 (recettes nº 14, nº 16 et nº 17) : périmètre automatisé Windows validé définitivement (niveaux 1
  et 2, NSIS et MSI natifs, preuves de relance historique et complémentaire, campagne combinée, gardes et nettoyage).
  Les quatre limites déclarées ci-dessus et la relance sans débogage sont reportées au lot 6C.

Lot 6C.2, recette client hors du banc (Windows 11 en machine virtuelle ARM, binaires x64 émulés ; détail dans
`RECETTE.md`, « Lot 6C.2 ») : sur les runners, les quatre limites ci-dessus restent déclarées « non couvert » (recette
nº 21 : NSIS 28 sur 28, 4 non couverts attendus) ; elles relèvent de la recette client, qui a établi : invite UAC à
identifiants (MSI depuis un compte standard) et absence d'invite pour le NSIS par utilisateur (installation et mise à
jour) ; compte standard, NSIS et MSI ; avertissement SmartScreen sur les installeurs non signés ; Windows 11 client ;
B relancée sans débogage : par Windows Installer en MSI (parent `msiexec.exe`) ; en NSIS, comportement cohérent avec
une relance par l'installeur, parent non identifiable (filiation détaillée acquise ci-dessus, lot 6B). Restent hors de
portée : Windows 10, client x64 natif, Smart App Control pleinement actif et signature Authenticode (R3).

Lot 6B.2b, banc Windows à vide (déclarées « non couvert » dans son rapport) : recette native, session WebDriver sur le
moteur chargé par Fontshift, installation de A, relance par l'installeur, unicité, événements et journaux détaillés de
Windows Installer produits par une installation, requête de mise à jour et vérificateur TLS de Fontshift (le banc
éprouve le moteur de chaînes de Windows, pas celui de l'application), ainsi que les quatre limites déclarées ci-dessus.

## Exécution locale (machine jetable, Ubuntu, root ou sudo sans mot de passe)

```sh
export RECETTE_DIR=/tmp/fontshift-recette
python3 e2e/recette/preparer.py --cle --formats deb,appimage
bash e2e/recette/compiler.sh
python3 e2e/recette/preparer.py --tls
sudo bash e2e/recette/voie_linux.sh pkexec          # hors systemd : dbus-daemon --system et polkitd à lancer
RECETTE_POLKIT_LOG=<journal de polkitd> python3 e2e/recette/scenario_deb.py --voie pkexec
python3 e2e/recette/resume.py "$RECETTE_DIR/rapports" --attendus linux-deb-pkexec
python3 e2e/recette/temoins.py                       # témoins négatifs (aucune compilation)
```

Validation des témoins généraux, conditions du job « plan » (extraction partielle des chemins du workflow,
`/usr/bin/python3`, `LANG=C.UTF-8`, sans `PYTHONUTF8` ni `PYTHONIOENCODING`), deux exécutions obligatoires sur une
copie du dépôt appartenant au compte non-root :

```sh
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 TMPDIR=/tmp /usr/bin/python3 e2e/recette/temoins.py              # root
sudo -u <compte> env -i PATH=/usr/bin:/bin LANG=C.UTF-8 TMPDIR=/tmp HOME=/tmp /usr/bin/python3 e2e/recette/temoins.py
```

## Exécution locale sous Windows (machine jetable, compte administrateur, Git Bash, Python 3.13, Node 22, Rust)

```sh
export RECETTE_DIR="$TEMP/fontshift-recette" PYTHONUTF8=1 PYTHONIOENCODING=utf-8
python e2e/recette/preparer.py --cle --formats nsis,msi --versions 1.6.0-1,1.6.1-1
bash e2e/recette/compiler.sh
python e2e/recette/temoins.py --garde-windows
python -m pip install --require-hashes --only-binary :all: --no-deps -r e2e/recette/exigences-windows.txt
cargo install tauri-driver --locked --version 2.1.0
python e2e/recette/preparer.py --tls --contraintes-nom
python e2e/recette/scenario_windows.py --format nsis   # puis msi, sur une machine neuve
python e2e/recette/nettoyage_windows.py               # toujours, même après un échec
python e2e/recette/resume.py "$RECETTE_DIR/rapports" --attendus windows-nsis
python e2e/recette/banc_windows.py                    # banc à vide (sans compilation), sur une machine neuve
```
