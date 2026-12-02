"""Témoins du banc de recette (lot 6B) : chaque garde-fou est éprouvé par un cas qui doit être refusé.

Faux secrets fabriqués à l'exécution (aléatoires, jamais écrits dans ce fichier) ; chaque refus vérifie aussi
qu'aucune valeur n'apparaît dans la sortie. Aucune compilation, aucun réseau, aucun droit particulier.
- garde_artefact.sh : refus (et dossier validé absent) pour clé PEM, fichier de clé Tauri, clé minisign en clair,
  ligne de clé seule, clé dans un fichier binaire, fichiers de clé par leur nom ; refus aussi pour toute inspection
  incomplète (grep en erreur avec ou sans motif trouvé, find en erreur, fichier ou dossier illisible, lien symbolique,
  fichier spécial) ; dossier propre accepté.
- masquer.py : matière de clé masquée, empreintes et chemins conservés.
- compiler.sh : échec d'un « tauri build » simulé qui imprime la clé : clé supprimée, rien à l'écran ; journal
  masqué puis gardé avant dépôt ; clé supprimée aussi après une réussite.
- recette.yml : chaque dépôt d'artefact conditionné à la réussite de son garde (évaluation des conditions pour
  chaque issue du garde), actions épinglées, déclenchement manuel, lecture seule, aucun secret ; campagne vide refusée.
- resume.py : rapports interrompus, incomplets, en double, à statut inconnu, campagne vide… jamais réussis.
- scripts/controle-publication.py : secrets, artefacts et données personnelles retrouvés dans l'historique, y
  compris dans des fichiers supprimés ensuite et dans un message de commit ; chaque chemin contrôlé malgré la
  déduplication des objets (objet déjà public sous un nom sensible, renommage, même objet sous deux noms) ; aucune
  valeur affichée.
- Windows (lot 6B.2), sur tout système : plan et graphe des jobs (jobs d'une plateforme non sélectionnée sautés sans
  bloquer les autres, résumé toujours exécuté), structure des jobs Windows (runner, nettoyage « always() »,
  Selenium épinglé), versions de recette (règle de Windows Installer, refus avant toute clé), autorité à contraintes
  de noms (un jour, nom unique, clé supprimée, certificat hors contrainte refusé par OpenSSL), unicité de
  l'installation et preuve de la relance sur données synthétiques, branche Windows des gardes simulée (PowerShell
  factice), noms de fichiers de clé sans distinction de casse.
- encodage (recette nº 3) : l'environnement du runner Windows (sorties Python en cp1252) est reproduit : affichage
  d'un témoin ou d'un contrôle refusé sans le mode UTF-8, accepté avec ; garde d'encodage au démarrage ; masquage sans
  perte d'un journal non UTF-8 ; sorties PowerShell avec BOM décodées, octets invalides refusés explicitement ;
  variables d'encodage posées sur les deux jobs Windows, aucun remplacement silencieux de caractères.
- updater-manifest.mjs : lancement direct reconnu quel que soit le chemin (relatif, absolu, espaces, caractères non
  ASCII, lien symbolique), import sans exécution ; preparer.py : identifiant de clé contrôlé (sortie vide ou
  invalide refusée clairement) et clé de test supprimée si la préparation échoue ; publier.py : générateur ou
  validateur muet refusé.

    python3 e2e/recette/temoins.py                  (PyYAML requis pour les témoins du workflow)
    python e2e/recette/temoins.py --garde-windows   (runner Windows : vraies jonctions, liens, accès refusés,
                                                     casse, espaces et Unicode ; rien d'autre)
"""
import base64
import csv
import hashlib
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import urllib.parse

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.abspath(os.path.join(ICI, '..', '..'))
sys.path.insert(0, ICI)
import windows as w  # noqa: E402
from commun import ECHOUE, NON_COUVERT, PARTIEL, REUSSI, SCENARIOS, exiger_utf8  # noqa: E402
from masquer import masquer  # noqa: E402

GARDE = os.path.join(ICI, 'garde_artefact.sh')
resultats = []


def temoin(condition, libelle):
    resultats.append(bool(condition))
    print(('OK     ' if condition else 'ÉCHEC  ') + libelle, flush=True)


def b64(n):
    return base64.b64encode(secrets.token_bytes(n)).decode()


# --- faux secrets -------------------------------------------------------------------------------------------
PEM_DEBUT, PEM_FIN = '-----BEGIN ' + 'PRIVATE KEY-----', '-----END ' + 'PRIVATE KEY-----'
CORPS_PEM = b64(600)
FAUX_PEM = PEM_DEBUT + '\n' + '\n'.join(CORPS_PEM[i:i + 64] for i in range(0, len(CORPS_PEM), 64)) + '\n' + PEM_FIN + '\n'
LIGNE_CLE = 'RWRT' + 'Y0Iy' + b64(153).replace('=', '')[:204]
TEXTE_CLE = 'untrusted comment: rsign ' + 'encrypted secret key\n' + LIGNE_CLE + '\n'
FICHIER_CLE_TAURI = base64.b64encode(TEXTE_CLE.encode()).decode()
VALEURS = [CORPS_PEM[:40], LIGNE_CLE[8:60], FICHIER_CLE_TAURI[60:120]]


def absent(texte):
    return not any(v in texte for v in VALEURS)


# --- fixtures déterministes de matière de clé (recette nº 12) ---------------------------------------------------
# Dérivées d'une graine fixe (sha256 en chaîne), identiques d'une exécution à l'autre ; les « / » sont placés à la
# main. LIGNE_DEFAUT reproduit exactement le défaut corrigé de masquer.py : une ligne PEM de 64 caractères à cinq « / »
# (plus d'un pour 16 caractères), que l'ancienne règle laissait lisible, comme environ 0,3 % des lignes aléatoires.
def fixture(graine, n):
    sortie, bloc = '', graine.encode()
    while len(sortie) < n:
        bloc = hashlib.sha256(bloc).digest()
        sortie += base64.b64encode(bloc).decode().rstrip('=').replace('/', 'Q').replace('+', 'k')
    return sortie[:n]


def avec_barres(texte, positions):
    return ''.join('/' if i in positions else c for i, c in enumerate(texte))


LIGNE_DEFAUT = avec_barres(fixture('recette12-defaut', 64), {5, 17, 29, 41, 53})
LIGNE_CHARGEE = avec_barres(fixture('recette12-chargee', 64), set(range(3, 64, 4)))
FRAGMENT_40 = avec_barres(fixture('recette12-fragment', 40), {7, 19, 31})
# Graine choisie pour que chaque élément ait la forme d'un mot (« loe », « ZH2 », « Meg ») : seule la longueur moyenne
# des éléments (3 caractères) la distingue d'un chemin.
ELEMENTS_COURTS = avec_barres(fixture('recette12-courts-38', 40), set(range(3, 40, 4)))
PEM_FIXE = (PEM_DEBUT + '\n' + LIGNE_DEFAUT + '\n' + LIGNE_CHARGEE + '\n' + fixture('recette12-fin', 42) + '==\n' + PEM_FIN + '\n')


def ancienne_regle(t):
    """Règle de masquer.py avant la recette nº 12 (au plus un « / » pour 16 caractères), pour éprouver les fixtures."""
    return (any(c.isupper() for c in t) and any(c.islower() for c in t) and any(c.isdigit() for c in t)
            and t.count('/') <= len(t) // 16)


def lancer(cmd, **k):
    r = subprocess.run(cmd, capture_output=True, encoding='utf-8', **k)
    return r.returncode, r.stdout + r.stderr


# --- 1. garde_artefact.sh ----------------------------------------------------------------------------------------
def temoins_garde(tmp):
    cas = {
        'clé PEM dans un journal': {'journaux/compilation.log': 'Info build\n' + FAUX_PEM},
        'fichier de clé Tauri (base64) dans un texte': {'conf/note.txt': FICHIER_CLE_TAURI + '\n'},
        'clé minisign en clair dans un rapport': {'rapports/r.json': json.dumps({'detail': TEXTE_CLE})},
        'ligne de clé seule': {'journaux/x.log': 'valeur ' + LIGNE_CLE + '\n'},
        'clé dans un fichier binaire': {'captures/a.png': b'\x89PNG\r\n\x1a\n\x00\x00' + FAUX_PEM.encode() + b'\x00'},
        'fichier .key (nom)': {'tls/srv.key': 'contenu anodin\n'},
        'fichier .p12 (nom)': {'certificat.p12': 'x'},
        'fichier .env (nom)': {'.env': 'X=1\n'},
        'numéro de série d\'autorité (nom)': {'tls/ca.srl': '01\n'},
        'fichier .KEY en majuscules (nom)': {'tls/SERVEUR.KEY': 'contenu anodin\n'},
        'fichier .Pfx en casse mixte (nom)': {'Certificat.Pfx': 'x'},
        'fichier .ENV en majuscules (nom)': {'.ENV': 'X=1\n'},
    }
    for libelle, fichiers in cas.items():
        src, dest = os.path.join(tmp, 'src-' + str(abs(hash(libelle)))), os.path.join(tmp, 'valide-' + str(abs(hash(libelle))))
        os.makedirs(os.path.join(src, 'rapports'))
        with open(os.path.join(src, 'rapports', 'propre.json'), 'w') as f:
            f.write('{"scenario": "x"}')
        for rel, contenu in fichiers.items():
            os.makedirs(os.path.dirname(os.path.join(src, rel)) or src, exist_ok=True)
            with open(os.path.join(src, rel), 'wb' if isinstance(contenu, bytes) else 'w') as f:
                f.write(contenu)
        code, sortie = lancer(['bash', GARDE, src, dest])
        temoin(code != 0 and not os.path.exists(dest) and absent(sortie), f'garde : {libelle} → dépôt refusé, dossier validé absent, valeur non affichée')
    src, dest = os.path.join(tmp, 'propre'), os.path.join(tmp, 'propre-valide')
    os.makedirs(os.path.join(src, 'rapports'))
    with open(os.path.join(src, 'rapports', 'r.json'), 'w') as f:
        f.write('{"empreinte": "' + 'a' * 64 + '"}')
    code, _ = lancer(['bash', GARDE, src, dest])
    temoin(code == 0 and os.path.isfile(os.path.join(dest, 'rapports', 'r.json')), 'garde : dossier propre → validé et copié')
    code, _ = lancer(['bash', GARDE, os.path.join(tmp, 'inexistant'), os.path.join(tmp, 'v')])
    temoin(code != 0 and not os.path.exists(os.path.join(tmp, 'v')), 'garde : dossier absent → refus')


def temoins_garde_inspection(tmp):
    """Inspection incomplète = refus : codes de grep et de find distingués, lecture impossible, lien, fichier spécial."""
    base = os.path.join(tmp, 'inspection')
    os.makedirs(base)
    os.chmod(tmp, 0o755)
    os.chmod(base, 0o755)
    garde = os.path.join(base, 'garde_artefact.sh')
    shutil.copy(GARDE, garde)
    os.chmod(garde, 0o755)
    n = [0]

    def cas(libelle, preparer, outil=None, autre_compte=False, motif=None, accepte=False, env_sup=None, sans=None):
        n[0] += 1
        src, parent = os.path.join(base, f'src{n[0]}'), os.path.join(base, f'p{n[0]}')
        os.makedirs(os.path.join(src, 'rapports'))
        os.makedirs(parent)
        for d in (src, os.path.join(src, 'rapports'), parent):
            os.chmod(d, 0o777 if d == parent else 0o755)
        with open(os.path.join(src, 'rapports', 'propre.json'), 'w') as f:
            f.write('{"ok": true}')
        os.chmod(os.path.join(src, 'rapports', 'propre.json'), 0o644)
        restaurer = preparer(src) or (lambda: None)
        env = dict(os.environ, TMPDIR='/tmp', **(env_sup or {}))
        if outil:  # outil simulé en tête du PATH
            bin_ = os.path.join(base, f'bin{n[0]}')
            os.makedirs(bin_)
            nom, script = outil
            with open(os.path.join(bin_, nom), 'w') as f:
                f.write('#!/usr/bin/env bash\n' + script)
            os.chmod(os.path.join(bin_, nom), 0o755)
            os.chmod(bin_, 0o755)
            env['PATH'] = bin_ + os.pathsep + env['PATH']
        env['TEMOIN_SOURCE'] = src  # pour les outils simulés qui modifient la source pendant le contrôle
        cmd = ['bash', garde, src, os.path.join(parent, 'valide')]
        if autre_compte and os.geteuid() == 0:  # root lit tout : lecture refusée éprouvée sous le compte nobody
            cmd = ['setpriv', '--reuid=65534', '--regid=65534', '--clear-groups'] + cmd
        code, sortie = lancer(cmd, env=env)
        restaurer()
        residu = [x for x in os.listdir(parent) if x.startswith('.garde.')]  # copie privée toujours supprimée
        if accepte:
            temoin(code == 0 and os.path.isdir(os.path.join(parent, 'valide')) and not residu, f'garde : {libelle} → validé')
            return
        temoin(code != 0 and not os.path.exists(os.path.join(parent, 'valide')) and absent(sortie) and motif in sortie and not residu
               and (sans is None or sans not in sortie),
               f'garde : {libelle} → dépôt refusé (« {motif} »), dossier validé absent, copie supprimée, valeur non affichée'
               + (f', sans « {sans} »' if sans else ''))

    def fichier_illisible(src):
        p = os.path.join(src, 'rapports', 'illisible.log')
        with open(p, 'w') as f:
            f.write('journal\n')
        os.chmod(p, 0)
        return lambda: os.chmod(p, 0o644)

    def dossier_illisible(src):
        d = os.path.join(src, 'captures')
        os.makedirs(d)
        with open(os.path.join(d, 'a.png'), 'w') as f:
            f.write('x')
        os.chmod(d, 0)
        return lambda: os.chmod(d, 0o755)

    def lien(src):
        dehors = os.path.join(base, f'dehors{n[0]}.txt')
        with open(dehors, 'w') as f:
            f.write(FAUX_PEM)
        os.symlink(dehors, os.path.join(src, 'rapports', 'lien.txt'))

    def fifo(src):
        os.mkfifo(os.path.join(src, 'rapports', 'tube'))

    lecture, parcours, special = "erreur de lecture pendant l'inspection (grep, code 2)", 'parcours incomplet', 'non inspectable'
    copie = 'erreur de lecture pendant la copie'
    cas('dossier propre inspecté sous le compte de contrôle', lambda s: None, autre_compte=True, accepte=True)
    # grep simulé (arguments du garde : -rlaE -- <motifs> <dossier>) : erreur de lecture, avec ou sans motif trouvé.
    cas('grep en erreur (code 2) sans motif trouvé', lambda s: None,
        ('grep', 'echo "grep: rapports/x: Input/output error" >&2\nexit 2\n'), motif=lecture)
    cas('grep en erreur (code 2) après un motif trouvé', lambda s: None,
        ('grep', 'echo "$4/rapports/propre.json"\necho "grep: rapports/x: Input/output error" >&2\nexit 2\n'), motif=lecture)
    cas('find en erreur (parcours incomplet)', lambda s: None,
        ('find', 'echo "find: rapports/x: Permission denied" >&2\nexit 1\n'), motif=parcours)
    cas('fichier illisible (lecture refusée au compte)', fichier_illisible, autre_compte=True, motif=copie)
    cas('dossier illisible (parcours refusé au compte)', dossier_illisible, autre_compte=True, motif=parcours)
    cas('lien symbolique vers un fichier extérieur contenant une clé', lien, motif=special)
    cas('fichier spécial (tube nommé)', fifo, motif=special)

    # Recette nº 6 : la source change pendant le contrôle. Seule la copie inspectée est déposée.
    cle = os.path.join(base, 'cle-injectee.pem')
    with open(cle, 'w') as f:
        f.write(FAUX_PEM)
    os.chmod(cle, 0o644)
    cp_reel, grep_reel = shutil.which('cp'), shutil.which('grep')
    injecter = f'cat {shlex.quote(cle)} >> "$TEMOIN_SOURCE/rapports/propre.json"\n'
    cas('source modifiée juste avant la copie (clé ajoutée)', lambda s: None,
        ('cp', injecter + f'exec {shlex.quote(cp_reel)} "$@"\n'), motif='matière de clé dans ')
    cas('source modifiée pendant l\'inspection de la copie (clé ajoutée)', lambda s: None,
        ('grep', injecter + f'exec {shlex.quote(grep_reel)} "$@"\n'), accepte=True)
    depot = os.path.join(base, f'p{n[0]}', 'valide', 'rapports', 'propre.json')
    depose_avant_lien = open(depot).read() if os.path.exists(depot) else None
    source = os.path.join(base, f'src{n[0]}', 'rapports', 'propre.json')
    depose = open(depot).read() if os.path.exists(depot) else None
    temoin(depose == depose_avant_lien == '{"ok": true}' and FAUX_PEM in open(source).read(),
           'garde : clé ajoutée à la source après la copie → absente du dépôt (seule la copie inspectée est validée)')
    cas('copie contenant un lien (outil de copie simulé) : refus immédiat, contenu non inspecté', lambda s: None,
        ('cp', f'{shlex.quote(cp_reel)} "$@" || exit $?\nln -s {shlex.quote(cle)} "${{@: -1}}/rapports/lien.key"\n'),
        motif=special, sans='fichier de clé')

    # Branche Windows (OS=Windows_NT), PowerShell simulé : point d'analyse, parcours en erreur, PowerShell absent.
    trace = os.path.join(base, 'trace-powershell')
    win = {'OS': 'Windows_NT'}
    ps = 'printf "%s\\n" "$GARDE_SOURCE" "$@" >> ' + trace + '\n'
    cas('Windows : parcours PowerShell sans point d\'analyse', lambda s: None, ('powershell.exe', ps + 'exit 0\n'), env_sup=win, accepte=True)
    vu = open(trace).read().split('\n') if os.path.exists(trace) else []
    script = ''
    if '-EncodedCommand' in vu:
        script = base64.b64decode(vu[vu.index('-EncodedCommand') + 1]).decode('utf-16-le')
    appels = [vu[i - 5] for i, x in enumerate(vu) if x == '-EncodedCommand' and i >= 5]  # dossier parcouru, par appel
    temoin(len(appels) == 2 and appels[0].endswith(f'src{n[0]}') and appels[1].endswith('/copie') and '.garde.' in appels[1]
           and 'ReparsePoint' in script and 'EnumerateFileSystemInfos' in script and 'exit 4' in script,
           'garde (Windows) : PowerShell parcourt la source, puis la copie inspectée (points d\'analyse non traversés, erreurs fatales)')
    cas('Windows : jonction ou lien signalé par PowerShell (code 3)', lambda s: None,
        ('powershell.exe', 'echo "C:\\recette\\src\\jonction"\nexit 3\n'), env_sup=win, motif="point d'analyse")
    cas('Windows : parcours PowerShell en erreur (accès refusé)', lambda s: None,
        ('powershell.exe', 'echo "illisible : C:\\recette\\src\\x" >&2\nexit 4\n'), env_sup=win, motif='parcours Windows incomplet')
    cas('Windows : PowerShell introuvable', lambda s: None, env_sup=win, motif='parcours Windows incomplet')


# --- 2. masquer.py -----------------------------------------------------------------------------------------------
def temoins_masquage():
    empreinte = secrets.token_hex(32)
    chemin = '/home/runner/work/fontshift/fontshift/src-tauri/target/release/bundle/deb/Fontshift_1.6.0_amd64.deb'
    texte = f'clé {FICHIER_CLE_TAURI}\n{TEXTE_CLE}sha256 {empreinte}\n{chemin}\n'
    sortie, n = masquer(texte)
    temoin(n >= 2 and absent(sortie) and empreinte in sortie and chemin in sortie,
           f'masquage : clé Tauri et clé minisign masquées ({n}), empreinte et chemin conservés')
    # Recette nº 12 : fixtures déterministes. Préconditions : chaque fixture a l'allure d'une donnée aléatoire et
    # l'ancienne règle la laissait lisible (défaut reproduit à l'identique).
    lignes_cle = (LIGNE_DEFAUT, LIGNE_CHARGEE, FRAGMENT_40, ELEMENTS_COURTS)
    import masquer as m
    courts = [e for e in m.SEPARATEURS.split(ELEMENTS_COURTS) if e]
    temoin(len(LIGNE_DEFAUT) == 64 and LIGNE_DEFAUT.count('/') == 5 and LIGNE_CHARGEE.count('/') == 16 and len(FRAGMENT_40) == 40
           and FRAGMENT_40.count('/') == 3 and len(ELEMENTS_COURTS) == 40 and ELEMENTS_COURTS.count('/') == 10
           and all(m.MOT.fullmatch(e) for e in courts) and sum(map(len, courts)) < 4 * len(courts) and all(any(c.isupper() for c in x) and any(c.islower() for c in x) and any(c.isdigit() for c in x)
                                                  for x in lignes_cle)
           and not any(ancienne_regle(x) for x in lignes_cle) and fixture('recette12-defaut', 64) == fixture('recette12-defaut', 64),
           'masquage : fixtures déterministes (ligne PEM à 5 « / », ligne à 16 « / », fragments de 40 à 3 et à 10 « / », éléments en forme de mots) '
           'laissées lisibles par l\'ancienne règle')
    sortie, n = masquer('Info build\n' + PEM_FIXE)
    temoin(n == 3 and not any(x in sortie for x in lignes_cle[:2]) and fixture('recette12-fin', 42) not in sortie
           and sortie == f'Info build\n{PEM_DEBUT}\n‹masqué›\n‹masqué›\n‹masqué›\n{PEM_FIN}\n',
           'masquage : bloc PEM masqué ligne par ligne, y compris la ligne à 5 « / » (défaut reproduit) et celle à 16 « / »')
    variable = avec_barres(fixture('recette12-variable', 48), {4, 12, 20, 33, 41})
    minisign = 'RWRTY0Iy' + avec_barres(fixture('recette12-minisign', 48), {6, 14, 22, 30, 38, 46})
    diag = (f'garde : erreur de lecture, jeton « {FRAGMENT_40} » refusé\n'
            f'environnement : TAURI_SIGNING_PRIVATE_KEY={variable}\n'
            f'stderr : …{LIGNE_DEFAUT[10:58]}… (tronqué)\n'
            f'clé minisign : {minisign} (fin)\n'
            f'jeton court : {ELEMENTS_COURTS}\n'
            f'chemin {chemin} ; sha256 {hashlib.sha256(b"recette12").hexdigest()} ; SHA1 {hashlib.sha1(b"recette12").hexdigest().upper()}\n')
    sortie = diagnostic(diag)
    fragments = (FRAGMENT_40, variable, LIGNE_DEFAUT[10:58], minisign[8:], ELEMENTS_COURTS)
    temoin(all(ancienne_regle(x) is False for x in fragments) and not any(x[:12] in sortie or x[-12:] in sortie for x in fragments)
           and sortie == ('garde : erreur de lecture, jeton « ‹masqué› » refusé\nenvironnement : ‹masqué›\nstderr : …‹masqué›… (tronqué)\n'
                          f'clé minisign : ‹masqué› (fin)\njeton court : ‹masqué›\nchemin {chemin} ; sha256 {hashlib.sha256(b"recette12").hexdigest()} ; '
                          f'SHA1 {hashlib.sha1(b"recette12").hexdigest().upper()}\n'),
           'masquage : fragments de clé isolés dans un diagnostic (jeton, variable d\'environnement, sortie tronquée, clé minisign), '
           'chargés en « / », masqués ; texte, chemin et empreintes conservés')
    lisibles = [chemin, '/home/runner/work/fontshift/fontshift/src-tauri/target/x86_64-pc-windows-msvc/release/bundle/nsis/Fontshift_1',
                'AppData/Local/Packages/Microsoft_WebView2_8wekyb3d8bbwe/LocalState/EBWebView',
                '/opt/hostedtoolcache/Python/3/x64/lib/python3/site-packages/selenium/webdriver/remote',
                'D:/a/_temp/fontshift-recette/outils/edgedriver-157/msedgedriver', 'refs/remotes/origin/HEAD/refs/heads/main/Recette12/WebView2',
                '--user-data-dir=/home/runner/work/_temp/app/EBWebView/Default2', 'src-tauri/target/aarch64-apple-darwin/release/bundle/macos/Fontshift',
                hashlib.sha256(b'empreinte').hexdigest(), hashlib.sha1(b'empreinte').hexdigest().upper(), 'ConvertStringSecurityDescriptorToSecurityDescriptorW']
    sortie, n = masquer('\n'.join(lisibles))
    temoin(n == 0 and sortie == '\n'.join(lisibles),
           'masquage : chemins (casse mêlée, chiffres, nombreux « / »), empreintes hexadécimales et identifiants conservés')


# --- 3. compiler.sh ----------------------------------------------------------------------------------------------
def temoins_compilation(tmp):
    for issue in ('échec', 'réussite', 'windows'):
        rec = os.path.join(tmp, f'rec-{issue}')
        for d in ('cle', 'conf', 'journaux'):
            os.makedirs(os.path.join(rec, d))
        with open(os.path.join(rec, 'cle', 'fontshift-recette.key'), 'w') as f:
            f.write(FICHIER_CLE_TAURI)
        with open(os.path.join(rec, 'etat.json'), 'w') as f:
            json.dump({'formats': ['deb']}, f)
        bin_ = os.path.join(tmp, f'bin-{issue}')
        os.makedirs(bin_)
        cible = os.path.join(tmp, f'cible-{issue}')
        # « npx » simulé : imprime la clé (pire cas d'un outil bavard), puis échoue ou produit un paquet.
        with open(os.path.join(bin_, 'npx'), 'w') as f:
            f.write('#!/usr/bin/env bash\ncat "$TAURI_SIGNING_PRIVATE_KEY"; echo\nbase64 -d "$TAURI_SIGNING_PRIVATE_KEY"\n'
                    'echo "Error failed to sign"\n'
                    + ('exit 1\n' if issue == 'échec' else
                       'mkdir -p "$CARGO_TARGET_DIR/release/bundle/deb"; echo paquet > "$CARGO_TARGET_DIR/release/bundle/deb/F.deb"\n'))
        os.chmod(os.path.join(bin_, 'npx'), 0o755)
        env = {k: v for k, v in os.environ.items() if not k.startswith(('TAURI_SIGNING_', 'APPLE_'))}
        env.update(PATH=bin_ + os.pathsep + env['PATH'], RECETTE_DIR=rec, CARGO_TARGET_DIR=cible)
        if issue == 'windows':  # branche Git Bash : « python » et cygpath (simulés), chemins en forme mixte
            for nom, script in (('python', f'exec {sys.executable} "$@"\n'), ('cygpath', 'echo "$2"\n')):
                with open(os.path.join(bin_, nom), 'w') as f:
                    f.write('#!/usr/bin/env bash\n' + script)
                os.chmod(os.path.join(bin_, nom), 0o755)
            env['OS'] = 'Windows_NT'
        code, sortie = lancer(['bash', os.path.join(ICI, 'compiler.sh')], env=env)
        cle_absente = not os.path.exists(os.path.join(rec, 'cle'))
        if issue == 'échec':
            temoin(code != 0 and cle_absente and absent(sortie), 'compilation simulée en échec, clé imprimée par l\'outil : clé supprimée, rien affiché')
            journal = os.path.join(rec, 'journaux', 'compilation-A.log')
            brut, valide = os.path.join(tmp, 'journaux-brut'), os.path.join(tmp, 'journaux-valides')
            shutil.copytree(os.path.join(rec, 'journaux'), brut)
            garde_brut, _ = lancer(['bash', GARDE, brut, os.path.join(tmp, 'sans-masquage')])
            lancer([sys.executable, os.path.join(ICI, 'masquer.py'), '--fichiers', os.path.join(brut, 'compilation-A.log')])
            code_g, sortie_g = lancer(['bash', GARDE, brut, valide])
            depose = open(os.path.join(valide, 'compilation-A.log')).read() if os.path.isdir(valide) else ''
            temoin(not absent(open(journal).read()) and garde_brut != 0, 'journal brut contenant la clé : garde refuse son dépôt')
            temoin(code_g == 0 and depose and absent(depose) and absent(sortie_g), 'journal masqué puis gardé : déposable, sans aucune matière de clé')
        else:
            temoin(code == 0 and cle_absente and absent(sortie) and os.path.isfile(os.path.join(rec, 'builds', 'B', 'F.deb')),
                   'compilation simulée réussie' + (' (branche Windows)' if issue == 'windows' else '') + ' : clé supprimée à la sortie, rien affiché')


# --- 4. recette.yml ----------------------------------------------------------------------------------------------
def evaluer(condition, issues, echec_avant):
    """Évaluation des conditions d'étape utilisées par recette.yml (sous-ensemble strict de la syntaxe GitHub)."""
    termes = [t.strip() for t in (condition or '').split('&&') if t.strip()]
    if not any(t in ('always()', 'success()', 'failure()', 'cancelled()') for t in termes):
        termes.append('success()')  # règle de GitHub : success() implicite sans fonction de statut
    valeur = True
    for t in termes:
        m = re.fullmatch(r"steps\.([A-Za-z0-9_-]+)\.outcome == 'success'", t)
        if t == 'always()':
            v = True
        elif t == 'success()':
            v = not echec_avant
        elif m:
            v = issues.get(m.group(1)) == 'success'
        else:
            raise ValueError(f'condition non prise en charge par le témoin : {t}')
        valeur = valeur and v
    return valeur


def temoins_workflow():
    try:
        import yaml
    except ImportError:
        temoin(False, 'workflow : PyYAML absent (python3-yaml)')
        return
    chemin = os.path.join(RACINE, '.github', 'workflows', 'recette.yml')
    texte = open(chemin, encoding='utf-8').read()
    w = yaml.safe_load(texte)
    declencheurs = w.get(True) or w.get('on')
    temoin(list(declencheurs) == ['workflow_dispatch'], 'workflow : lancement manuel seulement')
    temoin(w.get('permissions') == {'contents': 'read'} and 'secrets.' not in texte, 'workflow : jeton en lecture seule, aucun secret référencé')
    uses = re.findall(r'uses:\s*(\S+)', texte)
    temoin(uses and all(re.fullmatch(r'[\w.-]+/[\w.-]+@[0-9a-f]{40}', u) for u in uses), f'workflow : {len(uses)} actions épinglées par empreinte de commit')
    depots = 0
    for nom_job, job in w['jobs'].items():
        etapes = job.get('steps', [])
        for i, e in enumerate(etapes):
            if 'upload-artifact' not in str(e.get('uses', '')):
                continue
            depots += 1
            cond = str(e.get('if', ''))
            m = re.search(r"steps\.([A-Za-z0-9_-]+)\.outcome == 'success'", cond)
            garde = next((x for x in etapes[:i] if m and x.get('id') == m.group(1)), None)
            chemin_depot = e['with']['path'].replace('${{ runner.temp }}', '$RUNNER_TEMP')
            appel = re.search(r'garde_artefact\.sh\s+"[^"]+"\s+"([^"]+)"', (garde or {}).get('run', ''))
            lie = bool(garde and appel and appel.group(1) == chemin_depot)
            sur = lie
            for issue in ('failure', 'skipped', 'cancelled'):
                for echec_avant in (True, False):
                    sur = sur and not evaluer(cond, {m.group(1): issue}, echec_avant or issue == 'failure')
            sur = sur and evaluer(cond, {m.group(1): 'success'}, False)
            temoin(sur, f"workflow : dépôt « {e['with']['name']} » ({nom_job}) seulement si le garde « {m.group(1) if m else '?'} » "
                        'a réussi sur le même dossier (refusé pour échec, saut ou annulation du garde)')
    temoin(depots == 8, f'workflow : {depots} dépôts d\'artefacts (Linux, Windows, banc à vide), tous contrôlés')
    entrees = declencheurs['workflow_dispatch']['inputs']
    noms_cases = ('deb_pkexec', 'deb_sudo', 'appimage', 'windows_nsis', 'windows_msi', 'windows_prevalidation', 'windows_a_vide')
    temoin(set(entrees) == set(noms_cases) and all(e.get('type') == 'boolean' and e.get('default') is False for e in entrees.values()),
           'workflow : sept cases (Linux, Windows, prévalidation Windows, banc Windows à vide), toutes décochées par défaut')
    temoin('ne valide pas la recette native' in entrees.get('windows_prevalidation', {}).get('description', '')
           and 'Une prévalidation réussie ne valide pas la recette native' in re.sub(r'\n#\s*', ' ', texte.split('\non:')[0])
           and 'ne valide pas la recette native' in open(os.path.join(ICI, 'LISEZMOI.md'), encoding='utf-8').read(),
           'workflow : une prévalidation réussie ne valide pas la recette native (case, en-tête du workflow, LISEZMOI)')

    # Plan : sorties pour chaque sélection, campagne vide refusée, prévalidation obligatoire avant toute compilation Windows.
    plan = next(e for e in w['jobs']['plan']['steps'] if e.get('id') == 'plan')
    cles = ('DEB_PKEXEC', 'DEB_SUDO', 'APPIMAGE', 'WINDOWS_NSIS', 'WINDOWS_MSI', 'WINDOWS_PREVALIDATION', 'WINDOWS_A_VIDE')
    selections = [
        ((0, 0, 0, 0, 0, 0, 0), None),
        ((0, 0, 0, 0, 0, 1, 0), ('[]', '', 'false', '[]', 'true', 'false')),
        ((1, 0, 0, 0, 0, 0, 0), ('["pkexec"]', 'linux-deb-pkexec', 'true', '[]', 'false', 'false')),
        ((1, 1, 1, 0, 0, 0, 0), ('["pkexec","sudo"]', 'linux-deb-pkexec,linux-deb-sudo,linux-appimage', 'true', '[]', 'false', 'false')),
        ((0, 0, 1, 0, 0, 0, 0), ('[]', 'linux-appimage', 'true', '[]', 'false', 'false')),
        ((0, 0, 0, 1, 0, 0, 0), ('[]', 'windows-nsis', 'false', '["nsis"]', 'true', 'false')),
        ((0, 0, 0, 1, 1, 0, 0), ('[]', 'windows-nsis,windows-msi', 'false', '["nsis","msi"]', 'true', 'false')),
        ((0, 0, 0, 1, 1, 1, 0), ('[]', 'windows-nsis,windows-msi', 'false', '["nsis","msi"]', 'true', 'false')),
        ((1, 0, 0, 0, 1, 0, 0), ('["pkexec"]', 'linux-deb-pkexec,windows-msi', 'true', '["msi"]', 'true', 'false')),
        ((1, 0, 0, 0, 0, 1, 0), ('["pkexec"]', 'linux-deb-pkexec', 'true', '[]', 'true', 'false')),
        # Banc Windows à vide : prévalidation imposée, jamais un scénario attendu (aucun résumé à lui seul).
        ((0, 0, 0, 0, 0, 0, 1), ('[]', '', 'false', '[]', 'true', 'true')),
        ((0, 0, 0, 1, 0, 0, 1), ('[]', 'windows-nsis', 'false', '["nsis"]', 'true', 'true')),
    ]
    def executer_plan(selection):
        sortie = tempfile.NamedTemporaryFile(delete=False).name
        env = dict(os.environ, GITHUB_OUTPUT=sortie, **{k: 'true' if v else 'false' for k, v in zip(cles, selection)})
        code, texte_plan = lancer(['bash', '-e', '-c', plan['run']], env=env)
        produit = dict(l.split('=', 1) for l in open(sortie).read().split('\n') if '=' in l)
        os.remove(sortie)
        return code, texte_plan, produit

    for selection, attendu in selections:
        code, texte_plan, produit = executer_plan(selection)
        if attendu is None:
            temoin(code != 0 and 'aucun scénario' in texte_plan and not produit, 'plan : aucune case cochée → campagne refusée')
            continue
        obtenu = tuple(produit.get(k) for k in ('voies', 'attendus', 'linux', 'windows', 'prevalidation', 'a_vide'))
        temoin(code == 0 and obtenu == attendu, f'plan : sélection {selection} → {produit.get("attendus") or "aucun scénario"}, '
                                                f'Windows {produit.get("windows")}, prévalidation {produit.get("prevalidation")}, '
                                                f'banc à vide {produit.get("a_vide")}')

    # Graphe des jobs (règles de GitHub : success() implicite, job sauté si un job requis est sauté ou en échec).
    jobs = w['jobs']
    ordre = ['plan', 'prevalidation-windows', 'banc-windows-a-vide', 'compilation-linux', 'deb', 'appimage', 'compilation-windows', 'windows',
             'resume']
    temoin(set(jobs) == set(ordre), f'workflow : jobs {sorted(jobs)}')
    temoin(set(jobs['resume'].get('needs', [])) == set(ordre) - {'resume', 'banc-windows-a-vide'},
           'workflow : le résumé attend tous les jobs de recette, jamais le banc à vide')
    sans_condition = [j for j in ordre[1:-1] if not re.search(r'needs\.plan\.outputs\.\w+|inputs\.\w+', str(jobs[j].get('if', '')))]
    temoin(not sans_condition, 'workflow : chaque job de plateforme porte sa propre condition de sélection (pas seulement celle '
                               f'de ses dépendances) {sans_condition or ""}')

    def simuler(sorties, choix, issues):
        res = {}
        for nom in ordre:
            job = jobs[nom]
            needs = job.get('needs', [])
            needs = [needs] if isinstance(needs, str) else needs
            entrees_ctx = {k: bool(v) for k, v in zip(noms_cases, choix)}
            ok = evaluer_job(job.get('if'), {n: res[n] for n in needs}, sorties, entrees_ctx)
            res[nom] = issues.get(nom, 'success') if ok else 'skipped'
        return res

    pv, bv, cw_, w_, r_ = 'prevalidation-windows', 'banc-windows-a-vide', 'compilation-windows', 'windows', 'resume'
    attentes = [  # (libellé, cases, issues imposées, issues attendues, issue de la campagne)
        ('Windows seul (NSIS et MSI)', (0, 0, 0, 1, 1, 0, 0), {}, {pv: 'success', bv: 'skipped', 'compilation-linux': 'skipped', 'deb': 'skipped',
                                                                  'appimage': 'skipped', cw_: 'success', w_: 'success', r_: 'success'}, 'success'),
        ('Linux seul', (1, 1, 1, 0, 0, 0, 0), {}, {pv: 'skipped', bv: 'skipped', 'compilation-linux': 'success', 'deb': 'success',
                                                  'appimage': 'success', cw_: 'skipped', w_: 'skipped', r_: 'success'}, 'success'),
        ('AppImage seule', (0, 0, 1, 0, 0, 0, 0), {}, {pv: 'skipped', 'compilation-linux': 'success', 'deb': 'skipped', 'appimage': 'success',
                                                      cw_: 'skipped', w_: 'skipped', r_: 'success'}, 'success'),
        ('mixte', (1, 0, 0, 0, 1, 0, 0), {}, {pv: 'success', bv: 'skipped', 'compilation-linux': 'success', 'deb': 'success',
                                             'appimage': 'skipped', cw_: 'success', w_: 'success', r_: 'success'}, 'success'),
        ('prévalidation seule', (0, 0, 0, 0, 0, 1, 0), {}, {pv: 'success', bv: 'skipped', 'compilation-linux': 'skipped', 'deb': 'skipped',
                                                           'appimage': 'skipped', cw_: 'skipped', w_: 'skipped', r_: 'skipped'}, 'success'),
        ('prévalidation seule, en échec', (0, 0, 0, 0, 0, 1, 0), {pv: 'failure'}, {cw_: 'skipped', w_: 'skipped', r_: 'skipped'}, 'failure'),
        ('Linux et prévalidation', (1, 0, 0, 0, 0, 1, 0), {}, {pv: 'success', 'compilation-linux': 'success', 'deb': 'success',
                                                              cw_: 'skipped', w_: 'skipped', r_: 'success'}, 'success'),
        ('Windows seul, prévalidation en échec', (0, 0, 0, 1, 0, 0, 0), {pv: 'failure'}, {cw_: 'skipped', w_: 'skipped', r_: 'success'}, 'failure'),
        ('Windows seul, prévalidation annulée', (0, 0, 0, 1, 0, 0, 0), {pv: 'cancelled'}, {cw_: 'skipped', w_: 'skipped'}, 'failure'),
        ('mixte, prévalidation en échec', (1, 0, 0, 0, 1, 0, 0), {pv: 'failure'}, {'compilation-linux': 'success', 'deb': 'success',
                                                                                  cw_: 'skipped', w_: 'skipped', r_: 'success'}, 'failure'),
        ('Windows seul, compilation Windows en échec', (0, 0, 0, 1, 0, 0, 0), {cw_: 'failure'},
         {pv: 'success', w_: 'skipped', 'compilation-linux': 'skipped', r_: 'success'}, 'failure'),
        ('mixte, compilation Linux en échec', (1, 0, 0, 1, 0, 0, 0), {'compilation-linux': 'failure'},
         {'deb': 'skipped', pv: 'success', cw_: 'success', w_: 'success', r_: 'success'}, 'failure'),
        ('mixte, scénario Windows en échec', (1, 0, 0, 1, 0, 0, 0), {w_: 'failure'}, {'deb': 'success', r_: 'success'}, 'failure'),
        ('campagne vide (plan en échec)', (0, 0, 0, 0, 0, 0, 0), {'plan': 'failure'}, {j: 'skipped' for j in ordre[1:]}, 'failure'),
        # Banc Windows à vide : après la prévalidation, indépendant des scénarios ; jamais résumé.
        ('banc à vide seul', (0, 0, 0, 0, 0, 0, 1), {}, {pv: 'success', bv: 'success', 'compilation-linux': 'skipped', 'deb': 'skipped',
                                                        'appimage': 'skipped', cw_: 'skipped', w_: 'skipped', r_: 'skipped'}, 'success'),
        ('banc à vide seul, prévalidation en échec', (0, 0, 0, 0, 0, 0, 1), {pv: 'failure'}, {bv: 'skipped', r_: 'skipped'}, 'failure'),
        ('banc à vide seul, en échec', (0, 0, 0, 0, 0, 0, 1), {bv: 'failure'}, {pv: 'success', cw_: 'skipped', r_: 'skipped'}, 'failure'),
        ('banc à vide et NSIS, banc en échec', (0, 0, 0, 1, 0, 0, 1), {bv: 'failure'}, {pv: 'success', cw_: 'success', w_: 'success',
                                                                                       r_: 'success'}, 'failure'),
        ('banc à vide et NSIS, prévalidation en échec', (0, 0, 0, 1, 0, 0, 1), {pv: 'failure'}, {bv: 'skipped', cw_: 'skipped', w_: 'skipped',
                                                                                                r_: 'success'}, 'failure'),
    ]
    for libelle, choix, issues, attendu, campagne in attentes:
        res = simuler(executer_plan(choix)[2], choix, issues)
        ecarts = {k: res[k] for k, v in attendu.items() if res[k] != v}
        issue = issue_campagne(res)
        temoin(not ecarts and issue == campagne, f'graphe des jobs : {libelle} → ' + ', '.join(f'{k} {res[k]}' for k in ordre[1:])
               + f' ; campagne {issue}' + (f' ; écarts {ecarts}' if ecarts else ''))

    # Jobs Windows : runner, prévalidation avant toute compilation, ordre des étapes, nettoyage toujours exécuté, outils épinglés.
    cw, jw, pw = jobs['compilation-windows'], jobs['windows'], jobs['prevalidation-windows']
    windows_jobs = sorted(j for j, x in jobs.items() if 'windows' in str(x.get('runs-on', '')))
    temoin(windows_jobs == ['banc-windows-a-vide', 'compilation-windows', 'prevalidation-windows', 'windows']
           and all(jobs[j].get('runs-on') == 'windows-2025' for j in windows_jobs), 'workflow : jobs Windows sur windows-2025 seulement')
    besoins_cw = cw.get('needs', [])
    temoin('prevalidation-windows' in besoins_cw and "needs.prevalidation-windows.result == 'success'" in str(cw.get('if', ''))
           and not re.search(r'always\(\)|failure\(\)|cancelled\(\)', str(cw.get('if', ''))),
           'workflow Windows : compilation seulement après une prévalidation réussie sur le même run (aucune condition always())')
    texte_pv = yaml.safe_dump(pw, width=1000, allow_unicode=True)
    etapes_pv = pw.get('steps', [])
    co_pv = next((e for e in etapes_pv if 'actions/checkout' in str(e.get('uses', ''))), {})
    tem_pv = [e for e in etapes_pv if 'temoins.py --garde-windows' in str(e.get('run', ''))]
    interdits = [m for m in ('upload-artifact', 'download-artifact', 'actions/cache', 'setup-node', 'npm ', 'cargo', 'rustup',
                             'compiler.sh', 'preparer.py', 'scenario_windows.py', 'secrets.', 'TAURI_SIGNING_PRIVATE', 'permissions')
                 if m in texte_pv]
    temoin(not interdits and str(pw.get('if', '')) == "needs.plan.outputs.prevalidation == 'true'" and pw.get('needs') == 'plan',
           f'prévalidation Windows : sur demande ou avant toute compilation Windows ; ni compilation, ni clé, ni secret, ni artefact, ni cache {interdits or ""}')
    temoin(co_pv.get('with', {}).get('persist-credentials') is False and co_pv.get('with', {}).get('sparse-checkout') == 'e2e/recette'
           and any('TAURI_SIGNING_' in str(e.get('run', '')) for e in etapes_pv[:1]),
           'prévalidation Windows : garde des variables de signature d\'abord, extraction partielle (banc seul) sans identifiants persistés')
    temoin(isinstance(pw.get('timeout-minutes'), int) and pw['timeout-minutes'] <= 15 and len(tem_pv) == 1
           and isinstance(tem_pv[0].get('timeout-minutes'), int) and tem_pv[0]['timeout-minutes'] <= 10,
           'prévalidation Windows : bornée dans le temps (job 15 min au plus, témoins 10 min au plus)')
    runs = [str(e.get('run', '')) for e in jw['steps']]
    def indice(motif):
        return next((i for i, r in enumerate(runs) if motif in r), -1)
    i_out, i_tls, i_sc, i_net, i_gar = (indice(m) for m in ('exigences-windows.txt', 'preparer.py --tls --contraintes-nom',
                                                             'scenario_windows.py', 'nettoyage_windows.py', 'garde_artefact.sh'))
    temoin(-1 < i_out < i_tls < i_sc < i_net < i_gar and indice('temoins.py') == -1,
           'workflow Windows : outils, autorité, scénario, nettoyage, garde (dans cet ordre) ; témoins des gardes en prévalidation')
    temoin(str(jw['steps'][i_net].get('if')) == 'always()' and str(jw['steps'][i_gar].get('if')) == 'always()',
           'workflow Windows : nettoyage de l\'autorité et garde des résultats exécutés quoi qu\'il arrive (always())')
    pip = runs[i_out]
    temoin(all(x in pip for x in ('--require-hashes', '--only-binary :all:', '--no-deps', '-r e2e/recette/exigences-windows.txt'))
           and 'tauri-driver --locked --version 2.1.0' in pip, 'workflow Windows : Selenium et dépendances installés par empreintes seulement, tauri-driver épinglé')
    texte_w = yaml.safe_dump(cw) + yaml.safe_dump(jw) + yaml.safe_dump(jobs['banc-windows-a-vide'])
    temoin('apt-get' not in texte_w and 'sudo ' not in texte_w and 'SSL_CERT_FILE' not in texte_w, 'workflow Windows : aucune commande Linux, aucun contournement TLS')
    m = re.search(r'preparer\.py --cle --formats (\S+) --versions (\S+)', yaml.safe_dump(cw, width=1000))
    from preparer import valider_versions
    temoin(m and m.group(1) == 'nsis,msi' and valider_versions(m.group(1).split(','), *m.group(2).split(',')) is None
           and m.group(2) == '1.6.0-1,1.6.1-1', f'workflow Windows : versions de recette {m and m.group(2)} acceptées (montée de version MSI réelle)')


def issue_campagne(res):
    """Issue d'un run GitHub : en échec dès qu'un job a échoué ou a été annulé (jobs sautés exclus)."""
    return 'failure' if any(r in ('failure', 'cancelled') for r in res.values()) else 'success'


def evaluer_job(condition, needs, sorties, entrees):
    """Condition d'un job (sous-ensemble de la syntaxe GitHub utilisé par recette.yml) ; success() implicite."""
    termes = [t.strip() for t in str(condition or '').split('&&') if t.strip()]
    if not any(t in ('always()', 'success()', 'failure()', 'cancelled()') for t in termes):
        termes.append('success()')
    for t in termes:
        if t == 'always()':
            continue
        if t == 'success()':
            if any(r != 'success' for r in needs.values()):
                return False
            continue
        m = re.fullmatch(r"(needs\.plan\.outputs\.\w+|needs\.[\w-]+\.result|inputs\.\w+)(?:\s*(==|!=)\s*'([^']*)')?", t)
        if not m:
            raise ValueError(f'condition non prise en charge par le témoin : {t}')
        ref, op, val = m.groups()
        if ref.endswith('.result'):
            nom = ref.split('.')[1]
            if nom not in needs:
                raise ValueError(f'condition sur un job non requis : {t}')
            v = needs[nom]
        elif ref.startswith('needs.plan.outputs.'):
            v = sorties.get(ref.rsplit('.', 1)[1], '')
        else:
            v = entrees[ref.split('.', 1)[1]]
        if op is None:
            if not v:
                return False
        elif (v == val) != (op == '=='):
            return False
    return True


# --- 5. resume.py ------------------------------------------------------------------------------------------------
def rapport(nom, fin=True, retirer=(), statut=None, ajouter=()):
    reg = SCENARIOS[nom]
    controles = [{'id': i, 'statut': 'réussi', 'libelle': i} for i in reg['obligatoires'] if i not in retirer]
    controles += [{'id': i, 'statut': 'non couvert', 'libelle': i} for i in reg['non_couverts'] if i not in retirer]
    for i, s in (statut or {}).items():
        c = next((c for c in controles if c['id'] == i), None)
        if c is None:
            controles.append({'id': i, 'statut': s, 'libelle': i})
        else:
            c['statut'] = s
    controles += list(ajouter)
    d = {'scenario': nom, 'debut': '2026-11-28T20:00:00Z', 'systeme': {'os': 'témoin'}, 'controles': controles, 'limites': []}
    if fin:
        d['fin'] = '2026-11-28T20:10:00Z'
    return d


def temoins_resume(tmp):
    resume = os.path.join(ICI, 'resume.py')
    cas = [
        ('trois scénarios complets', {'a': [rapport('linux-deb-pkexec'), rapport('linux-deb-sudo'), rapport('linux-appimage')]},
         'linux-deb-pkexec,linux-deb-sudo,linux-appimage', 0, 'Campagne : réussi'),
        ('limite déclarée listée hors périmètre', {'a': [rapport('linux-deb-pkexec')]}, 'linux-deb-pkexec', 0, 'Hors périmètre'),
        ('rapport interrompu (sans « fin »)', {'a': [rapport('linux-appimage', fin=False)]}, 'linux-appimage', 1, 'rapport interrompu'),
        ('contrôle obligatoire absent', {'a': [rapport('linux-appimage', retirer=('installation-B',))]}, 'linux-appimage', 1, 'obligatoires absents'),
        ('contrôle en double', {'a': [rapport('linux-appimage', ajouter=({'id': 'voie', 'statut': 'réussi', 'libelle': 'v'},))]}, 'linux-appimage', 1, 'en double'),
        ('statut inconnu', {'a': [rapport('linux-appimage', statut={'conversion': 'ok'})]}, 'linux-appimage', 1, 'statut inconnu'),
        ('contrôle obligatoire non couvert', {'a': [rapport('linux-appimage', statut={'voie': 'non couvert'})]}, 'linux-appimage', 1, 'obligatoires non couverts'),
        ('limite déclarée absente', {'a': [rapport('linux-deb-sudo', retirer=('mot-de-passe-graphique',))]}, 'linux-deb-sudo', 1, 'limites déclarées'),
        ('limite déclarée comptée réussie', {'a': [rapport('linux-deb-sudo', statut={'mot-de-passe-graphique': 'réussi'})]}, 'linux-deb-sudo', 1, 'limites déclarées'),
        ('contrôle échoué', {'a': [rapport('linux-appimage', statut={'redemarrage': 'échoué'})]}, 'linux-appimage', 1, 'Campagne : échoué'),
        ('contrôle partiel', {'a': [rapport('linux-appimage', statut={'telechargement': 'partiel'})]}, 'linux-appimage', 1, 'Campagne : partiel'),
        ('campagne sans scénario', {'a': [rapport('linux-appimage')]}, '', 1, 'sans aucun scénario'),
        ('scénario attendu inconnu', {'a': [rapport('linux-appimage')]}, 'linux-appimage,macos-app', 1, 'inconnus'),
        ('Windows : NSIS et MSI complets', {'a': [rapport('windows-nsis')], 'b': [rapport('windows-msi')]}, 'windows-nsis,windows-msi', 0, 'Campagne : réussi'),
        ('campagne mixte Linux et Windows', {'a': [rapport('linux-deb-sudo')], 'b': [rapport('windows-msi')]}, 'linux-deb-sudo,windows-msi', 0, 'Campagne : réussi'),
        ('Windows : limite « compte standard » absente', {'a': [rapport('windows-nsis', retirer=('compte-standard',))]}, 'windows-nsis', 1, 'limites déclarées'),
        ('Windows : relance non prouvée (partiel)', {'a': [rapport('windows-msi', statut={'redemarrage': 'partiel'})]}, 'windows-msi', 1, 'Campagne : partiel'),
        ('Windows : autorité de recette non retirée', {'a': [rapport('windows-nsis', statut={'autorite-retiree': 'échoué'})]}, 'windows-nsis', 1, 'Campagne : échoué'),
        ('Windows : contrôle d\'unicité absent', {'a': [rapport('windows-msi', retirer=('produit-unique',))]}, 'windows-msi', 1, 'obligatoires absents'),
        ('Windows : retrait de l\'autorité absent du rapport', {'a': [rapport('windows-nsis', retirer=('autorite-retiree',))]}, 'windows-nsis', 1, 'obligatoires absents'),
        ('Windows : preuve de relance absente du rapport', {'a': [rapport('windows-msi', retirer=('redemarrage',))]}, 'windows-msi', 1, 'obligatoires absents'),
        ('Windows : nettoyage TLS non prouvé (contrôle sans autorité absent)', {'a': [rapport('windows-nsis', retirer=('tls-sans-autorite',))]}, 'windows-nsis', 1, 'obligatoires absents'),
        ('Windows : rapport MSI attendu manquant', {'a': [rapport('windows-nsis')]}, 'windows-nsis,windows-msi', 1, 'aucun rapport'),
        ('rapport manquant', {'a': [rapport('linux-appimage')]}, 'linux-appimage,linux-deb-sudo', 1, 'aucun rapport'),
        ('rapport inattendu', {'a': [rapport('linux-appimage'), rapport('linux-deb-sudo')]}, 'linux-appimage', 1, 'inattendu'),
        ('rapport en double', {'a': [rapport('linux-appimage')], 'b': [rapport('linux-appimage')]}, 'linux-appimage', 1, 'en double'),
        ('rapport illisible', {'a': ['{ tronqué']}, 'linux-appimage', 1, 'illisible'),
    ]
    for n, (libelle, dossiers, attendus, code_attendu, marque) in enumerate(cas):
        racine = os.path.join(tmp, f'rapports-{n}')
        for sous, docs in dossiers.items():
            os.makedirs(os.path.join(racine, sous))
            for j, d in enumerate(docs):
                with open(os.path.join(racine, sous, f'r{j}.json'), 'w', encoding='utf-8') as f:
                    f.write(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False))
        env = {k: v for k, v in os.environ.items() if k != 'GITHUB_STEP_SUMMARY'}
        code, sortie = lancer([sys.executable, resume, racine, '--attendus', attendus], env=env)
        temoin(code == code_attendu and marque in sortie, f'résumé : {libelle} → code {code}' + (' (refusé)' if code else ' (accepté)'))


