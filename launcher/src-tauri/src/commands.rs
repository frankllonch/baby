use serde::Serialize;
use std::net::TcpStream;
use std::time::Duration;

// ── Shared types ──────────────────────────────────────────────────────────────

#[derive(Serialize)]
pub struct ServiceStatus {
    pub available: bool,
    pub message: String,
    pub hint: Option<String>,
}

// ── Service probes ────────────────────────────────────────────────────────────

fn tcp_open(port: u16) -> bool {
    TcpStream::connect_timeout(
        &std::net::SocketAddr::from(([127, 0, 0, 1], port)),
        Duration::from_secs(2),
    )
    .is_ok()
}

#[tauri::command]
pub fn check_backend() -> ServiceStatus {
    let ok = tcp_open(8000);
    ServiceStatus {
        available: ok,
        message: if ok {
            "Backend running on localhost:8000".into()
        } else {
            "Backend not running on localhost:8000".into()
        },
        hint: if ok {
            None
        } else {
            Some("Run: scripts/dev.sh  (or install the login item)".into())
        },
    }
}

#[tauri::command]
pub fn check_ollama() -> ServiceStatus {
    let ok = tcp_open(11434);
    ServiceStatus {
        available: ok,
        message: if ok {
            "Ollama running on localhost:11434".into()
        } else {
            "Ollama not running on localhost:11434".into()
        },
        hint: if ok {
            None
        } else {
            Some("Install: brew install ollama  then  ollama serve".into())
        },
    }
}

// ── Filesystem helpers ────────────────────────────────────────────────────────

/// Open ~/.baby in Finder (audit log, preferences, telemetry DB).
#[tauri::command]
pub fn open_data_dir() -> Result<(), String> {
    let home = std::env::var("HOME").map_err(|e| e.to_string())?;
    let path = format!("{}/.baby", home);
    std::process::Command::new("open")
        .arg(&path)
        .spawn()
        .map_err(|e| format!("open failed: {}", e))?;
    Ok(())
}

/// Open ~/Library/Logs in Finder (backend stdout/stderr logs).
#[tauri::command]
pub fn open_logs_dir() -> Result<(), String> {
    let home = std::env::var("HOME").map_err(|e| e.to_string())?;
    let path = format!("{}/Library/Logs", home);
    std::process::Command::new("open")
        .arg(&path)
        .spawn()
        .map_err(|e| format!("open failed: {}", e))?;
    Ok(())
}
