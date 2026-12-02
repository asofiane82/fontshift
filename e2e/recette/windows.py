"""Outils Windows du banc de recette (lot 6B.2) : registre, Windows Installer, processus, pilote Edge, autorité HTTPS,
extraction des installeurs.

Les fonctions pures (version MSI, unicité de l'installation, preuve de la relance) sont éprouvées par temoins.py sur
tout système ; les autres n'agissent que sous Windows (PowerShell, certutil, msiexec, 7-Zip).
Jamais Win32_Product, qui fait vérifier (voire réparer) tous les produits MSI : registre de désinstallation dans ses
quatre emplacements (machine et utilisateur, vues 64 et 32 bits) et interface d'automatisation de Windows Installer,
en lecture seule.
"""
import base64
import json
import math
import ntpath
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.request
import zipfile

from commun import ECHOUE, PARTIEL, REUSSI

NOM_PRODUIT = 'Fontshift'
SUJET_AUTORITE = 'Fontshift recette CA (test)'
CLE_WEBVIEW2 = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
DESINSTALLATION = r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall'
DESINSTALLATION_32 = r'SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall'
PILOTES = ('tauri-driver.exe', 'msedgedriver.exe')


# --- fonctions pures ---------------------------------------------------------------------------------------------

def version_msi(semver):
    """Version Windows Installer d'une version de l'application (règle de Tauri : pré-version numérique seule,
    65535 au plus, en quatrième champ) : 1.6.1-1 → 1.6.1.1."""
    m = re.fullmatch(r'(\d+)\.(\d+)\.(\d+)(?:-(\d+))?', semver)
    if not m:
        raise ValueError(f'version {semver!r} : pré-version numérique seule pour le MSI')
    majeure, mineure, correctif, pre = m.groups()
    if int(majeure) > 255 or int(mineure) > 255 or int(correctif) > 65535 or (pre is not None and int(pre) > 65535):
        raise ValueError(f'version {semver!r} hors des limites de Windows Installer')
    return f'{majeure}.{mineure}.{correctif}' + (f'.{pre}' if pre is not None else '')


def montee_msi(va, vb):
    """B est une vraie montée de version pour Windows Installer : il ne compare que les trois premiers champs."""
    a, b = (tuple(int(x) for x in version_msi(v).split('.')[:3]) for v in (va, vb))
    return b > a


def unicite(entrees, produits_msi, emplacements, fmt, vb, ruche_attendue):
    """Une seule installation de Fontshift, dans le contexte attendu, à la version B.
    entrees : registre de désinstallation (ruche HKLM ou HKCU, vue 64 ou 32, clé, DisplayName, DisplayVersion…) ;
    produits_msi : produits liés au code de mise à niveau (Windows Installer) ; emplacements : {dossier: exécutable
    présent}. Renvoie (vrai ou faux, détail)."""
    try:
        admises = {vb, version_msi(vb)}
    except ValueError:
        admises = {vb}
    vues = {(e.get('ruche'), e.get('vue'), e.get('cle')): e for e in entrees}
    fontshift = [e for e in vues.values() if str(e.get('DisplayName') or '').casefold() == NOM_PRODUIT.casefold()]
    defauts = []
    if len(fontshift) != 1:
        defauts.append(f'{len(fontshift)} entrée(s) de désinstallation « {NOM_PRODUIT} » : '
                       + ', '.join(f"{e['ruche']} {e['vue']} bits {e['cle']} {e.get('DisplayVersion')}" for e in fontshift))
    else:
        e = fontshift[0]
        if e['ruche'] != ruche_attendue:
            defauts.append(f"contexte {e['ruche']} au lieu de {ruche_attendue}")
        if str(e.get('DisplayVersion')) not in admises:
            defauts.append(f"version déclarée {e.get('DisplayVersion')} au lieu de {vb}")
    if fmt == 'msi':
        if len(produits_msi) != 1 or produits_msi[0].get('version') not in admises - {vb}:
            defauts.append(f'{len(produits_msi)} produit(s) MSI liés : ' + ', '.join(f"{p.get('code')} {p.get('version')}" for p in produits_msi))
    elif produits_msi:
        defauts.append(f'{len(produits_msi)} produit(s) MSI inattendu(s) pour une installation NSIS')
    presents = [d for d, ok in emplacements.items() if ok]
    if len(presents) != 1:
        defauts.append(f'exécutable présent dans {len(presents)} emplacement(s) par défaut : {presents}')
    return not defauts, ('; '.join(defauts) if defauts else
                         f"une entrée {fontshift[0]['ruche']} {fontshift[0]['vue']} bits, version {fontshift[0].get('DisplayVersion')}, "
                         f"{len(produits_msi)} produit MSI lié, exécutable dans {presents[0]}")


def racine_systeme():
    """Dossier de Windows (%SystemRoot%), C:\\Windows à défaut."""
    return os.environ.get('SystemRoot') or os.environ.get('SYSTEMROOT') or 'C:\\Windows'


def msiexec_systeme(p):
    """Le processus est le msiexec.exe du système : exécutable observé dans %SystemRoot%\\System32 ou
    %SystemRoot%\\SysWOW64 (casse indifférente ; chemin normalisé, un « .. » ne permet pas d'en sortir). Chemin
    absent, relatif ou ailleurs : refusé, même si le nom et la ligne de commande conviennent."""
    exe = str(p.get('exe') or '')
    if str(p.get('nom') or '').casefold() != 'msiexec.exe' or not exe or not ntpath.isabs(exe) or not ntpath.splitdrive(exe)[0]:
        return False
    attendus = {ntpath.normcase(ntpath.normpath(ntpath.join(racine_systeme(), d, 'msiexec.exe'))) for d in ('System32', 'SysWOW64')}
    return ntpath.normcase(ntpath.normpath(exe)) in attendus


def installeur_du_greffon(p, fmt, vb):
    """Processus de l'installeur lancé par le greffon des mises à jour pour B, avec ses arguments (code du greffon :
    NSIS « /P /UPDATE /R », MSI « %SYSTEMROOT%\\System32\\msiexec.exe /i … /passive /promptrestart
    AUTOLAUNCHAPP=True » ; pour le MSI, msiexec.exe du système seulement)."""
    cmd = p.get('cmd') or ''
    fichier = f'{NOM_PRODUIT}-{vb}-installer'.casefold()
    if fmt == 'nsis':
        return (str(p.get('nom', '')).casefold() == fichier + '.exe' and all(a in cmd.split() for a in ('/P', '/UPDATE', '/R')))
    return (msiexec_systeme(p) and fichier + '.msi' in cmd.casefold()
            and all(a in cmd for a in ('/i', '/passive', 'AUTOLAUNCHAPP=True')))