# --- 6. scripts/controle-publication.py --------------------------------------------------------------------------
def temoins_publication(tmp):
    script = os.path.join(RACINE, 'scripts', 'controle-publication.py')
    depot = os.path.join(tmp, 'depot')
    os.makedirs(depot)
    g = lambda *a, **k: subprocess.run(['git', '-c', 'user.name=temoin', '-c', 'user.email=temoin@users.noreply.github.com', *a],  # noqa: E731
                                       cwd=depot, capture_output=True, encoding='utf-8', **k)
    g('init', '-q', '-b', 'main')

    def ecrire(rel, contenu):
        p = os.path.join(depot, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb' if isinstance(contenu, bytes) else 'w') as f:
            f.write(contenu)

    ecrire('README.md', 'Projet témoin\n')
    g('add', '-A'); g('commit', '-qm', 'base')
    jeton = 'ghp' + '_' + ''.join(secrets.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789') for _ in range(36))
    mot_de_passe = secrets.token_hex(8)
    courriel = 'jean.dupont' + '@' + 'exemple.fr'
    perso = '/Users/' + 'jdupont'
    ecrire('docs/notes.txt', FAUX_PEM + f'password = "{mot_de_passe}"\ncontact {courriel}\nchemin {perso}/Documents\n')
    ecrire('recette/cle.txt', FICHIER_CLE_TAURI)
    ecrire('.env', f'GH_TOKEN={jeton}\n')
    ecrire('livrables/Fontshift_1.6.0_amd64.deb', b'!<arch>\n')
    ecrire('livrables/journaux.zip', b'PK\x03\x04')
    ecrire('recette/compilation.log', 'Bundling\n')
    ecrire('.github/workflows/x.yml', 'env:\n  TAURI_SIGNING_PRIVATE_KEY_PASSWORD: ' + secrets.token_hex(6) + '\n')
    g('add', '-A'); g('commit', '-qm', 'ajout')
    for rel in ('docs/notes.txt', 'recette/cle.txt', '.env', 'livrables/Fontshift_1.6.0_amd64.deb', 'livrables/journaux.zip',
                'recette/compilation.log', '.github/workflows/x.yml'):
        os.remove(os.path.join(depot, rel))
    ecrire('README.md', 'Projet témoin, version propre\n')
    g('add', '-A'); g('commit', '-qm', f'nettoyage (jeton oublié : {jeton})')
    code, sortie = lancer([sys.executable, script, 'HEAD~2', 'HEAD'], cwd=depot)
    attendus = ['clé privée PEM', 'fichier de clé Tauri (base64)', 'jeton GitHub — .env', 'jeton GitHub — message du commit',
                'fichier d\'environnement', 'artefact de compilation ou de recette', 'archive', 'journal',
                'secret de CI en clair (TAURI_SIGNING_PRIVATE_KEY_PASSWORD)', 'mot de passe ou secret affecté',
                'adresse électronique j…@exemple.fr', 'chemin personnel']
    manquants = [a for a in attendus if a not in sortie]
    temoin(code == 1 and not manquants, 'publication : secrets, artefacts, archive, journal et données personnelles retrouvés '
                                        f'dans l\'historique (fichiers supprimés ensuite, message de commit) {manquants or ""}')
    supprimes = sortie.split('supprimé(s) ensuite')[-1]
    temoin(all(p in supprimes for p in ('recette/cle.txt', '.env', 'livrables/journaux.zip', 'docs/notes.txt')),
           'publication : fichiers supprimés ensuite listés comme publiés dans l\'historique')
    fuite = [v for v in VALEURS + [jeton, mot_de_passe, courriel, perso] if v in sortie]
    temoin(not fuite, 'publication : aucune valeur détectée affichée (clés, jeton, mot de passe, adresse, chemin)')
    code, sortie = lancer([sys.executable, script, 'HEAD~1', 'HEAD'], cwd=depot)
    temoin(code == 1 and 'jeton GitHub — message du commit' in sortie and jeton not in sortie, 'publication : message de commit seul contrôlé')
    g('checkout', '-q', '-b', 'propre', 'HEAD~2')
    ecrire('README.md', 'Projet témoin, autre version\n')
    g('add', '-A'); g('commit', '-qm', 'modification propre')
    code, sortie = lancer([sys.executable, script, 'main~2', 'propre'], cwd=depot)
    temoin(code == 0 and '0 bloquant' in sortie, 'publication : plage propre acceptée')
    code, sortie = lancer([sys.executable, script, 'main', 'propre'], cwd=depot)
    temoin(code != 0 and 'pas un ancêtre' in sortie, 'publication : push non rapide refusé')

    # Déduplication des objets : chaque chemin ajouté ou modifié est contrôlé sous son propre nom.
    g('checkout', '-q', '-b', 'dedup', 'main~2')
    ecrire('docs/guide.md', 'Guide témoin\n')
    g('add', '-A'); g('commit', '-qm', 'base dédup')
    contenu_readme = open(os.path.join(depot, 'README.md')).read()
    ecrire('config/serveur.key', contenu_readme)          # objet déjà public, réutilisé sous un nom de clé
    ecrire('.env.production', contenu_readme)
    ecrire('livrables/Fontshift_1.6.0_amd64.deb', 'Guide témoin\n')
    g('add', '-A'); g('commit', '-qm', 'réutilisation')
    os.makedirs(os.path.join(depot, 'cles'), exist_ok=True)
    g('mv', 'docs/guide.md', 'cles/id_ed25519')         # fichier existant renommé sous un nom de clé
    g('commit', '-qm', 'renommage')
    nouveau = secrets.token_hex(16) + '\n'
    ecrire('a-notes.txt', nouveau)                        # même nouvel objet sous deux noms (ordre alphabétique)
    ecrire('z-serveur.p12', nouveau)
    ecrire('docs/a.txt', FAUX_PEM)                        # même contenu secret sous deux noms
    ecrire('docs/b.txt', FAUX_PEM)
    g('add', '-A'); g('commit', '-qm', 'doublons')
    code, sortie = lancer([sys.executable, script, 'HEAD~3', 'HEAD'], cwd=depot)
    attendus = ['fichier de clé — config/serveur.key', "fichier d'environnement — .env.production",
                'artefact de compilation ou de recette — livrables/Fontshift_1.6.0_amd64.deb', 'fichier de clé — cles/id_ed25519',
                'fichier de clé — z-serveur.p12', 'clé privée PEM — docs/a.txt', 'clé privée PEM — docs/b.txt']
    manquants = [a for a in attendus if a not in sortie]
    temoin(code == 1 and not manquants, 'publication : objet déjà public réutilisé sous un nom sensible, renommage, même objet '
                                        f'sous deux noms : chaque chemin contrôlé {manquants or ""}')
    temoin(absent(sortie) and nouveau.strip() not in sortie, 'publication (dédup) : aucune valeur affichée')



# --- 7. Windows (lot 6B.2) : versions, autorité, Selenium épinglé, unicité, preuve de la relance ------------------
def temoins_versions(tmp):
    from preparer import valider_versions
    cas = [
        (['nsis', 'msi'], '1.6.0-1', '1.6.1-1', None, 'montée du troisième champ (1.6.0.1 → 1.6.1.1)'),
        (['nsis', 'msi'], '1.6.0-1', '1.6.0-2', 'trois premiers champs', 'quatrième champ seul (ignoré par Windows Installer)'),
        (['msi'], '1.6.0-recette.1', '1.6.0-recette.2', 'pré-version numérique', 'pré-version non numérique'),
        (['msi'], '1.6.0-1', '1.6.1-70000', 'hors des limites', 'pré-version au-delà de 65535'),
        (['nsis'], '1.6.1-1', '1.6.0-1', 'supérieure', 'B inférieure à A'),
        (['nsis'], '1.6.0', '1.6.0', 'supérieure', 'B égale à A'),
        (['nsis'], '1.6.0-recette.2', '1.6.0-recette.10', None, 'ordre SemVer numérique des pré-versions'),
        (['deb', 'appimage'], '1.6.0-recette.1', '1.6.0-recette.2', None, 'versions Linux inchangées'),
        (['nsis'], '1.6', '1.7.0', 'SemVer', 'version incomplète'),
    ]
    for formats, va, vb, motif, libelle in cas:
        refus = valider_versions(formats, va, vb)
        temoin(refus is None if motif is None else motif in (refus or ''),
               f'versions {formats} {va} → {vb} : {libelle} → ' + ('acceptées' if refus is None else 'refusées'))
    temoin(w.version_msi('1.6.1-1') == '1.6.1.1' and w.version_msi('2.0.0') == '2.0.0' and w.montee_msi('1.6.0-1', '1.6.1-1')
           and not w.montee_msi('1.6.0-1', '1.6.0-9'), 'versions MSI : 1.6.1-1 → 1.6.1.1, quatrième champ ignoré pour la montée')
    refus = []
    for v in ('1.6.0-rc1', '1.6.0-recette.1', '1.6.0-1.2', '1.6.0-1a'):
        try:
            w.version_msi(v)
            refus.append(f'{v} accepté')
        except ValueError as e:
            if 'numérique' not in str(e):
                refus.append(f'{v} : {e}')
    temoin(not refus, f'versions MSI : toute pré-version non numérique refusée comme telle {refus or ""}')
    # Refus avant toute clé : aucun dossier de recette créé, aucun outil appelé.
    bin_ = os.path.join(tmp, 'bin-versions')
    os.makedirs(bin_)
    marque = os.path.join(tmp, 'npx-appele')
    with open(os.path.join(bin_, 'npx'), 'w') as f:
        f.write(f'#!/usr/bin/env bash\ntouch {marque}\n')
    os.chmod(os.path.join(bin_, 'npx'), 0o755)
    rec = os.path.join(tmp, 'rec-versions')
    env = {k: v for k, v in os.environ.items() if not k.startswith(('TAURI_SIGNING_', 'APPLE_'))}
    env.update(PATH=bin_ + os.pathsep + env['PATH'], RECETTE_DIR=rec)
    code, sortie = lancer([sys.executable, os.path.join(ICI, 'preparer.py'), '--cle', '--formats', 'nsis,msi', '--versions', '1.6.0-1,1.6.0-2'], env=env)
    temoin(code != 0 and 'versions refusées' in sortie and not os.path.exists(rec) and not os.path.exists(marque),
           'preparer : versions MSI refusées avant toute génération de clé (aucun dossier, aucun outil appelé)')


def temoins_autorite(tmp):
    from preparer import CONTRAINTES
    openssl = shutil.which('openssl')
    if not openssl:
        temoin(False, 'autorité : openssl absent')
        return
    env = {k: v for k, v in os.environ.items() if not k.startswith(('TAURI_SIGNING_', 'APPLE_'))}
    sujets = []
    for n in (1, 2):
        rec = os.path.join(tmp, f'rec-ca{n}')
        code, sortie = lancer([sys.executable, os.path.join(ICI, 'preparer.py'), '--tls', '--contraintes-nom'], env=dict(env, RECETTE_DIR=rec))
        tls = os.path.join(rec, 'tls')
        ca = json.load(open(os.path.join(tls, 'ca.json'))) if os.path.exists(os.path.join(tls, 'ca.json')) else {}
        sujets.append(ca.get('sujet'))
        _, dates = lancer([openssl, 'x509', '-in', os.path.join(tls, 'ca.pem'), '-noout', '-startdate', '-enddate', '-dateopt', 'iso_8601'])
        jours = re.findall(r'=(\S+ \S+)', dates)
        import datetime
        duree = (datetime.datetime.fromisoformat(jours[1].rstrip('Z')) - datetime.datetime.fromisoformat(jours[0].rstrip('Z'))) if len(jours) == 2 else None
        code_v, _ = lancer([openssl, 'verify', '-CAfile', os.path.join(tls, 'ca.pem'), os.path.join(tls, 'srv.pem')])
        temoin(code == 0 and not os.path.exists(os.path.join(tls, 'ca.key')) and 'PRIVATE KEY' not in open(os.path.join(tls, 'ca.pem')).read()
               and 'critical' in ca.get('controle_openssl', '') and 'DNS:localhost' in ca.get('controle_openssl', '')
               and 'IP:127.0.0.1/255.255.255.255' in ca.get('controle_openssl', '') and duree is not None and duree.days <= 1
               and duree.total_seconds() <= 86400 + 60 and code_v == 0 and len(ca.get('sha1', '')) == 40,
               f'autorité Windows {n} : contraintes de noms critiques, validité {duree.total_seconds() / 3600 if duree else "?"} h, clé supprimée, certificat du serveur valide, empreinte notée')
    temoin(sujets[0] and sujets[1] and sujets[0] != sujets[1] and all(x.startswith(w.SUJET_AUTORITE) for x in sujets),
           f'autorité Windows : nom unique à chaque recette, préfixe reconnu par le retrait ({sujets[0]} ≠ {sujets[1]})')
    rec = os.path.join(tmp, 'rec-ca-linux')
    lancer([sys.executable, os.path.join(ICI, 'preparer.py'), '--tls'], env=dict(env, RECETTE_DIR=rec))
    _, texte = lancer([openssl, 'x509', '-in', os.path.join(rec, 'tls', 'ca.pem'), '-noout', '-subject', '-ext', 'nameConstraints'])
    temoin('Name Constraints' not in texte and 'Fontshift recette CA (test)' in texte and not os.path.exists(os.path.join(rec, 'tls', 'ca.json')),
           'autorité Linux inchangée (sans contraintes, transmise par SSL_CERT_FILE)')
    # Effet des contraintes (OpenSSL ; Windows le vérifie au scénario, contrôle « tls-autorite ») : un certificat
    # signé par l'autorité pour un autre nom est refusé.
    d = os.path.join(tmp, 'contraintes')
    os.makedirs(d)
    lancer([openssl, 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1', '-keyout', f'{d}/ca.key', '-out', f'{d}/ca.pem', '-subj', '/CN=temoin',
            '-addext', 'basicConstraints=critical,CA:TRUE', '-addext', 'keyUsage=critical,keyCertSign,cRLSign', '-addext', CONTRAINTES])
    codes = {}
    for nom in ('localhost', 'exemple.org'):
        lancer([openssl, 'req', '-newkey', 'rsa:2048', '-nodes', '-keyout', f'{d}/{nom}.key', '-out', f'{d}/{nom}.csr', '-subj', f'/CN={nom}'])
        with open(f'{d}/{nom}.ext', 'w') as f:
            f.write(f'subjectAltName=DNS:{nom}\nextendedKeyUsage=serverAuth\n')
        lancer([openssl, 'x509', '-req', '-in', f'{d}/{nom}.csr', '-CA', f'{d}/ca.pem', '-CAkey', f'{d}/ca.key', '-CAcreateserial', '-days', '1',
                '-out', f'{d}/{nom}.pem', '-extfile', f'{d}/{nom}.ext'])
        codes[nom] = lancer([openssl, 'verify', '-CAfile', f'{d}/ca.pem', f'{d}/{nom}.pem'])
    refus = codes['exemple.org'][1].lower()
    temoin(codes['localhost'][0] == 0 and codes['exemple.org'][0] != 0 and ('name constraint' in refus or 'permitted subtree' in refus),
           'contraintes de noms : certificat « localhost » accepté, certificat « exemple.org » de la même autorité refusé')


def temoins_exigences():
    texte = open(os.path.join(ICI, 'exigences-windows.txt'), encoding='utf-8').read()
    lignes = [l for l in texte.replace('\\\n', ' ').splitlines() if l.strip() and not l.lstrip().startswith('#')]
    paquets = [re.fullmatch(r'([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+-]+)\s+--hash=sha256:([0-9a-f]{64})', l.strip()) for l in lignes]
    noms = [m.group(1).lower() for m in paquets if m]
    temoin(paquets and all(paquets) and len(set(noms)) == len(noms) == 17 and 'selenium' in noms
           and next(m.group(2) for m in paquets if m.group(1).lower() == 'selenium') == '4.54.0',
           f'Selenium pour Windows : {len(noms)} paquets, chacun épinglé (==) avec son empreinte SHA-256, Selenium 4.54.0')


def releve(pid, ppid, nom, debut, fin=None, exe=None, cmd=''):
    return {'pid': pid, 'ppid': ppid, 'nom': nom, 'exe': exe, 'cmd': cmd, 'debut': debut, 'fin': fin}


def temoins_unicite():
    loc, pf = r'C:\Users\r\AppData\Local\Fontshift', r'C:\Program Files\Fontshift'
    E = lambda ruche, vue, cle, ver='1.6.1-1', nom='Fontshift': {'ruche': ruche, 'vue': vue, 'cle': cle, 'DisplayName': nom, 'DisplayVersion': ver}  # noqa: E731
    msi_b = {'code': '{B}', 'version': '1.6.1.1'}
    cas = [
        ('NSIS : une entrée utilisateur, aucun produit MSI', [E('HKCU', '64', 'Fontshift')], [], {loc: True, pf: False}, 'nsis', 'HKCU', True),
        ('NSIS : même clé relue deux fois (non comptée deux fois)', [E('HKCU', '64', 'Fontshift')] * 2, [], {loc: True, pf: False}, 'nsis', 'HKCU', True),
        ('NSIS : entrée machine résiduelle', [E('HKCU', '64', 'Fontshift'), E('HKLM', '64', '{A}', '1.6.0.1')], [], {loc: True, pf: False}, 'nsis', 'HKCU', False),
        ('NSIS : doublon dans la vue 32 bits', [E('HKCU', '64', 'Fontshift'), E('HKLM', '32', 'Fontshift')], [], {loc: True, pf: False}, 'nsis', 'HKCU', False),
        ('NSIS : même clé dans la vue 32 bits de la même ruche', [E('HKCU', '64', 'Fontshift'), E('HKCU', '32', 'Fontshift')], [], {loc: True, pf: False}, 'nsis', 'HKCU', False),
        ('MSI : même code produit dans les vues 64 et 32 bits', [E('HKLM', '64', '{B}', '1.6.1.1'), E('HKLM', '32', '{B}', '1.6.1.1')], [msi_b], {loc: False, pf: True}, 'msi', 'HKLM', False),
        ('NSIS : doublon de casse (« FONTSHIFT »)', [E('HKCU', '64', 'Fontshift'), E('HKCU', '64', 'Fontshift-2', nom='FONTSHIFT')], [], {loc: True, pf: False}, 'nsis', 'HKCU', False),
        ('NSIS : installée par machine au lieu de l\'utilisateur', [E('HKLM', '64', 'Fontshift')], [], {loc: False, pf: True}, 'nsis', 'HKCU', False),
        ('NSIS : produit MSI lié présent', [E('HKCU', '64', 'Fontshift')], [msi_b], {loc: True, pf: False}, 'nsis', 'HKCU', False),
        ('NSIS : version déclarée de A', [E('HKCU', '64', 'Fontshift', '1.6.0-1')], [], {loc: True, pf: False}, 'nsis', 'HKCU', False),
        ('MSI : une entrée machine, un produit lié à la version B', [E('HKLM', '64', '{B}', '1.6.1.1')], [msi_b], {loc: False, pf: True}, 'msi', 'HKLM', True),
        ('MSI : A non retirée (deux produits liés)', [E('HKLM', '64', '{B}', '1.6.1.1')], [msi_b, {'code': '{A}', 'version': '1.6.0.1'}], {loc: False, pf: True}, 'msi', 'HKLM', False),
        ('MSI : produit lié à la version de A', [E('HKLM', '64', '{A}', '1.6.0.1')], [{'code': '{A}', 'version': '1.6.0.1'}], {loc: False, pf: True}, 'msi', 'HKLM', False),
        ('MSI : exécutable aussi dans le dossier utilisateur', [E('HKLM', '64', '{B}', '1.6.1.1')], [msi_b], {loc: True, pf: True}, 'msi', 'HKLM', False),
        ('MSI : aucune entrée de désinstallation', [], [msi_b], {loc: False, pf: True}, 'msi', 'HKLM', False),
    ]
    for libelle, entrees, produits, empl, fmt, ruche, attendu in cas:
        ok, detail = w.unicite(entrees, produits, empl, fmt, '1.6.1-1', ruche)
        temoin(ok == attendu, f'unicité : {libelle} → ' + ('acceptée' if ok else f'refusée ({detail[:90]})'))
    evts = [{'id': 1033, 'proprietes': ['Fontshift', '1.6.1.1', '1033', '0', 'Fontshift']},
            {'id': 1034, 'proprietes': ['Fontshift', '1.6.0.1', '1033', '1603', 'Fontshift']}]
    temoin(w.evenement_produit(evts, 1033, '1.6.1.1') and not w.evenement_produit(evts, 1034, '1.6.0.1') and not w.evenement_produit(evts, 1033, '1.6.0.1'),
           'événements Windows Installer : installation de B (statut 0) reconnue, retrait en erreur (1603) refusé')


def temoins_relance():
    exe = r'C:\Users\r\AppData\Local\Fontshift\Fontshift.exe'
    exe_msi = r'C:\Program Files\Fontshift\Fontshift.exe'
    nsis = r'"C:\Users\r\AppData\Local\Temp\x\Fontshift-1.6.1-1-installer.exe" /P /UPDATE /R /ARGS'
    msi = r'"C:\Windows\System32\msiexec.exe" /i "C:\Users\r\AppData\Local\Temp\x\Fontshift-1.6.1-1-installer.msi" /passive /promptrestart AUTOLAUNCHAPP=True LAUNCHAPPARGS=""'
    sys32, wow = r'C:\Windows\System32\msiexec.exe', r'c:\windows\SysWOW64\MsiExec.exe'
    banc = 5
    ancienne_racine = os.environ.get('SystemRoot')
    os.environ['SystemRoot'] = r'C:\Windows'  # témoins indépendants du système qui les exécute

    def base(fmt='nsis', b_parent=30, b_debut=1006, installeur=None, pilote_fin=1001.6, a_fin=1001.0, chemin=None):
        e = exe if fmt == 'nsis' else exe_msi
        h = [releve(10, 21, 'Fontshift.exe', 900, a_fin, e), releve(20, banc, 'tauri-driver.exe', 899, 1001.5),
             releve(21, 20, 'msedgedriver.exe', 899.5, pilote_fin), releve(40, 1, 'explorer.exe', 100)]
        if fmt == 'nsis':
            h.append(installeur or releve(30, 10, 'Fontshift-1.6.1-1-installer.exe', 1000.5, 1008, cmd=nsis))
        else:
            h += [installeur or releve(60, 10, 'msiexec.exe', 1000.6, 1010, sys32, msi), releve(61, 600, 'msiexec.exe', 500, None, sys32, f'{sys32} /V')]
        if b_debut is not None:
            h.append(releve(50, b_parent, 'Fontshift.exe', b_debut, None, chemin or e))
        return h, e

    cas = [
        ('NSIS : relancée par l\'installeur', base(), 'nsis', REUSSI),
        ('NSIS : créée sous le shell pendant l\'installation (RunAsUser)', base(b_parent=40), 'nsis', REUSSI),
        ('NSIS : créée sous le shell après la fin de l\'installeur', base(b_parent=40, installeur=releve(30, 10, 'Fontshift-1.6.1-1-installer.exe', 1000.5, 1005, cmd=nsis)), 'nsis', PARTIEL),
        ('lancée par msedgedriver', base(b_parent=21), 'nsis', ECHOUE),
        ('lancée par le banc', base(b_parent=banc), 'nsis', ECHOUE),
        ('pilote encore actif', base(pilote_fin=None), 'nsis', ECHOUE),
        ('pilote terminé après la relance, avant la preuve', base(pilote_fin=1006.5), 'nsis', REUSSI),
        ('installeur lancé avant le clic', base(installeur=releve(30, 10, 'Fontshift-1.6.1-1-installer.exe', 999, 1008, cmd=nsis)), 'nsis', ECHOUE),
        ('installeur sans relance demandée (/R absent)', base(installeur=releve(30, 10, 'Fontshift-1.6.1-1-installer.exe', 1000.5, 1008, cmd=nsis.replace(' /R', ''))), 'nsis', ECHOUE),
        ('A jamais fermée', base(a_fin=None), 'nsis', ECHOUE),
        ('aucune relance', base(b_debut=None), 'nsis', ECHOUE),
        ('autre exécutable lancé (copie extraite)', base(chemin=r'C:\recette\extraits\Fontshift.exe'), 'nsis', ECHOUE),
        ('MSI : relancée par le service Windows Installer', base('msi', b_parent=61), 'msi', REUSSI),
        ('MSI : relancée par msiexec (client)', base('msi', b_parent=60), 'msi', REUSSI),
        ('MSI : parent shell (origine non prouvée)', base('msi', b_parent=40), 'msi', PARTIEL),
        ('MSI : AUTOLAUNCHAPP absent', base('msi', installeur=releve(60, 10, 'msiexec.exe', 1000.6, 1010, sys32, msi.replace(' AUTOLAUNCHAPP=True', ''))), 'msi', ECHOUE),
    ]
    service = releve(61, 600, 'msiexec.exe', 500, None, sys32, r'C:\Windows\system32\msiexec.exe /V')
    hist, e = base(b_parent=61)
    cas.append(('NSIS : parent msiexec (service Windows Installer)', (hist + [service], e), 'nsis', PARTIEL))
    hist, e = base(b_parent=62)
    cas.append(('NSIS : parent msiexec lancé pour un autre paquet', (hist + [releve(62, 10, 'msiexec.exe', 1000.4, None, sys32, msi)], e), 'nsis', PARTIEL))
    hist, e = base('msi', b_parent=61, installeur=releve(60, 10, 'msiexec.exe', 1000.6, 1005, sys32, msi))
    cas.append(('MSI : service Windows Installer après la fin de l\'installation', (hist, e), 'msi', PARTIEL))
    hist, e = base('msi', b_parent=61, installeur=dict(releve(60, 10, 'msiexec.exe', 1000.6, 1006.1, sys32, msi), dernier=1005.9))
    cas.append(('MSI : service, installation peut-être terminée (non observée à la relance)', (hist, e), 'msi', PARTIEL))
    hist, e = base('msi', b_parent=62)
    autre = releve(62, 600, 'msiexec.exe', 1001, None, sys32, r'"C:\Windows\System32\msiexec.exe" /i "C:\autre\paquet.msi" /qn')
    cas.append(('MSI : msiexec d\'une autre installation', (hist + [autre], e), 'msi', PARTIEL))
    hist, e = base('msi', b_parent=63)
    cas.append(('MSI : processus nommé msiexec.exe hors Windows Installer', (hist + [releve(63, 600, 'msiexec.exe', 1001, None, sys32, None)], e), 'msi', PARTIEL))
    hist, e = base('msi', b_parent=64)
    cas.append(('MSI : serveur d\'actions de Windows Installer pendant l\'installation',
                (hist + [releve(64, 61, 'MsiExec.exe', 1004, None, wow, r'C:\Windows\syswow64\MsiExec.exe -Embedding 1A2B3C E Global\MSI0000')], e), 'msi', REUSSI))
    # Chemin de msiexec.exe : seuls %SystemRoot%\System32 et %SystemRoot%\SysWOW64 prouvent une relance.
    hors = {'MSI : service Windows Installer sans chemin d\'exécutable': None,
            'MSI : service msiexec hors des répertoires système': r'C:\Users\r\AppData\Local\Temp\msiexec.exe',
            'MSI : service dans un faux System32': r'C:\Windows\Temp\System32\msiexec.exe',
            'MSI : service sortant de System32 par « .. »': r'C:\Windows\System32\..\Temp\msiexec.exe',
            'MSI : service d\'un autre lecteur': r'D:\Windows\System32\msiexec.exe',
            'MSI : service à chemin relatif': r'Windows\System32\msiexec.exe',
            'MSI : service à chemin sans lecteur': r'\Windows\System32\msiexec.exe'}
    for libelle, chemin_exe in hors.items():
        hist, e = base('msi', b_parent=65)
        cas.append((libelle, (hist + [releve(65, 600, 'msiexec.exe', 500, None, chemin_exe, f'{sys32} /V')], e), 'msi', PARTIEL))
    for libelle, chemin_exe in (('MSI : msiexec du greffon hors des répertoires système', r'C:\Users\r\AppData\Local\Temp\msiexec.exe'),
                                ('MSI : msiexec du greffon sans chemin d\'exécutable', None)):
        cas.append((libelle, base('msi', b_parent=60, installeur=releve(60, 10, 'msiexec.exe', 1000.6, 1010, chemin_exe, msi)), 'msi', ECHOUE))
    # Mode d'attachement (recette nº 13) : A lancée par le banc ; pilotes arrêtés après la fermeture de A, leur fin
    # observée 0,21 s après la création de B par l'installeur (borne supérieure), bien avant la preuve.
    hist, e = base()
    hist = [dict(x, ppid=banc) if x['pid'] == 10 else dict(x, fin=1006.21) if x['pid'] in (20, 21) else x for x in hist]
    cas.append(('mode d\'attachement : pilotes terminés 0,2 s après la relance, avant la preuve (recette nº 13)', (hist, e), 'nsis', REUSSI))
    hist, e = base()
    cas.append(('tauri-driver encore actif au moment de la preuve', ([dict(x, fin=None) if x['pid'] == 20 else x for x in hist], e), 'nsis', ECHOUE))
    hist, e = base()
    cas.append(('processus lancé par le banc après le clic (autre que B)', (hist + [releve(55, banc, 'msedgewebview2.exe', 1003, None)], e), 'nsis', ECHOUE))
    hist, e = base()
    cas.append(('processus lancé par un pilote après le clic (autre que B)', (hist + [releve(56, 21, 'msedgewebview2.exe', 1001.2, 1001.5)], e), 'nsis', ECHOUE))
    hist, e = base()
    cas.append(('processus lancé par le banc avant le clic', (hist + [releve(57, banc, 'msedgewebview2.exe', 999, None)], e), 'nsis', REUSSI))
    hist, e = base(installeur=releve(30, 10, 'Fontshift-1.6.1-1-installer.exe', 999, 1000.2, cmd=nsis))
    hist.append(releve(31, 10, 'Fontshift-1.6.1-1-installer.exe', 1000.5, 1008, cmd=nsis))
    hist = [dict(x, ppid=31) if x['pid'] == 50 else x for x in hist]
    cas.append(('installeur lancé avant le clic, puis un second après', (hist, e), 'nsis', ECHOUE))
    motifs = {'installeur lancé avant le clic': 'avant le clic', 'installeur lancé avant le clic, puis un second après': 'avant le clic',
              'pilote encore actif': 'pilote WebDriver encore actif au moment de la preuve',
              'lancée par msedgedriver': 'lancé par le banc ou un pilote après le clic (Fontshift.exe pid 50, parent 21)',
              'lancée par le banc': 'lancé par le banc ou un pilote après le clic (Fontshift.exe pid 50, parent 5)',
              'pilote terminé après la relance, avant la preuve': 'pilotes terminés avant la preuve (fin observée au plus tard +0.5 s',
              'mode d\'attachement : pilotes terminés 0,2 s après la relance, avant la preuve (recette nº 13)':
                  'pilotes terminés avant la preuve (fin observée au plus tard +0.2 s par rapport à la relance)',
              'tauri-driver encore actif au moment de la preuve': 'tauri-driver.exe pid 20',
              'processus lancé par le banc après le clic (autre que B)': 'après le clic (msedgewebview2.exe pid 55, parent 5)',
              'processus lancé par un pilote après le clic (autre que B)': 'après le clic (msedgewebview2.exe pid 56, parent 21)',
              'NSIS : relancée par l\'installeur': 'pilotes terminés avant la preuve (fin observée au plus tard -4.4 s',
              'A jamais fermée': 'A toujours',
              'NSIS : parent msiexec (service Windows Installer)': 'msiexec dans un scénario NSIS',
              'NSIS : parent msiexec lancé pour un autre paquet': 'msiexec dans un scénario NSIS',
              'MSI : service Windows Installer après la fin de l\'installation': 'hors de l\'installation en cours',
              'MSI : service, installation peut-être terminée (non observée à la relance)': 'hors de l\'installation en cours',
              'MSI : msiexec d\'une autre installation': 'sans lien avec l\'installation en cours',
              'MSI : processus nommé msiexec.exe hors Windows Installer': 'sans lien avec l\'installation en cours',
              'MSI : relancée par le service Windows Installer': 'pendant l\'installation lancée par le greffon',
              'MSI : relancée par msiexec (client)': 'installeur lancé par le greffon',
              **{x: 'hors des répertoires système' for x in hors},
              'MSI : msiexec du greffon hors des répertoires système': 'aucun installeur du greffon',
              'MSI : msiexec du greffon sans chemin d\'exécutable': 'aucun installeur du greffon'}
    for libelle, (hist, e), fmt, attendu in cas:
        statut, detail = w.preuve_relance(hist, 1000.0, e, fmt, '1.6.1-1', {10}, {banc}, releve_frais=True)
        ok = statut == attendu and motifs.get(libelle, '') in detail
        temoin(ok, f'preuve de relance : {libelle} → {statut}' + ('' if ok else f' (attendu {attendu} ; {detail[:100]})'))
    hist, e = base()
    hist.append(releve(22, banc, 'tauri-driver.exe', 1003, 1004))
    temoin(w.preuve_relance(hist, 1000.0, e, 'nsis', '1.6.1-1', {10}, {banc}, releve_frais=True)[0] == ECHOUE,
           'preuve de relance : pilote lancé après le clic → échoué')
    # Fraîcheur du relevé (recette nº 13) : sans confirmation, aucun succès ; valeur par défaut défavorable.
    frais = []
    for fmt, b_parent in (('nsis', 30), ('nsis', 40), ('msi', 61)):
        hist, e = base(fmt, b_parent=b_parent)
        frais.append((w.preuve_relance(hist, 1000.0, e, fmt, '1.6.1-1', {10}, {banc}, releve_frais=True)[0],
                      w.preuve_relance(hist, 1000.0, e, fmt, '1.6.1-1', {10}, {banc}, releve_frais=False),
                      w.preuve_relance(hist, 1000.0, e, fmt, '1.6.1-1', {10}, {banc})))
    texte = open(os.path.join(ICI, 'parcours_windows.py'), encoding='utf-8').read()
    temoin(len(frais) == 3 and all(ok == REUSSI and non[0] == defaut[0] == ECHOUE and non[1].endswith('non confirmé frais avant la preuve : preuve impossible')
                                   and 'relancée' not in non[1].rsplit(' ; ', 1)[1] for ok, non, defaut in frais)
           and '    frais = False\n    if relance:\n        time.sleep(1)\n        frais = sc.obs.attendre_releve()' in texte
           and 'set(pids_a), sc.pids_banc, frais, evenements, journaux)' in texte and texte.count('attendre_releve()') == 2,
           'preuve de relance : relevé non confirmé frais (ou non transmis) → échoué ; parcours : retour de l\'attente du relevé exploité, '
           'aucune attente ajoutée')
    # Recette nº 15 : client msiexec du greffon non observé à la création de B (dernier relevé antérieur, fin observée
    # postérieure : borne supérieure) ; parent : service Windows Installer. Preuve complémentaire : transaction MSI de ce
    # client (1040 puis 1042, même paquet) encadrant la création de B, et journal détaillé (LaunchApplication exécutée
    # par un serveur d'octet faible celui du parent de B, seul msiexec observé pendant la transaction avec cet octet ;
    # transaction commencée après la création du client). Ni un msiexec quelconque ni une proximité temporelle ne suffisent.
    paquet = w.paquet_msi(msi)
    client = dict(releve(60, 10, 'msiexec.exe', 1000.6, 1006.1, sys32, msi), dernier=1005.9)
    tr = lambda ident, t, pid=60, chemin=paquet: {'id': ident, 't': t, 'proprietes': [chemin, str(pid), '(NULL)']}  # noqa: E731
    evts15 = [tr(1040, 1000700), {'id': 1033, 't': 1006050, 'proprietes': ['Fontshift', '1.6.1.1', '1033', '0']}, tr(1042, 1006100)]
    journal15 = '\r\n'.join(['=== Verbose logging started: 12/2/2026  14:55:32  Build type: SHIP UNICODE 5.00.10011.00 ===',
                             'MSI (s) (3D:44) [14:55:33:328]: Skipping action: LaunchApplication (condition is false)',
                             'MSI (s) (3D:C4) [14:55:33:691]: Doing action: LaunchApplication', 'Property(S): AUTOLAUNCHAPP = True',
                             'Property(S): CLIENTPROCESSID = 60', f'Property(S): OriginalDatabase = {paquet}', ''])

    def relance15(evenements=evts15, journaux=(journal15,), fmt='msi', b_parent=61, frais=True, ajout=(), service_dernier=None):
        hist, e = base(fmt, b_parent=b_parent, installeur=client if fmt == 'msi' else None)
        if service_dernier is not None:  # service observé terminé : fin (borne supérieure) après B, dernier relevé avant
            hist = [dict(x, fin=1006.2, dernier=service_dernier) if x['pid'] == 61 else x for x in hist]
        return w.preuve_relance(hist + list(ajout), 1000.0, e, fmt, '1.6.1-1', {10}, {banc}, frais, evenements, list(journaux))
    statut, detail = relance15()
    temoin(paquet == r'C:\Users\r\AppData\Local\Temp\x\Fontshift-1.6.1-1-installer.msi' and statut == REUSSI
           and detail.endswith("relancée par Windows Installer pendant la transaction de l'installation lancée par le greffon (transaction du client 60 "
                               'de 1000.700 à 1006.100, création de B à 1006.000 ; journal : LaunchApplication exécutée à 14:55:33:691 (heure du journal) '
                               "par un serveur d'octet faible 3D, celui du parent de B (pid 61), seul msiexec observé pendant la transaction avec cet octet)")
           and relance15(evenements=())[0] == PARTIEL,
           'preuve de relance : MSI, client non observé à la relance, transaction du client et journal détaillé → réussi (recette nº 15) ; sans eux → partiel')
    refus = {
        'événements d\'un autre client': relance15(evenements=[tr(1040, 1000700, 99), tr(1042, 1006100, 99)]),
        'événements d\'un autre paquet': relance15(evenements=[tr(1040, 1000700, chemin=r'C:\autre\paquet.msi'), tr(1042, 1006100, chemin=r'C:\autre\paquet.msi')]),
        'transaction terminée avant la création de B': relance15(evenements=[tr(1040, 1000700), tr(1042, 1005990)]),
        'transaction commencée après la création de B': relance15(evenements=[tr(1040, 1006010), tr(1042, 1006100)]),
        'fin de transaction absente': relance15(evenements=[tr(1040, 1000700)]),
        'autre transaction commencée pendant celle du client': relance15(evenements=evts15 + [tr(1040, 1003000, 99, r'C:\autre\paquet.msi')]),
        'autre transaction terminée pendant celle du client': relance15(evenements=evts15 + [tr(1042, 1004000, 99, r'C:\autre\paquet.msi')]),
        'journal absent': relance15(journaux=()),
        'journal sans LaunchApplication exécutée': relance15(journaux=[journal15.replace('Doing action: LaunchApplication', 'Action ended: LaunchApplication')]),
        'journal d\'un autre client': relance15(journaux=[journal15.replace('CLIENTPROCESSID = 60', 'CLIENTPROCESSID = 99')]),
        'journal sans AUTOLAUNCHAPP': relance15(journaux=[journal15.replace('Property(S): AUTOLAUNCHAPP = True', 'Property(S): AUTOLAUNCHAPP = False')]),
        'journal d\'un autre paquet': relance15(journaux=[journal15.replace(f'OriginalDatabase = {paquet}', r'OriginalDatabase = C:\autre\paquet.msi')]),
        'LaunchApplication exécutée par un autre serveur': relance15(journaux=[journal15.replace('(3D:C4)', '(3E:C4)')]),
        'service non observé à la création de B': relance15(service_dernier=1005.95),
        'parent shell': relance15(b_parent=40),
        # A2 : début de transaction de ce PID antérieur à la création du client (PID réutilisé).
        'début de transaction antérieur à la création du client': relance15(evenements=[tr(1040, 1000599), tr(1042, 1006100)]),
        # A1 : le journal ne donne que l'octet faible du PID serveur (61 = 0x3D, 317 = 0x13D) : ambiguïté refusée.
        'octet du service partagé par un serveur d\'actions observé pendant la transaction':
            relance15(ajout=[releve(317, 61, 'msiexec.exe', 1001.0, 1002.0, sys32, f'{sys32} -Embedding 4F')]),
        'octet du service partagé par un msiexec encore actif': relance15(ajout=[releve(317, 61, 'msiexec.exe', 999.0, None, sys32, f'{sys32} -Embedding 4F')]),
        'B lancée par un serveur d\'actions de même octet que le service (journal identique)':
            relance15(b_parent=317, ajout=[releve(317, 61, 'msiexec.exe', 1001.0, None, sys32, f'{sys32} -Embedding 4F')]),
    }
    temoin(all(st == PARTIEL and 'origine non prouvée' in d for st, d in refus.values())
           and all('transaction non prouvée' in d for k, (st, d) in refus.items() if k not in ('service non observé à la création de B', 'parent shell'))
           and 'antérieur à la création du client msiexec du greffon (1000.600) : autre processus' in refus['début de transaction antérieur à la création du client'][1]
           and all('journal ambigu : octet faible 3D du parent de B' in d for k, (st, d) in refus.items() if k.startswith(('octet', 'B lancée'))),
           'preuve de relance : transaction MSI refusée (autre client ou paquet, hors de la transaction, transaction intercalée, journal absent, '
           'sans LaunchApplication, autre client, sans AUTOLAUNCHAPP, autre paquet, autre serveur, service non certain, parent shell, '
           'début antérieur à la création du client, octet du serveur partagé par un autre msiexec observé) → partiel')
    admis = (relance15(evenements=[tr(1040, 1000600), tr(1042, 1006100)]),
             relance15(ajout=[releve(317, 61, 'msiexec.exe', 990.0, 1000.65, sys32, f'{sys32} -Embedding 4F'),
                              releve(573, 61, 'msiexec.exe', 1006.2, None, sys32, f'{sys32} -Embedding 4F'), releve(829, 1, 'explorer.exe', 100)]))
    temoin(all(st == REUSSI and 'seul msiexec observé pendant la transaction' in d for st, d in admis),
           'preuve de relance : transaction MSI commencée à la création même du client ; même octet hors de la transaction ou hors msiexec → réussi')
    autres = (relance15(fmt='nsis', b_parent=61, ajout=[releve(61, 600, 'msiexec.exe', 500, None, sys32, f'{sys32} /V')]), relance15(frais=False))
    temoin(autres[0][0] == PARTIEL and 'msiexec dans un scénario NSIS' in autres[0][1] and 'transaction' not in autres[0][1] and autres[1][0] == ECHOUE
           and autres[1][1].endswith('non confirmé frais avant la preuve : preuve impossible'),
           'preuve de relance : transaction MSI jamais examinée en NSIS ; relevé non frais → échoué malgré la transaction')
    temoin(w.paquet_msi('msiexec.exe /I C:\\x\\p.msi /qn') == 'C:\\x\\p.msi' and w.paquet_msi('msiexec.exe /x {A}') is None and w.paquet_msi(None) is None,
           'paquet MSI : chemin entre guillemets ou non, /i insensible à la casse ; aucun paquet sans /i')
    # Journaux détaillés lus sur place : UTF-16 (BOM) ou UTF-8 strict ; illisible, antérieur ou autre fichier ignorés.
    with tempfile.TemporaryDirectory() as d:
        anciens_env = {k: os.environ.get(k) for k in ('TEMP', 'TMP', 'LOCALAPPDATA', 'WINDIR')}
        try:
            os.environ.update(TEMP=d, TMP=d, LOCALAPPDATA=os.path.join(d, 'absent'), WINDIR=os.path.join(d, 'absent'))
            for n, octets in (('MSIa1.LOG', 'Property(S): AUTOLAUNCHAPP = True é'.encode('utf-16')), ('MSIb2.LOG', 'journal UTF-8 é'.encode('utf-8')),
                              ('MSIc3.LOG', b'\xe9 illisible'), ('MSId4.LOG', b'ancien'), ('autre.LOG', b'autre')):
                with open(os.path.join(d, n), 'wb') as f:
                    f.write(octets)
            os.utime(os.path.join(d, 'MSId4.LOG'), (100, 100))
            lus = sorted(w.textes_journaux_msi(1000))
        except Exception as e:  # noqa: BLE001
            lus = [f'{type(e).__name__} : {e}']
        finally:
            for k, v in anciens_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    temoin(lus == ['Property(S): AUTOLAUNCHAPP = True é', 'journal UTF-8 é'],
           'journaux Windows Installer lus sur place : UTF-16 et UTF-8 décodés, illisible, antérieur et autre fichier ignorés')
    import scenario_windows as sw
    from types import SimpleNamespace
    sc = object.__new__(sw.ScenarioWindows)
    sc.obs = SimpleNamespace(instantane=lambda: [{'pid': 1, 'ppid': 0, 'nom': 'msiexec.exe', 'exe': 'x', 'cmd': 'c', 'debut': 10.0,
                                                  'vu': 10.0, 'dernier': 11.0, 'fin': 12.0}])
    temoin(sc.historique_utile(11) == [{'pid': 1, 'ppid': 0, 'nom': 'msiexec.exe', 'exe': 'x', 'cmd': 'c', 'debut': 10.0, 'dernier': 11.0, 'fin': 12.0}],
           'preuve « processus » : dernier relevé où chaque processus figurait consigné (vivant certain jusque-là)')
    texte = open(os.path.join(ICI, 'parcours_windows.py'), encoding='utf-8').read()
    temoin("    if relance and sc.fmt == 'msi':\n        try:\n            evenements, journaux = w.journal_msi(t_clic - 5), w.textes_journaux_msi(t_clic - 5)\n"
           "        except Exception as e:  # noqa: BLE001\n            lecture = f' ; événements ou journaux de Windows Installer illisibles ({texte_erreur(e)})'" in texte
           and 'detail += lecture' in texte,
           'parcours : événements et journaux de Windows Installer transmis à la preuve en MSI seulement ; lecture impossible consignée, sans preuve')
    # %SystemRoot% sur un autre lecteur : seul le msiexec de ce Windows-là est reconnu.
    os.environ['SystemRoot'] = r'D:\Windows'
    m = lambda chemin: {'nom': 'msiexec.exe', 'exe': chemin}  # noqa: E731
    temoin(w.msiexec_systeme(m(r'D:\Windows\System32\msiexec.exe')) and w.msiexec_systeme(m(r'd:\windows\syswow64\msiexec.exe'))
           and not w.msiexec_systeme(m(sys32)) and not w.msiexec_systeme({'nom': 'autre.exe', 'exe': r'D:\Windows\System32\autre.exe'}),
           'msiexec du système : répertoires de %SystemRoot% seulement (D:\\Windows : C:\\Windows\\System32 refusé)')
    if ancienne_racine is None:
        del os.environ['SystemRoot']
    else:
        os.environ['SystemRoot'] = ancienne_racine
    # Observateur : fin = premier relevé où le processus manque ; un relevé en erreur ne termine rien.
    import threading
    from types import SimpleNamespace
    o = w.Observateur.__new__(w.Observateur)
    o.hist, o.releves, o.erreurs, o.verrou = {}, 0, 0, threading.Lock()
    a = {'pid': 10, 'ppid': 21, 'nom': 'Fontshift.exe', 'exe': exe, 'cmd': '', 'debut': 900000}
    lignes = [{'ok': True, 't': 1000000, 'p': [a]}, {'ok': False, 't': 1000200}, {'ok': True, 't': 1000400, 'p': a}, {'ok': True, 't': 1000600, 'p': []}]
    o.proc = SimpleNamespace(stdout=[json.dumps(x).encode() + b'\n' for x in lignes])
    o._lire()
    h = o.instantane()
    temoin(len(h) == 1 and h[0]['fin'] == 1000.6 and h[0]['dernier'] == 1000.4 and o.erreurs == 1 and h[0]['debut'] == 900.0,
           'observateur : fin datée au premier relevé sans le processus, relevé en erreur ignoré, objet seul accepté')


def temoins_tls_pilote():
    """Refus TLS attribuable à la validation du certificat ; pilote relu après l'installation de A ; session."""
    ref = lambda r, e, c, x=None: {'resultat': r, 'erreurs': e, 'chaine': c, 'exception': x}  # noqa: E731
    sans = [
        ('erreur de chaîne, racine non approuvée', ref('refuse', 'RemoteCertificateChainErrors', ['UntrustedRoot'], 'AuthenticationException : x'), REUSSI),
        ('erreur de chaîne, émetteur introuvable', ref('refuse', 'RemoteCertificateChainErrors', ['PartialChain']), REUSSI),
        ('connexion refusée (aucune poignée de main)', ref('connexion', None, [], 'SocketException : connexion refusée'), ECHOUE),
        ('délai dépassé pendant la poignée de main', ref('refuse', None, [], 'IOException : délai'), ECHOUE),
        ('nom incorrect seul', ref('refuse', 'RemoteCertificateNameMismatch', []), ECHOUE),
        ('nom incorrect et chaîne non approuvée', ref('refuse', 'RemoteCertificateNameMismatch, RemoteCertificateChainErrors', ['UntrustedRoot']), ECHOUE),
        ('certificat expiré', ref('refuse', 'RemoteCertificateChainErrors', ['NotTimeValid']), ECHOUE),
        ('racine non approuvée et certificat expiré', ref('refuse', 'RemoteCertificateChainErrors', ['UntrustedRoot', 'NotTimeValid']), ECHOUE),
        ('erreur de chaîne sans état relevé', ref('refuse', 'RemoteCertificateChainErrors', []), ECHOUE),
        ('accepté sans l\'autorité', ref('accepte', 'None', []), ECHOUE),
        ('refus sans erreur de validation (rappel « None »)', ref('refuse', 'None', [], 'IOException : coupure'), ECHOUE),
    ]
    for libelle, diag, attendu in sans:
        statut, detail = w.classer_tls(diag, autorite=False)
        temoin(statut == attendu, f'TLS sans autorité : {libelle} → {statut}' + ('' if statut == attendu else f' ({detail})'))
    avec = [('acceptée sans erreur', ref('accepte', 'None', []), REUSSI),
            ('refusée (erreur de chaîne)', ref('refuse', 'RemoteCertificateChainErrors', ['UntrustedRoot']), ECHOUE),
            ('connexion impossible', ref('connexion', None, [], 'SocketException : x'), ECHOUE)]
    for libelle, diag, attendu in avec:
        statut, _ = w.classer_tls(diag, autorite=True)
        temoin(statut == attendu, f'TLS avec l\'autorité : {libelle} → {statut}')

    for libelle, args, attendu in (('session établie, moteur conforme', (True, '131.0.1.2', '131.0.1.2'), REUSSI),
                                   ('moteur de la session différent du pilote', (True, '131.0.1.2', '132.0.0.1'), ECHOUE),
                                   ('version du moteur non communiquée', (True, '131.0.1.2', None), PARTIEL),
                                   ('session non établie', (False, '131.0.1.2', None), ECHOUE)):
        temoin(w.statut_session(*args)[0] == attendu, f'session : {libelle} → {attendu}')

    import scenario_windows as sw
    from types import SimpleNamespace
    origine = (w.version_webview2, w.pilote_edge)
    appels = []
    try:
        for libelle, avant, apres, rendu, attendu, rechoisi in (
                ('moteur inchangé', '131.0.1.2', '131.0.1.2', None, True, False),
                ('moteur mis à jour par l\'installeur', '131.0.1.2', '132.0.0.1', '132.0.0.1', True, True),
                ('moteur mis à jour, pilote obtenu d\'une autre version', '131.0.1.2', '132.0.0.1', '131.0.1.2', False, True),
                ('moteur introuvable après l\'installation', '131.0.1.2', None, None, False, False)):
            appels.clear()
            w.version_webview2 = lambda apres=apres: (apres, [{'version': apres}])
            w.pilote_edge = lambda v, d, rendu=rendu: appels.append(v) or {'chemin': 'msedgedriver.exe', 'source': 'test', 'version': rendu}
            sc = SimpleNamespace(pilote={'chemin': 'msedgedriver.exe', 'source': 'image', 'version': avant})
            ok, detail, _ = sw.pilote_apres_installation(sc, avant, 'outils')
            temoin(ok == attendu and bool(appels) == rechoisi and (not rechoisi or appels == [apres]),
                   f'pilote relu après l\'installation de A : {libelle} → ' + ('compatible' if ok else 'refusé') + (', choisi de nouveau' if appels else ''))
    finally:
        w.version_webview2, w.pilote_edge = origine
    # Enchaînement réel : lecture après l'installation, avant le parcours ; session et TLS par les fonctions éprouvées.
    texte = open(os.path.join(ICI, 'scenario_windows.py'), encoding='utf-8').read()
    corps = texte[texte.index('def main():'):]
    i_inst, i_relu, i_ctrl, i_parc = (corps.find(m) for m in ('sc.installer_a()', 'pilote_apres_installation(sc, moteur, outils)',
                                                               "r.verifier('pilote-compatible', ok,", 'parcours(r, rec, sc)'))
    temoin(-1 < i_inst < i_relu < i_ctrl < i_parc, 'scénario : moteur relu après l\'installation de A, compatibilité contrôlée avant le parcours')
    temoin("w.classer_tls(avant, autorite=False)" in corps and "w.classer_tls(apres, autorite=True)" in corps
           and "r.ajouter('tls-sans-autorite', statut" in corps and 'https_sans_contournement' not in texte,
           'scénario : contrôles TLS classés par la validation du certificat (aucun refus quelconque accepté)')
    parcours_w = open(os.path.join(ICI, 'parcours_windows.py'), encoding='utf-8').read()
    temoin("w.statut_session(p.pret(90), sc.pilote['version'], (p.d.capabilities or {}).get('browserVersion'))" in parcours_w
           and "r.ajouter('lancement-A', statut" in parcours_w, 'parcours : moteur de la session comparé au pilote au lancement de A')


# --- 9. updater-manifest.mjs, identifiant de la clé de test, publication (correctif de la recette nº 2) -----------
def temoins_manifeste_lancement(tmp):
    """Le script reconnaît son lancement direct quel que soit le chemin, et n'exécute rien quand il est importé.
    (Sous Windows, l'ancienne comparaison « file://<argv[1]> » échouait toujours : aucune sortie, code 0.)"""
    node = shutil.which('node')
    if not node:
        temoin(False, 'manifeste : node absent')
        return
    script = os.path.join(RACINE, 'scripts', 'updater-manifest.mjs')
    texte = open(script, encoding='utf-8').read()
    temoin('`file://${' not in texte and 'pathToFileURL(' in texte and 'realpathSync(process.argv[1])' in texte,
           'manifeste : lancement direct détecté par pathToFileURL (aucune adresse fabriquée à la main)')
    # Arborescence minimale lue par le script au chargement, sous un chemin à espaces et caractères non ASCII.
    copie = os.path.join(tmp, 'dépôt avec espace é')
    for rel in ('scripts/updater-manifest.mjs', 'src-tauri/tauri.conf.json', 'src-tauri/Cargo.toml', 'package.json'):
        os.makedirs(os.path.dirname(os.path.join(copie, rel)), exist_ok=True)
        shutil.copy(os.path.join(RACINE, rel), os.path.join(copie, rel))
    lien = os.path.join(tmp, 'lien vers le dépôt')
    os.symlink(copie, lien)
    attendu = None
    for libelle, args, cwd in (('chemin relatif (comme preparer.py et publier.py)', ['scripts/updater-manifest.mjs'], copie),
                               ('chemin absolu à espaces et caractères non ASCII', [os.path.join(copie, 'scripts', 'updater-manifest.mjs')], tmp),
                               ('lien symbolique', [os.path.join(lien, 'scripts', 'updater-manifest.mjs')], tmp)):
        code, sortie = lancer([node, *args, 'keyid'], cwd=cwd)
        ok = code == 0 and re.fullmatch(r'[0-9A-F]{16}\n?', sortie or '')
        attendu = attendu or (sortie.strip() if ok else None)
        temoin(ok and sortie.strip() == attendu, f'manifeste : lancement direct par un {libelle} → identifiant produit ({sortie.strip()[:16] or "aucune sortie"})')
    code, sortie = lancer([node, os.path.join(copie, 'scripts', 'updater-manifest.mjs'), 'inconnue'])
    temoin(code == 2 and 'usage' in sortie, 'manifeste : commande inconnue → usage et code 2 (main bien exécuté)')
    # Import : rien n'est exécuté (ni usage, ni sortie du processus), les fonctions exportées sont disponibles.
    url = 'file://' + urllib.parse.quote(os.path.join(copie, 'scripts', 'updater-manifest.mjs'))
    code, sortie = lancer([node, '--input-type=module', '-e', f"const m = await import({json.dumps(url)}); console.log('importé', typeof m.validate)"])
    temoin(code == 0 and sortie.strip() == 'importé function', f'manifeste : import par un code sans script principal → rien exécuté ({sortie.strip()[:60]})')
    importeur = os.path.join(tmp, 'importeur.mjs')
    with open(importeur, 'w', encoding='utf-8') as f:
        f.write(f"const m = await import({json.dumps(url)});\nconsole.log('importé', typeof m.parsePubkey);\n")
    code, sortie = lancer([node, importeur, 'keyid'])
    temoin(code == 0 and sortie.strip() == 'importé function', 'manifeste : import par un autre script (même arguments) → rien exécuté')


def temoins_identifiant_cle(tmp):
    from preparer import identifiant_cle
    for libelle, sortie, attendu in (('identifiant seul', 'A1B2C3D4E5F60718\n', 'A1B2C3D4E5F60718'),
                                     ('sortie vide', '', 'sortie vide'), ('lignes vides seulement', '\n \n', 'sortie vide'),
                                     ('minuscules', 'a1b2c3d4e5f60718\n', 'inattendue'), ('dix-sept chiffres', 'A1B2C3D4E5F607189\n', 'inattendue'),
                                     ('deux lignes', 'avertissement\nA1B2C3D4E5F60718\n', 'inattendue'),
                                     ('message d\'erreur', 'Error: module introuvable ' + LIGNE_CLE + '\n', 'inattendue')):
        try:
            obtenu = identifiant_cle(sortie)
        except ValueError as e:
            obtenu = str(e)
        temoin(attendu in obtenu and absent(obtenu), f'identifiant de clé : {libelle} → ' + (obtenu if len(obtenu) == 16 else 'refus (« ' + obtenu[:40] + '… »)'))

    # preparer.py --cle avec npx et node simulés : la clé de test est supprimée si la préparation échoue.
    def preparer(nom, script_node, script_npx=None):
        bin_ = os.path.join(tmp, f'bin-cle-{nom}')
        os.makedirs(bin_)
        npx = script_npx or ('cle="${@: -1}"; printf "%s" "$CLE_FACTICE" > "$cle"; printf "%s" "$PUB_FACTICE" > "$cle.pub"; echo "clé écrite"\n')
        for outil_, corps in (('npx', npx), ('node', script_node)):
            with open(os.path.join(bin_, outil_), 'w') as f:
                f.write('#!/usr/bin/env bash\n' + corps)
            os.chmod(os.path.join(bin_, outil_), 0o755)
        rec = os.path.join(tmp, f'rec-cle-{nom}')
        env = {k: v for k, v in os.environ.items() if not k.startswith(('TAURI_SIGNING_', 'APPLE_'))}
        env.update(PATH=bin_ + os.pathsep + env['PATH'], RECETTE_DIR=rec, CLE_FACTICE=FICHIER_CLE_TAURI, PUB_FACTICE='cle-publique-factice')
        code, sortie = lancer([sys.executable, os.path.join(ICI, 'preparer.py'), '--cle', '--formats', 'nsis,msi', '--versions', '1.6.0-1,1.6.1-1'], env=env)
        return code, sortie, rec

    for nom, node, motif in (('vide', 'exit 0\n', 'identifiant de la clé de test illisible : sortie vide'),
                             ('invalide', 'echo "Error: something"\n', 'identifiant de la clé de test illisible : sortie inattendue'),
                             ('production', 'echo A8FB709CA44EBE03\n', 'identifiant de la clé de production')):
        code, sortie, rec = preparer(nom, node)
        temoin(code != 0 and motif in sortie and 'clé de test supprimée' in sortie and not os.path.exists(os.path.join(rec, 'cle'))
               and not os.path.exists(os.path.join(rec, 'etat.json')) and absent(sortie),
               f'preparer : identifiant {nom} → refus explicite, clé de test supprimée, aucune configuration, rien affiché')
    code, sortie, rec = preparer('npx', 'echo A1B2C3D4E5F60718\n', 'cle="${@: -1}"; printf "%s" "$CLE_FACTICE" > "$cle"; echo "échec" >&2; exit 1\n')
    temoin(code != 0 and not os.path.exists(os.path.join(rec, 'cle')) and absent(sortie), 'preparer : génération de clé en échec après écriture partielle → clé supprimée, rien affiché')
    code, sortie, rec = preparer('valide', 'echo A1B2C3D4E5F60718\n')
    etat = json.load(open(os.path.join(rec, 'etat.json'))) if os.path.exists(os.path.join(rec, 'etat.json')) else {}
    temoin(code == 0 and etat.get('cle_test') == 'A1B2C3D4E5F60718' and os.path.exists(os.path.join(rec, 'cle', 'fontshift-recette.key')) and absent(sortie),
           'preparer : identifiant valide → configurations écrites, clé conservée pour compiler.sh (qui la supprime)')


def temoins_publier_muet(tmp):
    """publier.py : un générateur ou un validateur qui ne s'exécute pas (code 0, rien produit) est refusé."""
    for nom, script, attendu in (
            ('générateur muet', 'exit 0\n', 'manifeste non écrit'),
            ('validateur muet', 'if [ "$2" = generate ]; then for a; do [ "$p" = --publish ] && mkdir -p "$a" && echo "{}" > "$a/latest.json"; p=$a; done; fi\nexit 0\n',
             'manifeste non validé'),
            ('générateur et validateur exécutés', 'if [ "$2" = generate ]; then for a; do [ "$p" = --publish ] && mkdir -p "$a" && echo "{}" > "$a/latest.json"; p=$a; done; '
             'else echo "latest.json : valide (recette, 1 cibles)"; fi\nexit 0\n', None)):
        rec = os.path.join(tmp, f'rec-publier-{nom.replace(" ", "-")}')
        os.makedirs(os.path.join(rec, 'builds', 'B'))
        for f in ('F.deb', 'F.deb.sig'):
            with open(os.path.join(rec, 'builds', 'B', f), 'w') as h:
                h.write('x')
        bin_ = os.path.join(tmp, f'bin-publier-{nom.replace(" ", "-")}')
        os.makedirs(bin_)
        with open(os.path.join(bin_, 'node'), 'w') as f:
            f.write('#!/usr/bin/env bash\n' + script)
        os.chmod(os.path.join(bin_, 'node'), 0o755)
        env = dict(os.environ, PATH=bin_ + os.pathsep + os.environ['PATH'], RECETTE_DIR=rec)
        code, sortie = lancer([sys.executable, os.path.join(ICI, 'publier.py'), '--cibles', 'linux-x86_64-deb'], env=env)
        temoin((code != 0 and attendu in sortie) if attendu else code == 0, f'publier : {nom} → ' + (f'refus (« {attendu} »)' if attendu else 'accepté'))


def temoins_extraction_plan():
    import yaml
    w_ = yaml.safe_load(open(os.path.join(RACINE, '.github', 'workflows', 'recette.yml'), encoding='utf-8'))
    co = next(e for e in w_['jobs']['plan']['steps'] if 'actions/checkout' in str(e.get('uses', '')))
    motifs = set(str(co['with'].get('sparse-checkout', '')).split())
    requis = {'e2e/recette', 'scripts/updater-manifest.mjs', 'src-tauri/tauri.conf.json', 'src-tauri/Cargo.toml', 'package.json'}
    temoin(requis <= motifs, f'workflow : le plan extrait le script du manifeste et les fichiers qu\'il lit (témoins exécutables) {sorted(requis - motifs) or ""}')


# --- 10. encodage sous Windows (correctif de la recette nº 3) ------------------------------------------------------
CP1252 = {'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'cp1252'}   # sorties d'un Python Windows sans mode UTF-8
UTF8 = {'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'utf-8'}      # variables posées par les jobs Windows


def temoins_encodage(tmp):
    def python(code, env_sup, entree=None):
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8', 'PYTHONIOENCODING', 'PYTHONLEGACYWINDOWSSTDIO')}
        env.update(env_sup)
        r = subprocess.run([sys.executable, '-c', f'import sys; sys.path.insert(0, {ICI!r})\n' + code], capture_output=True, env=env, input=entree)
        return r.returncode, r.stdout, r.stderr.decode('utf-8', 'backslashreplace')

    # Reproduction de l'incident : premier témoin du mode --garde-windows.
    ligne = "import temoins; temoins.temoin(True, 'garde (Windows) : dossier propre (espaces, Unicode) → validé, noms conservés')"
    code_k, _, err_k = python(ligne, CP1252)
    code_u, sortie_u, _ = python(ligne, UTF8)
    temoin(code_k != 0 and "'\\u2192' in position 59" in err_k and code_u == 0 and '→ validé'.encode() in sortie_u,
           'encodage : incident reproduit (cp1252 : UnicodeEncodeError position 59) ; avec PYTHONUTF8 et PYTHONIOENCODING : affiché')
    # Contrôles du scénario Windows portant « ≠ » et « − » : même défaut évité.
    rapport = os.path.join(tmp, 'encodage', 'r.json')
    controle = (f"from commun import Rapport; r = Rapport('windows-msi', {rapport!r}); "
                "r.ajouter('lancement-A', 'échoué', 'session', 'moteur 132 ≠ pilote 131 ; produit A −1 (retiré)')")
    code_k, _, _ = python(controle, CP1252)
    code_u, sortie_u, _ = python(controle, UTF8)
    contenu = open(rapport, encoding='utf-8').read() if os.path.exists(rapport) else ''
    temoin(code_k != 0 and code_u == 0 and '≠ pilote 131' in contenu and '−1' in contenu and '≠'.encode() in sortie_u,
           'encodage : contrôle à « ≠ » et « − » refusé en cp1252, affiché et écrit en UTF-8 avec les variables des jobs')
    # Garde au démarrage : sans mode UTF-8, arrêt immédiat et cause lisible (message en cp1252 possible).
    for libelle, env_sup, attendu in (('cp1252', CP1252, False), ('variables des jobs Windows', UTF8, True),
                                      ('mode UTF-8 seul, sorties en cp1252', {'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'cp1252'}, False),
                                      ('sorties UTF-8 sans mode UTF-8', {'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'utf-8'}, False)):
        code, _, err = python("import commun; commun.exiger_utf8('nt'); print('suite')", env_sup)
        temoin((code == 0) == attendu and (attendu or 'PYTHONUTF8=1 et PYTHONIOENCODING=utf-8 requis' in err),
               f'encodage : garde au démarrage, {libelle} → ' + ('accepté' if code == 0 else 'arrêt avec la cause'))
    code, _, _ = python("import commun; commun.exiger_utf8('posix'); print('suite')", CP1252)
    temoin(code == 0, 'encodage : garde sans effet hors de Windows (jobs Linux inchangés)')
    # Masquage en filtre : journal non UTF-8 (page de code Windows) conservé à l'octet près, clé masquée.
    journal = 'Copyright \xa9 Microsoft\r\nlink: d\xe9p\xf4t \x81\x8d\r\n'.encode('latin-1') + ('clé ' + FICHIER_CLE_TAURI + '\n').encode() + '→ fin\n'.encode()
    for libelle, env_sup in (('variables des jobs Windows (entrée stricte)', UTF8), ('cp1252', CP1252)):
        code, sortie, err = python("import masquer; masquer.main()", env_sup, journal)
        attendu = journal.replace(FICHIER_CLE_TAURI.encode(), '‹masqué›'.encode())
        temoin(code == 0 and sortie == attendu and absent(sortie.decode('utf-8', 'backslashreplace')),
               f'encodage : masquage d\'un journal non UTF-8, {libelle} → octets conservés, clé masquée')
    # Sorties PowerShell (outil simulé) : BOM retiré, Unicode intact ; octets invalides refusés explicitement.
    bin_ = os.path.join(tmp, 'bin-powershell')
    os.makedirs(bin_)
    ps = os.path.join(bin_, 'powershell')
    ancien_path = os.environ['PATH']
    os.environ['PATH'] = bin_ + os.pathsep + ancien_path
    try:
        with open(ps, 'w') as f:
            f.write('#!/usr/bin/env bash\nprintf \'\\xef\\xbb\\xbf{"chemin":"C:\\\\\\\\Recette\\\\\\\\d\\xc3\\xa9p\\xc3\\xb4t \\xe2\\x86\\x92"}\'\n')
        os.chmod(ps, 0o755)
        try:
            obtenu = w.powershell_json('Get-Item x')
        except Exception as e:  # noqa: BLE001
            obtenu = f'{type(e).__name__} : {e}'
        temoin(obtenu == {'chemin': 'C:\\Recette\\dépôt →'}, f'encodage : sortie PowerShell avec BOM → JSON lu, Unicode intact ({str(obtenu)[:80]})')
        with open(ps, 'w') as f:
            f.write('#!/usr/bin/env bash\nprintf \'{"chemin":"d\\xe9p\\xf4t"}\'\n')
        try:
            refus = f"accepté : {w.powershell_json('Get-Item x')}"
        except Exception as e:  # noqa: BLE001
            refus = str(e)
        temoin('sortie non UTF-8' in refus and '\ufffd' not in refus, f'encodage : sortie PowerShell non UTF-8 → refus explicite ({refus[:70]})')
    finally:
        os.environ['PATH'] = ancien_path
    import threading
    from types import SimpleNamespace
    o = w.Observateur.__new__(w.Observateur)
    o.hist, o.releves, o.erreurs, o.illisibles, o.verrou = {}, 0, 0, 0, threading.Lock()
    p = {'pid': 7, 'ppid': 1, 'nom': 'Fontshift.exe', 'exe': 'C:\\Recette\\dépôt\\Fontshift.exe', 'cmd': '', 'debut': 900000}
    o.proc = SimpleNamespace(stdout=['\ufeff'.encode() + json.dumps({'ok': True, 't': 1000000, 'p': [p]}, ensure_ascii=False).encode() + b'\n',
                                     b'{"ok": true, "t": 1000200, "p": [{"pid": 8, "ppid": 1, "nom": "d\xe9p\xf4t.exe", "exe": "C:\\\\d\xe9p\xf4t.exe", '
                                     b'"cmd": "", "debut": 900500}]}\n',
                                     json.dumps({'ok': True, 't': 1000400, 'p': [p]}).encode() + b'\n'])
    try:
        o._lire()
    except Exception as e:  # noqa: BLE001
        o.illisibles = f'{type(e).__name__} : {e}'
    h = o.instantane()
    temoin(o.illisibles == 1 and o.releves == 2 and len(h) == 1 and h[0]['exe'].endswith('dépôt\\Fontshift.exe') and h[0]['fin'] is None,
           'encodage : observateur, BOM retiré, ligne non UTF-8 comptée illisible (jamais un processus terminé à tort ni un nom altéré)')
    temoins_releves(p)
    # Statique : variables sur les deux jobs Windows, sorties PowerShell sans BOM, aucun remplacement silencieux.
    import yaml
    jobs = yaml.safe_load(open(os.path.join(RACINE, '.github', 'workflows', 'recette.yml'), encoding='utf-8'))['jobs']
    jobs_w = [j for j, x in jobs.items() if 'windows' in str(x.get('runs-on', ''))]
    temoin(len(jobs_w) == 4 and all(jobs[j].get('env', {}).get('PYTHONUTF8') == '1' and jobs[j].get('env', {}).get('PYTHONIOENCODING') == 'utf-8'
                                    for j in jobs_w), 'encodage : PYTHONUTF8=1 et PYTHONIOENCODING=utf-8 sur les quatre jobs Windows (prévalidation et banc à vide compris)')
    fichiers = ('windows.py', 'scenario_windows.py', 'parcours_windows.py', 'nettoyage_windows.py', 'preparer.py', 'publier.py', 'masquer.py',
                'temoins.py', 'garde_artefact.sh', 'banc_windows.py')
    textes = {f: open(os.path.join(ICI, f), encoding='utf-8').read() for f in fichiers}
    motif = '|'.join((r"errors\s*=\s*['\"]" + 'replace', r", '" + r"replace'\)", 'text' + '=True', r'OutputEncoding = \[Text\.Encoding\]::' + 'UTF8'))
    fautes = [f for f, t in textes.items() if re.search(motif, t)]
    temoin(not fautes, f'encodage : aucun remplacement silencieux, aucun décodage implicite, aucune sortie PowerShell avec BOM {fautes or ""}')
    sans_garde = [f for f in ('scenario_windows.py', 'preparer.py', 'publier.py', 'banc_windows.py') if 'exiger_utf8()' not in textes[f]]
    temoin(not sans_garde and "exiger_utf8()\n            temoins_garde_windows(tmp)" in textes['temoins.py'],
           f'encodage : garde au démarrage de chaque script lancé sous Windows, sauf le nettoyage {sans_garde or ""}')
    temoins_nettoyage_encodage(tmp, python)


def temoins_releves(p):
    """Observateur : relevé validé en entier avant toute modification ; invalide, il est compté illisible, l'historique
    reste strictement intact et l'observation continue. Liste vide ≠ champ absent ou invalide."""
    import copy
    import threading
    from types import SimpleNamespace
    q = dict(p, pid=9, debut=900900, nom='msedgedriver.exe', exe=None)
    valide = lambda t, procs: {'ok': True, 't': t, 'p': procs}  # noqa: E731
    cas = [
        ('processus valide suivi d\'un processus sans pid', valide(1000200, [p, {k: v for k, v in q.items() if k != 'pid'}])),
        ('processus valide suivi d\'un pid en texte', valide(1000200, [p, dict(q, pid='9')])),
        ('processus valide suivi d\'un pid booléen', valide(1000200, [p, dict(q, pid=True)])),
        ('processus valide suivi d\'un élément non objet', valide(1000200, [p, 'msiexec.exe'])),
        ('processus en double', valide(1000200, [p, dict(p)])),
        ('nom vide', valide(1000200, [p, dict(q, nom='')])),
        ('exécutable d\'un autre type', valide(1000200, [p, dict(q, exe=12)])),
        ('début nul', valide(1000200, [p, dict(q, debut=0)])),
        ('champ p absent (ok vrai)', {'ok': True, 't': 1000200}),
        ('champ p nul', {'ok': True, 't': 1000200, 'p': None}),
        ('champ p d\'un autre type', {'ok': True, 't': 1000200, 'p': 'aucun'}),
        ('champ ok absent', {'t': 1000200, 'p': []}),
        ('champ ok en texte', {'ok': 'true', 't': 1000200, 'p': []}),
        ('instant absent', {'ok': True, 'p': []}),
        ('instant en texte', {'ok': True, 't': '1000200', 'p': []}),
        ('instant booléen', {'ok': True, 't': True, 'p': []}),
        ('relevé non objet', [p]),
    ]
    for libelle, releve in cas:
        o = w.Observateur.__new__(w.Observateur)
        o.hist, o.releves, o.erreurs, o.illisibles, o.verrou = {}, 0, 0, 0, threading.Lock()
        o.proc = SimpleNamespace(stdout=[json.dumps(valide(1000000, [p, q]), ensure_ascii=False).encode() + b'\n'])
        o._lire()
        avant = copy.deepcopy(o.hist)
        erreur = ''
        try:
            o.proc = SimpleNamespace(stdout=[json.dumps(releve, ensure_ascii=False).encode() + b'\n'])
            o._lire()
            # Juste après le relevé invalide : historique strictement identique, un relevé illisible, aucun retenu.
            intact = o.hist == avant and o.illisibles == 1 and o.releves == 1
            o.proc = SimpleNamespace(stdout=[json.dumps(valide(1000400, [p]), ensure_ascii=False).encode() + b'\n'])
            o._lire()
        except Exception as e:  # noqa: BLE001
            erreur, intact = f'{type(e).__name__} : {e}', False
        # Le relevé valide suivant est pris en compte : l'observation continue.
        suite = (len(o.hist) == 2 and o.hist[(9, 900900)]['fin'] == 1000.4 and o.hist[(7, 900000)]['fin'] is None
                 and o.hist[(7, 900000)]['dernier'] == 1000.4 and o.releves == 2)
        temoin(not erreur and intact and suite,
               f'observateur : {libelle} → relevé illisible, historique intact, observation poursuivie' + (f' ({erreur})' if erreur else ''))
    # Liste réellement vide : relevé valide, tous les processus observés sont terminés à cet instant.
    o = w.Observateur.__new__(w.Observateur)
    o.hist, o.releves, o.erreurs, o.illisibles, o.verrou = {}, 0, 0, 0, threading.Lock()
    o.proc = SimpleNamespace(stdout=[json.dumps(valide(1000000, [p, q])).encode() + b'\n', json.dumps(valide(1000200, [])).encode() + b'\n',
                                     json.dumps({'ok': False, 't': 1000300}).encode() + b'\n'])
    o._lire()
    temoin(o.illisibles == 0 and o.erreurs == 1 and o.releves == 2 and all(h['fin'] == 1000.2 for h in o.hist.values()),
           'observateur : liste réellement vide → relevé valide, processus terminés ; relevé en erreur (ok faux) compté à part')
    temoin(w.releve_valide({'ok': True, 't': 1000, 'p': dict(p)})[2] == [{k: p[k] for k in ('pid', 'ppid', 'nom', 'exe', 'cmd', 'debut')}],
           'observateur : objet seul admis comme tableau à un élément (sérialisation de PowerShell)')


def temoins_nettoyage_encodage(tmp, python):
    """nettoyage_windows.py retire l'autorité quel que soit l'environnement : un encodage non conforme est signalé
    après le retrait, jamais à sa place (fonctions Windows simulées, os.name forcé après les imports)."""
    marque = os.path.join(tmp, 'nettoyage-retrait')
    def lancer_nettoyage(env_sup, restantes='[]', echec_retrait=False):
        if os.path.exists(marque):
            os.remove(marque)
        retrait = ("raise RuntimeError('PowerShell indisponible')" if echec_retrait else f"return {restantes}")
        code = (f"import os, windows as w, nettoyage_windows as n\n"
                f"def retirer():\n    open({marque!r}, 'a').write('retrait;')\n    {retrait}\n"
                f"w.retirer_autorites = retirer\n"
                f"w.politique_journal_msi = lambda activer: open({marque!r}, 'a').write(f'politique {{activer}};')\n"
                f"os.name = 'nt'\nn.main()\n")
        r, sortie, err = python(code, env_sup)
        return r, sortie.decode('utf-8', 'backslashreplace') + err, open(marque).read() if os.path.exists(marque) else ''
    for libelle, env_sup, attendu in (('cp1252 (environnement incorrect)', CP1252, 1), ('variables des jobs Windows', UTF8, 0),
                                      ('mode UTF-8 seul, sorties en cp1252', {'PYTHONUTF8': '1', 'PYTHONIOENCODING': 'cp1252'}, 1)):
        code, sortie, trace = lancer_nettoyage(env_sup)
        temoin(code == attendu and trace == 'retrait;politique False;' and (attendu == 0 or 'encodage non conforme' in sortie)
               and 'Traceback' not in sortie, f'nettoyage, {libelle} : autorité retirée et journalisation retirée, puis code {code}'
                                                   + ('' if attendu == 0 else ' avec la cause'))
    code, sortie, trace = lancer_nettoyage(UTF8, restantes="['Cert:\\\\LocalMachine\\\\Root ABCD']")
    temoin(code == 1 and 'encore presente' in sortie and trace == 'retrait;politique False;', 'nettoyage : autorité encore présente → code 1, cause affichée')
    code, sortie, trace = lancer_nettoyage(CP1252, echec_retrait=True)
    temoin(code != 0 and 'PowerShell indisponible' in sortie and trace == 'retrait;politique False;',
           'nettoyage : retrait en échec → journalisation retirée quand même, échec signalé (même en cp1252)')
    texte = open(os.path.join(ICI, 'nettoyage_windows.py'), encoding='utf-8').read()
    corps = texte[texte.index('def main():'):]
    temoin('exiger_utf8' not in texte and corps.index('w.retirer_autorites()') < corps.index('encodage_conforme(')
           and all(ord(c) < 128 for l in corps.splitlines() if 'print(' in l or 'sys.exit(' in l for c in l),
           'nettoyage : aucun arrêt avant le retrait, encodage vérifié après, messages en ASCII')


# --- 7 bis. lecture impossible sous Windows : déroulé, verdicts et outils, éprouvés ici avec des doubles -------------
def temoins_lecture_impossible(tmp):
    """Recette nº 4 : précondition relevée par les lecteurs du garde, restriction levée en finally et contrôlée,
    préparation du témoin distinguée d'une défaillance du garde, diagnostics masqués, lanceur sans sauvegarde."""
    motif = "erreur de lecture pendant l'inspection"
    refus = f"garde : {motif} (grep, code 2)\n::error::garde : dépôt refusé pour s (fichiers ci-dessus)\n"

    class Double:
        def __init__(self, sans_sauvegarde, contournable=(), echec_appliquer=None, leve=True, retablit=True):
            self.sans_sauvegarde, self.contournable = sans_sauvegarde, set(contournable)
            self.echec_appliquer, self.leve, self.retablit = echec_appliquer, leve, retablit
            self.restreint, self.journal = False, []

        def appliquer(self):
            self.journal.append('appliquer')
            if self.echec_appliquer:
                raise self.echec_appliquer
            self.restreint = True

        def lever(self):  # leve : valeur rendue (ou exception levée) ; retablit : chemin rendu lisible
            self.journal.append('lever')
            if isinstance(self.leve, BaseException):
                raise self.leve
            if self.retablit:
                self.restreint = False
            return self.leve

        def lisible(self, contexte):
            return not self.restreint or contexte in self.contournable

    def eprouver(r, garde=None, sonde=None, valide=False, lignes=None):
        def sonder(c):
            r.journal.append('sonder:' + c)
            if sonde:
                return sonde(r, c)
            v = r.lisible(c)
            return {'git-bash': v, 'powershell': v}, ({} if v else {'git-bash': 'code 1 : Permission denied'})

        def garde_defaut(c):  # garde conforme : refus si un lecteur échoue dans son contexte
            r.journal.append('garde:' + c)
            return (0, 'garde : s contrôlé\n') if r.lisible(c) else (1, refus)

        def garde_journal(c):
            r.journal.append('garde:' + c)
            return garde(c)

        sortie = lignes if lignes is not None else []
        try:
            res = eprouver_illisible('cas', r, sonder, garde_journal if garde else garde_defaut, lambda: valide, motif,
                                     sortie.append)
        except Exception as e:  # un plantage est un échec du témoin, jamais un arrêt des témoins
            return [None, None], f'exception {type(e).__name__}', r.journal
        return [ok for ok, _ in res], ' | '.join(t for _, t in res), r.journal

    acl, verrou = (lambda **k: Double(True, ('workflow',), **k)), (lambda **k: Double(False, (), **k))
    ok, _, j = eprouver(acl())
    temoin(ok == [True, True] and j == ['sonder:sans-sauvegarde', 'appliquer', 'sonder:sans-sauvegarde', 'sonder:workflow',
                                        'garde:sans-sauvegarde', 'lever', 'sonder:sans-sauvegarde'],
           'lecture impossible : ACL → précondition, garde et levée sans privilège de sauvegarde, diagnostic du workflow')
    ok, _, j = eprouver(verrou())
    temoin(ok == [True, True] and j == ['sonder:workflow', 'appliquer', 'sonder:workflow', 'sonder:sans-sauvegarde', 'garde:workflow',
                                        'lever', 'sonder:workflow'],
           'lecture impossible : verrou → garde lancé comme dans le workflow, contexte sans sauvegarde sondé pour comparer')
    ok, t, _ = eprouver(Double(False, ('workflow',)))
    temoin(ok == [False, True] and 'précondition non établie' in t and 'git-bash' in t and 'défaillance' not in t,
           'lecture impossible : recette nº 4 reproduite (ACL contournée par le privilège de sauvegarde) → préparation en cause, pas le garde')
    ok, t, _ = eprouver(verrou(), garde=lambda c: (0, 'garde : s contrôlé\n'), valide=True)
    temoin(ok == [False, True] and 'défaillance du garde' in t, 'lecture impossible : chemin illisible accepté → défaillance du garde')
    ok, t, _ = eprouver(verrou(), garde=lambda c: (1, refus), valide=True)
    temoin(ok[0] is False and 'défaillance du garde' in t, 'lecture impossible : refus mais dossier validé présent → défaillance du garde')
    ok, t, _ = eprouver(verrou(), garde=lambda c: (1, '::error::garde : dépôt refusé pour s\n'))
    temoin(ok[0] is False and 'non attribuable' in t, 'lecture impossible : refus pour une autre cause → non attribuable, échec')
    ok, t, _ = eprouver(verrou(), garde=lambda c: (1, f'garde : {motif}\n'))
    temoin(ok[0] is False and 'non attribuable' in t, 'lecture impossible : refus final absent de la sortie → échec')
    r = verrou(echec_appliquer=OSError('icacls'))
    ok, t, j = eprouver(r)
    temoin(ok == [False, True] and 'OSError' in t and 'lever' in j and 'garde:workflow' not in j,
           'lecture impossible : restriction impossible → échec, garde non lancé, levée tentée quand même')

    def interrompu(c):
        raise KeyboardInterrupt

    r = verrou()
    try:
        eprouver(r, garde=interrompu)
        propage = False
    except KeyboardInterrupt:
        propage = True
    temoin(propage and r.journal[-1] == 'lever' and not r.restreint,
           'lecture impossible : interruption pendant le garde → restriction levée (finally), interruption propagée')
    ok, t, j = eprouver(verrou(), garde=lambda c: (_ for _ in ()).throw(subprocess.TimeoutExpired('garde', 300)))
    temoin(ok == [False, True] and 'TimeoutExpired' in t and 'lever' in j, 'lecture impossible : garde hors délai → échec, restriction levée')
    ok, _, _ = eprouver(verrou(leve=False))
    temoin(ok == [True, False], 'lecture impossible : levée signalée en échec (chemin pourtant lisible) → témoin de levée en échec')
    ok, _, _ = eprouver(verrou(retablit=False))
    temoin(ok == [True, False], 'lecture impossible : levée annoncée mais chemin toujours illisible → témoin de levée en échec')
    ok, _, _ = eprouver(verrou(leve=OSError('icacls')))
    temoin(ok == [True, False], 'lecture impossible : levée en exception → témoin de levée en échec, sans arrêt des témoins')
    ok, t, _ = eprouver(verrou(), sonde=lambda r, c: ({'git-bash': False, 'powershell': True}, {}))
    temoin(ok == [False, False] and 'sonde inopérante' in t, 'lecture impossible : chemin illisible avant la restriction → sonde inopérante')
    ok, t, _ = eprouver(verrou(), sonde=lambda r, c: ({'git-bash': None, 'powershell': False} if r.restreint
                                                      else {'git-bash': True, 'powershell': True}, {}))
    temoin(ok[0] is False and 'précondition non établie' in t and 'indéterminé : git-bash' in t,
           'lecture impossible : lecteur indéterminé (délai) → précondition non établie, cause « indéterminé »')
    ok, t, _ = eprouver(verrou(), sonde=lambda r, c: ({'git-bash': False} if r.restreint
                                                      else {'git-bash': True, 'powershell': True}, {}))
    temoin(ok[0] is False and 'non relevée' in t, 'lecture impossible : lecteur absent du relevé → précondition non relevée')

    def sonde_cassee(r, c):
        raise OSError('bash introuvable')

    ok, t, _ = eprouver(verrou(), sonde=sonde_cassee)
    temoin(ok == [False, False] and 'sonde inopérante' in t, 'lecture impossible : sonde en exception → échec, sans arrêt des témoins')
    machine = 'S-1-5-21-1111111111-2222222222-3333333333'
    lignes = []
    # Fixture déterministe (recette nº 12) : la clé aléatoire laissait ce témoin échouer dans 0,3 % des exécutions
    # (première ligne PEM à 5 « / » ou plus, non masquée par l'ancienne règle) ; PEM_FIXE reproduit ce cas à chaque fois.
    eprouver(verrou(), garde=lambda c: (1, refus + f'garde : {machine}-1001 {PEM_FIXE}'), lignes=lignes)
    texte = '\n'.join(diagnostic(x) for x in lignes)
    temoin(all(m in texte for m in ('précondition avant : git-bash lisible', 'précondition pendant : git-bash illisible (code 1',
                                    'garde : code 1, dossier validé absent', 'levée de la restriction : réussie'))
           and machine not in texte and 'S-1-5-21-‹masqué›-1001' in texte
           and not any(x in texte for x in (LIGNE_DEFAUT, LIGNE_CHARGEE, LIGNE_DEFAUT[:40], LIGNE_DEFAUT[24:])) and '‹masqué›' in texte,
           'lecture impossible : diagnostics (précondition, code, dossier validé, levée) masqués : SID et matière de clé '
           '(fixture déterministe : ligne PEM à 5 « / »)')
    temoin(RefusAcl.sans_sauvegarde is True and Verrou.sans_sauvegarde is False and prefixe('workflow', 60) == []
           and prefixe('sans-sauvegarde', 60)[-2:] == ['--sans-sauvegarde', '--delai=60'],
           'lecture impossible : ACL éprouvée sans privilège de sauvegarde, verrou dans le contexte du workflow')
    priv = (b'"SeBackupPrivilege","Back up files and directories","Enabled"\r\n'
            b'"SeRestorePrivilege","Restore files and directories","Disabled"\r\n'
            b'"SeChangeNotifyPrivilege","Bypass traverse checking","Enabled"\r\n')
    temoin(privileges(priv) == {'SeBackupPrivilege': 'Enabled', 'SeRestorePrivilege': 'Disabled',
                                'SeChangeNotifyPrivilege': 'Enabled'} and privileges(b'') == {},
           'lecture impossible : privilèges lus dans la sortie de whoami /priv')
    user = f'"runner\\\\compte","{machine}-1001"\r\n'.encode()
    groupes = (b'"BUILTIN\\\\Administrators","Alias","S-1-5-32-544","Mandatory group, Enabled by default, Enabled group, Group owner"\r\n'
               b'"Mandatory Label\\\\High Mandatory Level","Label","S-1-16-12288",""\r\n')
    try:
        sid_utilisateur(user + user)
        double = False
    except ValueError:
        double = True
    try:
        sid_utilisateur(b'"x"')
        aucun = False
    except ValueError:
        aucun = True
    resume = identite(user, groupes)
    temoin(sid_utilisateur(user) == f'{machine}-1001' and double and aucun and machine not in resume
           and 'S-1-5-21-‹masqué›-1001' in resume and 'élevé (S-1-16-12288)' in resume and 'Enabled group' in resume
           and 'compte' in resume and 'runner' not in resume,
           'lecture impossible : identité effective (SID masqué, Administrateurs, intégrité) ; SID unique exigé')
    temoins_refus_et_lanceur(tmp, refus, motif, eprouver, verrou)


def temoins_refus_et_lanceur(tmp, refus, motif, eprouver, verrou):
    """Recette nº 4, compléments : refus effectif et attribuable du garde (jamais un délai dépassé ni une erreur du
    lanceur) ; preuve d'absence des privilèges concluante ; aiguillage du lanceur et récursion bornés dans le temps."""
    fin, lien = '::error::garde : dépôt refusé pour s (fichiers ci-dessus)\n', 'non inspectable'
    for libelle, code, sortie, valide, attendu in (
            ('délai dépassé (code None)', None, 'garde non terminé (TimeoutExpired)', False, False),
            ('erreur du lanceur (125)', 125, 'sans-sauvegarde : absence non prouvee (sortie de whoami vide) ; commande non executee\n', False, False),
            ('erreur du lanceur (125), sortie de refus', 125, f'garde : {lien}\n' + fin, False, False),
            ('code booléen', True, f'garde : {lien}\n' + fin, False, False),
            ('arrêt du script (code 2)', 2, f'garde : {lien}\n' + fin, False, False),
            ('refus final absent', 1, f'garde : lien symbolique ou fichier spécial {lien} : x\n', False, False),
            ('motif du cas absent', 1, 'garde : fichier de clé x\n' + fin, False, False),
            ('dossier validé présent', 1, f'garde : {lien}\n' + fin, True, False),
            ('refus effectif et attribuable', 1, f"garde : point d'analyse (lien, jonction) {lien} : x\n" + fin, False, True)):
        temoin(verdict_cas(False, code, sortie, valide, lien) is attendu,
               f'refus du garde (Windows) : {libelle} → ' + ('refus reconnu' if attendu else 'jamais un refus'))
    temoin(not verdict_cas(False, 1, f'garde : {lien}\n' + fin, False, None) and not verdict_cas(False, 1, fin, False, ''),
           'refus du garde (Windows) : motif du cas obligatoire')
    temoin(verdict_cas(True, 0, '', True, conserve=True) and not verdict_cas(True, 0, '', True, conserve=False)
           and not verdict_cas(True, None, '', False, conserve=True) and not verdict_cas(True, False, '', True, conserve=True),
           'validation du garde (Windows) : code 0 entier et fichier conservé exigés')
    ok, t, _ = eprouver(verrou(), garde=lambda c: (125, refus))
    temoin(ok[0] is False and 'non attribuable' in t, 'lecture impossible : erreur du lanceur (125) avec texte de refus → non attribuable')

    retire = (b'"SeShutdownPrivilege","Shut down the system","Disabled"\r\n'
              b'"SeChangeNotifyPrivilege","Bypass traverse checking","Enabled"\r\n'
              b'"SeUndockPrivilege","Remove computer from docking station","Disabled"\r\n')
    for libelle, sortie, attendu in (
            ('sortie vide', b'', False), ('blancs seuls', b'\r\n  \r\n', False), ('sortie absente', None, False),
            ("message d'erreur de whoami", b"ERROR: Invalid argument/option - 'C:/Program Files/Git/priv'.\r\n", False),
            ('en-tête de tableau (sans /nh)', b'"Privilege Name","Description","State"\r\n' + retire, False),
            ('ligne à deux champs', retire + b'"SeTimeZonePrivilege","Change the time zone"\r\n', False),
            ('ligne tronquée', retire + b'"SeTimeZonePri', False),
            ('SeChangeNotifyPrivilege absent', b'"SeShutdownPrivilege","Shut down the system","Disabled"\r\n', False),
            ('SeBackupPrivilege présent, désactivé', retire + b'"SeBackupPrivilege","Back up files and directories","Disabled"\r\n', False),
            ('SeRestorePrivilege présent', retire + b'"SeRestorePrivilege","Restore files and directories","Enabled"\r\n', False),
            ('concluante, privilèges retirés', retire, True),
            ('concluante, description localisée', retire + '"SeTimeZonePrivilege","Changer le fuseau","Désactivé"\r\n'.encode('cp850'), True)):
        prouve, cause = verifier_absence(sortie)
        temoin(prouve is attendu and (attendu or (cause and all(ord(c) < 128 for c in cause))),
               f'lanceur : whoami, {libelle} → ' + ('absence prouvée' if attendu else f'non concluant ({cause})'))

    def lanceur(sortie=retire, retrait=None, echec_liste=None, cmd=('commande',), systeme='nt', delai=('--delai=45',)):
        import contextlib
        import io
        appels = []

        def retirer():
            appels.append('retirer')
            if retrait:
                raise retrait

        def lister():
            appels.append('lister')
            if echec_liste:
                raise echec_liste
            return sortie

        def executer(c, d):
            appels.append('executer')
            appels.append(('delai', d))
            return 7
        err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err):
                code = sans_sauvegarde(list(delai) + list(cmd), systeme, retirer, lister, executer)
        except Exception as e:  # un plantage du lanceur est un échec du témoin, jamais un arrêt des témoins
            code = f'exception {type(e).__name__}'
        return code, appels, err.getvalue()

    code, appels, _ = lanceur()
    temoin(code == 7 and appels == ['retirer', 'lister', 'executer', ('delai', 45)],
           'lanceur (Windows simulé) : retrait, puis preuve d\'absence, puis commande bornée au délai demandé ; code transmis')
    for libelle, k in (('sortie de whoami vide', {'sortie': b''}), ('sortie mal formée', {'sortie': b'ERROR: Access is denied.\r\n'}),
                       ('sortie absente', {'sortie': None}), ('privilège restant', {'sortie': retire + b'"SeBackupPrivilege","x","Disabled"\r\n'}),
                       ('retrait en échec (OSError)', {'retrait': OSError(5, 'refus')}), ('retrait en échec (autre erreur)', {'retrait': ValueError('x')}),
                       ('whoami en échec', {'echec_liste': subprocess.CalledProcessError(1, 'whoami')}),
                       ('whoami hors délai', {'echec_liste': subprocess.TimeoutExpired('whoami', 60)})):
        code, appels, err = lanceur(**k)
        temoin(code == 125 and 'executer' not in appels and 'non executee' in err and all(ord(c) < 128 for c in err),
               f'lanceur (Windows simulé) : {libelle} → code 125, commande non exécutée, message ASCII')
    for libelle, delai in (('délai absent', ()), ('délai nul', ('--delai=0',)), ('délai négatif', ('--delai=-5',)),
                           ('délai non entier', ('--delai=1.5',)), ('délai vide', ('--delai=',)), ('délai hors borne', ('--delai=3601',)),
                           ('délai après la commande', ('commande', '--delai=45')), ('délai en texte', ('--delai=dix',))):
        code, appels, err = lanceur(delai=delai, cmd=() if delai[:1] == ('commande',) else ('commande',))
        temoin(code == 125 and appels == [] and 'non executee' in err and all(ord(c) < 128 for c in err),
               f'lanceur (Windows simulé) : {libelle} → code 125, rien retiré ni exécuté')
    temoin(lire_delai(['--delai=1', 'x']) == (1, ['x']) and lire_delai(['--delai=3600']) == (3600, []),
           'lanceur : délai explicite lu (1 à 3600 s)')
    import time
    debut = time.monotonic()
    code_long = executer_borne([sys.executable, '-c', 'import time; time.sleep(5)'], 1)
    duree = time.monotonic() - debut
    temoin(code_long == 124 and duree < 4, f'lanceur : commande finale interrompue au délai (124 en {duree:.1f} s pour 1 s demandée)')
    temoin(executer_borne([sys.executable, '-c', 'import sys; sys.exit(7)'], 30) == 7, 'lanceur : code de la commande finale transmis sous le délai')

    code, appels, err = lanceur(systeme='posix')
    temoin(code == 125 and appels == [] and 'non executee' in err,
           'lanceur hors Windows : rien retiré, rien vérifié, rien exécuté, même avec une preuve qui serait concluante')
    code, appels, err = lanceur(cmd=())
    temoin(code == 125 and appels == [] and 'non executee' in err, 'lanceur (Windows simulé) sans commande : code 125, rien retiré ni exécuté')

    def borne(args, delai=60):  # sous-processus borné dans le temps ; variable de récursion explicitement posée
        try:
            r = subprocess.run([sys.executable, os.path.abspath(__file__)] + args, capture_output=True, encoding='utf-8',
                               env=dict(os.environ, **{IMBRIQUE: '1'}), timeout=delai)
            return r.returncode, r.stderr
        except subprocess.TimeoutExpired:
            return None, 'délai dépassé'

    marque = os.path.join(tmp, 'lanceur-execute')
    code, err = borne(['--sans-sauvegarde', '--delai=30', sys.executable, '-c', f'open({marque!r}, "w").close()'])
    if os.name != 'nt':
        temoin(code == 125 and not os.path.exists(marque) and 'Windows et une commande requis' in err,
               'lanceur : aiguillé par main avant toute suite, hors Windows → code 125, commande non exécutée (borné, 60 s)')
    code, err = borne(['--sans-sauvegarde', sys.executable, '-c', f'open({marque!r}, "w").close()'])
    temoin(code == 125 and not os.path.exists(marque) and '--delai=N requis' in err,
           'lanceur : sans délai explicite → code 125, commande non exécutée (borné, 60 s)')
    code, err = borne(['--sans-sauvegarde', '--delai=30'])
    temoin(code == 125 and 'non executee' in err, 'lanceur : sans commande → code 125 (borné, 60 s)')
    code, err = borne(['--garde-windows'])
    temoin(code == 3 and 'imbriquee refusee' in err, 'récursion : suite de témoins lancée depuis une suite → refusée, code 3 (borné, 60 s)')
    temoin(os.environ.get(IMBRIQUE) == '1', 'récursion : variable posée par main pour tous les sous-processus des témoins')
    import ast
    arbre = ast.parse(open(os.path.abspath(__file__), encoding='utf-8').read())
    appels_prefixe = [n for n in ast.walk(arbre) if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 'prefixe']
    temoin(appels_prefixe and all(len(n.args) == 2 for n in appels_prefixe),
           f'lanceur : délai explicite à chacun des {len(appels_prefixe)} appels du lanceur')
    lancements, sans_marge = 0, []
    for n in ast.walk(arbre):  # subprocess.run(prefixe(…) + …) et lancer(prefixe(…) + …) : attente = délai + marge
        if (isinstance(n, ast.Call) and n.args and (getattr(n.func, 'attr', '') == 'run' or getattr(n.func, 'id', '') == 'lancer')
                and any(isinstance(x, ast.Call) and getattr(x.func, 'id', '') == 'prefixe' for x in ast.walk(n.args[0]))):
            lancements += 1
            t = next((k.value for k in n.keywords if k.arg == 'timeout'), None)
            if not (isinstance(t, ast.BinOp) and isinstance(t.op, ast.Add) and getattr(t.right, 'id', '') in ('MARGE', 'marge')):
                sans_marge.append(n.lineno)
    temoin(lancements >= 3 and not sans_marge,
           f'lanceur : {lancements} lancements, chacun attendu délai + marge (le lanceur s\'interrompt le premier) {sans_marge or ""}')
    temoins_sondes(tmp)


def restaurer_modes(modes, chmod=os.chmod):
    """Rétablit des modes [(chemin, mode)] en les tentant tous, dossiers avant leur contenu (moins profonds
    d'abord) : hors root, un dossier encore fermé (000) interdit d'atteindre ce qu'il contient. Renvoie les échecs
    [(chemin, cause)], sans lever."""
    echecs = []
    for chemin, mode in sorted(modes, key=lambda x: os.path.normpath(x[0]).count(os.sep)):
        try:
            chmod(chemin, mode)
        except OSError as e:
            echecs.append((chemin, type(e).__name__))
    return echecs


def temoins_restaurer_modes(base):
    """restaurer_modes : ordre et exhaustivité éprouvés avec un chmod simulé (règle hors root, valable même sous
    root), puis sur le système de fichiers réel sous le compte courant."""
    racine = os.path.join(base, 'restauration')
    sous, fic, autre = os.path.join(racine, 'sous'), os.path.join(racine, 'sous', 'a.png'), os.path.join(racine, 'f.txt')

    def simule(initial, refuse=()):
        etat, journal = dict(initial), []

        def chmod(p, m):
            journal.append(p)
            if p in refuse or any(p.startswith(x + os.sep) and not etat[x] & 0o100 for x in etat if x != p):
                raise PermissionError(13, 'Permission denied', p)
            etat[p] = m
        return chmod, etat, journal

    chmod, etat, journal = simule({sous: 0, fic: 0, autre: 0})
    try:
        echecs = restaurer_modes([(fic, 0o644), (autre, 0o644), (sous, 0o755)], chmod)
    except Exception as e:  # un plantage est un échec du témoin
        echecs = [('exception', type(e).__name__)]
    temoin(not echecs and etat == {sous: 0o755, fic: 0o644, autre: 0o644} and journal.index(sous) < journal.index(fic),
           'restauration des modes : dossier rétabli avant son contenu, même listé après (règle hors root simulée)')
    chmod, etat, journal = simule({sous: 0, fic: 0, autre: 0}, refuse={autre})
    try:
        echecs = restaurer_modes([(autre, 0o644), (fic, 0o644), (sous, 0o755)], chmod)
    except Exception as e:
        echecs = [('exception', type(e).__name__)]
    temoin(echecs == [(autre, 'PermissionError')] and etat[sous] == 0o755 and etat[fic] == 0o644 and len(journal) == 3,
           'restauration des modes : un échec relevé n\'interrompt pas les autres restaurations')
    os.makedirs(sous)
    for p in (fic, autre):
        with open(p, 'w') as fd:
            fd.write('x')
    for p, m in ((fic, 0), (autre, 0), (sous, 0)):
        os.chmod(p, m)
    echecs = restaurer_modes([(fic, 0o644), (autre, 0o644), (sous, 0o755)])
    try:
        reel = (os.stat(sous).st_mode & 0o777, os.stat(fic).st_mode & 0o777, os.stat(autre).st_mode & 0o777)
    except OSError:
        reel = None
    temoin(not echecs and reel == (0o755, 0o644, 0o644),
           f'restauration des modes : système de fichiers réel, compte {"root" if os.geteuid() == 0 else "non-root"} {echecs or ""}')


def temoins_sondes(tmp):
    """Sondes : lecture impossible établie seulement par la sonde (marque et code appariés) ; toute erreur
    d'exécution (124, 125, 126, 127, code 3 de la garde, délai dépassé, chemin absent) est indéterminée."""
    for libelle, code, sortie, attendu in (
            ('lue', 0, 'SONDE:LISIBLE\n', True), ('lecture impossible établie', 3, 'SONDE:ILLISIBLE\n', False),
            ('code 0 sans marque', 0, '', None), ('code 3 sans marque (garde de récursion)', 3, '', None),
            ('lanceur en erreur (125)', 125, '', None), ('lanceur en erreur (125) avec marque', 125, 'SONDE:ILLISIBLE\n', None),
            ('délai du lanceur (124)', 124, '', None), ('commande non exécutable (126)', 126, '', None),
            ('commande introuvable (127)', 127, '', None), ('chemin absent', 4, 'SONDE:ABSENT\n', None),
            ('code 1 avec marque', 1, 'SONDE:ILLISIBLE\n', None), ('marque et code croisés', 3, 'SONDE:LISIBLE\n', None),
            ('deux marques', 0, 'SONDE:LISIBLE\nSONDE:ILLISIBLE\n', None), ('marque en milieu de ligne', 3, 'x SONDE:ILLISIBLE\n', None),
            ('code absent (délai)', None, 'SONDE:ILLISIBLE\n', None), ('code booléen', False, 'SONDE:LISIBLE\n', None)):
        temoin(lecture_sonde(code, sortie) is attendu, f'sonde : {libelle} → ' + {True: 'lisible', False: 'illisible', None: 'indéterminé'}[attendu])
    bash = shutil.which('bash')
    base = os.path.join(tmp, 'sondes')
    os.makedirs(os.path.join(base, 'dossier', 'sous'))
    os.chmod(tmp, 0o755)
    for d in (base, os.path.join(base, 'dossier'), os.path.join(base, 'dossier', 'sous')):
        os.chmod(d, 0o755)
    for chemin in (os.path.join(base, 'f.txt'), os.path.join(base, 'dossier', 'sous', 'a.png')):
        with open(chemin, 'w') as f:
            f.write('x')
        os.chmod(chemin, 0o644)
    compte = ['setpriv', '--reuid=65534', '--regid=65534', '--clear-groups'] if os.geteuid() == 0 else []

    def sonde_bash(nature, chemin):  # le script bash réel de la sonde, sous un compte sans contournement
        r = subprocess.run(compte + [bash, '-c', SONDES[nature][0], '_', chemin], capture_output=True, timeout=30)
        return lecture_sonde(r.returncode, r.stdout.decode('utf-8', 'backslashreplace'))

    f, d, a = os.path.join(base, 'f.txt'), os.path.join(base, 'dossier'), os.path.join(base, 'dossier', 'sous', 'a.png')
    resultats = {'fichier lisible': sonde_bash('fichier', f), 'fichier absent': sonde_bash('fichier', f + '.absent'),
                 'dossier lisible': sonde_bash('dossier', d), 'dossier absent': sonde_bash('dossier', d + '-absent')}
    try:  # restrictions dans le try : le finally couvre aussi un échec pendant la préparation
        os.chmod(f, 0)
        os.chmod(a, 0)
        resultats['fichier illisible'] = sonde_bash('fichier', f)
        resultats['dossier dont un fichier est illisible'] = sonde_bash('dossier', d)
        os.chmod(a, 0o644)
        os.chmod(os.path.join(d, 'sous'), 0)
        resultats['dossier dont un sous-dossier est illisible'] = sonde_bash('dossier', d)
    finally:  # recette nº 5 : sous un compte non-root, « sous » encore fermé interdisait de rétablir a.png
        echecs = restaurer_modes([(f, 0o644), (a, 0o644), (os.path.join(d, 'sous'), 0o755)])

    def mode(p):
        try:
            return os.stat(p).st_mode & 0o7777
        except OSError:
            return None
    temoin(not echecs and (mode(f), mode(a), mode(os.path.join(d, 'sous'))) == (0o644, 0o644, 0o755),
           f'sondes : permissions rétablies, dossier avant son contenu, toutes tentées {echecs or ""}')
    temoins_restaurer_modes(base)
    attendus = {'fichier lisible': True, 'fichier absent': None, 'dossier lisible': True, 'dossier absent': None,
                'fichier illisible': False, 'dossier dont un fichier est illisible': False,
                'dossier dont un sous-dossier est illisible': False}
    for k, v in attendus.items():
        temoin(resultats.get(k) is v, f'sonde Git Bash (script réel) : {k} → ' + {True: 'lisible', False: 'illisible', None: 'indéterminé'}[v])
    # sonder_windows tel quel (contexte du workflow), PowerShell remplacé par un double placé en tête du PATH.
    bin_ = os.path.join(base, 'bin')
    os.makedirs(bin_)
    chemin_avant = os.environ['PATH']
    try:
        for libelle, script, delai, attendu in (
                ('PowerShell introuvable (127)', None, 30, None),
                ('PowerShell : lecture impossible établie', 'echo SONDE:ILLISIBLE; exit 3', 30, False),
                ('PowerShell : marque mais lanceur en erreur (125)', 'echo SONDE:ILLISIBLE; exit 125', 30, None),
                ('PowerShell : code 1 sans marque', 'echo Exception >&2; exit 1', 30, None),
                ('PowerShell hors délai', 'sleep 5; echo SONDE:ILLISIBLE; exit 3', 1, None)):
            ps = os.path.join(bin_, 'powershell.exe')
            if os.path.exists(ps):
                os.remove(ps)
            if script:
                with open(ps, 'w') as fd:
                    fd.write('#!/usr/bin/env bash\n' + script + '\n')
                os.chmod(ps, 0o755)
                os.environ['PATH'] = bin_ + os.pathsep + chemin_avant
            else:
                os.environ['PATH'] = os.pathsep.join(p for p in chemin_avant.split(os.pathsep) if not os.path.exists(os.path.join(p, 'powershell.exe')))
            lisible, erreurs = sonder_windows(bash, f, 'fichier', 'workflow', delai=delai, marge=0)
            temoin(lisible.get('git-bash') is True and lisible.get('powershell') is attendu and ('powershell' in erreurs) == (attendu is not True),
                   f'sonder_windows : {libelle} → PowerShell ' + {True: 'lisible', False: 'illisible', None: 'indéterminé'}[attendu]
                   + (f' ({erreurs.get("powershell", "")[:60]})' if 'powershell' in erreurs else ''))
        os.environ['PATH'] = chemin_avant  # sans double : PowerShell réel s'il existe, introuvable sinon
        lisible, _ = sonder_windows(bash, f + '.absent', 'fichier', 'workflow', delai=30, marge=0)
        temoin(lisible == {'git-bash': None, 'powershell': None}, 'sonder_windows : chemin absent → indéterminé pour chaque lecteur, jamais illisible')
    finally:
        os.environ['PATH'] = chemin_avant


# --- 7 ter. recette nº 6 : verrou en lecture, restauration exacte des descripteurs, masquage des chemins -------------
def temoins_recette6(tmp):
    L, I = {'git-bash': True, 'powershell': True}, {'git-bash': False, 'powershell': False}
    lu = {'git-bash': True, 'powershell': False}  # Git Bash lit malgré le verrou (intention de sauvegarde)
    motif = 'erreur de lecture'
    refus = 'garde : erreur de lecture pendant la copie de s (cp, code 1)\n::error::garde : dépôt refusé pour s (fichiers ci-dessus)\n'
    for libelle, args, attendu in (
            ('lu par Git Bash, copie validée identique', (L, lu, 0, 'garde : s contrôlé\n', True, motif, True), True),
            ('lu par Git Bash, copie validée différente', (L, lu, 0, 'garde : s contrôlé\n', True, motif, False), False),
            ('lu par Git Bash, copie validée non comparée', (L, lu, 0, 'garde : s contrôlé\n', True, motif, None), False),
            ('lu par Git Bash, code 0 sans dossier validé', (L, lu, 0, '', False, motif, True), False),
            ('lu par Git Bash, refus attribuable (acceptation non imposée)', (L, lu, 1, refus, False, motif, None), True),
            ('lu par Git Bash, refus non attribuable', (L, lu, 1, '::error::garde : dépôt refusé pour s\n', False, motif, None), False),
            ('lecture réellement impossible, refus attribuable', (L, I, 1, refus, False, motif, None), True),
            ('lecture réellement impossible, copie validée (même identique)', (L, I, 0, 'garde : s contrôlé\n', True, motif, True), False),
            ('verrou sans effet sur le lecteur natif', (L, L, 0, 'garde : s contrôlé\n', True, motif, True), False),
            ('lecteur natif indéterminé', (L, {'git-bash': True, 'powershell': None}, 0, '', True, motif, True), False),
            ('Git Bash indéterminé', (L, {'git-bash': None, 'powershell': False}, 0, '', True, motif, True), False),
            ('sonde inopérante avant le verrou', ({'git-bash': False, 'powershell': True}, lu, 0, '', True, motif, True), False)):
        ok, cause = verdict_verrou_lecture(*args)
        temoin(ok is attendu, f'verrou en lecture : {libelle} → {"réussi" if attendu else "échec"} ({cause[:70]})')

    class DoubleLecture:  # verrou en lecture : Git Bash lit, PowerShell non ; diagnostics propres à la restriction
        sans_sauvegarde, lecture_toleree = False, True

        def __init__(self):
            self.diagnostics, self.pose = ['descripteur pendant x : D:(D;;FR;;;S-1-5-21-1111111111-2222222222-3333333333-500)'], False

        def appliquer(self):
            self.pose = True

        def lever(self):
            self.pose = False
            return True

    r, lignes = DoubleLecture(), []
    res = eprouver_illisible('verrou en lecture', r, lambda c: (dict(lu) if r.pose else dict(L), {}), lambda c: (0, 'garde : s contrôlé\n'),
                             lambda: True, motif, lignes.append, identique=lambda: True)
    texte = '\n'.join(diagnostic(x) for x in lignes)
    temoin([ok for ok, _ in res] == [True, True] and 'copie validée identique' in res[0][1]
           and 'descripteur pendant x' in texte and '1111111111' not in texte and 'S-1-5-21-‹masqué›-500' in texte,
           'verrou en lecture : déroulé avec copie identique ; diagnostics de la restriction affichés et masqués')
    r2 = DoubleLecture()
    res = eprouver_illisible('verrou en lecture', r2, lambda c: (dict(lu) if r2.pose else dict(L), {}),
                             lambda c: (0, 'garde : s contrôlé\n'), lambda: True, motif, lambda x: None,
                             identique=lambda: (_ for _ in ()).throw(OSError('copie')))
    temoin(res[0][0] is False, 'verrou en lecture : comparaison des octets en erreur → jamais une réussite')
    temoin(Verrou('x', False).lecture_toleree and not Verrou('x', False, ecriture=True).lecture_toleree
           and not Verrou('x', True).lecture_toleree and not getattr(RefusAcl, 'lecture_toleree', False),
           'verrous : lecture tolérée pour le seul fichier tenu en lecture ; écriture, dossier et ACL : refus exigé')

    # Restauration exacte des descripteurs (fonction pure ; écriture et lecture simulées).
    racine = os.path.join(tmp, 'fixtures6')
    d, f = os.path.join(racine, 'captures'), os.path.join(racine, 'captures', 'a.png')
    origine = {f: 'D:AI(A;ID;FA;;;BA)', d: 'D:AI(A;OICIID;FA;;;BA)'}

    def sans_plantage(*args):  # un plantage de la fonction est un échec du témoin, jamais un arrêt de la suite
        try:
            return restaurer_descripteurs(*args)
        except Exception as e:
            return None, [f'exception {type(e).__name__}']

    def systeme(refuse=(), perdu=()):
        etat, journal = {d: 'D:AI(D;OICI;0x1200a9;;;S-1-5-21-1-2-3-500)(A;OICIID;FA;;;BA)', f: 'D:AI(D;ID;0x1200a9;;;S-1-5-21-1-2-3-500)'}, []

        def ecrire(p, sddl):
            journal.append(p)
            if p in refuse:
                raise PermissionError(5, 'Accès refusé')
            if p not in perdu:
                etat[p] = sddl

        return etat, journal, ecrire, (lambda p: etat[p])

    etat, journal, ecrire, lire = systeme()
    ok, lignes = sans_plantage(origine, lire, ecrire, racine)
    temoin(ok and journal == [d, f] and etat == origine and all('identique' in x for x in lignes),
           'descripteurs : dossier restauré avant son contenu, chaque objet relu identique à l\'original')
    etat, journal, ecrire, lire = systeme(refuse={d})
    ok, lignes = sans_plantage(origine, lire, ecrire, racine)
    temoin(not ok and journal == [d, f] and etat[f] == origine[f] and any('non restauré captures' in x for x in lignes),
           'descripteurs : un échec n\'interrompt pas les autres restaurations, et la levée échoue')
    etat, journal, ecrire, lire = systeme(perdu={f})
    ok, lignes = sans_plantage(origine, lire, ecrire, racine)
    temoin(not ok and any('non restauré' in x and 'a.png' in x for x in lignes),
           'descripteurs : écriture sans effet → détectée à la relecture, levée en échec')
    etat, journal, ecrire, lire = systeme()
    dehors = os.path.join(tmp, 'ailleurs', 'x')
    ok, lignes = sans_plantage({**origine, dehors: 'D:(A;;FA;;;BA)'}, lire, ecrire, racine)
    temoin(not ok and journal == [] and 'hors des fixtures' in lignes[0],
           'descripteurs : un objet hors des fixtures → aucune écriture, levée en échec')

    def lire_en_erreur(p):
        raise OSError('illisible')

    etat, journal, ecrire, _ = systeme()
    ok, _ = sans_plantage(origine, lire_en_erreur, ecrire, racine)
    temoin(not ok, 'descripteurs : relecture impossible → levée en échec')
    def marcheur_en_erreur(p, onerror=None):
        yield p, ['sous'], []
        if onerror:
            onerror(PermissionError(13, 'Permission refusée', os.path.join(p, 'sous')))
        yield os.path.join(p, 'sous'), [], ['a.png']
    os.makedirs(d, exist_ok=True)  # fixtures réelles : l'énumération parcourt bien un dossier existant
    with open(f, 'w') as fd:
        fd.write('x')
    try:
        enumerer_objets(racine, marcheur_en_erreur)
        enumeration = 'acceptée'
    except OSError:
        enumeration = 'bloquante'
    temoin(enumeration == 'bloquante' and enumerer_objets(racine) == [racine, d, f],
           f'ACL : énumération des objets complète et ordonnée ; toute erreur d\'énumération est bloquante ({enumeration})')
    marque = os.path.join(tmp, 'icacls-appele')
    faux = os.path.join(tmp, 'faux-icacls')
    with open(faux, 'w') as fd:
        fd.write(f'#!/bin/sh\ntouch {shlex.quote(marque)}\nexit 0\n')
    os.chmod(faux, 0o755)
    g = globals()
    anciens = {k: g[k] for k in ('lire_dacl', 'ecrire_dacl', 'lire_descripteur_diag')}

    def essai(rang):  # la lecture nº rang de a.png échoue (None : aucune) → (exception, icacls appelé, sauvegarde, lectures)
        lectures = [0]

        def lire(p, infos=0x4):
            if p == f:
                lectures[0] += 1
                if lectures[0] == rang:
                    raise PermissionError(5, 'Accès refusé', p)
            return 'D:AI(A;ID;FA;;;BA)'
        g['lire_dacl'], g['ecrire_dacl'], g['lire_descripteur_diag'] = lire, (lambda p, sddl: None), (lambda p: 'simulé')
        if os.path.exists(marque):
            os.remove(marque)
        acl = RefusAcl(d, '(OI)(CI)(RX)', 'S-1-5-21-1-2-3-500', racine)
        acl.icacls = faux
        try:
            acl.appliquer()
            leve = False
        except Exception:
            leve = True
        return leve, os.path.exists(marque), sorted(acl.origine), lectures[0]
    try:
        complete = essai(None)
        incompletes = [essai(rang)[:3] for rang in range(1, complete[3] + 1)]  # chaque lecture avant le refus
    finally:
        g.update(anciens)
    temoin(complete[:3] == (False, True, sorted([d, f])) and incompletes and all(x == (True, False, []) for x in incompletes),
           f'ACL : refus posé seulement après normalisation et sauvegarde complètes des descripteurs ; toute lecture impossible '
           f'avant le refus (lectures 1 à {complete[3]}) → icacls jamais appelé, aucune sauvegarde {incompletes}')
    temoin(dans_racine(f, racine) and not dans_racine(racine, racine) and not dans_racine(racine + '-voisin', racine)
           and not dans_racine(os.path.join(racine, '..', 'x'), racine), 'descripteurs : fixtures strictement sous la racine des témoins')

    # Masquage des chemins temporaires Windows (recette nº 6 : formes longue et courte 8.3, séparateurs).
    courte, longue = r'C:\Users\RUNNER~1\AppData\Local\Temp\fontshift-temoins-ab_12', r'C:\Users\runneradmin\AppData\Local\Temp\fontshift-temoins-ab_12'
    dossier_court = r'C:\Users\RUNNER~1\AppData\Local\Temp\FONTSH~1'
    variantes = variantes_tmp(courte, longue, dossier_court)
    textes = [courte + r'\src 6 é\x', courte.replace('\\', '\\\\') + r'\\src 7 \303\251\\captures', longue + r'\src 7 é\captures',
              courte.replace('\\', '/') + '/src/x', '/c' + longue[2:].replace('\\', '/') + '/x',  # forme MSYS de la forme longue
              dossier_court + r'\SRC6~1\x', r'C:\Users\Jean Dupont\AppData\Local\Temp\fontshift-temoins-zz9\x']
    masques = [masquer_tmp(t, variantes) for t in textes]
    restes = [m for m in masques if any(x in m for x in ('RUNNER~1', 'runneradmin', 'fontshift-temoins', 'FONTSH~1', 'Jean Dupont'))]
    temoin(not restes and all(m.startswith('‹tmp›') for m in masques)
           and masquer_tmp(r'D:\a\_temp/resultats-brut', variantes) == r'D:\a\_temp/resultats-brut',
           f'masquage : dossier temporaire masqué sous ses formes longue, courte 8.3, « \\\\ », « / », MSYS, profil à espaces, nom court du dossier ; D:\\a\\_temp intact {restes or ""}')


def temoins_recette7(tmp):
    # Normalisation des DACL avant sauvegarde (recette nº 7 : SetSecurityInfo ajoute SE_DACL_AUTO_INHERITED, « AI »,
    # à toute DACL qu'il écrit ; seule différence relevée après restauration, sur les trois objets des fixtures).
    for libelle, avant, apres, admis in (
            ('drapeau AI ajouté (relevé de la recette nº 7)', 'D:(A;ID;FA;;;SY)(A;ID;FA;;;BA)(A;ID;FA;;;OW)',
             'D:AI(A;ID;FA;;;SY)(A;ID;FA;;;BA)(A;ID;FA;;;OW)', True),
            ('DACL inchangée', 'D:AI(A;OICIID;FA;;;BA)', 'D:AI(A;OICIID;FA;;;BA)', True),
            ('DACL protégée, AI ajouté', 'D:P(A;;FA;;;BA)', 'D:PAI(A;;FA;;;BA)', True),
            ('entrée ajoutée', 'D:(A;ID;FA;;;BA)', 'D:AI(A;ID;FA;;;BA)(A;;FA;;;SY)', False),
            ('entrée retirée', 'D:(A;ID;FA;;;SY)(A;ID;FA;;;BA)', 'D:AI(A;ID;FA;;;BA)', False),
            ('entrées réordonnées', 'D:(A;ID;FA;;;SY)(A;ID;FA;;;BA)', 'D:AI(A;ID;FA;;;BA)(A;ID;FA;;;SY)', False),
            ('entrée héritée devenue explicite', 'D:(A;ID;FA;;;BA)', 'D:AI(A;;FA;;;BA)', False),
            ('droits d\'une entrée modifiés', 'D:(A;ID;FA;;;BA)', 'D:AI(A;ID;FR;;;BA)', False),
            ('protection ajoutée', 'D:(A;ID;FA;;;BA)', 'D:PAI(A;ID;FA;;;BA)', False),
            ('protection retirée', 'D:P(A;;FA;;;BA)', 'D:AI(A;;FA;;;BA)', False),
            ('autre drapeau ajouté (AR)', 'D:(A;ID;FA;;;BA)', 'D:ARAI(A;ID;FA;;;BA)', False),
            ('drapeau AI retiré', 'D:AI(A;ID;FA;;;BA)', 'D:(A;ID;FA;;;BA)', False),
            ('relecture non reconnue', 'D:(A;ID;FA;;;BA)', 'illisible (OSError)', False)):
        temoin(normalisation_conforme(avant, apres) is admis,
               f'normalisation des DACL : {libelle} → {"admis" if admis else "bloquant"}')

    racine = os.path.join(tmp, 'fixtures7')
    d, f = os.path.join(racine, 'captures'), os.path.join(racine, 'captures', 'a.png')
    os.makedirs(d, exist_ok=True)
    with open(f, 'w') as fd:
        fd.write('x')
    initial = {d: 'D:(A;OICIID;FA;;;SY)(A;OICIID;FA;;;BA)(A;OICIID;FA;;;OW)', f: 'D:(A;ID;FA;;;SY)(A;ID;FA;;;BA)(A;ID;FA;;;OW)'}
    refus = {d: 'D:AI(D;OICI;0x1200a9;;;S-1-5-21-1-2-3-500)(A;OICIID;FA;;;BA)', f: 'D:AI(D;ID;0x1200a9;;;S-1-5-21-1-2-3-500)'}

    def avec_ai(sddl):  # SetSecurityInfo simulé : la DACL écrite porte toujours AI
        tete, _, reste = sddl.partition('(')
        return sddl if 'AI' in tete else f'{tete}AI({reste}'

    def systeme(alterer=lambda p, sddl: sddl, autres=None):
        etat, ecritures = {**initial, **(autres or {})}, []

        def ecrire(p, sddl):
            ecritures.append(p)
            etat[p] = avec_ai(alterer(p, sddl))
        return etat, ecritures, ecrire, (lambda p, infos=0x4: etat[p])

    marque, faux = os.path.join(tmp, 'icacls7-appele'), os.path.join(tmp, 'faux-icacls7')
    with open(faux, 'w') as fd:
        fd.write(f'#!/bin/sh\ntouch {shlex.quote(marque)}\nexit 0\n')
    os.chmod(faux, 0o755)
    g = globals()
    anciens = {k: g[k] for k in ('lire_dacl', 'ecrire_dacl', 'lire_descripteur_diag', 'activer_privileges_sauvegarde')}

    def cycle(alterer=lambda p, sddl: sddl):  # appliquer (icacls simulé), refus simulé, lever → issue
        etat, ecritures, ecrire, lire = systeme(alterer)
        g.update(lire_dacl=lire, ecrire_dacl=ecrire, lire_descripteur_diag=(lambda p: 'simulé'),
                 activer_privileges_sauvegarde=(lambda: 'simulé'))
        if os.path.exists(marque):
            os.remove(marque)
        acl = RefusAcl(d, '(OI)(CI)(RX)', 'S-1-5-21-1-2-3-500', racine)
        acl.icacls = faux
        try:
            acl.appliquer()
            erreur = None
        except Exception as e:
            erreur = type(e).__name__
        icacls = os.path.exists(marque)
        if icacls:
            etat.update(refus)
        leve = acl.lever()
        return {'erreur': erreur, 'icacls': icacls, 'origine': dict(acl.origine), 'leve': leve, 'etat': dict(etat),
                'ecritures': list(ecritures), 'diag': '\n'.join(acl.diagnostics)}
    try:
        normal = cycle()
        entree = cycle(lambda p, sddl: sddl.replace('(A;ID;FA;;;SY)', '') if p == f else sddl)
        protection = cycle(lambda p, sddl: sddl.replace('D:', 'D:P', 1) if p == d else sddl)
    finally:
        g.update(anciens)
    attendu = {p: avec_ai(s) for p, s in initial.items()}
    temoin(normal['erreur'] is None and normal['icacls'] and normal['origine'] == attendu and normal['leve'] is True
           and normal['etat'] == attendu and normal['ecritures'][:2] == [d, f] and normal['diag'].count('descripteur normalisé') == 2
           and 'NON CONFORME' not in normal['diag'] and 'restauré à l\'identique' in normal['diag'],
           'ACL : SetSecurityInfo ajoute AI (recette nº 7) → DACL normalisées avant la sauvegarde, dossier d\'abord ; levée vérifiée à l\'identique')
    for libelle, issue in (('retire une entrée', entree), ('ajoute la protection', protection)):
        temoin(issue['erreur'] == 'ValueError' and not issue['icacls'] and issue['origine'] == {} and 'NON CONFORME' in issue['diag'],
               f'ACL : normalisation qui {libelle} → bloquante, refus jamais posé, aucune sauvegarde')

    # Sans normalisation, la comparaison stricte refuse la restauration : reproduction de la recette nº 7.
    etat, _, ecrire, lire = systeme()
    etat.update(refus)
    ok, lignes = restaurer_descripteurs(dict(initial), lire, ecrire, racine)
    temoin(ok is False and sum('non restauré' in x for x in lignes) == 2,
           'ACL : sauvegarde sans normalisation → restauration refusée par la comparaison stricte (recette nº 7 reproduite)')

    # Fonction de normalisation : dossiers d'abord quel que soit l'ordre donné ; objet hors des fixtures : rien n'écrit.
    etat, ecritures, ecrire, lire = systeme()
    try:
        normaliser_descripteurs([f, d], lire, ecrire, racine, [])
    except Exception as e:  # un plantage est un échec du témoin, jamais un arrêt de la suite
        ecritures.append(f'exception {type(e).__name__}')
    dehors = os.path.join(tmp, 'ailleurs', 'x')
    etat2, ecritures2, ecrire2, lire2 = systeme(autres={dehors: 'D:(A;;FA;;;BA)'})  # objet lisible : seul le contrôle l'arrête
    try:
        normaliser_descripteurs([d, dehors], lire2, ecrire2, racine, [])
        hors = 'accepté'
    except ValueError:
        hors = 'refusé'
    except Exception as e:  # un plantage est un échec du témoin, jamais un arrêt de la suite
        hors = f'exception {type(e).__name__}'
    temoin(ecritures == [d, f] and hors == 'refusé' and ecritures2 == [],
           f'ACL : normalisation, dossier avant son contenu ; objet hors des fixtures → refusé, rien n\'est écrit ({hors})')

    # Masquage : forme « /tmp/… » de Git Bash (cygpath -u), restée en clair dans la recette nº 7.
    variantes = variantes_tmp(r'C:\Users\RUNNER~1\AppData\Local\Temp\fontshift-temoins-61mul871')
    ligne = 'garde : ‹tmp›\\src 9 é contrôlé (copie inspectée), 2 fichier(s) validé(s) dans /tmp/fontshift-temoins-61mul871/valide 9'
    masque = masquer_tmp(ligne, variantes)
    temoin(masque.endswith('validé(s) dans ‹tmp›/valide 9') and 'fontshift-temoins' not in masque
           and masquer_tmp('/tmp/rec4/valide 9', variantes) == '/tmp/rec4/valide 9',
           f'masquage : forme « /tmp/fontshift-temoins-… » de Git Bash masquée ; autres chemins /tmp intacts ({masque[-40:]})')


def temoins_banc_a_vide(tmp):
    # Banc Windows à vide (lot 6B.2b, niveau 2) : job, rapport distinct, équivalence avec la recette native, verdict
    # sans succès par omission, processus du banc identifiés, pip check limité aux paquets épinglés.
    import fnmatch
    import yaml
    import banc_windows as b
    jobs = yaml.safe_load(open(os.path.join(RACINE, '.github', 'workflows', 'recette.yml'), encoding='utf-8'))['jobs']
    entrees = yaml.safe_load(open(os.path.join(RACINE, '.github', 'workflows', 'recette.yml'), encoding='utf-8'))[True]['workflow_dispatch']['inputs']
    jb, jw = jobs['banc-windows-a-vide'], jobs['windows']
    etapes = jb.get('steps', [])
    runs = [str(e.get('run', '')) for e in etapes]
    texte_jb = yaml.safe_dump(jb, width=1000, allow_unicode=True)
    interdits = [m for m in ('setup-node', 'npm ', 'rustup', 'compiler.sh', 'preparer.py --cle', 'download-artifact', 'actions/cache', 'secrets.',
                             'scenario_windows.py', 'TAURI_SIGNING_PRIVATE', 'permissions') if m in texte_jb]
    temoin(str(jb.get('if')) == "needs.plan.outputs.a_vide == 'true' && needs.prevalidation-windows.result == 'success'"
           and jb.get('needs') == ['plan', 'prevalidation-windows'] and jb.get('runs-on') == 'windows-2025' and not interdits
           and isinstance(jb.get('timeout-minutes'), int) and jb['timeout-minutes'] <= 45,
           f'banc à vide : après une prévalidation réussie, windows-2025, 45 min au plus ; ni compilation, ni clé, ni installeur, ni secret {interdits or ""}')

    def indice(motif):
        return next((i for i, r in enumerate(runs) if motif in r), -1)
    i_out, i_tls, i_banc, i_net, i_gar = (indice(m) for m in ('exigences-windows.txt', 'preparer.py --tls --contraintes-nom', 'banc_windows.py',
                                                              'nettoyage_windows.py', 'garde_artefact.sh'))
    co = next((e for e in etapes if 'actions/checkout' in str(e.get('uses', ''))), {})
    pip_w = next((r for r in (str(e.get('run', '')) for e in jw['steps']) if 'exigences-windows.txt' in r), None)
    bornes = all(isinstance(etapes[i].get('timeout-minutes'), int) and etapes[i]['timeout-minutes'] <= m
                 for i, m in ((i_out, 20), (i_tls, 2), (i_banc, 10), (i_net, 3), (i_gar, 5), (indice('--verifier-depot'), 2)) if i >= 0)
    temoin(-1 < i_out < i_tls < i_banc < i_net < i_gar and 'TAURI_SIGNING_' in runs[0] and runs[i_out] == pip_w and bornes
           and str(etapes[i_net].get('if')) == 'always()' and str(etapes[i_gar].get('if')) == 'always()'
           and co.get('with', {}).get('persist-credentials') is False and co.get('with', {}).get('sparse-checkout') == 'e2e/recette',
           'banc à vide : garde des variables d\'abord, outils identiques au job windows, autorité, banc, nettoyage et garde always() ; étapes bornées')
    depot = next((e for e in etapes if 'upload-artifact' in str(e.get('uses', ''))), {})
    i_dep, i_up = indice('--verifier-depot'), etapes.index(depot) if depot else -1
    valide = re.search(r'garde_artefact\.sh\s+"[^"]+"\s+"([^"]+)"', runs[i_gar] if i_gar >= 0 else '')
    temoin(i_gar < i_dep < i_up and etapes[i_banc].get('id') == 'banc' and str(etapes[i_dep].get('if')) == "always() && steps.banc.outcome == 'success'"
           and bool(valide) and runs[i_dep].strip() == f'python e2e/recette/banc_windows.py --verifier-depot "{valide.group(1)}"',
           'banc à vide : banc réussi → rapport exigé dans le dossier validé par le garde, avant le dépôt (étape always(), bornée)')
    motif_resume = next(e['with']['pattern'] for e in jobs['resume']['steps'] if 'download-artifact' in str(e.get('uses', '')))
    nom = depot.get('with', {}).get('name', '')
    temoin(nom == 'banc-windows-a-vide' and not fnmatch.fnmatch(nom, motif_resume) and 'banc-windows-a-vide' not in str(jobs['resume'].get('needs'))
           and 'ne valide pas la recette native' in str(jb.get('name')) and 'ne valide pas la recette native' in entrees['windows_a_vide']['description'],
           f'banc à vide : artefact « {nom} » jamais téléchargé par le résumé ({motif_resume}) ; « ne valide pas la recette native » (job, case)')

    # Rapport distinct : scénario inconnu du résumé, « recette-native » non couvert en premier ; refusé par resume.py.
    rec = os.path.join(tmp, 'banc')
    r = b.nouveau_rapport(os.path.join(rec, 'a', 'banc-windows-a-vide.json'))
    d = json.load(open(r.chemin, encoding='utf-8'))
    temoin(d['scenario'] == b.SCENARIO and b.SCENARIO not in SCENARIOS and d['controles'][0] == {
        'id': 'recette-native', 'statut': 'non couvert', 'libelle': b.NON_COUVERTS['recette-native'], 'detail': 'hors du périmètre du banc à vide'}
           and 'ne valide pas la recette native' in d['meta']['nature'] and set(('uac-dialogue', 'compte-standard', 'smartscreen-authenticode',
                                                                                   'windows-client')) <= set(b.NON_COUVERTS),
           'banc à vide : rapport vierge distinct (scénario inconnu du résumé, recette native non couverte, nature déclarée, limites natives)')
    for ident in b.CONTROLES:
        r.ajouter(ident, REUSSI, ident)
    r.terminer()
    os.makedirs(os.path.join(rec, 'b'))
    with open(os.path.join(rec, 'b', 'nsis.json'), 'w', encoding='utf-8') as f:
        json.dump(rapport('windows-nsis'), f, ensure_ascii=False)
    env = {k: v for k, v in os.environ.items() if k != 'GITHUB_STEP_SUMMARY'}
    code1, sortie1 = lancer([sys.executable, os.path.join(ICI, 'resume.py'), rec, '--attendus', 'windows-nsis'], env=env)
    code2, sortie2 = lancer([sys.executable, os.path.join(ICI, 'resume.py'), os.path.join(rec, 'a'), '--attendus', b.SCENARIO], env=env)
    temoin(code1 == 1 and 'rapport inattendu' in sortie1 and code2 == 1 and 'inconnus' in sortie2,
           'banc à vide : un rapport du banc entièrement réussi n\'est jamais compté par le résumé (inattendu parmi les recettes, inconnu seul)')

    # Équivalence avec la recette native : mêmes critères et même commande de tauri-driver (aucune dérive).
    textes = {f: open(os.path.join(ICI, f), encoding='utf-8').read() for f in ('banc_windows.py', 'scenario_windows.py', 'commun.py')}
    privilege = "ctx.get('eleve') and (ctx.get('EnableLUA') == 0 or ctx.get('ConsentPromptBehaviorAdmin') == 0)"
    contraintes = "'critical' in ca['controle_openssl'] and 'DNS:localhost' in ca['controle_openssl'] and 'IP:127.0.0.1' in ca['controle_openssl']"
    arguments = ("os.environ.get('TAURI_DRIVER', 'tauri-driver')", "'--port', str(port), '--native-port', str(port + 1)", "'--native-driver', natif")
    pilote = os.environ.get('TAURI_DRIVER', 'tauri-driver')
    temoin(all(x in textes['banc_windows.py'] and x in textes['scenario_windows.py'] for x in (privilege, contraintes))
           and all(x in textes['banc_windows.py'] and x in textes['commun.py'] for x in arguments) and 'port=4464' in textes['scenario_windows.py']
           and b.commande_pilote(b.PORT_PILOTE, 'natif.exe') == [pilote, '--port', '4464', '--native-port', '4465', '--native-driver', 'natif.exe'],
           'banc à vide : critères des privilèges et des contraintes de noms, commande et port de tauri-driver identiques à la recette native')

    # Verdict : chaque contrôle attendu présent une seule fois avec un statut admis ; jamais de succès par omission.
    complet = [{'id': i, 'statut': (NON_COUVERT if i in b.NON_COUVERTS else REUSSI), 'libelle': i} for i in b.STATUTS_ADMIS]
    def avec(**statuts):
        return [dict(c, statut=statuts.get(c['id'].replace('-', '_'), c['statut'])) for c in complet]
    sans = lambda i: [c for c in complet if c['id'] != i]  # noqa: E731
    for libelle, controles, attendu in (
            ('complet', complet, True),
            ('shell de session partiel (constat accepté au niveau 2)', avec(shell_session=PARTIEL), True),
            ('nettoyage final absent (succès par omission)', sans('nettoyage-final'), False),
            ('contrôle « recette-native » absent', sans('recette-native'), False),
            ('rapport sans aucun contrôle', [], False),
            ('contrôle en double', complet + [dict(complet[-1])], False),
            ('contrôle échoué', avec(selenium=ECHOUE), False),
            ('contrôle partiel hors shell', avec(observateur=PARTIEL), False),
            ('shell de session échoué', avec(shell_session=ECHOUE), False),
            ('recette native comptée réussie', avec(recette_native=REUSSI), False),
            ('limite déclarée comptée réussie', avec(windows_client=REUSSI), False),
            ('contrôle attendu non couvert', avec(tls_retrait=NON_COUVERT), False),
            ('statut inconnu', avec(registre='ok'), False),
            ('arrêt du banc (contrôle inattendu)', complet + [{'id': 'arret', 'statut': ECHOUE, 'libelle': 'arrêt'}], False),
            ('élément illisible', complet + ['x'], False)):
        ok, defauts = b.verdict(controles)
        temoin(ok is attendu, f'banc à vide, verdict : {libelle} → {"réussi" if attendu else "échoué"}' + (f' ({defauts[0][:60]})' if defauts else ''))
    attendus = ('environnement', 'privileges', 'shell-session', 'selenium', 'tauri-driver', 'webview2-pilote', 'pilotes-status', 'observateur',
                'registre', 'windows-installer', 'journalisation-msi', 'tls-negatif', 'tls-positif', 'tls-retrait', 'tls-apres-retrait',
                'nettoyage-apres-echec', 'nettoyage-final')
    banc = textes['banc_windows.py']
    temoin(b.CONTROLES == attendus and all(banc.count(f"controle(r, '{i}',") == 1 for i in attendus)
           and 'ok, defauts = verdict(r.data[\'controles\'])' in banc and '    resume_etape(r, ok, defauts)\n    sys.exit(0 if ok else 1)\n' in banc,
           'banc à vide : 17 contrôles attendus, chacun exécuté une fois ; code de sortie donné par le seul verdict')

    # Processus laissés par l'enfant interrompu : identité exigée (parent, date de création, exécutable), PID non suffisant.
    banc_pid, enfant = 100, 200
    tauri_exe, natif_exe = r'C:\Users\r\.cargo\bin\tauri-driver.exe', r'C:\outils\edgedriver-1\msedgedriver.exe'
    base = [releve(banc_pid, 1, 'python.exe', 900.0), releve(enfant, banc_pid, 'python.exe', 1000.0),
            releve(300, enfant, 'python.exe', 1001.0, cmd=r'python e2e\recette\serveur_https.py site srv.pem srv.key'),
            releve(400, enfant, 'tauri-driver.exe', 1002.0, exe=tauri_exe), releve(500, 400, 'msedgedriver.exe', 1003.0, exe=natif_exe)]
    def sauf(pid):
        return [h for h in base if h['pid'] != pid]
    tous = ['msedgedriver', 'serveur', 'tauri-driver']
    for libelle, hist, ecrits, roles, defaut in (
            ('PID du serveur seul écrit (enfant interrompu avant les autres)', base, {'serveur': 300}, tous, None),
            ('aucun PID écrit', base, {}, tous, None),
            ('casse et séparateurs de chemin différents', base, {}, tous, None),
            ('PID réutilisé (même parent, créé avant l\'enfant)', base + [releve(401, enfant, 'tauri-driver.exe', 990.0, exe=tauri_exe)], {}, tous, None),
            ('tauri-driver étranger (autre parent)', base + [releve(402, 999, 'tauri-driver.exe', 1005.0, exe=tauri_exe)], {}, tous, None),
            ('PID écrit étranger au rôle', base, {'serveur': 301}, tous, 'PID écrit pour serveur'),
            ('PID écrit d\'un tauri-driver étranger', base + [releve(402, 999, 'tauri-driver.exe', 1005.0, exe=tauri_exe)], {'tauri-driver': 402},
             tous, 'PID écrit pour tauri-driver'),
            ('msedgedriver d\'un autre exécutable', sauf(500) + [releve(500, 400, 'msedgedriver.exe', 1003.0, exe=r'C:\autre\msedgedriver.exe')], {},
             ['serveur', 'tauri-driver'], 'msedgedriver : 0'),
            ('tauri-driver d\'un autre exécutable', sauf(400) + [releve(400, enfant, 'tauri-driver.exe', 1002.0, exe=r'C:\autre\tauri-driver.exe')], {},
             ['serveur'], 'tauri-driver : 0'),
            ('deux serveurs candidats', base + [releve(301, enfant, 'python.exe', 1004.0, cmd='python serveur_https.py')], {},
             ['msedgedriver', 'tauri-driver'], 'serveur : 2'),
            ('enfant non lancé par le banc', [dict(h, ppid=1) if h['pid'] == enfant else h for h in base], {'serveur': 300}, [], 'enfant 200')):
        exe = tauri_exe.upper().replace('\\', '/') if libelle.startswith('casse') else tauri_exe
        identifies, defauts = b.processus_du_banc(hist, enfant, banc_pid, ecrits, exe, natif_exe)
        ok = sorted(identifies) == roles and (not defauts if defaut is None else any(defaut in x for x in defauts))
        ok = ok and all(identifies[r_]['pid'] == p for r_, p in (('serveur', 300), ('tauri-driver', 400), ('msedgedriver', 500)) if r_ in identifies)
        temoin(ok, f'banc à vide, processus du banc : {libelle} → {sorted(identifies) or "aucun"}' + (f' ; {defauts[0][:50]}' if defauts else ''))

    # Arrêt des processus de l'enfant : identité exacte revérifiée (PID, création, parent, nom, exécutable).
    ident = {'serveur': base[2], 'tauri-driver': base[3], 'msedgedriver': base[4]}
    for libelle, vivants, attendu in (
            ('identité identique', base, [('msedgedriver', 500), ('serveur', 300), ('tauri-driver', 400)]),
            ('casse et séparateurs de l\'exécutable différents', [dict(h, exe=str(h['exe'] or '').upper().replace('\\', '/')) for h in base],
             [('msedgedriver', 500), ('serveur', 300), ('tauri-driver', 400)]),
            ('PID réutilisé (création différente)', sauf(400) + [dict(base[3], debut=2000.0)], [('msedgedriver', 500), ('serveur', 300)]),
            ('parent différent', sauf(400) + [dict(base[3], ppid=1)], [('msedgedriver', 500), ('serveur', 300)]),
            ('exécutable différent', sauf(400) + [dict(base[3], exe=r'C:\autre\tauri-driver.exe')], [('msedgedriver', 500), ('serveur', 300)]),
            ('nom différent', sauf(400) + [dict(base[3], nom='autre.exe')], [('msedgedriver', 500), ('serveur', 300)]),
            ('processus terminés', [], [])):
        temoin(b.processus_a_arreter(vivants, ident) == attendu, f'banc à vide, arrêt : {libelle} → {[p for _, p in attendu] or "aucun"}')

    # Doubles d'exécution (observateur, sous-processus, outils Windows) : arrêt garanti, état conservé, relevé frais exigé.
    class ObsFactice:
        def __init__(self, hist, frais=True):
            self.hist, self.frais, self.morts = [dict(h) for h in hist], frais, set()

        def attendre_releve(self, delai=10):
            return self.frais

        def instantane(self):
            return [dict(h) for h in self.hist]

        def vivants(self, filtre):
            return [dict(h) for h in self.hist if h.get('fin') is None and (h['pid'], h['debut']) not in self.morts and filtre(h)]

    soi = os.getpid()
    vie = [releve(enfant, soi, 'python.exe', 1000.0, fin=1010.0), base[2], base[3], base[4]]
    import types
    g = vars(b)
    anciens = {k: g[k] for k in ('subprocess', 'w', 'politique_msi', 'port_ouvert', 'DELAI_RESIDUS')}

    nos = {(h['pid'], h['debut']) for h in base[2:5]}  # serveur, tauri-driver, msedgedriver de l'enfant (ports 8443 et 4464)

    def doubles(obs, run=None, autorites=('Cert:\\LocalMachine\\Root AB',), politique='voicewarmupx'):
        tues = []

        def tuer(pid, arbre=True):  # taskkill : le processus qui porte ce PID, et sa descendance avec /T
            tues.append(pid)
            cibles = {(h['pid'], h['debut']) for h in obs.hist if h['pid'] == pid and h.get('fin') is None}
            while arbre:
                fils = {(h['pid'], h['debut']) for h in obs.hist if h.get('fin') is None and any(h['ppid'] == c[0] for c in cibles)} - cibles
                if not fils:
                    break
                cibles |= fils
            obs.morts |= cibles

        def vivant(cle):
            return any((h['pid'], h['debut']) == cle and h.get('fin') is None and cle not in obs.morts for h in obs.hist)

        class Enfant:
            pid = enfant

            def wait(self, delai=None):
                return 3

            def kill(self):
                pass
        g.update(subprocess=types.SimpleNamespace(Popen=lambda *a, **k: Enfant(), run=run, TimeoutExpired=subprocess.TimeoutExpired,
                                                  STDOUT=subprocess.STDOUT, DEVNULL=subprocess.DEVNULL),
                 w=types.SimpleNamespace(tuer=tuer, autorites_presentes=lambda: list(autorites) if not tues else [], decoder=w.decoder,
                                         PILOTES=w.PILOTES, politique_journal_msi=lambda activer: None, retirer_autorites=lambda: []),
                 politique_msi=lambda: {'valeur': politique if not tues else None}, port_ouvert=lambda port: any(vivant(c) for c in nos),
                 DELAI_RESIDUS=0.2)
        return tues

    def lever(exc):
        def run(*a, **k):
            raise exc
        return run
    rec = os.path.join(tmp, 'banc-doubles')
    os.makedirs(os.path.join(rec, 'journaux', 'banc'))
    try:
        for libelle, run in (('nettoyage_windows.py réussi', lambda *a, **k: types.SimpleNamespace(returncode=0, stdout=b'autorite de recette : absente')),
                             ('nettoyage_windows.py hors délai', lever(subprocess.TimeoutExpired('nettoyage_windows.py', 120))),
                             ('nettoyage_windows.py non lancé (OSError)', lever(OSError('lancement impossible'))),
                             ('nettoyage_windows.py en échec (code 1)', lambda *a, **k: types.SimpleNamespace(returncode=1, stdout=b'::error::autorite')),
                             ('sortie du nettoyage illisible (exception)', lambda *a, **k: types.SimpleNamespace(returncode=0, stdout=b'\xff\xfe\xfa'))):
            obs = ObsFactice(vie)
            tues = doubles(obs, run)
            etat = {'obs': obs, 'exe_tauri': tauri_exe, 'pilote': {'chemin': natif_exe}, 't_debut': 0}
            try:
                statut, detail = b.nettoyage_apres_echec(etat, rec)
            except Exception as e:  # noqa: BLE001
                statut, detail = 'exception', type(e).__name__
            attendu = 'exception' if 'exception' in libelle else REUSSI if 'réussi' in libelle else ECHOUE
            marque = {'nettoyage_windows.py réussi': 'nettoyage_windows.py : 0 ', 'nettoyage_windows.py hors délai': 'nettoyage_windows.py : TimeoutExpired', 'nettoyage_windows.py non lancé (OSError)':
                      'nettoyage_windows.py : OSError', 'nettoyage_windows.py en échec (code 1)': 'nettoyage_windows.py : 1 '}.get(libelle, 'RuntimeError')
            ok = (sorted(tues) == [300, 400, 500] and sorted(etat['enfant']['identifies']) == ['msedgedriver', 'serveur', 'tauri-driver']
                  and statut == attendu and marque in detail)
            temoin(ok, f'banc à vide, échec provoqué : {libelle} → processus de l\'enfant arrêtés {sorted(tues)}, état conservé, {statut}')

        # Nettoyage final : processus de l'enfant encore vivants arrêtés après revérification ; PID réutilisé épargné ;
        # absence de résidus conclue seulement sur un relevé frais.
        identifies = {'serveur': base[2], 'tauri-driver': base[3], 'msedgedriver': base[4]}
        cas_final = (
            ('processus de l\'enfant encore vivants', vie, True, True, REUSSI, [300, 400, 500]),
            ('PID réutilisé par un processus étranger', [dict(base[2], fin=1500.0), dict(base[3], fin=1500.0), dict(base[4], fin=1500.0),
                                                          releve(300, 1, 'python.exe', 2000.0, exe=r'C:\autre\python.exe')], True, True, REUSSI, []),
            ('identification manquée, refaite avant l\'arrêt', vie, True, 'manquee', REUSSI, [300, 400, 500]),
            ('relevé périmé (enfant connu)', vie, False, True, ECHOUE, []),
            ('relevé périmé, aucun enfant', [], False, False, ECHOUE, []))
        for libelle, hist, frais, avec_enfant, attendu, attendus_tues in cas_final:
            obs = ObsFactice(hist, frais)
            tues = doubles(obs, politique=None)
            etat = {'obs': obs, 't_debut': 999.0}
            if avec_enfant:
                etat['enfant'] = {'pid': enfant, 'fichier': os.path.join(rec, 'absent.txt'),
                                  'identifies': {} if avec_enfant == 'manquee' else dict(identifies)}
                etat.update(exe_tauri=tauri_exe, pilote={'chemin': natif_exe})
            statut, detail = b.nettoyage_final(etat)
            ok = statut == attendu and sorted(tues) == attendus_tues and (frais or 'relevé récent et valide' in detail)
            temoin(ok, f'banc à vide, nettoyage final : {libelle} → {statut}, arrêtés {sorted(tues) or "aucun"}')

        # Arrêt un par un : relevé frais et identité revérifiés avant chaque arrêt ; identification partielle refaite,
        # identités établies conservées, défauts d'identification rapportés.
        class ObsChangeante(ObsFactice):  # au 3e relevé, le serveur se termine et son PID est repris par un processus étranger
            def __init__(self, hist):
                super().__init__(hist)
                self.appels = 0

            def attendre_releve(self, delai=10):
                self.appels += 1
                if self.appels == 3:
                    self.hist = [dict(h, fin=1500.0) if h['pid'] == 300 else h for h in self.hist]
                    self.hist.append(releve(300, 1, 'python.exe', 3000.0, exe=r'C:\autre\python.exe'))
                return True
        complets = {'serveur': base[2], 'tauri-driver': base[3], 'msedgedriver': base[4]}
        autre_serveur = releve(301, enfant, 'python.exe', 1001.5, cmd='python serveur_https.py site srv.pem srv.key')
        cas_arret = (
            ('PID repris entre deux arrêts (revérification avant chaque arrêt)', ObsChangeante(vie), dict(complets), [400, 500], False),
            ('identification partielle refaite (serveur seul établi)', ObsFactice(vie), {'serveur': base[2]}, [300, 400, 500], False),
            ('identité établie conservée malgré une identification divergente',
             ObsFactice([vie[0], autre_serveur, base[3], base[4]]), {'serveur': base[2]}, [400, 500], 'identification divergente'),
            ('défaut d\'identification rapporté (pilote d\'un autre exécutable)',
             ObsFactice(vie[:3] + [dict(base[4], exe=r'C:\autre\msedgedriver.exe')]), {'serveur': base[2]}, [300, 400], 'msedgedriver : 0'))
        for libelle, obs, etablies, attendus_tues, defaut in cas_arret:
            tues = doubles(obs)
            etat = {'obs': obs, 'exe_tauri': tauri_exe, 'pilote': {'chemin': natif_exe},
                    'enfant': {'pid': enfant, 'fichier': os.path.join(rec, 'absent.txt'), 'identifies': etablies}}
            arretes, defauts = b.arreter_enfant(etat)
            conserve = all(b.cle_processus(etat['enfant']['identifies'][r_]) == b.cle_processus(h) for r_, h in etablies.items())
            ok = (sorted(tues) == attendus_tues and sorted(p for _, p in arretes) == attendus_tues and conserve
                  and (not defauts if defaut is False else any(defaut in x for x in defauts)))
            temoin(ok, f'banc à vide, arrêt de l\'enfant : {libelle} → arrêtés {sorted(tues)}' + (f' ; {defauts[0][:50]}' if defauts else ''))

        # Observateur : fin des pilotes conclue seulement sur un relevé frais.
        for libelle, frais, attendu in (('relevé frais', True, REUSSI), ('relevé périmé', False, ECHOUE)):
            hist = [releve(410, soi, 'tauri-driver.exe', 1002.0, exe=tauri_exe), releve(510, 410, 'msedgedriver.exe', 1003.0, exe=natif_exe)]
            obs = ObsFactice(hist, frais)
            tues = doubles(obs)
            etat = {'obs': obs, 'proc_pilote': types.SimpleNamespace(pid=410), 'exe_tauri': tauri_exe, 'pilote': {'chemin': natif_exe}, 't_pilote': 1000.0}
            obs.illisibles = obs.releves = obs.erreurs = 0
            statut, detail = b.observateur(etat)
            temoin(statut == attendu, f'banc à vide, observateur : fin des pilotes sur {libelle} → {statut}')
    finally:
        g.update(anciens)

    # Relevé frais exigé avant toute conclusion d'absence (attente bornée).
    for libelle, frais, hist, attendu in (('relevé frais, aucun résidu', True, [], ([], True)),
                                          ('relevé périmé, aucun résidu visible', False, [], ([], False)),
                                          ('relevé frais, résidu', True, [base[3]], (1, True))):
        restants, f = b.residus_observes(ObsFactice(hist, frais), lambda h: True, delai=0.1)
        temoin((len(restants) if isinstance(attendu[0], int) else restants) == attendu[0] and f is attendu[1],
               f'banc à vide, résidus : {libelle} → absence {"conclue" if not restants and f else "non conclue"}')

    # Rapport du banc exigé dans le dossier validé destiné au dépôt.
    def depot(nom, modifier=None, contenu=None):
        d = os.path.join(tmp, 'depots', nom)
        os.makedirs(os.path.join(d, 'rapports'))
        if contenu is not None:
            with open(os.path.join(d, 'rapports', f'{b.SCENARIO}.json'), 'w', encoding='utf-8') as f:
                f.write(contenu)
        elif modifier is not None:
            rr = b.nouveau_rapport(os.path.join(d, 'rapports', f'{b.SCENARIO}.json'))
            for ident in b.CONTROLES:
                rr.ajouter(ident, REUSSI, ident)
            rr.terminer()
            rr.preuve('verdict', {'reussi': b.verdict(rr.data['controles'])[0]})
            modifier(rr.data)
            rr._ecrire()
        return d
    for libelle, d, attendu in (
            ('rapport réussi présent', depot('ok', lambda x: None), True),
            ('rapport absent', depot('absent'), False),
            ('rapport illisible', depot('illisible', contenu='{ tronqué'), False),
            ('autre scénario', depot('autre', lambda x: x.update(scenario='windows-nsis')), False),
            ('marqueur de fin absent', depot('sans-fin', lambda x: x.pop('fin')), False),
            ('verdict enregistré échoué', depot('verdict', lambda x: x['preuves'].update(verdict={'reussi': False})), False),
            ('verdict enregistré réussi, contrôle manquant', depot('manquant', lambda x: x.update(controles=x['controles'][:-1])), False)):
        ok, cause = b.rapport_depose(d)
        temoin(ok is attendu, f'banc à vide, rapport déposé : {libelle} → {"accepté" if attendu else "refusé"} ({cause[:60]})')
    codes = [lancer([sys.executable, os.path.join(ICI, 'banc_windows.py'), '--verifier-depot', d])[0]
             for d in (os.path.join(tmp, 'depots', 'ok'), os.path.join(tmp, 'depots', 'absent'))]
    temoin(codes == [0, 1], f'banc à vide : --verifier-depot → code 0 si le rapport réussi est déposé, 1 sinon {codes}')

    # pip check : seuls les constats des paquets épinglés sont bloquants ; tout constat illisible l'est aussi.
    epingles = b.epingles(open(os.path.join(ICI, 'exigences-windows.txt'), encoding='utf-8').read())
    temoin(len(epingles) == 17 and epingles.get('selenium') == '4.54.0' and epingles.get('trio-websocket') == '0.12.2'
           and epingles.get('typing-extensions') == '4.16.0', f'banc à vide : {len(epingles)} paquets épinglés lus (noms normalisés)')
    noms = set(epingles)
    for libelle, code, sortie, bloquants, etrangers in (
            ('aucun constat', 0, 'No broken requirements found.\n', 0, 0),
            ('dépendance épinglée absente', 1, 'selenium 4.54.0 requires trio, which is not installed.\n', 1, 0),
            ('version épinglée incompatible (casse et tiret bas)', 1, 'Trio_Websocket 0.12.2 has requirement wsproto>=0.14, but you have wsproto 0.1.\n', 1, 0),
            ('paquet préinstallé étranger aux exigences', 1, 'azure-cli 2.0 requires foo, which is not installed.\n', 0, 1),
            ('épinglé et étranger', 1, 'azure-cli 2.0 requires foo, which is not installed.\nurllib3 2.8.0 is not supported on this platform.\n', 1, 1),
            ('ligne non reconnue', 1, 'Traceback (most recent call last):\n', 1, 0),
            ('code 1 sans constat', 1, '', 1, 0),
            ('code inattendu', 2, 'ERROR: unknown\n', 1, 0),
            ('code 0, sortie inattendue', 0, 'selenium 4.54.0 requires trio, which is not installed.\n', 1, 0)):
        bl, et = b.constats_pip_check(code, sortie, noms)
        temoin((len(bl) >= 1) == (bloquants >= 1) and len(et) == etrangers,
               f'banc à vide, pip check : {libelle} → {len(bl)} bloquant(s), {len(et)} étranger(s) signalé(s)')


def temoins_recette9(tmp):
    # Recette nº 9 (banc à vide). Scripts PowerShell envoyés par contexte_privileges() et produits_msi(), capturés ;
    # contrôles privileges et windows-installer du banc, éprouvés sur doubles.
    import banc_windows as b
    pris = []
    ancien = w.powershell_json
    w.powershell_json = lambda script, env=None, delai=120: pris.append(script) or []
    try:
        w.contexte_privileges()
        w.produits_msi('{00000000-0000-0000-0000-000000000000}')
    finally:
        w.powershell_json = ancien
    ctx, msi = pris
    temoin(re.search(r'(?<![$\\\w])whoami(?![\w.])', ctx) is None and "$whoami = Join-Path $env:SystemRoot 'System32\\whoami.exe'" in ctx
           and '& $whoami /groups /fo csv /nh' in ctx and 'if ($LASTEXITCODE -ne 0) { throw' in ctx,
           'privilèges : whoami du système par son chemin absolu (jamais celui de PATH), code de sortie contrôlé, sortie CSV')
    temoin('IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)' in ctx
           and "$eleve = $admin -and $integrite.Count -eq 1 -and @('S-1-16-12288', 'S-1-16-16384') -contains $integrite[0]" in ctx
           and 'administrateur=[bool]$admin' in ctx and "integrite=($integrite -join ',')" in ctx,
           'privilèges : élevé = Administrateurs actifs dans le jeton effectif ET intégrité élevée ou système ; les deux relevés au contexte')
    nul, boucle = msi.find('if ($null -eq $l) { throw'), msi.find('foreach ($c in $l) {')
    temoin("& $get 'RelatedProducts'" not in msi and -1 < nul
           and "$l = $i.GetType().InvokeMember('RelatedProducts', 'GetProperty', $null, $i, @($env:RECETTE_CODE))" in msi,
           'Windows Installer : collection RelatedProducts affectée directement (jamais déroulée), collection absente = erreur')
    temoin(-1 < nul < boucle and re.search(r"'(Count|Item)'", msi) is None,
           'Windows Installer : StringList parcourue par For Each après vérification de son existence, ni Count ni Item (Microsoft)')

    # Contrôle privileges du banc : critère inchangé (équivalence avec la recette native), relevés du jeton au détail.
    base = {'compte': 'runner\\admin', 'eleve': True, 'EnableLUA': 1, 'ConsentPromptBehaviorAdmin': 0, 'session': 2,
            'administrateur': True, 'integrite': 'S-1-16-12288', 'FilterAdministratorToken': None}
    ancien_ctx, vus = w.contexte_privileges, []
    try:
        for c in (base, dict(base, eleve=False, administrateur=False, integrite='S-1-16-8192')):
            w.contexte_privileges = lambda c=c: dict(c)
            vus.append(b.privileges({}))
    except Exception as e:  # noqa: BLE001 — témoin en échec, jamais un arrêt des témoins
        vus.append((None, f'{type(e).__name__} : {e}'))
    finally:
        w.contexte_privileges = ancien_ctx
    (s1, d1), (s2, d2) = (vus + [(None, '')] * 2)[:2]
    temoin(s1 == REUSSI and s2 == ECHOUE and 'Administrateurs actifs True, intégrité S-1-16-12288' in d1
           and 'FilterAdministratorToken None' in d1 and 'Administrateurs actifs False, intégrité S-1-16-8192' in d2,
           'banc, privileges : verdict inchangé ; Administrateurs actifs, intégrité et FilterAdministratorToken au détail')

    # Contrôle windows-installer du banc : première erreur du positif conservée ; négatif évalué indépendamment.
    racine, produit, amont = os.path.join(tmp, 'recette9'), '{11111111-1111-1111-1111-111111111111}', '{22222222-2222-2222-2222-222222222222}'
    os.makedirs(os.path.join(racine, 'Installer'))
    for n in ('a.msi', 'b.msi'):
        open(os.path.join(racine, 'Installer', n), 'w').close()

    def installer(positif_en_erreur, negatif_en_erreur):
        def propriete(p, nom):
            if positif_en_erreur or p.endswith('a.msi'):
                raise RuntimeError(f'PowerShell (1) : lecture de {os.path.basename(p)} impossible')
            return produit if nom == 'ProductCode' else amont

        def produits(code):
            if code == amont:
                return [{'code': produit}]
            if negatif_en_erreur:
                raise RuntimeError('PowerShell (1) : InvokeMethodOnNull sur le GUID inconnu')
            return []
        doubles = {'racine_systeme': lambda: racine, 'propriete_msi': propriete, 'etat_produit_msi': lambda c: 5 if c == produit else -1,
                   'produits_msi': produits, 'journal_msi': lambda t: []}
        anciens = {k: getattr(w, k) for k in doubles}
        for k, v in doubles.items():
            setattr(w, k, v)
        try:
            return b.windows_installer({'t_debut': 0})
        except Exception as e:  # noqa: BLE001 — exception propagée : le témoin échoue
            return None, f'{type(e).__name__} : {e}'
        finally:
            for k, v in anciens.items():
                setattr(w, k, v)
    (sa, da), (sc, dc), (sb, db) = installer(False, False), installer(True, False), installer(False, True)
    premiere = 'première erreur : a.msi : RuntimeError : PowerShell (1) : lecture de a.msi impossible'
    temoin(sa == REUSSI and produit in da and 'paquets illisibles 1, ' + premiere in da and 'ProductState -1, RelatedProducts []' in da
           and sc == ECHOUE and 'aucun paquet en cache exploitable parmi 2' in dc and 'paquets illisibles 2, ' + premiere in dc
           and 'ProductState -1, RelatedProducts []' in dc,
           'banc, windows-installer : première erreur des tentatives positives conservée au détail, négatif toujours évalué')
    temoin(sb == ECHOUE and produit in db and 'ProductState 5' in db and 'InvokeMethodOnNull sur le GUID inconnu' in db,
           'banc, windows-installer : erreur du négatif = échec du contrôle, sans masquer le résultat du positif')


def temoins_recette11(tmp):
    # Recette nº 11 (NSIS) : session WebDriver non créée. Pilote arrête tauri-driver sans jamais masquer l'erreur de
    # session ; le scénario Windows consigne ses preuves (terminaison des pilotes, processus, WebView2, profil,
    # DevToolsActivePort, requêtes). Recette nº 12 : mode d'attachement (application lancée par le banc avec le seul
    # commutateur de débogage de l'hôte, session sur debuggerAddress), profil réel sans surcharge (B4).
    import signal
    import time
    import types
    import commun as c
    import scenario_windows as sw
    base = os.path.join(tmp, 'recette11')
    os.makedirs(base)
    faux = os.path.join(base, 'tauri-driver')
    with open(faux, 'w') as f:
        f.write('#!/bin/sh\nexec sleep 30\n')
    os.chmod(faux, 0o755)
    erreur = "session not created: DevToolsActivePort file doesn't exist"
    sessions, crees = [], []

    class Options:
        def __init__(self):
            self.capacites = {}

        def set_capability(self, k, v):
            self.capacites[k] = v

    class Session:
        quittee = False

        def quit(self):
            self.quittee = True

    def remote(command_executor, options):
        sessions.append(options.capacites)
        if remote.echec:
            raise RuntimeError(erreur)
        return Session()
    modules = {'selenium': types.ModuleType('selenium'), 'selenium.webdriver': types.SimpleNamespace(Remote=remote),
               'selenium.webdriver.common': types.ModuleType('o'), 'selenium.webdriver.common.options': types.SimpleNamespace(ArgOptions=Options),
               'selenium.webdriver.remote': types.ModuleType('r'),
               'selenium.webdriver.remote.file_detector': types.SimpleNamespace(UselessFileDetector=object)}
    modules['selenium'].webdriver = modules['selenium.webdriver']
    vrai_popen, vrai_attendre, vrai_arret = subprocess.Popen, c.attendre, getattr(c.Pilote, 'arreter_driver', None)

    class Enregistre(vrai_popen):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            crees.append(self)

    def retablir_arret():
        if vrai_arret is not None:
            c.Pilote.arreter_driver = vrai_arret
        elif 'arreter_driver' in vars(c.Pilote):
            del c.Pilote.arreter_driver

    class Increvable:
        # Processus qui survit à terminate() comme à kill() : terminaison jamais confirmée.
        appels = []

        def __init__(self, *a, **k):
            self.pid, self.returncode = 999999, None

        def terminate(self):
            Increvable.appels.append('terminate')

        def kill(self):
            Increvable.appels.append('kill')

        def wait(self, timeout=None):
            raise subprocess.TimeoutExpired('tauri-driver', timeout)

        def poll(self):
            return None

    def arret_en_echec(pilote):
        if vrai_arret:
            vrai_arret(pilote)
        raise OSError('arrêt impossible')
    anciens = {k: sys.modules.get(k) for k in modules}
    ancien_driver = os.environ.get('TAURI_DRIVER')
    resultats = {}
    try:
        sys.modules.update(modules)
        os.environ['TAURI_DRIVER'] = faux
        subprocess.Popen, c.attendre = Enregistre, lambda fn, delai, pas=0.25: True
        remote.echec = True
        try:
            c.Pilote('app.exe', dict(os.environ), os.path.join(base, 'driver-1.log'), port=4464, natif='natif.exe')
        except RuntimeError as e:
            resultats['echec'] = (str(e), crees[-1].poll(), getattr(e, '__notes__', []))
        subprocess.Popen = Increvable
        try:
            c.Pilote('app.exe', dict(os.environ), os.path.join(base, 'driver-4.log'), port=4464, natif='natif.exe')
        except RuntimeError as e:
            resultats['increvable'] = (str(e), getattr(e, '__notes__', []), Increvable.appels)
        subprocess.Popen = Enregistre
        c.Pilote.arreter_driver = arret_en_echec
        try:
            c.Pilote('app.exe', dict(os.environ), os.path.join(base, 'driver-2.log'), port=4464, adresse_debogage='127.0.0.1:9223')
        except RuntimeError as e:
            resultats['arret'] = (str(e), getattr(e, '__notes__', []))
        retablir_arret()
        remote.echec = False
        p = c.Pilote('app.exe', dict(os.environ), os.path.join(base, 'driver-3.log'), port=4464, natif='natif.exe')
        vivant = p.proc.poll() is None
        p.fermer()
        resultats['succes'] = (vivant, p.d.quittee, p.proc.poll())
    except Exception as e:  # noqa: BLE001 — témoin en échec, jamais un arrêt des témoins
        resultats['exception'] = f'{type(e).__name__} : {e}'
    finally:
        subprocess.Popen, c.attendre = vrai_popen, vrai_attendre
        retablir_arret()
        for k, v in anciens.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
        if ancien_driver is None:
            os.environ.pop('TAURI_DRIVER', None)
        else:
            os.environ['TAURI_DRIVER'] = ancien_driver
        for x in crees:
            if x.poll() is None:
                x.kill()
                x.wait()
    # Terminaison confirmée après kill() : processus réel qui ignore SIGTERM (terminate sans effet).
    rebelle = None
    try:
        rebelle = vrai_popen([sys.executable, '-c', "import signal, sys, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
                              "print('pret', flush=True); time.sleep(60)"], stdout=subprocess.PIPE)
        pret = rebelle.stdout.readline().strip() == b'pret'
        faux_pilote = object.__new__(c.Pilote)
        faux_pilote.proc = rebelle
        resultats['kill'] = (pret, c.Pilote.arreter_driver(faux_pilote), rebelle.returncode)
    except Exception as e:  # noqa: BLE001 — témoin en échec, jamais un arrêt des témoins
        resultats['kill'] = (False, f'{type(e).__name__} : {e}', None)
    finally:
        if rebelle is not None and rebelle.poll() is None:
            rebelle.kill()
            rebelle.wait()
        if rebelle is not None:
            rebelle.stdout.close()
    echec, arret, succes = resultats.get('echec'), resultats.get('arret'), resultats.get('succes')
    increvable, tue = resultats.get('increvable'), resultats.get('kill')
    temoin(echec is not None and echec[0] == erreur and echec[1] is not None and echec[2] == [],
           f"Pilote : session non créée → tauri-driver réellement arrêté, erreur de session propagée intacte {resultats.get('exception', '')}")
    temoin(tue is not None and tue[0] and tue[1] is None and tue[2] == -signal.SIGKILL
           and increvable is not None and increvable[0] == erreur and increvable[2] == ['terminate', 'kill']
           and increvable[1] == ['tauri-driver (pid 999999) toujours actif 5 s après kill()'],
           'Pilote : terminaison de tauri-driver confirmée après kill() (code de retour relu) ; survie signalée en note, erreur intacte')
    e_note = RuntimeError('session')
    e_note.add_note('arrêt impossible')
    textes = {f: open(os.path.join(ICI, f), encoding='utf-8').read() for f in ('scenario_windows.py', 'scenario_deb.py', 'scenario_appimage.py')}
    texte_erreur = getattr(c, 'texte_erreur', None)
    temoin(texte_erreur is not None and texte_erreur(e_note) == 'RuntimeError : session [note : arrêt impossible]'
           and texte_erreur(ValueError('v')) == 'ValueError : v'
           and '        erreur = texte_erreur(e)\n' in textes['scenario_windows.py'] and '        erreur = texte_erreur(e)\n' in textes['scenario_appimage.py']
           and '        code_erreur = texte_erreur(e)\n' in textes['scenario_deb.py'],
           'rapports : notes d\'exception (nettoyage en échec) restituées avec le message dans l\'arrêt de chaque scénario')
    temoin(arret is not None and arret[0] == erreur and arret[1] == ["arrêt de tauri-driver en échec : OSError : arrêt impossible"],
           'Pilote : arrêt de tauri-driver lui-même en échec → joint en note, l\'erreur de session reste celle qui est propagée')
    temoin(len(sessions) == 4 and all(sessions[i] == {'tauri:options': {'application': 'app.exe'}, 'browserName': 'wry'} for i in (0, 1, 3))
           and sessions[2] == {'browserName': 'webview2', 'ms:edgeOptions': {'debuggerAddress': '127.0.0.1:9223'}}
           and succes is not None and succes[0] and succes[1] and succes[2] is not None,
           'Pilote : capacités inchangées hors attachement (Linux) ; attachement : moteur webview2 et debuggerAddress seuls ; fermer() inchangé')

    # Scénario Windows : profil réel imposé à chaque session (B4) ; preuves d'une session non créée.
    class Rapport:
        def __init__(self):
            self.preuves = {}

        def preuve(self, cle, valeur):
            self.preuves[cle] = valeur

    class Obs:
        def __init__(self, historique, panne=False, frais=True):
            self.historique, self.panne, self.frais = historique, panne, frais

        def attendre_releve(self, delai=10):
            if self.panne:
                raise RuntimeError('observateur arrêté')
            return self.frais

        def instantane(self):
            return [dict(h) for h in self.historique]

        def vivants(self, filtre):
            return [h for h in self.instantane() if h['fin'] is None and filtre(h)]
    t = time.time()
    hist = [{'pid': 1, 'ppid': 0, 'nom': 'fontshift.exe', 'exe': 'C:\\Fontshift\\fontshift.exe', 'cmd': 'ancien', 'debut': t - 100, 'fin': t - 50},
            {'pid': 2, 'ppid': 123, 'nom': 'tauri-driver.exe', 'exe': 'td', 'cmd': 'tauri-driver --port 4464', 'debut': t + 1, 'fin': t + 62},
            {'pid': 3, 'ppid': 2, 'nom': 'msedgedriver.exe', 'exe': 'md', 'cmd': 'msedgedriver --port=4465', 'debut': t + 1, 'fin': t + 62},
            {'pid': 4, 'ppid': 3, 'nom': 'fontshift.exe', 'exe': 'C:\\Fontshift\\fontshift.exe', 'cmd': 'fontshift.exe', 'debut': t + 2, 'fin': t + 61},
            {'pid': 5, 'ppid': 4, 'nom': 'msedgewebview2.exe', 'exe': 'wv', 'cmd': 'msedgewebview2.exe --user-data-dir=x', 'debut': t + 3, 'fin': t + 61},
            {'pid': 6, 'ppid': 0, 'nom': 'explorer.exe', 'exe': 'ex', 'cmd': 'explorer.exe', 'debut': t - 900, 'fin': None},
            {'pid': 7, 'ppid': 6, 'nom': 'msedgewebview2.exe', 'exe': 'autre', 'cmd': 'msedgewebview2.exe --autre-application', 'debut': t + 3, 'fin': None}]
    reste = hist[:2] + [dict(hist[2], fin=None)] + hist[3:]
    local = os.path.join(base, 'Local')
    profil = os.path.join(local, 'app.fontshift.converter', 'EBWebView')
    os.makedirs(profil)
    port = os.path.join(profil, 'DevToolsActivePort')
    with open(port, 'w') as f:
        f.write('51234\n/devtools/browser/x\n')
    os.utime(port, (t - 1000, t - 1000))  # écrit avant la demande de session
    demandes, lancements, trace, controles = [], [], [], []
    etat = {'occupe': False, 'reponse': {'Browser': 'Edg/157.0.4341.60'}}
    env_banc = {'PATH': 'chemins du banc'}

    def scenario(obs):
        sc = object.__new__(sw.ScenarioWindows)
        sc.sessions, sc.exe, sc.env, sc.rec, sc.fmt, sc.nom_exe = 0, 'C:\\Fontshift\\fontshift.exe', env_banc, base, 'nsis', 'fontshift.exe'
        sc.pilote, sc.pids_banc, sc.rapport, sc.obs = {'chemin': 'natif.exe'}, {123}, Rapport(), obs
        sc.lances = []
        sc.controle_debogage = lambda app, reponse: trace.append('controle') or controles.append((sc, app, reponse))  # éprouvé à part
        trace.clear()
        try:
            sc.lancer()
            return sc, None, list(trace)
        except RuntimeError as e:
            return sc, str(e), list(trace)

    def pilote_en_echec(*a, **k):
        trace.append('pilote')
        demandes.append(k)
        e = RuntimeError(erreur)
        e.add_note('tauri-driver (pid 9) toujours actif 5 s après kill()')
        raise e

    def lancement(args, env=None, **k):
        trace.append('lancement')
        lancements.append((list(args), env))
        return types.SimpleNamespace(pid=40 + len(lancements), poll=lambda: None)
    anciens_sw = {k: getattr(sw, k, None) for k in ('Pilote', 'journal_serveur', 'attendre', 'port_ouvert', 'version_debogage', 'subprocess')}
    ancien_local = os.environ.get('LOCALAPPDATA')
    sw.Pilote, sw.journal_serveur = pilote_en_echec, lambda rec: ['/updates/latest.json']
    sw.attendre = lambda fn, delai, pas=0.25: fn() or None  # une seule évaluation : relevé frais compris
    sw.port_ouvert = lambda port: trace.append(f'port {port}') or (etat['occupe'].pop(0) if isinstance(etat['occupe'], list) else etat['occupe'])

    def attendre_repetee(fn, delai, pas=0.25):  # trois évaluations : libération du port observée à la deuxième
        for _ in range(3):
            v = fn()
            if v:
                return v
        return None
    sw.version_debogage = lambda port: trace.append(f'version {port}') or etat['reponse']
    sw.subprocess = types.SimpleNamespace(Popen=lancement, DEVNULL=subprocess.DEVNULL)
    os.environ['LOCALAPPDATA'] = local
    try:
        sc1, e1, t1 = scenario(Obs(hist))
        sc2, e2, _ = scenario(Obs(hist, panne=True))
        os.remove(port)
        sc3, e3, _ = scenario(Obs(reste))
        sc4, e4, _ = scenario(Obs(hist, frais=False))
        etat['occupe'] = True
        sc5, e5, t5 = scenario(Obs(hist))
        etat.update(occupe=False, reponse=None)
        sc6, e6, t6 = scenario(Obs(hist))
        etat.update(occupe=[True, False], reponse={'Browser': 'Edg/157.0.4341.60'})  # B relancée tient encore le port
        sw.attendre = attendre_repetee
        sc7, e7, t7 = scenario(Obs(hist))
    except Exception as e:  # noqa: BLE001 — témoin en échec, jamais un arrêt des témoins
        sc1 = sc2 = sc3 = sc4 = sc5 = sc6 = types.SimpleNamespace(rapport=Rapport(), pids_banc=None)
        e1 = e2 = e3 = e4 = e5 = e6 = e7 = f'{type(e).__name__} : {e}'
        t1 = t5 = t6 = t7 = []
    finally:
        for k, v in anciens_sw.items():
            if v is None:
                delattr(sw, k)
            else:
                setattr(sw, k, v)
        if ancien_local is None:
            os.environ.pop('LOCALAPPDATA', None)
        else:
            os.environ['LOCALAPPDATA'] = ancien_local
    pr1, pr2, pr3, pr4 = (x.rapport.preuves.get('session-1-non-creee', {}) for x in (sc1, sc2, sc3, sc4))
    pr5, pr6 = (x.rapport.preuves.get('session-1-non-creee', {}) for x in (sc5, sc6))
    # Fonctions réelles (sans doubles) : port local ouvert ou non, /json/version lu en direct même avec un mandataire.
    import http.server
    import socket
    import threading

    class Version(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            corps = b'{"Browser": "Edg/157.0.4341.60"}' if self.path == '/json/version' else b'{'
            self.send_response(200)
            self.end_headers()
            self.wfile.write(corps)

        def log_message(self, *a):
            pass
    serveur = http.server.HTTPServer(('127.0.0.1', 0), Version)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    with socket.socket() as libre:
        libre.bind(('127.0.0.1', 0))
        ferme = libre.getsockname()[1]
    anciens_mandataires = {k: os.environ.pop(k, None) for k in ('http_proxy', 'HTTP_PROXY', 'no_proxy', 'NO_PROXY')}
    os.environ['http_proxy'] = f'http://127.0.0.1:{ferme}'  # mandataire injoignable : seule une lecture directe aboutit
    try:
        reel = (sw.port_ouvert(serveur.server_port), sw.port_ouvert(ferme), sw.version_debogage(serveur.server_port), sw.version_debogage(ferme))
    except Exception as e:  # noqa: BLE001
        reel = (f'{type(e).__name__} : {e}',)
    finally:
        serveur.shutdown()
        serveur.server_close()
        os.environ.pop('http_proxy', None)
        for k, v in anciens_mandataires.items():
            if v is not None:
                os.environ[k] = v
    ok = reel == (True, False, {'Browser': 'Edg/157.0.4341.60'}, None)
    temoin(ok, 'port de débogage : occupation lue sur 127.0.0.1 ; /json/version lu en direct (aucun mandataire), None si fermé'
           + ('' if ok else f' — obtenu {reel!r}'))
    attendu = os.path.join(local, 'app.fontshift.converter')
    commande = ['C:\\Fontshift\\fontshift.exe', '--edge-webview-switches=--remote-debugging-port=9223']
    temoin(len(demandes) == 5 and all(d.get('adresse_debogage') == '127.0.0.1:9223' and 'options_webview' not in d for d in demandes)
           and len(lancements) == 6 and all(a == commande and env is env_banc for a, env in lancements)
           and not any(k.upper().startswith('WEBVIEW2_') for k in env_banc) and t1 == ['port 9223', 'lancement', 'version 9223', 'controle', 'pilote']
           and len(controles) == 5 and all(c[0].lances == [c[1]] and c[1].pid > 40 and c[2] == {'Browser': 'Edg/157.0.4341.60'} for c in controles)
           and str(pr1.get('profil_application', '')).startswith(os.path.join(attendu, 'EBWebView')),
           'scénario Windows : application lancée par le banc avec le seul commutateur de débogage de l\'hôte (référence conservée), port attendu, '
           'réponse contrôlée, session attachée, profil réel')
    temoin(e5 == "port de débogage 9223 toujours occupé 15 s avant le lancement de l'application" and t5 == ['port 9223']
           and str(pr5.get('erreur_session', '')).endswith('toujours occupé 15 s avant le lancement de l\'application')
           and e6 == 'port de débogage 9223 non ouvert par WebView2 en 60 s (--edge-webview-switches=--remote-debugging-port=9223)'
           and t6 == ['port 9223', 'lancement', 'version 9223'] and 'non ouvert par WebView2' in str(pr6.get('erreur_session', '')),
           'scénario Windows : port resté occupé (rien lancé) ou jamais ouvert (aucune session demandée) → échec explicite, preuves consignées')
    temoin(e7 == erreur and t7 == ['port 9223', 'port 9223', 'lancement', 'version 9223', 'controle', 'pilote'],
           'scénario Windows : port encore tenu (B relancée par l\'installeur avec les arguments de A) → libération attendue avant le lancement')
    proc1 = {x['pid']: x for x in pr1.get('processus', [])}
    temoin(e1 == erreur and sc1.pids_banc == {123} and sorted(proc1) == [2, 3, 4, 5, 7] and pr1.get('releve_frais') is True
           and pr1.get('pilotes_termines') is True and pr3.get('pilotes_termines') is False and e3 == erreur
           and pr4.get('releve_frais') is False and pr4.get('pilotes_termines') is False and e4 == erreur
           and pr1.get('erreur_session') == f'RuntimeError : {erreur} [note : tauri-driver (pid 9) toujours actif 5 s après kill()]'
           and pr1.get('requetes_serveur') == ['/updates/latest.json'],
           'scénario Windows : session non créée → erreur et notes, terminaison des pilotes sur relevé frais, processus depuis la demande, requêtes')
    temoin(all(proc1.get(i, {}).get('rattache_au_banc') is True for i in (2, 3, 4, 5)) and proc1.get(5, {}).get('cmd') == 'msedgewebview2.exe --user-data-dir=x'
           and proc1.get(7, {}).get('rattache_au_banc') is False and proc1.get(7, {}).get('cmd') is None and proc1.get(7, {}).get('exe') is None,
           'scénario Windows : processus rattachés au banc par leur chaîne de parents ; exécutable et ligne de commande des seuls processus du banc')
    d1, d3 = pr1.get('devtools_active_port') or {}, pr3.get('devtools_active_port') or {}
    reserve = "après l'arrêt des pilotes ; une absence ne prouve pas que le fichier n'a jamais existé"
    temoin(d1.get('present') is True and d1.get('contenu') == '51234\n/devtools/browser/x\n' and d1.get('ecrit_depuis_la_demande') is False
           and d1.get('moment') == reserve and d1.get('chemin') == port
           and d3.get('present') is False and d3.get('moment') == reserve and 'contenu' not in d3 and 'ecrit_depuis_la_demande' not in d3,
           'scénario Windows : DevToolsActivePort relevé après l\'arrêt des pilotes, absence non probante ; présent : contenu et date relative à la demande')
    temoin(e2 == erreur and pr2.get('erreur_releve') == 'RuntimeError : observateur arrêté' and 'processus' not in pr2,
           'scénario Windows : relevé des preuves en échec → consigné, erreur de session intacte (jamais masquée)')
    texte = open(os.path.join(ICI, 'scenario_windows.py'), encoding='utf-8').read()
    configurations = [open(os.path.join(RACINE, 'src-tauri', 'tauri.conf.json'), encoding='utf-8').read(),
                      open(os.path.join(ICI, 'preparer.py'), encoding='utf-8').read()]
    temoin(not any(m in t for t in configurations for m in ('remote-debugging', 'edge-webview-switches', 'additionalBrowserArgs'))
           and "ARGUMENT_DEBOGAGE = f'--edge-webview-switches=--remote-debugging-port={PORT_DEBOGAGE}'" in texte,
           'débogage limité au banc : ni la configuration de l\'application ni celle des compilations de recette n\'ouvrent de port')
    temoin("sc.obs = w.Observateur([sc.nom_exe, 'msiexec.exe', 'explorer.exe', WEBVIEW2, *w.PILOTES])" in texte
           and "WEBVIEW2 = 'msedgewebview2.exe'" in texte,
           'scénario Windows : processus de WebView2 observés (ligne de commande : dossier de données, port de débogage)')

    # Recette nº 12, ajustements : réponse /json/version validée et attribuée à l'instance lancée par le banc ; écoute
    # limitée à la boucle locale ; fermeture du port relue en fin de scénario, succès ou échec.
    nav = [{'pid': 41, 'ppid': 40, 'nom': 'msedgewebview2.exe', 'cmd': 'msedgewebview2.exe --remote-debugging-port=9223 --user-data-dir=x', 'debut': t, 'fin': None},
           {'pid': 50, 'ppid': 6, 'nom': 'msedgewebview2.exe', 'cmd': 'msedgewebview2.exe --autre-application', 'debut': t, 'fin': None},
           {'pid': 60, 'ppid': 40, 'nom': 'python.exe', 'cmd': 'python.exe', 'debut': t, 'fin': None},
           {'pid': 70, 'ppid': 40, 'nom': 'msedgewebview2.exe', 'cmd': 'msedgewebview2.exe', 'debut': t - 5, 'fin': t - 1}]
    valide = {'Browser': 'Edg/157.0.4341.60', 'webSocketDebuggerUrl': 'ws://127.0.0.1:9223/devtools/browser/0f1e2d3c'}
    locale = [{'adresse': '127.0.0.1', 'pid': 41}]
    anciens = {k: getattr(sw, k, None) for k in ('ecoutes', 'attendre', 'port_ouvert', 'w')}

    def controle(reponse, ecoute, obs=None, active=True):
        sc = object.__new__(sw.ScenarioWindows)
        sc.sessions, sc.pilote, sc.rapport, sc.obs = 1, {'version': '157.0.4341.60'}, Rapport(), obs or Obs(nav)
        sw.ecoutes = lambda port: [dict(x) for x in ecoute] if port == 9223 else []
        app = types.SimpleNamespace(pid=40, poll=lambda: None if active else 0)
        try:
            return sc.controle_debogage(app, reponse), None, sc.rapport.preuves.get('session-1-debogage')
        except RuntimeError as e:
            return None, str(e), sc.rapport.preuves.get('session-1-debogage')
    tues = []
    try:
        ok_c = controle(valide, locale)
        reponses = [controle(dict(valide, Browser='Edg/156.0.4341.60'), locale), controle({'webSocketDebuggerUrl': valide['webSocketDebuggerUrl']}, locale),
                    controle(dict(valide, webSocketDebuggerUrl='ws://0.0.0.0:9223/devtools/browser/0f1e2d3c'), locale),
                    controle(dict(valide, webSocketDebuggerUrl=''), locale), controle(['Edg/157.0.4341.60'], locale)]
        ecoutes_c = [controle(valide, [{'adresse': '0.0.0.0', 'pid': 41}]), controle(valide, locale + [{'adresse': '::', 'pid': 41}]),
                     controle(valide, []), controle(valide, locale + [{'adresse': '::1', 'pid': 50}])]
        attributions = [controle(valide, [{'adresse': '127.0.0.1', 'pid': 50}]), controle(valide, [{'adresse': '127.0.0.1', 'pid': 60}]),
                        controle(valide, [{'adresse': '127.0.0.1', 'pid': 70}]), controle(valide, locale, active=False),
                        controle(valide, locale, obs=Obs(nav, frais=False))]
        # Fin de scénario : applications lancées encore actives arrêtées (arbre), absence de toute écoute relue (IPv4 et
        # IPv6) ; un relevé en échec ne vaut jamais absence. La sonde IPv4 seule conclurait ici à tort à la fermeture.
        sw.w = types.SimpleNamespace(tuer=lambda pid, arbre=True: tues.append((pid, arbre)))
        sw.attendre = lambda fn, delai, pas=0.25: fn() or None
        sw.port_ouvert = lambda port: False

        def releve_en_echec(port):
            raise RuntimeError('PowerShell (1) : Get-NetTCPConnection indisponible')
        fin = []
        for lances, releve in (([types.SimpleNamespace(pid=40, poll=lambda: None), types.SimpleNamespace(pid=44, poll=lambda: 0)], lambda port: []),
                               ([types.SimpleNamespace(pid=45, poll=lambda: None)], lambda port: [{'adresse': '::1', 'pid': 99}]),
                               ([], releve_en_echec)):
            sc = object.__new__(sw.ScenarioWindows)
            sc.lances = lances
            sw.ecoutes = releve
            fin.append(sc.fermer_debogage())
        # Relevé réel des écoutes (sortie PowerShell simulée) : forme validée, échec jamais pris pour une absence.
        scripts = []

        def sortie(texte):
            def executer(script, env=None, delai=120):
                scripts.append((script, env))
                if isinstance(texte, Exception):
                    raise texte
                return texte
            return executer
        releves = []
        for brut in ('[]\r\n', '[{"adresse":"::1","pid":41},{"adresse":"127.0.0.1","pid":41}]', '', '{"adresse":"::1","pid":41}',
                     '[{"adresse":"::1","pid":"41"}]', '[{"adresse":"","pid":41}]', RuntimeError('PowerShell (1) : CIM')):
            sw.w = types.SimpleNamespace(powershell=sortie(brut))
            try:
                releves.append(anciens['ecoutes'](9223))
            except (ValueError, RuntimeError) as e:  # ValueError comprend l'erreur de décodage JSON
                releves.append('ValueError' if isinstance(e, ValueError) else type(e).__name__)
    except Exception as e:  # noqa: BLE001 — témoin en échec, jamais un arrêt des témoins
        ok_c, reponses, ecoutes_c, attributions, fin, releves, scripts = (None, f'{type(e).__name__} : {e}', None), [], [], [], [], [], []
    finally:
        for k, v in anciens.items():
            if v is None:
                delattr(sw, k)
            else:
                setattr(sw, k, v)
    attendue = {'application': 40, 'conforme': True, 'navigateur': 'Edg/157.0.4341.60', 'moteur_attendu': '157.0.4341.60', 'point_acces_local': True,
                'ecoutes': locale, 'releve_frais': True, 'proprietaire': {'pid': 41, 'ppid': 40, 'nom': 'msedgewebview2.exe'},
                'commutateur_navigateur': True, 'application_active': True}
    temoin(ok_c[0] == attendue and ok_c[1] is None and ok_c[2] == attendue and '0f1e2d3c' not in json.dumps(ok_c[2]),
           'port de débogage : réponse valide (moteur = pilote, point d\'accès local), écoute locale du navigateur WebView2 enfant de '
           'l\'application lancée → preuve consignée, sans l\'identifiant du point d\'accès')
    echecs = lambda cas, debut: (len(cas) > 0 and all(c[0] is None and str(c[1]).startswith(debut) and (c[2] or {}).get('conforme') is False  # noqa: E731
                                                      and (c[2] or {}).get('erreur') == f'RuntimeError : {c[1]}' and '0f1e2d3c' not in str(c) for c in cas))
    temoin(len(reponses) == 5 and echecs(reponses[:2] + reponses[4:], '/json/version : moteur') and 'pilote 157.0.4341.60' in str(reponses[0][1])
           and echecs(reponses[2:4], "/json/version : point d'accès hors de 127.0.0.1:9223") and 'ws://0.0.0.0:9223' in str(reponses[2][1]),
           'port de débogage : moteur ≠ pilote (ou absent), point d\'accès hors de 127.0.0.1:9223 → échec explicite avant WebDriver, preuve consignée')
    temoin(len(ecoutes_c) == 4 and echecs(ecoutes_c[:3], 'port 9223 : écoute absente ou hors de la boucle locale')
           and echecs(ecoutes_c[3:], 'port 9223 : plusieurs processus à l\'écoute'),
           'port de débogage : écoute hors de la boucle locale, absente ou partagée → échec explicite avant WebDriver')
    temoin(len(attributions) == 5 and echecs(attributions, 'port 9223 non attribué au navigateur WebView2 de l\'application lancée par le banc (pid 40)')
           and attributions[0][2].get('proprietaire') == {'pid': 50, 'ppid': 6, 'nom': 'msedgewebview2.exe'}
           and attributions[3][2].get('application_active') is False and attributions[4][2].get('releve_frais') is False,
           'port de débogage : écoute d\'un autre processus, application arrêtée ou relevé non frais → non attribuée, échec explicite')
    fin_scenario = texte[texte.find('        if sc and sc.obs:'):]
    temoin(fin == [(True, '2 lancement(s) par le banc, 1 application(s) encore active(s) arrêtée(s) ; port 9223 : aucune écoute TCP (IPv4 et IPv6)'),
                   (False, "1 lancement(s) par le banc, 1 application(s) encore active(s) arrêtée(s) ; port 9223 : encore à l'écoute 15 s après : "
                           "[{'adresse': '::1', 'pid': 99}]"),
                   (False, '0 lancement(s) par le banc, 0 application(s) encore active(s) arrêtée(s) ; port 9223 : relevé des écoutes impossible, '
                           'fermeture non confirmée (RuntimeError : PowerShell (1) : Get-NetTCPConnection indisponible)')]
           and tues == [(40, True), (45, True)] and 'port-debogage-ferme' in c.PARCOURS_WINDOWS
           and -1 < fin_scenario.find('                sc.tuer_application()\n            finally:\n')
           < fin_scenario.find('ferme, detail = sc.fermer_debogage()') < fin_scenario.find("r.verifier('port-debogage-ferme', ferme,")
           < fin_scenario.find('sc.obs.arreter()'),
           'fin de scénario (succès ou échec, y compris avant WebDriver) : applications lancées encore actives arrêtées, absence d\'écoute '
           'relue en IPv4 et IPv6 (écoute ::1 seule → non fermé), relevé en échec → fermeture non confirmée, contrôle obligatoire')
    script = scripts[0][0] if scripts else ''
    temoin(releves == [[], [{'adresse': '::1', 'pid': 41}, {'adresse': '127.0.0.1', 'pid': 41}], 'ValueError', 'ValueError', 'ValueError',
                       'ValueError', 'RuntimeError']
           and len(scripts) == 7 and all(x == (script, {'RECETTE_PORT': '9223'}) for x in scripts)
           and 'Get-NetTCPConnection -State Listen -ErrorAction Stop | Where-Object { $_.LocalPort -eq [int]$env:RECETTE_PORT }' in script
           and 'SilentlyContinue' not in script and '-LocalPort' not in script,
           'écoutes du port : toutes les écoutes de la machine (IPv4 et IPv6) filtrées sur le port, cmdlet en erreur ou sortie vide ou '
           'invalide → erreur, jamais une absence')


# --- 8. gardes sous Windows -------------------------------------------------------------------------------------
# Recette nº 4 : le runner GitHub exécute les jobs sous un compte administrateur, jeton élevé (UAC actif, élévation
# sans invite : recette nº 9). Le runtime MSYS2 de Git Bash active SeBackupPrivilege et SeRestorePrivilege au
# démarrage de chaque processus et ouvre fichiers et dossiers avec FILE_OPEN_FOR_BACKUP_INTENT : grep, find et cp y
# lisent à travers toute ACL, et le PowerShell lancé par le garde hérite de ce jeton. Une ACL de refus n'y rend donc
# rien illisible pour le garde (comme root sous Linux). Lectures impossibles éprouvées ici :
# - ACL de refus, garde lancé sans ces deux privilèges (retirés du jeton : l'équivalent du compte nobody sous Linux) ;
# - verrou exclusif (aucun partage), qu'aucun privilège ne lève, garde lancé exactement comme dans le workflow.
# Chaque cas relève sa précondition par les lecteurs du garde : lisible avant, illisible pendant, lisible après.
PRIVILEGES_SAUVEGARDE = ('SeBackupPrivilege', 'SeRestorePrivilege')
IMBRIQUE = 'FONTSHIFT_TEMOINS_IMBRIQUES'  # posée par main() : un témoin ne relance jamais une suite de témoins
REFUS_GARDE = '::error::garde : dépôt refusé'
CONTEXTES = {'workflow': 'garde lancé comme dans le workflow (privilèges de sauvegarde actifs sous Git Bash)',
             'sans-sauvegarde': 'garde lancé sans SeBackupPrivilege ni SeRestorePrivilege'}
NIVEAUX = {'S-1-16-4096': 'bas', 'S-1-16-8192': 'moyen', 'S-1-16-8448': 'moyen+', 'S-1-16-12288': 'élevé',
           'S-1-16-16384': 'système'}


DELAI_MAX = 3600  # secondes, borne du lanceur
MARGE = 15        # l'appelant attend le délai du lanceur plus cette marge : le lanceur s'interrompt le premier


def prefixe(contexte, delai):
    """Commande à placer devant le garde et les sondes selon le contexte (KeyError si contexte inconnu). Sans
    sauvegarde : lanceur borné à delai secondes ; l'appelant borne son attente à delai + MARGE."""
    return {'workflow': [],
            'sans-sauvegarde': [sys.executable, os.path.abspath(__file__), '--sans-sauvegarde', f'--delai={delai}']}[contexte]


def sid_masque(texte):
    """SID de compte local ou de domaine : identifiant de la machine masqué, RID conservé."""
    return re.sub(r'S-1-5-21(?:-\d+){3}', 'S-1-5-21-‹masqué›', texte)


MOTIF_TMP = re.compile(r"(?:[A-Za-z]:|/[A-Za-z](?=/)|/tmp(?=/))(?:[\\/]{1,2}[^\\/'\"\n]*?)*?[\\/]{1,2}fontshift-temoins-[A-Za-z0-9_]+")


def variantes_tmp(*formes):
    """Formes du dossier temporaire des témoins (telle quelle, longue, courte 8.3) déclinées en séparateurs « \\ »,
    « \\\\ » (citation de find), « / » et en forme MSYS « /c/… » ; les plus longues d'abord."""
    variantes = set()
    for forme in formes:
        if not forme:
            continue
        base = forme.rstrip('\\/').replace('/', '\\')
        variantes |= {base, base.replace('\\', '/'), base.replace('\\', '\\\\')}
        if re.match(r'[A-Za-z]:\\', base):
            variantes.add('/' + base[0].lower() + base[2:].replace('\\', '/'))
    return sorted(variantes, key=len, reverse=True)


def masquer_tmp(texte, variantes):
    """Dossier temporaire des témoins abrégé en ‹tmp› : variantes exactes (dont le nom court du dossier lui-même),
    puis tout préfixe de chemin menant au dossier unique « fontshift-temoins-… » (lecteur, forme MSYS « /c/… », ou
    « /tmp/… » de Git Bash, que donne cygpath -u : recette nº 7)."""
    for variante in variantes:
        texte = texte.replace(variante, '‹tmp›')
    return MOTIF_TMP.sub('‹tmp›', texte)


def formes_windows(chemin):
    """Formes longue et courte (8.3) de chemin sous Windows ; (None, None) ailleurs ou en cas d'échec."""
    try:
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL('kernel32', use_last_error=True)
        formes = []
        for fonction in (k32.GetLongPathNameW, k32.GetShortPathNameW):
            fonction.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
            fonction.restype = wintypes.DWORD
            tampon = ctypes.create_unicode_buffer(1024)
            n = fonction(chemin, tampon, 1024)
            formes.append(tampon.value if 0 < n < 1024 else None)
        return tuple(formes)
    except Exception:
        return None, None


def diagnostic(texte):
    """Texte de diagnostic masqué : matière de clé (masquer.py) et identifiant de machine des SID."""
    return sid_masque(masquer(texte)[0])


def privileges(sortie):
    """Sortie (octets) de « whoami /priv /fo csv /nh » → {privilège : état écrit par Windows}."""
    etats = {}
    for champs in csv.reader(sortie.decode('ascii', 'backslashreplace').splitlines()):
        if len(champs) >= 3:
            etats[champs[0]] = champs[2]
    return etats


def sid_utilisateur(sortie):
    """Sortie (octets) de « whoami /user /fo csv /nh » → SID du compte du jeton ; ValueError sinon."""
    trouves = re.findall(rb'S-1-5-[0-9-]+', sortie)
    if len(trouves) != 1:
        raise ValueError(f'SID du compte : {len(trouves)} valeur(s) au lieu d\'une')
    return trouves[0].decode('ascii')


def identite(sortie_user, sortie_groupes):
    """Résumé masqué de l'identité effective : SID (RID seul), groupe Administrateurs, niveau d'intégrité."""
    admins, niveau = 'absent du jeton', 'inconnu'
    for champs in csv.reader(sortie_groupes.decode('ascii', 'backslashreplace').splitlines()):
        if len(champs) >= 4 and champs[2] == 'S-1-5-32-544':
            admins = champs[3] or 'sans attribut'
        elif len(champs) >= 3 and champs[2] in NIVEAUX:
            niveau = f'{NIVEAUX[champs[2]]} ({champs[2]})'
    return f'compte {sid_masque(sid_utilisateur(sortie_user))} ; Administrateurs : {admins} ; intégrité : {niveau}'


def resume_sonde(lisible, erreurs):
    if not lisible:
        return 'non relevé' + (f' ({erreurs["sonde"]})' if 'sonde' in erreurs else '')
    return ', '.join(f'{k} ' + ('lisible' if v is True else 'illisible' if v is False else 'indéterminé')
                     + (f' ({erreurs[k]})' if k in erreurs else '') for k, v in lisible.items())


def refus_effectif(code, sortie, motif):
    """Refus prononcé par le garde lui-même et attribuable : code 1 (entier, jamais booléen), refus final et motif du
    cas dans sa sortie. Un délai dépassé (None), une erreur du lanceur (125) ou un arrêt du script n'en sont pas."""
    return type(code) is int and code == 1 and bool(motif) and REFUS_GARDE in (sortie or '') and motif in sortie


def verdict_cas(accepte, code, sortie, valide, motif=None, conserve=False):
    """Verdict d'un cas du garde sous Windows. Validation : code 0 et fichier conservé sous son nom. Refus : refus
    effectif et attribuable (refus_effectif) et dossier validé absent ; aucune autre issue n'est un refus."""
    if accepte:
        return type(code) is int and code == 0 and conserve
    return refus_effectif(code, sortie, motif) and not valide


def verdict_illisible(avant, pendant, code, sortie, valide, motif):
    """Verdict du refus d'un chemin illisible. avant / pendant : {lecteur du garde : True, False ou None
    (indéterminé)}. Distingue la préparation du témoin d'une défaillance du garde ; jamais de réussite sans
    précondition établie (lisible avant, illisible pendant pour chaque lecteur) ni refus attribuable."""
    if not avant or not all(v is True for v in avant.values()):
        return False, 'sonde inopérante : chemin non lisible avant la restriction'
    if set(pendant) != set(avant):
        return False, 'préparation : précondition non relevée'
    encore = [k for k, v in pendant.items() if v is not False]
    if encore:
        lisibles = [k for k in encore if pendant[k] is True]
        inconnus = [k for k in encore if pendant[k] is not True]
        return False, ('préparation : précondition non établie (' + ' ; '.join(
            x for x in (lisibles and 'encore lisible : ' + ', '.join(lisibles), inconnus and 'indéterminé : ' + ', '.join(inconnus)) if x)
            + ')')
    if code == 0 or valide:
        return False, f'défaillance du garde : chemin illisible accepté (code {code}, dossier validé ' \
                      f'{"présent" if valide else "absent"})'
    if not refus_effectif(code, sortie, motif):
        return False, f'garde : refus (code {code}) non attribuable à la lecture impossible'
    return True, f'refus attribuable à la lecture impossible (code {code})'


def verdict_verrou_lecture(avant, pendant, code, sortie, valide, motif, identique):
    """Verdict d'un fichier verrouillé en lecture seule (aucun partage). Le verrou doit arrêter le lecteur natif
    (PowerShell). Si la lecture est réellement impossible pour tous les lecteurs du garde, le refus attribuable est
    exigé (verdict_illisible, jamais assoupli). Si Git Bash lit malgré le verrou (privilège de sauvegarde sur le
    runner), le garde peut valider, mais seulement une copie identique octet pour octet à la source, ou refuser de
    façon attribuable ; l'acceptation n'est jamais imposée."""
    if not avant or not all(v is True for v in avant.values()):
        return False, 'sonde inopérante : chemin non lisible avant la restriction'
    if set(pendant) != set(avant):
        return False, 'préparation : précondition non relevée'
    if pendant.get('powershell') is not False:
        return False, 'préparation : verrou sans effet établi pour le lecteur natif (PowerShell)'
    if all(v is False for v in pendant.values()):
        return verdict_illisible(avant, pendant, code, sortie, valide, motif)
    if pendant.get('git-bash') is not True:
        return False, 'préparation : lecture par Git Bash indéterminée'
    if valide or code == 0:
        if type(code) is int and code == 0 and valide and identique is True:
            return True, 'lu par le garde malgré le verrou (privilège de sauvegarde) : copie validée identique octet pour octet'
        return False, f'défaillance du garde : validation sans copie identique à la source (code {code}, identique : {identique})'
    if refus_effectif(code, sortie, motif):
        return True, f'refus attribuable à la lecture (code {code})'
    return False, f'garde : refus (code {code}) non attribuable à la lecture'


def eprouver_illisible(libelle, restriction, sonder, garde, valide, motif, diag, identique=None):
    """Déroulé d'un cas de lecture impossible, indépendant du système (éprouvé sous Linux avec des doubles).
    restriction : appliquer(), lever() → bool, sans_sauvegarde, et facultativement lecture_toleree (verrou en
    lecture : voir verdict_verrou_lecture) et diagnostics (lignes affichées après la levée) ; sonder(contexte) →
    ({lecteur : lisible}, {lecteur : erreur}) ; garde(contexte) → (code, sortie) ; valide() → dossier validé présent ;
    identique() → copie déposée identique à la source (True, False ou None).
    Renvoie [(réussi, libellé)] : issue du garde, puis levée de la restriction (toujours tentée, en finally)."""
    contexte = 'sans-sauvegarde' if restriction.sans_sauvegarde else 'workflow'
    autre = 'workflow' if contexte != 'workflow' else 'sans-sauvegarde'
    tolere = getattr(restriction, 'lecture_toleree', False) is True

    def relever(c):  # sonde en erreur : relevé vide, qui ne peut établir aucune précondition
        try:
            return sonder(c)
        except Exception as e:
            return {}, {'sonde': type(e).__name__}

    avant, e_avant = relever(contexte)
    pendant, e_pendant, temoin_autre, code, sortie, erreur, leve = {}, {}, None, None, '', None, False
    try:
        restriction.appliquer()
        pendant, e_pendant = relever(contexte)
        temoin_autre = relever(autre)  # diagnostic : le même chemin dans l'autre contexte de privilèges
        code, sortie = garde(contexte)
    except Exception as e:  # préparation ou exécution impossible : jamais une réussite
        erreur = type(e).__name__
    finally:
        try:
            leve = restriction.lever() is True
        except Exception:
            leve = False
    apres, e_apres = relever(contexte)
    present = valide()
    if erreur:
        ok, cause = False, f'préparation ou exécution impossible ({erreur})'
    elif tolere:
        try:
            pareil = identique() if identique else None
        except Exception:
            pareil = None
        ok, cause = verdict_verrou_lecture(avant, pendant, code, sortie, present, motif, pareil)
    else:
        ok, cause = verdict_illisible(avant, pendant, code, sortie, present, motif)
    diag(f'{libelle} : {CONTEXTES[contexte]}')
    diag(f'  précondition avant : {resume_sonde(avant, e_avant)}')
    diag(f'  précondition pendant : {resume_sonde(pendant, e_pendant)}')
    if temoin_autre:
        diag(f'  même chemin, {CONTEXTES[autre]} : {resume_sonde(*temoin_autre)}')
    diag(f'  garde : code {code}, dossier validé {"présent" if present else "absent"}')
    for ligne in (sortie or '').splitlines()[:20]:
        diag('  | ' + ligne)
    for ligne in list(getattr(restriction, 'diagnostics', None) or [])[:40]:
        diag('  ' + str(ligne))
    diag(f'  levée de la restriction : {"réussie" if leve else "en échec"} ; après : {resume_sonde(apres, e_apres)}')
    retabli = leve and bool(apres) and set(apres) == set(avant) and all(v is True for v in apres.values())
    attendu = 'refus attribuable, ou copie validée identique octet pour octet' if tolere else 'refusé, dossier validé absent'
    return [(ok, f'garde (Windows) : {libelle} → {attendu} ({cause})'),
            (retabli, f'garde (Windows) : {libelle} → restriction levée (finally), chemin de nouveau lisible')]


def retirer_privileges_sauvegarde():
    """Retire SeBackupPrivilege et SeRestorePrivilege du jeton de ce processus : définitif pour lui et ses enfants
    (le runtime MSYS2 ne peut plus les activer). OSError en cas d'échec."""
    ajuster_privileges_sauvegarde(0x00000004)  # SE_PRIVILEGE_REMOVED


def activer_privileges_sauvegarde():
    """Active SeBackupPrivilege et SeRestorePrivilege dans le jeton de ce processus (les témoins) s'il les porte, pour
    lire et restaurer les descripteurs sans dépendre de l'héritage depuis Git Bash. → état lisible, pour diagnostic."""
    absents = ajuster_privileges_sauvegarde(0x00000002)  # SE_PRIVILEGE_ENABLED
    return ', '.join(f'{p} {"absent du jeton" if p in absents else "activé"}' for p in PRIVILEGES_SAUVEGARDE)


def ajuster_privileges_sauvegarde(attribut):
    """Applique attribut (retrait ou activation) aux deux privilèges de sauvegarde du jeton de ce processus.
    → privilèges absents du jeton (code 1300). OSError pour toute autre erreur."""
    import ctypes
    from ctypes import wintypes

    class Luid(ctypes.Structure):
        _fields_ = [('LowPart', wintypes.DWORD), ('HighPart', wintypes.LONG)]

    class LuidAttributs(ctypes.Structure):
        _fields_ = [('Luid', Luid), ('Attributes', wintypes.DWORD)]

    class Privileges(ctypes.Structure):
        _fields_ = [('PrivilegeCount', wintypes.DWORD), ('Privileges', LuidAttributs * 1)]

    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    a32 = ctypes.WinDLL('advapi32', use_last_error=True)
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    a32.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    a32.LookupPrivilegeValueW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.POINTER(Luid)]
    a32.AdjustTokenPrivileges.argtypes = [wintypes.HANDLE, wintypes.BOOL, ctypes.POINTER(Privileges), wintypes.DWORD,
                                          ctypes.c_void_p, ctypes.c_void_p]
    jeton = wintypes.HANDLE()
    if not a32.OpenProcessToken(k32.GetCurrentProcess(), 0x0020 | 0x0008, ctypes.byref(jeton)):  # ADJUST | QUERY
        raise ctypes.WinError(ctypes.get_last_error())
    absents = []
    try:
        for nom in PRIVILEGES_SAUVEGARDE:
            luid = Luid()
            if not a32.LookupPrivilegeValueW(None, nom, ctypes.byref(luid)):
                raise ctypes.WinError(ctypes.get_last_error())
            retrait = Privileges(1, (LuidAttributs * 1)(LuidAttributs(luid, attribut)))
            ctypes.set_last_error(0)
            if not a32.AdjustTokenPrivileges(jeton, False, ctypes.byref(retrait), 0, None, None):
                raise ctypes.WinError(ctypes.get_last_error())
            erreur = ctypes.get_last_error()
            if erreur == 1300:  # privilège absent du jeton : déjà retiré, ou impossible à activer
                absents.append(nom)
            elif erreur:
                raise ctypes.WinError(erreur)
    finally:
        k32.CloseHandle(jeton)
    return absents


def verifier_absence(sortie):
    """Preuve d'absence de SeBackupPrivilege et SeRestorePrivilege tirée de « whoami /priv /fo csv /nh » (octets) :
    (True, '') seulement si la sortie est concluante (au moins une ligne ; chaque ligne, exactement trois champs dont un
    nom de privilège ; SeChangeNotifyPrivilege, présent dans tout jeton, listé) et qu'aucun des deux n'y figure, même
    désactivé. Sinon (False, cause) : une vérification non concluante n'est jamais une preuve. Causes en ASCII."""
    try:
        texte = sortie.decode('ascii', 'backslashreplace')  # descriptions localisées : rendues visibles (\xNN)
    except AttributeError:
        return False, 'sortie de whoami absente'
    lignes = [l for l in texte.splitlines() if l.strip()]
    if not lignes:
        return False, 'sortie de whoami vide'
    noms = []
    for champs in csv.reader(lignes):
        if len(champs) != 3 or not re.fullmatch(r'Se[A-Za-z]+Privilege', champs[0]):
            return False, 'sortie de whoami mal formee'
        noms.append(champs[0])
    if 'SeChangeNotifyPrivilege' not in noms:
        return False, 'sortie de whoami inexploitable (SeChangeNotifyPrivilege absent)'
    restants = [p for p in PRIVILEGES_SAUVEGARDE if p in noms]
    if restants:
        return False, 'encore presents : ' + ', '.join(restants)
    return True, ''


def lister_privileges():
    """Sortie de « whoami /priv /fo csv /nh » (System32) pour le jeton de ce processus, hérité par whoami."""
    return subprocess.run([os.path.join(w.racine_systeme(), 'System32', 'whoami.exe'), '/priv', '/fo', 'csv', '/nh'],
                          capture_output=True, check=True, timeout=60).stdout


def lire_delai(args):
    """« --delai=N » obligatoire en tête des arguments du lanceur → (N, commande) ; ValueError si absent, non entier
    ou hors de 1..DELAI_MAX. Messages en ASCII."""
    if not args or not args[0].startswith('--delai='):
        raise ValueError('--delai=N requis')
    valeur = args[0].split('=', 1)[1]
    if not re.fullmatch(r'[1-9][0-9]{0,3}', valeur) or int(valeur) > DELAI_MAX:
        raise ValueError('delai invalide')
    return int(valeur), args[1:]


def executer_borne(cmd, delai):
    """Lancement final de la commande, borné : code de la commande, ou 124 si le délai est dépassé (commande
    interrompue ; 124 n'est jamais une lecture établie, ni un refus du garde)."""
    try:
        return subprocess.run(cmd, timeout=delai).returncode
    except subprocess.TimeoutExpired:
        print(f'sans-sauvegarde : commande interrompue apres {delai} s (delai depasse)', file=sys.stderr)
        return 124


def sans_sauvegarde(args, systeme=None, retirer=None, lister=None, executer=None):
    """Lanceur « --sans-sauvegarde --delai=N commande… » : exécute la commande sans SeBackupPrivilege ni
    SeRestorePrivilege, après en avoir prouvé l'absence par whoami (enfant de ce processus, donc même jeton), et la
    borne à N secondes (124 au-delà). Code 125 : délai absent ou invalide, retrait impossible, vérification non
    concluante ou privilège restant ; la commande n'est alors pas exécutée. Dépendances injectables (témoins)."""
    systeme = os.name if systeme is None else systeme
    try:
        delai, cmd = lire_delai(args)
    except ValueError as e:
        print(f'sans-sauvegarde : {e} ; commande non executee', file=sys.stderr)
        return 125
    if systeme != 'nt' or not cmd:
        print('sans-sauvegarde : Windows et une commande requis ; commande non executee', file=sys.stderr)
        return 125
    try:
        (retirer or retirer_privileges_sauvegarde)()
        sortie = (lister or lister_privileges)()
    except Exception as e:  # toute erreur du retrait ou de la vérification : rien n'est exécuté
        print(f'sans-sauvegarde : retrait ou verification impossible ({type(e).__name__}) ; commande non executee',
              file=sys.stderr)
        return 125
    prouve, cause = verifier_absence(sortie)
    if not prouve:
        print(f'sans-sauvegarde : absence non prouvee ({cause}) ; commande non executee', file=sys.stderr)
        return 125
    return (executer or executer_borne)(cmd, delai)


def dans_racine(chemin, racine):
    """chemin strictement sous racine (fixtures des témoins), sans tenir compte de la casse sous Windows."""
    c, r = os.path.normcase(os.path.abspath(chemin)), os.path.normcase(os.path.abspath(racine))
    return c.startswith(r.rstrip('\\/') + os.sep)


def enumerer_objets(chemin, marcher=os.walk):
    """chemin et tous ses descendants, dans un ordre stable ; toute erreur d'énumération est bloquante (OSError) :
    jamais de sauvegarde partielle."""
    liste = [chemin]
    if os.path.isdir(chemin):
        def bloquer(erreur):
            raise erreur
        for d, ds, fs in marcher(chemin, onerror=bloquer):
            liste += [os.path.join(d, x) for x in sorted(ds) + sorted(fs)]
    return liste


def nom_fixture(chemin, racine):
    return os.path.relpath(chemin, racine) if dans_racine(chemin, racine) else '‹hors fixtures›'


def restaurer_descripteurs(origine, lire, ecrire, racine):
    """Restaure chaque descripteur sauvegardé {chemin : SDDL de la DACL}, dossiers d'abord, en tentant chaque objet,
    puis vérifie que chacun relu est identique à l'original. Tout chemin hors des fixtures est refusé (rien n'est
    écrit). → (réussi, lignes de diagnostic). Ne lève pas."""
    objets = sorted(origine, key=lambda x: os.path.normpath(x).count(os.sep))
    if not objets or not all(dans_racine(x, racine) for x in objets):
        return False, ['restauration refusée : objet hors des fixtures des témoins (rien n\'est écrit)']
    ok, lignes = True, []
    for chemin in objets:
        try:
            ecrire(chemin, origine[chemin])
        except Exception as e:
            ok = False
            lignes.append(f'restauration de {nom_fixture(chemin, racine)} : échec ({type(e).__name__} {getattr(e, "winerror", "")})')
    for chemin in objets:
        try:
            relu = lire(chemin)
        except Exception as e:
            relu = f'illisible ({type(e).__name__})'
        if relu != origine[chemin]:
            ok = False
            lignes.append(f'descripteur non restauré {nom_fixture(chemin, racine)} : attendu {origine[chemin]} ; relu {relu}')
        else:
            lignes.append(f'descripteur restauré à l\'identique {nom_fixture(chemin, racine)}')
    return ok, lignes


def decomposer_dacl(sddl):
    """SDDL d'une DACL « D:<drapeaux>(<entrée>)… » → (drapeaux, entrées) ; None si la forme n'est pas reconnue.
    Drapeaux : P (protégée), AI (auto-héritée), AR (héritage demandé), NO_ACCESS_CONTROL (DACL nulle)."""
    m = re.fullmatch(r'D:((?:NO_ACCESS_CONTROL|AR|AI|P)*)((?:\([^()]*\))*)', sddl or '')
    if not m:
        return None
    return frozenset(re.findall(r'NO_ACCESS_CONTROL|AR|AI|P', m.group(1))), m.group(2)


def normalisation_conforme(avant, apres):
    """Seule différence admise par la normalisation : l'ajout du drapeau AI (SE_DACL_AUTO_INHERITED). Entrées
    (ordre compris) et protection identiques ; aucun autre drapeau ajouté ni retiré."""
    a, b = decomposer_dacl(avant), decomposer_dacl(apres)
    if a is None or b is None:
        return False
    return b[1] == a[1] and b[0] in (a[0], a[0] | {'AI'})


def normaliser_descripteurs(objets, lire, ecrire, racine, lignes):
    """Normalise les DACL des fixtures avant leur sauvegarde : chacune est réécrite à l'identique, dossiers d'abord,
    par la fonction qui servira à la restaurer. SetSecurityInfo ajoute le drapeau AI (SE_DACL_AUTO_INHERITED) à
    toute DACL qu'il écrit (recette nº 7) : la DACL sauvegardée le porte déjà et la restauration reste comparée
    strictement. Chaque DACL est relue : toute autre différence (entrées, protection, autres drapeaux), tout objet
    hors des fixtures et toute erreur sont bloquants (exception) ; le refus n'est alors pas posé. Diagnostics
    ajoutés à lignes."""
    objets = sorted(objets, key=lambda x: os.path.normpath(x).count(os.sep))
    hors = [x for x in objets if not dans_racine(x, racine)]
    if not objets or hors:
        raise ValueError('normalisation refusée : objet hors des fixtures des témoins (rien n\'est écrit)')
    avant = {p: lire(p) for p in objets}
    for p in objets:
        ecrire(p, avant[p])
    for p in objets:
        apres = lire(p)
        conforme = normalisation_conforme(avant[p], apres)
        lignes.append(f'descripteur normalisé {nom_fixture(p, racine)} : {avant[p]} → {apres}'
                      + ('' if conforme else ' (NON CONFORME : entrées, protection ou drapeaux modifiés)'))
        if not conforme:
            raise ValueError(f'normalisation non conforme : {nom_fixture(p, racine)}')


def sortie_outil(r):
    """Sortie d'un outil Windows (page de code OEM) pour diagnostic : octets non ASCII rendus visibles, une ligne."""
    texte = (r.stdout + b' ' + r.stderr).decode('ascii', 'backslashreplace')
    return ' / '.join(l.strip() for l in texte.splitlines() if l.strip())[:400]


def _api_securite():
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    a32 = ctypes.WinDLL('advapi32', use_last_error=True)
    pp = ctypes.POINTER(ctypes.c_void_p)
    k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                wintypes.DWORD, wintypes.HANDLE]
    k32.CreateFileW.restype = wintypes.HANDLE
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.LocalFree.argtypes = [ctypes.c_void_p]
    k32.LocalFree.restype = ctypes.c_void_p
    a32.GetSecurityInfo.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.DWORD, pp, pp, pp, pp, pp]
    a32.GetSecurityInfo.restype = wintypes.DWORD
    a32.SetSecurityInfo.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p,
                                    ctypes.c_void_p, ctypes.c_void_p]
    a32.SetSecurityInfo.restype = wintypes.DWORD
    a32.ConvertSecurityDescriptorToStringSecurityDescriptorW.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD,
                                                                        pp, ctypes.POINTER(wintypes.ULONG)]
    a32.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, pp,
                                                                        ctypes.POINTER(wintypes.ULONG)]
    a32.GetSecurityDescriptorDacl.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.BOOL), pp, ctypes.POINTER(wintypes.BOOL)]
    a32.GetSecurityDescriptorControl.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.WORD), ctypes.POINTER(wintypes.DWORD)]
    return ctypes, wintypes, k32, a32


