"""Parcours de mise à jour réel A → B sous Windows (lot 6B.2), commun aux installeurs NSIS et MSI.

Différences avec le parcours Linux (parcours.py, inchangé) :
- le runner est en anglais : le français est d'abord choisi dans Réglages (préférence contrôlée avec les autres) ;
- rien n'est installé au téléchargement : B téléchargée et vérifiée attend le clic sur « Installer et redémarrer »
  (contrôlé : phase, texte, A toujours installée, aucun installeur lancé) ;
- le clic ferme Fontshift et lance l'installeur ; le banc attend que A se ferme d'elle-même, arrête alors les pilotes
  WebDriver, puis observe la relance par l'installeur. La relance est prouvée sur l'historique des processus
  (windows.preuve_relance) avant toute nouvelle session WebDriver ; le banc ne lance rien entre le clic et la preuve.
Le scénario (scenario_windows.py) fournit : versions, cibles, installation, empreintes, observateur de processus,
lancement piloté, fichiers produits, unicité et voie d'installation.
"""
import json
import os
import shutil
import time

import windows as w
from commun import ECHOUE, PARTIEL, REUSSI, attendre, journal_serveur, lire, texte_erreur
from parcours import prefs

PRET = 'Mise à jour téléchargée et signature vérifiée'
INSTALLER = '^Installer et redémarrer$'
# Session B : libellés français attendus (préférence conservée) ; anglais toléré pour piloter malgré tout, l'écart
# étant alors relevé par « preferences-B ».
RECHERCHER = '^(Rechercher des mises à jour|Check for updates)$'


def choisir_francais(p):
    """Réglages › Langue : ouvre la liste et choisit « Français » (clic, comme un utilisateur)."""
    p.d.execute_script("const b = document.querySelector('button[aria-haspopup=listbox][aria-labelledby^=\"lg-\"]');"
                       "b.scrollIntoView({ block: 'center' }); b.click();")
    time.sleep(0.4)
    return p.d.execute_script("const o = [...document.querySelectorAll('[role=listbox] [role=option]')]"
                              ".find((x) => x.textContent.trim().startsWith('Français'));"
                              "if (!o) return null; o.scrollIntoView({ block: 'center' }); o.click(); return o.textContent.trim();")