def _vivant(p, t):
    """Processus vivant à l'instant t, au sens large : créé avant t, fin (borne supérieure observée) après t."""
    return p['debut'] <= t and (p.get('fin') is None or p['fin'] >= t)


def _vivant_certain(p, t):
    """Processus certainement vivant à l'instant t : créé avant t, encore observé à t ou après (dernier relevé où il
    figurait ; à défaut, sa fin)."""
    return p['debut'] <= t and (p.get('fin') is None or p.get('dernier', p['fin']) >= t)


def _infrastructure_msi(p):
    """Processus de Windows Installer lui-même : msiexec.exe du système (msiexec_systeme) en service (/V) ou en
    serveur d'actions personnalisées (-Embedding). Un msiexec lancé pour une autre installation (« /i … ») ou hors
    des répertoires système n'en fait pas partie."""
    cmd = str(p.get('cmd') or '')
    return (msiexec_systeme(p)
            and bool(re.search(r'(?:^|\s)/V(?:\s|$)', cmd, re.IGNORECASE) or re.search(r'(?:^|\s)-Embedding(?:\s|$)', cmd, re.IGNORECASE)))


def preuve_relance(historique, t_clic, exe_installe, fmt, vb, pids_a, pids_banc=(), releve_frais=False, msi_evenements=(), msi_journaux=()):
    """Relance spontanée de B par l'installeur, distinguée de tout lancement par le banc.
    historique : processus observés (pid, ppid, nom, exe, cmd ; debut = création ; fin = borne supérieure de la fin,
    première observation où le processus manque ; None s'il vit encore). Exige : A arrêtée ; installeur du greffon
    lancé après le clic, aucun avant ; aucun pilote WebDriver (tauri-driver, msedgedriver) lancé après le clic, tous
    terminés au moment de la preuve, donc avant toute nouvelle session ; aucun processus observé lancé par le banc ou
    par un pilote après le clic ; nouveau processus lancé depuis l'exécutable installé, après l'installeur. En mode
    d'attachement (recette nº 12), les pilotes ne lancent jamais l'application : leur fin peut suivre de peu la
    relance, que l'installeur ne fait pas attendre (recette nº 13), et seule la filiation prouve l'origine de B.
    releve_frais : retour d'Observateur.attendre_releve() juste avant l'instantané ; sans fraîcheur confirmée, aucun
    succès (échec explicite), faute de prouver l'état des pilotes et des lancements au moment de la preuve.
    Parent accepté :
    - l'installeur lancé par le greffon lui-même (NSIS : l'exécutable /P /UPDATE /R ; MSI : le msiexec /i du paquet) ;
    - MSI seulement : Windows Installer (service ou serveur d'actions personnalisées), et seulement pendant
      l'installation en cours : tant que le msiexec lancé par le greffon est certainement actif, ou, à défaut, quand
      la transaction de ce client et son journal détaillé prouvent la relance (transaction_msi, recette nº 15 :
      transaction commencée après la création du client, octet faible du serveur partagé par aucun autre msiexec
      observé ; msi_evenements : événements MsiInstaller, msi_journaux : textes des journaux détaillés), le parent
      étant alors certainement actif à la création de B ;
    - NSIS seulement : le shell de session pendant que l'installeur est certainement actif
      (nsis_tauri_utils::RunAsUser crée le processus sous le shell pour ne pas hériter de ses droits).
    Tout autre parent (msiexec dans un scénario NSIS, msiexec d'une autre installation, installation terminée) :
    partiel, jamais réussi. Renvoie (statut, détail)."""
    exe = exe_installe.casefold()
    nom = lambda p: str(p.get('nom') or '').casefold()  # noqa: E731
    anciens = [p for p in historique if p['pid'] in pids_a]
    if not anciens or any(p.get('fin') is None for p in anciens):
        return ECHOUE, 'A toujours en cours (ou jamais observée)'
    installeurs = [p for p in historique if installeur_du_greffon(p, fmt, vb)]
    avant = [p for p in installeurs if p['debut'] < t_clic]
    apres = sorted((p for p in installeurs if p['debut'] >= t_clic), key=lambda p: p['debut'])
    if avant:
        return ECHOUE, f'installeur lancé avant le clic (pid {avant[0]["pid"]})'
    if not apres:
        return ECHOUE, 'aucun installeur du greffon lancé après le clic'
    relances = sorted((p for p in historique if str(p.get('exe') or '').casefold() == exe and p['debut'] > apres[0]['debut']
                       and p['pid'] not in pids_a), key=lambda p: p['debut'])
    if not relances:
        return ECHOUE, 'aucune relance de l\'exécutable installé après l\'installeur'
    r = relances[0]
    pilotes = [p for p in historique if nom(p) in PILOTES]
    tardifs = [p for p in pilotes if p['debut'] >= t_clic]
    if tardifs:
        return ECHOUE, f'pilote WebDriver lancé après le clic ({tardifs[0]["nom"]} pid {tardifs[0]["pid"]})'
    actifs = [p for p in pilotes if p.get('fin') is None]
    if actifs:
        return ECHOUE, f'pilote WebDriver encore actif au moment de la preuve ({actifs[0]["nom"]} pid {actifs[0]["pid"]})'
    lanceurs = set(pids_banc) | {p['pid'] for p in pilotes}
    lances = sorted((p for p in historique if p['debut'] >= t_clic and p['ppid'] in lanceurs), key=lambda p: p['debut'])
    if lances:
        return ECHOUE, f'processus lancé par le banc ou un pilote après le clic ({lances[0]["nom"]} pid {lances[0]["pid"]}, parent {lances[0]["ppid"]})'
    fin_pilotes = max((p['fin'] for p in pilotes if p.get('fin') is not None), default=None)
    parents = [p for p in historique if p['pid'] == r['ppid'] and _vivant(p, r['debut'])]
    parent = parents[0] if parents else None
    detail = (f"A arrêtée ; installeur {apres[0]['nom']} (pid {apres[0]['pid']}) lancé {apres[0]['debut'] - t_clic:.1f} s après le clic ; "
              + (f"pilotes terminés avant la preuve (fin observée au plus tard {fin_pilotes - r['debut']:+.1f} s par rapport à la relance) ; "
                 if fin_pilotes is not None else 'aucun pilote observé ; ')
              + f"B relancée {r['debut'] - apres[0]['debut']:.1f} s après l'installeur "
              f"(pid {r['pid']}, parent {r['ppid']} {parent['nom'] if parent else 'non observé'}) depuis {exe_installe}")
    en_cours = any(_vivant_certain(p, r['debut']) for p in apres)
    if not releve_frais:
        return ECHOUE, detail + " ; relevé de l'observateur non confirmé frais avant la preuve : preuve impossible"
    if parent and parent in apres:
        return REUSSI, detail + ' ; relancée par l\'installeur lancé par le greffon'
    if parent and fmt == 'msi' and _infrastructure_msi(parent) and en_cours:
        return REUSSI, detail + ' ; relancée par Windows Installer pendant l\'installation lancée par le greffon'
    transaction = ''
    if parent and fmt == 'msi' and _infrastructure_msi(parent) and _vivant_certain(parent, r['debut']):
        prouvee, transaction = transaction_msi(msi_evenements, msi_journaux, apres[0], r, parent, historique)
        if prouvee:
            return REUSSI, detail + f' ; relancée par Windows Installer pendant la transaction de l\'installation lancée par le greffon ({transaction})'
    if parent and fmt == 'nsis' and nom(parent) == 'explorer.exe' and en_cours:
        return REUSSI, detail + ' ; créée sous le shell de session pendant l\'installation (RunAsUser du NSIS)'
    motif = ('msiexec dans un scénario NSIS' if parent and fmt == 'nsis' and nom(parent) == 'msiexec.exe' else
             'msiexec.exe hors des répertoires système (chemin absent ou non conforme)' if parent and nom(parent) == 'msiexec.exe'
             and not msiexec_systeme(parent) else
             'Windows Installer hors de l\'installation en cours' if parent and fmt == 'msi' and _infrastructure_msi(parent) else
             'msiexec sans lien avec l\'installation en cours' if parent and nom(parent) == 'msiexec.exe' else
             'shell hors de l\'installation en cours' if parent and nom(parent) == 'explorer.exe' else 'parent hors des installeurs observés')
    return PARTIEL, detail + f' ; origine non prouvée ({motif}' + (f' ; transaction non prouvée : {transaction}' if transaction else '') + ')'


