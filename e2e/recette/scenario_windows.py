"""Scénario Windows NSIS ou MSI (lot 6B.2) : mise à jour réelle A → B par l'installeur natif.

Runner windows-2025 : compte administrateur à jeton déjà élevé, contrôle de compte d'utilisateur actif, élévation
sans invite (aucun dialogue ; recette nº 9) ; limites déclarées non couvertes (dialogue UAC, compte standard,
SmartScreen et Authenticode, Windows client : lot 6C).
1. contexte : privilèges, shell de session, moteur WebView2 ;
2. empreintes de référence : exécutable extrait de chaque installeur sans l'installer (NSIS : 7-Zip ; MSI :
   installation administrative), A et B distincts ;
3. autorité HTTPS : sans elle, refus attribuable à la validation du certificat (pile Windows, erreur de chaîne due
   à l'autorité absente ; une erreur réseau ne prouve rien) ; import dans le magasin racine de la machine, puis
   acceptation sans aucune erreur de validation ; retrait dans le bloc final quoi qu'il arrive, et de nouveau par
   nettoyage_windows.py ;
4. pilote : msedgedriver de la version exacte du moteur WebView2 (image ou téléchargement signé Microsoft) ;
5. A installée par son installeur (NSIS : par utilisateur ; MSI : par machine) ; version effective du moteur relue
   ensuite (l'installeur peut l'installer ou le mettre à jour), pilote choisi de nouveau s'il le faut ; parcours_windows,
   où la session confirme la version du moteur réellement chargé ;
6. preuves au rapport : empreintes, registre, produits Windows Installer, événements, historique des processus ;
   journaux détaillés de Windows Installer (stratégie de journalisation, retirée à la fin) dans journaux/.

    python e2e/recette/scenario_windows.py --format nsis|msi
"""
import argparse
import glob
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
import windows as w  # noqa: E402
from commun import (ECHOUE, NON_COUVERT, PARTIEL, PORT, REUSSI, Pilote, Rapport, attendre, demarrer_serveur,  # noqa: E402
                    dossier_recette, exiger_utf8, garde_secrets, journal_serveur, sha256, texte_erreur, versions)
from parcours import POLICE  # noqa: E402
from parcours_windows import parcours  # noqa: E402

# Processus du moteur WebView2 (navigateur, rendu, GPU…) : observés pour leur ligne de commande (dossier de données,
# port de débogage), seule trace du démarrage réel de WebView2 dans l'application (recette nº 11).
WEBVIEW2 = 'msedgewebview2.exe'
# Mode d'attachement (recette nº 12) : port de débogage ouvert par le seul commutateur de l'hôte, documenté par Microsoft
# (ajouté à la ligne de commande du navigateur WebView2, prioritaire sur les arguments de l'application). Le banc seul
# le passe ; l'application distribuée n'en contient aucun.
PORT_DEBOGAGE = 9223
ARGUMENT_DEBOGAGE = f'--edge-webview-switches=--remote-debugging-port={PORT_DEBOGAGE}'
BOUCLE_LOCALE = ('127.0.0.1', '::1')


def port_ouvert(port):
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(('127.0.0.1', port)) == 0


def version_debogage(port):
    """Point d'accès /json/version du port de débogage (navigateur et version), ou None s'il ne répond pas encore."""
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f'http://127.0.0.1:{port}/json/version', timeout=1) as r:
            return json.loads(r.read().decode('utf-8'))
    except (OSError, ValueError):
        return None


def ecoutes(port):
    """Écoutes TCP du port, IPv4 et IPv6 : adresse locale et processus propriétaire. Get-NetTCPConnection relève toutes
    les écoutes de la machine, filtrées ensuite sur le port : une liste vide est une absence réelle d'écoute. Tout échec
    du relevé (cmdlet en erreur, sortie vide ou de forme invalide) lève une erreur et ne vaut jamais absence."""
    texte = w.powershell(
        "$l = @(Get-NetTCPConnection -State Listen -ErrorAction Stop | Where-Object { $_.LocalPort -eq [int]$env:RECETTE_PORT } | "
        "ForEach-Object { [pscustomobject]@{ adresse=[string]$_.LocalAddress; pid=[int]$_.OwningProcess } }); "
        "ConvertTo-Json -Compress -InputObject $l",
        {'RECETTE_PORT': str(int(port))}).strip()
    liste = json.loads(texte)  # sortie vide ou illisible : ValueError
    if not isinstance(liste, list) or not all(isinstance(e, dict) and isinstance(e.get('adresse'), str) and e['adresse']
                                              and type(e.get('pid')) is int for e in liste):
        raise ValueError(f'relevé des écoutes invalide : {texte[:200]!r}')
    return [{'adresse': e['adresse'], 'pid': e['pid']} for e in liste]

