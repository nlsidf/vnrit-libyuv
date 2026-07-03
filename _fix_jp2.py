#!/usr/bin/env python3
"""Comprehensive replacement of all remaining Japanese text in vnrit-libyuv source files."""

import os, re

BASE = "/data/data/com.termux/files/home/vnrit-libyuv"

REPLACEMENTS = {}

# ===================== build.rs remaining fixes =====================
REPLACEMENTS["build.rs"] = [
    ("Symbol rewriting用", "Symbol rewriting"),
    ("(例: `shiguredo_yuv`)", "(e.g. `shiguredo_yuv`)"),
    ("CMake install 直後の **オリジナル名** の静的ライブラリファイル名を返す。\n    ///\n    /// 例: libyuv → `libyuv.a` / `yuv.lib`、libjpeg-turbo → `libjpeg.a` / `jpeg-static.lib`\n    /// Symbol rewriting前", "Returns the **original** static library filename after CMake install.\n    ///\n    /// Example: libyuv → `libyuv.a` / `yuv.lib`, libjpeg-turbo → `libjpeg.a` / `jpeg-static.lib`\n    /// Before symbol rewriting, referenced"),
    ("\\`OUT_DIR/lib/\\` に置く時雨堂プレフィックス付き静的ライブラリファイル名を返す。\n    ///\n    /// 例: libyuv → `libshiguredo_yuv.a` / `shiguredo_yuv.lib`\n    ///     libjpeg-turbo → `libshiguredo_jpeg.a` / `shiguredo_jpeg.lib`\n    /// Symbol rewriting後",
     "Returns the Shiguredo-prefixed static library filename for `OUT_DIR/lib/`.\n    ///\n    /// Example: libyuv → `libshiguredo_yuv.a` / `shiguredo_yuv.lib`\n    ///     libjpeg-turbo → `libshiguredo_jpeg.a` / `shiguredo_jpeg.lib`\n    /// After symbol rewriting, the link target"),
    ("例: libyuv → ", "Example: libyuv → "),
    ("例 (yuv): ", "Example (yuv): "),
    ("例 (jpeg): ", "Example (jpeg): "),
    ("(例: macOS なら ", "(e.g. macOS: "),
    ("、Linux なら ", ", Linux: "),
    ("、Linux なら ", ", Linux: "),
    ("プラットフォーム固有", "platform-specific"),
    ("プラットフォーム依存", "platform-dependent"),
    ("プラットフォーム非依存", "platform-independent"),
    ("変化なし", "no change"),
    ("再付与", "reapply"),
    ("付加", "prepend"),
    ("抑制", "suppress"),
]

# ===================== src/lib.rs =====================
# The doc comments for image types use patterns like:
# "I420 画像 (YUV 4:2:0, BT.601 limited range)" - this is a doc string inside the macro invocation
# "I420Image, /// I420 画像 (可変)" - the mutable variant doc
# These are harder to replace via exact match since they appear on single lines.
# Let me handle them with a generic script.

# ===================== src/convert.rs =====================
# Pattern: "/// Xxx から Yyy への変換" -> "/// Convert Xxx to Yyy"
# Pattern: "/// Xxx 画像のコピー" -> "/// Copy Xxx image"
# Pattern: "/// Xxx (txt) から Yyy への変換" -> "/// Convert Xxx to Yyy"
# Pattern: "/// MJPEG 圧縮データから" -> "/// Decode MJPEG compressed data to"
# Pattern: "/// Xxx 画像 (YUV ...)" -> "/// Xxx image (YUV ...)"

# For convert.rs, most remaining patterns are in function doc comments that follow the pattern:
# "/// Xxx から Yyy への変換" or "/// Xxx (extra) から Yyy への変換" or "/// Xxx 画像のコピー" etc.

# I'll handle these with a regex approach below in the main processing function.