def paquet_msi(cmd):
    """Paquet d'une commande « msiexec /i <paquet> » (chemin entre guillemets, ou jusqu'à l'espace suivant)."""
    m = re.search(r'(?i)(?:^|\s)/i\s+(?:"([^"]+)"|(\S+))', str(cmd or ''))
    return (m.group(1) or m.group(2)) if m else None


def transaction_msi(evenements, journaux, client, b, parent, historique):
    """Preuve complémentaire de relance par Windows Installer (recette nº 15), quand l'observateur ne peut certifier
    que le client msiexec du greffon vivait encore à la création de B (dernier relevé où il figurait antérieur ; sa fin
    observée n'est qu'une borne supérieure). Deux sources indépendantes de l'observateur :
    - événements MsiInstaller, datés à la milliseconde : début (1040) puis première fin (1042) de la transaction de ce
      client (même PID que le msiexec /i du greffon) pour son paquet (celui de sa ligne de commande), encadrant la date
      de création de B (exacte) ; début postérieur ou égal à la création du client (exacte) : un début antérieur
      appartient à un autre processus (PID réutilisé) ; aucun début ni aucune fin d'une autre transaction entre les deux ;
    - journal détaillé de cette installation : propriétés serveur CLIENTPROCESSID (le client), OriginalDatabase (le
      paquet) et AUTOLAUNCHAPP = True ; action LaunchApplication exécutée (« Doing action ») par un processus serveur
      dont le PID finit par l'octet faible de celui du parent de B. Le journal ne donne que cet octet et n'identifie
      jamais le PID complet : le lien avec le parent n'est admis que si aucun autre msiexec observé (historique)
      pendant la transaction ne partage cet octet ; sinon, journal ambigu, preuve refusée.
    Ni un msiexec quelconque ni une simple proximité temporelle ne suffisent. Renvoie (prouvée, détail)."""
    paquet = paquet_msi(client.get('cmd'))
    if not paquet:
        return False, 'paquet du msiexec du greffon illisible'
    props = lambda e: [str(x) for x in e.get('proprietes') or []]  # noqa: E731
    transactions = [e for e in evenements if e.get('id') in (1040, 1042) and isinstance(e.get('t'), int)]
    propres = [e for e in transactions if len(props(e)) > 1 and props(e)[0].casefold() == paquet.casefold() and props(e)[1] == str(client['pid'])]
    t_b = round(b['debut'] * 1000)
    debuts = [e['t'] for e in propres if e['id'] == 1040 and e['t'] <= t_b]
    if not debuts:
        return False, f'aucun début de transaction (1040) du client {client["pid"]} pour son paquet avant la création de B'
    t0 = max(debuts)
    t_client = round(client['debut'] * 1000)
    if t0 < t_client:
        return False, (f'début de transaction (1040) du PID {client["pid"]} à {t0 / 1000:.3f}, antérieur à la création du client '
                       f'msiexec du greffon ({t_client / 1000:.3f}) : autre processus')
    fins = [e['t'] for e in propres if e['id'] == 1042 and e['t'] >= t0]
    if not fins or min(fins) < t_b:
        return False, f'transaction du client {client["pid"]} terminée avant la création de B, ou fin (1042) absente'
    t1 = min(fins)
    autres = [e for e in transactions if t0 <= e['t'] <= t1 and e not in propres]
    if autres:
        return False, f'autre transaction Windows Installer pendant celle du client ({autres[0]["id"]}, {props(autres[0])[1:2]})'
    octet = f'{parent["pid"] & 0xFF:02X}'
    homonymes = sorted(p['pid'] for p in historique if str(p.get('nom') or '').casefold() == 'msiexec.exe' and p['pid'] != parent['pid']
                       and p['pid'] & 0xFF == parent['pid'] & 0xFF and round(p['debut'] * 1000) <= t1
                       and (p.get('fin') is None or round(p['fin'] * 1000) >= t0))
    if homonymes:
        return False, (f'journal ambigu : octet faible {octet} du parent de B (pid {parent["pid"]}) partagé par d\'autres msiexec observés '
                       f'pendant la transaction (pid {", ".join(map(str, homonymes))})')
    action = re.compile(rf'MSI \(s\) \({octet}:[0-9A-F]{{2}}\) \[([0-9:]+)\]: Doing action: LaunchApplication')
    for texte in journaux:
        lignes = {l.strip() for l in texte.splitlines()}
        heure = min((m.group(1) for l in lignes for m in [action.fullmatch(l)] if m), default=None)
        if (f'Property(S): CLIENTPROCESSID = {client["pid"]}' in lignes and 'Property(S): AUTOLAUNCHAPP = True' in lignes
                and f'Property(S): OriginalDatabase = {paquet}'.casefold() in {l.casefold() for l in lignes} and heure):
            return True, (f'transaction du client {client["pid"]} de {t0 / 1000:.3f} à {t1 / 1000:.3f}, création de B à {t_b / 1000:.3f} ; '
                          f'journal : LaunchApplication exécutée à {heure} (heure du journal) par un serveur d\'octet faible {octet}, '
                          f'celui du parent de B (pid {parent["pid"]}), seul msiexec observé pendant la transaction avec cet octet')
    return False, (f'aucun journal détaillé du client {client["pid"]} (paquet, AUTOLAUNCHAPP = True) où un serveur d\'octet faible {octet}, '
                   'celui du parent de B, exécute LaunchApplication')


