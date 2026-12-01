"""Banc Windows à vide (lot 6B.2b, niveau 2) : outils du banc éprouvés sur un vrai runner windows-2025, avec les
fonctions qui serviront la recette native, sans compiler, installer ni lancer Fontshift. NE VALIDE PAS LA RECETTE
NATIVE : aucun installeur, aucune application de substitution, aucune session WebDriver.

Contrôles (chacun exige une valeur relue égale à la valeur attendue, jamais la seule absence d'erreur) :
environnement (Python UTF-8, PowerShell), privilèges, shell de session (constat : partiel accepté ici, arbitrage
obligatoire avant toute campagne NSIS), Selenium épinglé, tauri-driver 2.1.0, moteur WebView2 et pilote Edge exact,
/status de tauri-driver et du pilote natif, observateur sur ces deux processus réels, registre de désinstallation,
interface de Windows Installer en lecture seule, journalisation de Windows Installer activée puis retirée, TLS
(refus, acceptation, retrait, refus de nouveau), nettoyage après un échec provoqué, nettoyage final.
Rapport distinct (rapports/banc-windows-a-vide.json) : scénario inconnu du résumé, « recette-native » toujours non
couvert. Succès seulement si chaque contrôle attendu figure une seule fois avec un statut admis (verdict).

    python e2e/recette/banc_windows.py
"""
import argparse
import glob
import importlib
import importlib.metadata
import json
import ntpath
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import uuid
from collections import Counter

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import windows as w  # noqa: E402
from commun import (ECHOUE, NON_COUVERT, PARTIEL, PORT, REUSSI, Rapport, attendre, demarrer_serveur,  # noqa: E402
                    dossier_recette, encodage_conforme, exiger_utf8, garde_secrets, systeme)

SCENARIO = 'banc-windows-a-vide'
NATURE = 'banc à vide (niveau 2) : ne valide pas la recette native'
PORT_PILOTE = 4464  # port de tauri-driver du scénario Windows ; pilote natif sur le suivant
CONTROLES = ('environnement', 'privileges', 'shell-session', 'selenium', 'tauri-driver', 'webview2-pilote', 'pilotes-status',
             'observateur', 'registre', 'windows-installer', 'journalisation-msi', 'tls-negatif', 'tls-positif', 'tls-retrait',
             'tls-apres-retrait', 'nettoyage-apres-echec', 'nettoyage-final')
NON_COUVERTS = {
    'recette-native': 'Recette native NSIS et MSI : non exécutée (banc à vide ; Fontshift ni compilé, ni installé, ni lancé)',
    'session-webview2': 'session WebDriver sur le moteur WebView2 chargé par Fontshift (browserVersion)',
    'installation-A': 'installation de A par son installeur',
    'relance': 'relance par l\'installeur (preuve_relance, filtre des installeurs)',
    'unicite': 'unicité de l\'installation (registre, produits Windows Installer de Fontshift)',
    'journaux-msi': 'événements 1033 et 1034, journaux détaillés de Windows Installer produits par une installation',
    'requete-mise-a-jour': 'requête de mise à jour et vérificateur TLS de Fontshift',
    'uac-dialogue': 'dialogue du contrôle de compte d\'utilisateur (UAC)',
    'compte-standard': 'installation et mise à jour sous un compte standard',
    'smartscreen-authenticode': 'SmartScreen et signature Authenticode des installeurs',
    'windows-client': 'Windows client (10, 11) sur un poste réel',
}
STATUTS_ADMIS = {**{c: {REUSSI} for c in CONTROLES}, 'shell-session': {REUSSI, PARTIEL},
                 **{c: {NON_COUVERT} for c in NON_COUVERTS}}
ROLES_ENFANT = ('msedgedriver', 'serveur', 'tauri-driver')  # processus laissés par l'enfant interrompu
DELAI_RESIDUS = 10  # secondes : attente bornée de la disparition des processus, sur relevés frais
ARBITRAGE_NSIS = 'shell de session absent : relance NSIS (RunAsUser) exposée ; arbitrage obligatoire avant toute campagne NSIS'


# --- fonctions pures (éprouvées par temoins.py) ----------------------------------------------------------------

def verdict(controles):
    """Succès du banc : chaque contrôle attendu présent une seule fois avec un statut admis, aucun autre contrôle
    (un contrôle absent, en double ou inattendu, dont l'arrêt du banc, est un échec). → (réussi, défauts)."""
    defauts = []
    ids = [c.get('id') if isinstance(c, dict) else None for c in controles]
    for ident, admis in STATUTS_ADMIS.items():
        n = ids.count(ident)
        if n != 1:
            defauts.append(f'{ident} : présent {n} fois')
            continue
        statut = next(c.get('statut') for c in controles if isinstance(c, dict) and c.get('id') == ident)
        if statut not in admis:
            defauts.append(f'{ident} : statut {statut!r}')
    inattendus = sorted({repr(i) for i in ids if i not in STATUTS_ADMIS})
    if inattendus:
        defauts.append('contrôles inattendus : ' + ', '.join(inattendus))
    return not defauts, defauts


def nom_normalise(nom):
    return re.sub(r'[-_.]+', '-', nom).lower()


def epingles(texte):
    """Paquets épinglés de exigences-windows.txt : {nom normalisé : version}."""
    return {nom_normalise(m.group(1)): m.group(2) for m in re.finditer(r'^([A-Za-z0-9_.-]+)==(\S+)', texte, re.MULTILINE)}


