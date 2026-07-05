// Prevents an extra console window from appearing in release builds on Windows.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod commands;

use std::net::TcpStream;
use std::path::PathBuf;
use std::sync::{Arc, Mutex};
use std::time::Duration;
use tauri::Emitter;

// ── Backend lifecycle ─────────────────────────────────────────────────────────

type MaybeChild = Arc<Mutex<Option<std::process::Child>>>;

/// Quick TCP probe — no HTTP stack needed.
fn port_open(port: u16) -> bool {
    TcpStream::connect_timeout(
        &std::net::SocketAddr::from(([127, 0, 0, 1], port)),
        Duration::from_secs(1),
    )
    .is_ok()
}

/// Walk up the directory tree from the app executable to find the repo root.
///
/// Works for:
/// - Dev builds (`target/debug/baby` → up 4 levels → repo root)
/// - Packaged .app (`Baby.app/Contents/MacOS/baby` → sibling `backend/`)
///   In the packaged case the backend is expected to run as a LaunchAgent.
fn find_baby_root() -> Option<PathBuf> {
    let exe = std::env::current_exe().ok()?;
    let mut dir = exe.parent()?;
    for _ in 0..10 {
        if dir.join("backend").join("main.py").exists() {
            return Some(dir.to_path_buf());
        }
        dir = dir.parent()?;
    }
    None
}

/// Try to start the baby backend as a child process.
///
/// This is a fallback for dev/testing when the LaunchAgent is not installed.
/// In production, the backend is managed by the `ai.baby.backend` LaunchAgent.
fn try_start_backend(root: &PathBuf) -> Option<std::process::Child> {
    let uvicorn = root
        .join("backend")
        .join(".venv")
        .join("bin")
        .join("uvicorn");

    if !uvicorn.exists() {
        eprintln!("[baby] uvicorn not found at {:?} — backend must be started separately", uvicorn);
        return None;
    }

    match std::process::Command::new(&uvicorn)
        .args(["main:app", "--host", "127.0.0.1", "--port", "8000"])
        .current_dir(root.join("backend"))
        .spawn()
    {
        Ok(child) => {
            eprintln!("[baby] started backend pid={}", child.id());
            Some(child)
        }
        Err(e) => {
            eprintln!("[baby] failed to start backend: {}", e);
            None
        }
    }
}

// ── Entry point ───────────────────────────────────────────────────────────────

fn main() {
    let backend_child: MaybeChild = Arc::new(Mutex::new(None));
    let backend_child_setup = backend_child.clone();
    let backend_child_close = backend_child.clone();

    tauri::Builder::default()
        .setup(move |app| {
            let app_handle = app.handle().clone();
            let backend_child = backend_child_setup.clone();

            // Spawn a background thread so the window can open immediately
            // while we check/start the backend.
            std::thread::spawn(move || {
                if port_open(8000) {
                    // Already running (LaunchAgent or previous session) — done.
                    eprintln!("[baby] backend already running on :8000");
                    return;
                }

                eprintln!("[baby] backend not detected — attempting to start");

                if let Some(root) = find_baby_root() {
                    if let Some(child) = try_start_backend(&root) {
                        *backend_child.lock().unwrap() = Some(child);

                        // Poll until the backend accepts connections (max 20s).
                        for attempt in 0..40 {
                            std::thread::sleep(Duration::from_millis(500));
                            if port_open(8000) {
                                eprintln!("[baby] backend ready after {}ms", attempt * 500 + 500);
                                // Notify the frontend so it can refresh its startup status.
                                let _ = app_handle.emit("baby:backend-ready", true);
                                return;
                            }
                        }
                        eprintln!("[baby] backend did not become ready within 20s");
                    }
                } else {
                    eprintln!("[baby] could not locate repo root — backend must be started manually");
                }
            });

            Ok(())
        })
        // Kill any backend process we spawned when the last window closes.
        // This only applies in dev; in production the LaunchAgent keeps it alive.
        .on_window_event(move |_window, event| {
            if let tauri::WindowEvent::Destroyed = event {
                if let Ok(mut guard) = backend_child_close.lock() {
                    if let Some(mut child) = guard.take() {
                        let _ = child.kill();
                        eprintln!("[baby] stopped spawned backend pid={}", child.id());
                    }
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            commands::check_backend,
            commands::check_ollama,
            commands::open_data_dir,
            commands::open_logs_dir,
        ])
        .run(tauri::generate_context!())
        .expect("error while running Baby");
}
