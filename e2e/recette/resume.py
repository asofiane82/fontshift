"""Résumé d'une campagne de recette (lot 6B) : rapports JSON des scénarios → Markdown, verdict strict.

Un rapport n'est retenu que s'il est complet : JSON lisible, scénario connu (commun.SCENARIOS), marqueur de fin
« fin », contrôles tous identifiés et uniques, statuts connus, tous les contrôles obligatoires présents (et couverts),
toutes les limites déclarées présentes avec le statut « non couvert ». Sinon le scénario est « échoué » : un rapport
interrompu ou incomplet n'est jamais compté comme réussi.

Verdict d'un scénario, sur son périmètre : échoué (rapport invalide, contrôle échoué), sinon partiel (contrôle
partiel), sinon réussi. Les contrôles non couverts sont hors périmètre : toujours listés à part, jamais comptés
comme réussis. La campagne n'est réussie que si chaque scénario attendu l'est ; une campagne sans scénario, un
scénario inconnu, manquant, inattendu ou en double la font échouer.
Écrit dans GITHUB_STEP_SUMMARY s'il existe, et sur la sortie standard. Code de retour 0 seulement si réussie.

    python3 e2e/recette/resume.py <dossier des rapports> --attendus linux-deb-pkexec,linux-deb-sudo
"""
import argparse
import glob
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
from commun import NON_COUVERT, SCENARIOS, STATUTS  # noqa: E402


def valider(d):
    """Liste des défauts d'un rapport (vide : rapport complet)."""
    if not isinstance(d, dict):
        return ['rapport illisible (objet JSON attendu)']
    defauts = []
    nom = d.get('scenario')
    if nom not in SCENARIOS:
        return [f'scénario inconnu : {nom!r}']
    if not d.get('fin'):
        defauts.append('rapport interrompu (marqueur de fin absent)')
    controles = d.get('controles')
    if not isinstance(controles, list) or not controles:
        return defauts + ['aucun contrôle']
    ids = []
    for c in controles:
        if not isinstance(c, dict) or not isinstance(c.get('id'), str) or not c.get('id') or not c.get('libelle'):
            defauts.append('contrôle sans identifiant ou sans libellé')
            continue
        ids.append(c['id'])
        if c.get('statut') not in STATUTS:
            defauts.append(f"statut inconnu pour {c['id']} : {c.get('statut')!r}")
    doublons = sorted(i for i, n in Counter(ids).items() if n > 1)
    if doublons:
        defauts.append('contrôles en double : ' + ', '.join(doublons))
    statut = {c['id']: c.get('statut') for c in controles if isinstance(c, dict) and isinstance(c.get('id'), str)}
    attendu = SCENARIOS[nom]
    manquants = [i for i in attendu['obligatoires'] if i not in statut]
    if manquants:
        defauts.append('contrôles obligatoires absents : ' + ', '.join(manquants))
    non_couverts = [i for i in attendu['obligatoires'] if statut.get(i) == NON_COUVERT]
    if non_couverts:
        defauts.append('contrôles obligatoires non couverts : ' + ', '.join(non_couverts))
    limites = [i for i in attendu['non_couverts'] if statut.get(i) != NON_COUVERT]
    if limites:
        defauts.append('limites déclarées absentes ou mal qualifiées : ' + ', '.join(limites))
    return defauts


def verdict(d, defauts):
    if defauts:
        return 'échoué'
    statuts = {c['statut'] for c in d['controles']}
    return 'échoué' if 'échoué' in statuts else 'partiel' if 'partiel' in statuts else 'réussi'


