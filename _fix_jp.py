#!/usr/bin/env python3
"""Replace Japanese comments with concise English equivalents in vnrit-libyuv source files."""

import re
import os

BASE = "/data/data/com.termux/files/home/vnrit-libyuv"

# ============================================================
# Replacement maps per-file
# ============================================================

FILES = {}

# --- build.rs ---
FILES["build.rs"] = [
    # Section headers
    ("// 外部ライブラリ設定", "// External library configuration"),
    ("// エントリポイント", "// Entry point"),
    ("// prebuilt ダウンロード経路", "// Prebuilt download path"),
    ("// source-build 経路", "// Source build path"),
    ("// プラットフォーム検出", "// Platform detection"),
    ("// シンボル書き換え", "// Symbol rewriting"),
    ("// 外部リポジトリの git clone", "// Git clone external repository"),
    ("// libyuv CMakeLists.txt パッチ", "// libyuv CMakeLists.txt patch"),
    ("// Docs.rs 向けダミー bindings", "// Docs.rs dummy bindings"),

    # Doc comments - LibraryConfig
    ("/// 外部ライブラリのビルド・リンク・シンボル書き換えに必要な設定\n///\n/// 複数の外部ライブラリ (libyuv, libjpeg-turbo) を同じビルドフローで扱えるように、\n/// ライブラリごとに差分となる名前 / 拡張子 / CMake 変数を構造体に集約する。",
     "/// Settings for building, linking, and rewriting symbols of external libraries.\n///\n/// Groups per-library differences (name, extension, CMake defines) into a single struct."),
    ("    /// clone 先ディレクトリ名 兼 Cargo.toml の `[package.metadata.external-dependencies.<name>]` キー",
     "    /// Clone directory name and key in Cargo.toml's `[package.metadata.external-dependencies.<name>]`"),
    ("    /// `cargo::rustc-link-lib=static=<link_name>` に使う名前\n    ///\n    /// 汎用名 (例: `jpeg`) を直接使うと他クレートと衝突するため、必ず時雨堂専用名にする。",
     "    /// Name used for `cargo::rustc-link-lib=static=<link_name>`.\n    ///\n    /// Must use a Shiguredo-specific name to avoid conflicts with other crates."),
    ("    /// シンボル書き換え用プレフィックス (例: `shiguredo_yuv`)",
     "    /// Symbol rewrite prefix (e.g. `shiguredo_yuv`)"),
    ("    /// Unix 系での静的ライブラリファイル名 (CMake install 後)",
     "    /// Static library filename on Unix (after CMake install)"),
    ("    /// Windows での静的ライブラリファイル名 (CMake install 後)",
     "    /// Static library filename on Windows (after CMake install)"),
    ("    /// 共通 CMake 変数 (キー, 値)", "    /// Common CMake defines (key, value)"),
    ("    /// Windows MSVC 固有 CMake 変数 (キー, 値)", "    /// Windows MSVC-specific CMake defines (key, value)"),
    ("    /// true の場合、x86_64 ターゲットで NASM 必須", "    /// If true, NASM is required for x86_64 targets"),

    # LibraryConfig methods
    ("    /// CMake install 直後の **オリジナル名** の静的ライブラリファイル名を返す。\n    ///\n    /// 例: libyuv → `libyuv.a` / `yuv.lib`、libjpeg-turbo → `libjpeg.a` / `jpeg-static.lib`\n    /// シンボル書き換え前のファイル名なので、find_package(JPEG) などの cmake 連携で参照される。",
     "    /// Returns the **original** static library filename as produced by CMake install.\n    ///\n    /// Example: libyuv → `libyuv.a` / `yuv.lib`, libjpeg-turbo → `libjpeg.a` / `jpeg-static.lib`\n    /// Used before symbol rewriting, referenced by cmake integration."),
    ("    /// `OUT_DIR/lib/` に置く時雨堂プレフィックス付き静的ライブラリファイル名を返す。\n    ///\n    /// 例: libyuv → `libshiguredo_yuv.a` / `shiguredo_yuv.lib`\n    ///     libjpeg-turbo → `libshiguredo_jpeg.a` / `shiguredo_jpeg.lib`\n    /// シンボル書き換え後のリンク対象。`prebuilt` / `source-build` 両経路で同じ名前を使う。",
     "    /// Returns the Shiguredo-prefixed static library filename for `OUT_DIR/lib/`.\n    ///\n    /// Example: libyuv → `libshiguredo_yuv.a` / `shiguredo_yuv.lib`\n    ///     libjpeg-turbo → `libshiguredo_jpeg.a` / `shiguredo_jpeg.lib`\n    /// Used as the link target after symbol rewriting. Same name in both prebuilt and source-build paths."),

    # libyuv / libjpeg-turbo config doc comments
    ("/// libyuv 用の設定\n///\n/// libyuv にはタグが無いので Cargo.toml ではコミットハッシュで固定している。",
     "/// Configuration for libyuv\n///\n/// libyuv has no tags so the commit hash is pinned in Cargo.toml."),
    ("/// libjpeg-turbo 用の設定\n///\n/// MJPEG 系の libyuv 関数 (MJPGToI420 等) は libjpeg-turbo へのリンクが必要。\n/// CMAKE_MSVC_RUNTIME_LIBRARY は Rust の MSVC ターゲット (動的 CRT) と揃える。",
     "/// Configuration for libjpeg-turbo\n///\n/// MJPEG-related libyuv functions (MJPGToI420 etc.) require linking against libjpeg-turbo.\n/// CMAKE_MSVC_RUNTIME_LIBRARY matches Rust MSVC targets (dynamic CRT)."),

    # One-line comments in main()
    ("    // Cargo.toml か build.rs が更新されたら、依存ライブラリを再ビルドする",
     "    // Rebuild dependencies when Cargo.toml or build.rs changes"),
    ("    // 各種変数やビルドディレクトリのセットアップ", "    // Setup variables and build directories"),
    ("    // 各種メタデータを書き込む (libyuv の git URL とリビジョン)",
     "    // Write metadata (libyuv git URL and revision)"),
    ("        // Docs.rs 向けのビルドでは git clone ができないので build.rs の処理はスキップして、\n        // 代わりに、ドキュメント生成時に最低限必要な定義だけをダミーで出力している。\n        // See also: https://docs.rs/about/builds\n        //\n        // MJPG* 関数のシグネチャは bindgen で生成される C プロトタイプと揃える必要があり、\n        // libyuv ヘッダ (`convert.h` / `convert_argb.h`) を直接参照して維持する。",
     "        // Docs.rs builds cannot git clone, so skip build.rs processing.\n        // Instead, output dummy definitions needed for documentation generation.\n        // See also: https://docs.rs/about/builds\n        //\n        // MJPG* function signatures must match bindgen-generated C prototypes,\n        // maintained by referencing libyuv headers (`convert.h` / `convert_argb.h`)."),
    ("    // libyuv (依存する側) を先、libjpeg (依存される側) を後にリンクする",
     "    // Link libyuv (dependent) first, then libjpeg (dependency)"),
    ("    // libyuv は C++ コード (convert_jpeg.cc 等) を含むため C++ 標準ライブラリのリンクが必要",
     "    // libyuv includes C++ code (convert_jpeg.cc etc.) so link C++ standard library"),

    # Prebuilt download section
    ("// source-build feature が有効でなければ prebuilt を使う",
     "// Use prebuilt unless source-build feature is enabled"),
    ("/// prebuilt バイナリをダウンロードして展開する。\n///\n/// アーカイブには以下が含まれている前提:\n///   - lib/libshiguredo_yuv.a   (Windows: shiguredo_yuv.lib)\n///   - lib/libshiguredo_jpeg.a  (Windows: shiguredo_jpeg.lib)\n///   - bindings.rs\n///   - THIRD_PARTY_LICENSES",
     "/// Download and extract prebuilt binaries.\n///\n/// Archive is expected to contain:\n///   - lib/libshiguredo_yuv.a   (Windows: shiguredo_yuv.lib)\n///   - lib/libshiguredo_jpeg.a  (Windows: shiguredo_jpeg.lib)\n///   - bindings.rs\n///   - THIRD_PARTY_LICENSES"),
    ("    // curl でアーカイブをダウンロード", "    // Download archive with curl"),
    ("    // curl で SHA256 チェックサムをダウンロード", "    // Download SHA256 checksum with curl"),
    ("    // SHA256 を検証", "    // Verify SHA256"),
    ("    // tar で展開", "    // Extract with tar"),
    ("    // アーカイブに必要なファイルが含まれていることを確認する。\n    // prebuilt ファイル名は build_from_source 経路の出力と同一の `libshiguredo_*` 形式を使う。",
     "    // Verify the archive contains all required files.\n    // Prebuilt filenames match the `libshiguredo_*` format from source builds."),
    ("    // ライブラリファイルを OUT_DIR/lib/ にコピーする。\n    // (リリースビルド時にシンボル書き換えが済んでいる前提なので追加処理は不要)",
     "    // Copy library files to OUT_DIR/lib/.\n    // (Symbol rewriting is done in the release build, so no further processing needed)"),
    ("    // bindings.rs を OUT_DIR/ にコピー", "    // Copy bindings.rs to OUT_DIR/"),
    ("// SHA256 チェックサムを検証する", "// Verify SHA256 checksum"),
    ("// ファイルの SHA256 ハッシュを計算する", "// Compute SHA256 hash of a file"),
    ("            // macOS: shasum を使用", "            // macOS: use shasum"),
    ("            // Windows: certutil を使用", "            // Windows: use certutil"),
    ("            // Linux 他: sha256sum を使用", "            // Linux etc.: use sha256sum"),
    ("        // certutil 出力形式:", "        // certutil output format:"),
    ("        // shasum / sha256sum 出力形式: <hash>  <filename>", "        // shasum / sha256sum output format: <hash>  <filename>"),

    # Source build section
    ("/// libjpeg-turbo のビルド結果。\n///\n/// libyuv 側のビルド・リンクで参照する 2 つのパスをまとめる:\n///   - install_prefix: libyuv の cmake configure 時に `CMAKE_PREFIX_PATH` で渡し、\n///     libyuv 側の `find_package(JPEG)` を成功させて `HAVE_JPEG` を有効化する。\n///   - rename_map_path: libyuv.a 内の libjpeg 未定義参照シンボルを `shiguredo_jpeg_*` に\n///     書き換えるために使う objcopy 用リネームマップ。",
     "/// Build result of libjpeg-turbo.\n///\n/// Groups two paths needed by libyuv build/linking:\n///   - install_prefix: passed as `CMAKE_PREFIX_PATH` to libyuv cmake configure,\n///     enabling `find_package(JPEG)` and `HAVE_JPEG`.\n///   - rename_map_path: objcopy rename map for rewriting libjpeg undefined references\n///     in libyuv.a to `shiguredo_jpeg_*`."),
    ("/// ソースからビルドする\n///\n/// 全体のビルドフロー:\n///   1. libjpeg-turbo を clone → cmake build → install → コピー → 定義シンボル書き換え\n///   2. libyuv を clone → cmake build (HAVE_JPEG を有効化) → install → コピー\n///   3. libshiguredo_yuv.a に libjpeg のリネームマップを適用 (未定義参照を書き換え)\n///   4. libshiguredo_yuv.a の定義シンボルを `shiguredo_yuv_` で書き換える\n///   5. 4. のリネームマップを bindgen の ParseCallbacks に渡してバインディング生成",
     "/// Build from source.\n///\n/// Overall build flow:\n///   1. Clone libjpeg-turbo → cmake build → install → copy → rewrite defined symbols\n///   2. Clone libyuv → cmake build (enable HAVE_JPEG) → install → copy\n///   3. Apply jpeg rename map to libshiguredo_yuv.a (rewrite undefined references)\n///   4. Rewrite libshiguredo_yuv.a defined symbols with `shiguredo_yuv_` prefix\n///   5. Pass the rename map from step 4 to bindgen ParseCallbacks for binding generation"),
    ("    // 出力先 lib ディレクトリを準備する (yuv / jpeg の両方をここに集める)",
     "    // Prepare output lib directory (collects both yuv and jpeg)"),
    ("    // llvm-tools を 1 度だけ解決して使い回す (rustc 起動コスト削減)",
     "    // Resolve llvm-tools once and reuse (reduce rustc startup cost)"),
    ("    // ステップ 1, 2, 4: libjpeg-turbo をビルドして `shiguredo_jpeg_*` 化する",
     "    // Steps 1, 2, 4: build libjpeg-turbo and prefix with `shiguredo_jpeg_*`"),
    ("    // ステップ 3: libyuv を clone & cmake build & install する (HAVE_JPEG を有効化)",
     "    // Step 3: clone & cmake build & install libyuv (enable HAVE_JPEG)"),
    ("    // libyuv の util ツール (cpuid / yuvconvert / yuvconstants) はビルド対象から外す。\n    // `util/cpuid.c` には Intel APX 命令 (`vdpphps`) が含まれており、\n    // GitHub Actions の binutils ではアセンブルできないため。\n    // Rust バインディングからこれらツールは参照しないので静的ライブラリの機能には影響しない。",
     "    // Exclude libyuv util tools (cpuid / yuvconvert / yuvconstants) from the build.\n    // `util/cpuid.c` contains Intel APX instructions (`vdpphps`) that\n    // cannot be assembled by GitHub Actions' binutils.\n    // Rust bindings don't reference these tools, so static library functionality is unaffected."),
    ("    // libyuv の find_package(JPEG) に libjpeg-turbo の install prefix を渡す",
     "    // Pass libjpeg-turbo install prefix to libyuv's find_package(JPEG)"),
    ("    // ステップ 5: libyuv の install 出力を `OUT_DIR/lib/libshiguredo_yuv.a` にコピーする",
     "    // Step 5: copy libyuv install output to `OUT_DIR/lib/libshiguredo_yuv.a`"),
    ("    // ステップ 6: libshiguredo_yuv.a 内の libjpeg 未定義参照を `shiguredo_jpeg_*` に書き換える\n    // `--redefine-syms` は未定義参照シンボルも書き換えるため、jpeg リネームマップを\n    // libyuv.a に当てるだけで libyuv → libjpeg 呼び出しが `shiguredo_jpeg_*` に統一される",
     "    // Step 6: rewrite libjpeg undefined references in libshiguredo_yuv.a to `shiguredo_jpeg_*`\n    // `--redefine-syms` also rewrites undefined reference symbols, so applying the jpeg\n    // rename map to libyuv.a unifies all libyuv → libjpeg calls as `shiguredo_jpeg_*`"),
    ("    // ステップ 7: libshiguredo_yuv.a の定義シンボルを `shiguredo_yuv_` で書き換える",
     "    // Step 7: rewrite libshiguredo_yuv.a defined symbols with `shiguredo_yuv_` prefix"),
    ("    // bindings を生成する (libyuv 側のリネームマップを bindgen に渡す)",
     "    // Generate bindings (pass libyuv rename map to bindgen)"),
    ("        // libyuv ヘッダから推移的に libjpeg-turbo の型が混入することを防ぐ",
     "        // Prevent libjpeg-turbo types from leaking through libyuv headers transitively"),

    # build_libjpeg_turbo function
    ("/// libjpeg-turbo を clone → cmake build → install し、定義シンボルを書き換える。\n///\n/// 戻り値の `install_prefix` は libyuv の `find_package(JPEG)` に渡すために必要。\n/// `rename_map_path` は libyuv.a 内の libjpeg 未定義参照を書き換えるために必要。",
     "/// Clone, cmake build, install libjpeg-turbo, and rewrite defined symbols.\n///\n/// Returns `install_prefix` for libyuv's `find_package(JPEG)`.\n/// Returns `rename_map_path` for rewriting libjpeg undef references in libyuv.a."),
    ("    // x86_64 ターゲットでは NASM が必須", "    // NASM is required for x86_64 targets"),
    ("    // libjpeg-turbo を git clone する", "    // Git clone libjpeg-turbo"),
    ("    // CMake で build → install (install prefix: OUT_DIR/libjpeg-turbo-install/)",
     "    // CMake build → install (install prefix: OUT_DIR/libjpeg-turbo-install/)"),
    ("    // install 後の静的ライブラリは\n    //   Unix : <install>/lib/libjpeg.a\n    //   Windows: <install>/lib/jpeg-static.lib",
     "    // Static library after install:\n    //   Unix : <install>/lib/libjpeg.a\n    //   Windows: <install>/lib/jpeg-static.lib"),
    ("    // 最終リンク用の `libshiguredo_jpeg.a` を OUT_DIR/lib/ に作る\n    // (install 出力のオリジナルは libyuv ビルドの find_package(JPEG) でも参照させるので残す)",
     "    // Create `libshiguredo_jpeg.a` in OUT_DIR/lib/ for final linking\n    // (keep original install output for libyuv's find_package(JPEG) reference)"),
    ("    // 定義シンボルを `shiguredo_jpeg_` で書き換える。\n    // 戻り値の `bindgen_map` は libjpeg-turbo の API が Rust 側から呼ばれないので破棄するが、\n    // `map_file_path` は libyuv.a に同じマップを適用するために返す。",
     "    // Rewrite defined symbols with `shiguredo_jpeg_` prefix.\n    // Discard `bindgen_map` (libjpeg-turbo API is not called from Rust),\n    // but return `map_file_path` to apply the same map to libyuv.a."),

    # apply_cmake_defines, ensure_nasm_for
    ("/// `LibraryConfig` の cmake_defines を `shiguredo_cmake::Config` に流し込む。\n///\n/// Windows MSVC でビルドする場合は `cmake_defines_msvc` も追加する。",
     "/// Apply `LibraryConfig`'s cmake_defines to `shiguredo_cmake::Config`.\n///\n/// Also adds `cmake_defines_msvc` when building for Windows MSVC."),
    ("/// `LibraryConfig` が x86_64 で NASM 必須としていれば、NASM の存在を確認する。\n///\n/// NASM が見つからない場合は panic でビルドを停止する。",
     "/// Check that NASM is available if `LibraryConfig` requires it for x86_64.\n///\n/// Panics if NASM not found."),

    # Platform detection functions
    ("/// ターゲット OS が Windows かどうかを判定する。", "/// Returns whether the target OS is Windows."),
    ("/// ターゲット OS が macOS かどうかを判定する。", "/// Returns whether the target OS is macOS."),
    ("/// ターゲットの env (例: msvc / gnu) が `msvc` かどうかを判定する。", "/// Returns whether the target env (e.g. msvc / gnu) is `msvc`."),
    ("// CARGO_CFG_TARGET_OS + CARGO_CFG_TARGET_ARCH からプラットフォーム名を生成する",
     "// Generate platform name from CARGO_CFG_TARGET_OS + CARGO_CFG_TARGET_ARCH"),

    # Symbol rewriting section
    ("// 他のライブラリとのシンボル衝突を回避するため、静的ライブラリ内の全シンボルに\n// プレフィックスを付与する仕組み。\n//\n// llvm-nm / llvm-objcopy は rustup の llvm-tools コンポーネントに含まれるものを使用する。\n// rust-toolchain.toml に components = [\"llvm-tools\"] の記載が必要。\n//\n// プラットフォームごとのシンボル形式の違い:\n//   - macOS (Mach-O): シンボル先頭に `_` が付く (例: _I420ToNV12)\n//   - Linux (ELF): 先頭 `_` なし (例: I420ToNV12)\n//   - Windows x64 (COFF): 先頭 `_` なし (例: I420ToNV12)\n//\n// bindgen の generated_link_name_override は返した文字列に \\u{1} プレフィックスを\n// 自動付加する。\\u{1} はコンパイラに「この名前をそのまま使え（マングリングするな）」と\n// 指示するため、プラットフォーム固有のシンボル名 (macOS なら _shiguredo_yuv_I420ToNV12)\n// をそのまま返す必要がある。",
     "// Mechanism to prefix all symbols in static libraries to avoid collisions with other libraries.\n//\n// Uses llvm-nm / llvm-objcopy from rustup's llvm-tools component.\n// Requires components = [\"llvm-tools\"] in rust-toolchain.toml.\n//\n// Platform-specific symbol format differences:\n//   - macOS (Mach-O): symbols are prefixed with `_` (e.g. _I420ToNV12)\n//   - Linux (ELF): no `_` prefix (e.g. I420ToNV12)\n//   - Windows x64 (COFF): no `_` prefix (e.g. I420ToNV12)\n//\n// bindgen's generated_link_name_override prepends \\u{1} to returned strings.\n// \\u{1} tells the compiler to use the name as-is (no mangling),\n// so platform-specific symbol names must be returned directly."),
    ("/// llvm-nm / llvm-objcopy のパスを保持する", "/// Holds paths to llvm-nm / llvm-objcopy"),
    ("/// objcopy 用と bindgen 用の 2 つのリネームマップを保持する\n///\n/// 2 つのマップが必要な理由:\n///   - objcopy_map: ライブラリ内の実シンボル名を書き換えるため、プラットフォーム依存の名前を使う\n///   - bindgen_map: Rust コードからリンクする際の名前を指定するため、C シンボル名をキーにする",
     "/// Holds two rename maps: one for objcopy and one for bindgen.\n///\n/// Two maps are needed because:\n///   - objcopy_map: rewrites actual symbol names in the library (platform-dependent names)\n///   - bindgen_map: specifies link names for Rust code (C symbol names as keys)"),
    ("    /// llvm-objcopy の --redefine-syms 用マップ\n    ///\n    /// キー: 元のシンボル名 (例: macOS なら _I420ToNV12、Linux なら I420ToNV12)\n    /// 値: 書き換え後のシンボル名 (例: macOS なら _shiguredo_yuv_I420ToNV12)",
     "    /// Map for llvm-objcopy --redefine-syms\n    ///\n    /// Key: original symbol name (e.g. macOS _I420ToNV12, Linux I420ToNV12)\n    /// Value: rewritten symbol name (e.g. macOS _shiguredo_yuv_I420ToNV12)"),
    ("    /// bindgen の #[link_name] 用マップ\n    ///\n    /// キー: C シンボル名 (プラットフォーム非依存、例: I420ToNV12)\n    /// 値: 書き換え後のシンボル名 (プラットフォーム依存、例: macOS なら _shiguredo_yuv_I420ToNV12)\n    ///\n    /// bindgen は \\u{1} プレフィックスを付加してマングリングを抑制するため、\n    /// 値にはプラットフォーム固有のシンボル名を格納する必要がある。",
     "    /// Map for bindgen's #[link_name]\n    ///\n    /// Key: C symbol name (platform-independent, e.g. I420ToNV12)\n    /// Value: rewritten symbol name (platform-dependent, e.g. macOS _shiguredo_yuv_I420ToNV12)\n    ///\n    /// bindgen prepends \\u{1} to suppress mangling,\n    /// so values must be platform-specific symbol names."),
    ("/// bindgen の ParseCallbacks 実装\n///\n/// バインディング生成時に、書き換え後のシンボル名を `#[link_name = \"...\"]` として付与する。\n/// これにより lib.rs 側のコード変更なしでシンボル書き換えが透過的に動作する。",
     "/// bindgen ParseCallbacks implementation.\n///\n/// Applies rewritten symbol names as `#[link_name = \"...\"]` during binding generation.\n/// This enables transparent symbol rewriting without changing lib.rs code."),
    ("    /// C シンボル名 → 書き換え後シンボル名のマップ", "    /// C symbol name → rewritten symbol name map"),
    ("    /// bindgen がバインディングを生成する際に呼ばれるコールバック\n    ///\n    /// 戻り値が Some の場合、bindgen は #[link_name = \"\\u{1}<戻り値>\"] を生成する。\n    /// \\u{1} プレフィックスによりコンパイラのシンボルマングリングが抑制されるため、\n    /// 戻り値にはプラットフォーム固有のシンボル名を返す必要がある。",
     "    /// Callback invoked by bindgen when generating bindings.\n    ///\n    /// When Some is returned, bindgen generates #[link_name = \"\\u{1}<returned>\"]\n    /// The \\u{1} prefix suppresses compiler symbol mangling,\n    /// so the returned value must be a platform-specific symbol name."),
    ("/// `rename_defined_symbols` の戻り値。\n///\n/// bindgen 用コールバックと、生成したマップファイルのパスを併せて返す。\n/// マップファイルパスは別ライブラリ (例: libyuv.a) に同じマップを当てるために必要。",
     "/// Return value of `rename_defined_symbols`.\n///\n/// Returns both the bindgen callback and the generated map file path.\n/// The map file path is needed to apply the same map to another library (e.g. libyuv.a)."),
    ("/// 静的ライブラリの定義済み外部シンボルを収集し、プレフィックスを付与して書き換える。\n///\n/// 処理の流れ:\n///   1. llvm-nm で静的ライブラリの定義済み外部シンボルを収集する\n///   2. 収集したシンボルに対してリネームマップを生成する\n///   3. マップファイルを書き出し、llvm-objcopy でライブラリ内のシンボルを書き換える\n///   4. bindgen 用の ParseCallbacks とマップファイルのパスを返す",
     "/// Collect defined external symbols from a static library and rewrite with a prefix.\n///\n/// Process:\n///   1. Collect defined external symbols from static library via llvm-nm\n///   2. Generate rename map for collected symbols\n///   3. Write map file and rewrite symbols in the library via llvm-objcopy\n///   4. Return bindgen ParseCallbacks and map file path"),
    ("    // シンボル名の変換ルール\n    //   例 (yuv): I420ToNV12 → shiguredo_yuv_I420ToNV12\n    //   例 (jpeg): jpeg_create_decompress → shiguredo_jpeg_jpeg_create_decompress",
     "    // Symbol name transformation rule\n    //   Example (yuv): I420ToNV12 → shiguredo_yuv_I420ToNV12\n    //   Example (jpeg): jpeg_create_decompress → shiguredo_jpeg_jpeg_create_decompress"),

    # find_static_library
    ("/// 静的ライブラリのパスを `<lib_dir>/<unix_name>` または `<lib_dir>/<win_name>` で解決する。\n///\n/// `cfg!` ではなく `CARGO_CFG_TARGET_OS` を判定基準にすることでクロスコンパイル時の取り違えを避ける。",
     "/// Resolve static library path as `<lib_dir>/<unix_name>` or `<lib_dir>/<win_name>`.\n///\n/// Uses `CARGO_CFG_TARGET_OS` instead of `cfg!` to avoid cross-compilation confusion."),

    # get_rustc_sysroot
    ("/// rustc --print sysroot の結果を取得する\n///\n/// llvm-tools は rustup が管理する sysroot 配下にインストールされるため、\n/// sysroot のパスを取得して llvm-nm / llvm-objcopy の探索に使用する。",
     "/// Get rustc --print sysroot result.\n///\n/// llvm-tools are installed under rustup's sysroot,\n/// so we need the sysroot path to find llvm-nm / llvm-objcopy."),

    # Windows exe name
    ("/// Windows 対応の実行ファイル名を生成する\n///\n/// Windows では実行ファイルに .exe 拡張子が必要。ホスト OS 基準で判定する\n/// (llvm-tools はホスト上で動作するため)。",
     "/// Generate executable filename with Windows support.\n///\n/// Windows requires .exe extension. Judge by host OS (since llvm-tools run on the host)."),

    # discover_llvm_tools
    ("/// rustup の sysroot から llvm-nm / llvm-objcopy を探す\n///\n/// llvm-tools コンポーネントのバイナリは以下のパスに配置される:\n///   <sysroot>/lib/rustlib/<host>/bin/llvm-nm\n///   <sysroot>/lib/rustlib/<host>/bin/llvm-objcopy\n///\n/// rust-toolchain.toml に llvm-tools コンポーネントの記載が必要。\n///\n/// llvm-nm / llvm-objcopy はホスト上で実行するツールなので、クロスコンパイル時は\n/// TARGET ではなく HOST のパスから探す必要がある。",
     "/// Find llvm-nm / llvm-objcopy in rustup's sysroot.\n///\n/// llvm-tools binaries are located at:\n///   <sysroot>/lib/rustlib/<host>/bin/llvm-nm\n///   <sysroot>/lib/rustlib/<host>/bin/llvm-objcopy\n///\n/// Requires llvm-tools component in rust-toolchain.toml.\n///\n/// llvm-nm / llvm-objcopy run on the host, so during cross-compilation\n/// they must be found under the HOST path, not TARGET."),

    # collect_defined_external_symbols
    ("/// llvm-nm で静的ライブラリから定義済み外部シンボルを収集する\n///\n/// 出力にはオブジェクトファイル名 (例: planar_functions.cc.o:) も含まれるため、\n/// `is_c_identifier()` でフィルタリングして純粋なシンボル名のみを抽出する。",
     "/// Collect defined external symbols from a static library using llvm-nm.\n///\n/// The output includes object filenames (e.g. planar_functions.cc.o:),\n/// so `is_c_identifier()` filters to extract pure symbol names only."),

    # is_c_identifier
    ("/// C 識別子として有効かどうかを判定する\n///\n/// llvm-nm の --format=just-symbols 出力にはオブジェクトファイル名 (planar_functions.cc.o: 等) も\n/// 含まれるため、この関数で C 識別子のみをフィルタリングする。\n///\n/// macOS の Mach-O ではシンボル先頭に `_` が付くため、`_` で始まる文字列も受け入れる。",
     "/// Check if a string is a valid C identifier.\n///\n/// llvm-nm --format=just-symbols output includes object filenames,\n/// so this function filters for C identifiers only.\n///\n/// macOS Mach-O prefixes symbols with `_`, so strings starting with `_` are also accepted."),

    # build_symbol_rename_maps
    ("/// objcopy 用と bindgen 用のリネームマップを生成する",
     "/// Generate objcopy and bindgen rename maps"),

    # write_objcopy_rename_map
    ("/// --redefine-syms 用のマップファイルを書き出す\n///\n/// ファイル形式は 1 行に \"旧シンボル名 新シンボル名\" を空白区切りで記述する。",
     "/// Write a --redefine-syms map file.\n///\n/// Format: one line per entry, \"old_sym new_sym\" separated by whitespace."),
    ("    // 出力を決定的にするためソートする", "    // Sort for deterministic output"),

    # rewrite_archive_symbols
    ("/// llvm-objcopy でアーカイブ内のシンボルを書き換える\n///\n/// --redefine-syms はマップファイルに従ってシンボル名を一括置換する。\n/// `--redefine-syms` は未定義参照シンボルも書き換える点に注意。\n/// ライブラリファイルはインプレースで更新される。",
     "/// Rewrite symbols in an archive using llvm-objcopy.\n///\n/// --redefine-syms bulk-replaces symbol names according to the map file.\n/// Note: `--redefine-syms` also rewrites undefined reference symbols.\n/// Library file is updated in-place."),

    # git_clone_external_lib
    ("// 外部ライブラリのリポジトリを git clone する",
     "// Git clone the external library repository"),

    # patch section
    ("/// libyuv の `CMakeLists.txt` から util ツール (cpuid / yuvconvert / yuvconstants) のビルドを除外する。\n///\n/// 必要性:\n///   libyuv commit `d23308a2a7442be8e559b1b471862fd7588d6a57` 以降の `util/cpuid.c` には\n///   Intel APX 命令 (`vdpphps`) が含まれており、GitHub Actions の binutils ではアセンブルできない。\n///   Rust バインディングからは util ツールは参照しないので、静的ライブラリ (`libyuv.a`) には\n///   影響せずビルドをスキップできる。",
     "/// Exclude util tools (cpuid / yuvconvert / yuvconstants) from libyuv's CMakeLists.txt build.\n///\n/// Rationale:\n///   Since libyuv commit `d23308a2a7442be8e559b1b471862fd7588d6a57`, `util/cpuid.c`\n///   contains Intel APX instructions (`vdpphps`) that cannot be assembled by\n///   GitHub Actions' binutils. Rust bindings don't reference these util tools,\n///   so skipping their build doesn't affect the static library (`libyuv.a`)."),
    ("/// `CMakeLists.txt` の本文から util ツール関連の行 (add_executable / target_link_libraries /\n/// install) を取り除く。",
     "/// Remove util tool-related lines (add_executable / target_link_libraries / install) from CMakeLists.txt."),
    ("// Cargo.toml から依存ライブラリの Git URL とバージョンタグを取得する",
     "// Get Git URL and version tag for external library from Cargo.toml"),

    # Docs.rs section
    ("/// Docs.rs ビルド向けに最低限必要な型・関数定義を埋め込む。\n///\n/// MJPG* のシグネチャは libyuv の `convert.h` / `convert_argb.h` を直接参照しているため、\n/// libyuv 側でシグネチャが変わったときは Cargo.toml の commit hash bump と同時に\n/// ここも更新する必要がある。",
     "/// Embed minimal type and function definitions for Docs.rs builds.\n///\n/// MJPG* signatures are sourced from libyuv's `convert.h` / `convert_argb.h`,\n/// so when libyuv changes these signatures, this must be updated alongside\n/// the Cargo.toml commit hash bump."),
]

