//! Menus natifs et fenêtre Réglages.
//!
//! Les libellés viennent de l'interface (traductions FR, EN et ES de l'application) : la fenêtre principale
//! les envoie au démarrage et à chaque changement de langue, puis l'état réel des actions (conversion
//! possible ou non). Les raccourcis sont ceux des menus : ils ne fonctionnent que lorsque Fontshift est au
//! premier plan et ne sont jamais enregistrés comme raccourcis globaux du système. Sous Windows, la vue WebView2
//! garde les frappes : quand elle a le focus, les raccourcis des menus ne se déclenchent pas, et le gestionnaire
//! clavier de l'interface (`src/MainWindow.svelte`) les prend en charge, en complément des menus natifs (D-W1-7).
//!
//! - macOS : barre de menus de l'application (Fontshift, Fichier, Édition, Présentation, Fenêtre, Aide),
//!   avec les éléments natifs d'Apple pour l'édition de texte et la gestion des fenêtres.
//! - Windows et Linux : barre de menus de la fenêtre principale seulement (Fichier, Affichage, Aide) ; pas de
//!   menu Édition, la vue web gère elle-même couper, copier, coller et annuler dans les champs.
//!
//! Sortie et fermeture pendant une conversion : « Quitter » (Cmd+Q sous macOS, Ctrl+Q sous Linux, menu Fichier sous
//! Windows) est un élément propre à l'application, et non l'élément natif (qui quitte sans pouvoir être retenu :
//! `terminate:` sous macOS, `PostQuitMessage` sous Windows) ; avec la fermeture de la fenêtre principale (bouton,
//! Cmd+W, Alt+F4), il demande une confirmation native tant qu'une conversion est réservée (`updates::converting`).
//! « Continuer la conversion » est l'action par défaut : Entrée et Échap n'interrompent jamais la conversion.
//! macOS : fermer la fenêtre principale la masque sans quitter (Fontshift reste dans le Dock et Cmd+Tab, session
//! conservée) ; un clic sur l'icône du Dock la réaffiche (`show_main`). Windows et Linux : la fenêtre est détruite.
//! Limite (macOS, sans refonte prévue) : « Quitter » du menu du Dock, la fermeture de session, l'arrêt et le
//! redémarrage passent par `terminate:` et ne sont pas retenus ; la conversion s'interrompt alors sans
//! confirmation (fichiers déjà enregistrés conservés, les autres non créés, comme après « Quitter » confirmé).

use std::collections::HashMap;
use std::sync::Mutex;

use tauri::menu::{Menu, MenuEvent, MenuItem, PredefinedMenuItem, Submenu};
use tauri::{AppHandle, Emitter, Manager, WebviewUrl, WebviewWindowBuilder, Wry};
use tauri_plugin_opener::OpenerExt;

use crate::updates;

pub const MAIN: &str = "main";
pub const SETTINGS: &str = "settings";

/// Actions exécutées par la fenêtre principale (événement « menu:action »).
const MAIN_ACTIONS: [&str; 6] = ["add", "convert", "nav:conversion", "nav:google", "nav:variables", "nav:results"];

#[derive(Default)]
pub struct MenuState(Mutex<Inner>);

#[derive(Default)]
struct Inner {
    labels: HashMap<String, String>,
    /// Éléments qui agissent sur la fenêtre principale (ajout, conversion, écrans).
    main_items: Vec<MenuItem<Wry>>,
    convert: Option<MenuItem<Wry>>,
    can_convert: bool,
    main_closed: bool,
    /// Dialogue de confirmation de sortie ou de fermeture affiché (un seul à la fois).
    confirming: bool,
}

/// Applique l'état réel : sans fenêtre principale, ses actions sont désactivées ; « Convertir » suit les
/// conditions du bouton Convertir.
fn apply(main_items: &[MenuItem<Wry>], convert: Option<&MenuItem<Wry>>, can_convert: bool, main_closed: bool) {
    for item in main_items {
        let _ = item.set_enabled(!main_closed);
    }
    if let Some(c) = convert {
        let _ = c.set_enabled(!main_closed && can_convert);
    }
}

/// Menu construit, éléments liés à la fenêtre principale, élément « Convertir ».
type Built = (Menu<Wry>, Vec<MenuItem<Wry>>, MenuItem<Wry>);

