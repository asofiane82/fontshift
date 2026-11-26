/*
 * Fontshift — palettes et tokens sémantiques.
 * Source unique des couleurs : 6 thèmes × 2 apparences (un par famille : citron, or, bleu, rouge, rose, violet),
 * mêmes clés, couleurs en aplat (sans dégradé). Lemon, identité officielle, est le thème par défaut.
 * Chaque thème part d'un trio (couleur profonde, accent, neutre clair) :
 *   clair  : fond = blanc cassé teinté par le thème (sans dominante jaune), boutons = couleur profonde
 *            (or pour Champagne, bleu électrique pour Navy), surlignages = accent ;
 *   sombre : fonds = couleur profonde assombrie, texte = neutre, boutons = accent.
 * Deux rôles d'accent : `accent` pour les traits, points, contours et l'onglet actif ; `accentFill` pour l'aplat
 * des actions (boutons, interrupteurs, choix actif). Ils sont identiques, sauf pour Lemon en clair : aplat Lemon
 * #D5F855 cerné d'un filet olive (`accentEdge`), traits et textes d'accent en olive #526718 (le Lemon sur fond
 * clair donne 1,1:1). Lemon reprend les tokens du site fontshift.app.
 * Lot 4E : Burgundy clair, sélection en blush (navigation active visible sur la barre latérale) ; Burgundy et Plum
 * sombres, accent plus vif (#FF9EB0, #C49AFF) et nuances dérivées recalculées.
 * Nuances dérivées et contrastes (WCAG) calculés par design/brand/source/themes_build.py (ajustements validés compris) :
 * textes ≥ 4,5:1, contours des éléments cliquables (borderStrong) ≥ 3:1.
 * scripts/build-tokens.mjs en dérive src/styles/tokens.css (propriétés --ftn-*).
 * Couleurs officielles de la marque (Lemon, olive, Carbon, Ice White…) : design/brand/source/brand-colors.json,
 * seule source partagée avec les scripts de marque. Le logo est en Lemon dans tous les thèmes.
 */
import BRAND from '../../../design/brand/source/brand-colors.json' with { type: 'json' };