def _ouvrir_securite(api, chemin, acces):
    """Descripteur de fichier ou de dossier en intention de sauvegarde (privilèges de sauvegarde et de restauration
    pris en compte s'ils sont actifs), partage total."""
    ctypes, wintypes, k32, _ = api
    h = k32.CreateFileW(chemin, acces, 7, None, 3, 0x02000000, None)  # OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS
    if h in (None, wintypes.HANDLE(-1).value):
        raise ctypes.WinError(ctypes.get_last_error())
    return h


def lire_dacl(chemin, infos=0x4):
    """SDDL du descripteur de chemin (par défaut, DACL et ses bits de contrôle : protégée, auto-héritée), lu par
    GetSecurityInfo sur un descripteur ouvert en intention de sauvegarde (READ_CONTROL)."""
    api = _api_securite()
    ctypes, _, k32, a32 = api
    h = _ouvrir_securite(api, chemin, 0x00020000)  # READ_CONTROL
    sd, texte = ctypes.c_void_p(), ctypes.c_void_p()
    try:
        erreur = a32.GetSecurityInfo(h, 1, infos, None, None, None, None, ctypes.byref(sd))  # SE_FILE_OBJECT
        if erreur:
            raise ctypes.WinError(erreur)
        if not a32.ConvertSecurityDescriptorToStringSecurityDescriptorW(sd, 1, infos, ctypes.byref(texte), None):
            raise ctypes.WinError(ctypes.get_last_error())
        return ctypes.wstring_at(texte.value)
    finally:
        if texte.value:
            k32.LocalFree(texte)
        if sd.value:
            k32.LocalFree(sd)
        k32.CloseHandle(h)