fn build(app: &AppHandle, labels: &HashMap<String, String>) -> tauri::Result<Built> {
    let t = |k: &str| labels.get(k).cloned().unwrap_or_else(|| k.to_string());
    let item = |id: &str, key: &str, accel: Option<&str>| MenuItem::with_id(app, id, t(key), true, accel);
    let sep = || PredefinedMenuItem::separator(app);

    let add = item("add", "addFonts", Some("CmdOrCtrl+O"))?;
    let convert = item("convert", "convert", Some("CmdOrCtrl+Enter"))?;
    let settings = item("settings", "settings", Some("CmdOrCtrl+,"))?;
    let about = item("about", "about", None)?;
    let website = item("website", "website", None)?;
    let screens = [
        item("nav:conversion", "conversion", Some("CmdOrCtrl+1"))?,
        item("nav:google", "google", Some("CmdOrCtrl+2"))?,
        item("nav:variables", "variables", Some("CmdOrCtrl+3"))?,
        item("nav:results", "results", Some("CmdOrCtrl+4"))?,
    ];

    #[cfg(target_os = "macos")]
    let menu = {
        let app_menu = Submenu::with_items(
            app,
            t("app"),
            true,
            &[
                &about,
                &sep()?,
                &settings,
                &sep()?,
                &PredefinedMenuItem::services(app, Some(&t("services")))?,
                &sep()?,
                &PredefinedMenuItem::hide(app, Some(&t("hide")))?,
                &PredefinedMenuItem::hide_others(app, Some(&t("hideOthers")))?,
                &PredefinedMenuItem::show_all(app, Some(&t("showAll")))?,
                &sep()?,
                &item("quit", "quitApp", Some("CmdOrCtrl+Q"))?,
            ],
        )?;
        let file = Submenu::with_items(
            app,
            t("file"),
            true,
            &[&add, &convert, &sep()?, &PredefinedMenuItem::close_window(app, Some(&t("closeWindow")))?],
        )?;
        let edit = Submenu::with_items(
            app,
            t("edit"),
            true,
            &[
                &PredefinedMenuItem::undo(app, Some(&t("undo")))?,
                &PredefinedMenuItem::redo(app, Some(&t("redo")))?,
                &sep()?,
                &PredefinedMenuItem::cut(app, Some(&t("cut")))?,
                &PredefinedMenuItem::copy(app, Some(&t("copy")))?,
                &PredefinedMenuItem::paste(app, Some(&t("paste")))?,
                &PredefinedMenuItem::select_all(app, Some(&t("selectAll")))?,
            ],
        )?;
        let view = Submenu::with_items(
            app,
            t("viewMac"),
            true,
            &[&screens[0], &screens[1], &screens[2], &screens[3], &sep()?, &PredefinedMenuItem::fullscreen(app, Some(&t("fullscreen")))?],
        )?;
        let window = Submenu::with_items(
            app,
            t("window"),
            true,
            &[
                &PredefinedMenuItem::minimize(app, Some(&t("minimize")))?,
                &PredefinedMenuItem::maximize(app, Some(&t("zoom")))?,
                &sep()?,
                &PredefinedMenuItem::bring_all_to_front(app, Some(&t("bringAllToFront")))?,
            ],
        )?;
        // macOS ajoute la liste des fenêtres ouvertes au menu Fenêtre et le champ de recherche au menu Aide.
        window.set_as_windows_menu_for_nsapp()?;
        let help = Submenu::with_items(app, t("help"), true, &[&website])?;
        help.set_as_help_menu_for_nsapp()?;
        Menu::with_items(app, &[&app_menu, &file, &edit, &view, &window, &help])?
    };

    #[cfg(not(target_os = "macos"))]
    let menu = {
        // « Quitter » : élément de l'application (confirmation pendant une conversion) ; Windows : sans raccourci
        // (Alt+F4 ferme la fenêtre), Linux (GTK) : Ctrl+Q par convention.
        #[cfg(windows)]
        let quit = item("quit", "exit", None)?;
        #[cfg(not(windows))]
        let quit = item("quit", "quit", Some("CmdOrCtrl+Q"))?;
        let file = Submenu::with_items(app, t("file"), true, &[&add, &convert, &sep()?, &settings, &sep()?, &quit])?;
        let view = Submenu::with_items(app, t("view"), true, &[&screens[0], &screens[1], &screens[2], &screens[3]])?;
        let help = Submenu::with_items(app, t("help"), true, &[&website, &sep()?, &about])?;
        Menu::with_items(app, &[&file, &view, &help])?
    };

    let mut main_items = vec![add, convert.clone()];
    main_items.extend(screens);
    Ok((menu, main_items, convert))
}

