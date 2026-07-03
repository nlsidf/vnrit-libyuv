use std::{
    collections::HashMap,
    env, fs,
    path::{Path, PathBuf},
    process::Command,
};

use cmake::Config;


struct LibraryConfig {
    name: &'static str,
    link_name: &'static str,
    symbol_prefix: &'static str,
    unix_lib_filename: &'static str,
    win_lib_filename: &'static str,
    cmake_defines: &'static [(&'static str, &'static str)],
    cmake_defines_msvc: &'static [(&'static str, &'static str)],
    requires_nasm_x86_64: bool,
}

impl LibraryConfig {
    fn cmake_install_lib_filename(&self) -> &'static str {
        if is_target_windows() {
            self.win_lib_filename
        } else {
            self.unix_lib_filename
        }
    }

    fn staged_lib_filename(&self) -> String {
        if is_target_windows() {
            format!("{}.lib", self.link_name)
        } else {
            format!("lib{}.a", self.link_name)
        }
    }
}

const LIBYUV: LibraryConfig = LibraryConfig {
    name: "libyuv",
    link_name: "shiguredo_yuv",
    symbol_prefix: "shiguredo_yuv",
    unix_lib_filename: "libyuv.a",
    win_lib_filename: "yuv.lib",
    cmake_defines: &[],
    cmake_defines_msvc: &[],
    requires_nasm_x86_64: false,
};

const LIBJPEG_TURBO: LibraryConfig = LibraryConfig {
    name: "libjpeg-turbo",
    link_name: "shiguredo_jpeg",
    symbol_prefix: "shiguredo_jpeg",
    unix_lib_filename: "libjpeg.a",
    win_lib_filename: "jpeg-static.lib",
    cmake_defines: &[
        ("ENABLE_STATIC", "ON"),
        ("ENABLE_SHARED", "OFF"),
        ("WITH_TURBOJPEG", "OFF"),
        ("WITH_TOOLS", "OFF"),
        ("WITH_TESTS", "OFF"),
    ],
    cmake_defines_msvc: &[("CMAKE_MSVC_RUNTIME_LIBRARY", "MultiThreadedDLL")],
    requires_nasm_x86_64: true,
};


fn main() {
    println!("cargo::rerun-if-changed=Cargo.toml");
    println!("cargo::rerun-if-changed=build.rs");
    println!("cargo::rerun-if-env-changed=CARGO_FEATURE_SOURCE_BUILD");
    println!("cargo::rerun-if-env-changed=LIBYUV_TARGET");

    let out_dir = PathBuf::from(env::var_os("OUT_DIR").expect("infallible"));
    let output_metadata_path = out_dir.join("metadata.rs");
    let output_bindings_path = out_dir.join("bindings.rs");

    let (git_url, version) = get_git_url_and_version(LIBYUV.name);
    fs::write(
        output_metadata_path,
        format!(
            concat!(
                "pub const BUILD_METADATA_REPOSITORY: &str={:?};\n",
                "pub const BUILD_METADATA_VERSION: &str={:?};\n",
            ),
            git_url, version
        ),
    )
    .expect("failed to write metadata file");

    if env::var("DOCS_RS").is_ok() {
        fs::write(output_bindings_path, docs_rs_dummy_bindings())
            .expect("failed to write dummy bindings");
        return;
    }

    let output_lib_dir = if should_use_prebuilt() {
        download_prebuilt(&out_dir)
    } else {
        build_from_source(&out_dir, &output_bindings_path)
    };

    println!(
        "cargo::rustc-link-search=native={}",
        output_lib_dir.display()
    );
    println!("cargo::rustc-link-lib=static={}", LIBYUV.link_name);
    println!("cargo::rustc-link-lib=static={}", LIBJPEG_TURBO.link_name);

    let target = env::var("CARGO_CFG_TARGET_OS").unwrap_or_default();
    match target.as_str() {
        "linux" | "android" => println!("cargo::rustc-link-lib=c++"),
        "macos" | "ios" => println!("cargo::rustc-link-lib=c++"),
        _ => {}
    }
}

fn should_use_prebuilt() -> bool {
    if env::var("CARGO_FEATURE_SOURCE_BUILD").is_ok() {
        return false;
    }
    true
}