def lire_descripteur_diag(chemin):
    try:
        return lire_dacl(chemin, 0x1 | 0x4)  # propriétaire et DACL
    except Exception as e:
        return f'illisible ({type(e).__name__} {getattr(e, "winerror", "")})'


def ecrire_dacl(chemin, sddl):
    """Restaure la DACL sauvegardée par SetSecurityInfo (déconseillé pour les fichiers : SetKernelObjectSecurity),
    avec maîtrise de l'héritage : DACL protégée si elle l'était, sinon non protégée (les ACE héritées sont alors
    recalculées depuis le parent, déjà restauré). Descripteur ouvert en intention de sauvegarde (WRITE_DAC)."""
    api = _api_securite()
    ctypes, wintypes, k32, a32 = api
    sd = ctypes.c_void_p()
    if not a32.ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl, 1, ctypes.byref(sd), None):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        presente, defaut, dacl = wintypes.BOOL(), wintypes.BOOL(), ctypes.c_void_p()
        if not a32.GetSecurityDescriptorDacl(sd, ctypes.byref(presente), ctypes.byref(dacl), ctypes.byref(defaut)):
            raise ctypes.WinError(ctypes.get_last_error())
        if not presente:
            raise ValueError('DACL absente du descripteur sauvegardé')
        controle, revision = wintypes.WORD(), wintypes.DWORD()
        if not a32.GetSecurityDescriptorControl(sd, ctypes.byref(controle), ctypes.byref(revision)):
            raise ctypes.WinError(ctypes.get_last_error())
        heritage = 0x80000000 if controle.value & 0x1000 else 0x20000000  # (UN)PROTECTED_DACL_SECURITY_INFORMATION
        h = _ouvrir_securite(api, chemin, 0x00040000 | 0x00020000)  # WRITE_DAC | READ_CONTROL
        try:
            erreur = a32.SetSecurityInfo(h, 1, 0x4 | heritage, None, None, dacl, None)
            if erreur:
                raise ctypes.WinError(erreur)
        finally:
            k32.CloseHandle(h)
    finally:
        k32.LocalFree(sd)


