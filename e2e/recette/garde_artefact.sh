#!/usr/bin/env bash
# Garde avant tout dépôt d'artefact de recette (lot 6B) : aucune clé, aucun certificat privé, aucun fichier de clé.
#
#   bash e2e/recette/garde_artefact.sh <dossier à contrôler> <dossier validé>
#
# Le dossier validé (seul chemin donné à upload-artifact) n'est créé que si le contrôle réussit ; en cas de refus il
# n'existe pas et le dépôt, conditionné en plus à la réussite de cette étape, n'a lieu ni ne trouve de fichier.
# Toute inspection incomplète est un refus : erreur de lecture ou de parcours (code de grep différent de 0 et 1, code
# de find non nul), lien symbolique ou fichier spécial (non inspecté par grep -r, suivi par upload-artifact).
# Messages : noms de fichiers seulement, jamais leur contenu.
set -euo pipefail
SOURCE=${1:?dossier à contrôler}
VALIDE=${2:?dossier validé}
rm -rf "$VALIDE"
[ -d "$SOURCE" ] || { echo "garde : $SOURCE absent ; rien à déposer" >&2; exit 1; }

# Marqueurs : bloc de clé privée PEM ; clé secrète minisign (en-tête, ligne de clé « RWRT… », fichier de clé Tauri
# en base64, dont le préfixe est calculé ici pour ne pas figurer en clair dans ce script).
B64=$(printf 'untrusted comment: rsign encrypted secret key' | base64 | tr -d '\n=')
MOTIFS="PRIVATE KEY-----|encrypted secret key|RWRTY0Iy[A-Za-z0-9+/]{40,}|${B64:0:56}"
refus=0
LISTE=$(mktemp)
ERREURS=$(mktemp)
trap 'rm -f "$LISTE" "$ERREURS"; rm -rf "$VALIDE.tmp"' EXIT
signaler() { sed "s/^/garde : $1/" "$2" >&2; }

# 1. Seuls fichiers ordinaires et dossiers sont inspectables (grep -r ne suit pas les liens ; upload-artifact, si).
code=0
find "$SOURCE" ! -type f ! -type d >"$LISTE" 2>"$ERREURS" || code=$?
if [ "$code" -ne 0 ]; then
  echo "garde : parcours incomplet de $SOURCE (find, code $code)" >&2; signaler '' "$ERREURS"; refus=1
fi
if [ -s "$LISTE" ]; then signaler 'lien symbolique ou fichier spécial non inspectable : ' "$LISTE"; refus=1; fi

# 2. Contenu. grep : 0 = motif trouvé, 1 = aucun motif et lecture complète, autre = erreur (refus, même si des
#    fichiers ont été lus : l'inspection n'est pas complète).
code=0
grep -rlaE -- "$MOTIFS" "$SOURCE" >"$LISTE" 2>"$ERREURS" || code=$?
case "$code" in
  0) signaler 'matière de clé dans ' "$LISTE"; refus=1 ;;
  1) ;;
  *) echo "garde : erreur de lecture pendant l'inspection (grep, code $code)" >&2
     signaler '' "$ERREURS"; signaler 'matière de clé dans ' "$LISTE"; refus=1 ;;
esac

# 3. Noms de fichiers de clé.
NOMS=( -name '*.key' -o -name '*.p12' -o -name '*.pfx' -o -name '*.p8' -o -name '*.jks' -o -name '*.keystore'
       -o -name '.env' -o -name '.env.*' -o -name 'id_rsa*' -o -name 'id_ed25519*' -o -name '*.srl' )
code=0
find "$SOURCE" \( "${NOMS[@]}" \) >"$LISTE" 2>"$ERREURS" || code=$?
if [ "$code" -ne 0 ]; then
  echo "garde : parcours incomplet de $SOURCE (find, code $code)" >&2; signaler '' "$ERREURS"; refus=1
fi
if [ -s "$LISTE" ]; then signaler 'fichier de clé ' "$LISTE"; refus=1; fi
if [ "$refus" -ne 0 ]; then
  echo "::error::garde : dépôt refusé pour $SOURCE (fichiers ci-dessus ; contenu non affiché)" >&2
  exit 1
fi
mkdir -p "$(dirname "$VALIDE")"
cp -a "$SOURCE" "$VALIDE.tmp"   # lignes séparées : un échec de copie arrête le script (set -e)
mv "$VALIDE.tmp" "$VALIDE"
echo "garde : $SOURCE contrôlé, $(find "$VALIDE" -type f | wc -l) fichier(s) validé(s) dans $VALIDE"
