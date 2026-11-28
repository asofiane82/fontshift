//! Mises à jour (lot 5), avec le programme de mise à jour officiel de Tauri 2 (`tauri-plugin-updater`).
//!
//! L'état est tenu ici, une seule fois pour toute l'application : la fenêtre principale et les Réglages lisent le
//! même état et reçoivent chaque changement (évènement `updater:state`). Une seule recherche ou installation à la
//! fois ; la vérification automatique n'a lieu qu'une fois par session ; rien n'est installé ni redémarré sans un
//! geste de l'utilisateur.
//!
//! Conversion, installation et redémarrage s'excluent : la fenêtre principale réserve chaque conversion ici avant de
//! la lancer (`conversion_begin`) et la libère à la fin (`conversion_end`). Réservation, début de l'installation et
//! engagement du redémarrage sont décidés sous le même verrou : aucune conversion ne démarre pendant une
//! installation ou après l'engagement du redémarrage, aucune installation ni aucun redémarrage pendant une
//! conversion. Les réservations d'une fenêtre fermée ou rechargée sont libérées.
//!
//! Sécurité : adresse en HTTPS (refus du programme de mise à jour sinon, hors compilation de développement),
//! signature minisign vérifiée avant toute installation avec la clé publique de `tauri.conf.json`, version signée
//! exigée (`requireSignedVersion`), aucune rétrogradation (version annoncée strictement plus récente), aucun
//! en-tête ni paramètre ajouté aux requêtes (pas de télémétrie).

use std::sync::Mutex;
use std::time::{Duration, Instant};

use serde::Serialize;
use tauri::{AppHandle, Emitter, Manager, Runtime};
use tauri_plugin_updater::{Error as UpdError, Update, Updater, UpdaterExt};

/// Évènement envoyé à toutes les fenêtres à chaque changement d'état.
pub const EVENT: &str = "updater:state";

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub enum Phase {
    /// Rien en cours (aucune recherche faite, ou recherche automatique sans résultat).
    Idle,
    Checking,
    /// Recherche demandée par l'utilisateur : déjà la dernière version.
    UpToDate,
    Available,
    Downloading,
    /// Téléchargée et signature vérifiée ; en attente de l'installation (Windows, ou conversion en cours).
    Downloaded,
    Installing,
    /// Installée (macOS, Linux) : la nouvelle version démarrera au prochain lancement.
    Installed,
    Error,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub enum Stage {
    Check,
    Download,
    Install,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub enum ErrorCode {
    /// Pas de connexion, serveur injoignable ou délai dépassé.
    Offline,
    /// Adresse ou fichier indisponible (réponse HTTP en erreur).
    Unavailable,
    /// Manifeste illisible ou incomplet, version invalide.
    Invalid,
    /// Aucune mise à jour publiée pour ce système, cette architecture ou ce format d'installation.
    Platform,
    /// Signature absente, invalide, d'une autre clé, ou version signée différente de la version annoncée.
    Signature,
    /// Téléchargement interrompu.
    Download,
    /// Installation impossible (droits, emplacement, paquet).
    Install,
    /// Autorisation d'administrateur refusée ou annulée (paquets .deb, .rpm).
    Auth,
    /// Adresse non sécurisée refusée.
    Insecure,
    Unknown,
}

/// État transmis à l'interface.
#[derive(Clone, Debug, PartialEq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Snapshot {
    /// Une adresse de mise à jour est configurée et ce système est pris en charge.
    pub enabled: bool,
    pub phase: Phase,
    /// Version installée.
    pub current: String,
    /// Version proposée.
    pub version: Option<String>,
    /// Date de publication (secondes Unix).
    pub date: Option<i64>,
    pub notes: Option<String>,
    pub downloaded: u64,
    /// Taille annoncée par le serveur (inconnue : progression indéterminée).
    pub total: Option<u64>,
    pub error: Option<ErrorCode>,
    pub error_stage: Option<Stage>,
    /// La dernière recherche a été demandée par l'utilisateur.
    pub manual: bool,
    /// « Plus tard » choisi pour cette version pendant la session.
    pub dismissed: bool,
    /// Conversion en cours (au moins une réservation).
    pub busy: bool,
    /// "macos", "windows" ou "linux" : déroulé de l'installation propre à chaque système.
    pub os: &'static str,
    /// Compilation de développement en mode essai : installation et redémarrage simulés.
    pub simulated: bool,
}

struct Inner {
    snap: Snapshot,
    locks: Locks,
    update: Option<Update>,
    bytes: Option<Vec<u8>>,
    auto_done: bool,
    dismissed_version: Option<String>,
    last_emit: Option<Instant>,
}

/// Réservations des opérations incompatibles : conversions en cours (jeton, fenêtre) et redémarrage engagé. Toujours
/// lues et modifiées sous le verrou de l'état, avec la phase de la mise à jour.
#[derive(Default, Debug)]
pub struct Locks {
    conversions: Vec<(u64, String)>,
    next: u64,
    restarting: bool,
}

/// Motif d'une conversion refusée.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub enum Refusal {
    /// Installation d'une mise à jour en cours.
    Installing,
    /// Redémarrage sur la nouvelle version engagé.
    Restarting,
}

