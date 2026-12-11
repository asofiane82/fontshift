# Mises à jour de Fontshift (lot 5)

Mécanisme officiel de Tauri 2 (`tauri-plugin-updater` 2.14), manifeste JSON statique, aucun serveur dynamique,
aucune télémétrie, aucun service payant.

## Architecture

- **Adresse du manifeste** (permanente) : `https://fontshift.app/updates/latest.json` (`src-tauri/tauri.conf.json`,
  `plugins.updater.endpoints`). HTTPS obligatoire : une compilation de publication configurée avec une autre adresse ne
  démarre pas (greffon refusé à l'initialisation, vérifié au lot 6A) ; une adresse d'installeur en HTTP dans le
  manifeste n'est que signalée par le greffon, c'est le générateur du manifeste qui la refuse. Aucune
  variable dans l'adresse, aucun en-tête ajouté : le serveur ne reçoit que la requête du fichier.
- **Adresses des installeurs** (versionnées) : `https://fontshift.app/updates/<version>/<nom fixe>`, par exemple
  `https://fontshift.app/updates/1.6.0/Fontshift-macOS-Apple-Silicon.app.tar.gz`. Noms fixes inchangés (ceux de la page
  de téléchargement) ; une version publiée n'est jamais écrasée par la suivante.
- **Signature** : chaque artefact est signé (minisign, Ed25519) par la compilation avec la clé privée de production
  (secret GitHub `TAURI_SIGNING_PRIVATE_KEY`) ; l'application vérifie la signature avec la clé publique de
  `tauri.conf.json` avant toute installation. `requireSignedVersion` : la signature doit porter la version annoncée
  par le manifeste (Tauri CLI 2.12 et suivants l'y inscrivent), ce qui empêche d'associer une version récente à un
  ancien artefact signé. Aucune rétrogradation : seule une version strictement plus récente est proposée.
- **État central** (`src-tauri/src/updates.rs`) : un seul état pour toute l'application, transmis aux fenêtres par
  l'évènement `updater:state` ; une seule recherche ou installation à la fois (deux fenêtres comprises) ; recherche
  automatique une fois par session, quatre secondes après l'ouverture de la fenêtre principale, échec silencieux ;
  « Plus tard » vaut pour la session. Les commandes du greffon ne sont pas exposées aux fenêtres (aucune permission
  `updater:*`), pas plus que `process` : le redémarrage passe par `AppHandle::restart`.
- **Conversion, installation et redémarrage s'excluent** (réservation atomique côté natif) : la fenêtre principale
  réserve chaque conversion avant de la lancer (`conversion_begin`, jeton) et la rend à la fin, réussie, en erreur ou
  interrompue (`conversion_end`). Réservation de conversion, début de l'installation et engagement du redémarrage
  sont décidés sous le même verrou :
  - conversion refusée pendant l'installation et une fois le redémarrage engagé (avis « Conversion non lancée ») ;
  - installation et redémarrage refusés tant qu'une conversion est réservée ;
  - conversion lancée pendant un téléchargement : accordée ; le téléchargement se termine, l'installation attend la fin
    de la conversion puis un geste (« Installer ») ;
  - fenêtre fermée ou page rechargée : ses réservations sont libérées.
  Commandes : `updater_state`, `updater_check`, `updater_install`, `updater_apply`, `updater_restart`,
  `updater_dismiss`, `conversion_begin`, `conversion_end`.
- **Interface** : carte discrète dans la barre latérale (proposée, progression, prête, installée, échec), détail dans
  Réglages › À propos (version installée, nouvelle version, date, nouveautés, déroulé propre au système, progression
  réelle ou indéterminée, erreurs explicites, « Plus tard », « Mettre à jour »). La version de l'application affichée
  dans « À propos » est celle du côté natif (`current`), configurations de recette comprises ; dans le navigateur,
  celle de `package.json`.

### Déroulé par système

| Système | Artefact | Après la signature vérifiée | Redémarrage |
|---|---|---|---|
| macOS (Apple Silicon, Intel) | `.app.tar.gz` | installation aussitôt (application en cours intacte) | « Redémarrer maintenant » ou au prochain lancement |
| Windows (x64) | installeur NSIS `.exe` (MSI pour une installation MSI) | attente : « Installer et redémarrer » | l'installeur (mode passif) ferme puis relance Fontshift |
| Linux (x64) | AppImage ; `.deb` | installation aussitôt ; `.deb` : mot de passe administrateur (pkexec) | « Redémarrer maintenant » ou au prochain lancement |

Chaque exécutable connaît son format d'installation (inscrit à la compilation) : le programme cherche
`{os}-{arch}-{format}`, puis `{os}-{arch}`. Pas de cible Linux générique : une installation `.deb` ou `.rpm` ne se voit
jamais proposer l'AppImage.

**Formats Linux de la 1.6.0 (arbitrage O5, lot 6C.3)** : `.deb` et AppImage. Le `.rpm` n'est pas distribué : sous
Fedora 45 (rpm 6.1, `%_pkgverify_level` = `all`), la mise à jour intégrée (`pkexec rpm -U`) refuse un paquet sans
signature OpenPGP (contrôle O-L5 en échec) ; l'installation par `dnf` réussit (O-L4). Le `.rpm` reste compilé et testé
en recette (`recette.yml`, R1-a) ; sa distribution officielle est reportée après la 1.6.0, si la demande le justifie.
Le workflow de publication compile Linux avec `--bundles deb,appimage`, refuse tout RPM par deux gardes (après la
compilation Linux, puis sur les artefacts) et ne dépose pas le manifeste secondaire de `tauri-action`
(`includeUpdaterJson: false`) : le seul manifeste est celui de `updater-manifest.mjs`.

## Fabrication et validation du manifeste

`scripts/updater-manifest.mjs` (Node seul, aucune dépendance ; ne lit jamais de clé privée).

**Publication officielle** (sans `--config`) :

```sh
node scripts/updater-manifest.mjs generate --dir telechargements --sigs signatures \
  --notes-file notes-de-version/<version>.txt --publish mises-a-jour/updates
node scripts/updater-manifest.mjs validate mises-a-jour/updates/latest.json
```

- Versions de `package.json`, `Cargo.toml` et `tauri.conf.json` identiques.
- Lot complet exigé : les neuf cibles officielles (`OFFICIAL_TARGETS` : macOS Apple Silicon et Intel avec leurs alias,
  Windows NSIS avec son alias et MSI, Linux AppImage et `.deb`), soit six fichiers de mise à jour, chaque installeur et
  sa signature. Une signature ou un installeur manquant, une signature d'une autre clé, une version signée
  différente : la commande échoue et rien n'est écrit (jamais de lot partiel). `--targets` est refusé hors recette.
- `.rpm` (`linux-x86_64-rpm`, `RECETTE_ONLY`) : admis seulement en recette (`--config --targets`) ; un manifeste
  officiel qui le contient est refusé, comme toute cible Linux générique.
- Dossier de téléchargement officiel : huit fichiers binaires (six installeurs ou exécutables distribués, deux
  archives de mise à jour macOS) et `version.json`, à ne pas confondre avec les neuf clés et six fichiers du manifeste.
- Notes de version obligatoires : `notes-de-version/<version>.txt`, trois sections dans cet ordre, chaque titre seul sur
  sa ligne, chacune suivie d'au moins une ligne de texte, rien avant le premier titre :

  ```text
  Français
  - …

  English
  - …

  Español
  - …
  ```

- `--publish <dossier>` reproduit le dossier du site : `<dossier>/<version>/<installeurs>` (copiés sous leurs noms
  fixes), puis `<dossier>/latest.json` en dernier, après un contrôle complet sur les fichiers copiés. Un dossier de
  version déjà rempli est refusé.
- `validate` contrôle : SemVer sans « v », version attendue, date RFC 3339, notes trilingues, cibles exigées toutes
  présentes et aucune autre, adresse exacte `https://fontshift.app/updates/<version>/<nom fixe>`, fichier présent,
  signature valide pour la clé configurée (fichier et commentaire de confiance), version signée = version annoncée,
  même signature pour un même fichier.
- `verify <artefact> <artefact.sig>` : vérifie un artefact avec la clé publique configurée ; `keyid [<.sig | .pub>]`
  affiche un identifiant de clé (sans argument : celui de la clé publique configurée, `A8FB709CA44EBE03`).
- `scripts/latest-json.mjs` (ancien appel) échoue désormais en indiquant la nouvelle commande.

**Intégration continue** (`.github/workflows/release.yml`) : une étiquette `v*` sans clé de mise à jour fait échouer
la compilation. Le lot « téléchargements » est inchangé (noms fixes et `version.json`) ; l'artefact
`fontshift-mises-a-jour` contient `updates/<version>/` et `updates/latest.json`. Publication officielle (étiquette) ou
signatures présentes : lot complet obligatoire, sinon l'exécution échoue. Lancement manuel sans clé : aucun manifeste,
signalé. Les installeurs d'une compilation précédente (restaurés avec le cache) sont supprimés avant chaque compilation.

### Publication (manuelle, rien n'est déployé par le dépôt)

1. Rédiger `notes-de-version/<version>.txt` (trois langues) avant l'étiquette (1.6.0 : notes définitives au lot 6).
2. Compiler avec la clé de production (étiquette `v<version>`), récupérer `fontshift-mises-a-jour`.
3. `node scripts/updater-manifest.mjs validate updates/latest.json` sur le lot récupéré.
4. Déposer `updates/<version>/` sur le site et vérifier que chaque fichier répond (taille, empreinte SHA-256).
5. Déposer `updates/latest.json` en dernier : aucune version n'est proposée avant que ses fichiers soient disponibles.
6. Retrait : remettre le `latest.json` précédent ; ne jamais supprimer un dossier de version cité par un manifeste
   publié.

La 1.6.0 publie elle aussi son `latest.json` (version 1.6.0) : sans lui, une recherche manuelle depuis la 1.6.0
afficherait « Le serveur des mises à jour ne répond pas correctement ».

## Première version publique : 1.6.0

La 1.6.0 est la première version publique de Fontshift. La 1.5.5 est une version interne, jamais publiée : aucune
transition publique n'est à prévoir. La 1.6.0 s'installe à la main (page de téléchargement) ; les versions suivantes
passent par le programme de mise à jour.

La 1.5.5 n'a aucune adresse de mise à jour : elle ne vérifie rien. Une installation interne de la 1.5.5 remplacée par
la 1.6.0 garde le même identifiant (`app.fontshift.converter`), donc les mêmes préférences (thème, apparence, langue,
options de conversion) : contrôle ciblé de non-régression fait sur macOS Apple Silicon au lot 6C.1 (`RECETTE.md`,
« Lot 6C.1 », O-M2).

## Clé de signature de production

- Clé publique configurée : identifiant `A8FB709CA44EBE03` (inchangée depuis la 1.5.0).
- Clé privée : secret du dépôt uniquement. Jamais affichée, exportée, régénérée ni recherchée ; aucune des commandes
  ci-dessous ne la lit.
- Correspondance vérifiée par l'utilisateur sur l'artefact macOS 1.5.5 produit par le workflow Publication (version
  interne, jamais publiée) : identifiant `A8FB709CA44EBE03`, signature cryptographique valide. Confirmée au lot 6C.0
  sur les sept signatures de l'updater des originaux 1.5.5 (exécution nº 17 du workflow Publication, run
  45609451738) : toutes valides pour cette clé. Contrôle à renouveler sur les livrables 1.6.0 (lot 6E).
- Commandes de contrôle, sur le Mac, avec un artefact signé par une exécution « Publication » (fichier
  `.app.tar.gz` et sa `.sig`, archive `fontshift-macos-apple-silicon` de l'exécution), depuis le dépôt :

  ```sh
  node scripts/updater-manifest.mjs keyid                       # clé publique configurée : A8FB709CA44EBE03
  node scripts/updater-manifest.mjs keyid <artefact>.app.tar.gz.sig   # clé qui a signé : A8FB709CA44EBE03 attendu
  node scripts/updater-manifest.mjs verify <artefact>.app.tar.gz <artefact>.app.tar.gz.sig
  ```

  `verify` doit afficher « signature valide pour la clé publique configurée » : la signature du fichier et celle du
  commentaire de confiance sont vérifiées avec la clé publique de `tauri.conf.json`, ce qui prouve que le secret du
  dépôt est bien la clé privée correspondante.

## Protocole de mise à jour réelle (recette)

Deux compilations de publication signées avec une **clé de test** distincte. Rien n'entre dans le dépôt ni dans la
configuration de production : la version, l'adresse et la clé publique de test sont dans une configuration de recette
hors du dépôt, passée à la fois à `tauri build --config` et à `updater-manifest.mjs --config` (le générateur lit alors
cette configuration, jamais `package.json`, `Cargo.toml` ni `tauri.conf.json` ; il refuse la clé publique de
production et une configuration sans adresse). Le dépôt reste intact : la compilation se fait dans une copie.

Configuration de recette (`recette-1.conf.json`, puis `recette-2.conf.json` avec `1.6.0-recette.2`) :

```json
{
  "version": "1.6.0-recette.1",
  "bundle": { "createUpdaterArtifacts": true, "targets": ["appimage"] },
  "plugins": { "updater": {
    "pubkey": "<contenu de fontshift-recette.key.pub>",
    "endpoints": ["https://localhost:8443/updates/latest.json"] } }
}
```

### Linux (exécuté au lot 5, AppImage : réussi)

1. Copie du dépôt hors du dépôt ; clé de test (`npx tauri signer generate --ci -w <dossier de recette>/fontshift-recette.key`).
2. Compilations A et B : `TAURI_SIGNING_PRIVATE_KEY=<chemin de la clé de test> TAURI_SIGNING_PRIVATE_KEY_PASSWORD=
   npx tauri build --config recette-<n>.conf.json --bundles appimage` (dossier de compilation séparé).
3. Lot de B : AppImage copiée sous son nom fixe `Fontshift-Linux.AppImage`, puis
   `updater-manifest.mjs generate --config recette-2.conf.json --targets linux-x86_64-appimage --dir … --sigs …
   --notes-file … --publish <site>/updates` et `validate`.
4. Serveur HTTPS local (`https://localhost:8443`) avec un certificat d'une autorité de recette ; l'application la
   reçoit par `SSL_CERT_FILE` (rien d'installé dans le système), dossier personnel jetable.
5. A installée, préférences et options choisies, conversion ; artefact altéré refusé ; B installée réellement,
   « Redémarrer maintenant » ; B vérifiée (version, préférences, options) ; voir `RECETTE.md`.
6. Nettoyage : clé de test, autorité et certificats de recette, compilations et dossier personnel jetable supprimés.

### macOS (exécuté sur Apple Silicon le 28 novembre 2026, dans un compte utilisateur dédié : réussi)

Compte dédié : les préférences de Fontshift (même identifiant) et le trousseau du compte principal ne sont pas
touchés ; tout disparaît avec le compte.

1. Réglages Système › Utilisateurs et groupes : créer un compte standard « Recette Fontshift », s'y connecter.
2. Outils dans ce compte : Rust (`curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh`), Node 22 (déjà
   présent pour tous les comptes s'il est installé par le paquet officiel ou Homebrew).
3. Sources : cloner le paquet Git livré (copié dans `/Users/Shared/`) :
   `git clone /Users/Shared/fontshift-main-<commit>.bundle ~/recette/src && cd ~/recette/src && npm ci`.
4. Clé de test : `npx tauri signer generate --ci -w ~/recette/cle/fontshift-recette.key`.
5. Configurations `~/recette/conf/recette-1.conf.json` et `recette-2.conf.json` (modèle ci-dessus, avec
   `"targets": ["app"]`).
6. Compiler A, la copier dans le dossier Applications **du compte de recette**, puis compiler B :

   ```sh
   export TAURI_SIGNING_PRIVATE_KEY=~/recette/cle/fontshift-recette.key TAURI_SIGNING_PRIVATE_KEY_PASSWORD=
   npx tauri build --config ~/recette/conf/recette-1.conf.json --bundles app
   mkdir -p ~/Applications && ditto src-tauri/target/release/bundle/macos/Fontshift.app ~/Applications/Fontshift.app
   npx tauri build --config ~/recette/conf/recette-2.conf.json --bundles app
   ```

7. Lot de B (Apple Silicon) :

   ```sh
   mkdir -p ~/recette/lot ~/recette/sigs
   cp src-tauri/target/release/bundle/macos/Fontshift.app.tar.gz ~/recette/lot/Fontshift-macOS-Apple-Silicon.app.tar.gz
   cp src-tauri/target/release/bundle/macos/Fontshift.app.tar.gz.sig ~/recette/sigs/Fontshift-macOS-Apple-Silicon.app.tar.gz.sig
   printf 'Français\n- Recette B.\n\nEnglish\n- Test B.\n\nEspañol\n- Prueba B.\n' > ~/recette/notes.txt
   node scripts/updater-manifest.mjs generate --config ~/recette/conf/recette-2.conf.json \
     --targets darwin-aarch64-app,darwin-aarch64 --dir ~/recette/lot --sigs ~/recette/sigs \
     --notes-file ~/recette/notes.txt --publish ~/recette/site/updates
   node scripts/updater-manifest.mjs validate ~/recette/site/updates/latest.json \
     --config ~/recette/conf/recette-2.conf.json --targets darwin-aarch64-app,darwin-aarch64
   ```

8. Autorité de recette et serveur HTTPS (macOS ne lit pas `SSL_CERT_FILE` : l'autorité est approuvée dans le trousseau
   de session **du compte de recette** seulement) :

   ```sh
   cd ~/recette && mkdir tls && cd tls
   openssl req -x509 -newkey rsa:2048 -nodes -days 7 -keyout ca.key -out ca.pem -subj "/CN=Fontshift recette CA (test)" \
     -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign"
   openssl req -newkey rsa:2048 -nodes -keyout srv.key -out srv.csr -subj "/CN=localhost"
   printf "subjectAltName=DNS:localhost,IP:127.0.0.1\nextendedKeyUsage=serverAuth\n" > ext.cnf
   openssl x509 -req -in srv.csr -CA ca.pem -CAkey ca.key -CAcreateserial -days 7 -out srv.pem -extfile ext.cnf
   security add-trusted-cert -r trustRoot -k ~/Library/Keychains/login.keychain-db ca.pem
   cd ~/recette/site && python3 -c "import http.server, ssl; s = http.server.ThreadingHTTPServer(('127.0.0.1', 8443), http.server.SimpleHTTPRequestHandler); c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain('../tls/srv.pem', '../tls/srv.key'); s.socket = c.wrap_socket(s.socket, server_side=True); s.serve_forever()"
   ```

9. Ouvrir `~/Applications/Fontshift.app` (A, version 1.6.0-recette.1) : choisir un thème, l'apparence, la langue, des
   formats et un chemin CSS, convertir une police. Réglages › À propos : « Version 1.6.0-recette.1 » sous le nom,
   « Mettre à jour », progression, installation, « Redémarrer maintenant ». Vérifier : « Version 1.6.0-recette.2 »
   sous le nom et dans le panneau des mises à jour, préférences et options conservées,
   « Fontshift est à jour » à la recherche suivante. Facultatif : remplacer l'archive publiée par une copie altérée
   d'un octet avant la mise à jour : refus « signature », A intacte.
10. Nettoyage : arrêter le serveur, `security delete-certificate -c "Fontshift recette CA (test)"
    ~/Library/Keychains/login.keychain-db`, puis supprimer le compte « Recette Fontshift » depuis le compte principal
    (clé de test, compilations et préférences de recette disparaissent avec lui).

Intel : mêmes étapes sur un Mac Intel (cibles `darwin-x86_64-app,darwin-x86_64`, nom
`Fontshift-macOS-Intel.app.tar.gz`). Windows : même principe dans une session ou une machine virtuelle dédiée
(`--bundles nsis`, cibles `windows-x86_64-nsis,windows-x86_64`, autorité importée dans le magasin de l'utilisateur de
recette).

## Recettes réelles réalisées

Mises à jour réelles entre deux compilations de publication signées avec une clé de test distincte de la clé de
production, sans aucune simulation (téléchargement, vérification de la signature, installation, redémarrage).

| Date | Système | Format | Source | Résultat |
|---|---|---|---|---|
| 26 novembre 2026 | Linux x86_64 (environnement isolé, Xvfb) | AppImage | arbre de travail du lot 5, avant la correction de la version affichée dans « À propos » | 23 sur 23 |
| 28 novembre 2026 | macOS Apple Silicon (compte standard dédié) | `.app.tar.gz` | commit `7c7916696164df5722071665d789465c5c510d0c` | 14 sur 14 |
| 8 décembre 2026 | Windows 11 client (machine virtuelle ARM, x64 émulé) | NSIS `.exe`, par utilisateur | recette nº 20, commit `922153009c1ebeeb18e18e61bed9a1901aeb9045` (1.6.0-1 → 1.6.1-1) | réussi (W1-8) |
| 8 décembre 2026 | Windows 11 client (machine virtuelle ARM, x64 émulé), compte standard | MSI, par machine | même kit | réussi (W2-3) |

**Linux AppImage** (détail dans `RECETTE.md`) : manifeste de recette fabriqué et validé ; vérification automatique en
HTTPS ; artefact altéré d'un octet refusé, A intacte ; téléchargement réel, AppImage remplacée à son emplacement ;
redémarrage réel sur le binaire de B ; version, préférences (thème, apparence, langue), options et dossier de données
conservés.

**macOS Apple Silicon**, réalisée par l'utilisateur, aucune modification du code nécessaire :

- deux compilations de publication distinctes, `1.6.0-recette.1` et `1.6.0-recette.2` ;
- clé de signature temporaire distincte de la clé de production ;
- manifeste fabriqué et validé cryptographiquement (`updater-manifest.mjs`) ;
- serveur HTTPS local, certificat temporaire approuvé dans le trousseau du compte de recette ;
- détection automatique de la mise à jour ;
- versions natives et notes trilingues affichées correctement (dont la version de recette dans « À propos ») ;
- téléchargement et installation réels, sans simulation ;
- redémarrage sur la version B après le clic sur « Redémarrer maintenant » (aucun redémarrage spontané) ;
- recherche suivante : « Fontshift est à jour » ;
- thème Burgundy & Blush, mode sombre, langue française, options de conversion et fichiers convertis conservés ;
- serveur arrêté et certificat temporaire retiré à la fin.

**Windows NSIS et MSI** (lot 6C.2, sessions jetables ; détail dans `RECETTE.md`, « Lot 6C.2 ») : versions de recette
1.6.0-1 et 1.6.1-1 signées avec une clé de test ; serveur HTTPS et autorité de recette dans la machine virtuelle,
retirés à la fin ; vérification, téléchargement réel, signature vérifiée, installation passive, fermeture de A, puis
B relancée sans débogage :

- NSIS, par utilisateur (W1-8) : sans invite UAC ; une entrée `HKCU` 1.6.1-1, un processus ; comportement cohérent
  avec une relance par l'installeur, parent non identifiable (filiation détaillée acquise sur les runners au lot 6B) ;
- MSI, par machine, depuis un compte standard (W2-3) : cible MSI choisie ; invite UAC demandant les identifiants d'un
  administrateur ; une seule entrée `HKLM` 1.6.1.1 ; B relancée par `msiexec.exe` ;
- non rejoués (acquis des runners Windows Server au lot 6B) : artefact altéré refusé, préférences relues après A → B ;
  limites : x64 émulé, sans client x64 natif ni Windows 10 ; installeurs non signés (R3).

**Linux sur bureaux émulés** (lot 6C.3, détail dans `RECETTE.md`) : `.deb` sous Ubuntu 24.04.5 (U1, mise à jour
réelle A → B avec dialogue polkit : réussie) ; AppImage sous Fedora 45 (F2, sans privilège : réussie) ; `.rpm` sous
Fedora 45 (F1 : installation `dnf` réussie, mise à jour intégrée refusée faute de signature OpenPGP, O-L5 en échec ;
format non distribué en 1.6.0).

**Reste à réaliser** (même protocole) : macOS Intel (`.app.tar.gz` Intel).

## Essais en compilation de développement

Variables lues seulement par une compilation de développement (`cfg(debug_assertions)`), absentes des compilations
de publication : `FONTSHIFT_UPDATER_ENDPOINT` (adresse de recette, HTTP local admis), `FONTSHIFT_UPDATER_PUBKEY` (clé
publique de test), `FONTSHIFT_UPDATER_DRY_RUN` (tout est réel jusqu'à la signature vérifiée, puis installation et
redémarrage simulés ; valeur numérique facultative : durée simulée en millisecondes, pour vérifier les refus pendant
ces opérations).
