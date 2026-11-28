#!/usr/bin/env python3
"""Contrôle de confidentialité avant un push vers le dépôt public (lot 6B).

Inspecte tout ce que le push rendrait public, pas seulement la version finale :
- chaque commit de <base>..<tête> (message, adresses de l'auteur et du committer) ;
- chaque chemin ajouté ou modifié par chaque commit, contrôlé sous son nom même si l'objet est dédupliqué (même
  contenu sous plusieurs noms, objet déjà public réutilisé sous un nom sensible) ;
- chaque nouvel objet (git rev-list --objects <base>..<tête>), y compris les fichiers ajoutés puis supprimés par un
  commit ultérieur, qui restent lisibles dans l'historique ; leur liste est donnée à part ;
- éventuellement des fichiers de l'arbre de travail (--chemins), pour un contrôle avant commit.

Règles : matière de clé (PEM, minisign ou Tauri, jetons GitHub, AWS, Google, Slack, npm), secret de CI écrit en clair,
fichiers de clé, artefacts de compilation ou de recette, archives, journaux (bloquants) ; affectations de mots de
passe, adresses électroniques, chemins personnels, certificats, documents personnels, gros fichiers (à examiner).
Aucune valeur détectée n'est jamais affichée : catégorie, chemin, objet, commit et ligne seulement ; une adresse
électronique est masquée.

    python3 scripts/controle-publication.py origin/main main            # avant le push
    python3 scripts/controle-publication.py --chemins f1 f2 …           # fichiers non encore commités
    Code de retour : 0 sans constat bloquant ; 1 sinon (et, avec --strict, aussi pour un constat à examiner).
Compatible Python 3.9 (python3 de macOS), bibliothèque standard seulement.
"""
import argparse
import base64
import os
import re
import subprocess
import sys

BLOQUANT, EXAMINER = 'bloquant', 'à examiner'


def _b64(texte):
    return re.escape(base64.b64encode(texte.encode()).decode().rstrip('=')[:56]).encode()


# Contenu (octets). Les préfixes base64 sont calculés : aucune empreinte de clé n'est écrite en clair ici.
CONTENU = [
    (BLOQUANT, 'clé privée PEM', re.compile(rb'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----')),
    (BLOQUANT, 'clé secrète minisign', re.compile(rb'(?:rsign|minisign) encrypted secret key[^\n]*\r?\n\s*[A-Za-z0-9+/=]{60,}')),
    (BLOQUANT, 'clé secrète minisign (ligne de clé)', re.compile(rb'RWRTY0Iy[A-Za-z0-9+/]{100,}')),
    (BLOQUANT, 'fichier de clé Tauri (base64)', re.compile(_b64('untrusted comment: rsign encrypted secret key') + rb'[A-Za-z0-9+/=]{60,}')),
    (BLOQUANT, 'fichier de clé Tauri (base64)', re.compile(_b64('untrusted comment: minisign encrypted secret key') + rb'[A-Za-z0-9+/=]{60,}')),
    (BLOQUANT, 'jeton GitHub', re.compile(rb'\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{60,}')),
    (BLOQUANT, 'clé AWS', re.compile(rb'\bAKIA[0-9A-Z]{16}\b')),
    (BLOQUANT, 'clé Google', re.compile(rb'\bAIza[0-9A-Za-z_\-]{35}')),
    (BLOQUANT, 'jeton Slack', re.compile(rb'\bxox[abprs]-[0-9A-Za-z-]{10,}')),
    (BLOQUANT, 'jeton npm', re.compile(rb'\bnpm_[A-Za-z0-9]{36}\b')),
    (EXAMINER, 'certificat', re.compile(rb'-----BEGIN CERTIFICATE-{5}')),
]
# Secret de CI écrit en clair : NOM = valeur littérale (pas « ${{ secrets.… }} », « $VAR », chemin, gabarit, vide).
SECRET_CI = re.compile(rb'\b(TAURI_SIGNING_PRIVATE_KEY(?:_PASSWORD)?|APPLE_(?:PASSWORD|CERTIFICATE(?:_PASSWORD)?|API_KEY)'
                       rb'|GITHUB_TOKEN|GH_TOKEN|NPM_TOKEN)\b["\']?[ \t]*[:=][ \t]*["\']?([^\s"\'$<>{}~./][^\s"\']{5,})')