fn set_cmake_env() {
    if std::env::var_os("CMAKE").is_some() {
        return;
    }
    let cmake = Command::new("sh")
        .arg("-c")
        .arg("command -v cmake")
        .output()
        .ok()
        .filter(|o| o.status.success())
        .and_then(|o| String::from_utf8(o.stdout).ok())
        .map(|s| s.trim().to_string())
        .unwrap_or_else(|| "/data/data/com.termux/files/usr/bin/cmake".to_string());
    unsafe { std::env::set_var("CMAKE", &cmake); }
}


fn download_prebuilt(out_dir: &Path) -> PathBuf {
    let target = get_target_platform();
    let version = env::var("CARGO_PKG_VERSION").expect("CARGO_PKG_VERSION is not set");
    let base_url = format!(
        "https://github.com/shiguredo/libyuv-rs/releases/download/{}",
        version
    );
    let archive_name = format!("libyuv-{}.tar.gz", target);
    let archive_url = format!("{}/{}", base_url, archive_name);
    let sha256_url = format!("{}/{}.sha256", base_url, archive_name);

    let archive_path = out_dir.join("prebuilt.tar.gz");
    let sha256_path = out_dir.join("prebuilt.sha256");
    let prebuilt_dir = out_dir.join("prebuilt");
    fs::create_dir_all(&prebuilt_dir).expect("failed to create prebuilt directory");

    eprintln!("downloading prebuilt library: {}", archive_url);
    let status = Command::new("curl")
        .args(["-fsSL", "-o"])
        .arg(&archive_path)
        .arg(&archive_url)
        .status()
        .expect("failed to execute curl. Ensure curl is installed");
    if !status.success() {
        panic!("failed to download prebuilt library: {}", archive_url);
    }

    let status = Command::new("curl")
        .args(["-fsSL", "-o"])
        .arg(&sha256_path)
        .arg(&sha256_url)
        .status()
        .expect("failed to execute curl");
    if !status.success() {
        panic!("failed to download SHA256 checksum: {}", sha256_url);
    }

    verify_sha256(&archive_path, &sha256_path);

    let status = Command::new("tar")
        .args(["xzf"])
        .arg(&archive_path)
        .arg("-C")
        .arg(&prebuilt_dir)
        .status()
        .expect("failed to execute tar. Ensure tar is installed");
    if !status.success() {
        panic!("failed to extract prebuilt archive");
    }

    let prebuilt_lib_dir = prebuilt_dir.join("lib");
    let yuv_filename = LIBYUV.staged_lib_filename();
    let jpeg_filename = LIBJPEG_TURBO.staged_lib_filename();
    let prebuilt_yuv = prebuilt_lib_dir.join(&yuv_filename);
    let prebuilt_jpeg = prebuilt_lib_dir.join(&jpeg_filename);
    let prebuilt_license = prebuilt_dir.join("THIRD_PARTY_LICENSES");
    if !prebuilt_yuv.exists() {
        panic!("prebuilt archive is missing {}", prebuilt_yuv.display());
    }
    if !prebuilt_jpeg.exists() {
        panic!("prebuilt archive is missing {}", prebuilt_jpeg.display());
    }
    if !prebuilt_license.exists() {
        panic!("prebuilt archive is missing {}", prebuilt_license.display());
    }

    let lib_dir = out_dir.join("lib");
    fs::create_dir_all(&lib_dir).expect("failed to create lib directory");
    fs::copy(&prebuilt_yuv, lib_dir.join(&yuv_filename))
        .unwrap_or_else(|e| panic!("failed to copy {}: {}", yuv_filename, e));
    fs::copy(&prebuilt_jpeg, lib_dir.join(&jpeg_filename))
        .unwrap_or_else(|e| panic!("failed to copy {}: {}", jpeg_filename, e));

    fs::copy(
        prebuilt_dir.join("bindings.rs"),
        out_dir.join("bindings.rs"),
    )
    .expect("failed to copy bindings.rs");

    lib_dir
}

fn verify_sha256(file_path: &Path, sha256_path: &Path) {
    let expected = fs::read_to_string(sha256_path)
        .expect("failed to read SHA256 checksum file")
        .split_whitespace()
        .next()
        .expect("SHA256 checksum file is empty")
        .to_lowercase();

    let actual = compute_sha256(file_path);
    if actual != expected {
        panic!(
            "SHA256 checksum mismatch:\n  expected: {}\n  actual:   {}",
            expected, actual
        );
    }
    eprintln!("SHA256 checksum verified: {}", actual);
}