/// Réponse à une demande de conversion : jeton à rendre à la fin, ou refus.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Reservation {
    pub token: Option<u64>,
    pub refused: Option<Refusal>,
}

pub struct Updates(Mutex<Inner>);

impl Updates {
    pub fn new<R: Runtime>(app: &AppHandle<R>) -> Self {
        let enabled = build(app).is_ok();
        Updates(Mutex::new(Inner {
            snap: Snapshot {
                enabled,
                phase: Phase::Idle,
                current: app.package_info().version.to_string(),
                version: None,
                date: None,
                notes: None,
                downloaded: 0,
                total: None,
                error: None,
                error_stage: None,
                manual: false,
                dismissed: false,
                busy: false,
                os: OS,
                simulated: simulated(),
            },
            locks: Locks::default(),
            update: None,
            bytes: None,
            auto_done: false,
            dismissed_version: None,
            last_emit: None,
        }))
    }
}

const OS: &str = if cfg!(target_os = "macos") {
    "macos"
} else if cfg!(windows) {
    "windows"
} else {
    "linux"
};

// ---------------------------------------------------------------------------------------------------------------
// Règles (fonctions pures, testées)

/// Recherche possible : programme configuré, aucune opération en cours ni mise à jour déjà téléchargée ; la
/// recherche automatique n'a lieu qu'une fois par session.
pub fn may_check(s: &Snapshot, manual: bool, auto_done: bool) -> bool {
    s.enabled
        && (manual || !auto_done)
        && !matches!(s.phase, Phase::Checking | Phase::Downloading | Phase::Downloaded | Phase::Installing | Phase::Installed)
}

/// Téléchargement possible : mise à jour proposée (ou téléchargement précédent en échec), aucune conversion en cours.
pub fn may_download(s: &Snapshot, has_update: bool) -> bool {
    has_update
        && !s.busy
        && (s.phase == Phase::Available || (s.phase == Phase::Error && s.error_stage == Some(Stage::Download)))
}

/// Après la vérification de la signature : installation immédiate sous macOS et Linux (l'application en cours n'est
/// pas touchée, le redémarrage reste au choix de l'utilisateur) ; attente sous Windows, où l'installeur ferme
/// l'application, et pendant une conversion.
pub fn after_download(os: &str, busy: bool) -> Phase {
    if os == "windows" || busy {
        Phase::Downloaded
    } else {
        Phase::Installing
    }
}

/// Installation possible : paquet téléchargé et vérifié, aucune conversion en cours. Après un échec d'installation,
/// un nouvel essai repart d'une recherche (le paquet n'est pas conservé).
pub fn may_apply(s: &Snapshot, has_bytes: bool) -> bool {
    has_bytes && !s.busy && s.phase == Phase::Downloaded
}

/// Redémarrage possible : nouvelle version installée, aucune conversion en cours.
pub fn may_restart(s: &Snapshot) -> bool {
    s.phase == Phase::Installed && !s.busy
}

