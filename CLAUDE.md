# DASH (Drone Animation System for HASH) — Claude Code 引き継ぎ資料

## ローカル環境

### パス

| 項目 | パス |
|------|------|
| xdev68kツールチェーン | `D:/dev/xdev68k`（MSYS2上では `/d/dev/xdev68k`） |
| 環境変数 | `XDEV68K_DIR=/d/dev/xdev68k` |
| HASHソースコード | プロジェクトルート `hash-src/` |
| run68実行ファイル | `$XDEV68K_DIR/run68/run68.exe` |

### MSYS2制約

**重要:** xdev68kのビルドツールチェーン（GCCクロスコンパイラ、HAS060.X、hlk301.x）およびrun68はすべてMSYS2環境上で動作する。Claude Codeから直接MSYS2を実行することはできないため、以下のワークフローで進める。

1. **Claude Codeの役割:** ソースコード生成、Makefile作成、設定ファイル生成、解析・変換スクリプト作成
2. **ユーザーに依頼する作業:** MSYS2ターミナルでのビルド実行（`make`）、run68でのHASH.X実行、実行結果やエラーログの共有
3. **依頼の仕方:** ユーザーにMSYS2で実行すべきコマンドを具体的に提示し、結果を貼り付けてもらう

例:
```
以下のコマンドをMSYS2ターミナルで実行してください:

cd /d/dev/dash
export XDEV68K_DIR=/d/dev/xdev68k
make clean && make
$XDEV68K_DIR/run68/run68 HASH.X TEST.Hsh TEST_OUT

実行結果とエラーがあれば貼り付けてください。
```

## プロジェクト概要

X68000用レイトレーシングツール「HASH.X」（Oh!X 1991年1月号付録、作者: 一圓 亨）のシーンデータ（.Hsh）から、ドローン風カメラワークのアニメーションMP4を生成するパイプライン。

## Kiro仕様書

本プロジェクトは以下の3つのKiro形式仕様書に基づく。コード実装前に必ず読むこと。

- `requirements.md` — 要件定義（機能要件FR-1〜FR-6、非機能要件、受け入れ基準）
- `design.md` — 設計書（HASHフォーマット仕様、カメラパスJSON、スプライン設計、アーキテクチャ）
- `tasks.md` — タスク計画（Phase 0〜6、ゲート条件）

## Phase 0 成果（完了済み）

### img_save 出力形式 — 確定

XM6 TypeGエミュレータ上でHASH.Xを実行し、出力形式を特定済み。

- **形式:** ヘッダなしVRAMベタダンプ
- **エンディアン:** ビッグエンディアン
- **ピクセルフォーマット:** 16bit `RRRRRGGGGGBBBBB0`（最下位ビット未使用）
- **拡張子と解像度:**

| 拡張子 | 解像度 | ファイルサイズ |
|--------|--------|---------------|
| `.GL0` | 256×256 | 131,072 bytes (128KB) |
| `.GL3` | 512×512 | 524,288 bytes (512KB) |

- **検証:** BASLLS.GL0（256×256、16bit色）をPNG変換し、XM6画面表示と色一致を確認済み

### 5bit→8bit色変換

```python
r8 = (r5 << 3) | (r5 >> 2)
g8 = (g5 << 3) | (g5 >> 2)
b8 = (b5 << 3) | (b5 >> 2)
```

### アスペクト比補正

X68000のCRTはピクセルアスペクト比1.5:1（横長）のため、正方形ピクセルに変換するには垂直方向を2/3にリサイズする。

- 512×512 → 512×341
- 256×256 → 256×171

## HASH.Xソースコード構成

Oh!X 1991年1月号付録。K&R C（1990年作、OS-9/X68000両対応）。

