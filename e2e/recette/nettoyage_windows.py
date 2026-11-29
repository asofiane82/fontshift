"""Nettoyage de fin de job Windows (lot 6B.2), exécuté quoi qu'il arrive (étape « if: always() ») : en plus du bloc
final du scénario, retire l'autorité de recette des magasins de la machine (présence contrôlée aussi dans ceux de
l'utilisateur) et la stratégie de journalisation de Windows Installer. Code 1 si une autorité de recette subsiste.
Aucune vérification TLS n'est désactivée nulle part : seule l'autorité ajoutée est retirée.
Le retrait a lieu avant toute vérification de l'environnement : un encodage non conforme est signalé ensuite (code 1),
jamais au prix du retrait. Messages en ASCII : leur affichage ne peut échouer dans aucune page de code.

    python e2e/recette/nettoyage_windows.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import windows as w  # noqa: E402
from commun import encodage_conforme  # noqa: E402


def main():
    if os.name != 'nt':
        sys.exit('nettoyage Windows : a executer sous Windows')
    try:
        restantes = w.retirer_autorites()
    finally:
        w.politique_journal_msi(False)
    encodage = encodage_conforme(sys.flags.utf8_mode, getattr(sys.stdout, 'encoding', None), getattr(sys.stderr, 'encoding', None))
    if restantes:
        print('::error::autorite de recette encore presente : ' + ', '.join(restantes))
    if not encodage:
        print('::error::encodage non conforme (PYTHONUTF8=1 et PYTHONIOENCODING=utf-8 attendus) ; retrait effectue malgre tout')
    if restantes or not encodage:
        sys.exit(1)
    print("autorite de recette : absente des magasins de la machine et de l'utilisateur ; journalisation Windows Installer retiree")


if __name__ == '__main__':
    main()