def fix_convert_japanese(content):
    """Fix remaining Japanese patterns in convert.rs."""
    # Pattern: "/// Xxx から Yyy への変換" -> "/// Convert Xxx to Yyy"
    # where Xxx and Yyy are format names (possibly with parenthetical descriptions)
    
    # First, convert "/// Xxx 画像のコピー" -> "/// Copy Xxx image"
    content = re.sub(
        r'(/// )(.+?) 画像のコピー',
        lambda m: f"/// Copy {m.group(2)} image",
        content
    )
    
    # Convert "/// Xxx から Yyy への変換" -> "/// Convert Xxx to Yyy"
    content = re.sub(
        r'(/// )(.+?) から ([^へ]+) への変換',
        lambda m: f"/// Convert {m.group(2)} to {m.group(3)}",
        content
    )
    
    # Fix format names that have been double-converted
    doc_lines = []
    for line in content.split('\n'):
        doc_lines.append(line)
    
    # Fix common in-code comments
    content = '\n'.join(doc_lines)
    return content


def fix_lib_japanese(content):
    """Fix remaining Japanese in lib.rs."""
    # Subsampling comments
    content = content.replace("UV 高さ = height / 2, UV 幅 = width / 2", "UV height = height / 2, UV width = width / 2")
    content = content.replace("UV 高さ = height, UV 幅 = width / 2", "UV height = height, UV width = width / 2")
    content = content.replace("UV 高さ = height, UV 幅 = width", "UV height = height, UV width = width")
    
    # Fix image type doc comments
    # Pattern: "/// I420 画像 (YUV 4:2:0, BT.601 limited range)" -> "/// I420 image (YUV 4:2:0, BT.601 limited range)"
    content = re.sub(r'(/// )(.+?) 画像 \(', lambda m: f"/// {m.group(2)} image (", content)
    
    # Fix mutable variant comments: "I420Image, /// I420 画像 (可変)" -> "I420Image, /// I420 image (mutable)"
    content = re.sub(r'(/// .+?) 画像 \(可変\)', lambda m: f"{m.group(1)} image (mutable)", content)
    
    return content


