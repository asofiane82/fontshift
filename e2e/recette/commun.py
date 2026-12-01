"""Banc de recette partagé (lot 6B) : outils communs aux scénarios.

Rapport : un fichier JSON par scénario, chaque contrôle avec l'un des quatre statuts ci-dessous. Une compilation
réussie n'est jamais un contrôle réussi : seuls comptent les contrôles exécutés sur l'application installée.
Aucun secret : la clé de test reste dans le dossier de travail de la recette (jamais lue ici). Autorité de recette :
sous Linux, transmise à l'application par SSL_CERT_FILE (rien d'installé dans le système) ; sous Windows, le
vérificateur TLS ne lit que le magasin du système : autorité à contraintes de noms (localhost, 127.0.0.1), valable un
jour, importée dans le magasin racine de la machine de recette pour le seul scénario, puis retirée quelle que soit
l'issue (windows.py, nettoyage_windows.py).
"""
import codecs
import hashlib
import json
import os
import platform
import ssl
import subprocess
import sys
import time
import urllib.request

REUSSI, ECHOUE, PARTIEL, NON_COUVERT = 'réussi', 'échoué', 'partiel', 'non couvert'
STATUTS = (REUSSI, ECHOUE, PARTIEL, NON_COUVERT)
RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PORT = 8443
ORIGINE = f'https://localhost:{PORT}'
VERSION_A, VERSION_B = '1.6.0-recette.1', '1.6.0-recette.2'  # Linux ; Windows : etat.json (preparer.py --versions)
CLE_PRODUCTION = 'A8FB709CA44EBE03'


# Contrôles attendus de chaque scénario (resume.py refuse un rapport auquel il en manque un). Les « non couverts »
# déclarés doivent figurer au rapport avec ce statut : la limite est écrite, jamais passée sous silence.
PARCOURS = ('manifeste', 'installation-A', 'lancement-A', 'version-A', 'verification-auto', 'preferences-A', 'conversion',
            'artefact-altere', 'proposee', 'telechargement', 'installation-B', 'voie', 'redemarrage-propose', 'redemarrage',
            'version-B', 'preferences-B', 'a-jour', 'a-jour-manuel')
SCENARIOS = {
    'linux-deb-pkexec': {'obligatoires': ('voie-preparee',) + PARCOURS, 'non_couverts': ('dialogue-authentification',)},
    'linux-deb-sudo': {'obligatoires': ('voie-preparee',) + PARCOURS, 'non_couverts': ('mot-de-passe-graphique',)},
    'linux-appimage': {'obligatoires': PARCOURS, 'non_couverts': ()},
}
# Windows (lot 6B.2) : installation différée (« Installer et redémarrer »), relance par l'installeur lui-même.
PARCOURS_WINDOWS = ('contexte', 'tls-sans-autorite', 'tls-autorite', 'empreintes', 'pilote-compatible', 'manifeste', 'installation-A',
                    'lancement-A', 'version-A', 'verification-auto', 'langue', 'preferences-A', 'conversion', 'artefact-altere',
                    'proposee', 'telechargement', 'pret-avant-installation', 'installation-explicite', 'redemarrage', 'installation-B',
                    'produit-unique', 'voie', 'version-B', 'preferences-B', 'a-jour', 'a-jour-manuel', 'port-debogage-ferme',
                    'autorite-retiree')
LIMITES_WINDOWS = ('uac-dialogue', 'compte-standard', 'smartscreen-authenticode', 'windows-client')
SCENARIOS.update({
    'windows-nsis': {'obligatoires': PARCOURS_WINDOWS, 'non_couverts': LIMITES_WINDOWS},
    'windows-msi': {'obligatoires': PARCOURS_WINDOWS, 'non_couverts': LIMITES_WINDOWS},
})


def dossier_recette():
    """Dossier de travail de la recette (hors du dépôt) : RECETTE_DIR, sinon RUNNER_TEMP/recette, sinon /tmp."""
    d = os.environ.get('RECETTE_DIR') or os.path.join(os.environ.get('RUNNER_TEMP', '/tmp'), 'fontshift-recette')
    os.makedirs(d, exist_ok=True)
    return d


def encodage_conforme(utf8_mode, *encodages):
    """Mode UTF-8 de Python actif et flux standard en UTF-8."""
    return bool(utf8_mode) and all(e and codecs.lookup(e).name == 'utf-8' for e in encodages)


