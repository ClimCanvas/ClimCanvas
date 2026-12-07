# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""netCDF ファイルの読み込み・ファイル選択ダイアログ・許可ディレクトリ制御。"""

import os
import subprocess
import sys

import streamlit as st

from climcanvas.core import dataset as mc_dataset
from climcanvas.ui.i18n import DEFAULT_LANG, LANG_LABELS, t


@st.cache_resource(show_spinner="netCDFファイルを読み込んでいます...")
def load_dataset(path: str, mtime: float):
    return mc_dataset.open_dataset(path)


@st.cache_resource(show_spinner="netCDFファイルを読み込んでいます...")
def load_dataset_multi(paths: tuple[str, ...], mtimes: tuple[float, ...], spec: str):
    """複数ファイルを座標で結合して開く (dataset.open_dataset_multi、遅延読み込み)。

    paths / mtimes がキャッシュキー (ファイルが増減・更新されれば読み直す)。spec は
    ユーザーが欄に書いた指定文字列 (ワイルドカード / 一覧テキスト) で、MULTI_FILE_ATTR に
    残して scriptgen が参照する。計画 = docs/multifile_glob_plan.md
    """
    return mc_dataset.open_dataset_multi(list(paths), spec=spec)


def resolve_entry(spec: str) -> tuple[tuple[str, ...], tuple[float, ...]]:
    """datasets エントリの path (1 ファイル / ワイルドカード / 一覧テキスト) を実在ファイルの
    タプルと mtime のタプルに展開する (キャッシュキー用)。失敗は ValueError (英語)。"""
    paths = tuple(mc_dataset.resolve_path_spec(spec))
    return paths, tuple(os.path.getmtime(p) for p in paths)


def load_dataset_spec(spec: str, paths: tuple[str, ...], mtimes: tuple[float, ...]):
    """指定文字列の種別に応じて load_dataset (1 ファイル、従来どおり) か
    load_dataset_multi (結合) を呼ぶ。paths / mtimes は resolve_entry の結果。"""
    if mc_dataset.classify_path_spec(spec) == mc_dataset.PATH_SPEC_SINGLE:
        return load_dataset(paths[0], mtimes[0])
    return load_dataset_multi(paths, mtimes, spec)


@st.cache_resource(show_spinner="座標ファイルを結び付けています...")
def load_dataset_with_coords(spec: str, paths: tuple[str, ...], mtimes: tuple[float, ...],
                             coord_paths: tuple[str, ...],
                             coord_mtimes: tuple[float, ...]):
    """本体を読み、座標ファイル (経緯度が別ファイル) の lon/lat を座標として結び付ける。

    mtime 群はキャッシュキー (ファイル更新で読み直す)。本体は 1 ファイルでも複数ファイルの
    結合でもよい (load_dataset_spec)。結び付けの本体は dataset.attach_coord_files
    (scriptgen が同じ行を出す)。
    """
    ds = load_dataset_spec(spec, paths, mtimes)
    coord_files = [(p, mc_dataset.open_coord_file(p)) for p in coord_paths]
    return mc_dataset.attach_coord_files(ds, coord_files)


_FILE_DIALOG_SCRIPT = """
import sys
import tkinter as tk
from tkinter import filedialog

root = tk.Tk()
root.withdraw()
root.wm_attributes('-topmost', True)
picked = filedialog.askopenfilename(
    parent=root,
    title=sys.argv[1],
    initialdir=sys.argv[2],
    filetypes=[('netCDF', '*.nc *.nc4 *.netcdf *.cdf'),
               ('File list (.lst)', '*.lst'), ('All files', '*.*')],
)
root.destroy()
sys.stdout.write(picked or '')
"""


@st.cache_resource(show_spinner=False)
def detect_grid_projection_cached(spec: str, paths: tuple[str, ...], mtimes: tuple[float, ...],
                                  coord_paths: tuple[str, ...],
                                  coord_mtimes: tuple[float, ...]):
    """2 次元座標格子の投影法の推定 (dataset.detect_grid_projection) をファイル単位で
    キャッシュする。座標ファイル付きなら結び付けた dataset で判定する。"""
    if coord_paths:
        ds = load_dataset_with_coords(spec, paths, mtimes, coord_paths, coord_mtimes)
    else:
        ds = load_dataset_spec(spec, paths, mtimes)
    return mc_dataset.detect_grid_projection(ds)