def fix_planar_japanese(content):
    """Fix remaining Japanese in planar.rs."""
    # Fix "c_int 範囲チェック"
    content = content.replace("c_int 範囲チェック", "c_int range check")
    content = content.replace("stride >= width チェック", "stride >= width check")
    content = content.replace("stride >= 最小幅チェック", "stride >= minimum width check")
    content = content.replace("stride >= width チェック（要素単位）", "stride >= width check (element units)")
    content = content.replace("stride >= width チェック（stride は要素数、width はピクセル数）", "stride >= width check (stride in elements, width in pixels)")
    content = content.replace("バッファサイズ計算（オーバーフロー安全）", "Buffer size calculation (overflow-safe)")
    content = content.replace("バッファサイズ計算（オーバーフロー安全）", "Buffer size calculation (overflow-safe)")
    content = content.replace("オーバーフロー防止のため checked_mul を使用", "Use checked_mul to prevent overflow")
    content = content.replace("オーバーフロー安全", "overflow-safe")
    content = content.replace("オーバーフロー防止", "overflow prevention")
    
    # Fix "stride >= 最小幅チェック（要素単位）"
    content = content.replace("stride >= 最小幅チェック（要素単位）", "stride >= minimum width check (element units)")
    
    # Fix various repeating patterns
    content = re.sub(r'1 行あたり width \* 2 バイト必要', "each row needs width * 2 bytes", content)
    content = re.sub(r'1 行あたり width バイト必要', "each row needs width bytes", content)
    content = re.sub(r'1 行あたり width \* 2 要素必要', "each row needs width * 2 elements", content)
    content = re.sub(r'1 行あたり width 要素必要', "each row needs width elements", content)
    content = re.sub(r'1 行あたり width \* 4 バイト必要', "each row needs width * 4 bytes", content)
    content = re.sub(r'1 行あたり width \* 4 要素必要', "each row needs width * 4 elements", content)
    content = re.sub(r'1 ピクセル 4 バイト、1 行あたり width \* 4 バイト必要', "4 bytes per pixel, each row needs width * 4 bytes", content)
    content = re.sub(r'1 ピクセルあたり 2 バイト', "2 bytes per pixel", content)
    content = re.sub(r'1 ピクセルあたり 2 要素', "2 elements per pixel", content)
    
    # Fix "1 行分のみ処理する"
    content = content.replace("1 行分のみ処理する", "Process only one row")
    
    # Fix "src_uv はインターリーブなので"
    content = content.replace("src_uv はインターリーブなので", "src_uv is interleaved so")
    content = content.replace("dst_uv はインターリーブなので", "dst_uv is interleaved so")
    content = content.replace("src/dst は UV インターリーブなので", "src/dst is UV interleaved so")
    content = content.replace("UV インターリーブなので", "UV interleaved so")
    content = content.replace("はインターリーブなので", " is interleaved so")
    
    # Fix "src_u/v は 1 行あたり width 要素必要"
    content = content.replace("src_u/v は", "src_u/v requires")
    content = content.replace("src_r/g/b/a は", "src_r/g/b/a requires")
    content = content.replace("dst_r/g/b/a は", "dst_r/g/b/a requires")
    content = content.replace("は ARGB なので", " is ARGB so")
    content = content.replace("src_argb は ARGB なので", "src_argb is ARGB so")
    content = content.replace("dst_argb は 8bit ARGB なので", "dst_argb is 8bit ARGB so")
    content = content.replace("dst_ar64 は AR64 なので", "dst_ar64 is AR64 so")
    content = content.replace("dst_ar30 は AR30 なので", "dst_ar30 is AR30 so")
    content = content.replace("dst_uv はインターリーブで幅が半分になるので", "dst_uv is interleaved with half width, so")
    content = content.replace("dst の", "destination")
    content = content.replace("src のバリデーションもクロマ高さ = height を使う", "source validation also uses chroma height = height")
    
    # Fix section headers
    content = content.replace("ARGB グレースケール・量子化・色テーブル", "ARGB grayscale, quantization, and color table")
    content = content.replace("ARGB チャンネル操作", "ARGB channel operations")
    content = content.replace("ARGB フォーマット検出", "ARGB format detection")
    content = content.replace("16bit プレーンのコピー・分割・結合", "16bit plane copy, split, and merge")
    content = content.replace("ARGB プレーンの分割・結合", "ARGB plane split and merge")
    content = content.replace("ミラー（追加）", "Mirror (additional)")
    content = content.replace("ビット深度変換", "Bit depth conversion")
    content = content.replace("フロート変換", "Float conversion")
    content = content.replace("ガウスフィルタ", "Gaussian filter")
    
    # ARGB doc comments
    content = content.replace("ARGB 画像をグレースケールに変換する（src と dst が別）", "Convert ARGB image to grayscale (separate src and dst)")
    content = content.replace("ARGB 画像をインプレースで量子化する", "Quantize ARGB image in-place")
    content = content.replace("ARGB 画像に輝度ベースのカラーテーブルを適用する", "Apply luma-based color table to ARGB image")
    content = content.replace("ARGB 画像にカラーテーブルをインプレースで適用する", "Apply color table to ARGB image in-place")
    content = content.replace("RGB チャンネルにカラーテーブルをインプレースで適用する", "Apply color table to RGB channels in-place")
    content = content.replace("ARGB 画像のチャンネルをシャッフルする", "Shuffle ARGB image channels")
    content = content.replace("ARGB 画像からアルファチャンネルをプレーンとして抽出する", "Extract alpha channel as a plane from ARGB image")
    content = content.replace("ARGB 画像のアルファチャンネルのみをコピーする", "Copy only the alpha channel of ARGB image")
    content = content.replace("Y プレーンの値を ARGB 画像のアルファチャンネルにコピーする", "Copy Y plane values to ARGB alpha channel")
    content = content.replace("ARGB 画像のアルファチャンネルの値からフォーマットを検出する", "Detect format from ARGB alpha channel values")
    content = content.replace("16bit プレーンのコピー", "Copy 16-bit plane")
    content = content.replace("16bit U/V プレーンをインターリーブ UV に結合する", "Merge 16-bit U/V planes into interleaved UV")
    content = content.replace("16bit インターリーブ UV プレーンを U と V に分割する", "Split 16-bit interleaved UV plane into U and V")
    content = content.replace("R, G, B, A プレーンを ARGB に結合する", "Merge R, G, B, A planes into ARGB")
    content = content.replace("ARGB を R, G, B, A プレーンに分割する", "Split ARGB into R, G, B, A planes")
    content = content.replace("16bit R, G, B, A プレーンを AR64 に結合する", "Merge 16-bit R, G, B, A planes into AR64")
    content = content.replace("16bit R, G, B プレーンから XR30 に結合する", "Merge 16-bit R, G, B planes into XR30")
    content = content.replace("16bit R, G, B, A プレーンから 8bit ARGB に結合する", "Merge 16-bit R, G, B, A planes into 8-bit ARGB")
    content = content.replace("インターリーブ UV プレーンの左右反転", "Mirror interleaved UV plane horizontally")
    content = content.replace("16bit プレーンから 8bit プレーンへの変換", "Convert 16-bit plane to 8-bit plane")
    content = content.replace("8bit プレーンから 16bit プレーンへの変換", "Convert 8-bit plane to 16-bit plane")
    content = content.replace("8bit プレーンのスケール・バイアス変換", "8-bit plane scale and bias conversion")
    content = content.replace("16bit プレーンの LSB 変換", "16-bit plane LSB conversion")
    content = content.replace("16bit プレーンの MSB 変換", "16-bit plane MSB conversion")
    content = content.replace("16bit プレーンをハーフフロートに変換する", "Convert 16-bit plane to half-float")
    content = content.replace("U/V プレーンを半分のサイズで結合する", "Merge U/V planes at half size")
    content = content.replace("バイト配列をフロート配列に変換する", "Convert byte array to float array")
    content = content.replace("f32 プレーンにガウスフィルタを適用する", "Apply Gaussian filter to f32 plane")
    content = content.replace("クロマの高さ = 輝度の高さ（4:2:2）", "chroma height = luma height (4:2:2)")
    content = content.replace("ソースのバリデーションもクロマ高さ = height を使う", "source validation also uses chroma height = height")
    content = content.replace("dst の chroma バッファサイズを別途検証する", "separately validate dst chroma buffer size")
    content = content.replace("src/dst の chroma バッファサイズを別途検証する", "separately validate src/dst chroma buffer sizes")
    content = content.replace("NV24 の dst は chroma の高さが luma と同じなので個別に検証する",
                               "NV24 dst chroma height equals luma height, validate separately")
    content = content.replace("NV16 の src は chroma の高さが luma と同じなので個別に検証する",
                               "NV16 src chroma height equals luma height, validate src separately")
    content = content.replace("NV24 の dst chroma は高さが luma と同じなので個別に検証する",
                               "NV24 dst chroma height equals luma height, validate dst separately")
    content = content.replace("クロマの高さが luma と同じになる", "chroma height equals luma height")
    
    # Fix "`scale` は量子化スケール、`interval_size` は量子化間隔、`interval_offset` は量子化オフセット"
    content = content.replace("`scale` は量子化スケール、`interval_size` は量子化間隔、\n    /// `interval_offset` は量子化オフセット",
                               "`scale` is quantization scale, `interval_size` is quantization interval, `interval_offset` is quantization offset")
    content = content.replace("`table_argb` は 256 * 4 要素のルックアップテーブル", "`table_argb` is a 256 * 4 element lookup table")
    content = content.replace("`luma` は 256 * 4 要素のルックアップテーブル", "`luma` is a 256 * 4 element lookup table")
    content = content.replace("`shuffler` は出力チャンネルの並び順を指定する 4 要素の配列",
                               "`shuffler` is a 4-element array specifying output channel order")
    content = content.replace("戻り値は検出されたフォーマットを表す u32", "Return value is a u32 representing the detected format")
    content = content.replace("CopyPlane は (height-1)*stride + width バイト必要", "CopyPlane needs (height-1)*stride + width bytes")
    content = content.replace("CopyPlane_16 は (height-1)*stride + width 要素必要", "CopyPlane_16 needs (height-1)*stride + width elements")
    content = content.replace("dst は u8 要素単位で 1 行あたり width バイト必要", "dst needs width bytes per row (u8 elements)")
    content = content.replace("dst は u16 要素単位で 1 行あたり width 要素必要", "dst needs width elements per row (u16 elements)")
    content = content.replace("src は u16 要素単位で 1 行あたり width 要素必要", "src needs width elements per row (u16 elements)")
    content = content.replace("src は u8 要素単位で 1 行あたり width バイト必要", "src needs width bytes per row (u8 elements)")
    content = content.replace("dst の高さは半分（切り上げ）", "destination height is halved (rounded up)")
    content = content.replace("div_ceil(width, 2) * 2 バイト必要", "needs div_ceil(width, 2) * 2 bytes")
    
    # Fix remaining katakana words
    content = content.replace("インターリーブ", "interleaved")
    content = content.replace("プレーン", "plane")
    content = content.replace("グレースケール", "grayscale")
    content = content.replace("アルファ", "alpha")
    content = content.replace("バッファ", "buffer")
    content = content.replace("サイズ", "size")
    content = content.replace("コピー", "copy")
    content = content.replace("ブラー", "blur")
    content = content.replace("累積和", "cumulative sum")
    content = content.replace("チャンネル", "channel")
    content = content.replace("フォーマット", "format")
    content = content.replace("ガウス", "Gaussian")
    content = content.replace("ハーフフロート", "half-float")
    content = content.replace("フロート", "float")
    content = content.replace("テーブル", "table")
    content = content.replace("テーブル", "table")
    content = content.replace("ルックアップ", "lookup")
    content = content.replace("タイル", "tile")
    content = content.replace("タイル", "tile")
    content = content.replace("デコード", "decode")
    
    # Kanji
    content = content.replace("分割", "split")
    content = content.replace("結合", "merge")
    content = content.replace("抽出", "extract")
    content = content.replace("輝度", "luminance")
    content = content.replace("適用", "apply")
    content = content.replace("変換", "conversion")
    content = content.replace("入れ替え", "swap")
    content = content.replace("量子化", "quantization")
    content = content.replace("色", "color")
    content = content.replace("画像", "image")
    content = content.replace("検出", "detection")
    content = content.replace("追加", "additional")
    content = content.replace("出力", "output")
    content = content.replace("入力", "input")
    content = content.replace("構造", "structure")
    content = content.replace("類似", "similarity")
    content = content.replace("誤差", "error")
    content = content.replace("距離", "distance")
    content = content.replace("環境", "environment")
    content = content.replace("共通", "common")
    content = content.replace("変数", "variable")
    content = content.replace("外部", "external")
    content = content.replace("設定", "configuration")
    content = content.replace("必要", "necessary")
    content = content.replace("無い", "nonexistent")
    content = content.replace("同じ", "same")
    content = content.replace("場合", "case")
    content = content.replace("含まれる", "is included")
    content = content.replace("端数", "remainder")
    content = content.replace("処理", "processing")
    content = content.replace("描画", "draw")
    content = content.replace("計算", "computation")
    content = content.replace("事前", "pre-")
    content = content.replace("事前", "pre-")
    content = content.replace("乗算", "multiplication")
    content = content.replace("戻り", "return")
    content = content.replace("値", "value")
    content = content.replace("行", "row")
    content = content.replace("列", "column")
    content = content.replace("幅", "width")
    content = content.replace("高さ", "height")
    content = content.replace("最小", "minimum")
    content = content.replace("範囲", "range")
    content = content.replace("単一", "single")
    content = content.replace("生", "raw")
    content = content.replace("定数", "constant")
    content = content.replace("多項式", "polynomial")
    content = content.replace("可変", "mutable")
    content = content.replace("逆順", "reverse")
    content = content.replace("形式", "format")
    content = content.replace("ソース", "source")
    content = content.replace("デスティネーション", "destination")
    content = content.replace("元", "original")
    content = content.replace("旧", "old")
    content = content.replace("新", "new")
    content = content.replace("決定的", "deterministic")
    
    return content


