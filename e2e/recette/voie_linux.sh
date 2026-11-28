#!/usr/bin/env bash
# Voie d'installation des mises à jour .deb exercée par la recette (lot 6B), à lancer en root sur une machine de
# recette jetable (runner GitHub, conteneur) : jamais sur un poste personnel.
#
#   sudo e2e/recette/voie_linux.sh pkexec|sudo
#
# Le greffon des mises à jour essaie, dans l'ordre : pkexec, zenity ou kdialog avec sudo, puis sudo en terminal.
# L'application tourne sous un compte « recette » sans aucun droit sudo par ailleurs, avec TMPDIR=/home/recette/tmp,
# pour que chaque voie soit seule possible et prouvée :
# - pkexec : règle polkit de recette, strictement limitée au compte « recette » et à
#   « /usr/bin/dpkg -i /home/recette/tmp/tauri_deb_update<…>/package.deb » ; elle journalise chaque autorisation.
#   Elle remplace le dialogue de mot de passe : ce n'est jamais une validation de ce dialogue.
# - sudo : aucune règle polkit (pkexec échoue sans agent d'authentification), règle sudoers limitée à la même commande,
#   sans mot de passe, journalisée dans /var/log/fontshift-recette-sudo.log.
set -euo pipefail
VOIE=${1:?pkexec ou sudo}
REGLE=/etc/polkit-1/rules.d/49-fontshift-recette.rules
SUDOERS=/etc/sudoers.d/fontshift-recette
[ "$(id -u)" = 0 ] || { echo "à lancer en root" >&2; exit 1; }

# Compte neuf à chaque préparation (dossier personnel vide : aucune préférence d'une exécution précédente).
if id recette >/dev/null 2>&1; then pkill -u recette 2>/dev/null || true; sleep 1; userdel -r recette 2>/dev/null || true; fi
useradd --create-home --shell /bin/bash recette
install -d -o recette -g recette -m 700 /home/recette/tmp
rm -f "$REGLE" "$SUDOERS"

for g in zenity kdialog; do
  if command -v "$g" >/dev/null; then echo "$g présent : la voie « $VOIE » ne serait pas seule exercée" >&2; exit 1; fi
done

case "$VOIE" in
  pkexec)
    command -v pkexec >/dev/null || { echo "pkexec absent" >&2; exit 1; }
    install -d -m 755 /etc/polkit-1/rules.d
    cat > "$REGLE" <<'REGLE'
// Recette Fontshift (lot 6B) : machine jetable seulement.
polkit.addRule(function (action, subject) {
  if (action.id == "org.freedesktop.policykit.exec" && subject.user == "recette" &&
      action.lookup("program") == "/usr/bin/dpkg" &&
      /^\/usr\/bin\/dpkg -i \/home\/recette\/tmp\/tauri_deb_update[A-Za-z0-9]+\/package\.deb$/.test(action.lookup("command_line"))) {
    polkit.log("fontshift-recette : pkexec autorisé : " + action.lookup("command_line"));
    return polkit.Result.YES;
  }
});
REGLE
    chmod 644 "$REGLE"
    ;;
  sudo)
    cat > "$SUDOERS" <<'REGLE'
# Recette Fontshift (lot 6B) : machine jetable seulement.
Defaults:recette logfile=/var/log/fontshift-recette-sudo.log, loglinelen=0
recette ALL=(root) NOPASSWD: /usr/bin/dpkg ^-i /home/recette/tmp/tauri_deb_update[A-Za-z0-9]+/package\.deb$
REGLE
    chmod 440 "$SUDOERS"
    visudo -cf "$SUDOERS"
    ;;
  *) echo "voie inconnue : $VOIE" >&2; exit 1 ;;
esac
# Le compte « recette » n'a aucun autre droit : sudo -n refusé hors de la commande ci-dessus.
if sudo -n -u recette sudo -n true 2>/dev/null; then echo "le compte recette a des droits sudo généraux" >&2; exit 1; fi
echo "voie $VOIE prête"
