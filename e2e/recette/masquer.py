"""Masquage de toute matière de clé dans un texte destiné aux journaux de CI ou à un artefact (lot 6B).

Masque, sans jamais les afficher :
- toute suite de 40 caractères base64 ou plus qui a l'allure d'une donnée aléatoire : majuscules, minuscules et
  chiffres mêlés, peu de « / » (une empreinte hexadécimale ou un chemin restent lisibles) ;
- un en-tête de clé secrète minisign (« … encrypted secret key ») et la ligne qui le suit, quelle que soit sa forme.

    python3 masquer.py < entrée > sortie          # filtre
    python3 masquer.py --fichiers f1 f2 …         # sur place (fichiers texte), nombre de masquages affiché
"""
import re
import sys

JETON = re.compile(r'[A-Za-z0-9+/=_-]{40,}')
ENTETE = re.compile(r'[^\n]*encrypted secret key[^\n]*\n[^\n]*')
MASQUE = '‹masqué›'


def _aleatoire(t):
    return (any(c.isupper() for c in t) and any(c.islower() for c in t) and any(c.isdigit() for c in t)
            and t.count('/') <= len(t) // 16)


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