fn compute_sha256(path: &Path) -> String {
    let target_os = env::var("CARGO_CFG_TARGET_OS").unwrap_or_default();
    let output = match target_os.as_str() {
        "macos" => {
            Command::new("shasum")
                .args(["-a", "256"])
                .arg(path)
                .output()
                .expect("failed to execute shasum. Ensure shasum is installed")
        }
        "windows" => {
            Command::new("certutil")
                .args(["-hashfile"])
                .arg(path)
                .arg("SHA256")
                .output()
                .expect("failed to execute certutil")
        }
        _ => {
            Command::new("sha256sum")
                .arg(path)
                .output()
                .expect("failed to execute sha256sum. Ensure coreutils is installed")
        }
    };

    if !output.status.success() {
        panic!("failed to compute SHA256 checksum");
    }

    let stdout = String::from_utf8_lossy(&output.stdout);
    if target_os == "windows" {
        stdout
            .lines()
            .nth(1)
            .expect("unexpected certutil output format")
            .trim()
            .to_lowercase()
    } else {
        stdout
            .split_whitespace()
            .next()
            .expect("unexpected shasum/sha256sum output format")
            .to_lowercase()
    }
}


struct LibjpegTurboBuildResult {
    install_prefix: PathBuf,
    rename_map_path: PathBuf,
}

fn build_from_source(out_dir: &Path, output_bindings_path: &Path) -> PathBuf {
    let out_source_dir = out_dir.join("source/");
    let _ = fs::remove_dir_all(&out_source_dir);
    fs::create_dir(&out_source_dir).expect("failed to create source directory");

    let output_lib_dir = out_dir.join("lib");
    fs::create_dir_all(&output_lib_dir).expect("failed to create output lib directory");

    set_cmake_env();

    let tools = discover_llvm_tools();

    let libjpeg_turbo = build_libjpeg_turbo(out_dir, &out_source_dir, &output_lib_dir, &tools);

    let libyuv_src_dir = out_source_dir.join(LIBYUV.name);
    git_clone_external_lib(&out_source_dir, &LIBYUV);

    patch_libyuv_skip_util_tools(&libyuv_src_dir);

    let mut libyuv_cfg = Config::new(&libyuv_src_dir);
    libyuv_cfg
        .define("BUILD_SHARED_LIBS", "OFF")
        .profile("Release");
    libyuv_cfg.define(
        "CMAKE_PREFIX_PATH",
        libjpeg_turbo.install_prefix.display().to_string(),
    );
    apply_cmake_defines(&mut libyuv_cfg, &LIBYUV);

    let libyuv_install = libyuv_cfg.build();

    let libyuv_install_lib = libyuv_install.join("lib");
    let libyuv_src_path = find_static_library(
        &libyuv_install_lib,
        LIBYUV.unix_lib_filename,
        LIBYUV.win_lib_filename,
    );
    let libshiguredo_yuv_path = output_lib_dir.join(LIBYUV.staged_lib_filename());
    fs::copy(&libyuv_src_path, &libshiguredo_yuv_path).unwrap_or_else(|e| {
        panic!(
            "failed to copy {} to {}: {}",
            LIBYUV.cmake_install_lib_filename(),
            libshiguredo_yuv_path.display(),
            e
        )
    });

    rewrite_archive_symbols(
        &tools.objcopy,
        &libshiguredo_yuv_path,
        &libjpeg_turbo.rename_map_path,
    );

    let yuv_rename = rename_defined_symbols(
        &tools,
        &libshiguredo_yuv_path,
        out_dir,
        LIBYUV.symbol_prefix,
        "symbol_rename_map_yuv.txt",
    );

    let install_include_dir = libyuv_install.join("include");
    bindgen::Builder::default()
        .clang_arg(format!("-I{}", install_include_dir.display()))
        .header(install_include_dir.join("libyuv.h").display().to_string())
        .blocklist_type("jpeg_.*")
        .parse_callbacks(Box::new(yuv_rename.callbacks))
        .generate()
        .expect("failed to generate bindings")
        .write_to_file(output_bindings_path)
        .expect("failed to write bindings");

    output_lib_dir
}