def octets_identiques(source, copie):
    """Copie déposée identique octet pour octet à la source : True, False, ou None si l'une est illisible."""
    try:
        with open(source, 'rb') as a, open(copie, 'rb') as b:
            return a.read() == b.read()
    except OSError:
        return None


def verrou_exclusif(chemin, dossier, essais=50, ecriture=False):
    """Ouvre chemin sans aucun partage, en lecture (ou en lecture et écriture), et tient le descripteur. Sur le
    runner, l'intention de sauvegarde de Git Bash passe un détenteur qui ne fait que lire, pas un détenteur qui
    écrit (recette nº 6). Renvoie la fonction de libération (True si libéré)."""
    import ctypes
    import time
    from ctypes import wintypes
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                wintypes.DWORD, wintypes.HANDLE]
    k32.CreateFileW.restype = wintypes.HANDLE
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    invalide = wintypes.HANDLE(-1).value
    erreur = 0
    for _ in range(essais):  # un analyseur peut tenir un instant le fichier qui vient d'être écrit
        acces = 0xC0000000 if ecriture else 0x80000000  # GENERIC_READ (| GENERIC_WRITE)
        h = k32.CreateFileW(chemin, acces, 0, None, 3, 0x02000000 if dossier else 0x80, None)
        if h not in (None, invalide):  # aucun partage, OPEN_EXISTING, BACKUP_SEMANTICS (dossier) ou NORMAL
            return lambda: bool(k32.CloseHandle(h))
        erreur = ctypes.get_last_error()
        if erreur != 32:  # ERROR_SHARING_VIOLATION
            break
        time.sleep(0.1)
    raise ctypes.WinError(erreur)


