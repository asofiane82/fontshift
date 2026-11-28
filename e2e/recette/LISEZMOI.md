# Banc de recette partagé (lot 6B)

Recette réelle des installeurs et des mises à jour, en CI (`.github/workflows/recette.yml`, lancement manuel) ou sur
une machine de recette jetable. Une compilation réussie n'est jamais une recette réussie : seuls comptent les contrôles
exécutés sur l'application installée, chacun **réussi**, **échoué**, **partiel** ou **non couvert**.

## Règles

- Aucun secret ni aucune clé de production : clé de signature de test créée par `preparer.py --cle`, transmise à la
  seule commande `tauri build`, supprimée par `compiler.sh` ; garde contre toute variable `TAURI_SIGNING_*` ou
  `APPLE_*` préexistante ; identifiant de la clé de test comparé à celui de la production (`A8FB709CA44EBE03`).
- Configuration de recette hors du dépôt (versions `1.6.0-recette.1` et `.2`, adresse
  `https://localhost:8443/updates/latest.json`, clé publique de test), passée à `tauri build --config` et à
  `updater-manifest.mjs --config` ; le dépôt et `tauri.conf.json` restent intacts.
- Clé supprimée à la sortie de `compiler.sh` quelle qu'elle soit ; à l'écran, extraits de journaux passés par
  `masquer.py` seulement (aucune matière de clé affichée, même si un outil l'imprimait en cas d'erreur).
- Autorité HTTPS de recette par job (`preparer.py --tls`), transmise par `SSL_CERT_FILE`, jamais installée.
- Dépôt d'artefact : journaux masqués, puis `garde_artefact.sh <source> <dossier validé>` (aucune clé, aucun
  certificat privé, aucun fichier de clé) ; le dossier validé, seul déposé, n'existe que si le garde a réussi, et
  chaque `upload-artifact` est conditionné à la réussite de l'étape de son garde.
- Rapports stricts (`resume.py`) : un rapport interrompu, incomplet, en double ou à statut inconnu n'est jamais
  réussi ; une campagne sans scénario est refusée.
- `voie_linux.sh` modifie le système (compte, règle polkit ou sudoers) : machine jetable seulement.

## Fichiers

| Fichier | Rôle |
|---|---|
| `preparer.py` | `--cle --formats deb,appimage` : clé de test, configurations A et B ; `--tls` : autorité et certificat. |
| `compiler.sh` | Compilations de publication A puis B signées par la clé de test ; installeurs dans `builds/A` et `B` ; clé supprimée. |
| `publier.py` | Lot de B sous les noms fixes, manifeste fabriqué puis validé (`--config`, `--targets`). |
| `serveur_https.py` | Serveur `https://localhost:8443` du site de recette, journal des requêtes (`/_log`). |
| `voie_linux.sh` | Compte « recette » sans droit sudo ; voie `pkexec` (règle polkit limitée à `dpkg -i` du paquet de mise à jour) ou `sudo` (règle sudoers limitée à la même commande, journalisée). |
| `parcours.py` | Parcours commun A → B : manifeste, lancement, vérification automatique, préférences, conversion, artefact altéré refusé, installation, voie, redémarrage, B relancée. |
| `scenario_deb.py` | `.deb`, voie `pkexec` ou `sudo` ; preuves : journal polkit ou pkexec, journal sudo, empreinte de `/usr/bin/fontshift` comparée au binaire extrait de B, version du paquet. |
| `scenario_appimage.py` | AppImage : réutilisation du banc, parcours essentiel (campagne complète acquise au lot 5). |
| `resume.py` | Rapports JSON → tableau Markdown (`GITHUB_STEP_SUMMARY`) ; marqueur de fin, contrôles obligatoires et limites déclarées (`commun.SCENARIOS`), doublons, statuts ; verdict sur le périmètre, non couverts à part ; réussite seulement si chaque scénario attendu est réussi. |
| `garde_artefact.sh` | Contrôle un dossier (clé PEM ou minisign, fichier de clé Tauri, fichiers de clé par leur nom) et ne crée le dossier validé à déposer qu'en cas de succès ; refuse toute inspection incomplète (code de grep autre que 0 et 1, erreur de find, lien symbolique, fichier spécial) ; noms de fichiers seulement dans ses messages. |
| `masquer.py` | Masque toute suite de type clé et tout en-tête de clé secrète dans un texte ou des fichiers. |
| `temoins.py` | Témoins négatifs du banc (garde, masquage, compilation simulée, conditions du workflow, plan, résumé, contrôle de publication) ; lancés par le job « plan » avant toute compilation. |
| `../../scripts/controle-publication.py` | Avant un push : inspection de tous les commits, de chaque chemin ajouté ou modifié (même objet dédupliqué) et des nouveaux objets (fichiers supprimés ensuite compris), sans afficher de valeur. |

Dossier de travail : `RECETTE_DIR`, sinon `$RUNNER_TEMP/fontshift-recette`, sinon `/tmp/fontshift-recette`.

## Limites assumées (lot 6B.1)

- Voie `pkexec` : la règle polkit de recette remplace le dialogue de mot de passe ; ce dialogue réel (agent de
  GNOME ou KDE) reste à valider à la main sur un bureau Linux.
- Voie `sudo` : sudo sans mot de passe pour la seule commande de mise à jour ; zenity et kdialog non exercés.
- Le runner n'est pas une session de bureau : pas de gestionnaire de fenêtres, d'agent polkit ni de lanceur.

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