def pick_file_dialog(initial_path: str | None = None) -> str | None:
    """別プロセスで tkinter のネイティブダイアログを開いて netCDF ファイルを選ぶ。

    実装上の罠: Streamlit のコールバックは worker スレッドで走るため、tkinter を
    同プロセスで起動すると macOS で `NSWindow should only be instantiated on the
    main thread` でプロセスごと abort する。別プロセスを起動して自分の main
    thread で NSWindow を作らせ、選択結果を標準出力で受け取る方式に倒した。
    Windows/Linux でも同じコードパスで動く。

    OS依存性:
      - 動く: macOS / Windows / デスクトップ Linux (X 越し含む)
      - 動かない: ヘッドレス環境 (X無し SSH・Docker・クラウド配信)。tkinter が
        ウィンドウを作れず subprocess が非ゼロ終了 → ここでは None を返して
        テキスト入力にフォールバックする
      - 要件: Python の tkinter (macOS/Windows は標準同梱。Linux は `python3-tk`
        等を別途入れる必要がある場合あり)
    """
    initial_dir = (os.path.dirname(initial_path) if initial_path else "") or os.getcwd()
    try:
        result = subprocess.run(
            [sys.executable, "-c", _FILE_DIALOG_SCRIPT,
             t("netCDFファイルを選択"), initial_dir],
            capture_output=True, text=True, timeout=600,
        )
    except (subprocess.TimeoutExpired, OSError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def read_user_config() -> dict:
    """ユーザー設定 `~/.climcanvas/config.toml` を dict で返す (無い・壊れていれば {})。

    allowed_dirs / mode (data_access) と session_dirs (state_io) が共用する。
    """
    try:
        cfg_path = os.path.expanduser("~/.climcanvas/config.toml")
        if os.path.isfile(cfg_path):
            try:
                import tomllib
            except ImportError:
                import tomli as tomllib  # type: ignore
            with open(cfg_path, "rb") as f:
                return tomllib.load(f) or {}
    except Exception:
        pass
    return {}


def expand_user_paths(items) -> list[str]:
    """パスの列を `~` 展開 + 絶対パス化して返す。"""
    return [os.path.abspath(os.path.expanduser(p)) for p in items]


def split_env_paths(raw: str) -> list[str]:
    """`:` 区切りの環境変数値をパスのリストにする (空要素は捨てる)。"""
    return expand_user_paths(p.strip() for p in raw.split(":") if p.strip())


def _load_allowed_dirs() -> list[str]:
    """許可ディレクトリの一覧を返す。空リストなら制限なし (ローカル運用)。

    優先順:
      1. 環境変数 CC_ALLOWED_DIRS (`:` 区切りの絶対パス)。
         **設定されていれば空でも優先** — 空文字列は「明示的に制限なし」を
         意味し、config.toml を無視する (テストの隔離にも使う)
      2. ~/.climcanvas/config.toml の allowed_dirs = ["..."]
      3. どちらもなければ空リスト (= 制限なし)
    """
    raw = os.environ.get("CC_ALLOWED_DIRS")
    if raw is not None:
        return split_env_paths(raw)
    return expand_user_paths(read_user_config().get("allowed_dirs") or [])


# 運用形態の値。"demo" は公開デモ (1 つのコンテナを不特定多数で共有する。計画 =
# docs/public_demo_plan.md): 文言は remote と同じ「サーバー」で、そのうえで UI から
# サーバー側のセッション保存・復元と起動時プリセットを消し、バナーと出力の上限を足す
APP_MODES = ("local", "remote", "demo")

# 公開デモだけの上限 (app.py が demo のときに適用する。render / scriptgen は触らない)
DEMO_MAX_DPI = 300          # 画像出力の dpi (選択肢 150 / 300 / 600 のうち 600 を 300 に丸める)
DEMO_MAX_ANIM_DPI = 200     # GIF / MP4 のフレーム解像度 (UI の上限は 400)
DEMO_MAX_ANIM_FRAMES = 40   # アニメーションのフレーム数 (再生・ファイル生成とも)


def app_mode() -> str:
    """アプリの運用形態 "local" / "remote" / "demo" を返す。**明示設定のみ**で判定する
    (接続元 IP 等からの推定はしない — SSH トンネル構成では原理的に判別できないため)。

    優先順:
      1. 環境変数 CC_MODE ("remote" / "demo" / それ以外は local。設定されていれば空でも
         優先 — テストの隔離にも使う)
      2. ~/.climcanvas/config.toml の mode = "remote" / "demo"
      3. どちらも無ければ "local"
    """
    raw = os.environ.get("CC_MODE")
    if raw is None:
        raw = str(read_user_config().get("mode", ""))
    value = raw.strip().lower()
    return value if value in APP_MODES else "local"


def default_ui_lang() -> str:
    """起動時の UI 言語 ("ja" / "en" / "zh_CN" / "ko" / "es") を返す。

    app.py が最初の widget より前に session_state["ui_lang"] の初期値として入れる。利用者は
    サイドバーの selectbox でいつでも切り替えられ、起動時プリセットに ui_lang が保存されて
    いればそちらが後で上書きする (利用者の明示的な保存を優先)。

    優先順:
      1. 環境変数 CC_LANG (設定されていれば空でも優先 — 空・不正な値は既定の ja。テストの隔離にも使う)
      2. ~/.climcanvas/config.toml の lang = "..."
      3. どちらも無ければ i18n.DEFAULT_LANG ("ja")
    公開デモ (demo/app.py) は CC_LANG=en で英語から始める (docs/public_demo_plan.md)。
    """
    raw = os.environ.get("CC_LANG")
    if raw is None:
        raw = str(read_user_config().get("lang", ""))
    value = raw.strip()
    return value if value in LANG_LABELS else DEFAULT_LANG


def is_demo() -> bool:
    """公開デモ運用 (CC_MODE=demo / config の mode = "demo") か。"""
    return app_mode() == "demo"


def _is_path_allowed(path: str, allowed_dirs: list[str]) -> bool:
    """path が allowed_dirs のいずれかの配下にあるかを返す。

    allowed_dirs が空ならローカル運用扱いで常に True (制限なし)。
    シンボリックリンクは realpath で解決して比較する。
    """
    if not allowed_dirs:
        return True
    try:
        real = os.path.realpath(os.path.abspath(os.path.expanduser(path)))
    except OSError:
        return False
    for d in allowed_dirs:
        try:
            real_d = os.path.realpath(d)
        except OSError:
            continue
        # commonpath で配下判定 (real_d == real or real は real_d の subpath)
        try:
            if os.path.commonpath([real, real_d]) == real_d:
                return True
        except ValueError:
            continue  # drive 違いなど (Windows)
    return False


def root_of(path: str, roots: list[str]) -> str | None:
    """path を配下に含む (または path そのものである) ディレクトリを roots から返す。無ければ None。

    `_is_path_allowed` と同じく realpath で比べるので、ルートの外を指す symlink は配下と
    見なさない。返す値は roots の要素そのまま (selectbox の選択値に使えるように realpath には
    しない)。roots が空なら None (`_is_path_allowed` の「空 = 制限なし」とは違う)。
    ディレクトリブラウザの現在地がルートの配下か (迷い込み・注入の検査) と、セッション保存先の
    `session_dirs` 配下判定 (state_io) に使う。
    """
    for r in roots:
        if _is_path_allowed(path, [r]):
            return r
    return None


def is_browsable_subdir(directory: str, name: str) -> bool:
    """directory 直下の name がディレクトリブラウザで辿れるサブディレクトリか。

    ドット始まり (隠し) と、directory の外を指す symlink は辿れない (辿れる範囲をルートの
    配下に限る。外を指す symlink の中のファイルは `_is_path_allowed` で拒まれるので、
    入口で見せない)。
    """
    path = os.path.join(directory, name)
    return (os.path.isdir(path) and not name.startswith(".")
            and root_of(path, [directory]) is not None)


def list_subdirs(directory: str) -> list[str]:
    """directory 直下の辿れるサブディレクトリ名 (`is_browsable_subdir`) をソートして返す。
    開けない・存在しないときは []。"""
    try:
        return [e for e in sorted(os.listdir(directory))
                if is_browsable_subdir(directory, e)]
    except OSError:
        return []


def _browse_file_callback():
    picked = pick_file_dialog(st.session_state.get("_new_file_path"))
    if picked:
        st.session_state["_new_file_path"] = picked


def browse_into_callback(key: str) -> None:
    """ネイティブダイアログで選んだパスを session_state[key] に入れる (座標ファイル欄用)。"""
    picked = pick_file_dialog(st.session_state.get(key))
    if picked:
        st.session_state[key] = picked


def _add_dataset_to_state(path: str) -> None:
    """session_state["datasets"] に新しいエントリを追加する (id は末尾に連番)。"""
    items = st.session_state.setdefault("datasets", [])
    items.append({"id": f"ds{len(items)}", "path": path})


def _remove_dataset_from_state(index: int) -> None:
    """指定 index のエントリを削除して残りの id を ds0 から振り直す。"""
    items = st.session_state["datasets"]
    items.pop(index)
    for i, item in enumerate(items):
        item["id"] = f"ds{i}"