/// Réserve une conversion pour une fenêtre : refusée pendant l'installation et une fois le redémarrage engagé.
pub fn reserve_conversion(s: &mut Snapshot, l: &mut Locks, window: &str) -> Result<u64, Refusal> {
    if l.restarting {
        return Err(Refusal::Restarting);
    }
    if s.phase == Phase::Installing {
        return Err(Refusal::Installing);
    }
    l.next += 1;
    l.conversions.push((l.next, window.to_owned()));
    s.busy = true;
    Ok(l.next)
}

/// Libère une conversion (jeton inconnu ou déjà rendu : sans effet). Renvoie vrai si l'état a changé.
pub fn release_conversion(s: &mut Snapshot, l: &mut Locks, token: u64) -> bool {
    let before = l.conversions.len();
    l.conversions.retain(|(t, _)| *t != token);
    s.busy = !l.conversions.is_empty();
    l.conversions.len() != before
}

/// Libère les conversions d'une fenêtre fermée ou rechargée (son code ne peut plus les rendre).
pub fn release_window(s: &mut Snapshot, l: &mut Locks, window: &str) -> bool {
    let before = l.conversions.len();
    l.conversions.retain(|(_, w)| w != window);
    s.busy = !l.conversions.is_empty();
    l.conversions.len() != before
}

/// Engage l'installation : paquet vérifié, aucune conversion réservée. La phase passe à `Installing` sous le même
/// verrou que les réservations de conversion.
pub fn reserve_install(s: &mut Snapshot, l: &Locks, has_bytes: bool) -> bool {
    if !may_apply(s, has_bytes) || !l.conversions.is_empty() || l.restarting {
        return false;
    }
    s.phase = Phase::Installing;
    s.error = None;
    s.error_stage = None;
    true
}

/// Engage le redémarrage : nouvelle version installée, aucune conversion réservée. Plus aucune conversion ne pourra
/// démarrer ensuite.
pub fn reserve_restart(s: &Snapshot, l: &mut Locks) -> bool {
    if !may_restart(s) || !l.conversions.is_empty() || l.restarting {
        return false;
    }
    l.restarting = true;
    true
}

/// Classe une erreur du programme de mise à jour pour un message clair à l'écran.
pub fn classify(stage: Stage, e: &UpdError) -> ErrorCode {
    use UpdError as E;
    match e {
        E::Reqwest(r) if r.is_connect() || r.is_timeout() => ErrorCode::Offline,
        E::Reqwest(r) if r.is_decode() && stage == Stage::Check => ErrorCode::Invalid,
        E::Reqwest(_) => match stage {
            Stage::Check => ErrorCode::Unavailable,
            _ => ErrorCode::Download,
        },
        E::ReleaseNotFound => ErrorCode::Unavailable,
        E::Network(_) => ErrorCode::Unavailable,
        E::Serialization(_) | E::Semver(_) | E::UrlParse(_) => ErrorCode::Invalid,
        E::TargetNotFound(_) | E::TargetsNotFound(_) | E::UnsupportedOs | E::UnsupportedArch => ErrorCode::Platform,
        E::Minisign(_)
        | E::Base64(_)
        | E::SignatureUtf8(_)
        | E::SignedVersionMismatch { .. }
        | E::MissingSignedVersion => ErrorCode::Signature,
        E::InsecureTransportProtocol => ErrorCode::Insecure,
        E::AuthenticationFailed => ErrorCode::Auth,
        _ => match stage {
            Stage::Install => ErrorCode::Install,
            Stage::Download => ErrorCode::Download,
            Stage::Check => ErrorCode::Unknown,
        },
    }
}

// ---------------------------------------------------------------------------------------------------------------
// Programme de mise à jour

/// Programme de mise à jour configuré par `tauri.conf.json` (adresse, clé publique, version signée exigée).
/// Compilation de développement seulement : adresse et clé de test par variables d'environnement, pour la recette
/// (`FONTSHIFT_UPDATER_ENDPOINT`, `FONTSHIFT_UPDATER_PUBKEY`) ; absentes des compilations de publication.
fn build<R: Runtime>(app: &AppHandle<R>) -> Result<Updater, UpdError> {
    #[allow(unused_mut)]
    let mut builder = app.updater_builder().timeout(Duration::from_secs(30));
    #[cfg(debug_assertions)]
    {
        if let Ok(url) = std::env::var("FONTSHIFT_UPDATER_ENDPOINT") {
            builder = builder.endpoints(vec![url.parse()?])?;
        }
        if let Ok(key) = std::env::var("FONTSHIFT_UPDATER_PUBKEY") {
            builder = builder.pubkey(key);
        }
    }
    builder.build()
}