def exiger_utf8(systeme=None):
    """Windows : le banc écrit des messages en UTF-8 (« → », « ≠ »…) et lit des sorties UTF-8 (Node, PowerShell).
    Sans PYTHONUTF8=1 et PYTHONIOENCODING=utf-8 (posés par les jobs Windows de recette.yml), Python écrirait en
    cp1252 et échouerait au premier caractère hors de cette page de code : arrêt immédiat, avec la cause."""
    if (systeme or os.name) != 'nt':
        return
    flux = (getattr(sys.stdout, 'encoding', None), getattr(sys.stderr, 'encoding', None))
    if not encodage_conforme(sys.flags.utf8_mode, *flux):
        sys.exit(f'encodage refuse : mode UTF-8 {sys.flags.utf8_mode}, sorties {flux[0]} et {flux[1]} ; '
                 'PYTHONUTF8=1 et PYTHONIOENCODING=utf-8 requis sous Windows (voir recette.yml)')


def versions(rec):
    """Versions A et B de la recette : celles de etat.json (preparer.py --versions), sinon celles de Linux."""
    try:
        with open(os.path.join(rec, 'etat.json'), encoding='utf-8') as f:
            va, vb = json.load(f)['versions']
        return va, vb
    except (OSError, ValueError, KeyError, TypeError):
        return VERSION_A, VERSION_B


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for bloc in iter(lambda: f.read(1 << 20), b''):
            h.update(bloc)
    return h.hexdigest()


def attendre(fn, delai, pas=0.25):
    fin = time.time() + delai
    while time.time() < fin:
        try:
            v = fn()
            if v:
                return v
        except Exception:
            pass
        time.sleep(pas)
    return None


class Rapport:
    """Contrôles d'un scénario, écrits au fur et à mesure (un arrêt brutal laisse un rapport lisible)."""

    def __init__(self, scenario, chemin, **meta):
        self.chemin = chemin
        self.data = {'scenario': scenario, 'debut': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'systeme': systeme(),
                     'meta': meta, 'controles': [], 'limites': []}
        self._ecrire()

    def ajouter(self, ident, statut, libelle, detail=''):
        assert statut in STATUTS, statut
        self.data['controles'].append({'id': ident, 'statut': statut, 'libelle': libelle, 'detail': detail})
        print(f'{statut.upper():12} {libelle}' + (f' — {detail}' if detail else ''), flush=True)
        self._ecrire()

    def verifier(self, ident, condition, libelle, detail=''):
        self.ajouter(ident, REUSSI if condition else ECHOUE, libelle, detail)
        return bool(condition)

    def limite(self, texte):
        self.data['limites'].append(texte)
        self._ecrire()

    def preuve(self, cle, valeur):
        """Preuve brute conservée au rapport (empreintes, registre, processus, événements) : aucune valeur secrète."""
        self.data.setdefault('preuves', {})[cle] = valeur
        self._ecrire()

    def terminer(self, erreur=None):
        if erreur:
            self.ajouter('arret', ECHOUE, 'scénario interrompu', erreur)
        self.data['fin'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        self._ecrire()
        return 0 if not any(c['statut'] == ECHOUE for c in self.data['controles']) else 1

    def _ecrire(self):
        os.makedirs(os.path.dirname(self.chemin), exist_ok=True)
        with open(self.chemin + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        os.replace(self.chemin + '.tmp', self.chemin)


def systeme():
    info = {'machine': platform.machine(), 'noyau': platform.release()}
    try:
        with open('/etc/os-release') as f:
            info['os'] = dict(l.rstrip('\n').split('=', 1) for l in f if '=' in l).get('PRETTY_NAME', '').strip('"')
    except OSError:
        info['os'] = platform.platform()
    if os.name == 'nt':
        info['windows'] = ' '.join(x for x in platform.win32_ver()[:2] + (platform.win32_edition() or '',) if x)
    info['ci'] = bool(os.environ.get('GITHUB_ACTIONS'))
    if os.environ.get('ImageOS'):
        info['image'] = f"{os.environ.get('ImageOS')} {os.environ.get('ImageVersion', '')}".strip()
    return info


def garde_secrets():
    """Aucune variable de signature de production dans l'environnement du banc (la clé de test n'est transmise qu'à la
    seule commande de compilation, par compiler.sh)."""
    presentes = [k for k in os.environ if k.startswith('TAURI_SIGNING_') or k.startswith('APPLE_')]
    if presentes:
        sys.exit(f'garde : variables de signature présentes dans l\'environnement ({", ".join(presentes)}) ; arrêt.')


# --- serveur HTTPS de recette ----------------------------------------------------------------------------------

def contexte_tls(rec):
    return ssl.create_default_context(cafile=os.path.join(rec, 'tls', 'ca.pem'))


def lire(rec, chemin):
    req = urllib.request.Request(ORIGINE + chemin)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=contexte_tls(rec)))
    return opener.open(req, timeout=5).read()