/// Installe les menus dans la langue de l'interface (au démarrage et à chaque changement de langue).
#[tauri::command]
pub async fn menu_set(app: AppHandle, labels: HashMap<String, String>) -> Result<(), String> {
    let (menu, main_items, convert) = build(&app, &labels).map_err(|e| e.to_string())?;
    #[cfg(target_os = "macos")]
    app.set_menu(menu).map_err(|e| e.to_string())?;
    #[cfg(not(target_os = "macos"))]
    if let Some(main) = app.get_webview_window(MAIN) {
        main.set_menu(menu).map_err(|e| e.to_string())?;
    }
    let state = app.state::<MenuState>();
    let (can_convert, main_closed) = {
        let mut inner = state.0.lock().map_err(|e| e.to_string())?;
        inner.labels = labels;
        inner.main_items = main_items.clone();
        inner.convert = Some(convert.clone());
        (inner.can_convert, inner.main_closed)
    };
    apply(&main_items, Some(&convert), can_convert, main_closed);
    Ok(())
}

/// État réel des actions, envoyé par la fenêtre principale à chaque changement.
#[tauri::command]
pub async fn menu_state(app: AppHandle, can_convert: bool) -> Result<(), String> {
    let state = app.state::<MenuState>();
    let (items, convert, main_closed) = {
        let mut inner = state.0.lock().map_err(|e| e.to_string())?;
        inner.can_convert = can_convert;
        (inner.main_items.clone(), inner.convert.clone(), inner.main_closed)
    };
    apply(&items, convert.as_ref(), can_convert, main_closed);
    Ok(())
}

/// Fenêtre principale détruite, Réglages encore ouverts : ses actions de menu sont désactivées.
pub fn main_closed(app: &AppHandle) {
    let state = app.state::<MenuState>();
    let (items, convert) = match state.0.lock() {
        Ok(mut inner) => {
            inner.main_closed = true;
            (inner.main_items.clone(), inner.convert.clone())
        }
        Err(_) => return,
    };
    apply(&items, convert.as_ref(), false, true);
}

/// Ouvre la fenêtre Réglages, ou la ramène au premier plan ; « about » affiche l'onglet À propos.
pub fn open_settings(app: &AppHandle, tab: Option<&str>) -> tauri::Result<()> {
    let about = tab == Some("about");
    if let Some(window) = app.get_webview_window(SETTINGS) {
        if about {
            app.emit_to(SETTINGS, "settings:tab", "about")?;
        }
        let _ = window.unminimize();
        window.show()?;
        window.set_focus()?;
        return Ok(());
    }
    let title = app
        .state::<MenuState>()
        .0
        .lock()
        .ok()
        .and_then(|inner| inner.labels.get("settingsWindow").cloned())
        .unwrap_or_else(|| "Fontshift".into());
    let url = if about { "index.html?window=settings&tab=about" } else { "index.html?window=settings" };
    let builder = WebviewWindowBuilder::new(app, SETTINGS, WebviewUrl::App(url.into()))
        .title(title)
        .inner_size(760.0, 800.0)
        .min_inner_size(520.0, 560.0)
        .resizable(true)
        .center();
    #[cfg(target_os = "macos")]
    let builder = builder.title_bar_style(tauri::TitleBarStyle::Overlay).hidden_title(true);
    builder.build()?;
    Ok(())
}

/// Ouverture des Réglages depuis l'interface (bouton de la barre latérale).
#[tauri::command]
pub async fn open_settings_window(app: AppHandle, tab: Option<String>) -> Result<(), String> {
    open_settings(&app, tab.as_deref()).map_err(|e| e.to_string())
}

/// Clic ou raccourci d'un élément de menu.
pub fn on_menu_event(app: &AppHandle, event: MenuEvent) {
    let id = event.id().as_ref().to_string();
    match id.as_str() {
        "settings" | "about" => {
            let app = app.clone();
            // Création de fenêtre hors du fil de l'interface (évite tout blocage sous Windows).
            tauri::async_runtime::spawn(async move {
                let _ = open_settings(&app, (id == "about").then_some("about"));
            });
        }
        "quit" => request_quit(app),
        "website" => open_website(app),
        _ if MAIN_ACTIONS.contains(&id.as_str()) => {
            if let Some(main) = app.get_webview_window(MAIN) {
                let _ = main.unminimize();
                let _ = main.show();
                let _ = main.set_focus();
                let _ = app.emit_to(MAIN, "menu:action", id);
            }
        }
        _ => {}
    }
}