# --- src/lib.rs ---
FILES["src/lib.rs"] = [
    ("//! [libyuv] 画像変換・処理ライブラリの Rust バインディング\n//!\n//! [libyuv]: https://chromium.googlesource.com/libyuv/libyuv/",
     "//! Rust bindings for the [libyuv] image conversion and processing library\n//!\n//! [libyuv]: https://chromium.googlesource.com/libyuv/libyuv/"),

    ("/// ビルド時に参照したリポジトリ URL", "/// Repository URL referenced at build time"),
    ("/// ビルド時に参照したリポジトリのバージョン（タグ）", "/// Repository version (tag) referenced at build time"),
    ("/// エラー", "/// Error type"),

    ("/// スケール品質フィルタ", "/// Scale quality filter"),
    ("    /// なし（最も高速だが品質は最低）", "    /// No filtering (fastest but lowest quality)"),
    ("    /// 線形フィルタ（高速で適度な品質）", "    /// Linear filter (fast, moderate quality)"),
    ("    /// バイリニア（中程度の速度と品質）", "    /// Bilinear (moderate speed and quality)"),
    ("    /// ボックスフィルタ（中程度の速度、ダウンスケール時に有効）", "    /// Box filter (moderate speed, effective for downscaling)"),

    ("/// 回転モード", "/// Rotation mode"),
    ("    /// 回転なし（0 度）", "    /// No rotation (0 degrees)"),
    ("    /// 時計回りに 90 度回転", "    /// Rotate clockwise by 90 degrees"),
    ("    /// 180 度回転", "    /// Rotate 180 degrees"),
    ("    /// 時計回りに 270 度回転（反時計回り 90 度）", "    /// Rotate clockwise by 270 degrees (counter-clockwise 90)"),

    ("    /// 回転後の出力サイズを返す", "    /// Returns the output size after rotation"),

    ("/// 画像の幅と高さ", "/// Image width and height"),
    ("    /// 画像の幅", "    /// Image width"),
    ("    /// 画像の高さ", "    /// Image height"),
    ("/// 新しい画像サイズを作成", "/// Create a new ImageSize"),

    ("// ============================================================\n// バッファサイズ検証用の内部ヘルパー関数\n// ============================================================",
     "// ============================================================\n// Internal helpers for buffer size validation\n// ============================================================"),

    ("/// usize の値が c_int の範囲内であることを検証する",
     "/// Validate that a usize value fits within c_int range"),
    ("/// stride * height をオーバーフロー安全に計算する",
     "/// Compute stride * height with overflow safety"),

    # validate functions
    ("    // c_int 範囲チェック", "    // c_int range check"),
    ("    // stride >= 最小幅チェック", "    // stride >= minimum width check"),
    ("    // バッファサイズチェック (オーバーフロー安全)", "    // Buffer size check (overflow-safe)"),
    ("    // stride >= 最小幅チェック (16bit: ストライドは要素数、width はピクセル数)",
     "    // stride >= minimum width check (16bit: stride is element count, width is pixel count)"),
    ("    // UV はインターリーブなので最小幅 = ceil(width / uv_width_div) * 2",
     "    // UV is interleaved so min width = ceil(width / uv_width_div) * 2"),
    ("    // 16bit NV: UV はインターリーブ、最小要素数 = ceil(width / uv_width_div) * 2",
     "    // 16bit NV: UV is interleaved, min elements = ceil(width / uv_width_div) * 2"),

    # Macro section headers
    ("// ============================================================\n// 型定義マクロ\n// ============================================================",
     "// ============================================================\n// Type definition macros\n// ============================================================"),

    ("/// 3 プレーン YUV 画像型を定義するマクロ", "/// Macro to define 3-plane YUV image types"),
    ("            /// Y プレーンデータ", "            /// Y plane data"),
    ("            /// Y プレーンのストライド（行あたりのバイト数）", "            /// Y plane stride (bytes per row)"),
    ("            /// U プレーンデータ", "            /// U plane data"),
    ("            /// U プレーンのストライド", "            /// U plane stride"),
    ("            /// V プレーンデータ", "            /// V plane data"),
    ("            /// V プレーンのストライド", "            /// V plane stride"),
    ("            /// ソースバッファのバリデーション", "            /// Validate source buffers"),
    ("            /// 不変参照への変換", "            /// Convert to immutable reference"),
    ("            /// デスティネーションバッファのバリデーション", "            /// Validate destination buffers"),

    ("/// Y プレーンのみの画像型を定義するマクロ", "/// Macro to define Y-plane-only image types"),
    ("/// 2 プレーン NV 画像型を定義するマクロ", "/// Macro to define 2-plane NV image types"),
    ("            /// UV プレーンデータ（インターリーブ）", "            /// UV plane data (interleaved)"),
    ("            /// UV プレーンのストライド", "            /// UV plane stride"),
    ("/// パック形式画像型を定義するマクロ", "/// Macro to define packed image types"),
    ("            /// ピクセルデータ", "            /// Pixel data"),
    ("            /// ストライド（行あたりのバイト数）", "            /// Stride (bytes per row)"),
    ("/// 3 プレーン 16bit YUV 画像型を定義するマクロ", "/// Macro to define 3-plane 16bit YUV image types"),
    ("            /// Y プレーンのストライド（行あたりの要素数）", "            /// Y plane stride (elements per row)"),
    ("/// 2 プレーン 16bit NV 画像型を定義するマクロ", "/// Macro to define 2-plane 16bit NV image types"),
    ("/// パック形式 16bit 画像型を定義するマクロ", "/// Macro to define packed 16bit image types"),
    ("            /// ストライド（行あたりの要素数）", "            /// Stride (elements per row)"),

    # Image type section headers
    ("// ============================================================\n// 3 プレーン 8bit YUV 画像型\n// ============================================================",
     "// ============================================================\n// 3-plane 8bit YUV image types\n// ============================================================"),
    ("// 4:2:0 (UV 高さ = height / 2, UV 幅 = width / 2)", "// 4:2:0 (UV height = height / 2, UV width = width / 2)"),
    ("// 4:2:2 (UV 高さ = height, UV 幅 = width / 2)", "// 4:2:2 (UV height = height, UV width = width / 2)"),
    ("// 4:4:4 (UV 高さ = height, UV 幅 = width)", "// 4:4:4 (UV height = height, UV width = width)"),

    ("// ============================================================\n// Y プレーンのみの 8bit 画像型\n// ============================================================",
     "// ============================================================\n// Y-plane-only 8bit image types\n// ============================================================"),

    ("// ============================================================\n// 2 プレーン 8bit NV 画像型\n// ============================================================",
     "// ============================================================\n// 2-plane 8bit NV image types\n// ============================================================"),

    ("// ============================================================\n// パック形式 8bit 画像型\n// ============================================================",
     "// ============================================================\n// Packed 8bit image types\n// ============================================================"),
    ("// 4 bytes/pixel", "// 4 bytes/pixel"),
    ("// 3 bytes/pixel", "// 3 bytes/pixel"),
    ("// 2 bytes/pixel", "// 2 bytes/pixel"),

    ("// ============================================================\n// 3 プレーン 16bit YUV 画像型\n// ============================================================",
     "// ============================================================\n// 3-plane 16bit YUV image types\n// ============================================================"),

    ("// ============================================================\n// 2 プレーン 16bit NV 画像型\n// ============================================================",
     "// ============================================================\n// 2-plane 16bit NV image types\n// ============================================================"),

    ("// ============================================================\n// パック形式 16bit 画像型\n// ============================================================",
     "// ============================================================\n// Packed 16bit image types\n// ============================================================"),
]

