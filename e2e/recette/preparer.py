"""Préparation d'une recette (lot 6B) : clé de signature de TEST, configurations A et B, autorité et certificat HTTPS.

Tout est créé dans le dossier de travail de la recette (RECETTE_DIR, hors du dépôt), jamais dans le dépôt ni dans la
configuration de production :
- cle/ (droits 700) : clé de test sans mot de passe, utilisée par compiler.sh puis supprimée par lui ;
- conf/recette-A.conf.json et recette-B.conf.json : versions de recette (1.6.0-recette.1 et .2 par défaut ; --versions
  pour Windows), formats demandés, fichiers de mise à jour signés, clé publique de test, adresse
  https://localhost:8443/updates/latest.json ;
- tls/ : autorité de recette et certificat du serveur local (localhost, 127.0.0.1) ; avec --contraintes-nom (Windows,
  autorité importée dans le magasin du système) : nom unique, contraintes de noms critiques (localhost, 127.0.0.1),
  validité d'un jour, tls/ca.json (sujet et empreintes, pour le retrait). La clé de l'autorité est supprimée dès le
  certificat du serveur signé. Les contraintes de noms limitent l'usage de l'autorité sans le rendre impossible
  partout : seul son retrait garantit la fin de la confiance ;
- etat.json : formats, versions, identifiant de la clé de test (comparé à celui de la production, qui doit différer).

Versions : contrôlées avant toute génération de clé. Pour le MSI (Windows Installer) : pré-version numérique seule
(65535 au plus) et B supérieure à A sur les trois premiers champs, seuls comparés par Windows Installer (sinon pas de
véritable montée de version).

    python3 e2e/recette/preparer.py --cle --formats deb,appimage                       # compilation Linux
    python3 e2e/recette/preparer.py --cle --formats nsis,msi --versions 1.6.0-1,1.6.1-1 # compilation Windows
    python3 e2e/recette/preparer.py --tls [--contraintes-nom]                         # job de scénario
"""
import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import ssl
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from commun import CLE_PRODUCTION, ORIGINE, RACINE, VERSION_A, VERSION_B, dossier_recette, exiger_utf8, garde_secrets  # noqa: E402
from masquer import masquer  # noqa: E402

