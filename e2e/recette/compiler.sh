#!/usr/bin/env bash
# Compilations de recette (lot 6B) : A puis B (versions de etat.json), compilations de publication signées avec la clé
# de TEST créée par preparer.py, puis suppression de la clé.
# - La clé n'est transmise qu'à « tauri build », par son chemin (variables posées pour cette seule commande, jamais
#   exportées ni affichées) ; aucune variable de signature ne doit exister avant (garde).
# - La clé est supprimée à la sortie du script, quelle qu'elle soit (réussite, échec, interruption).
# - Sortie de « tauri build » dans <recette>/journaux ; à l'écran, des extraits passés par masquer.py seulement
#   (aucune matière de clé affichée, même si un outil l'imprimait en cas d'erreur).
# Installeurs et signatures copiés dans <recette>/builds/A et B.
# Windows (Git Bash) : interpréteur « python » (pas d'alias python3 fiable), chemins en forme mixte (D:/a/…) lisibles
# par bash comme par les outils natifs auxquels ils sont transmis (clé, configuration).
set -euo pipefail
ICI=$(cd "$(dirname "$0")" && pwd)
RACINE=$(cd "$ICI/../.." && pwd)
REC=${RECETTE_DIR:-${RUNNER_TEMP:-/tmp}/fontshift-recette}
if [ "${OS:-}" = Windows_NT ]; then
  PY=python
  if command -v cygpath >/dev/null; then REC=$(cygpath -m "$REC"); fi
else
  PY=python3
fi
CLE="$REC/cle/fontshift-recette.key"
CIBLE=${CARGO_TARGET_DIR:-$RACINE/src-tauri/target}
MASQUER=("$PY" "$ICI/masquer.py")

supprimer_cle() {
  rm -rf "$REC/cle"
  echo "clé de test supprimée"
}
trap supprimer_cle EXIT

if env | grep -qE '^(TAURI_SIGNING_|APPLE_)'; then
  echo "garde : variable de signature présente dans l'environnement ; arrêt." >&2
  exit 1
fi
test -f "$CLE" || { echo "clé de test absente : lancer preparer.py" >&2; exit 1; }
FORMATS=$("$PY" -c "import json, sys; print(','.join(json.load(open(sys.argv[1]))['formats']))" "$REC/etat.json")

cd "$RACINE"
for V in A B; do
  rm -rf "$CIBLE/release/bundle"
  echo "compilation $V ($FORMATS)…"
  JOURNAL="$REC/journaux/compilation-$V.log"
  set +e
  APPIMAGE_EXTRACT_AND_RUN=1 TAURI_SIGNING_PRIVATE_KEY="$CLE" TAURI_SIGNING_PRIVATE_KEY_PASSWORD="" \
    npx tauri build --config "$REC/conf/recette-$V.conf.json" --bundles "$FORMATS" > "$JOURNAL" 2>&1
  CODE=$?
  set -e
  { grep -E "Finished|Bundling|Info Signing|Error|error\[" "$JOURNAL" | tail -n 12 || true; } | "${MASQUER[@]}"
  if [ "$CODE" -ne 0 ]; then
    tail -n 40 "$JOURNAL" | "${MASQUER[@]}" >&2
    echo "compilation $V échouée ($CODE)" >&2
    exit "$CODE"
  fi
  mkdir -p "$REC/builds/$V"
  find "$CIBLE/release/bundle" -type f \( -name '*.deb' -o -name '*.rpm' -o -name '*.AppImage' -o -name '*.sig' \
    -o -name '*.msi' -o -name '*-setup.exe' -o -name '*.app.tar.gz' \) -exec cp {} "$REC/builds/$V/" \;
  ( cd "$REC/builds/$V" && sha256sum -- * > SHA256SUMS && cat SHA256SUMS )
done
