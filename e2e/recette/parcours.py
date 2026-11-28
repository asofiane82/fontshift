"""Parcours de mise à jour réel A → B (lot 6B), commun à tous les formats d'installeur.

Le scénario fournit : le lancement d'une session pilotée, l'identification de l'installation (A, B ou inconnue,
par l'empreinte du binaire installé), le filtre des processus de l'application, l'arrêt d'un processus, la lecture
des fichiers produits et la preuve de la voie d'installation. Étapes et contrôles :
manifeste servi en HTTPS ; A installée et lancée (compilation de publication, aucune simulation) ; vérification
automatique ; préférences choisies dans Réglages ; conversion réelle ; artefact altéré refusé, A intacte ; B
téléchargée, vérifiée et installée par la voie attendue ; « Redémarrer maintenant » ; B relancée : version,
préférences conservées, aucune nouvelle mise à jour.
"""
import json
import os
import shutil
import time

from commun import ECHOUE, NON_COUVERT, PARTIEL, REUSSI, VERSION_A, VERSION_B, attendre, journal_serveur, lire, processus

POLICE = os.path.join(os.path.dirname(__file__), '..', '..', 'engine', 'tests', 'inter-latin-opsz-normal.woff2')
CLES_PREFS = ('fontaine.theme', 'fontaine.appearance', 'fontaine.lang', 'fontaine.options')


def prefs(p):
    return p.d.execute_script("const o = {}; for (const k of arguments[0]) o[k] = localStorage.getItem(k); return o;", list(CLES_PREFS))