def constats_pip_check(code, sortie, noms):
    """pip check → (bloquants, étrangers). Une ligne qui concerne un paquet épinglé (noms) est bloquante ; une ligne
    d'un autre paquet (préinstallé, hors des exigences du banc) est seulement signalée. Code autre que 0 et 1, ligne
    non reconnue, ou code 1 sans constat : bloquant."""
    lignes = [x.strip() for x in sortie.splitlines() if x.strip()]
    if code == 0:
        return ([] if lignes and all(x.startswith('No broken requirements') for x in lignes) else
                [f'pip check : code 0, sortie inattendue {lignes[:3]}']), []
    if code != 1:
        return [f'pip check : code {code}'], []
    bloquants, etrangers = [], []
    for x in lignes:
        m = re.match(r'([A-Za-z0-9_.-]+) \S+ (?:requires |has requirement |is not supported)', x)
        if not m:
            bloquants.append(f'ligne non reconnue : {x[:160]}')
        elif nom_normalise(m.group(1)) in noms:
            bloquants.append(x)
        else:
            etrangers.append(x)
    if not lignes:
        bloquants.append('pip check : code 1 sans constat')
    return bloquants, etrangers


def meme_chemin(a, b):
    """Chemins Windows égaux (casse et séparateurs indifférents)."""
    return bool(a) and bool(b) and ntpath.normcase(ntpath.normpath(str(a))) == ntpath.normcase(ntpath.normpath(str(b)))


def processus_du_banc(historique, enfant, parent, ecrits, exe_tauri, exe_natif):
    """Processus laissés par l'enfant interrompu (contrôle nettoyage-apres-echec), identifiés par leur identité,
    jamais par un PID seul : l'enfant (PID connu, python.exe, parent = le banc) ; le serveur (python.exe lancé par
    l'enfant après lui, ligne de commande serveur_https.py) ; tauri-driver (exécutable attendu, lancé par l'enfant
    après lui) ; msedgedriver (exécutable choisi, lancé par ce tauri-driver après lui). Création postérieure exigée :
    un PID réutilisé n'est jamais retenu. Un PID écrit par l'enfant doit désigner le processus identifié pour son rôle
    (sinon défaut) ; un PID non écrit (enfant interrompu avant) n'empêche pas l'identification. → ({rôle : processus},
    défauts)."""
    nom = lambda h: str(h.get('nom') or '').casefold()  # noqa: E731
    enfants = [h for h in historique if h.get('pid') == enfant and h.get('ppid') == parent and nom(h) == 'python.exe']
    if len(enfants) != 1:
        return {}, [f'enfant {enfant} : {len(enfants)} processus observé(s) (python.exe lancé par le banc)']
    e, defauts = enfants[0], []

    def unique(role, filtre):
        candidats = [h for h in historique if filtre(h)]
        if len(candidats) != 1:
            defauts.append(f'{role} : {len(candidats)} processus candidat(s)')
            return None
        return candidats[0]
    serveur = unique('serveur', lambda h: nom(h) == 'python.exe' and h.get('ppid') == e['pid'] and h['debut'] >= e['debut']
                     and 'serveur_https.py' in str(h.get('cmd') or ''))
    tauri = unique('tauri-driver', lambda h: nom(h) == 'tauri-driver.exe' and h.get('ppid') == e['pid'] and h['debut'] >= e['debut']
                   and meme_chemin(h.get('exe'), exe_tauri))
    natif = unique('msedgedriver', lambda h: tauri is not None and nom(h) == 'msedgedriver.exe' and h.get('ppid') == tauri['pid']
                   and h['debut'] >= tauri['debut'] and meme_chemin(h.get('exe'), exe_natif)) if tauri else None
    identifies = {r: h for r, h in (('serveur', serveur), ('tauri-driver', tauri), ('msedgedriver', natif)) if h}
    for role, pid in sorted(ecrits.items()):
        if role not in identifies or identifies[role]['pid'] != pid:
            defauts.append(f'PID écrit pour {role} ({pid}) ne désigne pas le processus identifié de ce rôle')
    return identifies, defauts


def cle_processus(h):
    """Identité d'un processus relevé : PID, date de création, parent, nom et exécutable (casse et séparateurs
    indifférents)."""
    return (h.get('pid'), h.get('debut'), h.get('ppid'), str(h.get('nom') or '').casefold(), ntpath.normcase(str(h.get('exe') or '')))


def processus_a_arreter(vivants, identifies):
    """Processus identifiés comme ceux du banc ({rôle : processus relevé}) encore vivants avec exactement la même
    identité (cle_processus) dans un relevé récent : [(rôle, pid)]. Un PID réutilisé, ou un processus dont un trait
    diffère, n'est jamais retenu."""
    actuels = {cle_processus(h) for h in vivants}
    return [(role, h['pid']) for role, h in sorted(identifies.items()) if cle_processus(h) in actuels]


def fusionner_identites(etablies, nouvelles):
    """Identités des processus de l'enfant : celles déjà établies sont conservées ; un rôle manquant est complété par la
    nouvelle identification ; un rôle établi que la nouvelle identification attribue à un autre processus est un défaut
    (l'identité établie est gardée). → (identités, défauts)."""
    resultat, defauts = dict(etablies), []
    for role, h in sorted(nouvelles.items()):
        if role not in resultat:
            resultat[role] = h
        elif cle_processus(resultat[role]) != cle_processus(h):
            defauts.append(f"{role} : identification divergente (pid {resultat[role].get('pid')} établi, pid {h.get('pid')} proposé) ; "
                           'identité établie conservée')
    return resultat, defauts