/// Mode essai (compilation de développement, `FONTSHIFT_UPDATER_DRY_RUN`) : tout est réel jusqu'à la signature
/// vérifiée, puis installation et redémarrage sont simulés. Toujours faux dans une compilation de publication.
fn simulated() -> bool {
    cfg!(debug_assertions) && std::env::var_os("FONTSHIFT_UPDATER_DRY_RUN").is_some()
}

/// Mode essai : durée simulée de l'installation et du redémarrage, en millisecondes (valeur de
/// `FONTSHIFT_UPDATER_DRY_RUN`, 0 par défaut), pour vérifier les refus pendant ces opérations.
fn dry_run_delay() -> Duration {
    if !cfg!(debug_assertions) {
        return Duration::ZERO;
    }
    let ms = std::env::var("FONTSHIFT_UPDATER_DRY_RUN").ok().and_then(|v| v.trim().parse::<u64>().ok()).unwrap_or(0);
    Duration::from_millis(ms.min(30_000))
}

async fn pause(d: Duration) {
    if !d.is_zero() {
        let _ = tauri::async_runtime::spawn_blocking(move || std::thread::sleep(d)).await;
    }
}

fn emit<R: Runtime>(app: &AppHandle<R>, snap: &Snapshot) {
    let _ = app.emit(EVENT, snap.clone());
}

fn with<R: Runtime, T>(app: &AppHandle<R>, f: impl FnOnce(&mut Inner) -> T) -> T {
    let state = app.state::<Updates>();
    let mut inner = state.0.lock().unwrap_or_else(|e| e.into_inner());
    f(&mut inner)
}

fn set_dismissed(inner: &mut Inner) {
    inner.snap.dismissed = inner.snap.version.is_some() && inner.dismissed_version == inner.snap.version;
}

#[tauri::command]
pub fn updater_state(app: AppHandle) -> Snapshot {
    with(&app, |i| i.snap.clone())
}

/// Recherche une mise à jour. Automatique (`manual: false`) : une fois par session, échec silencieux.
#[tauri::command]
pub async fn updater_check(app: AppHandle, manual: bool) -> Snapshot {
    let go = with(&app, |i| {
        if !may_check(&i.snap, manual, i.auto_done) {
            return false;
        }
        if !manual {
            i.auto_done = true;
        }
        i.snap.phase = Phase::Checking;
        i.snap.manual = manual;
        i.snap.error = None;
        i.snap.error_stage = None;
        emit(&app, &i.snap);
        true
    });
    if !go {
        return updater_state(app);
    }
    let result = match build(&app) {
        Ok(updater) => updater.check().await,
        Err(e) => Err(e),
    };
    with(&app, |i| {
        i.bytes = None;
        i.snap.downloaded = 0;
        i.snap.total = None;
        match result {
            Ok(Some(update)) => {
                i.snap.phase = Phase::Available;
                i.snap.version = Some(update.version.clone());
                i.snap.date = update.date.map(|d| d.unix_timestamp());
                i.snap.notes = update.body.clone().filter(|n| !n.trim().is_empty());
                i.update = Some(update);
            }
            Ok(None) => {
                i.snap.phase = if manual { Phase::UpToDate } else { Phase::Idle };
                i.snap.version = None;
                i.snap.date = None;
                i.snap.notes = None;
                i.update = None;
            }
            Err(e) => {
                eprintln!("mises à jour : recherche impossible : {e}");
                i.update = None;
                i.snap.version = None;
                i.snap.date = None;
                i.snap.notes = None;
                if manual {
                    i.snap.phase = Phase::Error;
                    i.snap.error = Some(classify(Stage::Check, &e));
                    i.snap.error_stage = Some(Stage::Check);
                } else {
                    i.snap.phase = Phase::Idle;
                }
            }
        }
        set_dismissed(i);
        emit(&app, &i.snap);
        i.snap.clone()
    })
}

