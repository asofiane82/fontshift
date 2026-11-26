/**
 * Navigation clavier commune aux onglets (motif ARIA, activation immédiate) : flèches gauche et droite,
 * Début et Fin. Seul l'onglet actif est dans l'ordre de tabulation (tabindex 0, les autres -1).
 */
export function tabKeys<K extends string>(e: KeyboardEvent, keys: readonly K[], current: K, select: (k: K) => void, idOf: (k: K) => string) {
  const n = keys.length;
  const at = keys.indexOf(current);
  const next =
    e.key === 'ArrowRight' ? (at + 1) % n
    : e.key === 'ArrowLeft' ? (at - 1 + n) % n
    : e.key === 'Home' ? 0
    : e.key === 'End' ? n - 1
    : -1;
  if (next < 0) return;
  e.preventDefault();
  select(keys[next]);
  document.getElementById(idOf(keys[next]))?.focus();
}