def residus_observes(obs, filtre, delai=None):
    """Processus résiduels retenus par filtre, d'après un relevé récent et valide de l'observateur (attendre_releve :
    relevé complet postérieur à l'appel) ; attente bornée. → (restants, relevé frais). Sans relevé frais, l'absence
    n'est jamais conclue."""
    fin = time.time() + (DELAI_RESIDUS if delai is None else delai)
    while True:
        frais = obs.attendre_releve(2)
        restants = obs.vivants(filtre)
        if (frais and not restants) or time.time() >= fin:
            return restants, frais


def rapport_depose(dossier):
    """Rapport du banc présent dans le dossier validé destiné au dépôt de l'artefact : rapports/banc-windows-a-vide.json,
    JSON lisible, scénario du banc, marqueur de fin, verdict réussi enregistré et confirmé par verdict().
    → (vrai ou faux, cause)."""
    chemin = os.path.join(dossier, 'rapports', f'{SCENARIO}.json')
    try:
        with open(chemin, encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError) as e:
        return False, f'rapport du banc absent ou illisible dans le dossier validé ({type(e).__name__})'
    if not isinstance(d, dict) or d.get('scenario') != SCENARIO or not d.get('fin'):
        return False, 'rapport déposé incomplet (marqueur de fin absent) ou d\'un autre scénario'
    preuves = d.get('preuves') if isinstance(d.get('preuves'), dict) else {}
    enregistre = preuves.get('verdict') if isinstance(preuves.get('verdict'), dict) else {}
    ok, defauts = verdict(d['controles'] if isinstance(d.get('controles'), list) else [])
    if not ok or enregistre.get('reussi') is not True:
        return False, 'rapport déposé sans verdict réussi' + (' : ' + '; '.join(defauts[:3]) if defauts else '')
    return True, f'rapport du banc présent dans le dossier validé ({os.path.getsize(chemin)} octets), verdict réussi'


def status_conforme(reponse, version=None):
    """Réponse de /status d'un pilote WebDriver : HTTP 200, JSON, value.ready vrai ; version : value.build.version
    égale (premier mot) à la version attendue."""
    code, corps = reponse
    valeur = corps.get('value') if isinstance(corps, dict) else None
    if code != 200 or not isinstance(valeur, dict) or valeur.get('ready') is not True:
        return False
    return version is None or str((valeur.get('build') or {}).get('version') or '').split(' ')[0] == version


def commande_pilote(port, natif):
    """Commande de tauri-driver identique à celle de commun.Pilote (pilote natif imposé), sans session."""
    return [os.environ.get('TAURI_DRIVER', 'tauri-driver')] + ['--port', str(port), '--native-port', str(port + 1)] + ['--native-driver', natif]


def nouveau_rapport(chemin):
    """Rapport du banc, distinct de toute recette : scénario inconnu du résumé, nature déclarée, « recette-native »
    non couvert en premier, puis les autres limites."""
    r = Rapport(SCENARIO, chemin, nature=NATURE, runner='windows-2025', base=os.environ.get('GITHUB_SHA', ''))
    for ident, libelle in NON_COUVERTS.items():
        r.ajouter(ident, NON_COUVERT, libelle, 'hors du périmètre du banc à vide')
    return r


# --- outils d'exécution ----------------------------------------------------------------------------------------

def controle(r, ident, libelle, fn):
    """Exécute un contrôle → (statut, détail) ; une exception est un échec du contrôle, jamais un arrêt du banc."""
    try:
        statut, detail = fn()
    except Exception as e:  # noqa: BLE001
        statut, detail = ECHOUE, f'{type(e).__name__} : {e}'
    r.ajouter(ident, statut, libelle, detail)
    return statut


def ok_ou_echec(condition):
    return REUSSI if condition else ECHOUE


def lire_status(port):
    ouvreur = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with ouvreur.open(f'http://127.0.0.1:{port}/status', timeout=2) as rep:
        return rep.status, json.loads(w.decoder(rep.read(), f'/status {port}'))


def port_ouvert(port):
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(('127.0.0.1', port)) == 0


def politique_msi():
    """Stratégie Logging de Windows Installer : valeur et type (None si absente), relus dans le registre."""
    return w.powershell_json(
        "$k = Get-Item -LiteralPath 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\Installer' -ErrorAction SilentlyContinue; "
        "$v = if ($k) { $k.GetValue('Logging') } else { $null }; "
        "$t = if ($null -ne $v) { $k.GetValueKind('Logging').ToString() } else { $null }; "
        "ConvertTo-Json -InputObject @{ valeur = $v; type = $t } -Compress")


def nom_proc(h):
    return str(h.get('nom') or '').casefold()


def lire_pids(fichier):
    ecrits = {}
    if os.path.isfile(fichier):
        for ligne in open(fichier, encoding='utf-8').read().splitlines():
            role, _, pid = ligne.partition(' ')
            if role and pid.isdigit():
                ecrits[role] = int(pid)
    return ecrits


def identifier_enfant(etat):
    """Processus de l'enfant interrompu identifiés (processus_du_banc) sur l'historique de l'observateur et conservés
    dans l'état du banc (etat['enfant']['identifies']) pour le nettoyage final ; identités déjà établies conservées
    (fusionner_identites). → défauts d'identification (aussi conservés dans etat['enfant']['defauts'])."""
    e = etat['enfant']
    nouvelles, defauts = processus_du_banc(etat['obs'].instantane(), e['pid'], os.getpid(), lire_pids(e['fichier']), etat['exe_tauri'],
                                           etat['pilote']['chemin'])
    e['identifies'], ecarts = fusionner_identites(e.get('identifies') or {}, nouvelles)
    e['defauts'] = defauts + ecarts
    return e['defauts']