/// Télécharge la mise à jour proposée et vérifie sa signature, puis l'installe quand c'est possible (voir
/// `after_download`). Progression réelle (taille connue) ou indéterminée.
#[tauri::command]
pub async fn updater_install(app: AppHandle) -> Snapshot {
    let update = with(&app, |i| {
        if !may_download(&i.snap, i.update.is_some()) {
            return None;
        }
        i.snap.phase = Phase::Downloading;
        // L'utilisateur a choisi de mettre à jour : un « Plus tard » précédent ne masque plus la suite (progression,
        // installation, échec).
        i.dismissed_version = None;
        set_dismissed(i);
        i.snap.downloaded = 0;
        i.snap.total = None;
        i.snap.error = None;
        i.snap.error_stage = None;
        emit(&app, &i.snap);
        i.update.clone()
    });
    let Some(update) = update else {
        return updater_state(app);
    };
    let progress = app.clone();
    let result = update
        .download(
            move |chunk, total| {
                with(&progress, |i| {
                    i.snap.downloaded += chunk as u64;
                    i.snap.total = total;
                    let due = i.last_emit.map_or(true, |t| t.elapsed() >= Duration::from_millis(120));
                    if due || total == Some(i.snap.downloaded) {
                        i.last_emit = Some(Instant::now());
                        emit(&progress, &i.snap);
                    }
                })
            },
            || {},
        )
        .await;
    // Fin du téléchargement : installation engagée sous le même verrou que les réservations de conversion (macOS,
    // Linux, aucune conversion réservée), sinon attente d'un geste (Windows, conversion en cours).
    let job = with(&app, |i| match result {
        Ok(bytes) => {
            i.bytes = Some(bytes);
            i.snap.phase = Phase::Downloaded;
            let job = if after_download(i.snap.os, i.snap.busy) == Phase::Installing { begin_install(i) } else { None };
            emit(&app, &i.snap);
            job
        }
        Err(e) => {
            eprintln!("mises à jour : téléchargement refusé : {e}");
            i.snap.phase = Phase::Error;
            i.snap.error = Some(classify(Stage::Download, &e));
            i.snap.error_stage = Some(Stage::Download);
            emit(&app, &i.snap);
            None
        }
    });
    match job {
        Some(job) => install(app, job).await,
        None => updater_state(app),
    }
}

type Job = (Update, Vec<u8>, bool);

/// Engage l'installation (sous le verrou) et prend le paquet vérifié.
fn begin_install(i: &mut Inner) -> Option<Job> {
    if i.update.is_none() || !reserve_install(&mut i.snap, &i.locks, i.bytes.is_some()) {
        return None;
    }
    Some((i.update.clone()?, i.bytes.take()?, i.snap.simulated))
}

/// Installe la mise à jour téléchargée. Windows : l'installeur ferme Fontshift puis le relance.
#[tauri::command]
pub async fn updater_apply(app: AppHandle) -> Snapshot {
    apply(app).await
}

async fn apply(app: AppHandle) -> Snapshot {
    let job = with(&app, |i| {
        let job = begin_install(i);
        if job.is_some() {
            emit(&app, &i.snap);
        }
        job
    });
    match job {
        Some(job) => install(app, job).await,
        None => updater_state(app),
    }
}

async fn install(app: AppHandle, (update, bytes, simulated): Job) -> Snapshot {
    // Installation : la signature est vérifiée de nouveau, puis l'application est remplacée (opérations de fichiers,
    // hors de la boucle asynchrone). Mode essai : vérification seule, après la durée simulée.
    let result: Result<(), UpdError> = if simulated {
        pause(dry_run_delay()).await;
        update.verify(&bytes)
    } else {
        match tauri::async_runtime::spawn_blocking(move || update.install(&bytes)).await {
            Ok(r) => r,
            Err(e) => Err(UpdError::Io(std::io::Error::other(e.to_string()))),
        }
    };
    with(&app, |i| {
        match result {
            Ok(_) => {
                i.snap.phase = Phase::Installed;
                i.bytes = None;
            }
            Err(e) => {
                eprintln!("mises à jour : installation impossible : {e}");
                i.snap.phase = Phase::Error;
                i.snap.error = Some(classify(Stage::Install, &e));
                i.snap.error_stage = Some(Stage::Install);
            }
        }
        emit(&app, &i.snap);
        i.snap.clone()
    })
}