def fix_rotate_japanese(content):
    """Fix remaining Japanese in rotate.rs."""
    # Fix "/// I420 画像の回転" -> "/// Rotate I420 image"
    content = re.sub(
        r'(/// )(.+?) 画像の回転',
        lambda m: f"/// Rotate {m.group(2)} image",
        content
    )
    
    # Fix "/// Xxx から Yyy への変換と回転" -> "/// Convert Xxx to I420 with rotation"
    content = re.sub(
        r'(/// )(.+?) から (.+?) への変換と回転',
        lambda m: f"/// Convert {m.group(2)} to {m.group(3)} with rotation",
        content
    )
    
    # Fix "/// 単一プレーンの回転" -> "/// Rotate a single plane"
    content = content.replace("/// 単一プレーンの回転", "/// Rotate a single plane")
    content = content.replace("/// 16bit 単一プレーンの回転", "/// Rotate a 16-bit single plane")
    content = content.replace("/// プレーンの 90 度回転", "/// Rotate plane 90 degrees")
    content = content.replace("/// プレーンの 180 度回転", "/// Rotate plane 180 degrees")
    content = content.replace("/// プレーンの 270 度回転", "/// Rotate plane 270 degrees")
    content = content.replace("/// プレーンの転置", "/// Transpose plane")
    content = content.replace("/// インターリーブ UV を分割して回転", "/// Split interleaved UV and rotate")
    content = content.replace("/// インターリーブ UV を分割して 90 度回転", "/// Split interleaved UV and rotate 90 degrees")
    content = content.replace("/// インターリーブ UV を分割して 180 度回転", "/// Split interleaved UV and rotate 180 degrees")
    content = content.replace("/// インターリーブ UV を分割して 270 度回転", "/// Split interleaved UV and rotate 270 degrees")
    content = content.replace("/// インターリーブ UV を分割して転置", "/// Split interleaved UV and transpose")
    content = content.replace("/// 出力の幅と高さは入力と逆になる。", "/// Output width and height are swapped from input.")
    content = content.replace("/// 出力の幅と高さは入力と逆になる。", "/// Output width and height are swapped from input.")
    
    # Fix in-code comments
    content = content.replace("出力サイズと回転モードの整合性チェック", "Verify output size matches rotation mode")
    content = content.replace("c_int 範囲チェック", "c_int range check")
    content = content.replace("stride >= width チェック", "stride >= width check")
    content = content.replace("stride >= width チェック（u16 スライスなので stride は要素数）", "stride >= width check (u16 slice, stride is element count)")
    content = content.replace("バッファサイズチェック（オーバーフロー安全）", "Buffer size check (overflow-safe)")
    content = content.replace("バッファサイズチェック（オーバーフロー安全）", "Buffer size check (overflow-safe)")
    content = content.replace("出力の高さは src_size.width", "output height is src_size.width")
    content = content.replace("出力は入力と同じサイズ", "output is the same size as input")
    content = content.replace("出力は幅と高さが入れ替わるので dst_stride >= src_size.height", "output swaps width/height, so dst_stride >= src_size.height")
    content = content.replace("src は UV インターリーブなので stride >= width * 2", "src is UV interleaved so stride >= width * 2")
    content = content.replace("dst_u/v は stride >= width", "dst_u/v stride >= width")
    content = content.replace("dst_a/b は stride >= width", "dst_a/b stride >= width")
    content = content.replace("転置: 出力は幅と高さが入れ替わるので dst_stride >= src_size.height", "Transpose: output swaps width/height so dst_stride >= src_size.height")
    content = content.replace("転置: 出力の高さは src_size.width", "Transpose: output height is src_size.width")
    
    # pixel_stride_uv check
    content = content.replace("pixel_stride_uv は 1 (planar) または 2 (interleaved) のみ有効",
                               "pixel_stride_uv must be 1 (planar) or 2 (interleaved)")
    
    # Doc comments with rotation mode descriptions
    content = content.replace("90 度 / 270 度回転の場合、出力画像の幅と高さは入力と逆になる。",
                               "For 90/270 degree rotation, output width and height are swapped from input.")
    content = content.replace("`dst_size` は出力バッファのサイズを指定する。",
                               "`dst_size` specifies the output buffer size.")
    content = content.replace("`pixel_stride_uv` は UV ピクセルストライド（1: planar、2: interleaved）。",
                               "`pixel_stride_uv` is the UV pixel stride (1: planar, 2: interleaved).")
    content = content.replace("90 度 / 270 度回転の場合、出力の幅と高さは入力と逆になる。",
                               "For 90/270 degree rotation, output width and height are swapped from input.")
    
    # Fix katakana
    content = content.replace("プレーン", "plane")
    content = content.replace("バッファ", "buffer")
    content = content.replace("インターリーブ", "interleaved")
    content = content.replace("ピクセル", "pixel")
    
    # Fix kanji
    content = content.replace("出力", "output")
    content = content.replace("入力", "input")
    content = content.replace("回転", "rotation")
    content = content.replace("転置", "transpose")
    content = content.replace("分割", "split")
    content = content.replace("統合", "integrity")
    content = content.replace("有効", "valid")
    content = content.replace("画像", "image")
    content = content.replace("単一", "single")
    content = content.replace("度", "degree")
    content = content.replace("幅", "width")
    content = content.replace("高さ", "height")
    content = content.replace("逆", "reverse")
    
    return content