def texte_erreur(e):
    """Type, message et notes d'une exception (PEP 678) : str(e) seul omet les notes jointes, par exemple l'arrêt de
    tauri-driver en échec après une session non créée (recette nº 11)."""
    return f'{type(e).__name__} : {e}' + ''.join(f' [note : {n}]' for n in getattr(e, '__notes__', ()))


def journal_serveur(rec):
    return json.loads(lire(rec, '/_log'))


def demarrer_serveur(rec, site):
    log = open(os.path.join(rec, 'journaux', 'serveur.log'), 'w')
    p = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(__file__), 'serveur_https.py'), site,
                          os.path.join(rec, 'tls', 'srv.pem'), os.path.join(rec, 'tls', 'srv.key')], stdout=log, stderr=subprocess.STDOUT)
    if not attendre(lambda: journal_serveur(rec) is not None, 15):
        p.terminate()
        raise RuntimeError('serveur HTTPS de recette injoignable')
    return p


def env_application(home, rec, display):
    """Environnement de l'application : dossier personnel jetable, autorité de recette par SSL_CERT_FILE, aucun proxy
    pour localhost, français."""
    env = {k: v for k, v in os.environ.items() if not k.lower().endswith('_proxy') and not k.startswith('TAURI_SIGNING_')}
    env.update(HOME=home, DISPLAY=display, XDG_CONFIG_HOME=f'{home}/.config', XDG_DATA_HOME=f'{home}/.local/share',
               XDG_CACHE_HOME=f'{home}/.cache', TMPDIR=f'{home}/tmp', LANG='fr_FR.UTF-8', LANGUAGE='fr',
               SSL_CERT_FILE=os.path.join(rec, 'tls', 'ca.pem'), NO_PROXY='localhost,127.0.0.1', no_proxy='localhost,127.0.0.1')
    return env


# --- pilotage de l'application (tauri-driver, WebKitWebDriver) -------------------------------------------------

INVOQUER = ("const [c, a, done] = [arguments[0], arguments[1], arguments[arguments.length - 1]];"
            "window.__TAURI_INTERNALS__.invoke(c, a).then(done, (e) => done({ failed: String(e) }));")