# --- src/convert.rs ---
FILES["src/convert.rs"] = [
    ("//! フォーマット変換関数", "//! Format conversion functions"),
    ("// ============================================================\n// I420 <-> ARGB\n// ============================================================",
     "// ============================================================\n// I420 <-> ARGB\n// ============================================================"),
    ("/// I420 から ARGB への変換", "/// Convert I420 to ARGB"),
    ("/// ARGB から I420 への変換", "/// Convert ARGB to I420"),
    ("// ============================================================\n// I420 <-> ABGR\n// ============================================================",
     "// ============================================================\n// I420 <-> ABGR\n// ============================================================"),
    ("/// I420 から ABGR への変換", "/// Convert I420 to ABGR"),
    ("/// ABGR から I420 への変換", "/// Convert ABGR to I420"),
    ("// ============================================================\n// I420 <-> RGB24\n// ============================================================",
     "// ============================================================\n// I420 <-> RGB24\n// ============================================================"),
    ("/// RGB24 から I420 への変換", "/// Convert RGB24 to I420"),
    ("/// I420 から RGB24 への変換", "/// Convert I420 to RGB24"),
    ("// ============================================================\n// I420 <-> NV12\n// ============================================================",
     "// ============================================================\n// I420 <-> NV12\n// ============================================================"),
    ("/// NV12 から I420 への変換", "/// Convert NV12 to I420"),
    ("/// I420 から NV12 への変換", "/// Convert I420 to NV12"),
    ("// ============================================================\n// I420 <-> NV21\n// ============================================================",
     "// ============================================================\n// I420 <-> NV21\n// ============================================================"),
    ("/// NV21 から I420 への変換", "/// Convert NV21 to I420"),
    ("/// I420 から NV21 への変換", "/// Convert I420 to NV21"),
    ("// ============================================================\n// I420 <-> I422\n// ============================================================",
     "// ============================================================\n// I420 <-> I422\n// ============================================================"),
    ("/// I422 から I420 への変換", "/// Convert I422 to I420"),
    ("/// I420 から I422 への変換", "/// Convert I420 to I422"),
    ("// ============================================================\n// I420 <-> I444\n// ============================================================",
     "// ============================================================\n// I420 <-> I444\n// ============================================================"),
    ("/// I444 から I420 への変換", "/// Convert I444 to I420"),
    ("/// I420 から I444 への変換", "/// Convert I420 to I444"),
    ("// ============================================================\n// I422 <-> I444\n// ============================================================",
     "// ============================================================\n// I422 <-> I444\n// ============================================================"),
    ("/// I422 から I444 への変換", "/// Convert I422 to I444"),
    ("// ============================================================\n// NV12/NV21 <-> ARGB\n// ============================================================",
     "// ============================================================\n// NV12/NV21 <-> ARGB\n// ============================================================"),
    ("/// NV12 から ARGB への変換", "/// Convert NV12 to ARGB"),
    ("/// NV21 から ARGB への変換", "/// Convert NV21 to ARGB"),
    ("/// NV12 から ABGR への変換", "/// Convert NV12 to ABGR"),
    ("/// NV21 から ABGR への変換", "/// Convert NV21 to ABGR"),
    ("// ============================================================\n// ARGB <-> NV12/NV21\n// ============================================================",
     "// ============================================================\n// ARGB <-> NV12/NV21\n// ============================================================"),
    ("/// ARGB から NV12 への変換", "/// Convert ARGB to NV12"),
    ("/// ARGB から NV21 への変換", "/// Convert ARGB to NV21"),
    ("// ============================================================\n// NV12 <-> RGB24\n// ============================================================",
     "// ============================================================\n// NV12 <-> RGB24\n// ============================================================"),
    ("/// NV12 から RGB24 への変換", "/// Convert NV12 to RGB24"),
    ("/// NV21 から RGB24 への変換", "/// Convert NV21 to RGB24"),
    ("// ============================================================\n// I420 コピー\n// ============================================================",
     "// ============================================================\n// I420 copy\n// ============================================================"),
    ("/// I420 画像のコピー", "/// Copy I420 image"),
    ("// ============================================================\n// ARGB コピー・チャンネル変換\n// ============================================================",
     "// ============================================================\n// ARGB copy and channel conversion\n// ============================================================"),
    ("/// ARGB 画像のコピー", "/// Copy ARGB image"),
    ("/// ARGB から ABGR への変換", "/// Convert ARGB to ABGR"),
    ("/// ABGR から ARGB への変換", "/// Convert ABGR to ARGB"),
    ("/// ARGB から RGB24 への変換", "/// Convert ARGB to RGB24"),
    ("/// RGB24 から ARGB への変換", "/// Convert RGB24 to ARGB"),
    ("// ============================================================\n// I444 <-> NV12\n// ============================================================",
     "// ============================================================\n// I444 <-> NV12\n// ============================================================"),
    ("/// I444 から NV12 への変換", "/// Convert I444 to NV12"),
    ("/// I444 から NV21 への変換", "/// Convert I444 to NV21"),
    ("// ============================================================\n// I422 <-> NV21\n// ============================================================",
     "// ============================================================\n// I422 <-> NV21\n// ============================================================"),
    ("/// I422 から NV21 への変換", "/// Convert I422 to NV21"),
    ("// ============================================================\n// I420 <-> ARGB (I422/I444 経由)\n// ============================================================",
     "// ============================================================\n// I420 <-> ARGB (via I422/I444)\n// ============================================================"),
    ("/// I422 から ARGB への変換", "/// Convert I422 to ARGB"),
    ("/// I444 から ARGB への変換", "/// Convert I444 to ARGB"),
    ("/// I422 から ABGR への変換", "/// Convert I422 to ABGR"),
    ("/// I444 から ABGR への変換", "/// Convert I444 to ABGR"),
    ("// ============================================================\n// ARGB から YUV への変換\n// ============================================================",
     "// ============================================================\n// ARGB to YUV conversion\n// ============================================================"),
    ("/// ARGB から I422 への変換", "/// Convert ARGB to I422"),
    ("/// ARGB から I444 への変換", "/// Convert ARGB to I444"),
    ("// ============================================================\n// I444 <-> RGB24\n// ============================================================",
     "// ============================================================\n// I444 <-> RGB24\n// ============================================================"),
    ("/// I444 から RGB24 への変換", "/// Convert I444 to RGB24"),
    ("// ============================================================\n// I422 <-> RGB24\n// ============================================================",
     "// ============================================================\n// I422 <-> RGB24\n// ============================================================"),
    ("/// I422 から RGB24 への変換", "/// Convert I422 to RGB24"),
    ("// ============================================================\n// NV12 コピー\n// ============================================================",
     "// ============================================================\n// NV12 copy\n// ============================================================"),
    ("/// NV12 画像のコピー", "/// Copy NV12 image"),
    ("/// NV21 から NV12 への変換", "/// Convert NV21 to NV12"),
    ("// ============================================================\n// AR30 (10bit packed RGB)\n// ============================================================",
     "// ============================================================\n// AR30 (10-bit packed RGB)\n// ============================================================"),
    ("/// AR30 から ARGB への変換", "/// Convert AR30 to ARGB"),
    ("/// AR30 から ABGR への変換", "/// Convert AR30 to ABGR"),
    ("/// AR30 から AB30 への変換", "/// Convert AR30 to AB30"),
    ("/// ARGB から AR30 への変換", "/// Convert ARGB to AR30"),
    ("/// ABGR から AR30 への変換", "/// Convert ABGR to AR30"),
    ("// ============================================================\n// AR64 / AB64 (16bit per channel)\n// ============================================================",
     "// ============================================================\n// AR64 / AB64 (16-bit per channel)\n// ============================================================"),
    ("/// AR64 から ARGB への変換", "/// Convert AR64 to ARGB"),
    ("/// AR64 から AB64 への変換", "/// Convert AR64 to AB64"),
    ("/// ARGB から AR64 への変換", "/// Convert ARGB to AR64"),
    ("/// AB64 から ARGB への変換", "/// Convert AB64 to ARGB"),
    ("/// ARGB から AB64 への変換", "/// Convert ARGB to AB64"),
    ("/// AR64 チャンネルシャッフル\n///\n/// `shuffler` はチャンネルの並び替え順序を指定する 4 バイト配列",
     "/// AR64 channel shuffle\n///\n/// `shuffler` is a 4-byte array specifying channel reorder"),
    ("// ============================================================\n// 12bit 高ビット深度変換\n// ============================================================",
     "// ============================================================\n// 12-bit high bit depth conversion\n// ============================================================"),
    ("/// I012 (12bit I420) から I420 への変換", "/// Convert I012 (12-bit I420) to I420"),
    ("/// I012 (12bit I420) から P012 への変換", "/// Convert I012 (12-bit I420) to P012"),
    ("/// I420 から I012 (12bit I420) への変換", "/// Convert I420 to I012 (12-bit I420)"),
    ("/// I212 (12bit I422) から I420 への変換", "/// Convert I212 (12-bit I422) to I420"),
    ("/// I212 (12bit I422) から I422 への変換", "/// Convert I212 (12-bit I422) to I422"),
    ("/// I212 (12bit I422) から P212 への変換", "/// Convert I212 (12-bit I422) to P212"),
    ("/// I412 (12bit I444) から I420 への変換", "/// Convert I412 (12-bit I444) to I420"),
    ("/// I412 (12bit I444) から I444 への変換", "/// Convert I412 (12-bit I444) to I444"),
    ("/// P012 から I012 (12bit I420) への変換", "/// Convert P012 to I012 (12-bit I420)"),
    ("// ============================================================\n// I010 (10bit I420) 変換\n// ============================================================",
     "// ============================================================\n// I010 (10-bit I420) conversion\n// ============================================================"),
    ("/// I010 (10bit I420) から ARGB への変換", "/// Convert I010 (10-bit I420) to ARGB"),
    ("/// I010 (10bit I420) から ABGR への変換", "/// Convert I010 (10-bit I420) to ABGR"),
    ("/// I010 (10bit I420) から AR30 への変換", "/// Convert I010 (10-bit I420) to AR30"),
    ("/// I010 (10bit I420) から AB30 への変換", "/// Convert I010 (10-bit I420) to AB30"),
    ("/// I010 (10bit I420) から I420 (8bit) への変換", "/// Convert I010 (10-bit I420) to I420 (8-bit)"),
    ("/// I010 (10bit I420) から I410 (10bit I444) への変換", "/// Convert I010 (10-bit I420) to I410 (10-bit I444)"),
    ("/// I010 (10bit I420) から NV12 (8bit) への変換", "/// Convert I010 (10-bit I420) to NV12 (8-bit)"),
    ("/// I010 (10bit I420) から P010 への変換", "/// Convert I010 (10-bit I420) to P010"),
]