def arreter_enfant(etat):
    """Arrête les processus de l'enfant encore vivants, un par un : avant chaque arrêt, relevé récent et valide de
    l'observateur et identité revérifiée (processus_a_arreter) ; sans relevé frais, rien n'est arrêté. Identification
    absente ou partielle (arrêt du banc avant elle, rôle manquant) : refaite d'abord, identités établies conservées,
    défauts d'identification rapportés. Jamais un processus étranger au banc. → (arrêtés [(rôle, pid)], défauts)."""
    enfant, obs = etat.get('enfant'), etat.get('obs')
    if not enfant:
        return [], []
    if not obs or not obs.attendre_releve(2):
        return [], ['aucun relevé récent et valide de l\'observateur : processus de l\'enfant non arrêtés']
    defauts, arretes = [], []
    if set(enfant.get('identifies') or {}) != set(ROLES_ENFANT):  # identification absente ou partielle : refaite
        defauts += identifier_enfant(etat)
    for role, h in sorted((enfant.get('identifies') or {}).items()):
        if not obs.attendre_releve(2):  # relevé frais avant chaque arrêt
            defauts.append(f'{role} : aucun relevé récent et valide avant l\'arrêt ; non arrêté')
            continue
        if processus_a_arreter(obs.vivants(lambda x: True), {role: h}):  # identité revérifiée juste avant cet arrêt
            w.tuer(h['pid'], arbre=False)
            arretes.append((role, h['pid']))
    return arretes, defauts


# --- contrôles -------------------------------------------------------------------------------------------------

def environnement():
    texte = 'é → ≠ ✓ 字'
    relu = w.powershell('[Console]::Out.Write($env:RECETTE_TEXTE)', {'RECETTE_TEXTE': texte})
    version = w.powershell('[Console]::Out.Write($PSVersionTable.PSVersion.ToString())')
    flux = (getattr(sys.stdout, 'encoding', None), getattr(sys.stderr, 'encoding', None))
    ok = relu == texte and encodage_conforme(sys.flags.utf8_mode, *flux)
    return ok_ou_echec(ok), (f'mode UTF-8 {sys.flags.utf8_mode}, sorties {flux[0]} et {flux[1]} ; texte non ASCII relu par PowerShell '
                             f'{"identique" if relu == texte else repr(relu)} ; PowerShell {version} ; image {systeme().get("image")}')


def privileges(etat):
    ctx = etat['contexte'] = w.contexte_privileges() or {}
    sans_dialogue = ctx.get('eleve') and (ctx.get('EnableLUA') == 0 or ctx.get('ConsentPromptBehaviorAdmin') == 0)
    return ok_ou_echec(sans_dialogue), (f"compte {ctx.get('compte')}, élevé {ctx.get('eleve')} (Administrateurs actifs {ctx.get('administrateur')}, "
                                        f"intégrité {ctx.get('integrite')}), EnableLUA {ctx.get('EnableLUA')}, ConsentPromptBehaviorAdmin "
                                        f"{ctx.get('ConsentPromptBehaviorAdmin')}, FilterAdministratorToken {ctx.get('FilterAdministratorToken')}, "
                                        f"session {ctx.get('session')}")


def shell_session(etat):
    ctx = etat['contexte']
    present = ctx.get('shell') is True and isinstance(ctx.get('explorer'), int) and ctx['explorer'] >= 1
    detail = f"fenêtre du shell {ctx.get('shell')}, processus explorer {ctx.get('explorer')}"
    return (REUSSI, detail) if present else (PARTIEL, f'{detail} ; {ARBITRAGE_NSIS}')


def selenium():
    attendus = epingles(open(os.path.join(ICI, 'exigences-windows.txt'), encoding='utf-8').read())
    ecarts = []
    for nom, version in sorted(attendus.items()):
        try:
            installee = importlib.metadata.version(nom)
        except importlib.metadata.PackageNotFoundError:
            installee = None
        if installee != version:
            ecarts.append(f'{nom} {installee} au lieu de {version}')
    r = subprocess.run([sys.executable, '-m', 'pip', 'check'], capture_output=True, timeout=120)
    bloquants, etrangers = constats_pip_check(r.returncode, w.decoder(r.stdout, 'pip check'), set(attendus))
    for module, nom in (('selenium.webdriver', 'Remote'), ('selenium.webdriver.common.by', 'By'),  # imports de commun.Pilote
                        ('selenium.webdriver.common.options', 'ArgOptions'), ('selenium.webdriver.remote.file_detector', 'UselessFileDetector')):
        getattr(importlib.import_module(module), nom)
    ok = len(attendus) == 17 and not ecarts and not bloquants
    return ok_ou_echec(ok), (f'{len(attendus)} paquets épinglés, versions installées {"conformes" if not ecarts else ecarts} ; pip check : '
                             f'{bloquants or "aucun constat sur les paquets épinglés"} ; constats étrangers aux exigences du banc '
                             f'(signalés, non bloquants) : {etrangers or "aucun"} ; imports de commun.Pilote réussis')


def tauri_driver(etat):
    r = subprocess.run(['cargo', 'install', '--list'], capture_output=True, timeout=60)
    liste = w.decoder(r.stdout, 'cargo install --list')
    exe = etat['exe_tauri'] = shutil.which(os.environ.get('TAURI_DRIVER', 'tauri-driver'))
    ok = r.returncode == 0 and re.search(r'^tauri-driver v2\.1\.0:', liste, re.MULTILINE) is not None and bool(exe)
    return ok_ou_echec(ok), f"cargo install --list : {[x for x in liste.splitlines() if x.startswith('tauri-driver')]} ; exécutable {exe}"