class RefusAcl:
    """ACL de refus pour le compte du jeton (désigné par son SID), posée par icacls (System32). Levée par
    restauration exacte des descripteurs sauvegardés avant le refus (l'objet et ses descendants, que l'héritage a
    pu toucher), puis vérification ; limitée aux fixtures des témoins (racine). icacls /remove:d échouait (recette
    nº 6). DACL normalisées avant leur sauvegarde (recette nº 7 : drapeau AI ajouté par SetSecurityInfo)."""
    sans_sauvegarde = True  # sous Git Bash élevé, SeBackupPrivilege lit à travers toute ACL

    def __init__(self, chemin, droits, sid, racine):
        self.chemin, self.droits, self.sid, self.racine = chemin, droits, sid, racine
        self.icacls = os.path.join(w.racine_systeme(), 'System32', 'icacls.exe')
        self.origine, self.diagnostics = {}, []

    def objets(self):
        return enumerer_objets(self.chemin)

    def appliquer(self):
        objets = self.objets()  # liste figée avant le refus ; toute erreur d'énumération est bloquante
        if not all(dans_racine(p, self.racine) for p in objets):
            raise ValueError('restriction hors des fixtures des témoins')
        normaliser_descripteurs(objets, lire_dacl, ecrire_dacl, self.racine, self.diagnostics)  # avant la sauvegarde
        origine = {p: lire_dacl(p) for p in objets}  # sauvegarde complète exigée avant toute pose du refus
        self.origine = origine
        for p in objets:
            self.diagnostics.append(f'descripteur initial {nom_fixture(p, self.racine)} : {lire_descripteur_diag(p)}')
        r = subprocess.run([self.icacls, self.chemin, '/deny', f'*{self.sid}:{self.droits}'], capture_output=True,
                           timeout=60)
        self.diagnostics.append(f'icacls /deny : code {r.returncode} : {sortie_outil(r)}')
        for p in objets:
            self.diagnostics.append(f'descripteur pendant {nom_fixture(p, self.racine)} : {lire_descripteur_diag(p)}')
        if r.returncode:
            raise OSError(f'icacls /deny : code {r.returncode}')

    def lever(self):  # rien à restaurer si aucune sauvegarde (refus jamais posé)
        if not self.origine:
            return True
        self.diagnostics.append('privilèges du processus qui restaure : ' + activer_privileges_sauvegarde())
        ok, lignes = restaurer_descripteurs(self.origine, lire_dacl, ecrire_dacl, self.racine)
        self.diagnostics += lignes
        return ok