/// Redémarre sur la nouvelle version (macOS, Linux), à la demande de l'utilisateur et hors conversion. Une fois le
/// redémarrage engagé, plus aucune conversion ne démarre. Mode essai : redémarrage simulé (durée simulée, puis
/// réservation rendue).
#[tauri::command]
pub async fn updater_restart(app: AppHandle) -> Snapshot {
    let (ok, simulated) = with(&app, |i| (reserve_restart(&i.snap, &mut i.locks), i.snap.simulated));
    if !ok {
        return updater_state(app);
    }
    if simulated {
        pause(dry_run_delay()).await;
        with(&app, |i| i.locks.restarting = false);
        return updater_state(app);
    }
    app.restart()
}

/// « Plus tard » : la proposition ne revient pas d'elle-même pendant la session (elle reste dans les Réglages).
#[tauri::command]
pub fn updater_dismiss(app: AppHandle) -> Snapshot {
    with(&app, |i| {
        i.dismissed_version = i.snap.version.clone();
        set_dismissed(i);
        emit(&app, &i.snap);
        i.snap.clone()
    })
}

/// Réserve une conversion avant son lancement : refusée pendant l'installation d'une mise à jour et une fois le
/// redémarrage engagé. Le jeton est rendu par `conversion_end`, ou libéré si la fenêtre est fermée ou rechargée.
#[tauri::command]
pub fn conversion_begin(app: AppHandle, webview: tauri::Webview) -> Reservation {
    with(&app, |i| {
        let was = i.snap.busy;
        let r = reserve_conversion(&mut i.snap, &mut i.locks, webview.label());
        if i.snap.busy != was {
            emit(&app, &i.snap);
        }
        match r {
            Ok(token) => Reservation { token: Some(token), refused: None },
            Err(why) => Reservation { token: None, refused: Some(why) },
        }
    })
}

/// Fin d'une conversion (réussie, en erreur ou interrompue).
#[tauri::command]
pub fn conversion_end(app: AppHandle, token: u64) -> Snapshot {
    with(&app, |i| {
        if release_conversion(&mut i.snap, &mut i.locks, token) {
            emit(&app, &i.snap);
        }
        i.snap.clone()
    })
}

/// Conversion en cours (au moins une réservation) : la fermeture de la fenêtre principale et la sortie de
/// l'application demandent une confirmation (voir menu.rs).
pub fn converting<R: Runtime>(app: &AppHandle<R>) -> bool {
    app.try_state::<Updates>().is_some() && with(app, |i| !i.locks.conversions.is_empty())
}