# --- src/compare.rs ---
FILES["src/compare.rs"] = [
    ("//! 画像品質比較関数", "//! Image quality comparison functions"),
    ("/// I420 画像間の PSNR（ピーク信号対雑音比）を計算する\n///\n/// 返り値は dB 単位の PSNR 値。同一画像の場合は `f64::INFINITY` を返す。",
     "/// Compute PSNR (peak signal-to-noise ratio) between I420 images\n///\n/// Returns PSNR in dB. Returns `f64::INFINITY` for identical images."),
    ("/// I420 画像間の SSIM（構造的類似性指標）を計算する\n///\n/// 返り値は 0.0 から 1.0 の範囲で、1.0 が完全に同一。",
     "/// Compute SSIM (structural similarity) between I420 images\n///\n/// Returns value in [0.0, 1.0], where 1.0 is identical."),
    ("/// 単一プレーンの PSNR（ピーク信号対雑音比）を計算する\n///\n/// ARGB 等のパックドフォーマットやグレースケール画像の品質比較に使用する。\n/// 返り値は dB 単位の PSNR 値。同一画像の場合は `f64::INFINITY` を返す。",
     "/// Compute PSNR for a single plane\n///\n/// Used for quality comparison of packed formats (e.g. ARGB) or grayscale images.\n/// Returns PSNR in dB. Returns `f64::INFINITY` for identical images."),
    ("/// 単一プレーンの SSIM（構造的類似性指標）を計算する\n///\n/// ARGB 等のパックドフォーマットやグレースケール画像の品質比較に使用する。\n/// 返り値は 0.0 から 1.0 の範囲で、1.0 が完全に同一。",
     "/// Compute SSIM for a single plane\n///\n/// Used for quality comparison of packed formats (e.g. ARGB) or grayscale images.\n/// Returns value in [0.0, 1.0], where 1.0 is identical."),
    ("    // c_int 範囲チェック", "    // c_int range check"),
    ("    // stride が width より小さい場合、libyuv が範囲外アクセスする",
     "    // When stride < width, libyuv performs out-of-bounds access"),
    ("    // オーバーフロー防止のため checked_mul を使用",
     "    // Use checked_mul to prevent overflow"),
    ("/// 2 つのバッファの二乗誤差の合計を計算する (stride なし)\n///\n/// stride を考慮せず、連続したバッファ同士を比較する。\n/// count バイト分のデータを比較する。",
     "/// Compute sum of square errors between two buffers (without stride)\n///\n/// Compares contiguous buffers without considering stride.\n/// Compares `count` bytes of data."),
    ("/// 2 つのバッファの二乗誤差の合計を計算する (stride 付き)",
     "/// Compute sum of square errors between two buffers (with stride)"),
    ("/// 二乗誤差の合計から PSNR 値を計算する",
     "/// Compute PSNR value from sum of square errors"),
    ("/// ハミング距離を計算する", "/// Compute Hamming distance"),
    ("/// DJB2 ハッシュを計算する", "/// Compute DJB2 hash"),
]

