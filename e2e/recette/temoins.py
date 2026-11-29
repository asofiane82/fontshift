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
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import urllib.parse

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.abspath(os.path.join(ICI, '..', '..'))
sys.path.insert(0, ICI)
import windows as w  # noqa: E402
from commun import ECHOUE, PARTIEL, REUSSI, SCENARIOS, exiger_utf8  # noqa: E402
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

    def cas(libelle, preparer, outil=None, autre_compte=False, motif=None, accepte=False, env_sup=None):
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
        cmd = ['bash', garde, src, os.path.join(parent, 'valide')]
        if autre_compte and os.geteuid() == 0:  # root lit tout : lecture refusée éprouvée sous le compte nobody
            cmd = ['setpriv', '--reuid=65534', '--regid=65534', '--clear-groups'] + cmd
        code, sortie = lancer(cmd, env=env)
        restaurer()
        if accepte:
            temoin(code == 0 and os.path.isdir(os.path.join(parent, 'valide')), f'garde : {libelle} → validé')
            return
        temoin(code != 0 and not os.path.exists(os.path.join(parent, 'valide')) and absent(sortie) and motif in sortie,
               f'garde : {libelle} → dépôt refusé (« {motif} »), dossier validé absent, valeur non affichée')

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
    cas('dossier propre inspecté sous le compte de contrôle', lambda s: None, autre_compte=True, accepte=True)
    # grep simulé (arguments du garde : -rlaE -- <motifs> <dossier>) : erreur de lecture, avec ou sans motif trouvé.
    cas('grep en erreur (code 2) sans motif trouvé', lambda s: None,
        ('grep', 'echo "grep: rapports/x: Input/output error" >&2\nexit 2\n'), motif=lecture)
    cas('grep en erreur (code 2) après un motif trouvé', lambda s: None,
        ('grep', 'echo "$4/rapports/propre.json"\necho "grep: rapports/x: Input/output error" >&2\nexit 2\n'), motif=lecture)
    cas('find en erreur (parcours incomplet)', lambda s: None,
        ('find', 'echo "find: rapports/x: Permission denied" >&2\nexit 1\n'), motif=parcours)
    cas('fichier illisible (lecture refusée au compte)', fichier_illisible, autre_compte=True, motif=lecture)
    cas('dossier illisible (parcours refusé au compte)', dossier_illisible, autre_compte=True, motif=parcours)
    cas('lien symbolique vers un fichier extérieur contenant une clé', lien, motif=special)
    cas('fichier spécial (tube nommé)', fifo, motif=special)

    # Branche Windows (OS=Windows_NT), PowerShell simulé : point d'analyse, parcours en erreur, PowerShell absent.
    trace = os.path.join(base, 'trace-powershell')
    win = {'OS': 'Windows_NT'}
    ps = 'printf "%s\\n" "$GARDE_SOURCE" "$@" > ' + trace + '\n'
    cas('Windows : parcours PowerShell sans point d\'analyse', lambda s: None, ('powershell.exe', ps + 'exit 0\n'), env_sup=win, accepte=True)
    vu = open(trace).read().split('\n') if os.path.exists(trace) else []
    script = ''
    if '-EncodedCommand' in vu:
        script = base64.b64decode(vu[vu.index('-EncodedCommand') + 1]).decode('utf-16-le')
    temoin(vu and vu[0].endswith(f'src{n[0]}') and 'ReparsePoint' in script and 'EnumerateFileSystemInfos' in script and 'exit 4' in script,
           'garde (Windows) : PowerShell reçoit le dossier contrôlé et le script encodé (points d\'analyse non traversés, erreurs fatales)')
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
    temoin(depots == 7, f'workflow : {depots} dépôts d\'artefacts (Linux et Windows), tous contrôlés')
    entrees = declencheurs['workflow_dispatch']['inputs']
    temoin(set(entrees) == {'deb_pkexec', 'deb_sudo', 'appimage', 'windows_nsis', 'windows_msi'}
           and all(e.get('type') == 'boolean' and e.get('default') is False for e in entrees.values()),
           'workflow : cinq cases (Linux et Windows), toutes décochées par défaut')

    # Plan : sorties pour chaque sélection, campagne vide refusée.
    plan = next(e for e in w['jobs']['plan']['steps'] if e.get('id') == 'plan')
    cles = ('DEB_PKEXEC', 'DEB_SUDO', 'APPIMAGE', 'WINDOWS_NSIS', 'WINDOWS_MSI')
    selections = [
        ((0, 0, 0, 0, 0), None),
        ((1, 0, 0, 0, 0), ('["pkexec"]', 'linux-deb-pkexec', 'true', '[]')),
        ((1, 1, 1, 0, 0), ('["pkexec","sudo"]', 'linux-deb-pkexec,linux-deb-sudo,linux-appimage', 'true', '[]')),
        ((0, 0, 1, 0, 0), ('[]', 'linux-appimage', 'true', '[]')),
        ((0, 0, 0, 1, 0), ('[]', 'windows-nsis', 'false', '["nsis"]')),
        ((0, 0, 0, 1, 1), ('[]', 'windows-nsis,windows-msi', 'false', '["nsis","msi"]')),
        ((1, 0, 0, 0, 1), ('["pkexec"]', 'linux-deb-pkexec,windows-msi', 'true', '["msi"]')),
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
        obtenu = tuple(produit.get(k) for k in ('voies', 'attendus', 'linux', 'windows'))
        temoin(code == 0 and obtenu == attendu, f'plan : sélection {selection} → {produit.get("attendus")}, Windows {produit.get("windows")}')

    # Graphe des jobs (règles de GitHub : success() implicite, job sauté si un job requis est sauté ou en échec).
    jobs = w['jobs']
    ordre = ['plan', 'compilation-linux', 'deb', 'appimage', 'compilation-windows', 'windows', 'resume']
    temoin(set(jobs) == set(ordre), f'workflow : jobs {sorted(jobs)}')
    temoin(set(jobs['resume'].get('needs', [])) == set(ordre) - {'resume'}, 'workflow : le résumé attend tous les jobs')
    sans_condition = [j for j in ordre[1:-1] if not re.search(r'needs\.plan\.outputs\.\w+|inputs\.\w+', str(jobs[j].get('if', '')))]
    temoin(not sans_condition, 'workflow : chaque job de plateforme porte sa propre condition de sélection (pas seulement celle '
                               f'de ses dépendances) {sans_condition or ""}')

    def simuler(sorties, choix, issues):
        res = {}
        for nom in ordre:
            job = jobs[nom]
            needs = job.get('needs', [])
            needs = [needs] if isinstance(needs, str) else needs
            entrees_ctx = {k: bool(v) for k, v in zip(('deb_pkexec', 'deb_sudo', 'appimage', 'windows_nsis', 'windows_msi'), choix)}
            ok = evaluer_job(job.get('if'), {n: res[n] for n in needs}, sorties, entrees_ctx)
            res[nom] = issues.get(nom, 'success') if ok else 'skipped'
        return res

    attentes = [
        ('Windows seul (NSIS et MSI)', (0, 0, 0, 1, 1), {}, {'compilation-linux': 'skipped', 'deb': 'skipped', 'appimage': 'skipped',
                                                            'compilation-windows': 'success', 'windows': 'success', 'resume': 'success'}),
        ('Linux seul', (1, 1, 1, 0, 0), {}, {'compilation-linux': 'success', 'deb': 'success', 'appimage': 'success',
                                            'compilation-windows': 'skipped', 'windows': 'skipped', 'resume': 'success'}),
        ('AppImage seule', (0, 0, 1, 0, 0), {}, {'compilation-linux': 'success', 'deb': 'skipped', 'appimage': 'success',
                                                'compilation-windows': 'skipped', 'windows': 'skipped', 'resume': 'success'}),
        ('mixte', (1, 0, 0, 0, 1), {}, {'compilation-linux': 'success', 'deb': 'success', 'appimage': 'skipped',
                                       'compilation-windows': 'success', 'windows': 'success', 'resume': 'success'}),
        ('Windows seul, compilation Windows en échec', (0, 0, 0, 1, 0), {'compilation-windows': 'failure'},
         {'windows': 'skipped', 'compilation-linux': 'skipped', 'resume': 'success'}),
        ('mixte, compilation Linux en échec', (1, 0, 0, 1, 0), {'compilation-linux': 'failure'},
         {'deb': 'skipped', 'compilation-windows': 'success', 'windows': 'success', 'resume': 'success'}),
        ('mixte, scénario Windows en échec', (1, 0, 0, 1, 0), {'windows': 'failure'}, {'deb': 'success', 'resume': 'success'}),
        ('campagne vide (plan en échec)', (0, 0, 0, 0, 0), {'plan': 'failure'}, {j: 'skipped' for j in ordre[1:]}),
    ]
    for libelle, choix, issues, attendu in attentes:
        res = simuler(executer_plan(choix)[2], choix, issues)
        ecarts = {k: res[k] for k, v in attendu.items() if res[k] != v}
        temoin(not ecarts, f'graphe des jobs : {libelle} → ' + ', '.join(f'{k} {res[k]}' for k in ordre[1:]) + (f' ; écarts {ecarts}' if ecarts else ''))

    # Jobs Windows : runner, ordre des étapes, nettoyage toujours exécuté, outils épinglés.
    cw, jw = jobs['compilation-windows'], jobs['windows']
    temoin(cw.get('runs-on') == 'windows-2025' and jw.get('runs-on') == 'windows-2025', 'workflow : jobs Windows sur windows-2025 seulement')
    runs = [str(e.get('run', '')) for e in jw['steps']]
    def indice(motif):
        return next((i for i, r in enumerate(runs) if motif in r), -1)
    i_tem, i_out, i_tls, i_sc, i_net, i_gar = (indice(m) for m in ('temoins.py --garde-windows', 'exigences-windows.txt',
                                                                    'preparer.py --tls --contraintes-nom', 'scenario_windows.py',
                                                                    'nettoyage_windows.py', 'garde_artefact.sh'))
    temoin(-1 < i_tem < i_out < i_tls < i_sc < i_net < i_gar, 'workflow Windows : témoins des gardes, outils, autorité, scénario, nettoyage, garde (dans cet ordre)')
    temoin(str(jw['steps'][i_net].get('if')) == 'always()' and str(jw['steps'][i_gar].get('if')) == 'always()',
           'workflow Windows : nettoyage de l\'autorité et garde des résultats exécutés quoi qu\'il arrive (always())')
    pip = runs[i_out]
    temoin(all(x in pip for x in ('--require-hashes', '--only-binary :all:', '--no-deps', '-r e2e/recette/exigences-windows.txt'))
           and 'tauri-driver --locked --version 2.1.0' in pip, 'workflow Windows : Selenium et dépendances installés par empreintes seulement, tauri-driver épinglé')
    texte_w = yaml.safe_dump(cw) + yaml.safe_dump(jw)
    temoin('apt-get' not in texte_w and 'sudo ' not in texte_w and 'SSL_CERT_FILE' not in texte_w, 'workflow Windows : aucune commande Linux, aucun contournement TLS')
    m = re.search(r'preparer\.py --cle --formats (\S+) --versions (\S+)', yaml.safe_dump(cw, width=1000))
    from preparer import valider_versions
    temoin(m and m.group(1) == 'nsis,msi' and valider_versions(m.group(1).split(','), *m.group(2).split(',')) is None
           and m.group(2) == '1.6.0-1,1.6.1-1', f'workflow Windows : versions de recette {m and m.group(2)} acceptées (montée de version MSI réelle)')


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
        m = re.fullmatch(r"(needs\.plan\.outputs\.\w+|needs\.plan\.result|inputs\.\w+)(?:\s*(==|!=)\s*'([^']*)')?", t)
        if not m:
            raise ValueError(f'condition non prise en charge par le témoin : {t}')
        ref, op, val = m.groups()
        if ref == 'needs.plan.result':
            v = needs.get('plan')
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
        ('pilote terminé après la relance', base(pilote_fin=1006.5), 'nsis', ECHOUE),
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
    hist, e = base(installeur=releve(30, 10, 'Fontshift-1.6.1-1-installer.exe', 999, 1000.2, cmd=nsis))
    hist.append(releve(31, 10, 'Fontshift-1.6.1-1-installer.exe', 1000.5, 1008, cmd=nsis))
    hist = [dict(x, ppid=31) if x['pid'] == 50 else x for x in hist]
    cas.append(('installeur lancé avant le clic, puis un second après', (hist, e), 'nsis', ECHOUE))
    motifs = {'installeur lancé avant le clic': 'avant le clic', 'installeur lancé avant le clic, puis un second après': 'avant le clic',
              'pilote encore actif': 'pilote', 'lancée par msedgedriver': 'pilote', 'A jamais fermée': 'A toujours',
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
        statut, detail = w.preuve_relance(hist, 1000.0, e, fmt, '1.6.1-1', {10}, {banc})
        ok = statut == attendu and motifs.get(libelle, '') in detail
        temoin(ok, f'preuve de relance : {libelle} → {statut}' + ('' if ok else f' (attendu {attendu} ; {detail[:100]})'))
    hist, e = base()
    hist.append(releve(22, banc, 'tauri-driver.exe', 1003, 1004))
    temoin(w.preuve_relance(hist, 1000.0, e, 'nsis', '1.6.1-1', {10}, {banc})[0] == ECHOUE, 'preuve de relance : pilote lancé après le clic → échoué')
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
    temoin(all(jobs[j].get('env', {}).get('PYTHONUTF8') == '1' and jobs[j].get('env', {}).get('PYTHONIOENCODING') == 'utf-8'
               for j in ('compilation-windows', 'windows')), 'encodage : PYTHONUTF8=1 et PYTHONIOENCODING=utf-8 sur les deux jobs Windows')
    fichiers = ('windows.py', 'scenario_windows.py', 'parcours_windows.py', 'nettoyage_windows.py', 'preparer.py', 'publier.py', 'masquer.py',
                'temoins.py', 'garde_artefact.sh')
    textes = {f: open(os.path.join(ICI, f), encoding='utf-8').read() for f in fichiers}
    motif = '|'.join((r"errors\s*=\s*['\"]" + 'replace', r", '" + r"replace'\)", 'text' + '=True', r'OutputEncoding = \[Text\.Encoding\]::' + 'UTF8'))
    fautes = [f for f, t in textes.items() if re.search(motif, t)]
    temoin(not fautes, f'encodage : aucun remplacement silencieux, aucun décodage implicite, aucune sortie PowerShell avec BOM {fautes or ""}')
    sans_garde = [f for f in ('scenario_windows.py', 'preparer.py', 'publier.py') if 'exiger_utf8()' not in textes[f]]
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


# --- 8. gardes sous Windows (runner Windows seulement) -----------------------------------------------------------
def temoins_garde_windows(tmp):
    """Vraies jonctions, liens symboliques, accès refusés, casse, espaces et Unicode, avec le garde tel qu'appelé par
    le workflow (Git Bash)."""
    bash = shutil.which('bash')
    if os.name != 'nt' or not bash or 'system32' in bash.lower():
        temoin(False, f'garde Windows : runner Windows et bash de Git requis (bash : {bash})')
        return
    compte = os.environ.get('USERNAME', '')
    n = [0]

    def cas(libelle, preparer, accepte=False):
        n[0] += 1
        src = os.path.join(tmp, f'src {n[0]} é')
        dest = os.path.join(tmp, f'valide {n[0]}')
        os.makedirs(os.path.join(src, 'dossier avec espaces'))
        with open(os.path.join(src, 'dossier avec espaces', 'rapport été ü.json'), 'w', encoding='utf-8') as f:
            f.write('{"ok": true}')
        restaurer = preparer(src) or (lambda: None)
        code, sortie = lancer([bash, GARDE, src, dest])
        restaurer()
        if accepte:
            temoin(code == 0 and os.path.isfile(os.path.join(dest, 'dossier avec espaces', 'rapport été ü.json')),
                   f'garde (Windows) : {libelle} → validé, noms conservés')
        else:
            temoin(code != 0 and not os.path.exists(dest), f'garde (Windows) : {libelle} → refusé, dossier validé absent')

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
        subprocess.run(['cmd', '/c', 'mklink', '/J', os.path.join(src, 'jonction'), dehors()], check=True, capture_output=True)

    def refuser(chemin, droits):
        subprocess.run(['icacls', chemin, '/deny', f'{compte}:{droits}'], check=True, capture_output=True)
        return lambda: subprocess.run(['icacls', chemin, '/remove:d', compte], capture_output=True)

    def fichier_illisible(src):
        p = os.path.join(src, 'illisible.log')
        with open(p, 'w') as f:
            f.write('journal\n')
        return refuser(p, '(R)')

    def dossier_illisible(src):
        d = os.path.join(src, 'captures')
        os.makedirs(d)
        with open(os.path.join(d, 'a.png'), 'w') as f:
            f.write('x')
        return refuser(d, '(OI)(CI)(RX)')

    def nom_majuscules(src):
        with open(os.path.join(src, 'SERVEUR.KEY'), 'w') as f:
            f.write('anodin\n')

    cas('dossier propre (espaces, Unicode)', lambda s: None, accepte=True)
    cas('lien symbolique vers un fichier extérieur', lien_fichier)
    cas('lien symbolique vers un dossier extérieur', lien_dossier)
    cas('jonction vers un dossier extérieur', jonction)
    cas('fichier illisible (accès refusé)', fichier_illisible)
    cas('dossier illisible (accès refusé)', dossier_illisible)
    cas('fichier de clé en majuscules (SERVEUR.KEY)', nom_majuscules)


def main():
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
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f'\ntémoins : {sum(resultats)}/{len(resultats)} réussis')
    sys.exit(0 if all(resultats) else 1)


if __name__ == '__main__':
    main()