fn build_libjpeg_turbo(
    out_dir: &Path,
    out_source_dir: &Path,
    output_lib_dir: &Path,
    tools: &LlvmTools,
) -> LibjpegTurboBuildResult {
    ensure_nasm_for(&LIBJPEG_TURBO);

    git_clone_external_lib(out_source_dir, &LIBJPEG_TURBO);
    let src_dir = out_source_dir.join(LIBJPEG_TURBO.name);

    let mut cfg = Config::new(&src_dir);
    cfg.profile("Release");
    apply_cmake_defines(&mut cfg, &LIBJPEG_TURBO);
    let install_prefix = cfg.build();

    let install_lib_dir = install_prefix.join("lib");
    let installed_static = find_static_library(
        &install_lib_dir,
        LIBJPEG_TURBO.unix_lib_filename,
        LIBJPEG_TURBO.win_lib_filename,
    );

    let output_path = output_lib_dir.join(LIBJPEG_TURBO.staged_lib_filename());
    fs::copy(&installed_static, &output_path).unwrap_or_else(|e| {
        panic!(
            "failed to copy {} to {}: {}",
            installed_static.display(),
            output_path.display(),
            e
        )
    });

    let jpeg_rename = rename_defined_symbols(
        tools,
        &output_path,
        out_dir,
        LIBJPEG_TURBO.symbol_prefix,
        "symbol_rename_map_jpeg.txt",
    );

    LibjpegTurboBuildResult {
        install_prefix,
        rename_map_path: jpeg_rename.map_file_path,
    }
}

fn apply_cmake_defines(cfg: &mut Config, lib: &LibraryConfig) {
    for (k, v) in lib.cmake_defines {
        cfg.define(*k, *v);
    }
    if is_target_windows() && is_target_msvc() {
        for (k, v) in lib.cmake_defines_msvc {
            cfg.define(*k, *v);
        }
    }
}

fn ensure_nasm_for(lib: &LibraryConfig) {
    if !lib.requires_nasm_x86_64 {
        return;
    }
    let arch = env::var("CARGO_CFG_TARGET_ARCH").unwrap_or_default();
    if arch != "x86_64" {
        return;
    }
    let ok = Command::new("nasm")
        .arg("-v")
        .status()
        .map(|s| s.success())
        .unwrap_or(false);
    if !ok {
        panic!(
            "nasm is required to build {} on x86_64. Install nasm and retry.",
            lib.name
        );
    }
}


fn is_target_windows() -> bool {
    env::var("CARGO_CFG_TARGET_OS")
        .map(|v| v == "windows")
        .unwrap_or(false)
}

fn is_target_macos() -> bool {
    env::var("CARGO_CFG_TARGET_OS")
        .map(|v| v == "macos")
        .unwrap_or(false)
}

fn is_target_msvc() -> bool {
    env::var("CARGO_CFG_TARGET_ENV")
        .map(|v| v == "msvc")
        .unwrap_or(false)
}

fn get_target_platform() -> String {
    if let Ok(target) = env::var("LIBYUV_TARGET") {
        return target;
    }

    let target_os = env::var("CARGO_CFG_TARGET_OS").unwrap_or_default();
    let target_arch = env::var("CARGO_CFG_TARGET_ARCH").unwrap_or_default();

    match (target_os.as_str(), target_arch.as_str()) {
        ("linux", "x86_64") => format!("{}_x86_64", detect_linux_distro()),
        ("linux", "aarch64") => format!("{}_arm64", detect_linux_distro()),
        ("android", "aarch64") => format!("{}_arm64", detect_linux_distro()),
        ("android", "x86_64") => format!("{}_x86_64", detect_linux_distro()),
        ("macos", "aarch64") => "macos_arm64".to_string(),
        ("windows", "x86_64") => "windows_x86_64".to_string(),
        _ => panic!("unsupported target: os={}, arch={}", target_os, target_arch),
    }
}

fn detect_linux_distro() -> String {
    if let Ok(content) = fs::read_to_string("/etc/os-release") {
        for line in content.lines() {
            if let Some(version) = line.strip_prefix("VERSION_ID=") {
                let version = version.trim_matches('"');
                match version {
                    "22.04" | "24.04" => return format!("ubuntu-{}", version),
                    _ => {}
                }
            }
        }
    }
    "ubuntu-24.04".to_string()
}


struct LlvmTools {
    nm: PathBuf,
    objcopy: PathBuf,
}