AFFECTATION = re.compile(rb'(?i)\b(?:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|private[_-]?key)'
                         rb'["\']?[ \t]*[:=][ \t]*["\']([^"\'\s$<>{}]{8,})["\']')
COURRIEL = re.compile(rb'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}')
COURRIEL_AUTORISE = re.compile(r'(@users\.noreply\.github\.com|^noreply@anthropic\.com|@example\.(?:com|org|net))$', re.I)
EXT_FICHIER = re.compile(r'\.(?:png|jpe?g|gif|svg|webp|ico|icns|woff2?|ttf|otf|css|js|ts|json|md)$', re.I)
CHEMIN_PERSO = re.compile(rb'/Users/(?!Shared\b)[A-Za-z0-9._-]+|/home/(?!runner\b|recette\b)[A-Za-z0-9._-]+|[A-Za-z]:\\\\Users\\\\[A-Za-z0-9._-]+')

# Chemins.
NOMS_BLOQUANTS = [
    ('fichier de clé', re.compile(r'(^|/)(id_(rsa|dsa|ecdsa|ed25519)(\.pub)?|[^/]+\.(key|p12|pfx|p8|jks|keystore|mobileprovision|provisionprofile|keychain(-db)?|srl))$', re.I)),
    ('fichier d\'environnement', re.compile(r'(^|/)\.env(\.(?!example$)[^/]+)?$', re.I)),
    ('identifiants', re.compile(r'(^|/)(credentials|secrets?)(\.[a-z]+)?$', re.I)),
    ('artefact de compilation ou de recette', re.compile(r'\.(deb|rpm|appimage|msi|exe|dmg|pkg|bundle|sig)$|\.app\.tar\.gz$', re.I)),
    ('archive', re.compile(r'\.(zip|tar|tgz|gz|xz|bz2|7z|rar)$', re.I)),
    ('journal', re.compile(r'\.log$', re.I)),
]
NOMS_A_EXAMINER = [
    ('document personnel ou bureautique', re.compile(r'\.(pdf|docx?|xlsx?|pptx?|pages|numbers|rtf|odt|ods)$', re.I)),
    ('métadonnées système', re.compile(r'(^|/)(\.DS_Store|Thumbs\.db|desktop\.ini)$')),
    ('base de données', re.compile(r'\.(sqlite3?|db)$', re.I)),
    ('résultat de recette', re.compile(r'(^|/)(fontshift-recette|rapports|resultats(-[a-z]+)?|journaux)/', re.I)),
]
GROS = 5 * 1024 * 1024


def git(*args, entree=None):
    r = subprocess.run(['git', *args], input=entree, capture_output=True)
    if r.returncode:
        sys.exit(f'git {args[0]} : échec ({r.stderr.decode(errors="replace").strip()[:300]})')
    return r.stdout


def masquer_courriel(adresse):
    local, _, domaine = adresse.partition('@')
    return f'{local[:1]}…@{domaine}'


class Constats:
    def __init__(self):
        self.liste = []
        self._vus = set()

    def ajouter(self, niveau, categorie, ou, ligne=None):
        cle = (niveau, categorie, ou, ligne)
        if cle not in self._vus:
            self._vus.add(cle)
            self.liste.append(cle)


def ligne_de(contenu, debut):
    return contenu.count(b'\n', 0, debut) + 1