FORMATS = {'deb', 'appimage', 'rpm', 'nsis', 'msi', 'app'}
IDENTIFIANT_CLE = re.compile(r'[0-9A-F]{16}')
SEMVER = re.compile(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?')
CONTRAINTES = 'nameConstraints=critical,permitted;DNS:localhost,permitted;IP:127.0.0.1/255.255.255.255'


def identifiant_cle(sortie):
    """Identifiant de la clé de test dans la sortie de « updater-manifest.mjs keyid » : une seule ligne de seize
    chiffres hexadécimaux majuscules. Sortie vide ou autre : ValueError (sans reproduire la sortie)."""
    lignes = [l.strip() for l in (sortie or '').splitlines() if l.strip()]
    if not lignes:
        raise ValueError('sortie vide (updater-manifest.mjs n\'a rien produit)')
    if len(lignes) != 1 or not IDENTIFIANT_CLE.fullmatch(lignes[0]):
        raise ValueError(f'sortie inattendue ({len(lignes)} ligne(s), {sum(map(len, lignes))} caractère(s)) : '
                         'seize chiffres hexadécimaux attendus')
    return lignes[0]


def outil(nom):
    """Chemin complet d'un outil (Windows : npx est un script .cmd, introuvable sans son extension)."""
    chemin = shutil.which(nom)
    if not chemin:
        sys.exit(f'{nom} introuvable')
    return chemin


def ordre_semver(v):
    m = SEMVER.fullmatch(v)
    pre = m.group(4)
    cles = [] if pre is None else [(0, int(x), '') if x.isdigit() else (1, 0, x) for x in pre.split('.')]
    return tuple(int(x) for x in m.groups()[:3]), pre is None, cles


def valider_versions(formats, va, vb):
    """Motif de refus des versions de recette, ou None : SemVer, B > A ; MSI : règle de Windows Installer."""
    from windows import montee_msi, version_msi
    for v in (va, vb):
        if not SEMVER.fullmatch(v or ''):
            return f'version {v!r} : SemVer attendu'
    if not ordre_semver(vb) > ordre_semver(va):
        return f'B ({vb}) doit être supérieure à A ({va})'
    if 'msi' in formats:
        try:
            version_msi(va), version_msi(vb)
        except ValueError as e:
            return str(e)
        if not montee_msi(va, vb):
            return (f'MSI : {va} → {vb} ne change pas les trois premiers champs ({version_msi(va)} → {version_msi(vb)}) : '
                    'Windows Installer n\'y verrait pas de montée de version')
    return None


def executer(cmd, **k):
    r = subprocess.run(cmd, capture_output=True, encoding='utf-8', **k)
    if r.returncode:
        # Message d'erreur masqué : aucune matière de clé à l'écran, même si l'outil en imprimait.
        sys.exit(f'échec : {" ".join(cmd[:3])}… ({r.returncode})\n{masquer(r.stderr[-2000:])[0]}')
    return r.stdout


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--cle', action='store_true', help='clé de test, configurations A et B (job de compilation)')
    p.add_argument('--formats', default='', help='formats d\'installeur, séparés par des virgules (deb, appimage…)')
    p.add_argument('--versions', default=f'{VERSION_A},{VERSION_B}', help='versions A et B, séparées par une virgule')
    p.add_argument('--tls', action='store_true', help='autorité de recette et certificat du serveur (job de scénario)')
    p.add_argument('--contraintes-nom', action='store_true', help='autorité à nom unique, contraintes de noms, un jour (Windows)')
    a = p.parse_args()
    if not (a.cle or a.tls):
        sys.exit('--cle et/ou --tls')
    exiger_utf8()
    garde_secrets()
    if a.cle:
        formats = [f for f in a.formats.split(',') if f]
        if not formats or set(formats) - FORMATS:
            sys.exit(f'formats manquants ou inconnus : {a.formats}')
        vs = a.versions.split(',')
        refus = 'deux versions attendues' if len(vs) != 2 else valider_versions(formats, *vs)
        if refus:
            sys.exit(f'versions refusées : {refus}')
    rec = dossier_recette()
    for sous in ('conf', 'tls', 'journaux', 'rapports', 'captures'):
        os.makedirs(os.path.join(rec, sous), exist_ok=True)
    if a.cle:
        cle_et_configurations(rec, formats, vs)
    if a.tls:
        autorite(rec, a.contraintes_nom)
    print('recette préparée dans', rec)


def cle_et_configurations(rec, formats, versions):
    dossier = os.path.join(rec, 'cle')
    os.makedirs(dossier, exist_ok=True)
    os.chmod(dossier, 0o700)

    # Clé de test : rien n'est affiché du contenu (la commande n'imprime que les chemins).
    cle = os.path.join(dossier, 'fontshift-recette.key')
    if os.path.exists(cle):
        sys.exit('une clé de test existe déjà dans ce dossier de recette : dossier neuf attendu')
    try:
        _cle_et_configurations(rec, formats, versions, cle)
    except BaseException:
        # Préparation interrompue avant compiler.sh (qui supprime la clé à sa sortie) : clé supprimée ici.
        shutil.rmtree(dossier, ignore_errors=True)
        print('clé de test supprimée (préparation interrompue)' if not os.path.exists(dossier) else
              '::error::clé de test NON supprimée après l\'échec de la préparation', file=sys.stderr)
        raise


def _cle_et_configurations(rec, formats, versions, cle):
    executer([outil('npx'), 'tauri', 'signer', 'generate', '--ci', '-w', cle], cwd=RACINE)
    pub = open(cle + '.pub').read().strip()
    try:
        keyid = identifiant_cle(executer([outil('node'), 'scripts/updater-manifest.mjs', 'keyid', cle + '.pub'], cwd=RACINE))
    except ValueError as e:
        sys.exit(f'identifiant de la clé de test illisible : {e}')
    if keyid == CLE_PRODUCTION:
        sys.exit('garde : la clé de test porte l\'identifiant de la clé de production')
    print('clé de test :', keyid, '(production :', CLE_PRODUCTION + ')')

    for nom, version in zip('AB', versions):
        conf = {
            'version': version,
            'bundle': {'createUpdaterArtifacts': True, 'targets': formats},
            'plugins': {'updater': {'pubkey': pub, 'endpoints': [f'{ORIGINE}/updates/latest.json']}},
        }
        with open(os.path.join(rec, 'conf', f'recette-{nom}.conf.json'), 'w') as f:
            json.dump(conf, f, indent=2)

    with open(os.path.join(rec, 'etat.json'), 'w') as f:
        json.dump({'formats': formats, 'cle_test': keyid, 'versions': list(versions)}, f, indent=2)


def autorite(rec, contraintes=False):
    """Autorité de recette et certificat du serveur (clés jamais versées dans un artefact)."""
    tls = os.path.join(rec, 'tls')
    openssl = outil('openssl')
    jours = '1' if contraintes else '7'
    sujet = 'Fontshift recette CA (test)'
    extensions = ['-addext', 'basicConstraints=critical,CA:TRUE', '-addext', 'keyUsage=critical,keyCertSign,cRLSign']
    if contraintes:
        sujet += ' ' + (os.environ.get('GITHUB_RUN_ID', '') + '-' + secrets.token_hex(4)).lstrip('-')
        extensions += ['-addext', CONTRAINTES]
    executer([openssl, 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', jours, '-keyout', f'{tls}/ca.key', '-out', f'{tls}/ca.pem',
              '-subj', f'/CN={sujet}'] + extensions)
    executer([openssl, 'req', '-newkey', 'rsa:2048', '-nodes', '-keyout', f'{tls}/srv.key', '-out', f'{tls}/srv.csr', '-subj', '/CN=localhost'])
    with open(f'{tls}/srv.ext', 'w') as f:
        f.write('subjectAltName=DNS:localhost,IP:127.0.0.1\nbasicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\n')
    executer([openssl, 'x509', '-req', '-in', f'{tls}/srv.csr', '-CA', f'{tls}/ca.pem', '-CAkey', f'{tls}/ca.key', '-CAcreateserial',
              '-days', jours, '-out', f'{tls}/srv.pem', '-extfile', f'{tls}/srv.ext'])
    os.remove(f'{tls}/ca.key')  # plus aucun certificat ne sera signé par cette autorité
    os.chmod(f'{tls}/srv.key', 0o600)
    if contraintes:
        der = ssl.PEM_cert_to_DER_cert(open(f'{tls}/ca.pem').read())
        texte = executer([openssl, 'x509', '-in', f'{tls}/ca.pem', '-noout', '-enddate', '-ext', 'nameConstraints'])
        with open(f'{tls}/ca.json', 'w', encoding='utf-8') as f:
            json.dump({'sujet': sujet, 'sha1': hashlib.sha1(der).hexdigest().upper(), 'sha256': hashlib.sha256(der).hexdigest(),
                       'controle_openssl': texte.strip()}, f, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    main()