# --- src/planar.rs ---
FILES["src/planar.rs"] = [
    ("//! プレーン操作関数", "//! Plane operation functions"),
    ("// ============================================================\n// プレーンのコピーと塗りつぶし\n// ============================================================",
     "// ============================================================\n// Plane copy and fill\n// ============================================================"),
    ("/// プレーンのコピー", "/// Copy plane"),
    ("/// プレーンを指定値で塗りつぶし", "/// Fill plane with a specified value"),
    ("/// I400 (グレースケール) 画像のコピー", "/// Copy I400 (grayscale) image"),
    ("// ============================================================\n// UV プレーンの分割・結合\n// ============================================================",
     "// ============================================================\n// UV plane split and merge\n// ============================================================"),
    ("/// インターリーブ UV プレーンを U と V に分割する", "/// Split interleaved UV plane into U and V"),
    ("    // stride >= 最小幅チェック\n    // src_uv はインターリーブなので 1 行あたり width * 2 バイト必要",
     "    // stride >= minimum width check\n    // src_uv is interleaved so each row needs width * 2 bytes"),
    ("/// 個別の U と V プレーンをインターリーブ UV に結合する", "/// Merge separate U and V planes into interleaved UV"),
    ("    // src_u/v は 1 行あたり width バイト必要", "    // src_u/v needs width bytes per row"),
    ("    // dst_uv はインターリーブなので 1 行あたり width * 2 バイト必要", "    // dst_uv is interleaved so each row needs width * 2 bytes"),
    ("/// UV プレーンの U と V を入れ替える", "/// Swap U and V in an interleaved UV plane"),
    ("    // src/dst は UV インターリーブなので 1 行あたり width * 2 バイト必要",
     "    // src/dst is UV interleaved so each row needs width * 2 bytes"),
    ("// ============================================================\n// RGB プレーンの分割・結合\n// ============================================================",
     "// ============================================================\n// RGB plane split and merge\n// ============================================================"),
    ("/// RGB プレーンを R, G, B に分割する\n///\n/// width は 32 の倍数である必要がある。\n/// libyuv 内部の AVX2 端数処理 (ANY13 マクロ) にバッファオーバーフローのバグがあるため、\n/// 32 の倍数以外の width はサポートしない。",
     "/// Split RGB plane into R, G, B\n///\n/// width must be a multiple of 32.\n/// libyuv's AVX2 remainder handling (ANY13 macro) has a buffer overflow bug,\n/// so non-multiple-of-32 widths are not supported."),
    ("    // c_int 範囲チェック（width/height は src.validate 内でもチェックされるが、dst 用 stride はここで確認）",
     "    // c_int range check (width/height checked in src.validate; destination strides checked here)"),
    ("/// R, G, B プレーンを RGB に結合する", "/// Merge R, G, B planes into packed RGB"),
    ("    // c_int 範囲チェック（width/height は dst.validate 内でもチェックされるが、src 用 stride はここで確認）",
     "    // c_int range check (width/height checked in dst.validate; source strides checked here)"),
    ("// ============================================================\n// ミラー（左右反転）\n// ============================================================",
     "// ============================================================\n// Mirror (horizontal flip)\n// ============================================================"),
    ("/// I400 (グレースケール) 画像の左右反転", "/// Mirror I400 (grayscale) image horizontally"),
    ("/// I420 画像の左右反転", "/// Mirror I420 image horizontally"),
    ("/// NV12 画像の左右反転", "/// Mirror NV12 image horizontally"),
    ("/// ARGB 画像の左右反転", "/// Mirror ARGB image horizontally"),
    ("/// RGB24 画像の左右反転", "/// Mirror RGB24 image horizontally"),
    ("/// 単一プレーンの左右反転", "/// Mirror a single plane horizontally"),
    ("// ============================================================\n// ブレンド\n// ============================================================",
     "// ============================================================\n// Blend\n// ============================================================"),
    ("/// I420 画像のアルファブレンド\n///\n/// dst = src0 * alpha + src1 * (1 - alpha)",
     "/// Alpha blend I420 images\n///\n/// dst = src0 * alpha + src1 * (1 - alpha)"),
    ("    // alpha バッファの c_int 範囲チェック", "    // c_int range check for alpha buffer"),
    ("/// ARGB 画像のアルファブレンド\n///\n/// dst = src0 * src0.alpha + src1 * (1 - src0.alpha)",
     "/// Alpha blend ARGB images\n///\n/// dst = src0 * src0.alpha + src1 * (1 - src0.alpha)"),
    ("/// 単一プレーンのブレンド\n///\n/// dst = src0 * alpha / 256 + src1 * (256 - alpha) / 256",
     "/// Blend a single plane\n///\n/// dst = src0 * alpha / 256 + src1 * (256 - alpha) / 256"),
    ("// ============================================================\n// プレーン補間\n// ============================================================",
     "// ============================================================\n// Plane interpolation\n// ============================================================"),
    ("/// 2 つのプレーンを補間する\n///\n/// interpolation: 0 なら src0、255 なら src1、128 なら半々",
     "/// Interpolate two planes\n///\n/// interpolation: 0 = src0, 255 = src1, 128 = 50/50"),
    ("// ============================================================\n// ARGB 加工\n// ============================================================",
     "// ============================================================\n// ARGB processing\n// ============================================================"),
    ("/// ARGB 画像のアルファ値を事前乗算する（プリマルチプライドアルファ）",
     "/// Premultiply ARGB alpha (premultiplied alpha)"),
    ("/// ARGB 画像の事前乗算アルファを元に戻す", "/// Un-premultiply ARGB alpha"),
    ("/// ARGB 画像の色を指定色で暗くする（シェーディング）\n///\n/// `shade_value` は ARGB 形式の u32 で、各チャンネルの乗算値を指定する",
     "/// Darken ARGB image with a specified shade color\n///\n/// `shade_value` is an ARGB u32 specifying per-channel multipliers"),
    ("/// ARGB 画像をグレースケールに変換する（インプレース可能）",
     "/// Convert ARGB image to grayscale (in-place)"),
    ("/// ARGB 画像にセピア調の効果を適用する（インプレース可能）",
     "/// Apply sepia tone effect to ARGB image (in-place)"),
    ("// ============================================================\n// I420 矩形塗りつぶし\n// ============================================================",
     "// ============================================================\n// I420 rectangle fill\n// ============================================================"),
    ("/// I420 画像に矩形を描画する", "/// Draw a rectangle on I420 image"),
    ("    // 矩形が画像境界内に収まることを検証する", "    // Validate rectangle is within image bounds"),
    ("/// ARGB 画像に矩形を描画する", "/// Draw a rectangle on ARGB image"),
    ("    // 矩形パラメータの c_int 範囲チェック", "    // c_int range check for rectangle parameters"),
    ("// ============================================================\n// I420 / ARGB 補間\n// ============================================================",
     "// ============================================================\n// I420 / ARGB interpolation\n// ============================================================"),
    ("/// 2 つの I420 画像を補間する\n///\n/// `interpolation`: 0 なら src0、255 なら src1、128 なら半々",
     "/// Interpolate two I420 images\n///\n/// `interpolation`: 0 = src0, 255 = src1, 128 = 50/50"),
    ("/// 2 つの ARGB 画像を補間する\n///\n/// `interpolation`: 0 なら src0、255 なら src1、128 なら半々",
     "/// Interpolate two ARGB images\n///\n/// `interpolation`: 0 = src0, 255 = src1, 128 = 50/50"),
    ("/// 2 つの 16bit プレーンを補間する\n///\n/// `interpolation`: 0 なら src0、255 なら src1、128 なら半々",
     "/// Interpolate two 16-bit planes\n///\n/// `interpolation`: 0 = src0, 255 = src1, 128 = 50/50"),
    ("// ============================================================\n// エッジ検出（Sobel フィルタ）\n// ============================================================",
     "// ============================================================\n// Edge detection (Sobel filter)\n// ============================================================"),
    ("/// ARGB 画像に Sobel エッジ検出フィルタを適用する",
     "/// Apply Sobel edge detection filter to ARGB image"),
    ("/// ARGB 画像に Sobel エッジ検出フィルタを適用し、結果をプレーンに出力する",
     "/// Apply Sobel edge detection to ARGB and output to a plane"),
    ("/// ARGB 画像に Sobel XY エッジ検出フィルタを適用する",
     "/// Apply Sobel XY edge detection filter to ARGB image"),
    ("// ============================================================\n// ARGB カラー変換・行列演算\n// ============================================================",
     "// ============================================================\n// ARGB color conversion and matrix operations\n// ============================================================"),
    ("/// ARGB 画像にカラーマトリックスを適用する\n///\n/// `matrix_argb` は 4x4 の変換行列（行優先、16 要素）",
     "/// Apply color matrix to ARGB image\n///\n/// `matrix_argb` is a 4x4 transformation matrix (row-major, 16 elements)"),
    ("/// RGB カラーマトリックスをインプレースで適用する\n///\n/// `matrix_rgb` は 3x3 の変換行列（9 要素）",
     "/// Apply RGB color matrix in-place\n///\n/// `matrix_rgb` is a 3x3 transformation matrix (9 elements)"),
    ("/// ARGB 画像に多項式変換を適用する\n///\n/// `poly` は各チャンネルに対する 4 次多項式の係数（最低 16 要素）",
     "/// Apply polynomial transform to ARGB image\n///\n/// `poly` is a 4th-degree polynomial coefficient array (at least 16 elements)"),
    ("// ============================================================\n// ARGB 算術演算\n// ============================================================",
     "// ============================================================\n// ARGB arithmetic operations\n// ============================================================"),
    ("/// 2 つの ARGB 画像をピクセル単位で加算する", "/// Add two ARGB images pixel-wise"),
    ("/// 2 つの ARGB 画像をピクセル単位で減算する", "/// Subtract two ARGB images pixel-wise"),
    ("/// 2 つの ARGB 画像をピクセル単位で乗算する", "/// Multiply two ARGB images pixel-wise"),
    ("// ============================================================\n// ARGB ブラー・累積和\n// ============================================================",
     "// ============================================================\n// ARGB blur and cumulative sum\n// ============================================================"),
    ("/// ARGB 画像にボックスブラーを適用する\n///\n/// `cumsum` は累積和計算用のバッファ。`stride32_cumsum` は i32 単位のストライド。\n/// `radius` はブラーの半径。",
     "/// Apply box blur to ARGB image\n///\n/// `cumsum` is a buffer for cumulative sum. `stride32_cumsum` is stride in i32 units.\n/// `radius` is the blur radius."),
    ("    // cumsum は i32 要素で 1 行あたり width * 4 要素必要 (ARGB の各チャンネル分)",
     "    // cumsum needs width * 4 i32 elements per row (one per ARGB channel)"),
    ("/// ARGB 画像の累積和を計算する", "/// Compute cumulative sum of ARGB image"),
    ("    // cumsum は i32 要素で 1 行あたり width * 4 要素必要", "    // cumsum needs width * 4 i32 elements per row"),
]