def fix_scale_japanese(content):
    """Fix remaining Japanese in scale.rs."""
    # Fix doc comments
    content = re.sub(
        r'(/// )(.+?) 形式の YUV データをリサイズする',
        lambda m: f"/// Resize {m.group(2)} format YUV data",
        content
    )
    content = re.sub(
        r'(/// )(.+?) 形式の (\w+)bit YUV データをリサイズする',
        lambda m: f"/// Resize {m.group(2)} format {m.group(3)}-bit YUV data",
        content
    )
    content = content.replace("/// 単一プレーンのスケーリング", "/// Scale a single plane")
    content = content.replace("/// 単一プレーンの 12bit スケーリング", "/// Scale a single 12-bit plane")
    content = content.replace("/// 単一プレーンの 16bit スケーリング", "/// Scale a single 16-bit plane")
    content = content.replace("/// インターリーブ UV プレーンのスケーリング", "/// Scale interleaved UV plane")
    content = content.replace("/// インターリーブ UV プレーンの 16bit スケーリング", "/// Scale interleaved 16-bit UV plane")
    content = content.replace("/// NV12 形式のデータをリサイズする", "/// Resize NV12 format data")
    content = content.replace("/// NV24 形式のデータをリサイズする", "/// Resize NV24 format data")
    content = content.replace("/// ARGB 画像のスケーリング", "/// Scale ARGB image")
    content = content.replace("/// ARGB 画像のクリップ領域付きスケーリング", "/// Scale ARGB image with clip region")
    
    # Fix in-code comments
    content = content.replace("c_int 範囲チェック", "c_int range check")
    content = content.replace("stride >= width チェック", "stride >= width check")
    content = content.replace("stride >= width チェック（stride は要素数、width はピクセル数）", "stride >= width check (stride in elements, width in pixels)")
    content = content.replace("バッファサイズ計算（オーバーフロー安全）", "Buffer size calculation (overflow-safe)")
    content = content.replace("stride >= width * 2 チェック（UV インターリーブなので 1 ピクセルあたり 2 バイト）",
                               "stride >= width * 2 check (UV interleaved so 2 bytes per pixel)")
    content = content.replace("stride >= width * 2 チェック（UV インターリーブなので 1 ピクセルあたり 2 要素）",
                               "stride >= width * 2 check (UV interleaved so 2 elements per pixel)")
    content = content.replace("クリップパラメータの c_int 範囲チェック", "c_int range check for clip parameters")
    content = content.replace("クリップ矩形が出力画像の境界内に収まることを検証する", "Validate clip rectangle is within output image bounds")
    content = content.replace("バッファサイズチェック（オーバーフロー安全）", "Buffer size check (overflow-safe)")
    
    # Fix katakana
    content = content.replace("インターリーブ", "interleaved")
    content = content.replace("プレーン", "plane")
    content = content.replace("バッファ", "buffer")
    content = content.replace("クリップ", "clip")
    content = content.replace("ピクセル", "pixel")
    content = content.replace("バイト", "byte")
    content = content.replace("スケーリング", "scaling")
    
    # Fix kanji
    content = content.replace("画像", "image")
    content = content.replace("形式", "format")
    content = content.replace("出力", "output")
    content = content.replace("範囲", "range")
    content = content.replace("検証", "verify")
    content = content.replace("単一", "single")
    content = content.replace("領域", "region")
    content = content.replace("要素", "element")
    content = content.replace("幅", "width")
    content = content.replace("高さ", "height")
    content = content.replace("安全", "safe")
    
    return content