def main():
    a = argparse.ArgumentParser()
    a.add_argument('dossier')
    a.add_argument('--attendus', default='')
    args = a.parse_args()
    attendus = [n for n in args.attendus.split(',') if n]
    erreurs = []  # défauts de campagne
    if not attendus:
        erreurs.append('campagne sans aucun scénario sélectionné : refusée')
    inconnus = [n for n in attendus if n not in SCENARIOS]
    if inconnus:
        erreurs.append('scénarios attendus inconnus : ' + ', '.join(inconnus))
    if len(set(attendus)) != len(attendus):
        erreurs.append('scénario attendu en double')

    rapports, defauts = {}, {}
    for f in sorted(glob.glob(os.path.join(args.dossier, '**', '*.json'), recursive=True)):
        rel = os.path.relpath(f, args.dossier)
        try:
            with open(f, encoding='utf-8') as h:
                d = json.load(h)
        except (OSError, ValueError):
            erreurs.append(f'rapport illisible : {rel}')
            continue
        nom = d.get('scenario') if isinstance(d, dict) else None
        if nom in rapports:
            erreurs.append(f'rapport en double pour {nom} : {rel}')
            defauts.setdefault(nom, []).append('rapport en double')
            continue
        if nom not in attendus:
            erreurs.append(f'rapport inattendu : {rel} ({nom!r})')
            continue
        rapports[nom] = d
        defauts[nom] = defauts.get(nom, []) + valider(d)

    lignes = ['# Recette Fontshift', '',
              'Une compilation réussie n\'est jamais comptée comme une recette réussie. Verdict sur le périmètre de chaque '
              'scénario ; les contrôles non couverts sont hors périmètre et restent à valider ailleurs.', '',
              '| Scénario | Verdict sur le périmètre | Réussis | Échoués | Partiels | Hors périmètre (non couverts) | Système |',
              '|---|---|---|---|---|---|---|']
    verdicts = {}
    for nom in attendus:
        if nom not in rapports:
            verdicts[nom] = 'échoué'
            lignes.append(f'| {nom} | **échoué** (aucun rapport) | | | | | |')
            continue
        d = rapports[nom]
        v = verdicts[nom] = verdict(d, defauts[nom])
        n = Counter(c.get('statut') for c in d['controles'] if isinstance(c, dict))
        s = d.get('systeme', {})
        precision = ' (rapport invalide)' if defauts[nom] else ''
        lignes.append(f"| {nom} | **{v}**{precision} | {n['réussi']} | {n['échoué']} | {n['partiel']} | {n['non couvert']} | "
                      f"{s.get('os', '')}{' (CI ' + s['image'] + ')' if s.get('image') else ''} |")

    global_v = 'échoué' if erreurs or 'échoué' in verdicts.values() or not verdicts else (
        'partiel' if 'partiel' in verdicts.values() else 'réussi')
    lignes += ['', f'**Campagne : {global_v}.**']
    if erreurs:
        lignes += ['', '## Défauts de campagne', ''] + [f'- {e}' for e in erreurs]
    for nom, d in rapports.items():
        lignes += ['', f'## {nom}', '']
        if defauts[nom]:
            lignes += ['Rapport refusé :', ''] + [f'- {x}' for x in defauts[nom]] + ['']
        if d.get('meta'):
            lignes += ['Paramètres : ' + ', '.join(f'{k} {v}' for k, v in d['meta'].items()), '']
        lignes += ['| Statut | Contrôle | Détail |', '|---|---|---|']
        for x in d['controles']:
            if not isinstance(x, dict) or x.get('statut') == NON_COUVERT:
                continue
            detail = str(x.get('detail', '')).replace('|', '\\|').replace('\n', ' ')[:240]
            lignes.append(f"| {x.get('statut')} | {x.get('libelle')} | {detail} |")
        hors = [x for x in d['controles'] if isinstance(x, dict) and x.get('statut') == NON_COUVERT]
        if hors:
            lignes += ['', 'Hors périmètre (non couverts, à valider ailleurs) :', '']
            lignes += [f"- {x.get('libelle')} : {x.get('detail', '')}" for x in hors]
        for lim in d.get('limites', []):
            lignes.append(f'- Limite : {lim}')
    texte = '\n'.join(lignes) + '\n'
    print(texte)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f:
            f.write(texte)
    sys.exit(0 if global_v == 'réussi' else 1)


if __name__ == '__main__':
    main()