# --- PowerShell ----------------------------------------------------------------------------------------------------

# Sortie de PowerShell en UTF-8 sans BOM (Windows PowerShell 5.1 : [Text.Encoding]::UTF8 porte un BOM, qui peut
# précéder la sortie redirigée et rendre le JSON illisible). Script transmis encodé en UTF-16LE.
SORTIE_UTF8 = '[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)'


def decoder(octets, origine):
    """Sortie UTF-8 d'un outil, BOM éventuel retiré. Octets invalides : erreur explicite (jamais de remplacement)."""
    try:
        return octets.decode('utf-8-sig')
    except UnicodeDecodeError as e:
        raise RuntimeError(f'{origine} : sortie non UTF-8 (octet {octets[e.start:e.start + 1]!r} en position {e.start})') from None


def powershell(script, env=None, delai=120):
    """Script PowerShell (sortie UTF-8) ; paramètres passés par l'environnement (aucune interpolation de texte)."""
    entete = f"$ErrorActionPreference = 'Stop'; {SORTIE_UTF8}; "
    code = base64.b64encode((entete + script).encode('utf-16-le')).decode()
    r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-EncodedCommand', code],
                       capture_output=True, env=dict(os.environ, **(env or {})), timeout=delai)
    if r.returncode:  # message d'erreur : octets non UTF-8 rendus visibles (\xNN), jamais remplacés
        raise RuntimeError(f'PowerShell ({r.returncode}) : {r.stderr.decode("utf-8", errors="backslashreplace")[-600:]}')
    return decoder(r.stdout, 'PowerShell')


def powershell_json(script, env=None, delai=120):
    texte = powershell(script, env, delai).strip()
    return json.loads(texte) if texte else None


def liste(valeur):
    return [] if valeur is None else valeur if isinstance(valeur, list) else [valeur]


def entrees_desinstallation():
    """Registre de désinstallation : HKLM et HKCU, emplacements 64 et 32 bits (vue 64 bits, sans redirection)."""
    script = f"""
$res = @()
foreach ($r in @(@{{n='HKLM'; h=[Microsoft.Win32.RegistryHive]::LocalMachine}}, @{{n='HKCU'; h=[Microsoft.Win32.RegistryHive]::CurrentUser}})) {{
  $base = [Microsoft.Win32.RegistryKey]::OpenBaseKey($r.h, [Microsoft.Win32.RegistryView]::Registry64)
  foreach ($c in @(@{{p='{DESINSTALLATION}'; v='64'}}, @{{p='{DESINSTALLATION_32}'; v='32'}})) {{
    $k = $base.OpenSubKey($c.p)
    if ($k) {{ foreach ($s in $k.GetSubKeyNames()) {{
      $e = $k.OpenSubKey($s)
      if (-not $e) {{ continue }}
      $res += [pscustomobject]@{{ ruche=$r.n; vue=$c.v; cle=$s; DisplayName=$e.GetValue('DisplayName'); DisplayVersion=$e.GetValue('DisplayVersion');
        InstallLocation=$e.GetValue('InstallLocation'); DisplayIcon=$e.GetValue('DisplayIcon'); UninstallString=$e.GetValue('UninstallString');
        WindowsInstaller=$e.GetValue('WindowsInstaller') }}
    }} }}
  }}
}}
ConvertTo-Json -InputObject @($res) -Compress -Depth 3
"""
    return liste(powershell_json(script))


def propriete_msi(chemin, nom):
    """Propriété d'un paquet MSI (base ouverte en lecture seule)."""
    script = """
$i = New-Object -ComObject WindowsInstaller.Installer
$db = $i.GetType().InvokeMember('OpenDatabase', 'InvokeMethod', $null, $i, @($env:RECETTE_MSI, 0))
$v = $db.GetType().InvokeMember('OpenView', 'InvokeMethod', $null, $db, @("SELECT ``Value`` FROM ``Property`` WHERE ``Property``='" + $env:RECETTE_PROP + "'"))
$v.GetType().InvokeMember('Execute', 'InvokeMethod', $null, $v, $null) | Out-Null
$rec = $v.GetType().InvokeMember('Fetch', 'InvokeMethod', $null, $v, $null)
$val = if ($rec) { $rec.GetType().InvokeMember('StringData', 'GetProperty', $null, $rec, @(1)) } else { '' }
$v.GetType().InvokeMember('Close', 'InvokeMethod', $null, $v, $null) | Out-Null
[void][Runtime.InteropServices.Marshal]::ReleaseComObject($v); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($db)
Write-Output $val
"""
    if not re.fullmatch(r'[A-Za-z]+', nom):
        raise ValueError(nom)
    return powershell(script, {'RECETTE_MSI': chemin, 'RECETTE_PROP': nom}).strip()


def produits_msi(code_mise_a_niveau):
    """Produits installés liés à un code de mise à niveau (Installer.RelatedProducts, lecture seule) : [] si la
    collection est vide, un élément par produit sinon ; une erreur COM reste une erreur (RuntimeError). La StringList
    est affectée directement (renvoyée par un bloc de script, PowerShell la déroulerait : rien si elle est vide, une
    chaîne si elle n'a qu'un élément ; recette nº 9), son existence vérifiée, puis parcourue par énumération (For
    Each), comme Microsoft le recommande : ni Count, à ne lire que sur une liste existante et non vide, ni Item."""
    script = """
$i = New-Object -ComObject WindowsInstaller.Installer
$get = { param($nom, $args2) $i.GetType().InvokeMember($nom, 'GetProperty', $null, $i, $args2) }
$res = @()
$l = $i.GetType().InvokeMember('RelatedProducts', 'GetProperty', $null, $i, @($env:RECETTE_CODE))
if ($null -eq $l) { throw 'RelatedProducts : aucune collection renvoyée par Windows Installer' }
foreach ($c in $l) {
  $res += [pscustomobject]@{ code=$c; version=(& $get 'ProductInfo' @($c, 'VersionString')); nom=(& $get 'ProductInfo' @($c, 'ProductName'));
    affectation=(& $get 'ProductInfo' @($c, 'AssignmentType')); emplacement=(& $get 'ProductInfo' @($c, 'InstallLocation')) }
}
ConvertTo-Json -InputObject @($res) -Compress
"""
    return liste(powershell_json(script, {'RECETTE_CODE': code_mise_a_niveau}))