# --- src/rotate.rs ---
FILES["src/rotate.rs"] = [
    ("//! 回転関数", "//! Rotation functions"),
    # Section headers
    ("// ============================================================\n// 10bit 回転\n// ============================================================",
     "// ============================================================\n// 10-bit rotation\n// ============================================================"),
    ("// ============================================================\n// Android / NV12 回転\n// ============================================================",
     "// ============================================================\n// Android / NV12 rotation\n// ============================================================"),
    ("// ============================================================\n// I422 / I444 回転\n// ============================================================",
     "// ============================================================\n// I422 / I444 rotation\n// ============================================================"),
    ("// ============================================================\n// 16bit プレーン回転\n// ============================================================",
     "// ============================================================\n// 16-bit plane rotation\n// ============================================================"),
    ("// ============================================================\n// 固定角度回転（90 / 180 / 270）\n// ============================================================",
     "// ============================================================\n// Fixed-angle rotation (90 / 180 / 270)\n// ============================================================"),
    ("// ============================================================\n// UV 分割回転\n// ============================================================",
     "// ============================================================\n// UV split rotation\n// ============================================================"),
    ("// ============================================================\n// 転置\n// ============================================================",
     "// ============================================================\n// Transpose\n// ============================================================"),
]

# --- src/scale.rs ---
FILES["src/scale.rs"] = [
    ("//! スケーリング関数", "//! Scaling functions"),
    ("// I420 / I422 / I444 8bit スケーリング", "// I420 / I422 / I444 8-bit scaling"),
    ("// 高ビット深度スケーリング（12bit / 16bit）", "// High bit depth scaling (12-bit / 16-bit)"),
    ("// プレーンスケーリング（8bit / 12bit / 16bit）", "// Plane scaling (8-bit / 12-bit / 16-bit)"),
    ("// NV12 / NV24 スケーリング", "// NV12 / NV24 scaling"),
    ("// UV スケーリング", "// UV scaling"),
    ("// ARGB スケーリング", "// ARGB scaling"),
]


def apply_replacements(content, replacements):
    """Apply a list of (old, new) replacements to content."""
    for old, new in replacements:
        if old in content:
            content = content.replace(old, new)
    return content


def main():
    for rel_path, replacements in FILES.items():
        filepath = os.path.join(BASE, rel_path)
        if not os.path.exists(filepath):
            print(f"WARNING: {filepath} not found, skipping")
            continue
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        new_content = apply_replacements(content, replacements)
        if new_content != content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f"Updated: {rel_path}")
        else:
            print(f"No changes: {rel_path}")


if __name__ == "__main__":
    main()
