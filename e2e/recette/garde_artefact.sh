#!/usr/bin/env bash
# Garde avant tout dépôt d'artefact de recette (lot 6B) : aucune clé, aucun certificat privé, aucun fichier de clé.
#
#   bash e2e/recette/garde_artefact.sh <dossier à contrôler> <dossier validé>
#
# Le dossier validé (seul chemin donné à upload-artifact) n'est créé que si le contrôle réussit ; en cas de refus il
# n'existe pas et le dépôt, conditionné en plus à la réussite de cette étape, n'a lieu ni ne trouve de fichier.
# Toute inspection incomplète est un refus : erreur de lecture ou de parcours (code de grep différent de 0 et 1, code
# de find non nul), lien symbolique ou fichier spécial (non inspecté par grep -r, suivi par upload-artifact).
# Noms de fichiers de clé : sans distinction de casse (systèmes de fichiers Windows et macOS).
# Windows (Git Bash, OS=Windows_NT) : en plus, tout point d'analyse (lien symbolique, jonction, point de montage, que
# find ne signale pas toujours) est refusé, par un parcours PowerShell qui ne les traverse pas ; toute erreur de ce
# parcours (accès refusé, chemin illisible) est un refus.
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
if [ "${OS:-}" = Windows_NT ]; then
  WSOURCE=$SOURCE
  if command -v cygpath >/dev/null; then WSOURCE=$(cygpath -w "$SOURCE"); fi
  # Script passé encodé (UTF-16LE, base64) : aucune interprétation des guillemets entre bash et PowerShell.
  PARCOURS=$(cat <<'PS1'
$ErrorActionPreference = 'Stop'; [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$racine = [IO.DirectoryInfo]::new($env:GARDE_SOURCE); $n = 0
if (-not $racine.Exists) { [Console]::Error.WriteLine('absent : ' + $racine.FullName); exit 4 }
if ($racine.Attributes -band [IO.FileAttributes]::ReparsePoint) { [Console]::Out.WriteLine($racine.FullName); exit 3 }
$pile = [Collections.Stack]::new(); $pile.Push($racine)
while ($pile.Count) {
  $d = $pile.Pop()
  try { $enfants = @($d.EnumerateFileSystemInfos()) } catch { [Console]::Error.WriteLine('illisible : ' + $d.FullName); exit 4 }
  foreach ($e in $enfants) {
    if ($e.Attributes -band [IO.FileAttributes]::ReparsePoint) { [Console]::Out.WriteLine($e.FullName); $n++ }
    elseif ($e -is [IO.DirectoryInfo]) { $pile.Push($e) }
  }
}
if ($n) { exit 3 }
PS1
)
  ENCODE=$(printf '%s' "$PARCOURS" | iconv -f UTF-8 -t UTF-16LE | base64 | tr -d '\n')
  code=0
  GARDE_SOURCE="$WSOURCE" powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -EncodedCommand "$ENCODE" \
    >"$LISTE" 2>"$ERREURS" || code=$?
  case "$code" in
    0) ;;
    3) signaler "point d'analyse (lien, jonction) non inspectable : " "$LISTE"; refus=1 ;;
    *) echo "garde : parcours Windows incomplet de $SOURCE (PowerShell, code $code)" >&2; signaler '' "$ERREURS"; refus=1 ;;
  esac
fi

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
NOMS=( -iname '*.key' -o -iname '*.p12' -o -iname '*.pfx' -o -iname '*.p8' -o -iname '*.jks' -o -iname '*.keystore'
       -o -iname '.env' -o -iname '.env.*' -o -iname 'id_rsa*' -o -iname 'id_ed25519*' -o -iname '*.srl' )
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
