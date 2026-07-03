# vnrit-libyuv

Rust bindings for Google's [libyuv](https://chromium.googlesource.com/libyuv/libyuv/) — image conversion and processing library.

Fork of [shiguredo/libyuv-rs](https://github.com/shiguredo/libyuv-rs) with Android build fixes.

## Key Features

- Source build via CMake (default, enabled via `source-build` feature)
- YUV / RGB format conversion (244 functions)
- Image scaling
- Image rotation (0 / 90 / 180 / 270 degrees)
- Image mirroring
- Image quality comparison (PSNR / SSIM)
- Alpha blending
- High bit depth (10bit / 12bit / 16bit) support
- HDR formats (AR30 / AR64 / AB64)
- Hardware formats (Android420 / MM21 / MT2T) support

## Android Build Fixes

This fork addresses the following issues when building on Android (Termux):

- Uses system cmake directly instead of downloading via `shiguredo_cmake`
- External dependency git URLs point to Gitee mirrors (accessible from China)
- `get_target_platform()` supports `android` target
- C++ standard library linking works on Android (`libc++`)
- `detect_linux_distro()` falls back gracefully on Android

## Build

```bash
cargo build --features source-build
```

Requires:
- Rust toolchain with `llvm-tools` component
- C / C++ compiler
- CMake
- curl, git, tar, sha256sum

## License

Apache-2.0
