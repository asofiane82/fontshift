// Manifeste des mises à jour (latest.json) : fabrication et validation à partir des véritables artefacts signés.
// Node seul (crypto : Ed25519 et BLAKE2b), aucune dépendance. Ne lit jamais de clé privée : la signature des
// artefacts est faite par la compilation (tauri build, secret TAURI_SIGNING_PRIVATE_KEY) ; ce script vérifie.
//
//   node scripts/updater-manifest.mjs generate --dir <installeurs> --sigs <signatures .sig> --publish <dossier>
//        --notes-file <notes-de-version/<version>.txt> [--date <AAAA-MM-JJTHH:MM:SSZ>]
//        [--config <configuration de recette> [--targets <cible,cible…>]]
//   node scripts/updater-manifest.mjs validate <dossier>/latest.json [--dir <dossier des artefacts>]
//        [--config <configuration de recette> [--targets …]]
//   node scripts/updater-manifest.mjs verify <artefact> <artefact.sig> [--config <configuration de recette>]
//   node scripts/updater-manifest.mjs keyid [<fichier .sig | fichier .pub | clé en base64>]
//
// Publication officielle (sans --config) : versions de package.json, Cargo.toml et tauri.conf.json identiques, toutes
// les cibles de OFFICIAL_TARGETS présentes avec leur installeur et sa signature, notes de version trilingues obligatoires ;
// sinon rien n'est écrit et la commande échoue. Le dossier --publish reproduit le dossier de l'adresse du manifeste
// (https://fontshift.app/updates/) : <dossier>/<version>/<installeurs> puis <dossier>/latest.json.
// Adresse des fichiers : https://fontshift.app/updates/<version>/<nom fixe de l'installeur>.
// Recette (--config) : version, adresse et clé publique lues dans la configuration de recette (celle passée à
// « tauri build --config »), jamais dans les fichiers de production ; --targets limite explicitement les cibles.
// Ordre de publication : déposer d'abord <version>/, vérifier que les fichiers répondent, puis latest.json.
import { createHash, createPublicKey, verify } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { basename, dirname, join } from 'node:path';
import { pathToFileURL } from 'node:url';

const ROOT = new URL('..', import.meta.url);
const read = (rel) => readFileSync(new URL(rel, ROOT), 'utf8');
const conf = JSON.parse(read('src-tauri/tauri.conf.json'));
const pkgVersion = JSON.parse(read('package.json')).version;
const cargoVersion = /^version\s*=\s*"([^"]+)"/m.exec(read('src-tauri/Cargo.toml'))?.[1];

// Cible du programme de mise à jour → installeur (nom fixe). `{os}-{arch}-{format}` est cherché en premier par le
// programme, puis `{os}-{arch}`. Pas de cible Linux générique : une installation .deb ou .rpm ne doit jamais se voir
// proposer l'AppImage (installation impossible) ; un format absent donne « aucune mise à jour pour ce format ».
export const TARGETS = [
  ['darwin-aarch64-app', 'Fontshift-macOS-Apple-Silicon.app.tar.gz'],
  ['darwin-aarch64', 'Fontshift-macOS-Apple-Silicon.app.tar.gz'],
  ['darwin-x86_64-app', 'Fontshift-macOS-Intel.app.tar.gz'],
  ['darwin-x86_64', 'Fontshift-macOS-Intel.app.tar.gz'],
  ['windows-x86_64-nsis', 'Fontshift-Windows.exe'],
  ['windows-x86_64', 'Fontshift-Windows.exe'],
  ['windows-x86_64-msi', 'Fontshift-Windows.msi'],
  ['linux-x86_64-appimage', 'Fontshift-Linux.AppImage'],
  ['linux-x86_64-deb', 'Fontshift-Linux.deb'],
  ['linux-x86_64-rpm', 'Fontshift-Linux.rpm'],
];
const FILE = new Map(TARGETS);
// Cibles de recette interne seulement : jamais exigées ni admises dans une publication officielle. RPM : distribution
// officielle reportée après la 1.6.0 (arbitrage O5, lot 6C.3) ; compilation et recette conservées (--config --targets).
export const RECETTE_ONLY = new Set(['linux-x86_64-rpm']);
/** Cibles d'une publication officielle : 9 clés, 6 fichiers de mise à jour distincts. */
export const OFFICIAL_TARGETS = TARGETS.filter(([t]) => !RECETTE_ONLY.has(t));
const SEMVER = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$/;
const RFC3339 = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$/;
/** Notes de version : trois sections, dans cet ordre, chacune sous son titre seul sur sa ligne. */
export const NOTE_LANGS = ['Français', 'English', 'Español'];

