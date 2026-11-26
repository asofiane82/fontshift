//! Menus natifs et fenêtre Réglages.
//!
//! Les libellés viennent de l'interface (traductions FR, EN et ES de l'application) : la fenêtre principale
//! les envoie au démarrage et à chaque changement de langue, puis l'état réel des actions (conversion
//! possible ou non). Les raccourcis sont ceux des menus : ils ne fonctionnent que lorsque Fontshift est au
//! premier plan et ne sont jamais enregistrés comme raccourcis globaux du système.
//!
//! - macOS : barre de menus de l'application (Fontshift, Fichier, Édition, Présentation, Fenêtre, Aide),
//!   avec les éléments natifs d'Apple pour l'édition de texte et la gestion des fenêtres.
//! - Windows et Linux : barre de menus de la fenêtre principale seulement (Fichier, Affichage, Aide) ; pas de
//!   menu Édition, la vue web gère elle-même couper, copier, coller et annuler dans les champs.

use std::collections::HashMap;
use std::sync::Mutex;

use tauri::menu::{Menu, MenuEvent, MenuItem, PredefinedMenuItem, Submenu};
use tauri::{AppHandle, Emitter, Manager, WebviewUrl, WebviewWindowBuilder, Wry};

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
                &PredefinedMenuItem::quit(app, Some(&t("quitApp")))?,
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
        let help = Submenu::with_items(app, t("help"), true, &[])?;
        help.set_as_help_menu_for_nsapp()?;
        Menu::with_items(app, &[&app_menu, &file, &edit, &view, &window, &help])?
    };

    #[cfg(not(target_os = "macos"))]
    let menu = {
        // Windows : élément natif « Quitter » ; Linux (GTK) : pas d'élément natif, Ctrl+Q par convention.
        #[cfg(windows)]
        let quit = PredefinedMenuItem::quit(app, Some(&t("exit")))?;
        #[cfg(not(windows))]
        let quit = item("quit", "quit", Some("CmdOrCtrl+Q"))?;
        let file = Submenu::with_items(app, t("file"), true, &[&add, &convert, &sep()?, &settings, &sep()?, &quit])?;
        let view = Submenu::with_items(app, t("view"), true, &[&screens[0], &screens[1], &screens[2], &screens[3]])?;
        let help = Submenu::with_items(app, t("help"), true, &[&about])?;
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

/// Fenêtre principale fermée (macOS, Réglages encore ouverts) : ses actions de menu sont désactivées.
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
        "quit" => app.exit(0),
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