| ファイル | 役割 | run68対応 |
|----------|------|-----------|
| `hash.c` | メイン。`read_data()`, `trace()`, `Ray_Trace()` | ○ 変更不要 |
| `hash_sub.c` | `intsct()`, `rendering()`, `shadowing()` | ○ 変更不要 |
| `vector.c` | ベクトル演算（`sqrt`のみ） | ○ 変更不要 |
| `frame.c` | 画面制御・ファイル保存 | **✗ 差し替え必要** |
| `differ.c` | OS差分吸収（`getime`, `_errmsg`, `cls`） | **✗ 差し替え必要** |
| `hash.h` | メインヘッダ | ○ |
| `vector.h` | ベクトル型定義・マクロ | ○ |
| `frame.h` | フレームバッファAPI定義 | ○ |
| `differ.h` | OS差分ヘッダ | △ 一部修正 |

### 計算コアが使う関数

`hash.c`と`hash_sub.c`は標準Cライブラリのみ使用: `fopen`, `fclose`, `fscanf`, `fprintf`, `printf`, `malloc`, `free`, `exit`, `sqrt`, `cos`, `log`, `exp`, `pow`, `fabs`, `floor`

### frame.cが使うXCライブラリ関数（run68非対応）

```
screen()     — 画面モード設定
palet()      — パレット設定
fill()       — 矩形塗りつぶし
pset()       — ピクセル描画
wipe()       — 画面クリア
get()        — VRAM読み出し
img_save()   — 画像保存
```

### differ.cが使うXCライブラリ関数（run68非対応）

```
b_dateS()    — 日付文字列取得 (<basic0.h>)
b_timeS()    — 時刻文字列取得 (<basic0.h>)
```

## run68対応方針

### 基本戦略

frame.cとdiffer.cのみ差し替え。計算コア（hash.c, hash_sub.c, vector.c）は一切変更しない。

### frame.c差し替え版の設計

```c
// メモリ上にフレームバッファを確保
static unsigned short *framebuf;  // 16bit RGB
static int d_width, d_height;

double init_frame_buffer(width, height, bit, dither, clear)
{
    // アスペクト比計算（元コードと同じロジック）
    // framebuf = malloc(d_width * d_height * 2);
    // return aspect;
}

int box_fill(x1, y1, x2, y2, r, g, b)
{
    // 元コードのカラー量子化ロジックをそのまま使用
    // ただしfill()/pset()の代わりにframebuf[]に書き込み
}

int frame_save(name)
{
    // framebuf[]をそのままファイルにfwrite()
    // ヘッダなし、ビッグエンディアン16bit
    // 拡張子は元コードのロジックで付与（.GL0, .GL3等）
}
```

### differ.c差し替え版の設計

```c
void getime(tb)
    struct sgtbuf *tb;
{
    // time() + localtime() で実装
    // またはDOSコール _GETDATE / _GETTIME（run68対応済み）
}

int _errmsg(stts, format)
{
    // fprintf(stderr, ...) で実装（元コードのロジック簡略化）
}

void difference(name) { /* NOP */ }
```

### ビルド環境

xdev68k（MSYS2上）のGCCクロスコンパイラ + run68。

```bash
# コンパイル例
m68k-xelf-gcc -m68000 -Os -o hash.o -c hash.c
m68k-xelf-gcc -m68000 -Os -o hash_sub.o -c hash_sub.c
m68k-xelf-gcc -m68000 -Os -o vector.o -c vector.c
m68k-xelf-gcc -m68000 -Os -o frame_run68.o -c frame_run68.c
m68k-xelf-gcc -m68000 -Os -o differ_run68.o -c differ_run68.c

# リンク
# CLIB.L, FLOATFNC.L, libgcc.a が必要

# 実行
$XDEV68K_DIR/run68/run68 HASH.X PYRAMID.Hsh PYRAMID_OUT
```

### 浮動小数点の注意

HASH.Xはdouble演算を大量に使う。XCのソフトウェア浮動小数点ライブラリ（FLOATFNC.L）がFLOATファンクションコール（FPACKトラップ）経由で呼ばれる。run68のFLOATサポートは限定的（20〜30%）なので、xdev68kのGCCでリビルドすることでlibgccのソフトウェア浮動小数点を使い、FPACKトラップを回避する。