// --- minisign (format des signatures Tauri) ------------------------------------------------------------------
const b64text = (s) => Buffer.from(s.trim(), 'base64').toString('utf8');
/** Clé publique : texte minisign (2 lignes) encodé en base64, comme dans tauri.conf.json. */
export function parsePubkey(b64) {
  const lines = b64text(b64).split('\n');
  const raw = Buffer.from((lines[1] ?? '').trim(), 'base64');
  if (raw.length !== 42 || raw.subarray(0, 2).toString() !== 'Ed') throw new Error('clé publique illisible');
  return { keyId: raw.subarray(2, 10), key: raw.subarray(10) };
}
/** Signature : texte minisign (4 lignes) encodé en base64, contenu du fichier .sig. */
export function parseSignature(b64) {
  const lines = b64text(b64).split('\n');
  const raw = Buffer.from((lines[1] ?? '').trim(), 'base64');
  const trusted = (lines[2] ?? '').replace(/^trusted comment: /, '');
  const global = Buffer.from((lines[3] ?? '').trim(), 'base64');
  const alg = raw.subarray(0, 2).toString();
  if (raw.length !== 74 || !['Ed', 'ED'].includes(alg) || !lines[2]?.startsWith('trusted comment: ') || global.length !== 64) throw new Error('signature illisible');
  const version = /(?:^|\t)version:([^\t]+)/.exec(trusted)?.[1] ?? null;
  const file = /(?:^|\t)file:([^\t]+)/.exec(trusted)?.[1] ?? null;
  return { alg, keyId: raw.subarray(2, 10), sig: raw.subarray(10), trusted, global, version, file };
}
export const keyIdHex = (id) => Buffer.from(id).reverse().toString('hex').toUpperCase();
const edKey = (raw) => createPublicKey({ key: Buffer.concat([Buffer.from('302a300506032b6570032100', 'hex'), raw]), format: 'der', type: 'spki' });
/** Vérifie une signature minisign sur les octets d'un fichier : signature du fichier (préhaché BLAKE2b-512 pour « ED »)
 *  puis signature globale du commentaire de confiance (version et nom de fichier signés). */
export function verifySignature(bytes, sigB64, pubB64) {
  const pub = parsePubkey(pubB64);
  const s = parseSignature(sigB64);
  if (!s.keyId.equals(pub.keyId)) return { ok: false, reason: `clé ${keyIdHex(s.keyId)} au lieu de ${keyIdHex(pub.keyId)}`, ...s };
  const key = edKey(pub.key);
  const message = s.alg === 'ED' ? createHash('blake2b512').update(bytes).digest() : bytes;
  if (!verify(null, message, key, s.sig)) return { ok: false, reason: 'signature du fichier invalide (fichier altéré ou autre fichier)', ...s };
  if (!verify(null, Buffer.concat([s.sig, Buffer.from(s.trusted)]), key, s.global)) return { ok: false, reason: 'commentaire de confiance altéré', ...s };
  return { ok: true, ...s };
}