LIMITES = {
    'uac-dialogue': ('dialogue du contrôle de compte d\'utilisateur (UAC)',
                     'runner administrateur à jeton déjà élevé, UAC actif, élévation sans invite : aucun dialogue présenté ; à valider sur un '
                     'poste client (lot 6C)'),
    'compte-standard': ('installation et mise à jour sous un compte standard', 'reportée au lot 6C'),
    'smartscreen-authenticode': ('SmartScreen et signature Authenticode des installeurs',
                                 'installeurs de recette non signés Authenticode ; réputation SmartScreen hors de portée d\'un runner'),
    'windows-client': ('Windows client (10, 11) sur un poste réel', 'runner windows-2025 (Windows Server 2025) seulement ; lot 6C'),
}
VOIES = {
    'nsis': 'NSIS par utilisateur (%LOCALAPPDATA%), installeur lancé par le greffon (/P /UPDATE /R) et relance par l\'installeur',
    'msi': 'MSI par machine (Program Files), msiexec /i /passive AUTOLAUNCHAPP=True, mise à niveau majeure',
}


def pilote_apres_installation(sc, avant, dossier):
    """Moteur WebView2 relu après l'installation de A ; pilote choisi de nouveau si la version a changé.
    Renvoie (vrai ou faux, détail, versions relevées)."""
    apres, moteurs = w.version_webview2()
    change = bool(apres) and apres != sc.pilote['version']
    if change:
        sc.pilote = w.pilote_edge(apres, dossier)
    ok = bool(apres) and sc.pilote['version'] == apres
    return ok, (f"moteur avant l'installation de A {avant}, après {apres} ; pilote {sc.pilote['version']} "
                f"({sc.pilote['source']}{', choisi de nouveau après l’installation' if change else ''})"), moteurs


def unique(motif):
    trouves = [f for f in glob.glob(motif) if not f.endswith('.sig')]
    if len(trouves) != 1:
        raise RuntimeError(f'installeur introuvable ou ambigu : {motif} → {trouves}')
    return trouves[0]


