"""Scénario Linux .deb (lot 6B.1) : mise à jour réelle A → B installée par le greffon, voie pkexec ou sudo.

Machine de recette jetable (runner GitHub Ubuntu, conteneur) préparée par voie_linux.sh : l'application tourne sous
le compte « recette » (aucun droit sudo par ailleurs), pilotée par tauri-driver lancé sous ce compte ; le banc garde
sudo pour installer A, lire les journaux et arrêter les processus. Preuves de la voie : journal de la règle polkit
(pkexec) ou journal sudo de recette (sudo), et absence de l'autre ; empreinte de /usr/bin/fontshift comparée au
binaire extrait de B (dpkg-deb -x) ; version du paquet.

    python3 e2e/recette/scenario_deb.py --voie pkexec|sudo

RECETTE_POLKIT_LOG : fichier du journal de polkitd hors systemd (conteneur) ; sur un runner, journalctl.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from commun import (NON_COUVERT, PARTIEL, REUSSI, ECHOUE, Pilote, Rapport, attendre, demarrer_serveur, dossier_recette,  # noqa: E402
                    env_application, garde_secrets, sha256, texte_erreur)
from parcours import POLICE, parcours  # noqa: E402

COMPTE, HOME, BIN = 'recette', '/home/recette', '/usr/bin/fontshift'
JOURNAL_SUDO = '/var/log/fontshift-recette-sudo.log'
MARQUE_POLKIT = 'fontshift-recette : pkexec autorisé : /usr/bin/dpkg -i /home/recette/tmp/tauri_deb_update'
MARQUE_COMMANDE = 'COMMAND=/usr/bin/dpkg -i /home/recette/tmp/tauri_deb_update'


def sudo(*cmd):
    return subprocess.run(['sudo', '-n', *cmd], capture_output=True, text=True)


class Deb:
    def __init__(self, rec, voie):
        self.rec, self.voie = rec, voie
        self.captures = os.path.join(rec, 'captures', f'deb-{voie}')
        os.makedirs(self.captures, exist_ok=True)
        self.cibles = ['linux-x86_64-deb']
        self.deb = {}
        self.ref = {}
        for v in ('A', 'B'):
            (self.deb[v],) = [f for f in glob.glob(os.path.join(rec, 'builds', v, '*.deb'))]
            x = os.path.join(rec, 'extraits', v)
            shutil.rmtree(x, ignore_errors=True)
            os.makedirs(x)
            subprocess.run(['dpkg-deb', '-x', self.deb[v], x], check=True)
            self.ref[sha256(os.path.join(x, BIN.lstrip('/')))] = v
        self.paquet = subprocess.run(['dpkg-deb', '-f', self.deb['A'], 'Package'], capture_output=True, text=True).stdout.strip()
        self.publie = os.path.join(rec, 'publication', 'site', 'updates', '1.6.0-recette.2', 'Fontshift-Linux.deb')
        self.police = f'{HOME}/polices/inter.woff2'
        env = env_application(HOME, rec, ':99')
        garder = ('HOME', 'DISPLAY', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'XDG_CACHE_HOME', 'TMPDIR', 'LANG', 'LANGUAGE', 'NO_PROXY', 'no_proxy')
        self.env = {k: env[k] for k in garder}
        self.env.update(SSL_CERT_FILE=f'{HOME}/recette-ca.pem', PATH='/usr/local/bin:/usr/bin:/bin')
        self.sessions = 0
        # Journaux en fichier (polkitd hors systemd, sudo) : seules les lignes écrites pendant ce scénario comptent.
        self.debut_polkit = os.path.getsize(os.environ['RECETTE_POLKIT_LOG']) if os.environ.get('RECETTE_POLKIT_LOG') else 0
        self.debut_sudo = int(sudo('stat', '-c', '%s', JOURNAL_SUDO).stdout.strip() or 0)

    # --- installation et processus --------------------------------------------------------------------------
    def installee(self):
        return self.ref.get(sha256(BIN)) if os.path.exists(BIN) else None

    def decrire_installation(self):
        v = subprocess.run(['dpkg-query', '-W', '-f=${Version}', self.paquet], capture_output=True, text=True).stdout.strip()
        e = sha256(BIN)[:12] if os.path.exists(BIN) else 'absent'
        return f'{BIN} {e}… ({self.installee() or "inconnu"}), paquet {self.paquet} {v or "absent"}'

    def filtre_processus(self, exe, argv0):
        return exe == BIN or argv0 == BIN

    def tuer(self, pid):
        sudo('kill', str(pid))

    def produits(self):
        out = sudo('find', HOME, '-type', 'f', '(', '-name', '*.woff2', '-o', '-name', '*.ttf', '-o', '-name', '*.css', ')',
                   '-not', '-path', f'{HOME}/.*', '-not', '-path', f'{HOME}/polices/*').stdout.split()
        return sorted(os.path.relpath(f, HOME) for f in out)

    def lancer(self):
        self.sessions += 1
        return Pilote(BIN, self.env, os.path.join(self.rec, 'journaux', f'deb-{self.voie}-driver-{self.sessions}.log'),
                      prefixe=['sudo', '-n', '-u', COMPTE, 'env'], port=4444)

    # --- preuve de la voie -------------------------------------------------------------------------------------
    def _polkit(self, t0):
        f = os.environ.get('RECETTE_POLKIT_LOG')
        if f:
            with open(f, errors='replace') as h:
                h.seek(self.debut_polkit)
                return h.read()
        return sudo('journalctl', '-o', 'cat', '--since', f'@{int(t0) - 5}', '-u', 'polkit').stdout

    def _sudo(self, t0):
        texte = sudo('tail', '-c', f'+{self.debut_sudo + 1}', JOURNAL_SUDO).stdout
        texte += sudo('journalctl', '-o', 'cat', '--since', f'@{int(t0) - 5}', '_COMM=sudo').stdout
        return ' '.join(texte.split())  # lignes repliées par sudo réunies

    def preuve_voie(self, t0):
        # pkexec : journal de la règle polkit (polkit.log) ou journal de pkexec lui-même (« Executing command »).
        regle = MARQUE_POLKIT in self._polkit(t0)
        pkexec_journal = MARQUE_COMMANDE in sudo('journalctl', '-o', 'cat', '--since', f'@{int(t0) - 5}', '_COMM=pkexec').stdout
        polkit = regle or pkexec_journal
        par_sudo = MARQUE_COMMANDE in self._sudo(t0)
        detail = (f'règle polkit {"journalisée" if regle else "non journalisée"}, pkexec {"journalisé" if pkexec_journal else "non journalisé"}, '
                  f'sudo {"utilisé" if par_sudo else "non utilisé"}')
        attendu, autre = (polkit, par_sudo) if self.voie == 'pkexec' else (par_sudo, polkit)
        if attendu and not autre:
            return REUSSI, detail
        if self.installee() == 'B' and not autre:
            return PARTIEL, detail + ' (B installée, preuve de la voie absente)'
        return ECHOUE, detail


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--voie', choices=('pkexec', 'sudo'), required=True)
    voie = a.parse_args().voie
    garde_secrets()
    rec = dossier_recette()
    r = Rapport(f'linux-deb-{voie}', os.path.join(rec, 'rapports', f'linux-deb-{voie}.json'), format='deb', voie=voie)
    serveur = xvfb = sc = None
    code_erreur = None
    try:
        if sudo('true').returncode:
            raise RuntimeError('le banc doit pouvoir utiliser sudo sans mot de passe (machine de recette)')
        regle = os.path.exists('/etc/polkit-1/rules.d/49-fontshift-recette.rules')
        sudoers = sudo('test', '-f', '/etc/sudoers.d/fontshift-recette').returncode == 0
        r.verifier('voie-preparee', (regle and not sudoers) if voie == 'pkexec' else (sudoers and not regle),
                   f'voie {voie} seule préparée (voie_linux.sh)', f'règle polkit {regle}, règle sudoers {sudoers}')
        sc = Deb(rec, voie)
        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'publier.py'), '--cibles', ','.join(sc.cibles)], check=True)
        serveur = demarrer_serveur(rec, os.path.join(rec, 'publication', 'site'))

        inst = sudo('dpkg', '-i', sc.deb['A'])
        if inst.returncode:
            inst = sudo('apt-get', 'install', '-y', '--no-install-recommends', sc.deb['A'])
        open(os.path.join(rec, 'journaux', f'deb-{voie}-installation-A.log'), 'w').write(inst.stdout + inst.stderr)
        sudo('install', '-d', '-o', COMPTE, '-g', COMPTE, '-m', '755', f'{HOME}/polices')
        sudo('install', '-o', COMPTE, '-g', COMPTE, '-m', '644', POLICE, sc.police)
        sudo('install', '-m', '644', os.path.join(rec, 'tls', 'ca.pem'), f'{HOME}/recette-ca.pem')
        sudo('install', '-d', '-o', COMPTE, '-g', COMPTE, '-m', '700', f'{HOME}/tmp')
        xvfb = subprocess.Popen(['sudo', '-n', '-u', COMPTE, 'Xvfb', ':99', '-screen', '0', '1440x960x24', '-nolisten', 'tcp'],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)
        parcours(r, rec, sc)
        if voie == 'pkexec':
            r.ajouter('dialogue-authentification', NON_COUVERT, 'dialogue de mot de passe réel (agent polkit de GNOME ou KDE)',
                      'remplacé par une règle polkit de recette : jamais une validation de ce dialogue')
        else:
            r.ajouter('mot-de-passe-graphique', NON_COUVERT, 'mot de passe par zenity ou kdialog, puis sudo',
                      'zenity et kdialog absents ; sudo sans mot de passe (règle de recette limitée à dpkg -i)')
    except Exception as e:  # noqa: BLE001
        code_erreur = texte_erreur(e)
    finally:
        if xvfb:
            xvfb.terminate()
        if serveur:
            serveur.terminate()
        j = os.path.join(rec, 'journaux')
        open(f'{j}/deb-{voie}-polkit.log', 'w').write(sudo('journalctl', '-o', 'short-iso', '-u', 'polkit', '-n', '200').stdout)
        open(f'{j}/deb-{voie}-sudo.log', 'w').write(sudo('cat', JOURNAL_SUDO).stdout)
        sudo('dpkg', '-r', sc.paquet if sc else 'fontshift')
    sys.exit(r.terminer(code_erreur))


if __name__ == '__main__':
    main()
