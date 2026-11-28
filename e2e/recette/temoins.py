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

    python3 e2e/recette/temoins.py        (PyYAML requis pour les témoins du workflow)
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

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.abspath(os.path.join(ICI, '..', '..'))
sys.path.insert(0, ICI)
from commun import SCENARIOS  # noqa: E402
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
    r = subprocess.run(cmd, capture_output=True, text=True, **k)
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

    def cas(libelle, preparer, outil=None, autre_compte=False, motif=None, accepte=False):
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
        env = dict(os.environ, TMPDIR='/tmp')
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
    for issue in ('échec', 'réussite'):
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
                   'compilation simulée réussie : clé supprimée à la sortie, rien affiché')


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
    temoin(depots == 4, f'workflow : {depots} dépôts d\'artefacts, tous contrôlés')
    # Campagne vide refusée par le plan.
    plan = next(e for e in w['jobs']['plan']['steps'] if e.get('id') == 'plan')
    for selection, attendu in (((False, False, False), None), ((True, False, False), ('["pkexec"]', 'linux-deb-pkexec')),
                               ((True, True, True), ('["pkexec","sudo"]', 'linux-deb-pkexec,linux-deb-sudo,linux-appimage'))):
        sortie = tempfile.NamedTemporaryFile(delete=False).name
        env = dict(os.environ, GITHUB_OUTPUT=sortie, DEB_PKEXEC=str(selection[0]).lower(), DEB_SUDO=str(selection[1]).lower(),
                   APPIMAGE=str(selection[2]).lower())
        code, texte_plan = lancer(['bash', '-e', '-c', plan['run']], env=env)
        produit = dict(l.split('=', 1) for l in open(sortie).read().split('\n') if '=' in l)
        os.remove(sortie)
        if attendu is None:
            temoin(code != 0 and 'aucun scénario' in texte_plan and not produit, 'plan : aucune case cochée → campagne refusée')
        else:
            temoin(code == 0 and produit.get('voies') == attendu[0] and produit.get('attendus') == attendu[1],
                   f"plan : sélection {selection} → {produit.get('attendus')}")


# --- 5. resume.py ------------------------------------------------------------------------------------------------
def rapport(nom, fin=True, retirer=(), statut=None, ajouter=()):
    reg = SCENARIOS[nom]
    controles = [{'id': i, 'statut': 'réussi', 'libelle': i} for i in reg['obligatoires'] if i not in retirer]
    controles += [{'id': i, 'statut': 'non couvert', 'libelle': i} for i in reg['non_couverts'] if i not in retirer]
    for i, s in (statut or {}).items():
        next(c for c in controles if c['id'] == i)['statut'] = s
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
        ('scénario attendu inconnu', {'a': [rapport('linux-appimage')]}, 'linux-appimage,windows-msi', 1, 'inconnus'),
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
                                       cwd=depot, capture_output=True, text=True, **k)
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


def main():
    tmp = tempfile.mkdtemp(prefix='fontshift-temoins-')
    try:
        temoins_garde(tmp)
        temoins_garde_inspection(tmp)
        temoins_masquage()
        temoins_compilation(tmp)
        temoins_workflow()
        temoins_resume(tmp)
        temoins_publication(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f'\ntémoins : {sum(resultats)}/{len(resultats)} réussis')
    sys.exit(0 if all(resultats) else 1)


if __name__ == '__main__':
    main()
