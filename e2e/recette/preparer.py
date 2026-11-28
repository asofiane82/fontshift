"""Préparation d'une recette (lot 6B) : clé de signature de TEST, configurations A et B, autorité et certificat HTTPS.

Tout est créé dans le dossier de travail de la recette (RECETTE_DIR, hors du dépôt), jamais dans le dépôt ni dans la
configuration de production :
- cle/ (droits 700) : clé de test sans mot de passe, utilisée par compiler.sh puis supprimée par lui ;
- conf/recette-A.conf.json et recette-B.conf.json : versions 1.6.0-recette.1 et .2, formats demandés, fichiers de
  mise à jour signés, clé publique de test, adresse https://localhost:8443/updates/latest.json ;
- tls/ : autorité de recette (7 jours) et certificat du serveur local (localhost, 127.0.0.1) ;
- etat.json : formats, identifiant de la clé de test (comparé à celui de la production, qui doit différer).

    python3 e2e/recette/preparer.py --cle --formats deb,appimage   # job de compilation : clé, configurations
    python3 e2e/recette/preparer.py --tls                          # job de scénario : autorité et certificat
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from commun import CLE_PRODUCTION, ORIGINE, RACINE, VERSION_A, VERSION_B, dossier_recette, garde_secrets  # noqa: E402
from masquer import masquer  # noqa: E402

FORMATS = {'deb', 'appimage', 'rpm', 'nsis', 'msi', 'app'}


def executer(cmd, **k):
    r = subprocess.run(cmd, capture_output=True, text=True, **k)
    if r.returncode:
        # Message d'erreur masqué : aucune matière de clé à l'écran, même si l'outil en imprimait.
        sys.exit(f'échec : {" ".join(cmd[:3])}… ({r.returncode})\n{masquer(r.stderr[-2000:])[0]}')
    return r.stdout


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--cle', action='store_true', help='clé de test, configurations A et B (job de compilation)')
    p.add_argument('--formats', default='', help='formats d\'installeur, séparés par des virgules (deb, appimage…)')
    p.add_argument('--tls', action='store_true', help='autorité de recette et certificat du serveur (job de scénario)')
    a = p.parse_args()
    if not (a.cle or a.tls):
        sys.exit('--cle et/ou --tls')
    garde_secrets()
    rec = dossier_recette()
    for sous in ('conf', 'tls', 'journaux', 'rapports', 'captures'):
        os.makedirs(os.path.join(rec, sous), exist_ok=True)
    if a.cle:
        formats = [f for f in a.formats.split(',') if f]
        if not formats or set(formats) - FORMATS:
            sys.exit(f'formats manquants ou inconnus : {a.formats}')
        cle_et_configurations(rec, formats)
    if a.tls:
        autorite(rec)
    print('recette préparée dans', rec)


def cle_et_configurations(rec, formats):
    os.makedirs(os.path.join(rec, 'cle'), exist_ok=True)
    os.chmod(os.path.join(rec, 'cle'), 0o700)

    # Clé de test : rien n'est affiché du contenu (la commande n'imprime que les chemins).
    cle = os.path.join(rec, 'cle', 'fontshift-recette.key')
    if os.path.exists(cle):
        sys.exit('une clé de test existe déjà dans ce dossier de recette : dossier neuf attendu')
    executer(['npx', 'tauri', 'signer', 'generate', '--ci', '-w', cle], cwd=RACINE)
    pub = open(cle + '.pub').read().strip()
    keyid = executer(['node', 'scripts/updater-manifest.mjs', 'keyid', cle + '.pub'], cwd=RACINE).strip().split()[-1]
    if keyid.upper() == CLE_PRODUCTION:
        sys.exit('garde : la clé de test porte l\'identifiant de la clé de production')
    print('clé de test :', keyid, '(production :', CLE_PRODUCTION + ')')

    for nom, version in (('A', VERSION_A), ('B', VERSION_B)):
        conf = {
            'version': version,
            'bundle': {'createUpdaterArtifacts': True, 'targets': formats},
            'plugins': {'updater': {'pubkey': pub, 'endpoints': [f'{ORIGINE}/updates/latest.json']}},
        }
        with open(os.path.join(rec, 'conf', f'recette-{nom}.conf.json'), 'w') as f:
            json.dump(conf, f, indent=2)

    with open(os.path.join(rec, 'etat.json'), 'w') as f:
        json.dump({'formats': formats, 'cle_test': keyid, 'versions': [VERSION_A, VERSION_B]}, f, indent=2)


def autorite(rec):
    """Autorité de recette et certificat du serveur (clés jamais versées dans un artefact)."""
    tls = os.path.join(rec, 'tls')
    if not shutil.which('openssl'):
        sys.exit('openssl absent')
    executer(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '7', '-keyout', f'{tls}/ca.key', '-out', f'{tls}/ca.pem',
              '-subj', '/CN=Fontshift recette CA (test)', '-addext', 'basicConstraints=critical,CA:TRUE', '-addext', 'keyUsage=critical,keyCertSign,cRLSign'])
    executer(['openssl', 'req', '-newkey', 'rsa:2048', '-nodes', '-keyout', f'{tls}/srv.key', '-out', f'{tls}/srv.csr', '-subj', '/CN=localhost'])
    with open(f'{tls}/srv.ext', 'w') as f:
        f.write('subjectAltName=DNS:localhost,IP:127.0.0.1\nbasicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\n')
    executer(['openssl', 'x509', '-req', '-in', f'{tls}/srv.csr', '-CA', f'{tls}/ca.pem', '-CAkey', f'{tls}/ca.key', '-CAcreateserial',
              '-days', '7', '-out', f'{tls}/srv.pem', '-extfile', f'{tls}/srv.ext'])
    os.remove(f'{tls}/ca.key')  # plus aucun certificat ne sera signé par cette autorité
    os.chmod(f'{tls}/srv.key', 0o600)


if __name__ == '__main__':
    main()