// --- configuration : production ou recette -----------------------------------------------------------------
/** Version, adresse des fichiers et clé publique. Production : fichiers du dépôt (versions identiques exigées).
 *  Recette : configuration passée à « tauri build --config » (version, adresse et clé de test), dépôt non lu. */
export function settings(configPath) {
  if (!configPath) {
    const endpoint = conf.plugins?.updater?.endpoints?.[0];
    const problems = [];
    if (pkgVersion !== conf.version || pkgVersion !== cargoVersion)
      problems.push(`versions différentes : package.json ${pkgVersion}, tauri.conf.json ${conf.version}, Cargo.toml ${cargoVersion}`);
    if (!endpoint) problems.push('aucune adresse de mise à jour dans tauri.conf.json');
    return { mode: 'publication', version: pkgVersion, endpoint, pubkey: conf.plugins?.updater?.pubkey, problems };
  }
  const patch = JSON.parse(readFileSync(configPath, 'utf8'));
  const endpoint = patch.plugins?.updater?.endpoints?.[0];
  const pubkey = patch.plugins?.updater?.pubkey;
  const problems = [];
  if (typeof patch.version !== 'string') problems.push(`${configPath} : version absente`);
  if (!endpoint) problems.push(`${configPath} : plugins.updater.endpoints absent (l'adresse de production n'est jamais reprise)`);
  if (!pubkey) problems.push(`${configPath} : plugins.updater.pubkey absente (la clé de production n'est jamais reprise)`);
  if (pubkey && pubkey === conf.plugins?.updater?.pubkey) problems.push(`${configPath} : clé publique de production ; la recette exige une clé de test distincte`);
  return { mode: 'recette', version: patch.version, endpoint, pubkey, problems };
}
/** Dossier publié pour une version : <dossier de l'adresse du manifeste>/<version>/. */
export const baseFor = (endpoint, version) => new URL(`${encodeURIComponent(version)}/`, new URL('.', endpoint)).href;
export const urlFor = (endpoint, version, target) => new URL(encodeURIComponent(FILE.get(target)), baseFor(endpoint, version)).href;

/** Cibles exigées : les cibles officielles en publication ; en recette, la liste explicite de --targets (toutes sinon). */
function requiredTargets(mode, list) {
  if (!list) return { targets: (mode === 'recette' ? TARGETS : OFFICIAL_TARGETS).map(([t]) => t), problems: [] };
  if (mode !== 'recette') return { targets: [], problems: ['--targets n’est admis qu’en recette (--config) : une publication officielle couvre toutes les cibles'] };
  const targets = String(list).split(',').map((t) => t.trim()).filter(Boolean);
  const unknown = targets.filter((t) => !FILE.has(t));
  return { targets, problems: unknown.map((t) => `--targets : cible inconnue ${t}`) };
}

/** Notes de version trilingues : titres « Français », « English », « Español » seuls sur leur ligne, dans cet ordre,
 *  chacun suivi d'au moins une ligne de texte ; rien avant le premier titre. */
export function checkNotes(text) {
  const errors = [];
  if (typeof text !== 'string' || !text.trim()) return ['notes de version vides'];
  const lines = text.split(/\r?\n/);
  const at = NOTE_LANGS.map((l) => lines.findIndex((x) => x.trim() === l));
  NOTE_LANGS.forEach((l, i) => {
    if (at[i] < 0) errors.push(`notes de version : section « ${l} » absente`);
    else if (lines.filter((x) => x.trim() === l).length > 1) errors.push(`notes de version : section « ${l} » en double`);
  });
  if (errors.length) return errors;
  if (!(at[0] < at[1] && at[1] < at[2])) return ['notes de version : sections attendues dans l’ordre Français, English, Español'];
  if (lines.slice(0, at[0]).some((x) => x.trim())) errors.push('notes de version : texte avant la section « Français »');
  NOTE_LANGS.forEach((l, i) => {
    const body = lines.slice(at[i] + 1, i < 2 ? at[i + 1] : lines.length);
    if (!body.some((x) => x.trim())) errors.push(`notes de version : section « ${l} » sans texte`);
  });
  return errors;
}