def analyser_contenu(contenu):
    """Constats d'un contenu : (niveau, catégorie, ligne), sans aucune valeur."""
    res = []
    for niveau, categorie, motif in CONTENU:
        for m in motif.finditer(contenu):
            res.append((niveau, categorie, ligne_de(contenu, m.start())))
    if b'\0' in contenu[:8000]:
        return res  # fichier binaire (image, police) : matière de clé seulement, pas les règles de texte
    for m in SECRET_CI.finditer(contenu):
        res.append((BLOQUANT, f'secret de CI en clair ({m.group(1).decode()})', ligne_de(contenu, m.start())))
    for m in AFFECTATION.finditer(contenu):
        res.append((EXAMINER, 'mot de passe ou secret affecté', ligne_de(contenu, m.start())))
    for m in COURRIEL.finditer(contenu):
        adresse = m.group(0).decode(errors='replace')
        if not COURRIEL_AUTORISE.search(adresse) and not EXT_FICHIER.search(adresse):
            res.append((EXAMINER, f'adresse électronique {masquer_courriel(adresse)}', ligne_de(contenu, m.start())))
    for m in CHEMIN_PERSO.finditer(contenu):
        res.append((EXAMINER, 'chemin personnel', ligne_de(contenu, m.start())))
    return res


def examiner_contenu(constats, contenu, ou):
    for niveau, categorie, ligne in analyser_contenu(contenu):
        constats.ajouter(niveau, categorie, ou, ligne)


def examiner_chemin(constats, chemin, ou, taille=None):
    for categorie, motif in NOMS_BLOQUANTS:
        if motif.search(chemin):
            constats.ajouter(BLOQUANT, categorie, ou)
    for categorie, motif in NOMS_A_EXAMINER:
        if motif.search(chemin):
            constats.ajouter(EXAMINER, categorie, ou)
    if taille is not None and taille > GROS:
        constats.ajouter(EXAMINER, f'fichier de plus de {GROS // (1024 * 1024)} Mo', ou)


def lire_objets(shas):
    """Contenu des objets (git cat-file --batch), sans rien afficher."""
    if not shas:
        return {}
    sortie = git('cat-file', '--batch', entree=('\n'.join(shas) + '\n').encode())
    res, i = {}, 0
    while i < len(sortie):
        fin = sortie.index(b'\n', i)
        sha, typ, taille = sortie[i:fin].split()
        taille = int(taille)
        res[sha.decode()] = sortie[fin + 1:fin + 1 + taille]
        i = fin + 1 + taille + 1
    return res