class Pilote:
    """Session WebDriver sur l'application installée. `prefixe` lance tauri-driver sous un autre compte
    (`sudo -u recette env …`) ; le client Selenium reste dans le processus du banc. `natif` : pilote natif imposé
    (Windows : msedgedriver de la version exacte du moteur WebView2). `adresse_debogage` (Windows, mode d'attachement
    documenté par Microsoft) : session ouverte sur l'application déjà lancée par le banc avec un port de débogage
    (`ms:edgeOptions.debuggerAddress`, moteur `webview2`) ; sans `tauri:options`, tauri-driver transmet ces capacités
    telles quelles."""

    def __init__(self, application, env, journal, prefixe=(), port=4444, natif=None, adresse_debogage=None):
        from selenium import webdriver
        from selenium.webdriver.common.options import ArgOptions
        from selenium.webdriver.remote.file_detector import UselessFileDetector
        driver = os.environ.get('TAURI_DRIVER', 'tauri-driver')
        cmd = list(prefixe) + ([f'{k}={v}' for k, v in env.items()] if prefixe else []) + [driver, '--port', str(port), '--native-port', str(port + 1)]
        if natif:
            cmd += ['--native-driver', natif]
        self.proc = subprocess.Popen(cmd, env=None if prefixe else env, stdout=open(journal, 'w'), stderr=subprocess.STDOUT)
        if adresse_debogage:
            capacites = {'browserName': 'webview2', 'ms:edgeOptions': {'debuggerAddress': adresse_debogage}}
        else:
            capacites = {'tauri:options': {'application': application}, 'browserName': 'wry'}
        try:
            attendre(lambda: urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f'http://127.0.0.1:{port}/status', timeout=1), 15)
            o = ArgOptions()
            for k, v in capacites.items():
                o.set_capability(k, v)
            self.d = webdriver.Remote(command_executor=f'http://127.0.0.1:{port}', options=o)
        except BaseException as erreur:
            # Session non créée (recette nº 11) : aucune instance n'est rendue à l'appelant, tauri-driver est donc arrêté
            # ici. Windows : son objet de tâche (kill-on-close) arrête alors msedgedriver et ce qu'il a lancé ; Linux :
            # SIGTERM, transmis par sudo, que tauri-driver traite en arrêtant son pilote natif. Un échec de cet arrêt, ou
            # une terminaison non confirmée, est joint en note à l'erreur de session, qui reste celle qui est propagée.
            try:
                defaut = self.arreter_driver()
            except Exception as e:  # noqa: BLE001
                defaut = f'arrêt de tauri-driver en échec : {type(e).__name__} : {e}'
            if defaut and hasattr(erreur, 'add_note'):
                erreur.add_note(defaut)
            raise
        self.d.file_detector = UselessFileDetector()
        self.main = None

    def pret(self, delai=60):
        from selenium.webdriver.common.by import By
        ok = attendre(lambda: self.d.find_elements(By.CSS_SELECTOR, 'aside nav button'), delai)
        self.main = self.d.current_window_handle
        return ok

    def appel(self, commande, args=None):
        return self.d.execute_async_script(INVOQUER, commande, args or {})

    def etat(self):
        return self.appel('updater_state')

    def attendre_phase(self, phases, delai, pas=0.25):
        return attendre(lambda: (lambda s: s if s.get('phase') in phases else None)(self.etat()), delai, pas)

    def carte(self):
        return self.d.execute_script("const c = document.querySelector('aside div[role=status]'); return c ? c.innerText.replace(/\\s+/g, ' ') : null")

    def reglages(self, onglet=None):
        self.appel('open_settings_window', {'tab': onglet} if onglet else {})
        fen = attendre(lambda: [h for h in self.d.window_handles if h != self.main][0], 10)
        self.d.switch_to.window(fen)
        time.sleep(1)
        return fen

    def texte_maj(self):
        return self.d.execute_script("const s = document.querySelector('section[aria-labelledby^=\"upd-\"]'); return s ? s.innerText : ''")

    def bouton_maj(self, motif):
        return self.d.execute_script("""const re = new RegExp(arguments[0]);
          const b = [...document.querySelectorAll('section[aria-labelledby^="upd-"] button')].find((x) => re.test(x.textContent.trim()) && !x.disabled);
          if (b) { b.click(); return b.textContent.trim(); } return null;""", motif)

    def capture(self, chemin):
        try:
            self.d.save_screenshot(chemin)
        except Exception:
            pass

    def fermer(self):
        try:
            self.d.quit()
        except Exception:
            pass
        self.arreter_driver()

    def arreter_driver(self):
        """Arrête tauri-driver : terminate, puis kill() au-delà de 5 s, et terminaison confirmée par le code de retour
        relu après kill() (recette nº 11). Renvoie None si elle est confirmée, sinon le défaut constaté."""
        self.proc.terminate()
        try:
            self.proc.wait(5)
            return None
        except Exception:
            self.proc.kill()
        try:
            self.proc.wait(5)
        except subprocess.TimeoutExpired:
            return f'tauri-driver (pid {self.proc.pid}) toujours actif 5 s après kill()'
        return None


def processus(filtre):
    """Processus (PID, exécutable ou premier argument) retenus par `filtre(exe, argv0)`, lus dans /proc. L'exécutable
    d'un processus d'un autre compte n'est lisible qu'en root : le premier argument (toujours lisible) le complète."""
    res = []
    for pid in filter(str.isdigit, os.listdir('/proc')):
        try:
            argv0 = open(f'/proc/{pid}/cmdline', 'rb').read().split(b'\0')[0].decode(errors='replace')
        except OSError:
            continue
        try:
            exe = os.readlink(f'/proc/{pid}/exe').replace(' (deleted)', '')
        except OSError:
            exe = ''
        if filtre(exe, argv0):
            res.append((int(pid), exe or argv0))
    return res