var BASE = {
  lemon: {
    name: 'Lemon',
    trio: { deep: BRAND.carbon, accent: BRAND.lemon, neutral: BRAND.iceWhite },
    light: {
      sidebar: '#EBEDE6', background: BRAND.porcelain, surface: '#FFFFFF', surfaceSunken: '#EEF0EA', surfaceElevated: '#FFFFFF', border: '#DDE2D9',
      borderStrong: '#778176', textPrimary: '#14181E', textSecondary: '#505B59', textTertiary: '#505B59', ornament: BRAND.olive,
      specimen: '#14181E', badge: '#F2FDCC', disabled: '#A0A69D', success: '#27683C', warning: '#965200', error: '#A52736', tabbar: '#EBEDE6',
      tabActive: '#FFFFFF', accent: BRAND.olive, accentFill: BRAND.lemon, accentEdge: BRAND.olive, accentHover: '#C9EF3B', accentOn: '#14181E',
      tint: '#F2FDCC', tintStrong: '#E6F8A8', tintSoft: '#FAFEEA', focus: BRAND.olive, knob: '#14181E'
    },
    dark: {
      sidebar: '#080A0D', background: BRAND.carbon, surface: BRAND.graphite, surfaceSunken: '#0A0D11', surfaceElevated: '#1C222C', border: BRAND.structure,
      borderStrong: '#647181', textPrimary: BRAND.iceWhite, textSecondary: BRAND.titanium, textTertiary: BRAND.titanium, ornament: BRAND.lemon,
      specimen: BRAND.iceWhite, badge: '#2C3528', disabled: '#5D6573', success: '#A8E08B', warning: '#F7C27A', error: '#FF9B9B', tabbar: '#080A0D',
      tabActive: '#1C222C', accent: BRAND.lemon, accentHover: '#E2FB86', accentOn: BRAND.carbon, tint: '#2C3528', tintStrong: '#46552F',
      tintSoft: '#1D2420', focus: BRAND.lemon, knob: BRAND.carbon
    }
  },
  champagne: {
    name: 'Champagne & Encre',
    trio: { deep: '#16140F', accent: '#DDB66E', neutral: '#FCF8EF' },
    light: {
      sidebar: '#EEECE9', background: '#FAF8F6', surface: '#FDFDFC', surfaceSunken: '#F3F1EE', surfaceElevated: '#FFFFFF', border: '#D4D2CF',
      borderStrong: '#8F8D89', textPrimary: '#16140F', textSecondary: '#57554F', textTertiary: '#6B6962', ornament: '#7C570C',
      specimen: '#16140F', badge: '#F3E8D3', disabled: '#A7A49D', success: '#05704E', warning: '#965200', error: '#B42318', tabbar: '#EEECE9',
      tabActive: '#FDFDFC', accent: '#B5863A', accentHover: '#C99A45', accentOn: '#16140F', tint: '#F3E8D3', tintStrong: '#F1E9DA',
      tintSoft: '#F9F7F2', focus: '#7C570C'
    },
    dark: {
      sidebar: '#0E0C08', background: '#16140F', surface: '#1E1C17', surfaceSunken: '#100F0A', surfaceElevated: '#26241F', border: '#302E28',
      borderStrong: '#6B6962', textPrimary: '#FCF8EF', textSecondary: '#BCB8B0', textTertiary: '#9B9891', ornament: '#DDB66E',
      specimen: '#FCF8EF', badge: '#403827', disabled: '#6D6B64', success: '#6FE3B5', warning: '#F7C27A', error: '#FFA897', tabbar: '#0E0C08',
      tabActive: '#26241F', accent: '#DDB66E', accentHover: '#EEC67E', accentOn: '#0E0C08', tint: '#403827', tintStrong: '#5B4D33',
      tintSoft: '#2F2A1F', focus: '#DDB66E'
    }
  },
  navy: {
    name: 'Navy & Electric Blue',
    trio: { deep: '#0F172A', accent: '#3B82F6', neutral: '#FFFFFF' },
    light: {
      sidebar: '#EEF4FF', background: '#FFFFFF', surface: '#FFFFFF', surfaceSunken: '#F8F8F8', surfaceElevated: '#FFFFFF', border: '#D3D9E5',
      borderStrong: '#8C93A2', textPrimary: '#0F172A', textSecondary: '#4C5569', textTertiary: '#646C7E', ornament: '#105BCF',
      specimen: '#0F172A', badge: '#E0EBFE', disabled: '#9FA5B2', success: '#05704E', warning: '#965200', error: '#B42318', tabbar: '#EEF4FF',
      tabActive: '#FFFFFF', accent: '#2563EB', accentHover: '#1D4ED8', accentOn: '#FFFFFF', tint: '#E0EBFE', tintStrong: '#C8DCFC',
      tintSoft: '#EFF5FE', focus: '#2563EB'
    },
    dark: {
      sidebar: '#080F21', background: '#0F172A', surface: '#171F33', surfaceSunken: '#0A1124', surfaceElevated: '#1F283C', border: '#283249',
      borderStrong: '#636C7F', textPrimary: '#FFFFFF', textSecondary: '#BCBEC3', textTertiary: '#9A9EA6', ornament: '#73A8FD',
      specimen: '#FFFFFF', badge: '#1D3156', disabled: '#6A6F7B', success: '#6FE3B5', warning: '#F7C27A', error: '#FFA897', tabbar: '#080F21',
      tabActive: '#1F283C', accent: '#3B82F6', accentHover: '#5394FD', accentOn: '#080F21', tint: '#1D3156', tintStrong: '#233F71',
      tintSoft: '#1A2845', focus: '#73A8FD'
    }
  },
  burgundy: {
    name: 'Burgundy & Blush',
    trio: { deep: '#7F1D1D', accent: '#F3D5D8', neutral: '#FFFDF7' },
    light: {
      sidebar: '#F9EFEE', background: '#FFFCFC', surface: '#FFFEFE', surfaceSunken: '#FAF5F4', surfaceElevated: '#FFFFFF', border: '#E2D5D4',
      borderStrong: '#A38C8B', textPrimary: '#3A1412', textSecondary: '#684E4B', textTertiary: '#7C6563', ornament: '#7F1D1D',
      specimen: '#3A1412', badge: '#F3D5D8', disabled: '#B1A09E', success: '#05704E', warning: '#965200', error: '#B42318', tabbar: '#F9EFEE',
      tabActive: '#FFFEFE', accent: '#7F1D1D', accentHover: '#6F080F', accentOn: '#FFFDF7', tint: '#F3D5D8', tintStrong: '#F3CACF',
      tintSoft: '#F8E5E7', focus: '#7F1D1D'
    },
    dark: {
      sidebar: '#190605', background: '#210D0B', surface: '#2A1513', surfaceSunken: '#1B0807', surfaceElevated: '#331D1B', border: '#3F2624',
      borderStrong: '#796460', textPrimary: '#FFFDF7', textSecondary: '#C1BAB5', textTertiary: '#A29894', ornament: '#FF9EB0',
      specimen: '#FFFDF7', badge: '#502E2F', disabled: '#756865', success: '#6FE3B5', warning: '#F7C27A', error: '#FFA897', tabbar: '#190605',
      tabActive: '#331D1B', accent: '#FF9EB0', accentHover: '#FEB9C4', accentOn: '#190605', tint: '#502E2F', tintStrong: '#6E4145',
      tintSoft: '#3D2121', focus: '#FF9EB0'
    }
  },
  rose: {
    name: 'Raspberry & Rose',
    trio: { deep: '#C71F72', accent: '#F472B6', neutral: '#FFF7FB' },
    light: {
      sidebar: '#F5EBEE', background: '#FCF8F9', surface: '#FEFDFD', surfaceSunken: '#F6F1F2', surfaceElevated: '#FFFFFF',
      border: '#DED1D6', borderStrong: '#9E8890', textPrimary: '#371422', textSecondary: '#664D55', textTertiary: '#786269',
      ornament: '#B70266', specimen: '#371422', badge: '#FDE6F2', disabled: '#B0A0A5', success: '#05704E', warning: '#965200',
      error: '#B42318', tabbar: '#F5EBEE', tabActive: '#FEFDFD', accent: '#C71F72', accentHover: '#B20F64', accentOn: '#FFF7FB',
      tint: '#FDE6F2', tintStrong: '#FCD5EA', tintSoft: '#FEF1F8', focus: '#B70266'
    },
    dark: {
      sidebar: '#18060C', background: '#200D14', surface: '#29151C', surfaceSunken: '#1A070E', surfaceElevated: '#321D24',
      border: '#3E262E', borderStrong: '#786269', textPrimary: '#FFF7FB', textSecondary: '#C1B5BA', textTertiary: '#A1959A',
      ornament: '#F875B9', specimen: '#FFF7FB', badge: '#4E2638', disabled: '#75666C', success: '#6FE3B5', warning: '#F7C27A',
      error: '#FFA897', tabbar: '#18060C', tabActive: '#321D24', accent: '#F472B6', accentHover: '#FF88C4', accentOn: '#18060C',
      tint: '#4E2638', tintStrong: '#6A334D', tintSoft: '#3B1D2A', focus: '#F875B9'
    }
  },
  plum: {
    name: 'Plum & Lavender',
    trio: { deep: '#6D28D9', accent: '#C4B5FD', neutral: '#FAF7FF' },
    light: {
      sidebar: '#EFEBF6', background: '#FAF7FF', surface: '#FDFCFF', surfaceSunken: '#F3F0F8', surfaceElevated: '#FFFFFF', border: '#D7D2E0',
      borderStrong: '#918BA0', textPrimary: '#231B3C', textSecondary: '#565267', textTertiary: '#696679', ornament: '#6D28D9',
      specimen: '#231B3C', badge: '#ECE7FE', disabled: '#A5A3B0', success: '#05704E', warning: '#965200', error: '#B42318', tabbar: '#EFEBF6',
      tabActive: '#FDFCFF', accent: '#6D28D9', accentHover: '#6008C8', accentOn: '#FAF7FF', tint: '#ECE7FE', tintStrong: '#DED5FE',
      tintSoft: '#F4F1FF', focus: '#6D28D9'
    },
    dark: {
      sidebar: '#0D091A', background: '#141122', surface: '#1C192B', surfaceSunken: '#0F0B1C', surfaceElevated: '#242134', border: '#2E2A40',
      borderStrong: '#696679', textPrimary: '#FAF7FF', textSecondary: '#BAB7C1', textTertiary: '#9996A2', ornament: '#C49AFF',
      specimen: '#FAF7FF', badge: '#3A3051', disabled: '#6B6876', success: '#6FE3B5', warning: '#F7C27A', error: '#FFA897', tabbar: '#0D091A',
      tabActive: '#242134', accent: '#C49AFF', accentHover: '#CFB1FC', accentOn: '#0D091A', tint: '#3A3051', tintStrong: '#52426F',
      tintSoft: '#2B253E', focus: '#C49AFF'
    }
  }
};
var ORDER = ['lemon', 'champagne', 'navy', 'burgundy', 'rose', 'plum'];