// ---------------------------------------------------------------------------------------------------------------
// Site officiel (menu Aide)

/// Site officiel dans la langue de l'interface (anglais à la racine). Adresses fixes, ouvertes par le côté natif :
/// aucune permission d'ouverture d'adresse n'est accordée aux fenêtres.
pub fn website_url(lang: Option<&str>) -> &'static str {
    match lang {
        Some("fr") => "https://fontshift.app/fr/",
        Some("es") => "https://fontshift.app/es/",
        _ => "https://fontshift.app/",
    }
}

fn open_website(app: &AppHandle) {
    let lang = app.state::<MenuState>().0.lock().ok().and_then(|inner| inner.labels.get("lang").cloned());
    if let Err(e) = app.opener().open_url(website_url(lang.as_deref()), None::<&str>) {
        eprintln!("site de Fontshift : ouverture impossible : {e}");
    }
}

// ---------------------------------------------------------------------------------------------------------------
// Sortie et fermeture pendant une conversion

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Leave {
    Quit,
    CloseMain,
}

/// Libellés de repli (anglais) si l'interface ne les a pas encore transmis.
fn fallback(key: &str) -> &'static str {
    match key {
        "confirmTitle" => "A conversion is in progress",
        "confirmQuitBody" => "If you quit Fontshift now, the conversion will stop. Files already saved are kept; the others won't be created.",
        "confirmCloseBody" => "If you close this window now, the conversion will stop. Files already saved are kept; the others won't be created.",
        "confirmQuit" => "Quit",
        "confirmClose" => "Close Window",
        _ => "Continue Converting",
    }
}

/// Aussitôt sans conversion en cours ; sinon confirmation native (un seul dialogue à la fois), puis l'action
/// seulement après un clic sur « Quitter » ou « Fermer la fenêtre ». « Continuer la conversion » est le premier
/// bouton, donc le bouton par défaut (Entrée) sur les trois systèmes ; Échap et la fermeture du dialogue ne font rien.
///
/// Dialogue de rfd, la bibliothèque native de tauri-plugin-dialog : le greffon confond Échap avec le second bouton
/// (Linux, Windows), qui serait « Quitter » ; rfd distingue un clic (`Custom(libellé)`) d'Échap (`Cancel`).
/// - macOS : feuille attachée à la fenêtre principale, comme avec le greffon ; aucun bouton ne répond à Échap.
/// - Windows : TaskDialog, sur un fil dédié comme avec le greffon.
/// - Linux : GtkMessageDialog sur le fil GTK de rfd ; appel bloquant (sur un fil dédié), seul à rendre le
///   libellé du bouton cliqué sous GTK (l'appel asynchrone rend `Cancel` pour le second bouton comme pour Échap).
fn confirm_leave(app: &AppHandle, leave: Leave, then: impl FnOnce(&AppHandle) + Send + 'static) {
    if !updates::converting(app) {
        then(app);
        return;
    }
    let labels = {
        let state = app.state::<MenuState>();
        let Ok(mut inner) = state.0.lock() else { return };
        if inner.confirming {
            return;
        }
        inner.confirming = true;
        inner.labels.clone()
    };
    let t = |k: &str| labels.get(k).cloned().unwrap_or_else(|| fallback(k).to_string());
    let (body, leave_label) = match leave {
        Leave::Quit => (t("confirmQuitBody"), t("confirmQuit")),
        Leave::CloseMain => (t("confirmCloseBody"), t("confirmClose")),
    };
    let (title, stay) = (t("confirmTitle"), t("confirmContinue"));
    let handle = app.clone();
    let _ = app.run_on_main_thread(move || {
        // macOS : fenêtre principale masquée (fermée) ou réduite, dialogue sans parent ; une feuille attachée à une
        // fenêtre invisible ne s'afficherait pas et bloquerait toute nouvelle demande (`confirming`).
        let parent = handle
            .get_webview_window(MAIN)
            .filter(|w| !cfg!(target_os = "macos") || w.is_visible().unwrap_or(false));
        let buttons = rfd::MessageButtons::OkCancelCustom(stay, leave_label.clone());
        let done = move |handle: AppHandle, result: rfd::MessageDialogResult| {
            if let Ok(mut inner) = handle.state::<MenuState>().0.lock() {
                inner.confirming = false;
            }
            if leaves(&result, &leave_label) {
                then(&handle);
            }
        };
        // `cfg!` et non `#[cfg]` : les deux branches sont compilées (et vérifiées) partout.
        if cfg!(target_os = "macos") {
            let mut dialog = rfd::AsyncMessageDialog::new()
                .set_level(rfd::MessageLevel::Warning)
                .set_title(title)
                .set_description(body)
                .set_buttons(buttons);
            if let Some(main) = &parent {
                dialog = dialog.set_parent(main);
            }
            let shown = dialog.show();
            std::thread::spawn(move || done(handle, tauri::async_runtime::block_on(shown)));
        } else {
            let mut dialog = rfd::MessageDialog::new()
                .set_level(rfd::MessageLevel::Warning)
                .set_title(title)
                .set_description(body)
                .set_buttons(buttons);
            if let Some(main) = &parent {
                dialog = dialog.set_parent(main);
            }
            std::thread::spawn(move || done(handle, dialog.show()));
        }
    });
}