struct SymbolRenameMaps {
    objcopy_map: HashMap<String, String>,

    bindgen_map: HashMap<String, String>,
}

#[derive(Debug)]
struct SymbolLinkNameCallbacks {
    rename_map: HashMap<String, String>,
}

impl bindgen::callbacks::ParseCallbacks for SymbolLinkNameCallbacks {
    fn generated_link_name_override(
        &self,
        item_info: bindgen::callbacks::ItemInfo<'_>,
    ) -> Option<String> {
        self.rename_map.get(item_info.name).cloned()
    }
}

struct RenameResult {
    callbacks: SymbolLinkNameCallbacks,
    map_file_path: PathBuf,
}

fn rename_defined_symbols(
    tools: &LlvmTools,
    lib_path: &Path,
    out_dir: &Path,
    prefix: &str,
    map_filename: &str,
) -> RenameResult {
    let is_macos = is_target_macos();

    let rename_symbol = |name: &str| -> Option<String> { Some(format!("{prefix}_{name}")) };

    let symbols = collect_defined_external_symbols(&tools.nm, lib_path);
    let maps = build_symbol_rename_maps(&symbols, is_macos, &rename_symbol);

    let map_file_path = out_dir.join(map_filename);
    write_objcopy_rename_map(&maps.objcopy_map, &map_file_path);
    rewrite_archive_symbols(&tools.objcopy, lib_path, &map_file_path);

    RenameResult {
        callbacks: SymbolLinkNameCallbacks {
            rename_map: maps.bindgen_map,
        },
        map_file_path,
    }
}

fn find_static_library(lib_dir: &Path, unix_name: &str, win_name: &str) -> PathBuf {
    let unix_path = lib_dir.join(unix_name);
    if unix_path.exists() {
        return unix_path;
    }
    let win_path = lib_dir.join(win_name);
    if win_path.exists() {
        return win_path;
    }
    panic!(
        "static library not found in {} (looked for {} and {})",
        lib_dir.display(),
        unix_name,
        win_name
    );
}

fn get_rustc_sysroot() -> PathBuf {
    let output = Command::new("rustc")
        .arg("--print")
        .arg("sysroot")
        .output()
        .expect("failed to run rustc --print sysroot");
    if !output.status.success() {
        panic!("rustc --print sysroot failed");
    }
    PathBuf::from(
        String::from_utf8(output.stdout)
            .expect("invalid UTF-8")
            .trim(),
    )
}

fn exe_name(name: &str) -> String {
    if cfg!(windows) {
        format!("{name}.exe")
    } else {
        name.to_string()
    }
}

fn discover_llvm_tools() -> LlvmTools {
    let sysroot = get_rustc_sysroot();
    let host = env::var("HOST").expect("HOST environment variable not set");
    let tools_dir = sysroot.join("lib/rustlib").join(host).join("bin");

    let nm = tools_dir.join(exe_name("llvm-nm"));
    let objcopy = tools_dir.join(exe_name("llvm-objcopy"));

    if !nm.exists() {
        panic!(
            "llvm-nm not found at {}. Run: rustup component add llvm-tools",
            nm.display()
        );
    }
    if !objcopy.exists() {
        panic!(
            "llvm-objcopy not found at {}. Run: rustup component add llvm-tools",
            objcopy.display()
        );
    }

    LlvmTools { nm, objcopy }
}

fn collect_defined_external_symbols(nm_path: &Path, lib_path: &Path) -> Vec<String> {
    let output = Command::new(nm_path)
        .arg("--defined-only")
        .arg("--extern-only")
        .arg("--format=just-symbols")
        .arg(lib_path)
        .output()
        .expect("failed to run llvm-nm");
    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        panic!("llvm-nm failed: {stderr}");
    }

    let stdout = String::from_utf8(output.stdout).expect("llvm-nm output is not valid UTF-8");
    let mut symbols: Vec<String> = stdout
        .lines()
        .map(|line| line.trim().to_string())
        .filter(|s| !s.is_empty() && is_c_identifier(s))
        .collect();
    symbols.sort();
    symbols.dedup();
    symbols
}

fn is_c_identifier(s: &str) -> bool {
    let mut chars = s.chars();
    match chars.next() {
        Some(c) if c == '_' || c.is_ascii_alphabetic() => {}
        _ => return false,
    }
    chars.all(|c| c == '_' || c.is_ascii_alphanumeric())
}

