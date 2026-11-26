// Mises à jour : reflet, dans chaque fenêtre, de l'état tenu par le côté natif (src-tauri/src/updates.rs). Une seule
// recherche ou installation à la fois pour toute l'application ; chaque changement arrive par l'évènement
// « updater:state ». Hors de l'application (navigateur), rien n'apparaît.
import { isTauri, listenAll, reserveConversion, updaterCall, type ConversionReservation, type UpdaterSnapshot } from '../platform';

/** Délai de la vérification automatique après l'ouverture de la fenêtre principale : le démarrage n'est pas ralenti. */
const AUTO_DELAY = 4000;

class Updates {
  s = $state<UpdaterSnapshot | null>(null);
  /** Premier état demandé au côté natif (reçu ou en échec) : la version affichée peut être choisie. */
  loaded = $state(false);
  #started = false;

  get enabled() {
    return !!this.s?.enabled;
  }
  /** Version réelle de l'application : celle du côté natif (configuration de compilation, recettes comprises) ;
   *  dans le navigateur, ou si le côté natif ne répond pas, celle de package.json. Vide le temps de la première
   *  réponse du côté natif, pour ne jamais afficher une autre version. */
  get appVersion() {
    if (this.s?.current) return this.s.current;
    return isTauri && !this.loaded ? '' : __APP_VERSION__;
  }
  /** Une opération du programme est en cours (boutons et recherche indisponibles). */
  get working() {
    const p = this.s?.phase;
    return p === 'checking' || p === 'downloading' || p === 'installing';
  }
  /** Installation d'une mise à jour en cours : aucune conversion ne peut démarrer (le côté natif la refuserait). */
  get blocksConversion() {
    return this.s?.phase === 'installing';
  }
  /** Fraction téléchargée, ou null si la taille est inconnue (progression indéterminée). */
  get fraction() {
    const s = this.s;
    return s?.total ? Math.min(1, s.downloaded / s.total) : null;
  }

  /** auto : fenêtre principale, vérification silencieuse une fois par session (le côté natif s'en assure). */
  async init(auto: boolean) {
    if (this.#started) return;
    this.#started = true;
    try {
      await listenAll('updater:state', (p) => (this.s = p as UpdaterSnapshot));
    } catch {
      /* évènements indisponibles : l'état est lu une fois ci-dessous */
    }
    this.s = (await updaterCall('updater_state').catch(() => null)) ?? this.s;
    this.loaded = true;
    if (auto && this.s?.enabled) setTimeout(() => void this.check(false), AUTO_DELAY);
  }

  async #call(cmd: Parameters<typeof updaterCall>[0], args?: Record<string, unknown>) {
    try {
      const r = await updaterCall(cmd, args);
      if (r) this.s = r;
    } catch {
      /* état inchangé : l'évènement suivant le corrigera */
    }
  }
  check(manual = true) {
    return this.#call('updater_check', { manual });
  }
  /** Télécharge, vérifie la signature, puis installe quand c'est possible. */
  install() {
    return this.#call('updater_install');
  }
  /** Installe la mise à jour téléchargée (Windows : l'installeur ferme puis relance Fontshift). */
  apply() {
    return this.#call('updater_apply');
  }
  restart() {
    return this.#call('updater_restart');
  }
  dismiss() {
    return this.#call('updater_dismiss');
  }
  /** Réserve une conversion avant son lancement. Décision du côté natif, sous le même verrou que l'installation et le
   *  redémarrage : refusée pendant l'installation ou après l'engagement du redémarrage ; tant qu'elle dure, ni
   *  installation ni redémarrage. Échec de l'appel (cas anormal) : conversion accordée sans jeton, rien n'étant installé
   *  sans le côté natif. */
  async beginConversion(): Promise<ConversionReservation> {
    try {
      return await reserveConversion();
    } catch {
      return { token: null, refused: null };
    }
  }
  /** Fin de la conversion (réussie, en erreur ou interrompue) : installation et redémarrage de nouveau possibles. */
  endConversion(token: number | null) {
    if (token === null) return Promise.resolve();
    return this.#call('conversion_end', { token });
  }
}

export const updates = new Updates();
