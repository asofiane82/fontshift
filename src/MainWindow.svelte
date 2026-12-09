<script lang="ts">
  import Sidebar from './components/Sidebar.svelte';
  import Conversion from './screens/Conversion.svelte';
  import Catalogue from './screens/Catalogue.svelte';
  import Variables from './screens/Variables.svelte';
  import Resultats from './screens/Resultats.svelte';
  import { ui } from './lib/state/ui.svelte';
  import { session } from './lib/state/session.svelte';
  import { engine } from './lib/engine/client.svelte';
  import { updates } from './lib/state/updates.svelte';
  import { onMenuAction, onNativeDrop, setAppMenu, setMenuState } from './lib/platform';
  import { t } from './lib/i18n/index.svelte';
  import { isMac, isTauri, isWindows, setWindowTitle } from './lib/platform';
  import { actions, browserShortcut, menuLabels } from './lib/actions.svelte';

  // Le moteur démarre dès l'ouverture : il est prêt quand les premières polices arrivent.
  engine.start();
  // Mises à jour : vérification silencieuse peu après l'ouverture, une fois par session. Conversion, installation et
  // redémarrage s'excluent : chaque conversion est réservée auprès du côté natif avant de démarrer (session.start).
  void updates.init(true);

  // Glisser-déposer natif sur toute la fenêtre : les polices rejoignent la conversion.
  $effect(() => {
    let off = () => {};
    void onNativeDrop((e) => {
      if (e.type === 'enter' || e.type === 'over') {
        ui.dragging = true;
        if (e.paths.length) ui.dragCount = e.paths.length;
      } else if (e.type === 'leave') {
        ui.dragging = false;
      } else if (e.type === 'drop') {
        ui.dragging = false;
        if (e.paths.length) {
          ui.go('conversion');
          void session.addPaths(e.paths);
        }
      }
    }).then((fn) => (off = fn));
    return () => off();
  });

  $effect(() => {
    void setWindowTitle(t('app.windowMain'));
  });

  // Menus natifs : libellés dans la langue de l'interface (reconstruits à chaque changement de langue),
  // puis état réel des actions ; leurs clics et raccourcis reviennent ici sous forme d'actions.
  $effect(() => {
    void setAppMenu(menuLabels());
  });
  $effect(() => {
    void setMenuState(actions.canConvert);
  });
  $effect(() => {
    let off = () => {};
    void onMenuAction((id) => actions.run(id)).then((fn) => (off = fn));
    return () => off();
  });

  // Raccourcis au clavier du navigateur et de l'application sous Windows. Sous macOS et Linux, l'application s'en
  // remet aux menus natifs. Sous Windows, la vue WebView2 garde les frappes et les raccourcis des menus ne se
  // déclenchent pas (D-W1-7) : ce gestionnaire les assure, et les frappes qu'il reçoit n'atteignent pas ces menus.
  $effect(() => {
    if (isTauri && !isWindows) return;
    const onKey = (e: KeyboardEvent) => {
      const action = browserShortcut(e);
      if (!action) return;
      e.preventDefault();
      if (!e.repeat) actions.run(action);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });
</script>

<div class="flex h-full bg-app">
  <Sidebar />
  <div class="flex min-w-0 flex-1 flex-col">
    <!-- Bande du haut : sert à déplacer la fenêtre (barre de titre intégrée sur macOS). -->
    <div class="{isMac && isTauri ? 'h-[38px]' : 'h-0'} shrink-0" data-tauri-drag-region></div>
    <main class="relative min-h-0 flex-1 overflow-x-hidden overflow-y-auto">
      {#if ui.route === 'conversion'}
        <Conversion />
      {:else if ui.route === 'google'}
        <Catalogue />
      {:else if ui.route === 'variables'}
        <Variables />
      {:else}
        <Resultats />
      {/if}
    </main>
  </div>
</div>