def etat_produit_msi(code):
    """État d'un produit MSI par son code (5 : installé ; -1 : inconnu)."""
    script = "$i = New-Object -ComObject WindowsInstaller.Installer; $i.GetType().InvokeMember('ProductState', 'GetProperty', $null, $i, @($env:RECETTE_CODE))"
    return int(powershell(script, {'RECETTE_CODE': code}).strip() or -99)


def version_fichier(exe):
    return powershell_json("$v = (Get-Item -LiteralPath $env:RECETTE_F).VersionInfo; "
                           "ConvertTo-Json -InputObject @{ fichier=$v.FileVersion; produit=$v.ProductVersion } -Compress", {'RECETTE_F': exe})


def proprietaire(pid):
    return powershell("$p = Get-CimInstance Win32_Process -Filter ('ProcessId=' + [int]$env:RECETTE_PID); "
                      "$o = Invoke-CimMethod -InputObject $p -MethodName GetOwner; Write-Output ($o.Domain + '\\' + $o.User)",
                      {'RECETTE_PID': str(int(pid))}).strip()


def journal_msi(depuis):
    """Événements Windows Installer (journal Application) depuis un instant (secondes epoch) : identifiant et message."""
    script = """
$t = [DateTimeOffset]::FromUnixTimeMilliseconds([long]$env:RECETTE_T).LocalDateTime
$e = Get-WinEvent -FilterHashtable @{ LogName='Application'; ProviderName='MsiInstaller'; StartTime=$t } -ErrorAction SilentlyContinue
$res = @()
foreach ($x in $e) { $res += [pscustomobject]@{ id=$x.Id; t=([DateTimeOffset]$x.TimeCreated).ToUnixTimeMilliseconds();
  proprietes=@($x.Properties | ForEach-Object { [string]$_.Value }); message=$x.Message } }
ConvertTo-Json -InputObject @($res) -Compress -Depth 3
"""
    return liste(powershell_json(script, {'RECETTE_T': str(int(depuis * 1000))}))


def evenement_produit(evenements, ident, version):
    """Événement MsiInstaller (1033 : installé, 1034 : retiré) de Fontshift à une version, statut 0."""
    for e in evenements:
        pr = [str(x) for x in e.get('proprietes') or []]
        if e.get('id') == ident and len(pr) > 3 and pr[0] == NOM_PRODUIT and pr[1] == version and pr[3] == '0':
            return e
    return None


def texte_utf8(chemin):
    """Journal de Windows Installer réécrit en UTF-8 s'il est en UTF-16 (masquage et garde lisent de l'UTF-8 ; un
    journal UTF-16 échapperait à leur recherche de motifs)."""
    data = open(chemin, 'rb').read()
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        with open(chemin, 'w', encoding='utf-8', newline='') as f:
            f.write(data.decode('utf-16'))


