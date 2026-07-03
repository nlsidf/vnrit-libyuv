#!/usr/bin/env python3
"""Replace remaining Japanese text ONLY within comment lines in vnrit-libyuv source files."""

import os

BASE = "/data/data/com.termux/files/home/vnrit-libyuv"

def is_comment_line(line):
    """Check if a line is a comment (//, ///, //!)."""
    stripped = line.lstrip()
    return stripped.startswith("//")

def replace_katakana_kanji(text):
    """Replace common katakana and kanji words within a text (only applied to comment content)."""
    replacements = [
        # Katakana words
        ("インターリーブ", "interleaved"),
        ("プレーン", "plane"),
        ("グレースケール", "grayscale"),
        ("アルファ", "alpha"),
        ("バッファ", "buffer"),
        ("サイズ", "size"),
        ("コピー", "copy"),
        ("ブラー", "blur"),
        ("チャンネル", "channel"),
        ("フォーマット", "format"),
        ("ガウス", "Gaussian"),
        ("テーブル", "table"),
        ("タイル", "tile"),
        ("デコード", "decode"),
        ("ソース", "source"),
        ("スケール", "scale"),
        ("クリップ", "clip"),
        ("ピクセル", "pixel"),
        ("バイト", "byte"),
        ("要素", "element"),
        ("ルックアップ", "lookup"),
        ("ベース", "-based"),
        ("インプレース", "in-place"),
        ("スケーリング", "scaling"),
        ("オーバーフロー", "overflow"),
        ("セピア", "sepia"),
        ("ハーフフロート", "half-float"),
        ("フロート", "float"),
        ("パラメータ", "parameter"),
        ("アーカイブ", "archive"),
        ("ターゲット", "target"),
        ("プラットフォーム", "platform"),
        ("プレフィックス", "prefix"),
        ("マクロ", "macro"),
        ("マップ", "map"),
        ("バリデーション", "validation"),
        ("シンボル", "symbol"),
        ("リンク", "link"),
        ("リビジョン", "revision"),
        ("リネーム", "rename"),
        ("リサイズ", "resize"),
        ("エラー", "error"),
        ("マングリング", "mangling"),
        ("コンパイラ", "compiler"),
        ("ビルド", "build"),
        ("ビルド", "build"),
        ("インストール", "install"),
        ("バイナリ", "binary"),
        ("メタデータ", "metadata"),
        ("ユーティリティ", "utility"),
        ("ツール", "tool"),
        ("ホスト", "host"),
        ("クロス", "cross"),
        ("コンパイル", "compilation"),
        ("コールバック", "callback"),
        ("ライブラリ", "library"),
        ("バインディング", "binding"),
        ("リリース", "release"),
        ("ヘッダ", "header"),
        ("オフセット", "offset"),
        ("キャッシュ", "cache"),
        ("コンポーネント", "component"),
        ("レコード", "record"),
        ("フィルタ", "filter"),
        ("ブラー", "blur"),
        ("累積和", "cumulative sum"),
        ("累積", "cumulative"),
        ("多項式", "polynomial"),
        ("色", "color"),
        ("画像", "image"),
        ("検出", "detection"),
        ("追加", "additional"),
        ("出力", "output"),
        ("入力", "input"),
        ("構造", "structure"),
        ("類似", "similarity"),
        ("誤差", "error"),
        ("距離", "distance"),
        ("環境", "environment"),
        ("共通", "common"),
        ("変数", "variable"),
        ("外部", "external"),
        ("設定", "configuration"),
        ("必要", "necessary"),
        ("戻り", "return"),
        ("分割", "split"),
        ("結合", "merge"),
        ("抽出", "extract"),
        ("適用", "apply"),
        ("変換", "conversion/channel"),
        ("入れ替え", "swap"),
        ("量子化", "quantization"),
        ("描画", "draw"),
        ("計算", "computation"),
        ("事前", "pre-"),
        ("乗算", "multiplication"),
        ("範囲", "range"),
        ("単一", "single"),
        ("定数", "constant"),
        ("可変", "mutable"),
        ("逆順", "reverse order"),
        ("形式", "format"),
        ("検証", "verify"),
        ("識別", "identifier"),
        ("未定義", "undefined"),
        ("全体", "overall"),
        ("書き換え", "rewrite"),
        ("書き出し", "write out"),
        ("収集", "collect"),
        ("処理", "processing"),
        ("判定", "determine"),
        ("生成", "generate"),
        ("配置", "located"),
        ("削減", "reduction"),
        ("汎用", "generic"),
        ("固定", "pin"),
        ("衝突", "collision"),
        ("付与", "apply/prefix"),
        ("除去", "remove"),
        ("再利用", "reuse"),
        ("少数", "few"),
        ("重複", "duplicate"),
        ("既定", "default"),
        ("負荷", "overhead"),
        ("幅", "width"),
        ("高さ", "height"),
        ("最小", "minimum"),
        ("元", "original"),
        ("旧", "old"),
        ("新", "new"),
        ("決定的", "deterministic"),
        ("存在", "exists"),
        ("方向", "direction"),
        ("順序", "order"),
        ("度", "degree"),
        ("逆", "swapped/reverse"),
        ("安全", "safe"),
        ("回転", "rotation"),
    ]
    for old, new in replacements:
        text = text.replace(old, new)
    return text


def process_comment_text(text):
    """Process comment text to replace Japanese-only strings with English."""
    # Only process text that starts with //, ///, //!
    lines = text.split('\n')
    new_lines = []
    for line in lines:
        if is_comment_line(line):
            # Extract the comment part
            stripped = line.lstrip()
            prefix_len = len(line) - len(stripped)
            indent = line[:prefix_len]
            
            # Determine comment prefix
            if stripped.startswith("//!"):
                comment_marker = "//!"
            elif stripped.startswith("///"):
                comment_marker = "///"
            else:
                comment_marker = "//"
            
            # Content after the comment marker(s)
            content = stripped[len(comment_marker):]
            
            # Only apply Japanese replacements to the content
            new_content = replace_katakana_kanji(content)
            
            new_line = indent + comment_marker + new_content
            new_lines.append(new_line)
        else:
            new_lines.append(line)
    return '\n'.join(new_lines)


def main():
    files = ['build.rs', 'src/lib.rs', 'src/convert.rs', 'src/compare.rs', 'src/planar.rs', 'src/rotate.rs', 'src/scale.rs']
    
    for rel_path in files:
        filepath = os.path.join(BASE, rel_path)
        if not os.path.exists(filepath):
            print(f"WARNING: {filepath} not found, skipping")
            continue
        
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        new_content = process_comment_text(content)
        
        if new_content != content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_content)
            print(f"Updated: {rel_path}")
        else:
            print(f"No changes: {rel_path}")


if __name__ == "__main__":
    main()
