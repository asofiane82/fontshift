"""Publication locale de B (lot 6B) : lot de recette sous les noms fixes, manifeste fabriqué puis validé.

Aucune clé : les signatures (.sig) viennent de la compilation. Le manifeste est fabriqué par
« updater-manifest.mjs generate --config recette-B --targets … » (version, adresse et clé publique lues dans la
configuration de recette, jamais dans les fichiers de production) puis validé ; le site est servi par
serveur_https.py (https://localhost:8443/updates/…).

    python3 e2e/recette/publier.py --cibles linux-x86_64-deb[,linux-x86_64-appimage]
    python e2e/recette/publier.py --cibles windows-x86_64-nsis,windows-x86_64,windows-x86_64-msi
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from commun import RACINE, dossier_recette, exiger_utf8  # noqa: E402

# Cible du programme de mise à jour → (motif de l'installeur compilé, nom fixe publié) ; noms fixes identiques à
# ceux de scripts/updater-manifest.mjs (TARGETS).
CIBLES = {
    'linux-x86_64-deb': ('*.deb', 'Fontshift-Linux.deb'),
    'linux-x86_64-appimage': ('*.AppImage', 'Fontshift-Linux.AppImage'),
    'linux-x86_64-rpm': ('*.rpm', 'Fontshift-Linux.rpm'),
    'windows-x86_64-nsis': ('*-setup.exe', 'Fontshift-Windows.exe'),
    'windows-x86_64': ('*-setup.exe', 'Fontshift-Windows.exe'),  # cible générique publiée comme en production
    'windows-x86_64-msi': ('*.msi', 'Fontshift-Windows.msi'),
}
NOTES = 'Français\n- Version de recette B.\n\nEnglish\n- Test build B.\n\nEspañol\n- Versión de prueba B.\n'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--cibles', required=True)
    a = p.parse_args()
    exiger_utf8()
    rec = dossier_recette()
    cibles = a.cibles.split(',')
    lot, sigs, site = (os.path.join(rec, 'publication', d) for d in ('lot', 'sigs', 'site'))
    for d in (lot, sigs, site):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    for c in cibles:
        motif, nom = CIBLES[c]
        trouves = [f for f in glob.glob(os.path.join(rec, 'builds', 'B', motif)) if not f.endswith('.sig')]
        if len(trouves) != 1:
            sys.exit(f'{c} : installeur B introuvable ou ambigu ({trouves})')
        shutil.copy(trouves[0], os.path.join(lot, nom))
        shutil.copy(trouves[0] + '.sig', os.path.join(sigs, nom + '.sig'))
    notes = os.path.join(rec, 'publication', 'notes.txt')
    with open(notes, 'w', encoding='utf-8') as f:
        f.write(NOTES)
    conf = os.path.join(rec, 'conf', 'recette-B.conf.json')
    gen = subprocess.run(['node', 'scripts/updater-manifest.mjs', 'generate', '--config', conf, '--targets', a.cibles, '--dir', lot,
                          '--sigs', sigs, '--notes-file', notes, '--publish', os.path.join(site, 'updates')], cwd=RACINE, capture_output=True, encoding='utf-8')
    print(gen.stdout + gen.stderr)
    manifeste = os.path.join(site, 'updates', 'latest.json')
    if gen.returncode:
        sys.exit('manifeste refusé')
    if not os.path.isfile(manifeste):  # code 0 sans manifeste : le générateur ne s'est pas exécuté
        sys.exit('manifeste non écrit : updater-manifest.mjs generate n\'a rien produit')
    val = subprocess.run(['node', 'scripts/updater-manifest.mjs', 'validate', os.path.join(site, 'updates', 'latest.json'), '--config', conf,
                          '--targets', a.cibles], cwd=RACINE, capture_output=True, encoding='utf-8')
    print(val.stdout + val.stderr)
    if val.returncode:
        sys.exit('manifeste invalide')
    if ': valide (' not in val.stdout:  # code 0 sans verdict : le validateur ne s'est pas exécuté
        sys.exit('manifeste non validé : updater-manifest.mjs validate n\'a rien produit')
    print('site de recette :', site)


if __name__ == '__main__':
    main()
