"""Serveur HTTPS local de la recette (https://localhost:8443, 127.0.0.1 seulement).

Certificat signé par l'autorité de recette (créée par preparer.py ; Linux : jamais installée dans le système,
l'application la reçoit par SSL_CERT_FILE ; Windows : importée dans le magasin du runner le temps du scénario, voir
windows.py). Sert le dossier publié par « updater-manifest.mjs generate --publish » :
/updates/latest.json et /updates/<version>/<installeur>. Journal des requêtes : GET /_log (JSON). Rien d'autre.
Débit limité (RECETTE_DEBIT, octets par seconde, 8 Mo/s par défaut) pour que la progression du téléchargement soit
observable ; 0 : sans limite.

    python3 serveur_https.py <racine du site> <certificat> <clé du certificat> [port]
"""
import http.server
import json
import os
import ssl
import sys
import time

RACINE, CERT, CLE = sys.argv[1:4]
PORT = int(sys.argv[4]) if len(sys.argv) > 4 else 8443
journal = []
DEBIT = int(os.environ.get('RECETTE_DEBIT', 8 * 1024 * 1024))


class Gestionnaire(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=RACINE, **k)

    def log_message(self, fmt, *a):
        print('requête', self.command, self.path, flush=True)

    def do_GET(self):
        if self.path == '/_log':
            corps = json.dumps(journal).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)
            return
        journal.append(self.path)
        return super().do_GET()

    def copyfile(self, source, outputfile):
        while bloc := source.read(64 * 1024):
            outputfile.write(bloc)
            if DEBIT:
                time.sleep(len(bloc) / DEBIT)


serveur = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Gestionnaire)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(CERT, CLE)
serveur.socket = ctx.wrap_socket(serveur.socket, server_side=True)
print('recette HTTPS sur', PORT, 'racine', RACINE, flush=True)
serveur.serve_forever()