class Verrou:
    """Ouverture exclusive tenue par le processus des témoins (cas réel : journal tenu ouvert par l'application).
    Fichier tenu en lecture seule : Git Bash peut le lire (intention de sauvegarde) ; la lecture est alors tolérée
    (verdict_verrou_lecture : copie validée identique, ou refus attribuable)."""
    sans_sauvegarde = False  # garde lancé exactement comme dans le workflow ; l'autre contexte est sondé pour comparer

    def __init__(self, chemin, dossier, ecriture=False):
        self.chemin, self.dossier, self.ecriture, self.liberer = chemin, dossier, ecriture, None
        self.lecture_toleree = not dossier and not ecriture

    def appliquer(self):
        self.liberer = verrou_exclusif(self.chemin, self.dossier, ecriture=self.ecriture)

    def lever(self):
        return self.liberer() if self.liberer else True


# Sondes : seule la sonde, après avoir tenté la lecture d'un chemin existant, établit le résultat, par une marque et un
# code appariés (SONDE:LISIBLE et 0, SONDE:ILLISIBLE et 3). Toute autre issue (chemin absent, 124 délai du lanceur,
# 125 lanceur, 126 et 127 commande non exécutable ou introuvable, 3 sans marque de la garde de récursion, délai
# dépassé, exception non reconnue) est indéterminée : None, jamais False.
SONDE_LISIBLE, SONDE_ILLISIBLE = 'SONDE:LISIBLE', 'SONDE:ILLISIBLE'
SONDES = {  # lecteurs du garde : grep, find (Git Bash) ; PowerShell lancé depuis Git Bash, comme dans le garde
    'fichier': ('[ -f "$1" ] || { echo SONDE:ABSENT; exit 4; }\n'
                'if cat -- "$1" >/dev/null; then echo SONDE:LISIBLE; exit 0; fi\necho SONDE:ILLISIBLE; exit 3',
                '[IO.File]::OpenRead($env:SONDE).Dispose()'),
    'dossier': ('[ -d "$1" ] || { echo SONDE:ABSENT; exit 4; }\n'
                'if find "$1" -type f -exec cat -- {} + >/dev/null; then echo SONDE:LISIBLE; exit 0; fi\n'
                'echo SONDE:ILLISIBLE; exit 3',
                'foreach ($f in [IO.Directory]::GetFiles($env:SONDE, "*", "AllDirectories")) '
                '{ [IO.File]::OpenRead($f).Dispose() }'),
}
# PowerShell : exception des appels .NET dépliée ; accès refusé ou violation de partage = lecture impossible ;
# fichier ou dossier introuvable, ou toute autre exception = indéterminé.
SONDE_PS = ("$ErrorActionPreference = 'Stop'\ntry { {lecture}; [Console]::Out.WriteLine('SONDE:LISIBLE'); exit 0 }\n"
            "catch {\n  $e = $_.Exception\n"
            "  while (($e -is [Management.Automation.MethodInvocationException] -or $e -is [Reflection.TargetInvocationException])"
            " -and $e.InnerException) { $e = $e.InnerException }\n"
            "  [Console]::Error.WriteLine($e.GetType().Name)\n"
            "  if ($e -is [IO.FileNotFoundException] -or $e -is [IO.DirectoryNotFoundException]) "
            "{ [Console]::Out.WriteLine('SONDE:ABSENT'); exit 4 }\n"
            "  if ($e -is [UnauthorizedAccessException] -or $e -is [IO.IOException]) "
            "{ [Console]::Out.WriteLine('SONDE:ILLISIBLE'); exit 3 }\n"
            "  [Console]::Out.WriteLine('SONDE:INDETERMINE'); exit 4\n}")