// --- validation ------------------------------------------------------------------------------------------------
/** Valide un manifeste contre les fichiers d'une version ; renvoie les erreurs (vide si tout est cohérent).
 *  endpoint : adresse du manifeste (les fichiers doivent être sous <dossier>/<version>/ avec leur nom fixe).
 *  targets : cibles exigées (toutes présentes, aucune autre) ; notesRequired : notes trilingues obligatoires. */
export function validate(manifest, { dir, endpoint, pubkey, expectVersion, targets, notesRequired = false, allowHttp = false }) {
  const errors = [];
  const notes = [];
  const err = (m) => errors.push(m);
  if (typeof manifest !== 'object' || !manifest) return { errors: ['manifeste : objet JSON attendu'], notes };
  const v = manifest.version;
  if (typeof v !== 'string' || !SEMVER.test(v)) err(`version : « ${v} » n'est pas une version SemVer (sans « v »)`);
  if (expectVersion && v !== expectVersion) err(`version : ${v} annoncée, ${expectVersion} attendue`);
  if (manifest.pub_date !== undefined && (typeof manifest.pub_date !== 'string' || !RFC3339.test(manifest.pub_date) || isNaN(Date.parse(manifest.pub_date))))
    err(`pub_date : « ${manifest.pub_date} » n'est pas une date RFC 3339`);
  if (manifest.notes !== undefined && typeof manifest.notes !== 'string') err('notes : texte attendu');
  else if (manifest.notes !== undefined || notesRequired) checkNotes(manifest.notes).forEach(err);
  const platforms = manifest.platforms;
  if (!platforms || typeof platforms !== 'object' || !Object.keys(platforms).length) err('platforms : aucune cible');
  for (const t of targets ?? []) if (!platforms?.[t]) err(`${t} : cible exigée absente du manifeste`);
  const sigByFile = new Map();
  for (const [target, entry] of Object.entries(platforms ?? {})) {
    if (!FILE.has(target)) err(`${target} : cible non distribuée par Fontshift`);
    else if (targets && !targets.includes(target)) err(`${target} : cible non demandée pour ce lot`);
    if (!entry || typeof entry.url !== 'string' || typeof entry.signature !== 'string' || !entry.signature.trim()) {
      err(`${target} : url et signature obligatoires (le programme rejette tout le manifeste sinon)`);
      continue;
    }
    let url;
    try {
      url = new URL(entry.url);
    } catch {
      err(`${target} : adresse invalide « ${entry.url} »`);
      continue;
    }
    if (url.protocol !== 'https:' && !allowHttp) err(`${target} : adresse non HTTPS ${url.href}`);
    if (endpoint && FILE.has(target) && typeof v === 'string' && url.href !== urlFor(endpoint, v, target))
      err(`${target} : adresse ${url.href}, attendue ${urlFor(endpoint, v, target)} (dossier de la version, nom fixe)`);
    const file = decodeURIComponent(basename(url.pathname));
    const path = join(dir, file);
    if (!existsSync(path)) {
      err(`${target} : fichier absent ${path}`);
      continue;
    }
    if (sigByFile.has(file) && sigByFile.get(file) !== entry.signature) err(`${target} : signature différente pour le même fichier ${file}`);
    sigByFile.set(file, entry.signature);
    let r;
    try {
      r = verifySignature(readFileSync(path), entry.signature, pubkey);
    } catch (e) {
      err(`${target} : ${e.message}`);
      continue;
    }
    if (!r.ok) err(`${target} : ${r.reason} (${file})`);
    else if (r.version === null) err(`${target} : signature sans version (requireSignedVersion la refusera)`);
    else if (r.version !== v) err(`${target} : signée pour la version ${r.version}, annoncée ${v}`);
    else if (r.file && r.file !== file) notes.push(`${target} : ${file}, signature valide (signé sous le nom ${r.file}, clé ${keyIdHex(r.keyId)}, version ${r.version})`);
    else notes.push(`${target} : ${file}, signature valide (clé ${keyIdHex(r.keyId)}, version ${r.version})`);
  }
  return { errors, notes };
}

