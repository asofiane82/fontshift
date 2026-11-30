#!/usr/bin/env bash
# Garde avant tout dépôt d'artefact de recette (lot 6B) : aucune clé, aucun certificat privé, aucun fichier de clé.
#
#   bash e2e/recette/garde_artefact.sh <dossier à contrôler> <dossier validé>
#
# Le dossier validé (seul chemin donné à upload-artifact) n'est créé que si le contrôle réussit ; en cas de refus il
# n'existe pas et le dépôt, conditionné en plus à la réussite de cette étape, n'a lieu ni ne trouve de fichier.
# Séquence (recette nº 6) : structure de la source contrôlée (aucun lien, fichier spécial ni point d'analyse n'est
# copié), copie dans un dossier neuf et privé créé à côté du dossier validé, inspection complète de cette copie
# (structure, contenu, noms), puis validation de cette seule copie : les octets inspectés sont les octets déposés,
# même si la source change pendant le contrôle.
# Toute inspection incomplète est un refus : erreur de lecture ou de parcours (code de grep différent de 0 et 1, code
# de find non nul, copie en échec), lien symbolique ou fichier spécial (non inspecté par grep -r, suivi par
# upload-artifact).
# Noms de fichiers de clé : sans distinction de casse (systèmes de fichiers Windows et macOS).
# Windows (Git Bash, OS=Windows_NT) : en plus, tout point d'analyse (lien symbolique, jonction, point de montage, que
# find ne signale pas toujours) est refusé, par un parcours PowerShell qui ne les traverse pas ; toute erreur de ce
# parcours (accès refusé, chemin illisible) est un refus.
# Messages : noms de fichiers seulement, jamais leur contenu.
set -euo pipefail
SOURCE=${1:?dossier à contrôler}
VALIDE=${2:?dossier validé}
WINDOWS=false
if [ "${OS:-}" = Windows_NT ] && command -v cygpath >/dev/null; then
  WINDOWS=true
  VALIDE=$(cygpath -u "$VALIDE")  # dirname ne reconnaît pas « \ » sous Git Bash
elif [ "${OS:-}" = Windows_NT ]; then
  WINDOWS=true
fi
rm -rf "$VALIDE"
[ -d "$SOURCE" ] || { echo "garde : $SOURCE absent ; rien à déposer" >&2; exit 1; }

# Marqueurs : bloc de clé privée PEM ; clé secrète minisign (en-tête, ligne de clé « RWRT… », fichier de clé Tauri
# en base64, dont le préfixe est calculé ici pour ne pas figurer en clair dans ce script).
B64=$(printf 'untrusted comment: rsign encrypted secret key' | base64 | tr -d '\n=')
MOTIFS="PRIVATE KEY-----|encrypted secret key|RWRTY0Iy[A-Za-z0-9+/]{40,}|${B64:0:56}"
refus=0
COPIE_DIR=''
LISTE=$(mktemp)
ERREURS=$(mktemp)
trap 'rm -f "$LISTE" "$ERREURS"; if [ -n "$COPIE_DIR" ]; then rm -rf "$COPIE_DIR"; fi' EXIT
BASE=''  # copie en cours d'inspection : ses chemins sont affichés comme ceux de la source
signaler() {
  local ligne
  while IFS= read -r ligne || [ -n "$ligne" ]; do
    if [ -n "$BASE" ] && [ "${ligne#"$BASE"}" != "$ligne" ]; then ligne="$SOURCE${ligne#"$BASE"}"; fi
    printf 'garde : %s%s\n' "$1" "$ligne" >&2
  done < "$2"
}
refuser() {
  echo "::error::garde : dépôt refusé pour $SOURCE (fichiers ci-dessus ; contenu non affiché)" >&2
  exit 1
}