def webview2_pilote(etat, rec):
    moteur, moteurs = w.version_webview2()
    if not moteur:
        return ECHOUE, f'moteur WebView2 absent ({moteurs}) : la recette native l\'exige avant l\'installation de A'
    pilote = etat['pilote'] = w.pilote_edge(moteur, os.path.join(rec, 'outils'))
    relue = w._version_pilote(pilote['chemin'])
    ok = pilote['version'] == moteur and relue == moteur
    signature = pilote.get('signature')
    return ok_ou_echec(ok), (f"moteur {moteur} ({[m['cle'] for m in moteurs]}) ; pilote {relue} ({pilote['source']}) {pilote['chemin']}"
                             + (f", signature {signature.get('statut')} {signature.get('sujet')}" if signature else ''))


def pilotes_status(etat, rec):
    natif = etat['pilote']['chemin']
    journal = os.path.join(rec, 'journaux', 'banc', 'tauri-driver.log')
    etat['t_pilote'] = time.time()
    with open(journal, 'w', encoding='utf-8') as sortie:
        etat['proc_pilote'] = subprocess.Popen(commande_pilote(PORT_PILOTE, natif), stdout=sortie, stderr=subprocess.STDOUT)
    tauri = attendre(lambda: (lambda x: x if status_conforme(x) else None)(lire_status(PORT_PILOTE)), 15)
    natif_rep = attendre(lambda: (lambda x: x if status_conforme(x, etat['pilote']['version']) else None)(lire_status(PORT_PILOTE + 1)), 15)
    ok = bool(tauri) and bool(natif_rep)
    version = (((natif_rep or (0, {}))[1].get('value') or {}).get('build') or {}).get('version')
    return ok_ou_echec(ok), (f"tauri-driver /status {'prêt' if tauri else 'sans réponse conforme en 15 s'} ; pilote natif /status "
                             f"{'prêt, build ' + str(version) if natif_rep else 'sans réponse conforme en 15 s'} (attendu {etat['pilote']['version']})")


def observateur(etat):
    obs, proc = etat['obs'], etat['proc_pilote']
    obs.attendre_releve()
    hist = obs.instantane()
    tauri = [h for h in hist if nom_proc(h) == 'tauri-driver.exe' and h['pid'] == proc.pid]
    natif = [h for h in hist if tauri and nom_proc(h) == 'msedgedriver.exe' and h['ppid'] == tauri[0]['pid'] and h['debut'] >= tauri[0]['debut']]
    defauts = []
    if len(tauri) != 1 or tauri[0]['ppid'] != os.getpid() or not meme_chemin(tauri[0].get('exe'), etat['exe_tauri']) \
            or tauri[0]['debut'] < etat['t_pilote'] - 1:
        defauts.append(f'tauri-driver non conforme {tauri}')
    if len(natif) != 1 or not meme_chemin(natif[0].get('exe'), etat['pilote']['chemin']):
        defauts.append(f'msedgedriver non conforme {natif}')
    cles = {cle_processus(h) for h in tauri + natif}
    w.tuer(proc.pid)
    restants, frais = residus_observes(obs, lambda h: cle_processus(h) in cles)
    finis = frais and not restants
    fermes = attendre(lambda: not port_ouvert(PORT_PILOTE) and not port_ouvert(PORT_PILOTE + 1) or None, 10)
    if not finis:
        defauts.append(f'fin des pilotes non établie sur un relevé frais dans les 10 s suivant l\'arrêt (relevé frais {frais})')
    if not fermes:
        defauts.append('ports des pilotes encore ouverts')
    if obs.illisibles:
        defauts.append(f'{obs.illisibles} relevé(s) illisible(s)')
    return ok_ou_echec(not defauts), (f"tauri-driver pid {tauri[0]['pid'] if tauri else '?'} (parent : le banc) → msedgedriver pid "
                                      f"{natif[0]['pid'] if natif else '?'} ({natif[0].get('exe') if natif else '?'}) ; fin observée {bool(finis)}, "
                                      f"ports fermés {bool(fermes)} ; relevés {obs.releves}, en erreur {obs.erreurs} (tolérés), illisibles "
                                      f"{obs.illisibles}" + (f" ; défauts : {defauts}" if defauts else ''))


def registre():
    entrees = w.entrees_desinstallation()
    valides = all(isinstance(e, dict) and e.get('ruche') in ('HKLM', 'HKCU') and e.get('vue') in ('64', '32') and e.get('cle') for e in entrees)
    compte = Counter((e.get('ruche'), e.get('vue')) for e in entrees if isinstance(e, dict))
    fontshift = [e for e in entrees if isinstance(e, dict) and str(e.get('DisplayName') or '').casefold() == w.NOM_PRODUIT.casefold()]
    ok = valides and compte[('HKLM', '64')] + compte[('HKLM', '32')] > 0 and not fontshift
    return ok_ou_echec(ok), (f"{len(entrees)} entrées : " + ', '.join(f'{r} {v} bits {n}' for (r, v), n in sorted(compte.items()))
                             + f" ; entrées Fontshift : {len(fontshift)} (aucune attendue)" + ('' if valides else ' ; entrée invalide'))