// --- ligne de commande ---------------------------------------------------------------------------------------
function args(argv) {
  const o = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i].startsWith('--')) {
      const k = argv[i].slice(2);
      o[k] = argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[++i] : true;
    } else o._.push(argv[i]);
  }
  return o;
}
const fail = (lines, tail) => {
  lines.forEach((e) => console.error('ERREUR ' + e));
  if (tail) console.error(tail);
  return 1;
};

function generate(o) {
  const cfg = settings(o.config);
  const req = requiredTargets(cfg.mode, o.targets);
  const problems = [...cfg.problems, ...req.problems];
  if (!SEMVER.test(cfg.version ?? '')) problems.push(`version « ${cfg.version} » : SemVer attendu`);
  if (!o.dir || !o.sigs || !o.publish) problems.push('--dir, --sigs et --publish sont obligatoires');
  const notesFile = o['notes-file'];
  let notesText;
  if (notesFile === undefined || notesFile === true) {
    if (cfg.mode === 'publication') problems.push('--notes-file obligatoire pour une publication (notes-de-version/<version>.txt)');
  } else if (!existsSync(notesFile)) problems.push(`notes de version introuvables : ${notesFile}`);
  else {
    notesText = readFileSync(notesFile, 'utf8').trim();
    problems.push(...checkNotes(notesText));
  }
  if (problems.length) return fail(problems, 'latest.json non créé.');

  // Toutes les cibles exigées : installeur et signature présents, sinon refus (aucun lot partiel silencieux).
  const missing = [];
  const platforms = {};
  for (const target of req.targets) {
    const file = FILE.get(target);
    const art = join(o.dir, file);
    const sig = join(o.sigs, file + '.sig');
    if (!existsSync(art)) missing.push(`${target} : installeur absent ${art}`);
    if (!existsSync(sig)) missing.push(`${target} : signature absente ${sig}`);
    if (existsSync(art) && existsSync(sig)) platforms[target] = { signature: readFileSync(sig, 'utf8').trim(), url: urlFor(cfg.endpoint, cfg.version, target) };
  }
  if (missing.length) return fail(missing, `latest.json non créé : ${missing.length} élément(s) manquant(s) pour ${req.targets.length} cibles exigées.`);

  const manifest = { version: cfg.version };
  if (notesText !== undefined) manifest.notes = notesText;
  manifest.pub_date = o.date ?? new Date().toISOString().replace(/\.\d{3}Z$/, 'Z');
  manifest.platforms = platforms;
  const opts = { endpoint: cfg.endpoint, pubkey: cfg.pubkey, expectVersion: cfg.version, targets: req.targets, notesRequired: cfg.mode === 'publication' };
  // Validation sur les fichiers d'origine avant d'écrire quoi que ce soit.
  const before = validate(manifest, { ...opts, dir: o.dir });
  if (before.errors.length) return fail(before.errors, 'latest.json non créé.');

  const versionDir = join(o.publish, cfg.version);
  if (existsSync(versionDir) && readdirSync(versionDir).length) return fail([`${versionDir} existe déjà et n'est pas vide`], 'latest.json non créé.');
  mkdirSync(versionDir, { recursive: true });
  for (const file of new Set(req.targets.map((t) => FILE.get(t)))) copyFileSync(join(o.dir, file), join(versionDir, file));
  // Contrôle final sur l'arborescence publiée, puis le manifeste en dernier.
  const after = validate(manifest, { ...opts, dir: versionDir });
  if (after.errors.length) return fail(after.errors, 'latest.json non créé.');
  after.notes.forEach((n) => console.log('  ' + n));
  const out = join(o.publish, 'latest.json');
  writeFileSync(out, JSON.stringify(manifest, null, 2) + '\n');
  console.log(`${out} : ${cfg.mode}, version ${cfg.version}, ${Object.keys(platforms).length} cibles, fichiers dans ${baseFor(cfg.endpoint, cfg.version)}`);
  return 0;
}