# Structure : seuls fichiers ordinaires et dossiers sont inspectables (grep -r ne suit pas les liens ; upload-artifact,
# si). Sous Windows, points d'analyse en plus, par un parcours PowerShell qui ne les traverse pas.
structure() {
  local dossier=$1 code=0 wdossier parcours encode
  find "$dossier" ! -type f ! -type d >"$LISTE" 2>"$ERREURS" || code=$?
  if [ "$code" -ne 0 ]; then
    echo "garde : parcours incomplet de $SOURCE (find, code $code)" >&2; signaler '' "$ERREURS"; refus=1
  fi
  if [ -s "$LISTE" ]; then signaler 'lien symbolique ou fichier spécial non inspectable : ' "$LISTE"; refus=1; fi
  if [ "$WINDOWS" = true ]; then
    wdossier=$dossier
    if command -v cygpath >/dev/null; then wdossier=$(cygpath -w "$dossier"); fi
    # Script passé encodé (UTF-16LE, base64) : aucune interprétation des guillemets entre bash et PowerShell.
    parcours=$(cat <<'PS1'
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
    encode=$(printf '%s' "$parcours" | iconv -f UTF-8 -t UTF-16LE | base64 | tr -d '\n')
    code=0
    GARDE_SOURCE="$wdossier" powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -EncodedCommand "$encode" \
      >"$LISTE" 2>"$ERREURS" || code=$?
    case "$code" in
      0) ;;
      3) signaler "point d'analyse (lien, jonction) non inspectable : " "$LISTE"; refus=1 ;;
      *) echo "garde : parcours Windows incomplet de $SOURCE (PowerShell, code $code)" >&2; signaler '' "$ERREURS"; refus=1 ;;
    esac
  fi
}

# Contenu et noms. grep : 0 = motif trouvé, 1 = aucun motif et lecture complète, autre = erreur (refus, même si des
# fichiers ont été lus : l'inspection n'est pas complète).
contenu() {
  local dossier=$1 code=0
  grep -rlaE -- "$MOTIFS" "$dossier" >"$LISTE" 2>"$ERREURS" || code=$?
  case "$code" in
    0) signaler 'matière de clé dans ' "$LISTE"; refus=1 ;;
    1) ;;
    *) echo "garde : erreur de lecture pendant l'inspection (grep, code $code)" >&2
       signaler '' "$ERREURS"; signaler 'matière de clé dans ' "$LISTE"; refus=1 ;;
  esac
  local NOMS=( -iname '*.key' -o -iname '*.p12' -o -iname '*.pfx' -o -iname '*.p8' -o -iname '*.jks' -o -iname '*.keystore'
               -o -iname '.env' -o -iname '.env.*' -o -iname 'id_rsa*' -o -iname 'id_ed25519*' -o -iname '*.srl' )
  code=0
  find "$dossier" \( "${NOMS[@]}" \) >"$LISTE" 2>"$ERREURS" || code=$?
  if [ "$code" -ne 0 ]; then
    echo "garde : parcours incomplet de $SOURCE (find, code $code)" >&2; signaler '' "$ERREURS"; refus=1
  fi
  if [ -s "$LISTE" ]; then signaler 'fichier de clé ' "$LISTE"; refus=1; fi
}

# 1. Structure de la source : un lien ou un point d'analyse n'est jamais copié.
structure "$SOURCE"
[ "$refus" -eq 0 ] || refuser

# 2. Copie dans un dossier neuf et privé (mktemp -d, mode 700), sur le volume du dossier validé : le déplacement final
#    est un renommage. Une copie incomplète est un refus.
PARENT=$(dirname -- "$VALIDE")
mkdir -p "$PARENT"
COPIE_DIR=$(mktemp -d "$PARENT/.garde.XXXXXX")
COPIE="$COPIE_DIR/copie"
code=0
cp -a "$SOURCE" "$COPIE" 2>"$ERREURS" || code=$?
if [ "$code" -ne 0 ]; then
  echo "garde : erreur de lecture pendant la copie de $SOURCE (cp, code $code)" >&2; signaler '' "$ERREURS"; refuser
fi

# 3. Inspection complète de la copie, seule déposée.
BASE=$COPIE
structure "$COPIE"
[ "$refus" -eq 0 ] || refuser  # structure invalide : refus immédiat, contenu non inspecté
contenu "$COPIE"
BASE=''
[ "$refus" -eq 0 ] || refuser

# 4. Validation de la copie inspectée.
mv "$COPIE" "$VALIDE"
echo "garde : $SOURCE contrôlé (copie inspectée), $(find "$VALIDE" -type f | wc -l) fichier(s) validé(s) dans $VALIDE"