def windows_installer(etat):
    """Positif (produit réellement installé, retrouvé par son code de mise à niveau) et négatif (GUID aléatoire) évalués
    indépendamment : une erreur du négatif fait échouer le contrôle sans masquer le positif ; la première erreur des
    tentatives positives est conservée au détail (recette nº 9)."""
    paquets = sorted(glob.glob(os.path.join(w.racine_systeme(), 'Installer', '*.msi')))[:20]
    trouve, illisibles, premiere = None, 0, None
    for p in paquets:
        try:
            code = w.propriete_msi(p, 'ProductCode')
            if not code or w.etat_produit_msi(code) != 5:
                continue
            amont = w.propriete_msi(p, 'UpgradeCode')
            if not amont:
                continue
            lies = w.produits_msi(amont)
        except RuntimeError as e:
            illisibles += 1
            premiere = premiere or f'{os.path.basename(p)} : {type(e).__name__} : {e}'
            continue
        trouve = (os.path.basename(p), code, amont, lies)
        break
    aleatoire = '{' + str(uuid.uuid4()).upper() + '}'
    try:
        etat_inconnu, lies_inconnu, erreur_inconnu = w.etat_produit_msi(aleatoire), w.produits_msi(aleatoire), None
    except Exception as e:  # noqa: BLE001 — erreur du négatif : échec du contrôle, positif conservé au détail
        etat_inconnu, lies_inconnu, erreur_inconnu = None, None, f'{type(e).__name__} : {e}'
    evenements = w.journal_msi(etat['t_debut'])
    positif = trouve is not None and any(str(x.get('code') or '').casefold() == trouve[1].casefold() for x in trouve[3])
    ok = positif and erreur_inconnu is None and etat_inconnu == -1 and lies_inconnu == [] and isinstance(evenements, list)
    detail = (f"produit installé {trouve[1]} (paquet en cache {trouve[0]}, code de mise à niveau {trouve[2]}) : ProductState 5, "
              f"RelatedProducts {[x.get('code') for x in trouve[3]]}" if trouve else f'aucun paquet en cache exploitable parmi {len(paquets)}')
    if illisibles:
        detail += f' ; paquets illisibles {illisibles}, première erreur : {premiere}'
    negatif = f'erreur {erreur_inconnu}' if erreur_inconnu else f'ProductState {etat_inconnu}, RelatedProducts {lies_inconnu}'
    return ok_ou_echec(ok), detail + f" ; GUID aléatoire : {negatif} ; journal MsiInstaller : {len(evenements)} événement(s)"


def journalisation_msi(etat, rec):
    avant = politique_msi()
    if avant.get('valeur') is not None:
        return ECHOUE, f'stratégie Logging déjà présente au départ ({avant}) : état du runner inattendu'
    w.politique_journal_msi(True)
    pendant = politique_msi()
    journaux = w.journaux_msi(etat['t_debut'], os.path.join(rec, 'journaux', 'banc', 'msi'))
    w.politique_journal_msi(False)
    apres = politique_msi()
    ok = pendant == {'valeur': 'voicewarmupx', 'type': 'String'} and apres.get('valeur') is None
    return ok_ou_echec(ok), f'avant {avant}, activée {pendant}, retirée {apres} ; journaux détaillés trouvés : {len(journaux)}'


def tls_negatif(etat, rec):
    site = os.path.join(rec, 'publication', 'site-banc')  # site vide : aucun installeur, aucun manifeste
    os.makedirs(site, exist_ok=True)
    presentes = w.autorites_presentes()
    etat['serveur'] = demarrer_serveur(rec, site)
    statut, detail = w.classer_tls(w.diagnostic_tls(PORT), autorite=False)
    if presentes:
        return ECHOUE, f'autorité de recette déjà présente au départ : {presentes} ; {detail}'
    return statut, detail


def tls_positif(etat, rec):
    with open(os.path.join(rec, 'tls', 'ca.json'), encoding='utf-8') as f:
        ca = json.load(f)
    w.importer_autorite(os.path.join(rec, 'tls', 'ca.pem'))
    presentes = w.autorites_presentes()
    statut, detail = w.classer_tls(w.diagnostic_tls(PORT), autorite=True)
    contraintes = 'critical' in ca['controle_openssl'] and 'DNS:localhost' in ca['controle_openssl'] and 'IP:127.0.0.1' in ca['controle_openssl']
    if statut == REUSSI and not (contraintes and any(ca['sha1'] in x for x in presentes)):
        statut = ECHOUE
    return statut, f"{ca['sujet']}, empreinte {ca['sha1']} ; {' '.join(ca['controle_openssl'].split())} ; magasins {presentes} ; {detail}"


def tls_retrait():
    restantes = w.retirer_autorites()
    return ok_ou_echec(not restantes), f'restantes : {restantes}' if restantes else 'aucune autorité de recette dans les quatre magasins'


def tls_apres_retrait(etat, rec):
    statut, detail = w.classer_tls(w.diagnostic_tls(PORT), autorite=False)
    etat['serveur'].terminate()
    etat['serveur'].wait(10)
    shutil.copy(os.path.join(rec, 'journaux', 'serveur.log'), os.path.join(rec, 'journaux', 'banc', 'serveur-tls.log'))
    return statut, 'confiance effectivement retirée : ' + detail