fn build_symbol_rename_maps(
    symbols: &[String],
    is_macos: bool,
    rename_symbol: &dyn Fn(&str) -> Option<String>,
) -> SymbolRenameMaps {
    let mut objcopy_map = HashMap::new();
    let mut bindgen_map = HashMap::new();

    for sym in symbols {
        let c_name = if is_macos {
            sym.strip_prefix('_').unwrap_or(sym)
        } else {
            sym.as_str()
        };

        if let Some(new_c_name) = rename_symbol(c_name) {
            let new_sym = if is_macos {
                format!("_{new_c_name}")
            } else {
                new_c_name.clone()
            };
            objcopy_map.insert(sym.clone(), new_sym.clone());

            bindgen_map.insert(c_name.to_string(), new_sym);
        }
    }

    SymbolRenameMaps {
        objcopy_map,
        bindgen_map,
    }
}

fn write_objcopy_rename_map(map: &HashMap<String, String>, path: &Path) {
    let mut lines: Vec<String> = map
        .iter()
        .map(|(old, new)| format!("{old} {new}"))
        .collect();
    lines.sort();
    fs::write(path, lines.join("\n")).expect("failed to write symbol rename map");
}

fn rewrite_archive_symbols(objcopy_path: &Path, lib_path: &Path, map_file: &Path) {
    let status = Command::new(objcopy_path)
        .arg("--redefine-syms")
        .arg(map_file)
        .arg(lib_path)
        .status()
        .expect("failed to run llvm-objcopy");
    if !status.success() {
        panic!("llvm-objcopy failed");
    }
}


fn git_clone_external_lib(build_dir: &Path, lib: &LibraryConfig) {
    let (git_url, version) = get_git_url_and_version(lib.name);

    let success = Command::new("git")
        .arg("clone")
        .arg(&git_url)
        .arg(lib.name)
        .current_dir(build_dir)
        .status()
        .is_ok_and(|status| status.success());
    if !success {
        panic!("failed to clone {} repository", lib.name);
    }

    let repo_dir = build_dir.join(lib.name);

    let success = Command::new("git")
        .arg("checkout")
        .arg(&version)
        .current_dir(&repo_dir)
        .status()
        .is_ok_and(|status| status.success());
    if !success {
        panic!(
            "failed to checkout commit {} in {} repository",
            version, lib.name
        );
    }
}


fn patch_libyuv_skip_util_tools(src_dir: &Path) {
    let cmake_path = src_dir.join("CMakeLists.txt");
    let content = fs::read_to_string(&cmake_path)
        .unwrap_or_else(|e| panic!("failed to read {}: {}", cmake_path.display(), e));
    let patched = strip_libyuv_util_tools(&content);
    if patched == content {
        panic!(
            "libyuv CMakeLists.txt patch did not match any line. \
             Upstream may have changed; please review the util-tool removal logic."
        );
    }
    fs::write(&cmake_path, patched)
        .unwrap_or_else(|e| panic!("failed to write {}: {}", cmake_path.display(), e));
}

fn strip_libyuv_util_tools(content: &str) -> String {
    const TOOL_NAMES: &[&str] = &["cpuid", "yuvconvert", "yuvconstants"];
    let mut lines: Vec<&str> = Vec::new();
    for line in content.lines() {
        let trimmed = line.trim_start();
        let mentions_tool = TOOL_NAMES.iter().any(|name| line.contains(name));
        let is_tool_line = mentions_tool
            && (trimmed.starts_with("add_executable")
                || trimmed.starts_with("target_link_libraries")
                || trimmed.starts_with("install"));
        if !is_tool_line {
            lines.push(line);
        }
    }
    lines.join("\n")
}

fn get_git_url_and_version(lib_name: &str) -> (String, String) {
    let cargo_toml =
        shiguredo_toml::from_str(include_str!("Cargo.toml")).expect("failed to parse Cargo.toml");
    let cargo_toml = shiguredo_toml::Value::Table(cargo_toml);
    if let Some((Some(git_url), Some(version))) = cargo_toml
        .get("package")
        .and_then(|v| v.get("metadata"))
        .and_then(|v| v.get("external-dependencies"))
        .and_then(|v| v.get(lib_name))
        .map(|v| {
            (
                v.get("git").and_then(|s| s.as_str()),
                v.get("version").and_then(|s| s.as_str()),
            )
        })
    {
        (git_url.to_string(), version.to_string())
    } else {
        panic!(
            "Cargo.toml does not contain a valid [package.metadata.external-dependencies.{}] table",
            lib_name
        );
    }
}


