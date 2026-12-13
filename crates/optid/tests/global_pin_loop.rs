//! Verify the global pin across the real daemon's hysteresis boundary in dry-run mode.

use std::fs;
use std::io;
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

struct Capture {
    dir: PathBuf,
    daemon: Option<Child>,
}

impl Drop for Capture {
    fn drop(&mut self) {
        if let Some(child) = &mut self.daemon {
            let _ = child.kill();
            let _ = child.wait();
        }
        let _ = fs::remove_dir_all(&self.dir);
    }
}

#[test]
fn test_n1_t9_global_pin_loop_boundary_precedence() -> io::Result<()> {
    let nonce = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap()
        .as_nanos();
    let dir = std::env::temp_dir().join(format!("optid-pin-{}-{nonce}", std::process::id()));
    fs::create_dir(&dir)?;
    let mut capture = Capture { dir, daemon: None };
    let config = capture.dir.join("policy.toml");
    fs::write(&config, include_str!("../../../config/optid/policy.toml"))?;
    fs::write(capture.dir.join("workload_class_pin"), "latency-critical")?;
    let output = capture.dir.join("workload_class");
    let child = capture.daemon.insert(
        Command::new(env!("CARGO_BIN_EXE_optid"))
            .args(["--interval-sec", "1", "--foreground=off"])
            .arg("--state-dir")
            .arg(&capture.dir)
            .arg("--config")
            .arg(config)
            .stdout(Stdio::null())
            .spawn()?,
    );

    // Startup and sensor discovery can take longer than the dwell window.
    // Wait for the committed value, including through transient empty writes.
    let deadline = Instant::now() + Duration::from_secs(30);
    loop {
        if let Some(status) = child.try_wait()? {
            panic!("optid exited before committing the global pin: {status}");
        }
        let observed = match fs::read_to_string(&output) {
            Ok(text) => text,
            Err(e) if e.kind() == io::ErrorKind::NotFound => "<missing>".into(),
            Err(e) => return Err(e),
        };
        if observed.trim() == "latency-critical" {
            return Ok(());
        }
        assert!(
            Instant::now() < deadline,
            "expected latency-critical, last observed {observed:?}"
        );
        std::thread::sleep(Duration::from_millis(50));
    }
}