/// Seul un clic sur le bouton de sortie (`Custom` avec son libellé) quitte ou ferme ; « Continuer la conversion »,
/// Échap et la fermeture du dialogue (`Cancel`) laissent la conversion se poursuivre.
fn leaves(result: &rfd::MessageDialogResult, leave_label: &str) -> bool {
    matches!(result, rfd::MessageDialogResult::Custom(label) if label == leave_label)
}

/// « Quitter » (menu, raccourci) : confirmation pendant une conversion.
fn request_quit(app: &AppHandle) {
    confirm_leave(app, Leave::Quit, |app| app.exit(0));
}

/// Fermeture de la fenêtre principale (bouton, Cmd+W, Alt+F4) : retenue pendant une conversion, puis fermée si
/// l'utilisateur le confirme.
/// - macOS : la fenêtre est masquée, jamais détruite (sa destruction, dernière fenêtre, quitterait l'application) ;
///   pendant une conversion, la fermeture confirmée l'annule comme le bouton Annuler (aucun fichier de plus ; la
///   réservation est rendue par l'interface à la fin de l'annulation).
/// - Windows et Linux : la fenêtre est détruite, comme avant.
pub fn on_main_close_requested(window: &tauri::Window, api: &tauri::CloseRequestApi) {
    let hide = cfg!(target_os = "macos");
    if !updates::converting(window.app_handle()) {
        if hide {
            api.prevent_close();
            let _ = window.hide();
        }
        return;
    }
    api.prevent_close();
    let w = window.clone();
    confirm_leave(window.app_handle(), Leave::CloseMain, move |app| {
        if hide {
            let _ = app.emit_to(MAIN, "menu:action", "cancel");
            let _ = w.hide();
        } else {
            let _ = w.destroy();
        }
    });
}

/// macOS : clic sur l'icône du Dock (ou nouvelle ouverture de l'application), Réglages ouverts ou non : la fenêtre
/// principale masquée par sa fermeture, ou réduite, réapparaît. Toujours la même fenêtre, jamais une seconde.
#[cfg_attr(not(target_os = "macos"), allow(dead_code))]
pub fn show_main(app: &AppHandle) {
    let Some(main) = app.get_webview_window(MAIN) else { return };
    if main.is_visible().unwrap_or(false) && !main.is_minimized().unwrap_or(false) {
        return;
    }
    let _ = main.unminimize();
    let _ = main.show();
    let _ = main.set_focus();
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn website_follows_the_interface_language() {
        assert_eq!(website_url(Some("fr")), "https://fontshift.app/fr/");
        assert_eq!(website_url(Some("es")), "https://fontshift.app/es/");
        assert_eq!(website_url(Some("en")), "https://fontshift.app/");
        assert_eq!(website_url(None), "https://fontshift.app/");
        assert_eq!(website_url(Some("de")), "https://fontshift.app/");
    }

    #[test]
    fn only_an_explicit_click_leaves() {
        use rfd::MessageDialogResult as R;
        assert!(leaves(&R::Custom("Quitter".into()), "Quitter"));
        assert!(!leaves(&R::Custom("Continuer la conversion".into()), "Quitter"));
        assert!(!leaves(&R::Cancel, "Quitter")); // Échap, fermeture du dialogue
        assert!(!leaves(&R::Ok, "Quitter"));
    }
}