def nettoyage_apres_echec(etat, rec):
    """Échec provoqué : l'enfant pose les résidus d'une recette en cours, écrit le PID du serveur, lance tauri-driver
    puis s'arrête brutalement avant d'écrire le sien. Ses processus, identifiés (processus_du_banc), sont conservés
    dans l'état du banc pour le nettoyage final et arrêtés quoi qu'il arrive (finally), y compris si
    nettoyage_windows.py (le script de l'étape always()) échoue ou dépasse son délai ; jamais un autre processus."""
    obs = etat['obs']
    fichier = os.path.join(rec, 'journaux', 'banc', 'pids-enfant.txt')
    if os.path.exists(fichier):
        os.remove(fichier)
    enfant = subprocess.Popen([sys.executable, os.path.abspath(__file__), '--interrompre', fichier, etat['pilote']['chemin']],
                              stdout=open(os.path.join(rec, 'journaux', 'banc', 'enfant.log'), 'w', encoding='utf-8'), stderr=subprocess.STDOUT)
    etat['enfant'] = {'pid': enfant.pid, 'fichier': fichier, 'identifies': {}}  # conservé pour le nettoyage final
    identifies, defauts, residus, probant, net_code, net_sortie = {}, [], {}, False, None, ''
    try:
        try:
            code = enfant.wait(120)
        except subprocess.TimeoutExpired:
            enfant.kill()
            code = 'délai dépassé'
        obs.attendre_releve()
        defauts = identifier_enfant(etat)
        identifies = etat['enfant']['identifies']
        residus = {'autorites': w.autorites_presentes(), 'politique': politique_msi().get('valeur'),
                   'ports': {p: port_ouvert(p) for p in (PORT, PORT_PILOTE)}, 'roles': sorted(identifies)}
        probant = (bool(residus['autorites']) and residus['politique'] == 'voicewarmupx' and all(residus['ports'].values())
                   and residus['roles'] == ['msedgedriver', 'serveur', 'tauri-driver'])
        try:
            net = subprocess.run([sys.executable, os.path.join(ICI, 'nettoyage_windows.py')], capture_output=True, timeout=120)
            net_code = net.returncode
            net_sortie = w.decoder(net.stdout, 'nettoyage').strip()[-200:]
        except (subprocess.TimeoutExpired, OSError) as e:
            net_code = type(e).__name__
    finally:  # quoi qu'il arrive : processus de l'enfant arrêtés, identité revérifiée sur un relevé récent et valide
        arretes, defauts_arret = arreter_enfant(etat)
    cles = {cle_processus(h) for h in identifies.values()}
    restants, frais = residus_observes(obs, lambda h: cle_processus(h) in cles)
    fermes = attendre(lambda: not port_ouvert(PORT) and not port_ouvert(PORT_PILOTE) or None, 10)
    apres = {'autorites': w.autorites_presentes(), 'politique': politique_msi().get('valeur')}
    ok = (code == 3 and probant and not defauts and net_code == 0 and not defauts_arret and not apres['autorites']
          and apres['politique'] is None and frais and not restants and bool(fermes))
    return ok_ou_echec(ok), (f"enfant arrêté brutalement (code {code}) ; PID écrits {lire_pids(fichier)} ; processus identifiés "
                             f"{ {r: h['pid'] for r, h in identifies.items()} } ; défauts {defauts or 'aucun'} ; résidus avant nettoyage {residus} "
                             f"(probant {probant}) ; nettoyage_windows.py : {net_code} {net_sortie} ; arrêtés {arretes} {defauts_arret or ''} ; "
                             f"après : autorités {apres['autorites']}, stratégie {apres['politique']}, relevé frais {frais}, "
                             f"processus restants {[h['pid'] for h in restants]}, ports fermés {bool(fermes)}")


def nettoyage_final(etat):
    """Bloc final du banc : pilotes et serveur du banc arrêtés, processus de l'enfant encore vivants arrêtés après
    vérification de leur identité, stratégie et autorité retirées, puis relus ; absence de processus résiduels conclue
    seulement sur un relevé récent et valide de l'observateur."""
    obs, defauts = etat.get('obs'), []
    proc = etat.get('proc_pilote')
    if proc and proc.poll() is None:
        w.tuer(proc.pid)
    if etat.get('serveur') and etat['serveur'].poll() is None:
        etat['serveur'].terminate()
    arretes, defauts_arret = arreter_enfant(etat)
    defauts += defauts_arret
    w.politique_journal_msi(False)
    restantes = w.retirer_autorites()
    politique = politique_msi().get('valeur')
    restants = []
    if obs:
        cles = {cle_processus(h) for h in ((etat.get('enfant') or {}).get('identifies') or {}).values()}
        restants, frais = residus_observes(obs, lambda h: (nom_proc(h) in w.PILOTES and h['debut'] >= etat['t_debut'] - 1) or cle_processus(h) in cles)
        if not frais:
            defauts.append('aucun relevé récent et valide de l\'observateur : absence de processus résiduels non établie')
    else:
        defauts.append('observateur absent : processus résiduels non contrôlés')
    fermes = attendre(lambda: not any(port_ouvert(p) for p in (PORT, PORT_PILOTE, PORT_PILOTE + 1)) or None, 10)
    if restantes:
        defauts.append(f'autorités restantes {restantes}')
    if politique is not None:
        defauts.append(f'stratégie Logging restante {politique}')
    if restants:
        defauts.append(f"processus du banc encore actifs {[(h['nom'], h['pid']) for h in restants]}")
    if not fermes:
        defauts.append('ports 8443, 4464 ou 4465 encore ouverts')
    detail = 'aucune autorité, aucune stratégie, aucun processus du banc actif (relevé frais), ports fermés' if not defauts else '; '.join(defauts)
    return ok_ou_echec(not defauts), detail + (f' ; processus de l\'enfant arrêtés ici : {arretes}' if arretes else '')


