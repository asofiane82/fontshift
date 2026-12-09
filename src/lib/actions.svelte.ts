// Actions de l'application, partagées par la barre latérale, les écrans, les menus natifs et les raccourcis.
// Sous macOS et Linux, les raccourcis de l'application sont ceux des menus natifs. La correspondance ci-dessous
// (`browserShortcut`) sert au gestionnaire clavier de `MainWindow.svelte` : dans le navigateur (développement de
// l'interface) et, sous Windows, dans l'application, où il complète les menus natifs pour les frappes captées par la
// vue WebView2 (D-W1-7). Aucune exclusion mutuelle formelle n'est garantie entre ces deux voies.
import { tick } from 'svelte';
import { ui, type Route } from './state/ui.svelte';
import { session } from './state/session.svelte';
import { engine } from './engine/client.svelte';
import { updates } from './state/updates.svelte';
import { isMac, isTauri, openSettingsWindow, pickFontPaths } from './platform';
import { t } from './i18n/index.svelte';
import { prefs } from './prefs.svelte';

export type Action = 'add' | 'convert' | 'settings' | 'about' | `nav:${Route}`;
const ROUTES: readonly Route[] = ['conversion', 'google', 'variables', 'results'];

class Actions {
  /** Fenêtre de choix de fichiers ouverte : un second Cmd/Ctrl+O n'en ouvre pas une autre. */
  picking = $state(false);

  /** Mêmes conditions que le bouton Convertir : écran prêt (ni en cours, ni terminé), polices prêtes, moteur sans erreur,
   *  aucune installation de mise à jour en cours (refus garanti par le côté natif, voir session.start). */
  get canConvert() {
    return session.phase === 'idle' && session.ready.length > 0 && engine.state !== 'error' && !updates.blocksConversion;
  }

  navigate(route: Route) {
    ui.go(route);
    if (route === 'results') session.unseen = false;
  }

  async addFonts() {
    if (this.picking) return;
    this.navigate('conversion');
    if (!isTauri) {
      await tick();
      document.querySelector<HTMLInputElement>('input[data-font-input]')?.click();
      return;
    }
    this.picking = true;
    try {
      const paths = await pickFontPaths(t('conv.browse'));
      if (paths?.length) await session.addPaths(paths);
    } finally {
      this.picking = false;
    }
  }

  /** Lance la conversion seulement si ses conditions sont réunies ; renvoie false sinon. */
  convert() {
    if (!this.canConvert) return false;
    this.navigate('conversion');
    void session.start();
    return true;
  }

  run(action: Action | string) {
    if (action === 'add') void this.addFonts();
    else if (action === 'convert') this.convert();
    else if (action === 'settings') void openSettingsWindow();
    else if (action === 'about') void openSettingsWindow('about');
    // macOS : fermeture de la fenêtre confirmée pendant une conversion (la fenêtre est masquée, pas détruite).
    else if (action === 'cancel') session.cancel();
    else if (action.startsWith('nav:')) {
      const route = action.slice(4) as Route;
      if (ROUTES.includes(route)) this.navigate(route);
    }
  }
}

export const actions = new Actions();

/** Raccourcis de la fenêtre principale dans le navigateur et dans l'application sous Windows (ailleurs, les menus
 *  natifs s'en chargent). */
export function browserShortcut(e: KeyboardEvent): Action | null {
  const mod = isMac ? e.metaKey && !e.ctrlKey : e.ctrlKey && !e.metaKey;
  if (!mod || e.altKey || e.shiftKey || e.isComposing) return null;
  if (e.key === 'o' || e.key === 'O') return 'add';
  if (e.key === 'Enter') return 'convert';
  if (e.key === ',') return 'settings';
  // Chiffres lus par touche physique : Cmd/Ctrl+1 fonctionne aussi en AZERTY, où la touche donne « & ».
  const n = ['Digit1', 'Digit2', 'Digit3', 'Digit4'].indexOf(e.code);
  return n >= 0 ? (`nav:${ROUTES[n]}` as Action) : null;
}

const MENU_KEYS = [
  'app', 'about', 'settings', 'services', 'hide', 'hideOthers', 'showAll', 'quitApp', 'quit', 'exit', 'file', 'addFonts', 'convert',
  'closeWindow', 'edit', 'undo', 'redo', 'cut', 'copy', 'paste', 'selectAll', 'viewMac', 'view', 'fullscreen', 'window', 'minimize',
  'zoom', 'bringAllToFront', 'help', 'website', 'confirmTitle', 'confirmQuitBody', 'confirmCloseBody', 'confirmQuit', 'confirmClose',
  'confirmContinue',
] as const;

/** Libellés des menus natifs dans la langue de l'interface (les écrans reprennent ceux de la barre latérale). */
export function menuLabels(): Record<string, string> {
  return {
    ...Object.fromEntries(MENU_KEYS.map((k) => [k, t(`menu.${k}`)])),
    conversion: t('nav.conversion'),
    google: t('nav.google'),
    variables: t('nav.variables'),
    results: t('nav.results'),
    settingsWindow: t('app.windowSettings'),
    // Langue effective : le menu Aide ouvre le site officiel dans cette langue.
    lang: prefs.resolvedLang,
  };
}