def plage(constats, base, tete):
    base_sha = git('rev-parse', '--verify', base + '^{commit}').decode().strip()
    tete_sha = git('rev-parse', '--verify', tete + '^{commit}').decode().strip()
    if subprocess.run(['git', 'merge-base', '--is-ancestor', base_sha, tete_sha]).returncode:
        sys.exit(f'{base} n\'est pas un ancêtre de {tete} : push non rapide, contrôle refusé')
    commits = git('rev-list', '--reverse', f'{base_sha}..{tete_sha}').decode().split()
    print(f'plage {base_sha[:7]}..{tete_sha[:7]} : {len(commits)} commit(s)')

    # Commits : message, adresses.
    for c in commits:
        meta = git('show', '-s', '--format=%ae%x00%ce%x00%B', c)
        auteur, committer, message = meta.split(b'\x00', 2)
        for adresse in {auteur.decode(), committer.decode()}:
            if not COURRIEL_AUTORISE.search(adresse):
                constats.ajouter(EXAMINER, f'adresse de commit {masquer_courriel(adresse)}', f'commit {c[:7]}')
        examiner_contenu(constats, message, f'message du commit {c[:7]}')

    # Chaque chemin ajouté ou modifié par chaque commit de la plage, indépendamment de la déduplication des objets :
    # un même objet sous plusieurs noms, ou un objet déjà public réutilisé sous un nom sensible, est contrôlé sous
    # chacun de ses noms (fichiers supprimés ensuite compris).
    occurrences = []
    for c in commits:
        sortie = git('diff-tree', '-r', '--root', '--no-commit-id', '--no-renames', '-m', '--raw', '-z', c)
        champs = sortie.split(b'\x00')
        for i in range(0, len(champs) - 1, 2):
            info, chemin = champs[i].split(), champs[i + 1].decode(errors='replace')
            if len(info) >= 5 and info[4][:1] in (b'A', b'M', b'T', b'C'):
                occurrences.append((info[3].decode(), chemin, c))
    # Tous les nouveaux objets que le push enverrait.
    nouveaux = {}
    for l in git('rev-list', '--objects', f'{base_sha}..{tete_sha}').decode(errors='replace').splitlines():
        sha, _, chemin = l.partition(' ')
        nouveaux[sha] = chemin
    a_lire = sorted(set(nouveaux) | {sha for sha, _, _ in occurrences})
    blobs = {}
    for l in git('cat-file', '--batch-check', entree=('\n'.join(a_lire) + '\n').encode()).decode().splitlines():
        champs_l = l.split()
        if len(champs_l) == 3 and champs_l[1] == 'blob':
            blobs[champs_l[0]] = int(champs_l[2])
    contenus = lire_objets(list(blobs))
    analyses = {sha: analyser_contenu(contenu) for sha, contenu in contenus.items()}  # une analyse par contenu

    def controler(sha, chemin, ou):
        examiner_chemin(constats, chemin, ou, blobs.get(sha))
        for niveau, categorie, ligne in analyses.get(sha, []):
            constats.ajouter(niveau, categorie, ou, ligne)

    for sha, chemin, c in occurrences:
        controler(sha, chemin, f'{chemin} (objet {sha[:7]}, commit {c[:7]})')
    vus = {sha for sha, _, _ in occurrences}
    for sha in blobs:
        if sha in nouveaux and sha not in vus:  # nouvel objet sans ajout visible (sécurité)
            controler(sha, nouveaux[sha] or '?', f'{nouveaux[sha] or "?"} (objet {sha[:7]})')

    # Fichiers publiés dans l'historique mais absents de la version finale.
    finaux = set(git('ls-tree', '-r', '--name-only', '-z', tete_sha).decode(errors='replace').split('\x00'))
    supprimes = sorted({ch for _, ch, _ in occurrences} - finaux)
    print(f'{len(occurrences)} chemin(s) ajouté(s) ou modifié(s) et {len(blobs)} objet(s) de fichier inspecté(s)')
    if supprimes:
        print(f'{len(supprimes)} fichier(s) présent(s) dans l\'historique publié mais supprimé(s) ensuite (inspectés) :')
        for ch in supprimes:
            print('  -', ch)


def fichiers(constats, liste):
    for chemin in liste:
        if os.path.isdir(chemin):
            for racine, _, noms in os.walk(chemin):
                fichiers(constats, [os.path.join(racine, n) for n in noms])
            continue
        examiner_chemin(constats, chemin, chemin, os.path.getsize(chemin))
        with open(chemin, 'rb') as f:
            examiner_contenu(constats, f.read(), chemin)


def main():
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('base', nargs='?')
    a.add_argument('tete', nargs='?')
    a.add_argument('--chemins', nargs='+', default=[])
    a.add_argument('--strict', action='store_true')
    args = a.parse_args()
    if not (args.base and args.tete) and not args.chemins:
        a.error('donner <base> <tête> et/ou --chemins')
    constats = Constats()
    if args.base and args.tete:
        plage(constats, args.base, args.tete)
    if args.chemins:
        fichiers(constats, args.chemins)
    bloquants = [c for c in constats.liste if c[0] == BLOQUANT]
    a_examiner = [c for c in constats.liste if c[0] == EXAMINER]
    for niveau, categorie, ou, ligne in bloquants + a_examiner:
        print(f'{niveau.upper():11} {categorie} — {ou}' + (f', ligne {ligne}' if ligne else ''))
    print(f'constats : {len(bloquants)} bloquant(s), {len(a_examiner)} à examiner (aucune valeur affichée)')
    sys.exit(1 if bloquants or (args.strict and a_examiner) else 0)


if __name__ == '__main__':
    main()