def parcours(r, rec, sc):
    """`sc` : objet du scénario (lancer, installee, filtre_processus, tuer, produits, police, preuve_voie, publie,
    captures)."""
    cap = lambda nom: os.path.join(sc.captures, nom)  # noqa: E731
    man = json.loads(lire(rec, '/updates/latest.json'))
    r.verifier('manifeste', man.get('version') == VERSION_B and set(man.get('platforms', {})) == set(sc.cibles),
               'manifeste de recette servi en HTTPS (autorité de recette)', f"version {man.get('version')}, cibles {sorted(man.get('platforms', {}))}")
    r.verifier('installation-A', sc.installee() == 'A', 'A installée par son installeur', sc.decrire_installation())

    p = sc.lancer()
    try:
        r.verifier('lancement-A', p.pret(), 'A lancée et pilotée (WebDriver)')
        s = p.etat()
        r.verifier('version-A', s.get('current') == VERSION_A and s.get('enabled') and not s.get('simulated'),
                   'compilation de publication, programme de mise à jour actif, aucune simulation', f"version {s.get('current')}")
        carte = attendre(p.carte, 30)
        r.verifier('verification-auto', carte and VERSION_B in carte and '/updates/latest.json' in journal_serveur(rec),
                   'vérification automatique au démarrage (HTTPS)', f'carte « {carte} »')
        p.capture(cap('A-carte.png'))

        # Préférences par l'interface (Réglages › Apparence) : thème (4e), apparence sombre.
        fen = p.reglages()
        theme = p.d.execute_script("const r = document.querySelectorAll('[role=radiogroup]')[0].querySelectorAll('[role=radio]')[3]; r.scrollIntoView({ block: 'center' }); r.click(); return r.textContent.trim().split('\\n')[0];")
        time.sleep(0.3)
        p.d.execute_script("const r = [...document.querySelectorAll('[role=radiogroup]')[1].querySelectorAll('[role=radio]')].find((b) => b.textContent.includes('Sombre')); r.scrollIntoView({ block: 'center' }); r.click();")
        time.sleep(0.5)
        p.capture(cap('A-reglages.png'))
        p.d.switch_to.window(p.main)
        time.sleep(0.5)
        choisies = prefs(p)
        r.verifier('preferences-A', choisies.get('fontaine.appearance') == 'dark' and choisies.get('fontaine.theme'), 'préférences choisies dans Réglages',
                   f'thème « {theme} », {json.dumps(choisies, ensure_ascii=False)}')

        # Conversion réelle d'une police (réglages par défaut).
        p.d.find_element('css selector', 'input[data-font-input]').send_keys(sc.police)
        pret = attendre(lambda: p.d.execute_script("const b = document.querySelector('main footer button.btn-primary'); return b && !b.disabled"), 240)
        if pret:
            p.d.find_element('css selector', 'main footer button.btn-primary').click()
        fichiers = attendre(lambda: (lambda f: f if any(x.endswith('fontshift-fonts.css') for x in f) else None)(sc.produits()), 240, 1)
        r.verifier('conversion', fichiers and any(x.endswith('.woff2') for x in fichiers), 'conversion réelle dans l\'application installée',
                   ', '.join(fichiers or [])[:300])
        p.capture(cap('A-conversion.png'))

        # Artefact altéré (un octet) à l'adresse publiée, signature d'origine : refus, A intacte.
        publie = sc.publie
        intact = publie + '.intact'
        shutil.copy(publie, intact)
        data = bytearray(open(publie, 'rb').read())
        data[len(data) // 2] ^= 0xFF
        open(publie, 'wb').write(data)
        fen = p.reglages('about')
        p.bouton_maj('^Mettre à jour$')
        s = p.attendre_phase(('error', 'installed', 'ready'), 180)
        p.capture(cap('A-altere-refuse.png'))
        r.verifier('artefact-altere', s and s.get('phase') == 'error' and s.get('error') == 'signature' and sc.installee() == 'A',
                   'artefact altéré refusé (signature), A intacte', f"phase {s and s.get('phase')}, erreur {s and s.get('error')}")

        # B intact : installation réelle par la voie attendue.
        shutil.copy(intact, publie)
        os.remove(intact)
        p.bouton_maj('^Rechercher des mises à jour$') or p.bouton_maj('^Réessayer$')
        s = p.attendre_phase(('available',), 60)
        r.verifier('proposee', s and s.get('version') == VERSION_B, 'nouvelle recherche : B proposée', f"{s and s.get('phase')} {s and s.get('version')}")
        t0 = time.time()
        p.bouton_maj('^Mettre à jour$')
        mi = attendre(lambda: (lambda x: x if x.get('phase') == 'downloading' and x.get('downloaded', 0) > 0 else None)(p.etat()), 30, 0.05)
        s = p.attendre_phase(('installed', 'error'), 300, 0.25)
        p.capture(cap('A-installee.png'))
        taille = os.path.getsize(publie)
        chemin = '/updates/' + os.path.relpath(publie, os.path.join(os.path.dirname(publie), '..'))
        servi = journal_serveur(rec).count(chemin)
        detail = f"{servi} téléchargement(s) de {chemin} servis ; progression {mi and mi.get('downloaded')} sur {mi and mi.get('total')} octets (fichier {taille})"
        if mi and mi.get('total') == taille and servi >= 2:
            r.ajouter('telechargement', REUSSI, 'téléchargement réel, progression suivie', detail)
        elif servi >= 2:
            r.ajouter('telechargement', PARTIEL, 'téléchargement réel servi, progression non observée (trop rapide)', detail)
        else:
            r.ajouter('telechargement', ECHOUE, 'téléchargement réel', detail)
        r.verifier('installation-B', s and s.get('phase') == 'installed' and sc.installee() == 'B',
                   'signature vérifiée, B installée à la place de A', f"phase {s and s.get('phase')} {s and s.get('error') or ''} ; {sc.decrire_installation()}")
        statut, detail = sc.preuve_voie(t0)
        r.ajouter('voie', statut, f'voie d\'installation : {sc.voie}', detail)
        texte = p.texte_maj()
        r.verifier('redemarrage-propose', 'Redémarrer maintenant' in texte, '« Redémarrer maintenant » proposé, aucun redémarrage forcé')

        avant = prefs(p)  # état enregistré juste avant le redémarrage (options de la conversion comprises)
        anciens = {pid for pid, _ in processus(sc.filtre_processus)}
        try:
            p.d.set_script_timeout(5)
            p.bouton_maj('^Redémarrer maintenant$')
        except Exception:
            pass  # la session WebDriver s'interrompt avec le redémarrage
    finally:
        p.fermer()

    nouveaux = attendre(lambda: [x for x in processus(sc.filtre_processus) if x[0] not in anciens] or None, 30, 0.5)
    partis = attendre(lambda: all(not os.path.exists(f'/proc/{pid}') for pid in anciens) or None, 15, 0.5)
    r.verifier('redemarrage', nouveaux and partis, 'redémarrage réel : ancien processus terminé, nouveau processus lancé',
               f'avant {sorted(anciens)}, après {[x[0] for x in nouveaux or []]}')
    time.sleep(4)
    for pid, _ in processus(sc.filtre_processus):
        sc.tuer(pid)
    attendre(lambda: not processus(sc.filtre_processus), 15)

    p = sc.lancer()
    try:
        p.pret()
        s = p.etat()
        r.verifier('version-B', s.get('current') == VERSION_B and not s.get('simulated'), 'B relancée : version', f"version {s.get('current')}")
        apres = prefs(p)
        r.verifier('preferences-B', apres == avant and apres.get('fontaine.theme') == choisies.get('fontaine.theme'),
                   'préférences et options conservées par la mise à jour', json.dumps(apres, ensure_ascii=False))
        time.sleep(5)
        r.verifier('a-jour', p.carte() is None, 'B : vérification automatique, aucune carte (déjà à jour)')
        p.capture(cap('B-principale.png'))
        p.reglages('about')
        p.bouton_maj('^Rechercher des mises à jour$')
        ok = attendre(lambda: f'Fontshift est à jour (version {VERSION_B})' in p.texte_maj(), 30)
        p.capture(cap('B-a-jour.png'))
        r.verifier('a-jour-manuel', ok, 'recherche manuelle : « Fontshift est à jour »')
    finally:
        p.fermer()
    for pid, _ in processus(sc.filtre_processus):
        sc.tuer(pid)


__all__ = ['parcours', 'ECHOUE', 'NON_COUVERT', 'PARTIEL', 'REUSSI']
