"""Scénario Linux AppImage (lot 6B.1) : réutilisation du banc, parcours essentiel seulement.

La recette réelle de l'AppImage est acquise (lot 5, 23 sur 23) : ce scénario vérifie seulement que le banc partagé
la rejoue sans adaptation (même parcours que le .deb). Compte courant, dossier personnel jetable, AppImage installée
dans ~/Applications et remplacée sur place par le greffon (aucun privilège), extraction au lancement
(APPIMAGE_EXTRACT_AND_RUN, sans FUSE).

    python3 e2e/recette/scenario_appimage.py
"""
import glob
import os
import shutil
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from commun import (ECHOUE, REUSSI, Pilote, Rapport, demarrer_serveur, dossier_recette, env_application, garde_secrets, sha256,  # noqa: E402
                    texte_erreur)
from parcours import POLICE, parcours  # noqa: E402


class AppImage:
    voie = 'remplacement du fichier AppImage par le greffon (sans privilège)'
    cibles = ['linux-x86_64-appimage']

    def __init__(self, rec):
        self.rec = rec
        self.captures = os.path.join(rec, 'captures', 'appimage')
        os.makedirs(self.captures, exist_ok=True)
        self.home = os.path.join(rec, 'appimage-home')
        shutil.rmtree(self.home, ignore_errors=True)
        for d in ('Applications', 'tmp', 'polices'):
            os.makedirs(os.path.join(self.home, d))
        self.app = os.path.join(self.home, 'Applications', 'Fontshift.AppImage')
        self.src = {v: [f for f in glob.glob(os.path.join(rec, 'builds', v, '*.AppImage'))][0] for v in ('A', 'B')}
        self.ref = {sha256(f): v for v, f in self.src.items()}
        self.publie = os.path.join(rec, 'publication', 'site', 'updates', '1.6.0-recette.2', 'Fontshift-Linux.AppImage')
        self.police = os.path.join(self.home, 'polices', 'inter.woff2')
        shutil.copy(POLICE, self.police)
        self.env = env_application(self.home, rec, ':98')
        self.env['APPIMAGE_EXTRACT_AND_RUN'] = '1'
        self.sessions = 0

    def installee(self):
        return self.ref.get(sha256(self.app)) if os.path.exists(self.app) else None

    def decrire_installation(self):
        return f'~/Applications/Fontshift.AppImage {sha256(self.app)[:12]}… ({self.installee() or "inconnu"})'

    def filtre_processus(self, exe, argv0):
        extrait = exe.startswith(os.path.join(self.home, 'tmp', 'appimage_extracted_')) and exe.endswith('/fontshift')
        return extrait or argv0 == self.app

    def tuer(self, pid):
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass

    def produits(self):
        res = []
        for racine, _, fichiers in os.walk(self.home):
            rel = os.path.relpath(racine, self.home)
            if rel.split(os.sep)[0] in ('tmp', 'Applications', 'polices') or rel.startswith('.'):
                continue
            res += [os.path.join(rel, f) for f in fichiers if f.rsplit('.', 1)[-1] in ('woff2', 'ttf', 'css')]
        return sorted(res)

    def lancer(self):
        self.sessions += 1
        return Pilote(self.app, self.env, os.path.join(self.rec, 'journaux', f'appimage-driver-{self.sessions}.log'), port=4454)

    def preuve_voie(self, t0):
        ok = self.installee() == 'B'
        return (REUSSI if ok else ECHOUE), f'fichier remplacé sur place : {self.decrire_installation()}'


def main():
    garde_secrets()
    rec = dossier_recette()
    r = Rapport('linux-appimage', os.path.join(rec, 'rapports', 'linux-appimage.json'), format='appimage',
                portee='réutilisation du banc ; campagne complète acquise au lot 5')
    serveur = xvfb = None
    erreur = None
    try:
        sc = AppImage(rec)
        subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'publier.py'), '--cibles', ','.join(sc.cibles)], check=True)
        serveur = demarrer_serveur(rec, os.path.join(rec, 'publication', 'site'))
        shutil.copy(sc.src['A'], sc.app)
        os.chmod(sc.app, 0o755)
        xvfb = subprocess.Popen(['Xvfb', ':98', '-screen', '0', '1440x960x24', '-nolisten', 'tcp'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)
        parcours(r, rec, sc)
    except Exception as e:  # noqa: BLE001
        erreur = texte_erreur(e)
    finally:
        if xvfb:
            xvfb.terminate()
        if serveur:
            serveur.terminate()
    sys.exit(r.terminer(erreur))


if __name__ == '__main__':
    main()