## HASH形式（.Hsh）仕様

エンコーディング: CP932、改行: CR+LF、EOF: 0x1A、fscanfスタイルのトークンパーサー。

### コマンド一覧

| コマンド | 書式 | 説明 |
|----------|------|------|
| `s` | `s W H bit dither x1 y1 x2 y2 dx dy max mesh` | システム設定 |
| `v` | `v du vv.x vv.y vv.z ww.x ww.y ww.z eye.x eye.y eye.z` | カメラ設定 |
| `g` | `g chkr gnd1 gnd2 alpha dift amb sky.r sky.g sky.b` | 環境設定 |
| `a` | `a No c.r c.g c.b refl high gloss` | 属性定義 |
| `l` | `l atn v.x v.y v.z r c.r c.g c.b` | 光源定義 |
| `p` | `p atr v.x v.y v.z r` | 球体定義 |
| `*` | `* ... *` | コメント（次の`*`まで読み飛ばし） |
| `e` | `e` | 終端 |

### `v`行の内部処理（カメラ変更時の要点）

```
du: 画面幅の半分（画角制御）
vv: 上方向ベクトル（入力値、正規化前）
ww: 注視点（look-at point）
eye: 視点位置

内部変換:
  ww = vecsub(eye, ww)     // eye→ww方向ベクトル
  uu = unity(vecprod(vv, ww))  // 右方向
  vv = unity(vecprod(ww, uu))  // 上方向（再計算）
```

アニメーションでは`v`行のみを変更してフレーム連番の.Hshを生成する。

## パイプライン全体像

```
[カメラパスJSON] → [HASH Generator] → frame0001.Hsh, frame0002.Hsh, ...
                                              ↓
                                    [run68 + HASH.X] （バッチレンダリング）
                                              ↓
                                    frame0001.GL3, frame0002.GL3, ...
                                              ↓
                                    [Image Converter] （16bit RGB → PNG + アスペクト補正）
                                              ↓
                                    frame0001.png, frame0002.png, ...
                                              ↓
                                    [ffmpeg] → output.mp4 (H.264, 15fps, CRF 18)
```

## 実装フェーズ（優先順）

| Phase | 内容 | 技術 | 状態 |
|-------|------|------|------|
| 0 | img_save形式調査 | XM6エミュレータ | **完了** |
| 0.5 | run68でHASH.X動作確認 | xdev68k + run68 | 次にやる |
| 0.6 | frame.c/differ.c差し替え版作成 | C (K&R互換) | 0.5で動かなければ |
| 1 | HASHパーサーライブラリ | Python | |
| 2 | HASHファイルジェネレーター | Python | |
| 3 | バッチレンダラー | C++20/xdev68k | |
| 4 | 画像コンバーター | Python | |
| 5 | プレビューアー | Python+OpenGL or Web | |
| 6 | 統合・MP4出力 | ffmpeg | |

## 拡張（全フェーズ完了後）

HASH.Xのソースコードをホストネイティブ（gcc/clang）でコンパイルし、run68版と速度比較する。frame.cをホスト用フレームバッファに差し替えるだけで原理的にはコンパイル可能。

## サンプルHshファイル

| ファイル | 解像度 | 色数 | mesh | 特徴 |
|----------|--------|------|------|------|
| TEST.Hsh | 64×64 | 16色 | 0 | 最軽量テスト用 |
| BASLLS.Hsh | 256×256 | 65536色 | 40 | 球体+光球、GL0出力確認済み |
| PYRAMID.Hsh | 512×512 | 65536色 | 40 | メインデモシーン |
| RING.Hsh | 512×512 | 65536色 | 40 | リング配置 |

## XM6エミュレータ速度メモ

- VMノーウェイト+MPUノーウェイト+VSYNC同期OFF で最大1100%程度（実機の約11倍）
- VRAM描画がボトルネック（`box_fill()`のピクセル毎書き込み）
- run68ならVRAM描画をメモリバッファに置き換えるため桁違いに速くなる見込み