def lecture_sonde(code, sortie):
    """Issue d'une sonde : True (lue), False (lecture impossible établie par la sonde), None (indéterminé)."""
    marques = [l.strip() for l in (sortie or '').splitlines() if l.strip().startswith('SONDE:')]
    if type(code) is not int or len(marques) != 1:
        return None
    if code == 0 and marques[0] == SONDE_LISIBLE:
        return True
    if code == 3 and marques[0] == SONDE_ILLISIBLE:
        return False
    return None


def sonder_windows(bash, chemin, nature, contexte, delai=120, marge=MARGE):
    """Lecture de chemin par Git Bash et par PowerShell lancé depuis Git Bash, dans le contexte du garde :
    ({lecteur : True, False ou None (indéterminé, voir lecture_sonde)}, {lecteur : cause}). Contenu jamais affiché ;
    chaque sonde est bornée (lanceur : delai, attente : delai + MARGE)."""
    script_bash, script_ps = SONDES[nature]
    encode = base64.b64encode(SONDE_PS.replace('{lecture}', script_ps).encode('utf-16-le')).decode()
    commandes = {'git-bash': [bash, '-c', script_bash, '_', chemin],
                 'powershell': [bash, '-c', 'powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass '
                                '-EncodedCommand "$1"', '_', encode]}
    lisible, erreurs = {}, {}
    for lecteur, cmd in commandes.items():
        try:
            r = subprocess.run(prefixe(contexte, delai) + cmd, capture_output=True, env=dict(os.environ, SONDE=chemin),
                               timeout=delai + marge)
        except subprocess.SubprocessError as e:  # délai dépassé ou sonde non lancée : indéterminé
            lisible[lecteur], erreurs[lecteur] = None, f'sonde non conclusive ({type(e).__name__})'
            continue
        except OSError as e:
            lisible[lecteur], erreurs[lecteur] = None, f'sonde non lancée ({type(e).__name__})'
            continue
        # Diagnostic seulement : octets non UTF-8 rendus visibles (\xNN), jamais remplacés.
        sortie = r.stdout.decode('utf-8', 'backslashreplace')
        lisible[lecteur] = lecture_sonde(r.returncode, sortie)
        if lisible[lecteur] is not True:
            derniere = (r.stderr.decode('utf-8', 'backslashreplace').strip().splitlines() or [''])[-1][:160]
            marque = next((l.strip() for l in sortie.splitlines() if l.strip().startswith('SONDE:')), 'aucune marque')
            erreurs[lecteur] = f'code {r.returncode}, {marque}' + (f' : {derniere}' if derniere else '')
    return lisible, erreurs


def temoins_garde_windows(tmp):
    """Vraies jonctions, liens symboliques, lectures impossibles, casse, espaces et Unicode, avec le garde tel
    qu'appelé par le workflow (Git Bash) ; diagnostics masqués (préfixe « diag »)."""
    bash = shutil.which('bash')
    if os.name != 'nt' or not bash or 'system32' in bash.lower():
        temoin(False, f'garde Windows : runner Windows et bash de Git requis (bash : {bash})')
        return
    n = [0]

    variantes = variantes_tmp(tmp, *formes_windows(tmp))

    def diag(texte):  # dossier temporaire (profil du compte), sous toutes ses formes, abrégé en ‹tmp›
        for ligne in diagnostic(masquer_tmp(texte, variantes)).splitlines():
            print('diag   ' + ligne, flush=True)

    whoami = os.path.join(w.racine_systeme(), 'System32', 'whoami.exe')
    try:
        user = subprocess.run([whoami, '/user', '/fo', 'csv', '/nh'], capture_output=True, check=True, timeout=60).stdout
        groupes = subprocess.run([whoami, '/groups', '/fo', 'csv', '/nh'], capture_output=True, check=True,
                                 timeout=60).stdout
        sid = sid_utilisateur(user)
        diag('identité effective : ' + identite(user, groupes))
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        temoin(False, f'garde (Windows) : identité du compte non déterminée ({type(e).__name__})')
        return
    etats = {}
    sans_conversion = dict(os.environ, MSYS_NO_PATHCONV='1', MSYS2_ARG_CONV_EXCL='*')  # « /priv » laissé intact
    for nom, cmd in (('python', [whoami, '/priv', '/fo', 'csv', '/nh']),
                     ('git-bash', [bash, '-c', '"$(cygpath -u "$1")" /priv /fo csv /nh', '_', whoami]),
                     ('garde sans sauvegarde', prefixe('sans-sauvegarde', 60)
                      + [bash, '-c', '"$(cygpath -u "$1")" /priv /fo csv /nh', '_', whoami])):
        r = subprocess.run(cmd, capture_output=True, env=sans_conversion, timeout=60 + MARGE)
        etats[nom] = privileges(r.stdout) if r.returncode == 0 else None
    for p in PRIVILEGES_SAUVEGARDE:
        diag(f'{p} : ' + ', '.join(f'{nom} {"non relevé" if e is None else e.get(p, "absent")}'
                                   for nom, e in etats.items()))

    def preparer_source():
        n[0] += 1
        src = os.path.join(tmp, f'src {n[0]} é')
        os.makedirs(os.path.join(src, 'dossier avec espaces'))
        with open(os.path.join(src, 'dossier avec espaces', 'rapport été ü.json'), 'w', encoding='utf-8') as f:
            f.write('{"ok": true}')
        return src, os.path.join(tmp, f'valide {n[0]}')

    def cas(libelle, preparer, accepte=False, contexte='workflow', motif=None):
        src, dest = preparer_source()
        restaurer = preparer(src) or (lambda: None)
        try:
            code, sortie = lancer(prefixe(contexte, 300) + [bash, GARDE, src, dest], timeout=300 + MARGE)
        except subprocess.SubprocessError as e:  # délai dépassé : échec du témoin, jamais une réussite
            code, sortie = None, f'garde non terminé ({type(e).__name__})'
        finally:
            restaurer()
        conserve = os.path.isfile(os.path.join(dest, 'dossier avec espaces', 'rapport été ü.json'))
        ok = verdict_cas(accepte, code, sortie, os.path.exists(dest), motif, conserve)
        if accepte:
            temoin(ok, f'garde (Windows) : {libelle} → validé, noms conservés')
        else:
            temoin(ok, f'garde (Windows) : {libelle} → refusé par le garde (« {motif} »), dossier validé absent')
        if not ok:
            diag(f'{libelle} : garde code {code}, dossier validé {"présent" if os.path.exists(dest) else "absent"}')
            for ligne in sortie.splitlines()[:20]:
                diag('  | ' + ligne)

    def illisible(libelle, nature, fabrique, motif):
        src, dest = preparer_source()
        if nature == 'fichier':
            cible = os.path.join(src, 'illisible.log')
            with open(cible, 'w') as f:
                f.write('journal\n')
        else:
            cible = os.path.join(src, 'captures')
            os.makedirs(cible)
            with open(os.path.join(cible, 'a.png'), 'w') as f:
                f.write('x')
        copie = os.path.join(dest, 'illisible.log')
        for ok, texte in eprouver_illisible(
                libelle, fabrique(cible), lambda c: sonder_windows(bash, cible, nature, c),
                lambda c: lancer(prefixe(c, 300) + [bash, GARDE, src, dest], timeout=300 + MARGE),
                lambda: os.path.exists(dest), motif, diag,
                identique=(lambda: octets_identiques(cible, copie)) if nature == 'fichier' else None):
            temoin(ok, texte)

    def dehors():
        d = os.path.join(tmp, f'dehors {n[0]}')
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, 'cle.txt'), 'w') as f:
            f.write(FAUX_PEM)
        return d

    def lien_fichier(src):
        os.symlink(os.path.join(dehors(), 'cle.txt'), os.path.join(src, 'lien.txt'))

    def lien_dossier(src):
        os.symlink(dehors(), os.path.join(src, 'lien-dossier'), target_is_directory=True)

    def jonction(src):
        subprocess.run(['cmd', '/c', 'mklink', '/J', os.path.join(src, 'jonction'), dehors()], check=True, capture_output=True,
                       timeout=60)

    def nom_majuscules(src):
        with open(os.path.join(src, 'SERVEUR.KEY'), 'w') as f:
            f.write('anodin\n')

    lecture, parcours, lien = 'erreur de lecture', 'parcours', 'non inspectable'  # lecture : inspection ou copie
    cas('dossier propre (espaces, Unicode)', lambda s: None, accepte=True)
    cas('dossier propre, garde sans privilège de sauvegarde', lambda s: None, accepte=True, contexte='sans-sauvegarde')
    cas('lien symbolique vers un fichier extérieur', lien_fichier, motif=lien)
    cas('lien symbolique vers un dossier extérieur', lien_dossier, motif=lien)
    cas('jonction vers un dossier extérieur', jonction, motif=lien)
    illisible('fichier illisible (accès refusé par ACL)', 'fichier', lambda c: RefusAcl(c, '(R)', sid, tmp), lecture)
    illisible('dossier illisible (accès refusé par ACL)', 'dossier', lambda c: RefusAcl(c, '(OI)(CI)(RX)', sid, tmp), parcours)
    illisible('fichier verrouillé en écriture (ouverture exclusive)', 'fichier', lambda c: Verrou(c, False, ecriture=True), lecture)
    illisible('fichier verrouillé en lecture (ouverture exclusive)', 'fichier', lambda c: Verrou(c, False), lecture)
    illisible('dossier verrouillé (ouverture exclusive)', 'dossier', lambda c: Verrou(c, True), parcours)
    cas('fichier de clé en majuscules (SERVEUR.KEY)', nom_majuscules, motif='fichier de clé')


def main():
    if sys.argv[1:2] == ['--sans-sauvegarde']:  # lanceur des témoins Windows : aucune autre action
        sys.exit(sans_sauvegarde(sys.argv[2:]))
    if os.environ.get(IMBRIQUE):  # récursion bornée : suite lancée depuis une suite (lanceur mal aiguillé, par ex.)
        print('temoins : suite imbriquee refusee', file=sys.stderr)
        sys.exit(3)
    os.environ[IMBRIQUE] = '1'  # hérité par tous les sous-processus des témoins
    tmp = tempfile.mkdtemp(prefix='fontshift-temoins-')
    try:
        if '--garde-windows' in sys.argv[1:]:
            exiger_utf8()
            temoins_garde_windows(tmp)
        else:
            temoins_garde(tmp)
            temoins_garde_inspection(tmp)
            temoins_masquage()
            temoins_compilation(tmp)
            temoins_workflow()
            temoins_resume(tmp)
            temoins_publication(tmp)
            temoins_versions(tmp)
            temoins_autorite(tmp)
            temoins_exigences()
            temoins_unicite()
            temoins_relance()
            temoins_tls_pilote()
            temoins_manifeste_lancement(tmp)
            temoins_identifiant_cle(tmp)
            temoins_publier_muet(tmp)
            temoins_extraction_plan()
            temoins_encodage(tmp)
            temoins_lecture_impossible(tmp)
            temoins_recette6(tmp)
            temoins_recette7(tmp)
            temoins_banc_a_vide(tmp)
            temoins_recette9(tmp)
            temoins_recette11(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f'\ntémoins : {sum(resultats)}/{len(resultats)} réussis')
    sys.exit(0 if all(resultats) else 1)


if __name__ == '__main__':
    main()