def interrompre(fichier, natif):
    """Sous-mode du contrôle nettoyage-apres-echec : résidus d'une recette en cours, puis arrêt brutal."""
    rec = dossier_recette()
    w.importer_autorite(os.path.join(rec, 'tls', 'ca.pem'))
    w.politique_journal_msi(True)
    serveur = demarrer_serveur(rec, os.path.join(rec, 'publication', 'site-banc'))
    with open(fichier, 'a', encoding='utf-8') as f:
        f.write(f'serveur {serveur.pid}\n')
    subprocess.Popen(commande_pilote(PORT_PILOTE, natif), stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    attendre(lambda: lire_status(PORT_PILOTE), 15)
    os._exit(3)  # aucun bloc final ; PID de tauri-driver volontairement jamais écrit


def resume_etape(r, ok, defauts):
    controles = r.data['controles']
    shell = next((c['statut'] for c in controles if c['id'] == 'shell-session'), None)
    lignes = ['## Banc Windows à vide (niveau 2) — ne valide pas la recette native', '',
              f"Verdict du banc : {'réussi' if ok else 'échoué'} (chaque contrôle attendu présent une seule fois avec un statut admis). "
              'Recette native : non exécutée.', '']
    if shell == PARTIEL:
        lignes += [f'**{ARBITRAGE_NSIS}.**', '']
    if defauts:
        lignes += ['Défauts : ' + ' ; '.join(defauts), '']
    lignes += ['| Contrôle | Statut | Libellé |', '|---|---|---|'] + [f"| {c['id']} | {c['statut']} | {c['libelle']} |" for c in controles]
    texte = '\n'.join(lignes) + '\n'
    print(texte)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f:
            f.write(texte)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--interrompre', nargs=2, metavar=('FICHIER_PIDS', 'PILOTE_NATIF'))
    a.add_argument('--verifier-depot', metavar='DOSSIER_VALIDE')
    args = a.parse_args()
    exiger_utf8()
    garde_secrets()
    if args.verifier_depot:  # étape du workflow, après le garde des résultats, si le banc a réussi
        ok, cause = rapport_depose(args.verifier_depot)
        print(cause if ok else f'::error::{cause}')
        sys.exit(0 if ok else 1)
    if os.name != 'nt':
        sys.exit('banc Windows à vide : à exécuter sous Windows')
    if args.interrompre:
        interrompre(*args.interrompre)
    rec = dossier_recette()
    os.makedirs(os.path.join(rec, 'journaux', 'banc'), exist_ok=True)
    r = nouveau_rapport(os.path.join(rec, 'rapports', f'{SCENARIO}.json'))
    etat, erreur = {'t_debut': time.time()}, None
    try:
        controle(r, 'environnement', 'Python en UTF-8, PowerShell : texte non ASCII relu à l\'identique', environnement)
        controle(r, 'privileges', 'compte administrateur sans dialogue d\'élévation (critère du scénario natif)', lambda: privileges(etat))
        controle(r, 'shell-session', 'shell de session présent (constat ; partiel : arbitrage obligatoire avant NSIS)', lambda: shell_session(etat))
        controle(r, 'selenium', 'Selenium et dépendances épinglés : versions exactes, pip check, imports du pilote', selenium)
        controle(r, 'tauri-driver', 'tauri-driver 2.1.0 compilé sur le runner', lambda: tauri_driver(etat))
        controle(r, 'webview2-pilote', 'moteur WebView2 présent, msedgedriver de sa version exacte', lambda: webview2_pilote(etat, rec))
        etat['obs'] = w.Observateur(['tauri-driver.exe', 'msedgedriver.exe', 'python.exe'])
        controle(r, 'pilotes-status', 'tauri-driver démarré (commande de commun.Pilote) : /status de tauri-driver et du pilote natif',
                 lambda: pilotes_status(etat, rec))
        controle(r, 'observateur', 'observateur : tauri-driver et msedgedriver réels, parenté, exécutables, fin après arrêt', lambda: observateur(etat))
        controle(r, 'registre', 'registre de désinstallation (quatre emplacements) lu, aucune entrée Fontshift', registre)
        controle(r, 'windows-installer', 'Windows Installer en lecture seule : produit réel, GUID inconnu, journal', lambda: windows_installer(etat))
        controle(r, 'journalisation-msi', 'journalisation de Windows Installer : absente, activée, retirée (relue)', lambda: journalisation_msi(etat, rec))
        controle(r, 'tls-negatif', 'sans l\'autorité de recette : HTTPS refusé par la validation du certificat', lambda: tls_negatif(etat, rec))
        controle(r, 'tls-positif', 'autorité de recette dans le magasin racine de la machine : HTTPS accepté', lambda: tls_positif(etat, rec))
        controle(r, 'tls-retrait', 'autorité de recette retirée des magasins', tls_retrait)
        controle(r, 'tls-apres-retrait', 'après le retrait : HTTPS de nouveau refusé', lambda: tls_apres_retrait(etat, rec))
        controle(r, 'nettoyage-apres-echec', 'échec provoqué : résidus réels, nettoyage limité aux processus du banc', lambda: nettoyage_apres_echec(etat, rec))
    except Exception as e:  # noqa: BLE001
        erreur = f'{type(e).__name__} : {e}'
    finally:
        controle(r, 'nettoyage-final', 'nettoyage du banc : aucune autorité, aucune stratégie, aucun pilote, ports fermés', lambda: nettoyage_final(etat))
        if etat.get('obs'):
            r.preuve('observateur', {'releves': etat['obs'].releves, 'releves_en_erreur': etat['obs'].erreurs, 'lignes_illisibles': etat['obs'].illisibles})
            etat['obs'].arreter()
    r.terminer(erreur)
    ok, defauts = verdict(r.data['controles'])
    r.preuve('verdict', {'reussi': ok, 'defauts': defauts, 'nature': NATURE})
    resume_etape(r, ok, defauts)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