def sources_journaux_msi(depuis):
    """Journaux détaillés de Windows Installer (stratégie Logging) écrits depuis un instant, dans les dossiers
    temporaires de l'utilisateur et de Windows."""
    sources = []
    dossiers = {os.environ.get(v) for v in ('TEMP', 'TMP')} | {os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Temp'),
                                                                 os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Temp')}
    for d in sorted(x for x in dossiers if x and os.path.isdir(x)):
        try:
            noms = os.listdir(d)
        except OSError:
            continue
        for n in noms:
            f = os.path.join(d, n)
            try:
                if n.upper().startswith('MSI') and n.upper().endswith('.LOG') and os.path.getmtime(f) >= depuis:
                    sources.append(f)
            except OSError:
                continue
    return sources


def journaux_msi(depuis, dest):
    """Journaux détaillés de Windows Installer écrits depuis un instant (sources_journaux_msi) : copiés dans dest."""
    os.makedirs(dest, exist_ok=True)
    copies = []
    for f in sources_journaux_msi(depuis):
        try:
            copie = os.path.join(dest, f'{len(copies):02d}-{os.path.basename(f)}')
            shutil.copy(f, copie)
            texte_utf8(copie)
            copies.append(f)
        except OSError:
            continue
    return copies


def textes_journaux_msi(depuis):
    """Textes des journaux détaillés de Windows Installer écrits depuis un instant, lus sur place sans copie :
    UTF-16 avec BOM, sinon UTF-8 strict. Un journal illisible est ignoré (jamais de remplacement de caractère) : il
    ne peut alors servir de preuve."""
    textes = []
    for f in sources_journaux_msi(depuis):
        try:
            data = open(f, 'rb').read()
            textes.append(data.decode('utf-16') if data.startswith((b'\xff\xfe', b'\xfe\xff')) else data.decode('utf-8'))
        except (OSError, UnicodeDecodeError):
            continue
    return textes


def politique_journal_msi(activer):
    """Journal détaillé de Windows Installer par stratégie (machine de recette seulement), sans changer l'application."""
    cle = r'HKLM\SOFTWARE\Policies\Microsoft\Windows\Installer'
    if activer:
        subprocess.run(['reg', 'add', cle, '/v', 'Logging', '/t', 'REG_SZ', '/d', 'voicewarmupx', '/f'], check=True, capture_output=True)
    else:
        subprocess.run(['reg', 'delete', cle, '/v', 'Logging', '/f'], capture_output=True)


def contexte_privileges():
    """Contexte d'exécution. élevé : groupe Administrateurs actif dans le jeton effectif (WindowsPrincipal) ET niveau
    d'intégrité élevé ou système, lu par le whoami du système (chemin absolu, code de sortie contrôlé) : sous Git Bash,
    PATH place le whoami de Git (usr\\bin) avant System32 (recette nº 9)."""
    return powershell_json("""
$p = 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\System'
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$whoami = Join-Path $env:SystemRoot 'System32\\whoami.exe'
$groupes = & $whoami /groups /fo csv /nh
if ($LASTEXITCODE -ne 0) { throw ('whoami.exe /groups : code ' + $LASTEXITCODE) }
$integrite = @($groupes | ConvertFrom-Csv -Header nom, type, sid, attributs | Where-Object { $_.sid -like 'S-1-16-*' } | ForEach-Object { $_.sid })
$eleve = $admin -and $integrite.Count -eq 1 -and @('S-1-16-12288', 'S-1-16-16384') -contains $integrite[0]
Add-Type -Namespace Recette -Name Shell -MemberDefinition '[DllImport("user32.dll")] public static extern IntPtr GetShellWindow();'
ConvertTo-Json -InputObject @{ EnableLUA=(Get-ItemProperty $p).EnableLUA; ConsentPromptBehaviorAdmin=(Get-ItemProperty $p).ConsentPromptBehaviorAdmin;
  FilterAdministratorToken=(Get-ItemProperty $p).FilterAdministratorToken; administrateur=[bool]$admin; integrite=($integrite -join ',');
  eleve=[bool]$eleve; compte=[Security.Principal.WindowsIdentity]::GetCurrent().Name; session=(Get-Process -Id $PID).SessionId;
  explorer=@(Get-Process explorer -ErrorAction SilentlyContinue).Count; shell=([Recette.Shell]::GetShellWindow() -ne [IntPtr]::Zero) } -Compress
""")


# --- processus -----------------------------------------------------------------------------------------------------

def _entier(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def releve_valide(d):
    """Relevé de l'observateur entièrement validé avant tout usage : (ok, instant en secondes, processus), ou
    ValueError. Un relevé dont un seul élément est invalide est refusé en entier. Liste des processus : une liste
    réellement vide est un relevé valide (plus aucun processus d'intérêt) ; un champ absent, nul ou d'un autre type ne
    l'est pas (un objet seul, forme d'un tableau à un élément chez PowerShell, est admis comme tel)."""
    if not isinstance(d, dict) or not isinstance(d.get('ok'), bool):
        raise ValueError('relevé : champ ok absent ou invalide')
    t = d.get('t')
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not math.isfinite(t) or t <= 0:
        raise ValueError('relevé : instant absent ou invalide')
    if not d['ok']:
        return False, t / 1000, None
    if 'p' not in d:
        raise ValueError('relevé : liste des processus absente')
    brut = [d['p']] if isinstance(d['p'], dict) else d['p']
    if not isinstance(brut, list):
        raise ValueError('relevé : liste des processus invalide')
    processus, cles = [], set()
    for x in brut:
        if (not isinstance(x, dict) or not _entier(x.get('pid')) or not _entier(x.get('ppid')) or not _entier(x.get('debut'))
                or x['debut'] == 0 or not isinstance(x.get('nom'), str) or not x['nom']
                or not all(x.get(k) is None or isinstance(x.get(k), str) for k in ('exe', 'cmd'))):
            raise ValueError('relevé : processus invalide')
        if (x['pid'], x['debut']) in cles:
            raise ValueError('relevé : processus en double')
        cles.add((x['pid'], x['debut']))
        processus.append({k: x.get(k) for k in ('pid', 'ppid', 'nom', 'exe', 'cmd', 'debut')})
    return True, t / 1000, processus


class Observateur:
    """Processus d'intérêt observés en continu par une session PowerShell (création, parent, ligne de commande,
    exécutable) : historique pour preuve_relance. « fin » : premier relevé où le processus manque (borne supérieure de
    sa fin) ; un relevé en erreur est ignoré (il ne termine aucun processus)."""

    def __init__(self, noms, pas_ms=150):
        for n in noms:
            if not re.fullmatch(r'[\w.-]+', n):
                raise ValueError(n)
        filtre = ' OR '.join(f"Name='{n}'" for n in noms) + " OR Name LIKE '%-installer.exe'"
        script = (
            f"{SORTIE_UTF8}\n"
            "while ($true) {\n"
            "  try {\n"
            f"    $p = @(Get-CimInstance Win32_Process -Filter \"{filtre}\" -ErrorAction Stop | ForEach-Object {{ [pscustomobject]@{{\n"
            "      pid=$_.ProcessId; ppid=$_.ParentProcessId; nom=$_.Name; exe=$_.ExecutablePath; cmd=$_.CommandLine;\n"
            "      debut=([DateTimeOffset]$_.CreationDate).ToUnixTimeMilliseconds() } })\n"
            "    $o = @{ ok=$true; t=[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds(); p=$p }\n"
            "  } catch { $o = @{ ok=$false; t=[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() } }\n"
            "  [Console]::Out.WriteLine((ConvertTo-Json -InputObject $o -Compress -Depth 3))\n"
            "  [Console]::Out.Flush()\n"
            f"  Start-Sleep -Milliseconds {int(pas_ms)}\n"
            "}\n")
        code = base64.b64encode(script.encode('utf-16-le')).decode()
        self.proc = subprocess.Popen(['powershell', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-EncodedCommand', code],
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.hist = {}
        self.releves = self.erreurs = self.illisibles = 0
        self.verrou = threading.Lock()
        self.fil = threading.Thread(target=self._lire, daemon=True)
        self.fil.start()

    def _lire(self):
        for ligne in self.proc.stdout:
            # Relevé non UTF-8 (UnicodeDecodeError est une ValueError), JSON ou structure invalide : validé en entier
            # avant tout usage ; invalide, il est compté illisible et l'historique reste strictement intact ; le fil
            # de lecture continue.
            try:
                ok, t, processus = releve_valide(json.loads(ligne.decode('utf-8-sig')))
            except (ValueError, TypeError):
                with self.verrou:
                    self.illisibles += 1
                continue
            with self.verrou:
                if not ok:
                    self.erreurs += 1
                    continue
                self.integrer(t, processus)

    def integrer(self, t, processus):
        """Un relevé complet à l'instant t, déjà validé par releve_valide."""
        vus = set()
        for p in processus:
            cle = (p['pid'], p['debut'])
            vus.add(cle)
            h = self.hist.setdefault(cle, {**p, 'debut': p['debut'] / 1000, 'vu': t, 'fin': None})
            h['dernier'] = t
        for cle, h in self.hist.items():
            if cle not in vus and h['fin'] is None:
                h['fin'] = t
        self.releves += 1

    def instantane(self):
        with self.verrou:
            return [dict(h) for h in self.hist.values()]

    def vivants(self, filtre):
        return [h for h in self.instantane() if h['fin'] is None and filtre(h)]

    def attendre_releve(self, delai=10):
        """Attend un relevé postérieur à l'appel (l'état observé est alors à jour)."""
        n = self.releves
        fin = time.time() + delai
        while time.time() < fin and self.releves <= n + 1:
            time.sleep(0.05)
        return self.releves > n + 1

    def arreter(self):
        self.proc.kill()


def tuer(pid, arbre=True):
    subprocess.run(['taskkill', '/F'] + (['/T'] if arbre else []) + ['/PID', str(int(pid))], capture_output=True)


# --- pilote Edge et WebView2 ---------------------------------------------------------------------------------------

def _tuple(v):
    return tuple(int(x) for x in re.findall(r'\d+', v or '')[:4])


def version_webview2():
    """Version du moteur WebView2 installé (machine 64 et 32 bits, utilisateur) : la plus récente sert à l'application."""
    script = f"""
$res = @()
foreach ($k in @('HKLM:\\SOFTWARE\\WOW6432Node\\Microsoft\\EdgeUpdate\\Clients\\{CLE_WEBVIEW2}', 'HKLM:\\SOFTWARE\\Microsoft\\EdgeUpdate\\Clients\\{CLE_WEBVIEW2}',
                 'HKCU:\\Software\\Microsoft\\EdgeUpdate\\Clients\\{CLE_WEBVIEW2}')) {{
  $v = (Get-ItemProperty -LiteralPath $k -ErrorAction SilentlyContinue).pv
  if ($v) {{ $res += [pscustomobject]@{{ cle=$k; version=$v }} }}
}}
ConvertTo-Json -InputObject @($res) -Compress
"""
    versions = [v for v in liste(powershell_json(script)) if _tuple(v['version']) > (0, 0, 0, 0)]
    return (max(versions, key=lambda v: _tuple(v['version']))['version'] if versions else None), versions


def _version_pilote(exe):
    r = subprocess.run([exe, '--version'], capture_output=True, encoding='utf-8', timeout=30)
    m = re.search(r'(\d+\.\d+\.\d+\.\d+)', r.stdout)
    return m.group(1) if m else None


def statut_session(pret, version_pilote, version_session):
    """Compatibilité vérifiée sur la session elle-même : version du moteur WebView2 réellement chargé par
    l'application (capacité « browserVersion ») égale à celle du pilote. Renvoie (statut, détail)."""
    if not pret:
        return ECHOUE, f'session WebDriver non établie (pilote {version_pilote})'
    if not version_session:
        return PARTIEL, f'session établie, version du moteur non communiquée (pilote {version_pilote})'
    if version_session != version_pilote:
        return ECHOUE, f'moteur de la session {version_session} ≠ pilote {version_pilote}'
    return REUSSI, f'moteur de la session {version_session} = pilote {version_pilote}'


def signature_authenticode(exe):
    return powershell_json("$s = Get-AuthenticodeSignature -LiteralPath $env:RECETTE_F; "
                           "ConvertTo-Json -InputObject @{ statut=$s.Status.ToString(); sujet=[string]$s.SignerCertificate.Subject } -Compress",
                           {'RECETTE_F': exe})


def pilote_edge(version, dossier):
    """msedgedriver de la version exacte du moteur WebView2 : celui de l'image s'il correspond, sinon téléchargé depuis
    le domaine officiel de Microsoft et accepté seulement avec une signature Authenticode valide de Microsoft."""
    candidats = []
    if os.environ.get('EdgeWebDriver'):
        candidats.append(os.path.join(os.environ['EdgeWebDriver'], 'msedgedriver.exe'))
    if shutil.which('msedgedriver'):
        candidats.append(shutil.which('msedgedriver'))
    for exe in candidats:
        if os.path.isfile(exe) and _version_pilote(exe) == version:
            return {'chemin': exe, 'source': 'image du runner', 'version': version}
    os.makedirs(dossier, exist_ok=True)
    archive = os.path.join(dossier, f'edgedriver_win64-{version}.zip')
    url = f'https://msedgedriver.microsoft.com/{version}/edgedriver_win64.zip'
    with urllib.request.urlopen(url, timeout=60) as r, open(archive, 'wb') as f:
        shutil.copyfileobj(r, f)
    cible = os.path.join(dossier, f'edgedriver-{version}')
    os.makedirs(cible, exist_ok=True)
    exe = os.path.join(cible, 'msedgedriver.exe')
    with zipfile.ZipFile(archive) as z:  # seul membre utilisé, écrit sous un nom fixe (aucun chemin de l'archive suivi)
        membres = [m for m in z.namelist() if m.replace('\\', '/').rsplit('/', 1)[-1].casefold() == 'msedgedriver.exe']
        if len(membres) != 1:
            raise RuntimeError(f'archive du pilote inattendue : {membres}')
        with z.open(membres[0]) as src, open(exe, 'wb') as dst:
            shutil.copyfileobj(src, dst)
    sig = signature_authenticode(exe)
    if sig.get('statut') != 'Valid' or 'O=Microsoft Corporation' not in sig.get('sujet', ''):
        raise RuntimeError(f'msedgedriver téléchargé refusé : signature {sig}')
    obtenue = _version_pilote(exe)
    if obtenue != version:
        raise RuntimeError(f'msedgedriver téléchargé : version {obtenue} au lieu de {version}')
    return {'chemin': exe, 'source': url, 'version': version, 'signature': sig}


# --- autorité HTTPS de recette ---------------------------------------------------------------------------------

MAGASINS = (r'Cert:\LocalMachine\Root', r'Cert:\CurrentUser\Root', r'Cert:\LocalMachine\CA', r'Cert:\CurrentUser\CA')
# Retrait dans les seuls magasins de la machine, où l'import a lieu : supprimer une racine du magasin de l'utilisateur
# ouvre une demande de confirmation (bloquante sans session interactive). Présence contrôlée dans les quatre.
MAGASINS_MACHINE = (r'Cert:\LocalMachine\Root', r'Cert:\LocalMachine\CA')


def importer_autorite(ca_pem):
    """Autorité de recette dans le magasin racine de la machine (compte administrateur : aucun dialogue)."""
    subprocess.run(['certutil', '-addstore', '-f', 'Root', ca_pem], check=True, capture_output=True)


def autorites_presentes():
    """Certificats de recette (sujet préfixé) encore présents dans les magasins : empreintes seulement."""
    script = "$res = @(); foreach ($m in @(" + ', '.join(f"'{m}'" for m in MAGASINS) + ")) { " \
             "$res += @(Get-ChildItem -LiteralPath $m | Where-Object { $_.Subject -like ('CN=' + $env:RECETTE_SUJET + '*') } | " \
             "ForEach-Object { $m + ' ' + $_.Thumbprint }) }; ConvertTo-Json -InputObject @($res) -Compress"
    return liste(powershell_json(script, {'RECETTE_SUJET': SUJET_AUTORITE}))


def retirer_autorites():
    """Retire toute autorité de recette de tous les magasins, puis renvoie celles qui resteraient (aucune attendue)."""
    script = "foreach ($m in @(" + ', '.join(f"'{m}'" for m in MAGASINS_MACHINE) + ")) { " \
             "Get-ChildItem -LiteralPath $m | Where-Object { $_.Subject -like ('CN=' + $env:RECETTE_SUJET + '*') } | Remove-Item -Force }"
    powershell(script, {'RECETTE_SUJET': SUJET_AUTORITE})
    return autorites_presentes()


def diagnostic_tls(port, hote='localhost'):
    """Poignée de main TLS par la pile Windows (moteur de chaînes du système, magasins de certificats, aucune
    révocation en ligne), sans rien contourner : le rappel de validation relève les erreurs et l'état de la chaîne,
    puis rend la décision normale (accepté seulement sans aucune erreur). Résultat : « accepte », « refuse » (poignée
    de main refusée) ou « connexion » (aucune poignée de main) ; erreurs de validation, état de la chaîne, exception."""
    script = """
$etat = @{ resultat = 'connexion'; erreurs = $null; chaine = @(); exception = $null }
try {
  $tcp = [Net.Sockets.TcpClient]::new('127.0.0.1', [int]$env:RECETTE_PORT)
  $rappel = [Net.Security.RemoteCertificateValidationCallback]{
    param($expediteur, $certificat, $chaine, $erreurs)
    $etat.erreurs = [string]$erreurs
    $etat.chaine = @($chaine.ChainStatus | ForEach-Object { [string]$_.Status })
    return ($erreurs -eq [Net.Security.SslPolicyErrors]::None)
  }
  $ssl = [Net.Security.SslStream]::new($tcp.GetStream(), $false, $rappel)
  $ssl.ReadTimeout = 15000; $ssl.WriteTimeout = 15000
  try { $ssl.AuthenticateAsClient($env:RECETTE_HOTE); $etat.resultat = 'accepte' }
  catch { $etat.resultat = 'refuse'; $b = $_.Exception.GetBaseException(); $etat.exception = $b.GetType().Name + ' : ' + $b.Message }
  finally { $ssl.Dispose(); $tcp.Dispose() }
} catch { $b = $_.Exception.GetBaseException(); $etat.exception = $b.GetType().Name + ' : ' + $b.Message }
ConvertTo-Json -InputObject $etat -Compress
"""
    return powershell_json(script, {'RECETTE_PORT': str(int(port)), 'RECETTE_HOTE': hote})


# État de chaîne propre à une autorité absente des magasins : racine non approuvée, ou émetteur introuvable.
CHAINE_AUTORITE_ABSENTE = {'UntrustedRoot', 'PartialChain'}


def classer_tls(diag, autorite):
    """Statut d'une poignée de main de diagnostic_tls. Avec l'autorité : acceptée, aucune erreur de validation. Sans
    elle : refus attribuable à la seule validation du certificat, à cause de l'autorité absente (erreur de chaîne
    uniquement, état de chaîne limité à racine non approuvée ou émetteur introuvable). Une erreur réseau, un délai, un
    nom incorrect, une date invalide ou une acceptation ne prouvent rien : échoué. Renvoie (statut, détail)."""
    erreurs = {x.strip() for x in str(diag.get('erreurs') or '').split(',') if x.strip()}
    chaine = {str(x) for x in diag.get('chaine') or []}
    detail = (f"{diag.get('resultat')} ; erreurs de validation {', '.join(sorted(erreurs)) or 'non relevées'} ; "
              f"chaîne {', '.join(sorted(chaine)) or 'sans défaut'}" + (f" ; {diag['exception']}" if diag.get('exception') else ''))
    if autorite:
        ok = diag.get('resultat') == 'accepte' and erreurs == {'None'} and not chaine
        return (REUSSI if ok else ECHOUE), detail
    if diag.get('resultat') != 'refuse' or not erreurs:
        return ECHOUE, detail + ' ; refus non attribuable à la validation du certificat'
    ok = erreurs == {'RemoteCertificateChainErrors'} and chaine and chaine <= CHAINE_AUTORITE_ABSENTE
    return (REUSSI if ok else ECHOUE), detail + ('' if ok else ' ; refus dû à autre chose que l\'autorité absente')


# --- installeurs ---------------------------------------------------------------------------------------------------

def sept_zip():
    for c in (shutil.which('7z'), r'C:\Program Files\7-Zip\7z.exe'):
        if c and os.path.isfile(c):
            return c
    raise RuntimeError('7-Zip absent : extraction NSIS impossible')


def extraire(installeur, fmt, dest):
    """Contenu d'un installeur sans l'installer (NSIS : 7-Zip ; MSI : installation administrative) ; exécutable de
    l'application (marqué par le type de paquet : il diffère d'un installeur à l'autre)."""
    os.makedirs(dest, exist_ok=False)
    if fmt == 'nsis':
        subprocess.run([sept_zip(), 'x', '-y', f'-o{dest}', installeur], check=True, capture_output=True)
    else:
        subprocess.run(['msiexec', '/a', installeur, '/qn', f'TARGETDIR={dest}'], check=True, capture_output=True)
    exes = []
    for racine, _, fichiers in os.walk(dest):
        if '$PLUGINSDIR' in racine:
            continue
        exes += [os.path.join(racine, f) for f in fichiers if f.lower().endswith('.exe') and not f.lower().startswith('uninstall')
                 and 'webview2' not in f.lower()]
    prefere = [e for e in exes if os.path.basename(e).casefold() == f'{NOM_PRODUIT}.exe'.casefold()]
    choix = prefere or sorted(exes, key=os.path.getsize)[-1:]
    if not choix:
        raise RuntimeError(f'aucun exécutable de l\'application dans {installeur}')
    return choix[0]


def installer(installeur, fmt, journal):
    """Installation initiale de A (mode passif), attendue jusqu'au bout."""
    if fmt == 'nsis':
        r = subprocess.run([installeur, '/P'], capture_output=True, timeout=600)
    else:
        r = subprocess.run(['msiexec', '/i', installeur, '/passive', '/norestart', '/l*v', journal], capture_output=True, timeout=600)
        if os.path.isfile(journal):
            texte_utf8(journal)
    return r.returncode


def emplacements_defaut(nom_exe):
    """Dossiers d'installation par défaut : utilisateur (NSIS) et machine (MSI)."""
    return {d: os.path.isfile(os.path.join(d, nom_exe)) for d in (
        os.path.join(os.environ.get('LOCALAPPDATA', ''), NOM_PRODUIT),
        os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), NOM_PRODUIT))}