function hx(h) { return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)]; }
function rgba(h, a) { var v = hx(h); return 'rgba(' + v[0] + ', ' + v[1] + ', ' + v[2] + ', ' + a + ')'; }
function mixHex(a, b, p) { var x = hx(a), y = hx(b); return '#' + x.map(function (v, i) { return Math.round(v * p + y[i] * (1 - p)).toString(16).padStart(2, '0'); }).join('').toUpperCase(); }
function lum(h) {
  var f = function (v) { v = v / 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  var v = hx(h); return 0.2126 * f(v[0]) + 0.7152 * f(v[1]) + 0.0722 * f(v[2]);
}
function contrast(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
// Première couleur de la rampe qui atteint ratio:1 contre chacun des fonds donnés (filets qui identifient un contrôle).
function firstContrasting(ramp, grounds, ratio) {
  for (var i = 0; i < ramp.length; i++) if (grounds.every(function (g) { return contrast(ramp[i], g) >= ratio; })) return ramp[i];
  return ramp[ramp.length - 1];
}

/* Tokens sémantiques : seule source de couleurs pour les composants. */
function tokens(theme, dark) {
  var P = BASE[theme] || BASE[DEFAULT_THEME], b = P[dark ? 'dark' : 'light'];
  var grounds = [b.surface, b.background, b.surfaceElevated];
  var ramp = [0.6, 0.7, 0.8, 0.9, 1].map(function (p) { return mixHex(b.borderStrong, b.border, p); })
    .concat([0.25, 0.5, 0.75, 1].map(function (p) { return mixHex(b.textSecondary, b.borderStrong, p); }));
  var fieldLine = firstContrasting(ramp, grounds, 3);
  var ring = dark ? b.accentFill || b.accent : P.trio.accent; // en sombre, l'accent du mode (identique au trio, sauf Burgundy et Plum, plus vifs)
  var ringEdge = [b.surface, b.background, b.surfaceSunken, b.sidebar].every(function (g) { return contrast(ring, g) >= 3; }) ? ring : b.focus;
  var k = {
    background: b.background,
    backgroundFill: b.background,
    sidebar: b.sidebar,
    surface: b.surface,
    surfaceFill: b.surface,
    surfaceSunken: b.surfaceSunken,
    surfaceElevated: b.surfaceElevated,
    border: b.border,
    borderStrong: b.borderStrong,
    textPrimary: b.textPrimary,
    textSecondary: b.textSecondary,
    textTertiary: b.textTertiary,
    accent: b.accent, // traits, points, contours, onglet actif
    accentFill: b.accentFill || b.accent, // aplat des actions
    accentTop: b.accentFill || b.accent, accentLow: b.accentHover,
    accentHover: b.accentHover, // survol de l'aplat
    accentEdge: b.accentEdge || 'transparent', // filet autour de l'aplat
    accentForeground: b.accentOn,
    accentText: b.ornament,
    accentLine: rgba(b.ornament, dark ? 0.6 : 0.5),
    accentDash: rgba(b.ornament, dark ? 0.6 : 0.5),
    hover: dark ? rgba(b.textPrimary, 0.05) : rgba(b.textPrimary, 0.04),
    // Design à plat : fonds neutres des contrôles secondaires et des choix (repos, survol, appui), rail des curseurs et
    // de l'interrupteur éteint, filet discret des champs, liseré doux de l'aplat Lemon, pastille des curseurs.
    fill: rgba(b.textPrimary, dark ? 0.07 : 0.06),
    fillHover: rgba(b.textPrimary, dark ? 0.1 : 0.09),
    fillActive: rgba(b.textPrimary, dark ? 0.13 : 0.12),
    track: rgba(b.textPrimary, dark ? 0.2 : 0.16),
    controlLine: mixHex(b.borderStrong, b.border, 0.6),
    accentEdgeSoft: b.accentEdge ? rgba(b.accentEdge, 0.28) : 'transparent',
    thumb: dark ? b.textPrimary : '#FFFFFF',
    // Champs de saisie : filet ≥ 3:1 contre les fonds où ils sont posés (sa bordure les identifie), le plus discret
    // de la rampe filet discret → contour fort → texte secondaire.
    fieldLine: fieldLine,
    // Curseur : en clair, pastille blanche cernée d'un filet ≥ 3:1 ; en sombre, pastille claire détachée de la partie
    // parcourue (accent clair) par un liseré à la couleur de la surface.
    thumbRing: dark ? '0 0 0 2px ' + b.surface : '0 0 0 1px ' + fieldLine,
    // Partie parcourue des curseurs : aplat d'accent (Lemon électrique en Lemon clair, accent du mode ailleurs : identique).
    rangeFill: b.accentFill || b.accent,
    // Focus clavier, signature du thème : bande à l'accent vif du trio (Lemon, or, bleu électrique, blush, rose,
    // lavande), filet extérieur contrasté (≥ 3:1) quand la bande ne se détache pas assez des fonds, halo doux.
    // Barres de progression : aplat d'accent ; filet de tête contrasté seulement quand l'aplat se détache mal (Lemon clair).
    progressEdge: b.accentEdge || 'transparent',
    focusRing: ring,
    focusEdge: ringEdge,
    focusHalo: rgba(ring, dark ? 0.36 : 0.5),
    selected: b.tint,
    selectedSoft: b.tintSoft,
    selectedStrong: b.tintStrong,
    focus: b.focus,
    disabled: b.disabled,
    success: b.success, successSoft: rgba(b.success, dark ? 0.14 : 0.1),
    warning: b.warning, warningSoft: rgba(b.warning, dark ? 0.14 : 0.09),
    error: b.error, errorSoft: rgba(b.error, dark ? 0.14 : 0.08), errorLine: rgba(b.error, 0.45),
    specimen: b.specimen,
    leader: rgba(b.textSecondary, 0.6),
    badge: b.badge,
    tabbar: b.tabbar,
    tabActive: b.tabActive,
    brandMark: BRAND.lemon, // logo : forme haute Lemon dans tous les thèmes
    brandInk: dark ? BRAND.iceWhite : BRAND.carbon, // logo : forme basse et logotype
    brandEdge: dark ? 'transparent' : BRAND.olive, // logo : filet intérieur de la forme Lemon sur fond clair
    shadow: dark ? '0 18px 40px rgba(0, 0, 0, 0.35)' : '0 16px 36px ' + rgba(b.textPrimary, 0.1),
    shadowSoft: dark ? 'none' : '0 1px 2px ' + rgba(b.textPrimary, 0.05),
    buttonShadow: 'none',
    codeKeyword: b.ornament, codeProperty: b.textPrimary, codeString: dark ? b.accent : b.ornament, codeText: b.textSecondary, codeComment: b.textTertiary,
    knob: b.knob || (dark ? b.textPrimary : '#FFFFFF'), // pastille d'un interrupteur activé, posée sur l'aplat
    overlay: dark ? 'rgba(0, 0, 0, 0.5)' : rgba(b.textPrimary, 0.25)
  };
  return k;
}

var DEFAULT_THEME = 'lemon';
export { BASE, ORDER, tokens, contrast, rgba, DEFAULT_THEME };
export const themeName = (k) => (BASE[k] || BASE[DEFAULT_THEME]).name;