function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  const o = args(rest);
  if (cmd === 'keyid') {
    const src = o._[0];
    const text = src && existsSync(src) ? readFileSync(src, 'utf8') : src ?? conf.plugins?.updater?.pubkey;
    const decoded = b64text(text);
    const id = /^trusted comment: /m.test(decoded) ? parseSignature(text).keyId : parsePubkey(text).keyId;
    console.log(keyIdHex(id));
    return 0;
  }
  if (cmd === 'generate') return generate(o);
  if (cmd === 'verify') {
    const [art, sigPath] = o._;
    if (!art || !sigPath) return fail(['usage : verify <artefact> <artefact.sig> [--config <configuration de recette>]']);
    const cfg = settings(o.config);
    let r;
    try {
      r = verifySignature(readFileSync(art), readFileSync(sigPath, 'utf8'), cfg.pubkey);
    } catch (e) {
      return fail([e.message]);
    }
    console.log(`clé publique configurée (${cfg.mode}) : ${keyIdHex(parsePubkey(cfg.pubkey).keyId)}`);
    console.log(`signature : clé ${keyIdHex(r.keyId)}, version ${r.version ?? '(aucune)'}, fichier ${r.file ?? '(non indiqué)'}`);
    if (!r.ok) return fail([r.reason]);
    console.log(`${basename(art)} : signature valide pour la clé publique configurée`);
    return 0;
  }
  if (cmd === 'validate') {
    const file = o._[0] ?? 'latest.json';
    let manifest;
    try {
      manifest = JSON.parse(readFileSync(file, 'utf8'));
    } catch (e) {
      return fail([`${file} : JSON illisible (${e.message})`]);
    }
    const cfg = settings(o.config);
    const req = requiredTargets(cfg.mode, o.targets);
    const problems = [...cfg.problems, ...req.problems];
    if (problems.length) return fail(problems);
    const dir = o.dir ?? join(dirname(file), String(manifest.version));
    const { errors, notes } = validate(manifest, {
      dir,
      endpoint: cfg.endpoint,
      pubkey: cfg.pubkey,
      expectVersion: cfg.version,
      targets: req.targets,
      notesRequired: cfg.mode === 'publication',
      allowHttp: !!o['allow-http'] && cfg.mode === 'recette',
    });
    notes.forEach((n) => console.log('  ' + n));
    errors.forEach((e) => console.error('ERREUR ' + e));
    console.log(errors.length ? `${file} : ${errors.length} erreur(s)` : `${file} : valide (${cfg.mode}, ${Object.keys(manifest.platforms).length} cibles)`);
    return errors.length ? 1 : 0;
  }
  console.error('usage : generate | validate | verify | keyid (voir l’en-tête du script)');
  return 2;
}

// Lancement direct (« node scripts/updater-manifest.mjs … ») plutôt qu'import : l'adresse du module est comparée à
// celle du script lancé, convertie par pathToFileURL (lettre de lecteur et barres obliques inverses sous Windows,
// espaces et caractères non ASCII encodés), avec ou sans résolution des liens symboliques comme pour le module
// principal de Node. Importé par un autre module, le script n'exécute rien.
function lanceDirectement() {
  if (!process.argv[1]) return false;
  try {
    return [process.argv[1], realpathSync(process.argv[1])].some((p) => import.meta.url === pathToFileURL(p).href);
  } catch {
    return false;
  }
}

if (lanceDirectement()) process.exit(main());