/// Fenêtre fermée ou page rechargée : ses conversions ne peuvent plus être rendues, elles sont libérées.
pub fn window_gone<R: Runtime>(app: &AppHandle<R>, window: &str) {
    if app.try_state::<Updates>().is_none() {
        return;
    }
    with(app, |i| {
        if release_window(&mut i.snap, &mut i.locks, window) {
            emit(app, &i.snap);
        }
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    fn snap(phase: Phase) -> Snapshot {
        Snapshot {
            enabled: true,
            phase,
            current: "1.6.0".into(),
            version: Some("1.6.1".into()),
            date: None,
            notes: None,
            downloaded: 0,
            total: None,
            error: None,
            error_stage: None,
            manual: false,
            dismissed: false,
            busy: false,
            os: "macos",
            simulated: false,
        }
    }

    #[test]
    fn automatic_check_once_per_session_and_never_concurrent() {
        let idle = snap(Phase::Idle);
        assert!(may_check(&idle, false, false));
        assert!(!may_check(&idle, false, true), "une seule vérification automatique par session");
        assert!(may_check(&idle, true, true), "la recherche manuelle reste possible");
        for busy in [Phase::Checking, Phase::Downloading, Phase::Downloaded, Phase::Installing, Phase::Installed] {
            assert!(!may_check(&snap(busy), true, false), "{busy:?} : pas de recherche concurrente");
        }
        let mut off = idle.clone();
        off.enabled = false;
        assert!(!may_check(&off, true, false), "aucune adresse configurée");
    }

    #[test]
    fn download_needs_an_update_and_no_conversion() {
        assert!(may_download(&snap(Phase::Available), true));
        assert!(!may_download(&snap(Phase::Available), false));
        assert!(!may_download(&snap(Phase::Downloading), true), "pas de téléchargement concurrent");
        let mut busy = snap(Phase::Available);
        busy.busy = true;
        assert!(!may_download(&busy, true), "conversion en cours");
        let mut failed = snap(Phase::Error);
        failed.error_stage = Some(Stage::Download);
        assert!(may_download(&failed, true), "nouvel essai après un téléchargement interrompu");
        failed.error_stage = Some(Stage::Check);
        assert!(!may_download(&failed, true));
    }

    #[test]
    fn install_waits_for_consent_on_windows_and_for_the_end_of_a_conversion() {
        assert_eq!(after_download("macos", false), Phase::Installing);
        assert_eq!(after_download("linux", false), Phase::Installing);
        assert_eq!(after_download("windows", false), Phase::Downloaded);
        assert_eq!(after_download("macos", true), Phase::Downloaded);
        assert!(may_apply(&snap(Phase::Downloaded), true));
        assert!(!may_apply(&snap(Phase::Downloaded), false));
        let mut busy = snap(Phase::Downloaded);
        busy.busy = true;
        assert!(!may_apply(&busy, true));
        assert!(!may_apply(&snap(Phase::Installing), true), "pas d'installation concurrente");
    }

    #[test]
    fn restart_only_after_install_and_outside_a_conversion() {
        assert!(may_restart(&snap(Phase::Installed)));
        assert!(!may_restart(&snap(Phase::Downloaded)));
        let mut busy = snap(Phase::Installed);
        busy.busy = true;
        assert!(!may_restart(&busy));
    }

    #[test]
    fn conversion_install_and_restart_exclude_each_other() {
        let mut l = Locks::default();
        // Installation en cours : conversion refusée.
        let mut s = snap(Phase::Installing);
        assert_eq!(reserve_conversion(&mut s, &mut l, "main"), Err(Refusal::Installing));
        assert!(!s.busy);
        // Téléchargement en cours : la conversion démarre, l'installation attend ensuite sa fin.
        let mut s = snap(Phase::Downloading);
        let t = reserve_conversion(&mut s, &mut l, "main").unwrap();
        assert!(s.busy);
        s.phase = Phase::Downloaded;
        assert_eq!(after_download("linux", s.busy), Phase::Downloaded);
        assert!(!reserve_install(&mut s, &l, true), "conversion réservée : pas d'installation");
        assert_eq!(s.phase, Phase::Downloaded);
        assert!(release_conversion(&mut s, &mut l, t));
        assert!(!release_conversion(&mut s, &mut l, t), "jeton déjà rendu : sans effet");
        assert!(!s.busy);
        assert!(reserve_install(&mut s, &l, true));
        assert_eq!(s.phase, Phase::Installing);
        assert_eq!(reserve_conversion(&mut s, &mut l, "main"), Err(Refusal::Installing));
        // Installée : conversion possible, redémarrage refusé tant qu'elle dure.
        s.phase = Phase::Installed;
        let t = reserve_conversion(&mut s, &mut l, "main").unwrap();
        assert!(!reserve_restart(&s, &mut l));
        release_conversion(&mut s, &mut l, t);
        assert!(reserve_restart(&s, &mut l));
        assert!(!reserve_restart(&s, &mut l), "un seul redémarrage");
        assert_eq!(reserve_conversion(&mut s, &mut l, "main"), Err(Refusal::Restarting));
    }

    #[test]
    fn a_closed_or_reloaded_window_releases_its_conversions() {
        let mut l = Locks::default();
        let mut s = snap(Phase::Downloaded);
        reserve_conversion(&mut s, &mut l, "main").unwrap();
        reserve_conversion(&mut s, &mut l, "main").unwrap();
        assert!(!release_window(&mut s, &mut l, "settings"));
        assert!(s.busy);
        assert!(release_window(&mut s, &mut l, "main"));
        assert!(!s.busy);
        assert!(reserve_install(&mut s, &l, true));
    }

    /// Demandes simultanées depuis plusieurs fils (comme les deux fenêtres) : après chaque opération, jamais de
    /// conversion réservée pendant une installation ni après l'engagement du redémarrage.
    #[test]
    fn simultaneous_requests_never_overlap() {
        use std::sync::{Arc, Barrier};
        let shared = Arc::new(Mutex::new((snap(Phase::Downloaded), Locks::default())));
        let barrier = Arc::new(Barrier::new(4));
        let handles: Vec<_> = (0..4u64)
            .map(|who| {
                let shared = Arc::clone(&shared);
                let barrier = Arc::clone(&barrier);
                std::thread::spawn(move || {
                    barrier.wait();
                    let mut mine: Vec<u64> = Vec::new();
                    let mut seed = who.wrapping_mul(0x9E37_79B9_7F4A_7C15) | 1;
                    for _ in 0..5_000 {
                        seed ^= seed << 13;
                        seed ^= seed >> 7;
                        seed ^= seed << 17;
                        let mut g = shared.lock().unwrap();
                        let (s, l) = &mut *g;
                        match seed % 6 {
                            0 | 1 => {
                                if let Ok(t) = reserve_conversion(s, l, if who % 2 == 0 { "main" } else { "settings" }) {
                                    mine.push(t);
                                }
                            }
                            2 => {
                                if let Some(t) = mine.pop() {
                                    release_conversion(s, l, t);
                                }
                            }
                            3 => {
                                reserve_install(s, l, true);
                            }
                            4 => {
                                // Installation terminée, puis nouvelle version proposée et téléchargée.
                                s.phase = match s.phase {
                                    Phase::Installing => Phase::Installed,
                                    Phase::Installed if !l.restarting => Phase::Downloaded,
                                    p => p,
                                };
                            }
                            _ => {
                                if !reserve_restart(s, l) {
                                    l.restarting = false; // redémarrage simulé terminé
                                }
                            }
                        }
                        assert_eq!(s.busy, !l.conversions.is_empty());
                        assert!(!(s.phase == Phase::Installing && s.busy), "conversion pendant l'installation");
                        assert!(!(l.restarting && s.busy), "conversion après l'engagement du redémarrage");
                    }
                })
            })
            .collect();
        for h in handles {
            h.join().unwrap();
        }
    }

    #[test]
    fn errors_are_classified_for_the_interface() {
        assert_eq!(classify(Stage::Check, &UpdError::ReleaseNotFound), ErrorCode::Unavailable);
        assert_eq!(classify(Stage::Check, &UpdError::TargetNotFound("linux-x86_64".into())), ErrorCode::Platform);
        assert_eq!(classify(Stage::Check, &UpdError::TargetsNotFound(vec![])), ErrorCode::Platform);
        assert_eq!(classify(Stage::Check, &UpdError::InsecureTransportProtocol), ErrorCode::Insecure);
        let json: UpdError = serde_json::from_str::<serde_json::Value>("{").unwrap_err().into();
        assert_eq!(classify(Stage::Check, &json), ErrorCode::Invalid);
        assert_eq!(classify(Stage::Download, &UpdError::Network("404".into())), ErrorCode::Unavailable);
        assert_eq!(classify(Stage::Download, &UpdError::MissingSignedVersion), ErrorCode::Signature);
        let mismatch = UpdError::SignedVersionMismatch { signed: "1.6.0".into(), announced: "9.9.9".into() };
        assert_eq!(classify(Stage::Download, &mismatch), ErrorCode::Signature);
        assert_eq!(classify(Stage::Install, &UpdError::AuthenticationFailed), ErrorCode::Auth);
        assert_eq!(classify(Stage::Install, &UpdError::Io(std::io::Error::other("x"))), ErrorCode::Install);
        assert_eq!(classify(Stage::Install, &UpdError::InvalidUpdaterFormat), ErrorCode::Install);
    }
}