class ScenarioWindows:
    cibles = ['windows-x86_64-nsis', 'windows-x86_64', 'windows-x86_64-msi']

    def __init__(self, rec, fmt):
        self.rec, self.fmt = rec, fmt
        self.versions = versions(rec)
        va, vb = self.versions
        self.voie = VOIES[fmt]
        self.ruche = 'HKCU' if fmt == 'nsis' else 'HKLM'
        self.captures = os.path.join(rec, 'captures', f'windows-{fmt}')
        self.journaux = os.path.join(rec, 'journaux', f'windows-{fmt}')
        for d in (self.captures, self.journaux):
            os.makedirs(d, exist_ok=True)
        motif = '*-setup.exe' if fmt == 'nsis' else '*.msi'
        self.src = {v: unique(os.path.join(rec, 'builds', v, motif)) for v in 'AB'}
        self.msi = {v: unique(os.path.join(rec, 'builds', v, '*.msi')) for v in 'AB'}
        nom, autre = ('Fontshift-Windows.exe', 'Fontshift-Windows.msi') if fmt == 'nsis' else ('Fontshift-Windows.msi', 'Fontshift-Windows.exe')
        self.publie = os.path.join(rec, 'publication', 'site', 'updates', vb, nom)
        self.chemin_publie, self.chemin_autre = f'/updates/{vb}/{nom}', f'/updates/{vb}/{autre}'
        os.makedirs(os.path.join(rec, 'polices'), exist_ok=True)
        self.police = os.path.join(rec, 'polices', 'inter.woff2')
        shutil.copy(POLICE, self.police)
        self.env = {k: v for k, v in os.environ.items() if not k.lower().endswith('_proxy') and not k.startswith('TAURI_SIGNING_')}
        self.env.update(NO_PROXY='localhost,127.0.0.1', no_proxy='localhost,127.0.0.1')
        self.ref, self.empreintes_ref = {}, {}
        self.exe = self.nom_exe = self.sortie = self.pilote = self.obs = None
        self.contexte, self.compte = {}, ''
        self.pids_banc = {os.getpid()}
        self.lances = []  # applications lancées par le banc (recette nº 12) : référence conservée jusqu'à la fin du scénario
        self.sessions = 0
        self.codes = {}

    # --- préparation -------------------------------------------------------------------------------------------
    def empreintes(self):
        """Exécutable de référence extrait de chaque installeur (sans installation) ; A et B doivent différer."""
        res = {}
        for v in 'AB':
            exe = w.extraire(self.src[v], self.fmt, os.path.join(self.rec, 'extraits', f'{self.fmt}-{v}'))
            self.nom_exe = os.path.basename(exe)
            res[v] = {'installeur': os.path.basename(self.src[v]), 'sha256_installeur': sha256(self.src[v]), 'executable': self.nom_exe,
                      'sha256_executable': sha256(exe)}
            self.ref[res[v]['sha256_executable']] = v
        self.empreintes_ref = res
        if self.fmt == 'msi':
            self.codes = {v: w.propriete_msi(self.msi[v], 'ProductCode') for v in 'AB'}
        self.code_mise_a_niveau = w.propriete_msi(self.msi['B'], 'UpgradeCode')
        return len(self.ref) == 2, res

    def installer_a(self):
        avant = [e for e in w.entrees_desinstallation() if str(e.get('DisplayName') or '').casefold() == w.NOM_PRODUIT.casefold()]
        code = w.installer(self.src['A'], self.fmt, os.path.join(self.journaux, 'installation-A-msi.log'))
        presents = [d for d, ok in w.emplacements_defaut(self.nom_exe).items() if ok]
        if len(presents) == 1:
            self.exe = os.path.join(presents[0], self.nom_exe)
        return {'code': code, 'entrees_avant': avant, 'emplacements': presents}

    def emplacement_attendu(self):
        base = os.environ.get('LOCALAPPDATA', '') if self.fmt == 'nsis' else os.environ.get('ProgramFiles', r'C:\Program Files')
        return bool(self.exe) and os.path.dirname(self.exe).casefold() == os.path.join(base, w.NOM_PRODUIT).casefold()

    # --- état de l'installation --------------------------------------------------------------------------------
    def installee(self):
        return self.ref.get(sha256(self.exe)) if self.exe and os.path.isfile(self.exe) else None

    def decrire_installation(self):
        if not self.exe or not os.path.isfile(self.exe):
            return f'exécutable installé introuvable ({self.exe})'
        try:
            vf = w.version_fichier(self.exe)
        except Exception:  # noqa: BLE001
            vf = {}
        return f'{self.exe} {sha256(self.exe)[:12]}… ({self.installee() or "inconnu"}), version de fichier {vf.get("fichier")}'

    def attente_avant_installation(self):
        """MSI : B n'est pas encore enregistrée auprès de Windows Installer ; NSIS : entrée de désinstallation à A."""
        va, _ = self.versions
        if self.fmt == 'msi':
            etats = {v: w.etat_produit_msi(c) for v, c in self.codes.items()}
            return etats['A'] == 5 and etats['B'] == -1, f'produits Windows Installer A {etats["A"]}, B {etats["B"]}'
        e = [x for x in w.entrees_desinstallation() if str(x.get('DisplayName') or '').casefold() == w.NOM_PRODUIT.casefold()]
        return len(e) == 1 and e[0].get('DisplayVersion') == va, f'désinstallation : {[(x["ruche"], x.get("DisplayVersion")) for x in e]}'

    def unicite(self):
        entrees = w.entrees_desinstallation()
        produits = w.produits_msi(self.code_mise_a_niveau)
        emplacements = w.emplacements_defaut(self.nom_exe)
        self.rapport.preuve('registre-apres', {'desinstallation': [e for e in entrees if str(e.get('DisplayName') or '').casefold() == w.NOM_PRODUIT.casefold()],
                                               'produits_msi': produits, 'emplacements': emplacements, 'code_mise_a_niveau': self.code_mise_a_niveau})
        return w.unicite(entrees, produits, emplacements, self.fmt, self.versions[1], self.ruche)

    def preuve_voie(self, t_clic):
        va, vb = self.versions
        lances = self.installeurs_depuis(t_clic)
        if self.fmt == 'nsis':
            e = [x for x in w.entrees_desinstallation() if str(x.get('DisplayName') or '').casefold() == w.NOM_PRODUIT.casefold()]
            lieu = ' '.join(str(x.get(k) or '') for x in e for k in ('InstallLocation', 'UninstallString', 'DisplayIcon'))
            ok = (len(e) == 1 and e[0]['ruche'] == 'HKCU' and os.path.join(os.environ.get('LOCALAPPDATA', ''), w.NOM_PRODUIT).casefold() in lieu.casefold()
                  and not w.produits_msi(self.code_mise_a_niveau) and bool(lances))
            return (REUSSI if ok else ECHOUE), (f"entrée HKCU {[(x['ruche'], x['cle'], x.get('DisplayVersion')) for x in e]}, emplacement « {lieu[:160]} » ; "
                                                f"installeur : {(lances[0].get('cmd') or '')[:200] if lances else 'non observé'}")
        evenements = w.journal_msi(t_clic - 5)
        self.rapport.preuve('evenements-msi', [{k: x.get(k) for k in ('id', 't', 'proprietes')} for x in evenements])
        installe = w.evenement_produit(evenements, 1033, w.version_msi(vb))
        retire = w.evenement_produit(evenements, 1034, w.version_msi(va))
        etats = {v: w.etat_produit_msi(c) for v, c in self.codes.items()}
        journaux = w.journaux_msi(t_clic - 5, os.path.join(self.journaux, 'msi'))
        detail = (f"produits Windows Installer A {etats['A']} (−1 : retiré), B {etats['B']} (5 : installé) ; événement 1033 B "
                  f"{'présent' if installe else 'absent'}, 1034 A {'présent' if retire else 'absent'} ; {len(journaux)} journal(aux) détaillé(s) ; "
                  f"msiexec : {(lances[0].get('cmd') or '')[:200] if lances else 'non observé'}")
        if etats['A'] != -1 or etats['B'] != 5 or not lances:
            return ECHOUE, detail
        return (REUSSI if installe else PARTIEL), detail

    def dossier_donnees(self):
        """Dossier de données réel de l'application : celui que Tauri passe à WebView2 (app_local_data_dir, soit
        %LOCALAPPDATA%\\<identifiant>), où WebView2 crée EBWebView. Le banc lance l'application sans aucune surcharge du
        dossier : sessions A et B et relance native par l'installeur partagent ce profil (B4, recette nº 12)."""
        return os.path.join(os.environ.get('LOCALAPPDATA', ''), 'app.fontshift.converter')

    def profil_webview(self):
        """Dossier de données WebView2 de l'application (profil réel de l'utilisateur, conservé d'une version à l'autre)."""
        d = os.path.join(self.dossier_donnees(), 'EBWebView')
        if not os.path.isdir(d):
            return f'{d} absent'
        recent = max((os.path.getmtime(os.path.join(r, f)) for r, _, fs in os.walk(d) for f in fs), default=0)
        return f'{d}, dernière écriture il y a {time.time() - recent:.0f} s'

    # --- processus ---------------------------------------------------------------------------------------------
    def est_application(self, h):
        return str(h.get('exe') or '').casefold() == (self.exe or '').casefold()

    def pids_application(self):
        self.obs.attendre_releve()
        return {h['pid'] for h in self.obs.vivants(self.est_application)}

    def a_terminee(self, pids):
        hist = [h for h in self.obs.instantane() if h['pid'] in pids]
        return bool(hist) and all(h['fin'] is not None for h in hist)

    def relances(self, t_clic, pids_a):
        return sorted((h for h in self.obs.vivants(self.est_application) if h['pid'] not in pids_a and h['debut'] > t_clic),
                      key=lambda h: h['debut'])

    def installeurs_depuis(self, t):
        return sorted((h for h in self.obs.instantane() if w.installeur_du_greffon(h, self.fmt, self.versions[1]) and h['debut'] >= t),
                      key=lambda h: h['debut'])

    def arreter_pilotes(self, p):
        """Pilotes WebDriver arrêtés sans fermer de session (A est déjà fermée, ou se ferme d'elle-même)."""
        w.tuer(p.proc.pid)
        attendre(lambda: not self.obs.vivants(lambda h: str(h.get('nom') or '').casefold() in w.PILOTES) or None, 3, 0.1)
        for h in self.obs.vivants(lambda h: str(h.get('nom') or '').casefold() in w.PILOTES):
            w.tuer(h['pid'], arbre=False)
        attendre(lambda: not self.obs.vivants(lambda h: str(h.get('nom') or '').casefold() in w.PILOTES) or None, 10, 0.1)

    def tuer_application(self):
        if not self.obs or not self.exe:
            return
        for h in self.obs.vivants(self.est_application):
            w.tuer(h['pid'])
        self.obs.attendre_releve()
        attendre(lambda: not self.obs.vivants(self.est_application) or None, 15, 0.25)

    def historique_utile(self, depuis):
        """Processus vivants autour de l'installation (30 s avant le clic et après) ; shell seulement s'il est parent.
        « dernier » : dernier relevé où le processus figurait (vivant certain jusque-là ; recette nº 15)."""
        hist = self.obs.instantane()
        parents = {h.get('ppid') for h in hist if h['debut'] >= depuis}
        garder = [h for h in hist if (h.get('fin') is None or h['fin'] >= depuis - 30)
                  and (str(h.get('nom') or '').casefold() != 'explorer.exe' or h['pid'] in parents)]
        return [{k: h.get(k) for k in ('pid', 'ppid', 'nom', 'exe', 'cmd', 'debut', 'dernier', 'fin')} for h in sorted(garder, key=lambda h: h['debut'])]

    # --- pilotage ----------------------------------------------------------------------------------------------
    def lancer(self):
        """Mode d'attachement documenté par Microsoft (recette nº 12) : le banc lance l'application installée avec le seul
        commutateur de débogage de l'hôte (aucune variable WEBVIEW2_* ajoutée, aucun dossier imposé) et conserve la
        référence du processus, attend la réponse du port de débogage, la valide (controle_debogage), puis ouvre la session
        sur ce port (debuggerAddress). Échec explicite si le port reste occupé 15 s avant le lancement, s'il ne s'ouvre pas
        en 60 s ou si sa réponse n'est pas conforme. Le greffon des mises à jour transmet les arguments de A à l'installeur
        (/ARGS) : B relancée par l'installeur rouvre ce port, d'où l'attente de sa libération avant la session sur B. La
        session attachée ne ferme pas l'application : le parcours l'arrête lui-même (tuer_application), et la fin du
        scénario arrête toute application lancée encore active puis relit la fermeture du port (fermer_debogage)."""
        self.sessions += 1
        depuis = time.time()
        try:
            if not attendre(lambda: not port_ouvert(PORT_DEBOGAGE) or None, 15):
                raise RuntimeError(f'port de débogage {PORT_DEBOGAGE} toujours occupé 15 s avant le lancement de l\'application')
            app = subprocess.Popen([self.exe, ARGUMENT_DEBOGAGE], env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.lances.append(app)
            reponse = attendre(lambda: version_debogage(PORT_DEBOGAGE), 60)
            if not reponse:
                raise RuntimeError(f'port de débogage {PORT_DEBOGAGE} non ouvert par WebView2 en 60 s ({ARGUMENT_DEBOGAGE})')
            self.controle_debogage(app, reponse)
            p = Pilote(self.exe, self.env, os.path.join(self.rec, 'journaux', f'windows-{self.fmt}-driver-{self.sessions}.log'), port=4464,
                       natif=self.pilote['chemin'], adresse_debogage=f'127.0.0.1:{PORT_DEBOGAGE}')
        except Exception as e:
            self.preuve_session_non_creee(depuis, e)
            raise
        self.pids_banc.add(p.proc.pid)
        return p

    def controle_debogage(self, app, reponse):
        """Port de débogage de l'instance lancée par le banc, vérifié avant toute session WebDriver (recette nº 12) :
        - réponse /json/version d'un navigateur : moteur (« Browser ») de la version exacte du pilote, point d'accès
          (« webSocketDebuggerUrl ») sur 127.0.0.1 et ce port ;
        - écoute du port limitée à la boucle locale et tenue par un seul processus : le navigateur WebView2 dont le
          parent est l'application lancée, encore active, d'après un relevé frais de l'observateur.
        Preuve consignée dans tous les cas (session-N-debogage, sans l'identifiant du point d'accès) ; toute
        non-conformité lève RuntimeError."""
        preuve = {'application': app.pid, 'conforme': False}
        try:
            rep = reponse if isinstance(reponse, dict) else {}
            navigateur, point = str(rep.get('Browser') or ''), str(rep.get('webSocketDebuggerUrl') or '')
            preuve.update(navigateur=navigateur, moteur_attendu=self.pilote['version'],
                          point_acces_local=point.startswith(f'ws://127.0.0.1:{PORT_DEBOGAGE}/devtools/browser/'))
            moteur = re.search(r'/(\d+\.\d+\.\d+\.\d+)$', navigateur)
            if not moteur or moteur.group(1) != self.pilote['version']:
                raise RuntimeError(f"/json/version : moteur « {navigateur} » ≠ pilote {self.pilote['version']}")
            if not preuve['point_acces_local']:
                raise RuntimeError(f"/json/version : point d'accès hors de 127.0.0.1:{PORT_DEBOGAGE} ({point.split('/devtools/')[0] or 'absent'})")
            preuve['ecoutes'] = liste_ecoutes = ecoutes(PORT_DEBOGAGE)
            if not liste_ecoutes or any(x.get('adresse') not in BOUCLE_LOCALE for x in liste_ecoutes):
                raise RuntimeError(f'port {PORT_DEBOGAGE} : écoute absente ou hors de la boucle locale ({liste_ecoutes})')
            pids = {x.get('pid') for x in liste_ecoutes}
            if len(pids) != 1:
                raise RuntimeError(f'port {PORT_DEBOGAGE} : plusieurs processus à l\'écoute ({sorted(pids, key=str)})')
            preuve['releve_frais'] = frais = self.obs.attendre_releve()
            proprietaires = [h for h in self.obs.instantane() if h['pid'] in pids and h.get('fin') is None]
            h = proprietaires[0] if len(proprietaires) == 1 else {}
            preuve['proprietaire'] = {k: h.get(k) for k in ('pid', 'ppid', 'nom')}
            preuve['commutateur_navigateur'] = f'--remote-debugging-port={PORT_DEBOGAGE}' in str(h.get('cmd') or '')
            preuve['application_active'] = active = app.poll() is None
            if not (frais and active and str(h.get('nom') or '').casefold() == WEBVIEW2 and h.get('ppid') == app.pid):
                raise RuntimeError(f"port {PORT_DEBOGAGE} non attribué au navigateur WebView2 de l'application lancée par le banc "
                                   f"(pid {app.pid}) : propriétaire {preuve['proprietaire']}, relevé frais {frais}, application active {active}")
            preuve['conforme'] = True
            return preuve
        except Exception as e:
            preuve['erreur'] = texte_erreur(e)
            raise
        finally:
            self.rapport.preuve(f'session-{self.sessions}-debogage', preuve)

    def fermer_debogage(self):
        """Fin de scénario, succès ou échec, y compris un échec avant toute session WebDriver (recette nº 12) : chaque
        application lancée par le banc encore active est arrêtée avec ses processus (WebView2 compris), puis l'absence de
        toute écoute TCP sur le port de débogage, IPv4 et IPv6, est relue (ecoutes, 15 s au plus). Un relevé en échec ne
        vaut jamais absence : fermeture alors non confirmée. Renvoie (fermé, détail)."""
        actives = [a.pid for a in self.lances if a.poll() is None]
        for pid in actives:
            w.tuer(pid)
        dernier = {}

        def libre():
            try:
                dernier.update(ecoutes=ecoutes(PORT_DEBOGAGE), erreur=None)
            except Exception as e:  # noqa: BLE001
                dernier.update(ecoutes=None, erreur=texte_erreur(e))
                return None
            return not dernier['ecoutes'] or None
        ferme = bool(attendre(libre, 15))
        detail = f'{len(self.lances)} lancement(s) par le banc, {len(actives)} application(s) encore active(s) arrêtée(s) ; port {PORT_DEBOGAGE} : '
        if ferme:
            detail += 'aucune écoute TCP (IPv4 et IPv6)'
        elif dernier.get('erreur'):
            detail += f"relevé des écoutes impossible, fermeture non confirmée ({dernier['erreur']})"
        else:
            detail += f"encore à l'écoute 15 s après : {dernier.get('ecoutes')}"
        return ferme, detail

    def rattache_au_banc(self, h, historique):
        """Processus rattaché au banc : sa chaîne de parents observés, chacun vivant à la création de son enfant, remonte
        à un processus du banc (pids_banc), en huit générations au plus."""
        courant = h
        for _ in range(8):
            if courant.get('ppid') in self.pids_banc:
                return True
            parents = [x for x in historique if x['pid'] == courant.get('ppid') and x['debut'] <= courant['debut']
                       and (x.get('fin') is None or x['fin'] >= courant['debut'])]
            if not parents:
                return False
            courant = parents[0]
        return False

    def releve_devtools(self, depuis):
        """DevToolsActivePort du profil de l'application. Relevé APRÈS l'arrêt des pilotes, quand l'application a
        pu être arrêtée : une absence ne prouve pas que le fichier n'a jamais existé. Présent : contenu, et écriture
        postérieure ou non à la demande de session."""
        chemin = os.path.join(self.dossier_donnees(), 'EBWebView', 'DevToolsActivePort')
        releve = {'chemin': chemin, 'moment': 'après l\'arrêt des pilotes ; une absence ne prouve pas que le fichier n\'a jamais existé',
                  'present': os.path.isfile(chemin)}
        if releve['present']:
            releve['ecrit_depuis_la_demande'] = os.path.getmtime(chemin) >= depuis
            with open(chemin, encoding='utf-8', errors='backslashreplace') as f:
                releve['contenu'] = f.read(200)
        return releve

    def preuve_session_non_creee(self, depuis, erreur):
        """Session WebDriver non créée (recette nº 11) : preuves relevées après l'arrêt des pilotes, sans jamais masquer
        l'erreur de session (toute erreur du relevé est elle-même consignée) : erreur de session et ses notes,
        terminaison effective des pilotes lancés depuis la demande (relevé frais), processus de l'application, de
        WebView2 et des pilotes observés depuis la demande avec leur rattachement au banc (exécutable et ligne de commande
        des seuls processus du banc), profil WebView2, DevToolsActivePort du profil, requêtes du serveur."""
        preuve = {'depuis': depuis, 'erreur_session': texte_erreur(erreur)}
        try:
            preuve['releve_frais'] = self.obs.attendre_releve()
            pilotes = lambda h: str(h.get('nom') or '').casefold() in w.PILOTES and h['debut'] >= depuis  # noqa: E731
            # Absence conclue sur un relevé frais seulement (règle du banc).
            preuve['pilotes_termines'] = bool(attendre(lambda: (self.obs.attendre_releve() and not self.obs.vivants(pilotes)) or None, 10, 0.2))
            historique = self.obs.instantane()
            noms = {self.nom_exe.casefold(), WEBVIEW2, *w.PILOTES}
            processus = []
            for h in sorted(historique, key=lambda h: h['debut']):
                if str(h.get('nom') or '').casefold() in noms and (h.get('fin') is None or h['fin'] >= depuis):
                    rattache = self.rattache_au_banc(h, historique)
                    # Confidentialité : exécutable et ligne de commande des seuls processus rattachés au banc.
                    processus.append({**{k: h.get(k) for k in ('pid', 'ppid', 'nom', 'debut', 'fin')}, 'rattache_au_banc': rattache,
                                      'exe': h.get('exe') if rattache else None, 'cmd': h.get('cmd') if rattache else None})
            preuve['processus'] = processus
            preuve['profil_application'] = self.profil_webview()
            preuve['devtools_active_port'] = self.releve_devtools(depuis)
            preuve['requetes_serveur'] = journal_serveur(self.rec)
        except Exception as e:  # noqa: BLE001
            preuve['erreur_releve'] = texte_erreur(e)
        try:
            self.rapport.preuve(f'session-{self.sessions}-non-creee', preuve)
        except Exception:  # noqa: BLE001
            pass

    def produits(self):
        res = []
        if self.sortie and os.path.isdir(self.sortie):
            for racine, _, fichiers in os.walk(self.sortie):
                rel = os.path.relpath(racine, self.sortie)
                res += [os.path.normpath(os.path.join(rel, f)) for f in fichiers if f.rsplit('.', 1)[-1] in ('woff2', 'ttf', 'css')]
        return sorted(res)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--format', choices=('nsis', 'msi'), required=True)
    fmt = a.parse_args().format
    exiger_utf8()
    garde_secrets()
    rec = dossier_recette()
    va, vb = versions(rec)
    r = Rapport(f'windows-{fmt}', os.path.join(rec, 'rapports', f'windows-{fmt}.json'), format=fmt, versions=f'{va} → {vb}',
                runner='windows-2025')
    for ident, (libelle, detail) in LIMITES.items():
        r.ajouter(ident, NON_COUVERT, libelle, detail)
    serveur = sc = None
    erreur = None
    try:
        if os.name != 'nt':
            raise RuntimeError('scénario Windows : à exécuter sous Windows')
        sc = ScenarioWindows(rec, fmt)
        sc.rapport = r
        ctx = sc.contexte = w.contexte_privileges() or {}
        sc.compte = ctx.get('compte', '')
        moteur, moteurs = w.version_webview2()
        r.preuve('contexte', {**ctx, 'webview2': moteurs})
        sans_dialogue = ctx.get('eleve') and (ctx.get('EnableLUA') == 0 or ctx.get('ConsentPromptBehaviorAdmin') == 0)
        r.verifier('contexte', sans_dialogue and moteur, 'compte administrateur sans dialogue d\'élévation, moteur WebView2 présent',
                   f"compte {ctx.get('compte')}, élevé {ctx.get('eleve')}, EnableLUA {ctx.get('EnableLUA')}, "
                   f"ConsentPromptBehaviorAdmin {ctx.get('ConsentPromptBehaviorAdmin')}, session {ctx.get('session')}, "
                   f"shell de session {ctx.get('shell')} (explorer : {ctx.get('explorer')}), WebView2 {moteur}")

        ok, empreintes = sc.empreintes()
        r.preuve('empreintes', empreintes)
        r.verifier('empreintes', ok, f'exécutables de référence extraits des installeurs {fmt} A et B (sans installation), distincts',
                   ' ; '.join(f"{v} {e['executable']} {e['sha256_executable'][:12]}…" for v, e in empreintes.items()))

        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'publier.py'), '--cibles', ','.join(sc.cibles)], check=True)
        serveur = demarrer_serveur(rec, os.path.join(rec, 'publication', 'site'))
        avant = w.diagnostic_tls(PORT)
        statut, detail = w.classer_tls(avant, autorite=False)
        r.ajouter('tls-sans-autorite', statut, 'sans l\'autorité de recette, HTTPS refusé par la validation du certificat (pile Windows)', detail)
        with open(os.path.join(rec, 'tls', 'ca.json'), encoding='utf-8') as f:
            ca = json.load(f)
        w.importer_autorite(os.path.join(rec, 'tls', 'ca.pem'))
        presentes = w.autorites_presentes()
        apres = w.diagnostic_tls(PORT)
        statut, detail = w.classer_tls(apres, autorite=True)
        contraintes = 'critical' in ca['controle_openssl'] and 'DNS:localhost' in ca['controle_openssl'] and 'IP:127.0.0.1' in ca['controle_openssl']
        if statut == REUSSI and not (contraintes and any(ca['sha1'] in x for x in presentes)):
            statut = ECHOUE
        r.ajouter('tls-autorite', statut, 'autorité de recette (nom unique, contraintes de noms, un jour) dans le magasin racine de la machine : HTTPS accepté',
                  f"{ca['sujet']}, empreinte {ca['sha1']} ; {' '.join(ca['controle_openssl'].split())} ; magasins {presentes} ; {detail}")

        outils = os.path.join(rec, 'outils')
        sc.pilote = w.pilote_edge(moteur, outils)
        sc.obs = w.Observateur([sc.nom_exe, 'msiexec.exe', 'explorer.exe', WEBVIEW2, *w.PILOTES])
        if fmt == 'msi':
            w.politique_journal_msi(True)
        r.preuve('installation-A', sc.installer_a())
        ok, detail, moteurs_apres = pilote_apres_installation(sc, moteur, outils)
        r.preuve('pilote', {**sc.pilote, 'moteurs_apres_installation': moteurs_apres})
        r.verifier('pilote-compatible', ok, 'msedgedriver de la version effective du moteur WebView2 (relue après l\'installation de A)',
                   detail + (f", signature {sc.pilote['signature']['statut']}" if sc.pilote.get('signature') else ''))
        parcours(r, rec, sc)
    except Exception as e:  # noqa: BLE001
        erreur = texte_erreur(e)
    finally:
        if sc and sc.obs:
            try:
                sc.tuer_application()
            finally:
                # Port de débogage de recette fermé en fin de scénario, succès ou échec, y compris avant toute session
                # WebDriver (recette nº 12).
                try:
                    ferme, detail = sc.fermer_debogage()
                except Exception as e:  # noqa: BLE001
                    ferme, detail = False, texte_erreur(e)
                r.verifier('port-debogage-ferme', ferme, f'port de débogage de recette ({PORT_DEBOGAGE}) fermé en fin de scénario, succès ou échec', detail)
                sc.obs.arreter()
                r.preuve('observateur', {'releves': sc.obs.releves, 'releves_en_erreur': sc.obs.erreurs, 'lignes_illisibles': sc.obs.illisibles})
        if serveur:
            serveur.terminate()
        if fmt == 'msi' and os.name == 'nt':
            w.politique_journal_msi(False)
        try:
            restantes = w.retirer_autorites()
            r.verifier('autorite-retiree', not restantes, 'autorité de recette retirée (magasins de la machine et de l\'utilisateur)',
                       f'restantes : {restantes}' if restantes else 'aucune')
        except Exception as e:  # noqa: BLE001
            r.ajouter('autorite-retiree', ECHOUE, 'autorité de recette retirée', f'{type(e).__name__} : {e}')
    sys.exit(r.terminer(erreur))


if __name__ == '__main__':
    main()