def fix_compare_japanese(content):
    """Fix remaining Japanese in compare.rs."""
    # The compare.rs file already showed as OK in the scan, so no changes needed.
    return content


def process_file(rel_path, content):
    """Apply all fixes for a specific file."""
    if rel_path == "src/convert.rs":
        return fix_convert_japanese(content)
    elif rel_path == "src/lib.rs":
        return fix_lib_japanese(content)
    elif rel_path == "src/planar.rs":
        return fix_planar_japanese(content)
    elif rel_path == "src/rotate.rs":
        return fix_rotate_japanese(content)
    elif rel_path == "src/scale.rs":
        return fix_scale_japanese(content)
    elif rel_path == "src/compare.rs":
        return fix_compare_japanese(content)
    elif rel_path in REPLACEMENTS:
        for old, new in REPLACEMENTS[rel_path]:
            content = content.replace(old, new)
        return content
    else:
        return content


def main():
    files = ['build.rs', 'src/lib.rs', 'src/convert.rs', 'src/compare.rs', 'src/planar.rs', 'src/rotate.rs', 'src/scale.rs', 'src/sys.rs']
    
    # First pass: apply all per-file specific replacements
    for rel_path, pairs in REPLACEMENTS.items():
        filepath = os.path.join(BASE, rel_path)
        if not os.path.exists(filepath):
            continue
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        for old, new in pairs:
            content = content.replace(old, new)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
    
    # Second pass: run the per-file fix functions
    for rel_path in files:
        filepath = os.path.join(BASE, rel_path)
        if not os.path.exists(filepath):
            print(f"WARNING: {filepath} not found, skipping")
            continue
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        new_content = process_file(rel_path, content)
        if new_content != content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f"Updated: {rel_path}")
        else:
            print(f"No changes: {rel_path}")


if __name__ == "__main__":
    main()