def parcours(r, rec, sc):
    va, vb = sc.versions
    cap = lambda nom: os.path.join(sc.captures, nom)  # noqa: E731
    man = json.loads(lire(rec, '/updates/latest.json'))
    r.verifier('manifeste', man.get('version') == vb and set(man.get('platforms', {})) == set(sc.cibles),
               'manifeste de recette servi en HTTPS (autorité de recette)', f"version {man.get('version')}, cibles {sorted(man.get('platforms', {}))}")
    if not r.verifier('installation-A', sc.installee() == 'A' and sc.emplacement_attendu(), f'A installée par son installeur ({sc.fmt})',
                      sc.decrire_installation()):
        raise RuntimeError('A non installée à l\'emplacement attendu (ou installée en double) : parcours arrêté')

    p = sc.lancer()
    clic = None
    try:
        statut, detail = w.statut_session(p.pret(90), sc.pilote['version'], (p.d.capabilities or {}).get('browserVersion'))
        r.ajouter('lancement-A', statut, 'A lancée et pilotée (WebDriver), moteur de la session conforme au pilote', detail)
        s = p.etat()
        r.verifier('version-A', s.get('current') == va and s.get('enabled') and not s.get('simulated') and s.get('os') == 'windows',
                   'compilation de publication, programme de mise à jour actif, aucune simulation', f"version {s.get('current')}, système {s.get('os')}")
        carte = attendre(p.carte, 30)
        r.verifier('verification-auto', carte and vb in carte and '/updates/latest.json' in journal_serveur(rec),
                   'vérification automatique au démarrage (HTTPS, magasin du système)', f'carte « {carte} »')
        p.capture(cap('A-carte.png'))

        # Réglages : langue (le runner est en anglais), thème (4e), apparence sombre.
        p.reglages()
        option = choisir_francais(p)
        time.sleep(0.6)
        theme = p.d.execute_script("const r = document.querySelectorAll('[role=radiogroup]')[0].querySelectorAll('[role=radio]')[3]; r.scrollIntoView({ block: 'center' }); r.click(); return r.textContent.trim().split('\\n')[0];")
        time.sleep(0.3)
        p.d.execute_script("const r = [...document.querySelectorAll('[role=radiogroup]')[1].querySelectorAll('[role=radio]')].find((b) => b.textContent.includes('Sombre')); r.scrollIntoView({ block: 'center' }); r.click();")
        time.sleep(0.5)
        p.capture(cap('A-reglages.png'))
        p.d.switch_to.window(p.main)
        time.sleep(0.5)
        choisies = prefs(p)
        langue_doc = p.d.execute_script('return document.documentElement.lang')
        r.verifier('langue', choisies.get('fontaine.lang') == 'fr' and langue_doc == 'fr', 'français choisi dans Réglages (système en anglais)',
                   f'option « {option} », langue du document « {langue_doc} »')
        r.verifier('preferences-A', choisies.get('fontaine.appearance') == 'dark' and choisies.get('fontaine.theme'), 'préférences choisies dans Réglages',
                   f'thème « {theme} », {json.dumps(choisies, ensure_ascii=False)} ; profil WebView2 : {sc.profil_webview()}')

        # Conversion réelle d'une police (réglages par défaut, dossier de sortie par défaut de l'application).
        sc.sortie = p.appel('default_output_dir')
        existants = set(sc.produits())
        p.d.find_element('css selector', 'input[data-font-input]').send_keys(sc.police)
        pret = attendre(lambda: p.d.execute_script("const b = document.querySelector('main footer button.btn-primary'); return b && !b.disabled"), 240)
        if pret:
            p.d.find_element('css selector', 'main footer button.btn-primary').click()
        nouveaux = lambda: [x for x in sc.produits() if x not in existants]  # noqa: E731
        fichiers = attendre(lambda: (lambda f: f if any(x.endswith('fontshift-fonts.css') for x in f) else None)(nouveaux()), 240, 1)
        r.verifier('conversion', fichiers and any(x.endswith('.woff2') for x in fichiers), 'conversion réelle dans l\'application installée',
                   f"{sc.sortie} : " + ', '.join(fichiers or [])[:300])
        p.capture(cap('A-conversion.png'))

        # Artefact altéré (un octet) à l'adresse publiée, signature d'origine : refus, A intacte, aucun installeur.
        intact = sc.publie + '.intact'
        shutil.copy(sc.publie, intact)
        data = bytearray(open(sc.publie, 'rb').read())
        data[len(data) // 2] ^= 0xFF
        open(sc.publie, 'wb').write(data)
        t_altere = time.time()
        p.reglages('about')
        p.bouton_maj('^Mettre à jour$')
        s = p.attendre_phase(('error', 'downloaded', 'installed'), 180)
        p.capture(cap('A-altere-refuse.png'))
        lances = sc.installeurs_depuis(t_altere)
        r.verifier('artefact-altere', s and s.get('phase') == 'error' and s.get('error') == 'signature' and sc.installee() == 'A' and not lances,
                   'artefact altéré refusé (signature), A intacte, aucun installeur lancé',
                   f"phase {s and s.get('phase')}, erreur {s and s.get('error')}, installeurs {len(lances)}")

        # B intact : téléchargement et vérification, puis attente du clic.
        shutil.copy(intact, sc.publie)
        os.remove(intact)
        p.bouton_maj('^Rechercher des mises à jour$') or p.bouton_maj('^Réessayer$')
        s = p.attendre_phase(('available',), 60)
        r.verifier('proposee', s and s.get('version') == vb, 'nouvelle recherche : B proposée', f"{s and s.get('phase')} {s and s.get('version')}")
        t0 = time.time()
        p.bouton_maj('^Mettre à jour$')
        mi = attendre(lambda: (lambda x: x if x.get('phase') == 'downloading' and x.get('downloaded', 0) > 0 else None)(p.etat()), 30, 0.05)
        s = p.attendre_phase(('downloaded', 'installing', 'installed', 'error'), 300, 0.25)
        taille = os.path.getsize(sc.publie)
        journal = journal_serveur(rec)
        servi, autre = journal.count(sc.chemin_publie), journal.count(sc.chemin_autre)
        detail = (f"{servi} téléchargement(s) de {sc.chemin_publie}, {autre} de {sc.chemin_autre} (autre format) ; progression "
                  f"{mi and mi.get('downloaded')} sur {mi and mi.get('total')} octets (fichier {taille})")
        if mi and mi.get('total') == taille and servi >= 2 and autre == 0:
            r.ajouter('telechargement', REUSSI, 'téléchargement réel de l\'installeur de son format, progression suivie', detail)
        elif servi >= 2 and autre == 0:
            r.ajouter('telechargement', PARTIEL, 'téléchargement réel servi, progression non observée (trop rapide)', detail)
        else:
            r.ajouter('telechargement', ECHOUE, 'téléchargement réel de l\'installeur de son format', detail)
        texte = p.texte_maj()
        lances = sc.installeurs_depuis(t0)
        attente = sc.attente_avant_installation()
        r.verifier('pret-avant-installation', s and s.get('phase') == 'downloaded' and PRET in texte and 'Installer et redémarrer' in texte
                   and sc.installee() == 'A' and not lances and attente[0],
                   'B téléchargée et vérifiée, rien installé avant le clic (« Installer et redémarrer » proposé)',
                   f"phase {s and s.get('phase')} {s and s.get('error') or ''} ; {sc.decrire_installation()} ; installeurs {len(lances)} ; {attente[1]}")
        p.capture(cap('A-prete.png'))

        # Clic : A se ferme d'elle-même et lance l'installeur.
        avant = prefs(p)  # état enregistré juste avant l'installation (langue et options de la conversion comprises)
        journal_avant = journal_serveur(rec).count('/updates/latest.json')
        pids_a = sc.pids_application()
        t_clic = time.time()
        clic = p.bouton_maj(INSTALLER)
    except BaseException:
        if clic is None:
            p.fermer()
        else:
            sc.arreter_pilotes(p)
        raise
    if clic is None:  # bouton absent : rien n'a été lancé ; fin du parcours sur un échec explicite
        p.fermer()
        r.ajouter('installation-explicite', ECHOUE, '« Installer et redémarrer » cliqué par l\'utilisateur', 'bouton absent ou inactif')
        return

    fermee = attendre(lambda: sc.a_terminee(pids_a), 90, 0.1)
    t_pilotes = time.time()
    sc.arreter_pilotes(p)
    lances = sc.installeurs_depuis(t_clic)
    r.verifier('installation-explicite', bool(fermee and lances and pids_a),
               '« Installer et redémarrer » cliqué : A fermée d\'elle-même, installeur du greffon lancé',
               f"A (pid {sorted(pids_a)}) fermée {'avant' if fermee else 'PAS avant'} l'arrêt des pilotes ({t_pilotes - t_clic:.1f} s après le clic) ; "
               + '; '.join(f"{x['nom']} {x.get('cmd') or ''}"[:220] for x in lances[:2]))

    # Relance par l'installeur, observée sans aucune intervention du banc.
    relance = attendre(lambda: sc.relances(t_clic, pids_a) or None, 240, 0.25)
    frais = False
    if relance:
        time.sleep(1)
        frais = sc.obs.attendre_releve()  # fraîcheur exigée par la preuve (aucun succès sans elle)
    historique = sc.obs.instantane()
    # MSI : transaction Windows Installer du client et journal détaillé, preuve complémentaire de la relance
    # (recette nº 15) ; une lecture impossible n'apporte aucune preuve et ne masque rien.
    evenements, journaux, lecture = [], [], ''
    if relance and sc.fmt == 'msi':
        try:
            evenements, journaux = w.journal_msi(t_clic - 5), w.textes_journaux_msi(t_clic - 5)
        except Exception as e:  # noqa: BLE001
            lecture = f' ; événements ou journaux de Windows Installer illisibles ({texte_erreur(e)})'
    statut, detail = w.preuve_relance(historique, t_clic, sc.exe, sc.fmt, vb, set(pids_a), sc.pids_banc, frais, evenements, journaux)
    detail += lecture
    if relance:
        b = relance[0]
        try:
            proprio = w.proprietaire(b['pid'])
        except Exception as e:  # noqa: BLE001
            proprio = f'inconnu ({type(e).__name__})'
        time.sleep(5)
        sc.obs.attendre_releve()
        vivant = bool(sc.obs.vivants(lambda h: h['pid'] == b['pid']))
        demande = attendre(lambda: journal_serveur(rec).count('/updates/latest.json') > journal_avant, 30, 0.5)
        detail += f" ; compte {proprio} (banc : {sc.compte}) ; {'en cours' if vivant else 'arrêtée'} après 5 s ; " \
                  f"{'manifeste demandé' if demande else 'aucune demande du manifeste'} par B relancée"
        if statut == REUSSI and (proprio.casefold() != sc.compte.casefold() or not vivant):
            statut = ECHOUE
        elif statut == REUSSI and not demande:
            statut = PARTIEL
    elif not sc.contexte.get('shell') and sc.fmt == 'nsis':
        detail += ' ; aucune fenêtre de shell de session : RunAsUser du NSIS ne peut relancer l\'application'
    r.ajouter('redemarrage', statut, 'relance de B par l\'installeur lui-même (aucun lancement par le banc)', detail)
    r.preuve('processus', sc.historique_utile(t_clic))

    # Installation de B : empreinte, unicité, voie.
    attendre(lambda: sc.installee() == 'B', 120, 1)
    r.verifier('installation-B', sc.installee() == 'B', 'signature vérifiée, B installée à la place de A', sc.decrire_installation())
    ok, detail = sc.unicite()
    r.verifier('produit-unique', ok, 'une seule installation de Fontshift (contextes utilisateur et machine, vues 64 et 32 bits, Windows Installer)', detail)
    statut, detail = sc.preuve_voie(t_clic)
    r.ajouter('voie', statut, f'voie d\'installation : {sc.voie}', detail)

    # Session pilotée sur B (après la preuve) : version, préférences, plus aucune mise à jour.
    sc.tuer_application()
    p = sc.lancer()
    try:
        p.pret(90)
        s = p.etat()
        r.verifier('version-B', s.get('current') == vb and not s.get('simulated'), 'B relancée : version',
                   f"version {s.get('current')}, moteur de la session {(p.d.capabilities or {}).get('browserVersion')}")
        apres = prefs(p)
        r.verifier('preferences-B', apres == avant and apres.get('fontaine.lang') == 'fr' and apres.get('fontaine.theme') == choisies.get('fontaine.theme'),
                   'préférences (langue comprise) et options conservées par la mise à jour', json.dumps(apres, ensure_ascii=False))
        time.sleep(5)
        r.verifier('a-jour', p.carte() is None, 'B : vérification automatique, aucune carte (déjà à jour)')
        p.capture(cap('B-principale.png'))
        p.reglages('about')
        p.bouton_maj(RECHERCHER)
        s = p.attendre_phase(('upToDate', 'available', 'error'), 30)
        texte = p.texte_maj()
        p.capture(cap('B-a-jour.png'))
        r.verifier('a-jour-manuel', s and s.get('phase') == 'upToDate' and vb in texte, 'recherche manuelle : Fontshift est à jour',
                   f"phase {s and s.get('phase')} ; « {' '.join(texte.split())[:160]} »")
    finally:
        p.fermer()
    sc.tuer_application()