fn docs_rs_dummy_bindings() -> &'static str {
    concat!(
        "pub type FilterMode = ::std::os::raw::c_uint;\n",
        "pub const FilterMode_kFilterNone: FilterMode = 0;\n",
        "pub const FilterMode_kFilterLinear: FilterMode = 1;\n",
        "pub const FilterMode_kFilterBilinear: FilterMode = 2;\n",
        "pub const FilterMode_kFilterBox: FilterMode = 3;\n",
        "pub type RotationMode = ::std::os::raw::c_uint;\n",
        "pub const RotationMode_kRotate0: RotationMode = 0;\n",
        "pub const RotationMode_kRotate90: RotationMode = 90;\n",
        "pub const RotationMode_kRotate180: RotationMode = 180;\n",
        "pub const RotationMode_kRotate270: RotationMode = 270;\n",
        "unsafe extern \"C\" {\n",
        "    pub fn MJPGSize(\n",
        "        sample: *const u8,\n",
        "        sample_size: usize,\n",
        "        width: *mut ::std::os::raw::c_int,\n",
        "        height: *mut ::std::os::raw::c_int,\n",
        "    ) -> ::std::os::raw::c_int;\n",
        "}\n",
        "unsafe extern \"C\" {\n",
        "    pub fn MJPGToI420(\n",
        "        sample: *const u8,\n",
        "        sample_size: usize,\n",
        "        dst_y: *mut u8, dst_stride_y: ::std::os::raw::c_int,\n",
        "        dst_u: *mut u8, dst_stride_u: ::std::os::raw::c_int,\n",
        "        dst_v: *mut u8, dst_stride_v: ::std::os::raw::c_int,\n",
        "        src_width: ::std::os::raw::c_int,\n",
        "        src_height: ::std::os::raw::c_int,\n",
        "        dst_width: ::std::os::raw::c_int,\n",
        "        dst_height: ::std::os::raw::c_int,\n",
        "    ) -> ::std::os::raw::c_int;\n",
        "}\n",
        "unsafe extern \"C\" {\n",
        "    pub fn MJPGToNV12(\n",
        "        sample: *const u8,\n",
        "        sample_size: usize,\n",
        "        dst_y: *mut u8, dst_stride_y: ::std::os::raw::c_int,\n",
        "        dst_uv: *mut u8, dst_stride_uv: ::std::os::raw::c_int,\n",
        "        src_width: ::std::os::raw::c_int,\n",
        "        src_height: ::std::os::raw::c_int,\n",
        "        dst_width: ::std::os::raw::c_int,\n",
        "        dst_height: ::std::os::raw::c_int,\n",
        "    ) -> ::std::os::raw::c_int;\n",
        "}\n",
        "unsafe extern \"C\" {\n",
        "    pub fn MJPGToNV21(\n",
        "        sample: *const u8,\n",
        "        sample_size: usize,\n",
        "        dst_y: *mut u8, dst_stride_y: ::std::os::raw::c_int,\n",
        "        dst_vu: *mut u8, dst_stride_vu: ::std::os::raw::c_int,\n",
        "        src_width: ::std::os::raw::c_int,\n",
        "        src_height: ::std::os::raw::c_int,\n",
        "        dst_width: ::std::os::raw::c_int,\n",
        "        dst_height: ::std::os::raw::c_int,\n",
        "    ) -> ::std::os::raw::c_int;\n",
        "}\n",
        "unsafe extern \"C\" {\n",
        "    pub fn MJPGToARGB(\n",
        "        sample: *const u8,\n",
        "        sample_size: usize,\n",
        "        dst_argb: *mut u8, dst_stride_argb: ::std::os::raw::c_int,\n",
        "        src_width: ::std::os::raw::c_int,\n",
        "        src_height: ::std::os::raw::c_int,\n",
        "        dst_width: ::std::os::raw::c_int,\n",
        "        dst_height: ::std::os::raw::c_int,\n",
        "    ) -> ::std::os::raw::c_int;\n",
        "}\n",
    )
}
