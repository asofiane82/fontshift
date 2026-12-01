"""Masquage de toute matière de clé dans un texte destiné aux journaux de CI ou à un artefact (lot 6B).

Masque, sans jamais les afficher :
- toute suite de 40 caractères base64 ou plus qui a l'allure d'une donnée aléatoire : majuscules, minuscules et
  chiffres mêlés, hors chemin lisible (une empreinte hexadécimale, d'une seule casse, reste lisible elle aussi). Le
  nombre de « / » n'entre pas en compte : une ligne de clé base64 peut en contenir beaucoup (recette nº 12) ;
- un en-tête de clé secrète minisign (« … encrypted secret key ») et la ligne qui le suit, quelle que soit sa forme.

    python3 masquer.py < entrée > sortie          # filtre
    python3 masquer.py --fichiers f1 f2 …         # sur place (fichiers texte), nombre de masquages affiché
"""
import re
import sys

JETON = re.compile(r'[A-Za-z0-9+/=_-]{40,}')
ENTETE = re.compile(r'[^\n]*encrypted secret key[^\n]*\n[^\n]*')
MASQUE = '‹masqué›'
# Élément de chemin lisible (entre « / », « _ », « - » ou « = ») : minuscules et chiffres (« x86 », « python3 »,
# « 8wekyb3d8bbwe »), sigle en majuscules suivi ou non de chiffres (« C », « HEAD », « SHA256 »), ou mots accolés,
# chiffres en fin seulement (« AppData », « WebView2 », « macOS », « Fontshift »).
MOT = re.compile(r'[a-z0-9]+|[A-Z]+[0-9]*|[A-Z]*[a-z]+(?:[A-Z][a-z]+)*(?:[A-Z]{2,})?[0-9]*')
SEPARATEURS = re.compile(r'[/_=-]+')


def _chemin(t):
    """Chemin lisible : au moins un « / », chaque élément de la forme d'un mot (MOT ; un « + », fréquent en base64,
    n'y figure jamais) et 4 caractères par élément en moyenne au moins. Une matière de clé, même chargée en « / »,
    laisse des éléments de forme aléatoire (« D8xQ », « wBjK ») ou trop courts."""
    if '/' not in t:
        return False
    elements = [e for e in SEPARATEURS.split(t) if e]
    return bool(elements) and all(MOT.fullmatch(e) for e in elements) and sum(map(len, elements)) >= 4 * len(elements)


def _aleatoire(t):
    return (any(c.isupper() for c in t) and any(c.islower() for c in t) and any(c.isdigit() for c in t)
            and not _chemin(t))


def masquer(texte):
    """Texte masqué et nombre de masquages."""
    n = 0

    def ligne(m):
        nonlocal n
        n += 1
        return '‹en-tête de clé masqué›\n' + MASQUE

    texte = ENTETE.sub(ligne, texte)

    def jeton(m):
        nonlocal n
        if _aleatoire(m.group(0)):
            n += 1
            return MASQUE
        return m.group(0)

    return JETON.sub(jeton, texte), n


def main():
    if len(sys.argv) > 2 and sys.argv[1] == '--fichiers':
        total = 0
        for chemin in sys.argv[2:]:
            try:
                with open(chemin, encoding='utf-8') as f:
                    texte = f.read()
            except (UnicodeDecodeError, IsADirectoryError):
                continue  # fichiers binaires (captures) : laissés au garde
            masque, n = masquer(texte)
            if n:
                with open(chemin, 'w', encoding='utf-8') as f:
                    f.write(masque)
                total += n
        print(f'masquage : {total} suite(s) masquée(s) dans {len(sys.argv) - 2} fichier(s)')
        return
    # Filtre : octets lus et rendus tels quels, y compris ceux qui ne sont pas de l'UTF-8 (journal d'un outil Windows
    # en page de code locale) : surrogateescape les conserve à l'identique, sans remplacement ni échec, quel que
    # soit l'encodage imposé aux flux (PYTHONIOENCODING). Les motifs masqués sont en ASCII.
    texte, _ = masquer(sys.stdin.buffer.read().decode('utf-8', 'surrogateescape'))
    sys.stdout.buffer.write(texte.encode('utf-8', 'surrogateescape'))
    sys.stdout.buffer.flush()


if __name__ == '__main__':
    main()
