"""Nettoyage de fin de job Windows (lot 6B.2), exécuté quoi qu'il arrive (étape « if: always() ») : en plus du bloc
final du scénario, retire l'autorité de recette des magasins de la machine (présence contrôlée aussi dans ceux de
l'utilisateur) et la stratégie de journalisation de Windows Installer. Code 1 si une autorité de recette subsiste.
Aucune vérification TLS n'est désactivée nulle part : seule l'autorité ajoutée est retirée.

    python e2e/recette/nettoyage_windows.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import windows as w  # noqa: E402


def main():
    if os.name != 'nt':
        sys.exit('nettoyage Windows : à exécuter sous Windows')
    w.politique_journal_msi(False)
    restantes = w.retirer_autorites()
    if restantes:
        print('::error::autorité de recette encore présente : ' + ', '.join(restantes))
        sys.exit(1)
    print('autorité de recette : absente des magasins de la machine et de l\'utilisateur ; journalisation Windows Installer retirée')


if __name__ == '__main__':
    main()
