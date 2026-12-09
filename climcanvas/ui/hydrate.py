# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""figure_config → 画面のつまみ (session_state) のハイドレータ (docs/agent_handoff_plan.md Step 3、案 2)。

受け渡しファイル (封筒 `climcanvas-handoff/1`: データのパス + figure_config) をアプリの画面で開くため、
figure_config の各項目を対応する widget key に写す。render.py / scriptgen.py には触らない
(開いた後の描画はいつもの UI → figure_config → render の経路)。

対応範囲: 全 7 つの plot_type (`horizontal_map` 第 1 段階 2026-12-06、`section_2d` / `line_1d` 第 2 段階 2026-12-07、
`dist_1d` / `scatter_2d` / `agg_2d` / `heatmap` 第 2 段階 2026-12-07) のパネル (複数可)、レイヤー kind = `fill` / `contour` /
`hatch` / `vector` / `stream` (2 次元系。vector / stream は時間断面では描けない)、`map_scatter` / `track` (水平面図だけ)、
`line` / `bar` / `fill_between` / `line_bundle` / `stackplot` (1 次元)、`hist` / `ecdf` / `box` / `violin` (集計 1 次元。
ヒストグラム・ECDF と箱ひげ・バイオリンは同じパネルに混在不可、dist の `line` は未対応)、`scatter` / `bubble` (散布)、
`hist2d` / `hexbin` (集計 2 次元)。図全体 (サイズ・フォント・配置・余白・共通カラーバー)、パネル (タイトル・パネルラベル・時刻ラベル・文字列・記号)、
水平面図 (投影・範囲・地図の装飾・経緯線・ティック・box・断面の経路の重ね)、
断面 (向き = 鉛直断面 vsec: 経度–高度 / 緯度–高度 / 経路 (大円、2 次元座標格子では等緯度線・等経度線・格子の行/列も)、
時間断面 tsec: 時刻–鉛直 / 緯度–時刻 / 経度–時刻。軸の範囲 (時刻と、鉛直・緯度・経度)・時間軸の両端の手動指定 (ISO 文字列の
x_lim / y_lim)・軸・ラベル・目盛・目盛線・図枠・背景の塗り範囲と直線・
地形マスク・プロットサイズ)、1 次元プロット (プロット軸・範囲 (数値は入力値そのまま、時刻は時刻の選択肢、経度の周期的
展開)・時刻の固定・軸 (対数・反転・左右・余白なし・範囲の手動指定・時間軸の書式)・ラベル・第 2 軸 (右)・目盛・目盛線・
凡例・図枠 (4 辺・太さ・色)・背景・棒グラフの配置・プロットサイズ)、レイヤー (変数・固定する次元・範囲平均 (断面・1 次元)・
時刻固定・カラーマップ・レベル・カラーバー・値の変換・マスクアウト・等値線の線種・ラベル・強調、線の色/太さ/線種/マーカー/
凡例ラベル/第 2 軸、棒の向き/色/透明度/幅/枠線/ハッチ/エラーバー、帯の 2 つ目の変数かベースライン/上下の色/透明度/枠線、
ハッチの範囲/種類/密度/太さ/色、ベクトルの成分 (y 成分は別ファイル可)/単色か大きさのカラーマップ/間引き/弱風マスク/
スケール/線幅/頭の長さ/枠線/ベクトルキー、流線の密度/太さ/矢じり/色、地図の散布図の固定値/色/マーカー/枠線/大きさ/透明度、
トラックの経度・緯度の変数/ストーム次元/発生年・月か index/閾値/個別選択/線の色かトラック毎の色/太さ/線種/透明度/矢じり/
凡例 (ストーム名)/マスクアウト/観測点 (間隔・大きさ・マーカー・単色か変数で色付け・カラーバー・値の変換)、
ライン (束) の束ねる次元/色/太さ/透明度/線種/マーカー/第 2 軸/凡例ラベル/統計線 (6 本まで: 統計量・分位・k・描き方・色・太さ・
線種・透明度・凡例ラベル)、スタックプロットの変数 (積み順)/透明度/ベースライン/凡例/各変数の色/第 2 軸)。
集計 1 次元 (描画タイプ・箱ひげの向き・軸 (第 2 軸の範囲とラベルも)・凡例・図枠と背景、レイヤーは集計する次元・集計する範囲・
残りの次元の固定値 (時刻は文字列、座標の無い次元は index)、ヒストグラムのビン (数か境界)・範囲・度数/密度・累積・描き方・
向き・棒の幅・色・透明度・枠線・凡例ラベル・値の変換、ECDF の補分布・色・太さ・線種・第 2 軸、箱ひげの系列名・凡例・幅・ひげ
(IQR 倍率かパーセンタイル)・ノッチ・外れ値・キャップ・箱・平均・塗り・元データの点・体裁の詳細、バイオリンの幅・中央値/平均/
極値・分位数・KDE バンド幅・評価点数・形・色・透明度・元データの点)、散布 (x / y / z の変数、レイヤーは描画する次元と
範囲・x / y (/ z) の固定値・色・透明度・マーカー・大きさ・枠線・凡例ラベル・エラーバー・値の変換、バブルの大きさの範囲・
z の値で色付け (カラーマップ・カラーバー))、集計 2 次元 (x / y の変数、レイヤーは共通でない次元の固定値・ビン数・集計範囲・
度数/密度・0 のビン・対数 (離散化と排他)・六角ビン数・最小点数・カラーマップ・離散化・枠線・カラーバー・値の変換)、
heatmap (データセット・変数・x / y の次元・残りの次元の固定値・カラーマップ・レベル (数か境界)・範囲・extend・ゼロ近傍を
白に・正方形セル・セルの注記・カラーバー・値の変換・マスクアウト・軸 (対数は無い)・ラベル・目盛 (カテゴリ軸の回転はパネル側)・
図枠と背景。origin は upper 固定)。

- 写せない項目 (既定値から変えてあるのに対応する widget が無い) は `HydrateResult.unmapped` に列挙し、
  画面では既定値になる。
- 画面の都合で値が変わる項目 (PlateCarree + 範囲指定の中心経度、極投影の範囲、レベルの整列など) は
  `notes` に (コード, 引数) で記録する。表示は app.py が `HYDRATE_NOTE_LABELS[コード]` を t() で訳す。
- `expected` は「アプリがこの状態から組み立て直す figure_config」の予想。tests/test_hydrate.py の往復テストが
  AppTest でアプリの出力と突き合わせる (つまみの名前・既定を変えると落ちる = 保守の合図)。

widget key の典拠: app.py (`_map_projection_ui` / `_map_settings_ui` / `_map_gridlines_ui` / `_map_ticks_ui` /
`_section_overlay_ui` / `_vsec_mode_ui` / `_tsec_mode_ui` / `_section_path_ui` / `_terrain_ui` / `_plot_size_ui` /
`_texts_and_labels_ui` / 図全体の書式 / パネル構成)、climcanvas/ui/layer_ui.py (`fill_layer_ui` /
`contour_layer_ui` / `fill_levels_ui` / `colorbar_ui` / `cmap_section_ui` / `_layer_dim_picker` /
`_layer_dim_picker_with_avg` / `_layer_time_fix_ui` / `hatch_layer_ui` / `_vector_components_ui` / `vector_layer_ui` /
`stream_layer_ui` / `map_scatter_layer_ui` / `track_layer_ui` / `_track_threshold_ui` / `_track_pick_ui` /
`_track_legend_ui` / `line_layer_ui` / `bar_layer_ui` / `fill_between_layer_ui` / `_legend_label_ui` /
`line_bundle_layer_ui` / `stackplot_layer_ui` / `hist_layer_ui` / `ecdf_layer_ui` / `box_layer_ui` / `violin_layer_ui` /
`_dist_sampling_ui` / `_fix_dims_ui` / `scatter_layer_ui` / `bubble_layer_ui` / `_scatter_fixed_picker` /
`_scatter_drawing_range` / `hist2d_layer_ui` / `hexbin_layer_ui` / `_agg_fixed_ui`)、widgets.py
(`cmap_selector` / `color_selector` / `value_transform_ui` / `maskout_ui` / `fontsize_input` / `linked_range_ui` /
`linked_time_range_ui`)、panel_ui.py (`selection_widgets` / `layers_ui` / `boxes_ui` / `texts_ui` / `markers_ui` /
`strftime_format_ui` / `axis_settings_ui` / `line_axis_settings_ui` / `axis_basic_ui` / `secondary_axis_ui` /
`label_style_ui` / `axis_labels_ui` / `axis_ticks_ui` / `frame_background_ui` / `legend_settings_ui`)、app.py
`_line_mode_ui` / `_dist_mode_ui` / `_scatter_mode_ui` / `_agg_mode_ui` / `_build_heatmap_panel`。
"""
from __future__ import annotations

import copy
import os
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from climcanvas.core import config as C
from climcanvas.core import dataset as mc_dataset
from climcanvas.core import render as mc_render
from climcanvas.core import schema as S
from climcanvas.ui.constants import (CMAP_GROUPS, COLOR_GROUPS, CUSTOM_COLOR_LABEL,
                                     DEFAULT_CMAP_GROUP, EMPHASIS_LABEL_MODE_LABELS,
                                     GL_LINESTYLE_LABELS, HATCH_PATTERNS,
                                     LINE_LAYER_LINESTYLE_LABELS, LINESTYLE_LABELS,
                                     NE_RESOLUTION_LABELS)
from climcanvas.ui.i18n import t
from climcanvas.ui.layer_ui import (_BUNDLE_DRAW_LABELS, _BUNDLE_STAT_LABELS, _HISTTYPE_LABELS,
                                    _LINE_MARKER_LABELS, _NONE_OPTION, _SCATTER_MARKER_LABELS,
                                    _SIDE_LABELS, _STACKPLOT_BASELINE_LABELS, _TRACK_CYCLE_LABELS,
                                    _dataset_roles, _default_dim_index, _layer_keep_dims)
from climcanvas.ui.widgets import (available_font_families, dim_choices, parse_time_text,
                                   time_labels_and_values, union_coord_values)

# 対応する plot_type → UI のモード略号の候補 (mode_key = 略号 + パネル ID)。
# 断面は時刻が軸なら時間断面 (tsec)、それ以外は鉛直断面 (vsec) で開く
HYDRATE_PLOT_TYPES = {"horizontal_map": ("map",), "section_2d": ("vsec", "tsec"), "line_1d": ("line",),
                      "dist_1d": ("dist",), "scatter_2d": ("scatter",), "heatmap": ("scatter",), "agg_2d": ("agg",)}
# plot_type ごとに写せるレイヤー kind
HYDRATE_KINDS = {"horizontal_map": ("fill", "contour", "hatch", "vector", "stream", "map_scatter", "track"),
                 "section_2d": ("fill", "contour", "hatch", "vector", "stream"),
                 "line_1d": ("line", "bar", "fill_between", "line_bundle", "stackplot"),
                 "dist_1d": ("hist", "ecdf", "box", "violin"),
                 "scatter_2d": ("scatter", "bubble"),
                 "heatmap": (),                             # レイヤーを持たない唯一の plot_type
                 "agg_2d": ("hist2d", "hexbin")}
# レイヤー kind → widget key の接頭辞 (layer_ui.py の各 *_layer_ui と同じ)
_KIND_PREFIX = {"fill": "fill", "contour": "cont", "hatch": "hatch", "vector": "vec", "stream": "strm",
                "map_scatter": "ms", "track": "tr", "line": "line", "bar": "bar", "fill_between": "fb",
                "line_bundle": "bundle", "stackplot": "sp", "hist": "hist", "ecdf": "ecdf", "box": "box",
                "violin": "vio", "scatter": "sc", "bubble": "bb", "hist2d": "h2d", "hexbin": "hx"}
_LEGEND_LOCS = ["best", "upper left", "upper right", "lower left", "lower right", "center", "upper center",
                "lower center"]
_LEGEND_ANCHORS = ["lower left", "upper left", "upper right", "lower right", "center left", "center right",
                   "upper center", "lower center", "center"]

# 画面の都合で値が変わる項目の説明 (コード → 日本語原文。表示は t() で訳す。{path} は項目のパス)
HYDRATE_NOTE_LABELS = {
    "clon_region_center": "{path}: PlateCarree で範囲を指定すると、中心経度は範囲の中央 ({value}°) になります",
    "panel_selection_to_layers": "{path}: 時刻以外の固定値 ({dims}) は各レイヤー側の設定として開きます",
    "time_default_first": "{path}: 時刻の指定が無いので先頭の時刻で開きます",
    "layer_time_fixed": "{path}: レイヤー側の時刻はパネルと違うので「時刻をこのレイヤーで固定する」として開きます",
    "levels_sorted": "{path}: レベルは昇順・重複なしに整えられます",
    "levels_with_range": "{path}: レベルを直接指定したので最小値・最大値は使われません",
    "levels_too_few": "{path}: レベルの直接指定の個数が足りません (塗りつぶしは 2 個以上、等値線は 1 個以上。レベル数の指定で開きます)",
    "region_forced": "{path}: 極投影では緯度経度範囲が必ず指定されます (既定の範囲で開きます)",
    "margins_filled": "{path}: 余白はまとめて指定されます (未指定の値は matplotlib の既定値)",
    "font_missing": "{path}: フォント {value} はこのマシンにありません (既定のフォントで開きます)",
    "extend_single_color": "{path}: 単色の等値線では extend は使われません",
    "cmap_unknown": "{path}: カラーマップ {value} は一覧にありません (既定のカラーマップで開きます)",
    "time_label_text": "{path}: 時刻ラベルの文字列はパネルの時刻になります",
    "value_default": "{path}: 画面ではこの項目を {value} として開きます",
    "clamped": "{path}: 値 {value} は画面で選べる範囲の外なので {clamped} になります",
    "range_snapped": "{path}: 範囲 {value} は格子点の値 {snapped} として開きます (選ばれる格子点は同じです)",
    "tick_positions_over_interval": "{path}: 目盛位置を直接指定したので目盛間隔は使われません",
    "average_ignored_fixed": "{path}: この次元は固定値があるので範囲平均は使われません (固定値で開きます)",
    "schema_warning": "{path}: {message}",
}

_LS_NAMES = {"-": "solid", "--": "dashed", ":": "dotted", "-.": "dashdot"}
_LS_SYMBOLS = {v: k for k, v in _LS_NAMES.items()}
_CLON_FOLLOW_PROJECTIONS = ("Robinson", "EqualEarth")      # app.py と同じ
_POLAR = ("NorthPolarStereo", "SouthPolarStereo")
_BOX_DEFAULT = {"lon_min": 160.0, "lon_max": 200.0, "lat_min": -10.0, "lat_max": 10.0,
                "color": "#ff0000", "linewidth": 1.5, "linestyle": "solid"}
_MARGIN_DEFAULTS = {"left": 0.125, "right": 0.9, "bottom": 0.11, "top": 0.88}   # matplotlib の既定


class HydrateError(ValueError):
    """figure_config を画面に写せない (対応範囲外・データに無い値など)。メッセージは t() 済み。"""


@dataclass
class HydrateResult:
    state: dict                                   # session_state に書くキーと値
    expected: dict                                # アプリが組み立て直す figure_config の予想
    unmapped: list[str] = field(default_factory=list)          # 写せない項目のパス
    notes: list[tuple[str, dict]] = field(default_factory=list)  # (HYDRATE_NOTE_LABELS のコード, 引数)


# ---------------------------------------------------------------- パス・既定値の補助

def _get(obj: Any, path: str) -> Any:
    """'panels[0].layers[1].style.cmap' の形のパスで値を引く。無ければ None。"""
    cur = obj
    for part in path.replace("]", "").replace("[", ".").split("."):
        if isinstance(cur, dict):
            cur = cur.get(part)
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None
    return cur


def _set(obj: Any, path: str, value: Any) -> None:
    parts = path.replace("]", "").replace("[", ".").split(".")
    cur = obj
    for part in parts[:-1]:
        cur = cur[int(part)] if isinstance(cur, list) else cur.setdefault(part, {})
    last = parts[-1]
    if isinstance(cur, list):
        cur[int(last)] = value
    else:
        cur[last] = value


def _deep_merge(base: Any, over: Any) -> Any:
    if isinstance(base, dict) and isinstance(over, dict):
        out = copy.deepcopy(base)
        for k, v in over.items():
            out[k] = _deep_merge(base[k], v) if k in base else copy.deepcopy(v)
        return out
    return copy.deepcopy(over)


def merged_with_defaults(fc: dict) -> dict:
    """figure_config の欠けた項目を既定値で埋めた写し (panel は plot_type、layer は kind の既定)。"""
    out = {"figure": _deep_merge(C.default_figure_config()["figure"], fc.get("figure") or {}),
           "panels": []}
    for panel in fc.get("panels") or []:
        base = S.PANEL_DEFAULTS[panel["plot_type"]]()
        base.pop("layers", None)
        p = _deep_merge(base, {k: v for k, v in panel.items() if k != "layers"})
        for name in ("texts", "markers"):
            p[name] = [_deep_merge(S.LIST_ITEM_DEFAULTS[name](), it) for it in (p.get(name) or [])]
        if isinstance(p.get("map"), dict):
            p["map"]["boxes"] = [_deep_merge(_BOX_DEFAULT, b) for b in (p["map"].get("boxes") or [])]
        if isinstance(p.get("background"), dict):
            bg = p["background"]
            bg["spans"] = [_deep_merge(C.default_background_span(), s) for s in (bg.get("spans") or [])]
            bg["reflines"] = [_deep_merge(C.default_refline(), r) for r in (bg.get("reflines") or [])]
        p["layers"] = [_deep_merge(S.LAYER_DEFAULTS[lay["kind"]](), lay)
                       for lay in (panel.get("layers") or [])]
        out["panels"].append(p)
    return out


def _walk_diff(value: Any, default: Any, path: str, out: dict) -> None:
    if isinstance(value, dict) and isinstance(default, dict):
        for k, v in value.items():
            if k.startswith("_"):
                continue
            if k in default:
                _walk_diff(v, default[k], f"{path}.{k}", out)
            elif v not in (None, [], {}):
                out[f"{path}.{k}"] = v
        return
    if isinstance(value, list) and isinstance(default, list) and not default:
        if value:
            out[path] = value
        return
    if value != default and not (value is None and default in ([], {})):
        out[path] = value


def nondefault_paths(fc: dict) -> dict:
    """figure_config の中で既定値と違う項目 (パス → 値)。panel は plot_type、layer は kind の既定と比べる。"""
    out: dict = {}
    _walk_diff(fc.get("figure", {}), C.default_figure_config()["figure"], "figure", out)
    for i, panel in enumerate(fc.get("panels") or []):
        base = S.PANEL_DEFAULTS[panel["plot_type"]]()
        base.pop("layers", None)
        _walk_diff({k: v for k, v in panel.items() if k != "layers"}, base, f"panels[{i}]", out)
        out.pop(f"panels[{i}].panel_id", None)
        out.pop(f"panels[{i}].plot_type", None)
        for j, layer in enumerate(panel.get("layers") or []):
            _walk_diff(layer, S.LAYER_DEFAULTS[layer["kind"]](), f"panels[{i}].layers[{j}]", out)
            out.pop(f"panels[{i}].layers[{j}].kind", None)
    return out


# ---------------------------------------------------------------- 値 → widget の対応

def cmap_choice(name: str, reverse: bool) -> tuple[str, str, bool] | None:
    """UI のカラーマップは (グループ, 名前) の 2 段 + 反転。(group, cmap, reverse) を返す。

    一覧 (CMAP_GROUPS) は `RdBu_r` のように反転名で載せているものがあるので、figure_config の
    (cmap, reverse_cmap) と同じ見た目になる組を探す: 同名 / 名前 + "_r" / 名前 − "_r"。無ければ None。
    """
    reverse = bool(reverse)
    candidates = [(name, reverse), (name + "_r", not reverse)]
    if name.endswith("_r"):
        candidates.append((name[:-2], not reverse))
    for cand, rev in candidates:
        for group, names in CMAP_GROUPS.items():
            if cand in names:
                return group, cand, rev
    return None


def color_keys(key: str, color: Any) -> tuple[dict, str]:
    """color_selector の key 構成 (`{key}_cat` / `{key}_sel_{カテゴリ}` / カスタムは `{key}_picker`) に色を写す。
    (session_state に書くキー, 画面が返す HEX) を返す。"""
    from matplotlib.colors import to_hex
    hx = to_hex(color).lower()
    for cat, names in COLOR_GROUPS.items():
        for name, h in names.items():
            if str(h).lower() == hx:
                return {f"{key}_cat": cat, f"{key}_sel_{cat}": name}, str(h)
    return {f"{key}_cat": "other", f"{key}_sel_other": CUSTOM_COLOR_LABEL, f"{key}_picker": hx}, hx


def time_index(ds, tdim: str, value: Any) -> tuple[int, Any]:
    """時刻は画面では「何番目か」の添字。figure_config の値 (ISO 文字列・年の整数など) に一致する
    (添字, 画面が selection に書く値) を返す。無ければ HydrateError。"""
    labels, sel_vals = time_labels_and_values(ds[tdim].values)
    tv = ds[tdim].values
    if isinstance(value, bool):
        raise HydrateError(t("時刻 {value} は {dim} にありません", value=value, dim=tdim))
    if np.issubdtype(tv.dtype, np.datetime64):
        try:
            target = np.datetime64(str(value))
            hits = np.where(tv == target)[0]
            if len(hits):
                return int(hits[0]), sel_vals[int(hits[0])]
        except ValueError:
            pass
    else:
        for i, v in enumerate(sel_vals):
            if v == value or (isinstance(v, (int, float)) and isinstance(value, (int, float))
                              and abs(float(v) - float(value)) <= 1e-9 * max(1.0, abs(float(v)))):
                return i, v
    sval = str(value)
    for i, lab in enumerate(labels):                 # cftime・文字列座標は前方一致
        if str(lab).startswith(sval) or str(tv[i]).startswith(sval):
            return i, sel_vals[i]
    raise HydrateError(t("時刻 {value} は {dim} にありません", value=value, dim=tdim))


def dim_choice(ds, dim: str, value: Any) -> Any:
    """固定する次元の selectbox の選択肢 (dim_choices) のうち value に当たるものを返す。無ければ HydrateError。"""
    choices = dim_choices(ds[dim].values)
    if choices and isinstance(choices[0], float):
        try:
            v = float(value)
        except (TypeError, ValueError):
            raise HydrateError(t("{dim} = {value} は座標にありません", dim=dim, value=value))
        for c in choices:
            if abs(c - v) <= 1e-9 * max(1.0, abs(v)):
                return c
    elif str(value) in choices:
        return str(value)
    raise HydrateError(t("{dim} = {value} は座標にありません", dim=dim, value=value))


def _num_text(v: float) -> str:
    """目盛位置などのテキスト入力に書く数値 (読み戻して同じ float になる最短の表記)。"""
    s = f"{v:g}"
    return s if float(s) == float(v) else repr(float(v))


def _terrain_candidates(datasets: dict, y_dim: str, need_vertical: bool, target: str, ukind: str) -> list[str]:
    """地形マスクに使える変数「dsid: 変数名」の候補 (app.py の _terrain_ui と同じ規則: 水平 2 次元 +
    (need_vertical なら) 鉛直、余分な次元は時刻 1 つまで。単位が換算できるものを先に並べる)。"""
    good, other = [], []
    for dsid, d in datasets.items():
        hd = mc_dataset.horizontal_dims(d, mc_dataset.detect_coord_roles(d))
        if not hd:
            continue
        for v in d.data_vars:
            dims = set(d[v].dims)
            if not set(hd) <= dims or need_vertical != (y_dim in dims):
                continue
            extra = dims - set(hd) - {y_dim}
            if len(extra) > 1 or not all(e in d.coords and np.issubdtype(d[e].dtype, np.datetime64)
                                         for e in extra):
                continue
            key = f"{dsid}: {v}"
            units = str(d[v].attrs.get("units", ""))
            (good if mc_render.unit_factor(units, target, ukind) is not None else other).append(key)
    return good + other


# ---------------------------------------------------------------- 変換器

class _Mapper:
    def __init__(self, fc: dict, entries: list[dict], datasets: dict):
        self.fc = merged_with_defaults(fc)             # 期待値の土台 (画面の都合で書き換える)
        self.entries = entries
        self.datasets = datasets
        self.state: dict = {}
        self.consumed: set[str] = set()
        self.notes: list[tuple[str, dict]] = []
        self.extra_unmapped: list[str] = []            # リストの要素など、changed のパスで表せない写せない項目
        self.changed = nondefault_paths(self.fc)
        self.panel_ids = [str(p.get("panel_id")) for p in self.fc["panels"]]   # 封筒の panel_id (参照の解決用)

    # --- 基本操作 ---
    def take(self, path: str) -> Any:
        self.consumed.add(path)
        return _get(self.fc, path)

    def put(self, key: str, value: Any) -> None:
        self.state[key] = value

    def expect(self, path: str, value: Any) -> None:
        _set(self.fc, path, value)

    def note(self, code: str, path: str, **params) -> None:
        self.notes.append((code, {"path": path, **params}))

    def num(self, path: str, lo: float, hi: float, *, as_int: bool = False, default: float | None = None):
        """数値の項目を読み、widget の範囲に収めて返す (範囲外は注記)。None は default。"""
        v = self.take(path)
        if v is None:
            v = default
        if v is None:
            return None
        c = min(max(float(v), lo), hi)
        if as_int:
            c = int(round(c))
        if c != v:
            self.note("clamped", path, value=v, clamped=c)
            self.expect(path, c)
        return c

    def fontsize(self, key: str, path: str, hi: int = 40) -> None:
        """fontsize_input (0 = 自動 = None) に写す。"""
        v = self.take(path)
        if not v:
            self.put(key, 0)
            self.expect(path, None)
        else:
            self.put(key, self.num(path, 1, hi, as_int=True))

    def color(self, key: str, path: str, default: str | None = None) -> None:
        v = self.take(path)
        keys, hx = color_keys(key, default if v is None else v)
        self.state.update(keys)
        self.expect(path, hx)

    def opt_color(self, use_key: str, color_key: str, path: str) -> None:
        """「色を指定」checkbox + color_selector の組 (None = 指定しない)。"""
        v = self.take(path)
        self.put(use_key, v is not None)
        if v is not None:
            self.color(color_key, path)

    def flag(self, path: str, key: str, *, available: bool) -> None:
        """checkbox。画面にその checkbox が無い (available=False) のに真なら写せない項目。"""
        v = bool(self.take(path))
        if available:
            self.put(key, v)
        elif v:
            self.consumed.discard(path)
            self.expect(path, False)

    def strftime(self, key_prefix: str, path: str) -> None:
        """strftime_format_ui (プリセット selectbox + カスタム入力) に写す。"""
        fmt = self.take(path)
        if not fmt:
            self.put(f"{key_prefix}_choice", "auto")
            self.expect(path, None)
        elif fmt in ("%Y", "%Y-%m", "%Y-%m-%d", "%m/%d", "%H:%M"):
            self.put(f"{key_prefix}_choice", fmt)
        else:
            self.put(f"{key_prefix}_choice", "custom")
            self.put(f"{key_prefix}_custom", str(fmt))
            self.expect(path, str(fmt).replace("%D", "%d"))

    def linestyle(self, key: str, path: str, options: dict) -> bool:
        """線種の selectbox。選択肢が名前 (solid 等) なら記号を名前に、記号 (":" 等) なら名前を記号に直す。
        選択肢に無ければ写さず False。"""
        v = self.take(path)
        name = _LS_NAMES.get(v, v) if "solid" in options else _LS_SYMBOLS.get(v, v)
        if name in options:
            self.put(key, name)
            self.expect(path, name)
            return True
        return False

    # --- 図全体 ---
    def figure(self, n_panels: int) -> None:
        self.take("figure.figsize")
        self.put("figsize_preset", "custom")
        self.put("figsize_w", self.num("figure.figsize[0]", 1.0, 30.0, default=6.4))
        self.put("figsize_h", self.num("figure.figsize[1]", 1.0, 30.0, default=4.8))
        self.expect("figure.figsize", [self.state["figsize_w"], self.state["figsize_h"]])
        if self.fc["figure"].get("dpi") != 100:
            self.expect("figure.dpi", 100)            # 画面の figure は常に dpi 100 (出力は保存時の dpi)
        font = self.take("figure.font_family")
        if font and font in available_font_families():
            self.put("font_use", True)
            self.put("font_mode", "all")
            self.put("font_all", font)
        else:
            if font:
                self.note("font_missing", "figure.font_family", value=font)
                self.expect("figure.font_family", None)
            self.put("font_use", False)
        lay = self.fc["figure"]["layout"]
        mosaic = self.take("figure.layout.mosaic")
        nrows = self.num("figure.layout.nrows", 1, 8, as_int=True, default=1)
        ncols = self.num("figure.layout.ncols", 1, 8, as_int=True, default=1)
        self.put("grid_nrows", nrows)
        self.put("grid_ncols", ncols)
        self.put("grid_mosaic", str(mosaic) if mosaic else "")
        if mosaic:
            nrows, ncols, _ = mc_render.parse_mosaic(str(mosaic), n_panels)   # 不正なら ValueError
            self.expect("figure.layout.nrows", nrows)
            self.expect("figure.layout.ncols", ncols)
        elif nrows * ncols < n_panels:
            raise HydrateError(t("グリッド {nr}×{nc} にパネル {n} 個は配置できません",
                                 nr=nrows, nc=ncols, n=n_panels))
        for name, key in (("width_ratios", "grid_wratios"), ("height_ratios", "grid_hratios")):
            v = self.take(f"figure.layout.{name}")
            self.put(key, ", ".join(f"{float(x):g}" for x in v) if v else "")
        gaps = {k: lay.get(k) for k in ("wspace", "hspace")}
        self.consumed.update({"figure.layout.wspace", "figure.layout.hspace"})
        if any(v is not None for v in gaps.values()):
            self.put("layout_gap_use", True)
            if any(v is None for v in gaps.values()):
                self.note("margins_filled", "figure.layout")
            for k, v in gaps.items():
                self.put(f"layout_{k}", self.num(f"figure.layout.{k}", -1.0, 1.0, default=0.2))
                self.expect(f"figure.layout.{k}", self.state[f"layout_{k}"])
        else:
            self.put("layout_gap_use", False)
        margins = {k: lay.get(k) for k in _MARGIN_DEFAULTS}
        self.consumed.update({f"figure.layout.{k}" for k in _MARGIN_DEFAULTS})
        if any(v is not None for v in margins.values()):
            self.put("layout_margin_use", True)
            if any(v is None for v in margins.values()):
                self.note("margins_filled", "figure.layout")
            ranges = {"left": (0.0, 0.45), "right": (0.55, 1.0), "bottom": (0.0, 0.45), "top": (0.55, 1.0)}
            for k, v in margins.items():
                self.put(f"layout_{k}", self.num(f"figure.layout.{k}", *ranges[k], default=_MARGIN_DEFAULTS[k]))
                self.expect(f"figure.layout.{k}", self.state[f"layout_{k}"])
        else:
            self.put("layout_margin_use", False)
        self._shared_colorbar()

    def _shared_colorbar(self) -> None:
        P = "figure.shared_colorbar"
        show = bool(self.take(f"{P}.show"))
        self.put("scbar_show", show)
        label = self.take(f"{P}.label")
        self.put("scbar_label", str(label) if label else "")
        self.put("scbar_loc", self.take(f"{P}.location") or "right")
        self.put("scbar_flip", bool(self.take(f"{P}.flip_ticks")))
        self.put("scbar_flip_lab", bool(self.take(f"{P}.label_opposite")))
        self.put("scbar_shrink", self.num(f"{P}.shrink", 0.3, 1.0, default=1.0))
        self.put("scbar_aspect", self.num(f"{P}.aspect", 5.0, 50.0, default=30.0))
        for name, key, lo, hi, dflt in (("outline_width", "olw", 0.0, 3.0, 0.8), ("tick_width", "tw", 0.0, 3.0, 0.8),
                                        ("pad", "pad", 0.0, 0.5, 0.05), ("label_pad", "lpad", -50.0, 50.0, 4.0),
                                        ("tick_pad", "tpad", -50.0, 50.0, 3.5)):
            v = self.num(f"{P}.{name}", lo, hi)
            self.put(f"scbar_{key}_auto", v is None)
            if v is not None:
                self.put(f"scbar_{key}", v)
        self.fontsize("scbar_lfs", f"{P}.label_fontsize")
        self.fontsize("scbar_tfs", f"{P}.tick_fontsize")
        if not show:
            # 非表示のときアプリは既定値の dict を返す (設定は widget に残り、表示にしたとき効く)
            _set(self.fc, P, C.default_figure_config()["figure"]["shared_colorbar"])
        else:
            self.expect(f"{P}.label", str(label) if label else None)

    # --- カラーバー (レイヤー) ---
    def colorbar(self, P: str, p: str, var: str | None, kp: str = "cb") -> None:
        """colorbar_ui の key (接尾辞 p = fill は lid、contour は cont_{lid}。ラベルの key は var を含む (label_suffix)、
        None なら含まない (hist2d / hexbin)) に写す。kp は key の接頭辞 (heatmap の `_build_heatmap_panel` は "hmcb")。"""
        show = bool(self.take(f"{P}.show"))
        self.put(f"{kp}_{p}", show)
        label = self.take(f"{P}.label")
        self.put(f"{kp}l_{p}" + (f"_{var}" if var is not None else ""), str(label) if label else "")
        self.put(f"{kp}loc_{p}", self.take(f"{P}.location") or "right")
        self.put(f"{kp}flip_{p}", bool(self.take(f"{P}.flip_ticks")))
        self.put(f"{kp}flip_lab_{p}", bool(self.take(f"{P}.label_opposite")))
        self.put(f"{kp}shrink_{p}", self.num(f"{P}.shrink", 0.3, 1.0, default=1.0))
        self.put(f"{kp}aspect_{p}", self.num(f"{P}.aspect", 5.0, 50.0, default=20.0))
        for name, key, lo, hi in (("outline_width", "olw", 0.0, 3.0), ("tick_width", "tw", 0.0, 3.0),
                                  ("pad", "pad", 0.0, 0.5), ("label_pad", "lpad", -50.0, 50.0),
                                  ("tick_pad", "tpad", -50.0, 50.0)):
            v = self.num(f"{P}.{name}", lo, hi)
            self.put(f"{kp}{key}_auto_{p}", v is None)
            if v is not None:
                self.put(f"{kp}{key}_{p}", v)
        self.fontsize(f"{kp}lfs_{p}", f"{P}.label_fontsize")
        self.fontsize(f"{kp}tfs_{p}", f"{P}.tick_fontsize")
        if not show:
            _set(self.fc, P, {**C.default_colorbar(), "show": False})
        else:
            self.expect(f"{P}.label", str(label) if label else None)

    # --- パネル ---
    def panel(self, i: int, pid: int) -> None:
        P = f"panels[{i}]"
        ds0 = self.datasets[self.entries[0]["id"]]
        roles = mc_dataset.detect_coord_roles(ds0)
        pt = self.take(f"{P}.plot_type")
        if pt == "section_2d":
            mode = self._section_mode(P, ds0, roles)
        elif pt == "line_1d":
            mode = "line"
        elif pt == "dist_1d":
            mode = "dist"
        elif pt in ("scatter_2d", "heatmap"):               # heatmap は散布モードの「描画タイプ」ラジオ
            mode = "scatter"
        elif pt == "agg_2d":
            mode = "agg"
        else:
            mode = "map"
        mk = f"{mode}{pid}"
        self.put(f"plot_mode_{pid}", mode)
        self.take(f"{P}.panel_id")
        self.expect(f"{P}.panel_id", str(pid))
        # 文字・記号 (全モード共通の「文字・記号」セクション)
        title = self.take(f"{P}.title")
        self.put(f"title_{mk}", str(title) if title else "")
        self.expect(f"{P}.title", str(title) if title else None)
        self.fontsize(f"title_fs_{mk}", f"{P}.title_fontsize")
        loc = self.take(f"{P}.title_loc")                   # 旧 config (キー無し) は center
        self.put(f"title_loc_{mk}", loc if loc in ("left", "center", "right") else "center")
        self.expect(f"{P}.title_loc", self.state[f"title_loc_{mk}"])
        self._panel_label(P, mk)
        self._texts(P, mk)
        self._markers(P, mk)
        if mode == "map":
            self._map_panel(P, mk, ds0, roles)
        elif mode == "line":
            self._box_aspect(P, mk)
            self._line_panel(P, mk, ds0, roles)
        elif mode == "dist":
            self._box_aspect(P, mk)
            self._dist_panel(P, mk, ds0, roles)
        elif mode == "scatter":
            self._box_aspect(P, mk, square=True)
            if pt == "heatmap":
                self._heatmap_panel(P, mk, ds0, roles)
            else:
                self._scatter_panel(P, mk, ds0, roles)
        elif mode == "agg":
            self._box_aspect(P, mk, square=True)
            self._agg_panel(P, mk, ds0, roles)
        else:
            self._box_aspect(P, mk)
            self._section_panel(P, mk, mode, ds0, roles)

    # --- 水平面図 ---
    def _map_panel(self, P: str, mk: str, ds0, roles: dict) -> None:
        tdim = roles.get("time")
        if self.take(f"{P}.box_aspect") is not None:
            self.consumed.discard(f"{P}.box_aspect")      # 地図では固定できない → 写せない項目
            self.expect(f"{P}.box_aspect", None)
        # 固定する次元: 時刻はパネルの添字、それ以外は各レイヤー側
        sel = dict(self.take(f"{P}.selection") or {})
        layer_sel = {}
        exp_sel = {}
        has_time = bool(tdim) and any(tdim in ds0[v].dims for v in ds0.data_vars)
        if tdim and tdim in sel:
            idx, val = time_index(ds0, tdim, sel.pop(tdim))
            self.put(f"sel_{mk}_{tdim}", idx)
            exp_sel[tdim] = val
        elif has_time:
            self.put(f"sel_{mk}_{tdim}", 0)
            exp_sel[tdim] = time_labels_and_values(ds0[tdim].values)[1][0]
            self.note("time_default_first", f"{P}.selection")
        if sel:
            layer_sel = dict(sel)
            self.note("panel_selection_to_layers", f"{P}.selection", dims=", ".join(sel))
        self.expect(f"{P}.selection", exp_sel)
        self._time_label(P, mk, tdim, exp_sel.get(tdim) if tdim else None)
        # 投影・範囲
        proj = self._projection(P, mk, ds0, roles)
        # 地図の装飾
        self._map(P, mk, proj)
        # レイヤー
        hdims = tuple(mc_dataset.horizontal_dims(ds0, roles) or (roles["lat"], roles["lon"]))
        self._layers(P, mk, roles, hdims, {"selection": {}, "region": None}, layer_sel,
                     exp_sel.get(tdim) if tdim else None, variables_of=mc_dataset.horizontal_map_variables)
        # 地図の凡例 (legend_settings_ui) はストーム名の凡例を出すトラックがあるときだけ画面に出る
        if mc_render.map_legend_active({"layers": _get(self.fc, f"{P}.layers") or []}):
            self._legend(P, mk)
        elif _get(self.fc, f"{P}.legend") != S.PANEL_DEFAULTS["horizontal_map"]()["legend"]:
            self.expect(f"{P}.legend", S.PANEL_DEFAULTS["horizontal_map"]()["legend"])

    # --- 断面 (鉛直断面 vsec / 時間断面 tsec) ---
    def _section_mode(self, P: str, ds0, roles: dict) -> str:
        """断面パネルを開く画面のモード: 時刻が軸なら時間断面 (tsec)、それ以外は鉛直断面 (vsec)。
        そのモードが画面に出ないデータなら HydrateError (app.py の mode_options と同じ条件)。"""
        x_dim, y_dim = _get(self.fc, f"{P}.x_dim"), _get(self.fc, f"{P}.y_dim")
        tdim = roles.get("time")
        if tdim and tdim in (x_dim, y_dim):
            if not (tdim in ds0.dims and (roles["vertical"] or roles["lat"] or roles["lon"])
                    and not mc_dataset.is_curvilinear(ds0, roles)):
                raise HydrateError(t("{path}: このデータでは時間断面を画面で開けません", path=P))
            return "tsec"
        if not (roles["vertical"] and (roles["lon"] or roles["lat"])):
            raise HydrateError(t("{path}: このデータでは鉛直断面を画面で開けません (鉛直座標と経度・緯度が必要です)",
                                 path=P))
        return "vsec"

    def _box_aspect(self, P: str, mk: str, *, square: bool = False) -> None:
        """「プロットサイズ」(地図以外): None = 固定しない、0.75 = matplotlib 既定 (6.4:4.8)、他 = 任意。
        散布・集計 2 次元・heatmap (square) では既定の選択肢が 1:1 (square) で 0.75 は任意扱い。"""
        v = self.take(f"{P}.box_aspect")
        if v is None:
            self.put(f"boxaspect_preset_{mk}", "none")
        elif square and abs(float(v) - 1.0) < 1e-9:
            self.put(f"boxaspect_preset_{mk}", "square")
            self.expect(f"{P}.box_aspect", 1.0)
        elif not square and abs(float(v) - 4.8 / 6.4) < 1e-9:
            self.put(f"boxaspect_preset_{mk}", "default")
            self.expect(f"{P}.box_aspect", 4.8 / 6.4)
        else:
            self.put(f"boxaspect_preset_{mk}", "custom")
            self.put(f"boxaspect_val_{mk}", self.num(f"{P}.box_aspect", 0.05, 20.0))

    @staticmethod
    def _section_variables(ds, x_dim: str, y_dim: str, is_path: bool) -> list[str]:
        """断面で描ける変数 (app.py の _vsec_mode_ui / _tsec_mode_ui と同じ規則)。"""
        if not is_path:
            return list(mc_dataset.section_variables(ds, x_dim, y_dim))
        hd = mc_dataset.horizontal_dims(ds, mc_dataset.detect_coord_roles(ds))
        if not hd:
            return []
        return [str(v) for v in ds.data_vars if all(d in ds[v].dims for d in (*hd, y_dim))]

    def _section_panel(self, P: str, mk: str, mode: str, ds0, roles: dict) -> None:
        tdim = roles.get("time")
        x_dim, y_dim = self.take(f"{P}.x_dim"), self.take(f"{P}.y_dim")
        if y_dim not in ds0.dims:
            raise HydrateError(t("{path}: y_dim {dim} はデータの次元にありません", path=P, dim=y_dim))
        x_time = y_time = None
        fixed_dim = None
        if mode == "vsec":
            orient, fixed_dim, keep, x_dim = self._vsec_orient(P, mk, ds0, roles, x_dim, y_dim)
            is_path = _get(self.fc, f"{P}.section_path") is not None
            x_key = f"{x_dim}_{orient}" if is_path else x_dim
            x_is_lon = (orient == "parallel") if is_path else None
        else:
            orient, keep = self._tsec_kind(P, mk, roles, x_dim, y_dim)
            is_path, x_key, x_is_lon = False, x_dim, None
            tl = time_labels_and_values(ds0[tdim].values)
            if x_dim == tdim:
                x_time = (tdim, *tl)
            else:
                y_time = (tdim, *tl)
            if self.take(f"{P}.section_path") is not None:   # 時間断面に経路は無い
                self.consumed.discard(f"{P}.section_path")
                self.expect(f"{P}.section_path", None)

        def variables_of(ds):
            return self._section_variables(ds, x_dim, y_dim, is_path)

        self._section_ranges(P, mk, mode, orient, ds0, roles, x_dim, y_dim)
        # 固定する次元: 鉛直断面では時刻 (と、描画軸・固定する緯度経度以外の次元) がパネル側、
        # 固定する緯度経度は各レイヤー側 (selection_widgets の skip_dims)。時間断面はすべてレイヤー側
        sel = dict(self.take(f"{P}.selection") or {})
        exp_sel: dict = {}
        layer_sel: dict = {}
        if mode == "vsec":
            seen = [fixed_dim] if fixed_dim else []
            for var in variables_of(ds0):
                for dim in ds0[var].dims:
                    if dim in keep or dim in seen or dim not in ds0.coords:
                        continue
                    seen.append(dim)
                    if dim == tdim:
                        if dim in sel:
                            idx, val = time_index(ds0, tdim, sel.pop(tdim))
                        else:
                            idx, val = 0, time_labels_and_values(ds0[tdim].values)[1][0]
                            self.note("time_default_first", f"{P}.selection")
                        self.put(f"sel_{mk}_{tdim}", idx)
                        exp_sel[tdim] = val
                    else:
                        choices = dim_choices(ds0[dim].values)
                        choice = (dim_choice(ds0, dim, sel.pop(dim)) if dim in sel
                                  else choices[_default_dim_index(ds0, dim, roles, choices)])
                        self.put(f"sel_{mk}_{dim}", choice)
                        exp_sel[dim] = choice
                        layer_sel[dim] = choice               # レイヤー側の同じ次元の既定も揃える
        if sel:
            layer_sel.update(sel)
            self.note("panel_selection_to_layers", f"{P}.selection", dims=", ".join(sel))
        self.expect(f"{P}.selection", exp_sel)
        panel_time = exp_sel.get(tdim) if tdim else None
        self._time_label(P, mk, tdim if mode == "vsec" else None, panel_time)
        if mode == "tsec":
            for j, lay in enumerate(_get(self.fc, f"{P}.layers") or []):
                if lay.get("kind") in ("vector", "stream"):
                    raise HydrateError(t("{path}: 時間断面ではベクトル・流線は描けません", path=f"{P}.layers[{j}]"))
        self._layers(P, mk, roles, keep, {"x_dim": x_dim}, layer_sel, panel_time,
                     variables_of=variables_of, averaging=True)
        self._section_axis(P, mk, ds0, roles, x_dim, y_dim, x_key, x_is_lon,
                           lonlat_ticks=orient in ("grid_row", "grid_col", "great_circle"))
        if mode == "vsec":
            self._terrain(P, mk, ds0, y_dim)
        else:
            default = C.default_section_panel()["terrain"]
            if _get(self.fc, f"{P}.terrain") != default:      # 時間断面に地形マスクは無い → 写せない項目
                self.expect(f"{P}.terrain", default)
        self._frame_background(P, mk, ds0, x_time, y_time)


    # --- 1 次元プロット ---
    def _line_panel(self, P: str, mk: str, ds0, roles: dict) -> None:
        """app.py `_line_mode_ui` に写す: プロット軸・範囲・時刻の固定・レイヤー・棒グラフの配置・軸・凡例・図枠と背景。"""
        tdim = roles.get("time")
        x_dim = self.take(f"{P}.x_dim")
        candidates = [str(d) for d in ds0.dims if d in ds0.coords]
        if x_dim not in candidates:
            raise HydrateError(t("{path}: x_dim {dim} は座標を持つ次元 ({dims}) にしてください", path=P, dim=x_dim,
                                 dims=", ".join(candidates)))
        self.put(f"line_x_dim_{mk}", x_dim)
        A = f"{P}.axis"
        xv_raw = union_coord_values(self.datasets, x_dim)
        x_is_time = bool(np.issubdtype(np.asarray(xv_raw).dtype, np.datetime64))
        cyclic = bool(self.take(f"{A}.cyclic_x"))
        if x_dim == roles.get("lon"):
            self.put(f"line_cyclic_{mk}_{x_dim}", cyclic)
        elif cyclic:                                        # 経度軸でなければ画面に無い
            self.consumed.discard(f"{A}.cyclic_x")
            self.expect(f"{A}.cyclic_x", False)
            cyclic = False
        self._line_ranges(P, mk, ds0, x_dim, xv_raw, x_is_time, cyclic)

        def variables_of(ds):
            return [str(v) for v in ds.data_vars if x_dim in ds[v].dims and mc_dataset.is_plottable_variable(ds[v])]

        variables = variables_of(ds0)
        if not variables:
            raise HydrateError(t("{path}: プロット軸 {dim} を持つ変数が {dsid} にありません", path=P, dim=x_dim,
                                 dsid=self.entries[0]["id"]))
        has_time_to_fix = bool(tdim) and tdim != x_dim and any(tdim in ds0[v].dims for v in variables)
        # 固定する次元: 時刻だけパネル側 (selection_widgets は時刻以外を skip)、他はすべてレイヤー側
        sel = dict(self.take(f"{P}.selection") or {})
        exp_sel: dict = {}
        layer_sel: dict = {}
        panel_time = None
        if has_time_to_fix:
            if tdim in sel:
                idx, val = time_index(ds0, tdim, sel.pop(tdim))
            else:
                idx, val = 0, time_labels_and_values(ds0[tdim].values)[1][0]
                self.note("time_default_first", f"{P}.selection")
            self.put(f"sel_{mk}_{tdim}", idx)
            exp_sel[tdim] = val
            panel_time = val
        if sel:
            layer_sel.update(sel)
            self.note("panel_selection_to_layers", f"{P}.selection", dims=", ".join(sel))
        self.expect(f"{P}.selection", exp_sel)
        self._time_label(P, mk, tdim if has_time_to_fix else None, panel_time)
        self._layers(P, mk, roles, (x_dim,), {"plot_type": "line_1d", "x_dim": x_dim}, layer_sel, panel_time,
                     variables_of=variables_of, averaging=True)
        # 棒グラフの配置 (bar レイヤーがあるときだけ画面に出る)
        has_bar = any(lay.get("kind") == "bar" for lay in (_get(self.fc, f"{P}.layers") or []))
        bm, gap = self.take(f"{A}.bar_mode"), self.take(f"{A}.bar_dodge_gap")
        if has_bar:
            if bm not in ("overlap", "dodge", "stack"):
                self.note("value_default", f"{A}.bar_mode", value="overlap")
                bm = "overlap"
            self.put(f"bar_mode_{mk}", bm)
            self.expect(f"{A}.bar_mode", bm)
            if bm == "dodge":
                self.put(f"bar_dodge_gap_{mk}", self.num(f"{A}.bar_dodge_gap", 0.0, 0.5, default=0.05))
            else:
                if gap not in (None, 0.05):
                    self.consumed.discard(f"{A}.bar_dodge_gap")
                self.expect(f"{A}.bar_dodge_gap", 0.05)
        else:
            if bm not in (None, "overlap"):
                self.consumed.discard(f"{A}.bar_mode")
            if gap not in (None, 0.05):
                self.consumed.discard(f"{A}.bar_dodge_gap")
            self.expect(f"{A}.bar_mode", "overlap")
            self.expect(f"{A}.bar_dodge_gap", 0.05)
        self._line_axis(P, mk, x_dim, x_is_time)
        self._legend(P, mk)
        x_time = (x_dim, *time_labels_and_values(xv_raw)) if x_is_time else None
        self._frame_background(P, mk, ds0, x_time, None, full_frame=True)

    def _line_ranges(self, P: str, mk: str, ds0, x_dim: str, xv_raw, x_is_time: bool, cyclic: bool) -> None:
        """プロット軸の範囲 (linked_range_ui / linked_time_range_ui / 周期的展開の数値入力)。
        数値軸は入力値そのまま (格子点に丸めない)、時刻は時刻の選択肢。全範囲なら画面は ranges に書かない。"""
        R = f"{P}.ranges"
        ranges = dict(_get(self.fc, R) or {})
        exp: dict = {}
        rng = ranges.pop(x_dim, None)
        if rng is not None:
            self.consumed.add(f"{R}.{x_dim}")
            if not (isinstance(rng, (list, tuple)) and len(rng) == 2):
                raise HydrateError(t("{path}: 範囲 {value} は [下限, 上限] の 2 つの値にしてください", path=f"{R}.{x_dim}",
                                     value=rng))
        slider, lo_key, hi_key = (f"line_xrange_{mk}_{x_dim}", f"line_xrange_lo_{mk}_{x_dim}",
                                  f"line_xrange_hi_{mk}_{x_dim}")
        if x_is_time:
            labels, vals = time_labels_and_values(xv_raw)
            if rng is not None:
                i0, i1 = self._time_bounds_values(np.asarray(xv_raw), rng[0], rng[1], f"{R}.{x_dim}")
            else:
                i0, i1 = 0, len(labels) - 1
            self.put(slider, (labels[i0], labels[i1]))
            self.put(lo_key, labels[i0])
            self.put(hi_key, labels[i1])
            if (i0, i1) != (0, len(labels) - 1):
                exp[x_dim] = [vals[i0], vals[i1]]
        else:
            try:
                xv = [float(v) for v in xv_raw]
            except (TypeError, ValueError):
                xv = None
            if xv is None:                                  # 非数値の軸: 範囲の画面は無い
                if rng is not None:
                    self.consumed.discard(f"{R}.{x_dim}")
            elif cyclic:
                # 周期的展開: 数値入力 (360° を超えてもよい)。画面は常に ranges に書く
                if rng is not None:
                    lo, hi = float(rng[0]), float(rng[1])
                else:
                    lo, hi = xv[0], xv[-1]
                    self.note("value_default", f"{R}.{x_dim}", value=f"[{lo:g}, {hi:g}]")
                self.put(f"line_xrange_lo_cyc_{mk}_{x_dim}", lo)
                self.put(f"line_xrange_hi_cyc_{mk}_{x_dim}", hi)
                exp[x_dim] = [lo, hi]
            else:
                full = (min(xv), max(xv))
                if rng is not None:
                    try:
                        lo, hi = sorted((float(rng[0]), float(rng[1])))
                    except (TypeError, ValueError):
                        raise HydrateError(t("{path}: 範囲 {value} を数値として読めません", path=f"{R}.{x_dim}",
                                             value=rng))
                else:
                    lo, hi = full
                i = min(range(len(xv)), key=lambda k: abs(xv[k] - lo))
                j = min(range(len(xv)), key=lambda k: abs(xv[k] - hi))
                self.put(slider, (xv[min(i, j)], xv[max(i, j)]))
                self.put(lo_key, lo)
                self.put(hi_key, hi)
                if (lo, hi) != full:
                    exp[x_dim] = [lo, hi]
        self.expect(R, exp)                                 # 残り (プロット軸でない次元の範囲) は写せない項目

    def _lim_pair(self, A: str, name: str, key: str, mk: str) -> None:
        """「範囲を手動指定」checkbox + 最小/最大の number_input (x_lim / y_lim / y2_lim)。"""
        v = self.take(f"{A}.{name}")
        self.put(f"{key}_manual_{mk}", v is not None)
        if v is None:
            return
        try:
            lo, hi = float(v[0]), float(v[1])
        except (TypeError, ValueError, IndexError):
            raise HydrateError(t("{path}: 範囲 {value} は [下限, 上限] の 2 つの値にしてください", path=f"{A}.{name}",
                                 value=v))
        self.put(f"{key}_lo_{mk}", lo)
        self.put(f"{key}_hi_{mk}", hi)
        self.expect(f"{A}.{name}", [lo, hi])

    def _line_axis(self, P: str, mk: str, x_dim: str, x_is_time: bool) -> None:
        """line_axis_settings_ui (軸・ラベル・第 2 軸・目盛) に写す。"""
        A = f"{P}.axis"
        # 軸 (axis_basic_ui)
        self.flag(f"{A}.log_x", f"logx_{mk}", available=not x_is_time)
        self.put(f"logy_{mk}", bool(self.take(f"{A}.log_y")))
        self.put(f"invx_{mk}", bool(self.take(f"{A}.invert_x")))
        self.put(f"invy_{mk}", bool(self.take(f"{A}.invert_y")))
        self.put(f"swapy_{mk}", bool(self.take(f"{A}.swap_y_sides")))
        self.put(f"tightx_{mk}", bool(self.take(f"{A}.tight_x")))
        self.put(f"tighty_{mk}", bool(self.take(f"{A}.tight_y")))
        if x_is_time:
            if self.take(f"{A}.x_lim") is not None:        # 時間軸では範囲の手動指定は画面に無い
                self.consumed.discard(f"{A}.x_lim")
                self.expect(f"{A}.x_lim", None)
            self.strftime(f"tfmt_{mk}", f"{A}.time_axis_format")
        else:
            self._lim_pair(A, "x_lim", "xlim", mk)
            if self.take(f"{A}.time_axis_format") is not None:
                self.consumed.discard(f"{A}.time_axis_format")
                self.expect(f"{A}.time_axis_format", None)
        self._lim_pair(A, "y_lim", "ylim", mk)
        # ラベル (x の key は軸の次元名を含む)
        for name, key in (("x_label", f"xlab_{mk}_{x_dim}"), ("y_label", f"ylab_{mk}")):
            v = self.take(f"{A}.{name}")
            self.put(key, str(v) if v else "")
            self.expect(f"{A}.{name}", str(v) if v else None)
        self._axis_label_style(A, mk)
        self._secondary_axis(A, mk)
        self._axis_ticks(A, mk, x_is_time=x_is_time, y_is_time=False)

    def _secondary_axis(self, A: str, mk: str) -> None:
        """「第 2 軸 (右)」expander (secondary_axis_ui)。"""
        v = self.take(f"{A}.y2_label")
        self.put(f"y2lab_{mk}", str(v) if v else "")
        self.expect(f"{A}.y2_label", str(v) if v else None)
        self.put(f"logy2_{mk}", bool(self.take(f"{A}.log_y2")))
        self.put(f"invy2_{mk}", bool(self.take(f"{A}.invert_y2")))
        self._lim_pair(A, "y2_lim", "y2lim", mk)
        align = self.take(f"{A}.y2_align_value")
        self.put(f"y2align_{mk}", align is not None)
        if align is not None:
            self.put(f"y2align_v_{mk}", float(align))
            self.expect(f"{A}.y2_align_value", float(align))
        self.put(f"showy2t_{mk}", bool(self.take(f"{A}.show_y2_ticklabels")))
        self._tick_mode(A, mk, "y2", available=True)
        self.put(f"y2minor_{mk}", bool(self.take(f"{A}.show_y2_minor_ticks")))
        self.put(f"gridy2_{mk}", bool(self.take(f"{A}.grid.show_y2")))

    def _legend(self, P: str, mk: str) -> None:
        """「凡例」expander (legend_settings_ui)。非表示のとき画面は既定の dict を返す。"""
        Lg = f"{P}.legend"
        show = bool(self.take(f"{Lg}.show"))
        self.put(f"legend_show_{mk}", show)
        loc, x, y, anchor = (self.take(f"{Lg}.loc"), self.take(f"{Lg}.x"), self.take(f"{Lg}.y"),
                             self.take(f"{Lg}.anchor"))
        if not show:
            self.take(f"{Lg}.fontsize")
            _set(self.fc, Lg, {**C.default_legend(), "show": False})
            return
        if loc not in _LEGEND_LOCS:
            self.note("value_default", f"{Lg}.loc", value="best")
            loc = "best"
        self.put(f"legend_loc_{mk}", loc)
        self.expect(f"{Lg}.loc", loc)
        xy = x is not None and y is not None
        self.put(f"legend_xy_{mk}", xy)
        if xy:
            self.put(f"legend_x_{mk}", self.num(f"{Lg}.x", -1.0, 2.0))
            self.put(f"legend_y_{mk}", self.num(f"{Lg}.y", -1.0, 2.0))
            if anchor not in _LEGEND_ANCHORS:
                self.note("value_default", f"{Lg}.anchor", value="lower left")
                anchor = "lower left"
            self.put(f"legend_anchor_{mk}", anchor)
            self.expect(f"{Lg}.anchor", anchor)
        else:
            for k, val in (("x", x), ("y", y)):            # 片方だけの指定は使われない
                if val is not None:
                    self.consumed.discard(f"{Lg}.{k}")
                self.expect(f"{Lg}.{k}", None)
            if anchor not in (None, "lower left"):
                self.consumed.discard(f"{Lg}.anchor")
            self.expect(f"{Lg}.anchor", "lower left")
        self.fontsize(f"legend_fs_{mk}", f"{Lg}.fontsize")

    def _vsec_orient(self, P: str, mk: str, ds0, roles: dict, x_dim, y_dim):
        """「断面」の向き。(orient, 固定する次元, keep_dims, x_dim) を返す。経路断面なら
        x_dim は render.SECTION_PATH_DIM になる。"""
        if y_dim != roles["vertical"]:
            raise HydrateError(t("{path}: 鉛直断面の y_dim は鉛直座標 {dim} にしてください", path=P,
                                 dim=roles["vertical"]))
        curvi = mc_dataset.is_curvilinear(ds0, roles)
        hdims = mc_dataset.horizontal_dims(ds0, roles) if curvi else None
        path = self.take(f"{P}.section_path")
        if path is not None:
            kind = (path or {}).get("kind")
            allowed = ("parallel", "meridian", "great_circle") if curvi else ("great_circle",)
            if kind not in allowed:
                raise HydrateError(t("{path}: 経路 {kind} はこのデータの画面では選べません (選べるのは {allowed})",
                                     path=f"{P}.section_path", kind=kind, allowed=", ".join(allowed)))
            if not (roles["lon"] and roles["lat"]):
                raise HydrateError(t("{path}: 経路断面には経度と緯度の座標が必要です", path=f"{P}.section_path"))
            self.put(f"vsec_orient_{mk}", kind)
            self._section_path(P, mk, path)
            self.expect(f"{P}.x_dim", mc_render.SECTION_PATH_DIM)
            keep = (*(hdims or (roles["lat"], roles["lon"])), y_dim)
            return kind, None, keep, mc_render.SECTION_PATH_DIM
        if curvi:
            if x_dim == hdims[1]:
                orient, fixed_dim = "grid_row", hdims[0]
            elif x_dim == hdims[0]:
                orient, fixed_dim = "grid_col", hdims[1]
            else:
                raise HydrateError(t("{path}: x_dim {dim} は水平の格子の次元 ({dims}) にしてください", path=P,
                                     dim=x_dim, dims=", ".join(hdims)))
        elif roles["lon"] and x_dim == roles["lon"]:
            orient, fixed_dim = "lon_height", roles["lat"]
        elif roles["lat"] and x_dim == roles["lat"]:
            orient, fixed_dim = "lat_height", roles["lon"]
        else:
            raise HydrateError(t("{path}: x_dim {dim} は経度か緯度 ({dims}) にしてください", path=P, dim=x_dim,
                                 dims=", ".join(d for d in (roles["lon"], roles["lat"]) if d)))
        self.put(f"vsec_orient_{mk}", orient)
        return orient, fixed_dim, (x_dim, y_dim), x_dim

    def _section_path(self, P: str, mk: str, path: dict) -> None:
        SP = f"{P}.section_path"
        kind = path["kind"]
        if kind == "parallel":
            exp = {"kind": kind,
                   "lat": self.num(f"{SP}.lat", -90.0, 90.0, default=0.0),
                   "lon_range": [self.num(f"{SP}.lon_range[0]", -720.0, 720.0, default=0.0),
                                 self.num(f"{SP}.lon_range[1]", -720.0, 720.0, default=360.0)],
                   "npoints": None}
            self.put(f"vsec_par_lat_{mk}", exp["lat"])
            self.put(f"vsec_par_lon0_{mk}", exp["lon_range"][0])
            self.put(f"vsec_par_lon1_{mk}", exp["lon_range"][1])
        elif kind == "meridian":
            exp = {"kind": kind,
                   "lon": self.num(f"{SP}.lon", -720.0, 720.0, default=0.0),
                   "lat_range": [self.num(f"{SP}.lat_range[0]", -90.0, 90.0, default=-90.0),
                                 self.num(f"{SP}.lat_range[1]", -90.0, 90.0, default=90.0)],
                   "npoints": None}
            self.put(f"vsec_mer_lon_{mk}", exp["lon"])
            self.put(f"vsec_mer_lat0_{mk}", exp["lat_range"][0])
            self.put(f"vsec_mer_lat1_{mk}", exp["lat_range"][1])
        else:
            exp = {"kind": kind,
                   "start": [self.num(f"{SP}.start[0]", -720.0, 720.0, default=0.0),
                             self.num(f"{SP}.start[1]", -90.0, 90.0, default=0.0)],
                   "end": [self.num(f"{SP}.end[0]", -720.0, 720.0, default=90.0),
                           self.num(f"{SP}.end[1]", -90.0, 90.0, default=0.0)],
                   "npoints": None}
            self.put(f"vsec_gc_lon0_{mk}", exp["start"][0])
            self.put(f"vsec_gc_lat0_{mk}", exp["start"][1])
            self.put(f"vsec_gc_lon1_{mk}", exp["end"][0])
            self.put(f"vsec_gc_lat1_{mk}", exp["end"][1])
        npoints = self.take(f"{SP}.npoints")
        self.put(f"vsec_np_auto_{mk}", npoints is None)
        if npoints is not None:
            exp["npoints"] = self.num(f"{SP}.npoints", 2, 5000, as_int=True)
            self.put(f"vsec_np_{mk}", exp["npoints"])
        _set(self.fc, SP, exp)

    def _tsec_kind(self, P: str, mk: str, roles: dict, x_dim, y_dim):
        tdim = roles["time"]
        if x_dim == tdim and roles["vertical"] and y_dim == roles["vertical"]:
            kind = "time_height"
        elif y_dim == tdim and roles["lat"] and x_dim == roles["lat"]:
            kind = "time_lat"
        elif y_dim == tdim and roles["lon"] and x_dim == roles["lon"]:
            kind = "time_lon"
        else:
            raise HydrateError(t("{path}: 時間断面の軸 (x_dim = {x}, y_dim = {y}) は画面で選べません "
                                 "(時刻–鉛直、緯度–時刻、経度–時刻のいずれか)", path=P, x=x_dim, y=y_dim))
        self.put(f"tsec_kind_{mk}", kind)
        return kind, (x_dim, y_dim)

    def _snap_range(self, choices: list, lo, hi, path: str) -> tuple[float, float]:
        """select_slider の範囲 (格子点の値の組) に写す。範囲内の最初と最後の格子点を選択肢の並び順で返す
        (render は coord_slice で範囲内の格子点を取るので、選ばれる点は変わらない)。"""
        try:
            vmin, vmax = sorted((float(lo), float(hi)))
        except (TypeError, ValueError):
            raise HydrateError(t("{path}: 範囲 {value} を数値として読めません", path=path, value=[lo, hi]))
        eps = 1e-9 * max(1.0, abs(vmin), abs(vmax))
        inside = [c for c in choices if vmin - eps <= float(c) <= vmax + eps]
        if not inside:
            raise HydrateError(t("{path}: 範囲 {value} に格子点がありません", path=path,
                                 value=f"{vmin:g}〜{vmax:g}"))
        lo_c, hi_c = float(inside[0]), float(inside[-1])
        if sorted((lo_c, hi_c)) != [vmin, vmax] and (abs(min(lo_c, hi_c) - vmin) > eps
                                                     or abs(max(lo_c, hi_c) - vmax) > eps):
            self.note("range_snapped", path, value=f"{float(lo):g}〜{float(hi):g}",
                      snapped=f"{lo_c:g}〜{hi_c:g}")
        return lo_c, hi_c

    def _time_bounds(self, ds, tdim: str, lo, hi, path: str) -> tuple[int, int]:
        """時刻の範囲 → (先頭の添字, 末尾の添字)。範囲内の時刻が無ければ HydrateError。"""
        tv = ds[tdim].values
        if np.issubdtype(tv.dtype, np.datetime64):
            return self._time_bounds_values(tv, lo, hi, path)
        i0, i1 = time_index(ds, tdim, lo)[0], time_index(ds, tdim, hi)[0]
        return min(i0, i1), max(i0, i1)

    def _time_bounds_values(self, tv, lo, hi, path: str) -> tuple[int, int]:
        """datetime64 の配列 tv に対する _time_bounds (1 次元プロットの軸は全ファイルの時刻の和集合)。"""
        try:
            a, b = sorted((np.datetime64(str(lo)), np.datetime64(str(hi))))
        except ValueError:
            raise HydrateError(t("{path}: 時刻の範囲 {value} に時刻がありません", path=path, value=[lo, hi]))
        idx = np.where((tv >= a) & (tv <= b))[0]
        if not len(idx):
            raise HydrateError(t("{path}: 時刻の範囲 {value} に時刻がありません", path=path, value=[lo, hi]))
        i0, i1 = int(idx[0]), int(idx[-1])
        if tv[i0] != a or tv[i1] != b:
            labels = time_labels_and_values(tv)[0]
            self.note("range_snapped", path, value=f"{lo}〜{hi}", snapped=f"{labels[i0]}〜{labels[i1]}")
        return i0, i1

    def _section_ranges(self, P: str, mk: str, mode: str, orient: str, ds0, roles: dict, x_dim, y_dim) -> None:
        """軸方向の範囲 (select_slider)。全範囲なら画面は ranges に書かない。"""
        R = f"{P}.ranges"
        ranges = dict(_get(self.fc, R) or {})
        exp: dict = {}
        if mode == "vsec":
            lev = [float(v) for v in ds0[y_dim].values]
            if y_dim in ranges:
                self.consumed.add(f"{R}.{y_dim}")
                lo, hi = self._snap_range(lev, *ranges.pop(y_dim), path=f"{R}.{y_dim}")
            else:
                lo, hi = lev[0], lev[-1]
            self.put(f"vsec_range_{mk}", (lo, hi))
            if (lo, hi) != (lev[0], lev[-1]):
                exp[y_dim] = [lo, hi]
            if orient in ("lon_height", "lat_height", "grid_row", "grid_col"):
                xv = [float(v) for v in ds0[x_dim].values]
                if x_dim in ranges:
                    self.consumed.add(f"{R}.{x_dim}")
                    lo, hi = self._snap_range(xv, *ranges.pop(x_dim), path=f"{R}.{x_dim}")
                else:
                    lo, hi = xv[0], xv[-1]
                key = "vsec_xrange" if orient in ("lon_height", "lat_height") else "vsec_grange"
                self.put(f"{key}_{mk}", (lo, hi))
                if (lo, hi) != (xv[0], xv[-1]):
                    exp[x_dim] = [lo, hi]
        else:
            tdim = roles["time"]
            labels, vals = time_labels_and_values(ds0[tdim].values)
            if tdim in ranges:
                self.consumed.add(f"{R}.{tdim}")
                i0, i1 = self._time_bounds(ds0, tdim, *ranges.pop(tdim), path=f"{R}.{tdim}")
            else:
                i0, i1 = 0, len(labels) - 1
            self.put(f"tsec_range_{mk}", (labels[i0], labels[i1]))
            if (i0, i1) != (0, len(labels) - 1):
                exp[tdim] = [vals[i0], vals[i1]]
            # 時刻以外の軸 (鉛直・緯度・経度) の範囲 (_tsec_mode_ui の種類ごとの select_slider)
            other = y_dim if orient == "time_height" else x_dim
            okey = {"time_height": "tsec_levrange", "time_lat": "tsec_latrange",
                    "time_lon": "tsec_lonrange"}[orient]
            ov = [float(v) for v in ds0[other].values]
            if len(ov) >= 2:
                if other in ranges:
                    self.consumed.add(f"{R}.{other}")
                    lo, hi = self._snap_range(ov, *ranges.pop(other), path=f"{R}.{other}")
                else:
                    lo, hi = ov[0], ov[-1]
                self.put(f"{okey}_{mk}", (lo, hi))
                if (lo, hi) != (ov[0], ov[-1]):
                    exp[other] = [lo, hi]
        # 残り (描画軸でない次元の範囲) は画面に無い → 写せない項目として残る
        self.expect(R, exp)

    def _section_axis(self, P: str, mk: str, ds0, roles: dict, x_dim, y_dim, x_key: str,
                      x_is_lon: bool | None, *, lonlat_ticks: bool) -> None:
        """axis_settings_ui (軸・ラベル・目盛・目盛線) に写す。"""
        A = f"{P}.axis"
        tdim = roles.get("time")
        x_is_time = (x_dim == tdim and x_dim in ds0.coords
                     and np.issubdtype(ds0[x_dim].dtype, np.datetime64))
        y_is_time = y_dim == tdim and np.issubdtype(ds0[y_dim].dtype, np.datetime64)
        if x_is_lon is None:
            x_is_lon = x_dim == roles.get("lon")
        # 軸
        self.put(f"invx_{mk}_{x_key}", bool(self.take(f"{A}.invert_x")))
        self.put(f"invy_{mk}_{y_dim}", bool(self.take(f"{A}.invert_y")))
        self.put(f"swapy_{mk}", bool(self.take(f"{A}.swap_y_sides")))
        self.flag(f"{A}.log_y", f"logy_{mk}_{y_dim}", available=not y_is_time)
        self.flag(f"{A}.x_lon_east_west", f"lonew_{mk}_{x_key}", available=bool(x_is_lon))
        self.flag(f"{A}.x_lonlat_ticks", f"vsec_llticks_{mk}", available=lonlat_ticks)
        if x_is_time or y_is_time:
            self.strftime(f"tfmt_{mk}", f"{A}.time_axis_format")
        elif self.take(f"{A}.time_axis_format") is not None:
            self.consumed.discard(f"{A}.time_axis_format")
            self.expect(f"{A}.time_axis_format", None)
        # 時間軸の範囲の手動指定 (axis_settings_ui「時間軸の範囲を手動指定」: ISO 文字列の 2 値)。
        # 時刻でない軸の x_lim / y_lim は断面の画面に無い → 写せない項目
        tlim_name = "x_lim" if x_is_time else ("y_lim" if y_is_time else None)
        for name in ("x_lim", "y_lim"):
            v = self.take(f"{A}.{name}")
            if name != tlim_name:
                if v is not None:
                    self.consumed.discard(f"{A}.{name}")
                    self.expect(f"{A}.{name}", None)
                continue
            self.put(f"tlim_manual_{mk}", v is not None)
            if v is None:
                continue
            try:
                lo, hi = (parse_time_text(x) for x in v)
            except (TypeError, ValueError):
                lo = hi = None
            if lo is None or hi is None:
                raise HydrateError(t("{path}: 時間軸の範囲 {value} は ISO 形式の時刻 2 つ [開始, 終了] にしてください",
                                     path=f"{A}.{name}", value=v))
            self.put(f"tlim_lo_{mk}", lo)
            self.put(f"tlim_hi_{mk}", hi)
            self.expect(f"{A}.{name}", [lo, hi])
        # ラベル (空欄 = None。画面の初期値は「次元名 [units]」だが、封筒の値をそのまま写す)
        for name, key in (("x_label", f"xlab_{mk}_{x_key}"), ("y_label", f"ylab_{mk}_{y_dim}")):
            v = self.take(f"{A}.{name}")
            self.put(key, str(v) if v else "")
            self.expect(f"{A}.{name}", str(v) if v else None)
        self._axis_label_style(A, mk)
        self._axis_ticks(A, mk, x_is_time=x_is_time, y_is_time=y_is_time)

    def _axis_label_style(self, A: str, mk: str) -> None:
        """「ラベル」expander の文字サイズと体裁 (label_style_ui。断面・1 次元プロット共通)。"""
        self.fontsize(f"labfs_{mk}", f"{A}.label_fontsize")
        self.opt_color(f"labcoluse_{mk}", f"labcol_{mk}", f"{A}.label_color")
        weight = self.take(f"{A}.label_weight")
        self.put(f"labbold_{mk}", weight == "bold")
        self.expect(f"{A}.label_weight", "bold" if weight == "bold" else "normal")
        self.put(f"labital_{mk}", bool(self.take(f"{A}.label_italic")))
        pad = self.take(f"{A}.label_pad")
        self.put(f"labpaduse_{mk}", pad is not None)
        if pad is not None:
            self.put(f"labpad_{mk}", float(pad))
            self.expect(f"{A}.label_pad", float(pad))
        rx, ry = self.take(f"{A}.x_label_rotation"), self.take(f"{A}.y_label_rotation")
        use = rx is not None or ry is not None
        self.put(f"labrotuse_{mk}", use)
        if use:
            for ax, name, v, d in (("x", "x_label_rotation", rx, 0.0), ("y", "y_label_rotation", ry, 90.0)):
                if v is None:                                  # 回転は x/y 一組で指定される
                    self.note("value_default", f"{A}.{name}", value=f"{d:g}")
                    v = d
                self.put(f"{ax}labrot_{mk}", float(v))
                self.expect(f"{A}.{name}", float(v))

    def _axis_ticks(self, A: str, mk: str, *, x_is_time: bool, y_is_time: bool, rotation_panel: str | None = None,
                    minor: bool = True, grid: bool = True) -> None:
        """「目盛」expander (axis_ticks_ui。断面・1 次元プロット・集計・散布・heatmap 共通): 文字・回転・目盛位置・補助目盛・
        太さ・目盛線。目盛線の色・太さ・線種は x / y (1 次元プロットでは第 2 軸も) のどれかが on のときだけ画面に出る。
        heatmap (rotation_panel = パネルのパス) では回転はパネル直下の xtick_rotation / ytick_rotation (`hm_xrot_` /
        `hm_yrot_`、カテゴリ軸用) で、axis 側の回転・補助目盛 (minor=False)・目盛線 (grid=False) は画面に無い。"""
        self.fontsize(f"tickfs_{mk}", f"{A}.tick_fontsize")
        self.put(f"showxt_{mk}", bool(self.take(f"{A}.show_x_ticklabels")))
        self.put(f"showyt_{mk}", bool(self.take(f"{A}.show_y_ticklabels")))
        if rotation_panel is None:
            self.put(f"xtrot_{mk}", self.num(f"{A}.x_tick_rotation", -90.0, 90.0, default=0.0))
            self.put(f"ytrot_{mk}", self.num(f"{A}.y_tick_rotation", -90.0, 90.0, default=0.0))
        else:
            for ax in ("x", "y"):
                if self.take(f"{A}.{ax}_tick_rotation") not in (None, 0, 0.0):
                    self.consumed.discard(f"{A}.{ax}_tick_rotation")
                    self.expect(f"{A}.{ax}_tick_rotation", 0.0)
                self.put(f"hm_{ax}rot_{mk}", self.num(f"{rotation_panel}.{ax}tick_rotation", -90.0, 90.0, default=0.0))
                self.expect(f"{rotation_panel}.{ax}tick_rotation", self.state[f"hm_{ax}rot_{mk}"])
        self._tick_mode(A, mk, "x", available=not x_is_time)
        self._tick_mode(A, mk, "y", available=not y_is_time)
        # 時間軸の show_*_minor_ticks は _time_ticks が「補助目盛」(自動) に写す (checkbox は時間軸に無い)
        self._time_ticks(A, mk, "x", available=x_is_time)
        self._time_ticks(A, mk, "y", available=y_is_time)
        if not x_is_time:
            self.flag(f"{A}.show_x_minor_ticks", f"xminor_{mk}", available=minor)
        if not y_is_time:
            self.flag(f"{A}.show_y_minor_ticks", f"yminor_{mk}", available=minor)
        tw = self.take(f"{A}.tick_width")
        self.put(f"tickwuse_{mk}", tw is not None)
        if tw is not None:
            self.put(f"tickw_{mk}", self.num(f"{A}.tick_width", 0.1, 5.0))
        # 目盛線 (色・太さ・線種は x か y が on のときだけ画面に出る)
        G = f"{A}.grid"
        if not grid:                                        # heatmap に目盛線は無い → 変えてあれば写せない項目
            for k, d in (("show_x", False), ("show_y", False), ("color", "gray"), ("width", 0.5), ("linestyle", ":"),
                         ("minor", False)):
                if _get(self.fc, f"{G}.{k}") != d:
                    self.expect(f"{G}.{k}", d)
            return
        gx, gy = bool(self.take(f"{G}.show_x")), bool(self.take(f"{G}.show_y"))
        self.put(f"gridx_{mk}", gx)
        self.put(f"gridy_{mk}", gy)
        if gx or gy or bool(_get(self.fc, f"{G}.show_y2")):
            self.color(f"gridc_{mk}", f"{G}.color", default="gray")
            self.put(f"gridw_{mk}", self.num(f"{G}.width", 0.1, 2.0, default=0.5))
            if not self.linestyle(f"gridls_{mk}", f"{G}.linestyle", GL_LINESTYLE_LABELS):
                self.consumed.discard(f"{G}.linestyle")
                self.put(f"gridls_{mk}", ":")
                self.expect(f"{G}.linestyle", ":")
            self.flag(f"{G}.minor", f"gridminor_{mk}", available=True)
        else:
            for k, d in (("color", "gray"), ("width", 0.5), ("linestyle", ":")):
                if self.take(f"{G}.{k}") != d:
                    self.consumed.discard(f"{G}.{k}")
                    self.expect(f"{G}.{k}", d)
            self.flag(f"{G}.minor", f"gridminor_{mk}", available=False)   # 目盛線 off では checkbox が出ない

    def _time_ticks(self, A: str, mk: str, ax: str, *, available: bool) -> None:
        """日時軸の目盛間隔 (_time_tick_ui: 主目盛の単位 × 数、補助目盛 = なし / 自動 / 単位 × 数)。時間軸でない軸
        (available=False) には無い。render.time_tick_locator_spec が自動に落とす値 (未知の単位・1 未満の数) は
        画面では「自動」/「なし」になるので写せない項目として既定に戻す。

        補助目盛の「自動」= `show_{ax}_minor_ticks` (時間軸では checkbox が無く、この selectbox に統合)。
        `minor_unit` があればそれが勝ち (render も同じ優先順位)、`show_*_minor_ticks` は画面で False になるので
        既定に正規化する (描画は変わらないので写せない項目には数えない)。"""
        T = f"{A}.{ax}_time_ticks"
        default = {"unit": None, "step": 1, "minor_unit": None, "minor_step": 1}
        if not available:
            for k, d in default.items():
                if _get(self.fc, f"{T}.{k}") not in (d, None):
                    self.expect(f"{T}.{k}", d)
            return
        show_path = f"{A}.show_{ax}_minor_ticks"
        show = bool(self.take(show_path))
        for unit_key, step_key, widget_unit, widget_step, none_choice in (
                ("unit", "step", f"{ax}ttick_unit_{mk}", f"{ax}ttick_step_{mk}", "auto"),
                ("minor_unit", "minor_step", f"{ax}tminor_unit_{mk}", f"{ax}tminor_step_{mk}",
                 "auto" if show else "none")):
            unit, step = self.take(f"{T}.{unit_key}"), self.take(f"{T}.{step_key}")
            if mc_render.time_tick_locator_spec(unit, 1 if step is None else step) is None:
                self.put(widget_unit, none_choice)
                if unit is not None:
                    self.consumed.discard(f"{T}.{unit_key}")
                    self.expect(f"{T}.{unit_key}", None)
                if step not in (None, 1):
                    self.consumed.discard(f"{T}.{step_key}")
                self.expect(f"{T}.{step_key}", 1)
                continue
            self.put(widget_unit, str(unit))
            n = self.num(f"{T}.{step_key}", 1, 1000, as_int=True, default=1)
            self.put(widget_step, n)
            self.expect(f"{T}.{step_key}", n)
            if unit_key == "minor_unit" and show:
                self.expect(show_path, False)

    def _tick_mode(self, A: str, mk: str, ax: str, *, available: bool) -> None:
        """目盛位置 (自動 / 等間隔 / 位置を直接指定 + カスタムラベル)。時間軸 (available=False) には無い。"""
        pi, pp, pl = f"{A}.{ax}_tick_interval", f"{A}.{ax}_tick_positions", f"{A}.{ax}_tick_labels"
        interval, positions, labels = self.take(pi), self.take(pp), self.take(pl)

        def drop(path, v):
            if v is not None:
                self.consumed.discard(path)
                self.expect(path, None)

        if not available:
            drop(pi, interval)
            drop(pp, positions)
            drop(pl, labels)
            return
        if positions:
            pos = [float(p) for p in positions]
            self.put(f"{ax}tmode_{mk}", "positions")
            self.put(f"{ax}tick_pos_{mk}", ", ".join(_num_text(p) for p in pos))
            self.expect(pp, pos)
            if interval is not None:
                self.note("tick_positions_over_interval", pi)
                self.expect(pi, None)
            labs = [str(s).strip() for s in labels] if isinstance(labels, list) else None
            if labs and len(labs) == len(pos) and not any("," in s for s in labs):
                self.put(f"{ax}tlab_use_{mk}", True)
                self.put(f"{ax}tlab_{mk}", ", ".join(labs))
                self.expect(pl, labs)
            else:
                self.put(f"{ax}tlab_use_{mk}", False)
                drop(pl, labels)
        elif interval is not None:
            self.put(f"{ax}tmode_{mk}", "interval")
            self.put(f"{ax}tick_int_{mk}", self.num(pi, 0.0, float("inf")))
            drop(pp, positions)
            drop(pl, labels)
        else:
            self.put(f"{ax}tmode_{mk}", "auto")
            drop(pp, positions)
            drop(pl, labels)

    def _terrain(self, P: str, mk: str, ds0, y_dim) -> None:
        """地形マスク (鉛直断面のみ)。鉛直座標の単位から気圧・高度を判定できないデータでは写せない。"""
        T = f"{P}.terrain"
        default = C.default_section_panel()["terrain"]
        show = bool(self.take(f"{T}.show"))
        kind = mc_render.vertical_axis_kind(ds0[y_dim].attrs.get("units"))
        if not show or kind is None:
            if show:
                self.consumed.discard(f"{T}.show")
            for k in ("method", "dataset_id", "variable", "height_dataset_id", "height_variable", "color"):
                self.take(f"{T}.{k}")                      # 表示しないときは効かない → 既定に戻す
            if kind is not None:
                self.put(f"vsec_ter_show_{mk}", False)
            _set(self.fc, T, default)
            return
        self.put(f"vsec_ter_show_{mk}", True)
        methods = ["surface_pressure", "height_field"] if kind == "pressure" else ["surface_height"]
        method = self.take(f"{T}.method")
        if method not in methods:
            raise HydrateError(t("{path}: 地面の求め方 {method} はこの鉛直座標では選べません (選べるのは {methods})",
                                 path=T, method=method, methods=", ".join(methods)))
        self.put(f"vsec_ter_method_{mk}", method)
        y_units = str(ds0[y_dim].attrs.get("units", ""))
        if method == "surface_pressure":
            surf = _terrain_candidates(self.datasets, y_dim, False, y_units, "pressure")
        else:
            surf = _terrain_candidates(self.datasets, y_dim, False, "m", "height")
        dsid, var = self.take(f"{T}.dataset_id"), self.take(f"{T}.variable")
        choice = f"{dsid}: {var}"
        if choice not in surf:
            raise HydrateError(t("{path}: 変数 {var} は地形マスクに使える変数 (水平 2 次元) にありません",
                                 path=T, var=choice))
        self.put(f"vsec_ter_var_{method}_{mk}", choice)
        exp = {**default, "show": True, "method": method, "dataset_id": dsid, "variable": var}
        hd, hv = self.take(f"{T}.height_dataset_id"), self.take(f"{T}.height_variable")
        if method == "height_field":
            hchoice = f"{hd}: {hv}"
            if hchoice not in _terrain_candidates(self.datasets, y_dim, True, "m", "height"):
                raise HydrateError(t("{path}: 変数 {var} は地形マスクの高度の変数 (鉛直を持つ) にありません",
                                     path=T, var=hchoice))
            self.put(f"vsec_ter_hvar_{mk}", hchoice)
            exp.update({"height_dataset_id": hd, "height_variable": hv})
        self.color(f"vsec_ter_color_{mk}", f"{T}.color", default="#7f7f7f")
        exp["color"] = _get(self.fc, f"{T}.color")
        _set(self.fc, T, exp)

    def _frame_background(self, P: str, mk: str, ds0, x_time, y_time, *, full_frame: bool = False) -> None:
        """「図枠・背景」(断面では枠線は太さのみ、1 次元プロット (full_frame) では 4 辺の表示と色も)。
        時間軸側の塗り範囲・直線は時刻の選択肢に写す。"""
        F = f"{P}.frame"
        w = self.take(f"{F}.width")
        self.put(f"frame_wuse_{mk}", w is not None)
        if w is not None:
            self.put(f"frame_w_{mk}", self.num(f"{F}.width", 0.1, 5.0))
        if full_frame:
            for side in ("top", "bottom", "left", "right"):
                self.put(f"frame_{side}_{mk}", bool(self.take(f"{F}.show_{side}")))
            self.opt_color(f"frame_cuse_{mk}", f"frame_c_{mk}", f"{F}.color")
        else:
            for k, d in (("show_top", True), ("show_bottom", True), ("show_left", True), ("show_right", True),
                         ("color", None)):
                if _get(self.fc, f"{F}.{k}") != d:          # 断面では指定できない → 写せない項目
                    self.expect(f"{F}.{k}", d)
        B = f"{P}.background"
        self.opt_color(f"bg_cuse_{mk}", f"bg_c_{mk}", f"{B}.color")
        # 塗り範囲
        spans = self.take(f"{B}.spans") or []
        self.put(f"bgspans_{mk}", [{"id": k} for k in range(len(spans))])
        self.put(f"bgspans_{mk}_next", len(spans))
        exp_spans = []
        for k, sp in enumerate(spans):
            Sp = f"{B}.spans[{k}]"
            ori = "y" if sp.get("orientation") == "y" else "x"
            self.put(f"bgspan_ori_{mk}_{k}", ori)
            e = {**C.default_background_span(), "orientation": ori}
            axis_time = x_time if ori == "x" else y_time
            if axis_time is not None:
                dim, labels, vals = axis_time
                i0, i1 = self._time_bounds(ds0, dim, sp.get("lo"), sp.get("hi"), f"{Sp}.lo")
                key = f"bgspan_trange_{mk}_{k}_{dim}" if ori == "x" else f"bgspan_trangey_{mk}_{k}_{dim}"
                self.put(key, (labels[i0], labels[i1]))
                e["lo"], e["hi"] = vals[i0], vals[i1]
            else:
                try:
                    e["lo"], e["hi"] = float(sp.get("lo", 0.0)), float(sp.get("hi", 1.0))
                except (TypeError, ValueError):
                    raise HydrateError(t("{path}: 範囲 {value} を数値として読めません", path=Sp,
                                         value=[sp.get("lo"), sp.get("hi")]))
                self.put(f"bgspan_lo_{mk}_{k}", e["lo"])
                self.put(f"bgspan_hi_{mk}_{k}", e["hi"])
            self.color(f"bgspan_c_{mk}_{k}", f"{Sp}.color", default="#ffd7d7")
            e["color"] = _get(self.fc, f"{Sp}.color")
            e["alpha"] = self.num(f"{Sp}.alpha", 0.0, 1.0, default=0.3)
            self.put(f"bgspan_a_{mk}_{k}", e["alpha"])
            exp_spans.append(e)
        self.expect(f"{B}.spans", exp_spans)
        # 直線
        lines = self.take(f"{B}.reflines") or []
        self.put(f"reflines_{mk}", [{"id": k} for k in range(len(lines))])
        self.put(f"reflines_{mk}_next", len(lines))
        exp_lines = []
        for k, rl in enumerate(lines):
            Rl = f"{B}.reflines[{k}]"
            e = C.default_refline()
            ori = "x" if rl.get("orientation") == "x" else "y"
            self.put(f"refline_ori_{mk}_{k}", ori)
            e["orientation"] = ori
            axis_time = x_time if ori == "x" else y_time
            if axis_time is not None:
                dim, labels, vals = axis_time
                idx, val = time_index(ds0, dim, rl.get("value"))
                self.put(f"refline_t_{mk}_{k}_{dim}" if ori == "x" else f"refline_ty_{mk}_{k}_{dim}", labels[idx])
                e["value"] = val
            else:
                try:
                    e["value"] = float(rl.get("value", 0.0))
                except (TypeError, ValueError):
                    raise HydrateError(t("{path}: 範囲 {value} を数値として読めません", path=Rl, value=rl.get("value")))
                self.put(f"refline_v_{mk}_{k}", e["value"])
            self.color(f"refline_c_{mk}_{k}", f"{Rl}.color", default="#000000")
            e["color"] = _get(self.fc, f"{Rl}.color")
            e["linewidth"] = self.num(f"{Rl}.linewidth", 0.1, 4.0, default=1.0)
            self.put(f"refline_lw_{mk}_{k}", e["linewidth"])
            e["alpha"] = self.num(f"{Rl}.alpha", 0.0, 1.0, default=1.0)
            self.put(f"refline_a_{mk}_{k}", e["alpha"])
            if self.linestyle(f"refline_ls_{mk}_{k}", f"{Rl}.linestyle", LINESTYLE_LABELS):
                e["linestyle"] = self.state[f"refline_ls_{mk}_{k}"]
            else:
                self.put(f"refline_ls_{mk}_{k}", "dashed")
                e["linestyle"] = "dashed"
            label, text = rl.get("label"), rl.get("text")
            self.put(f"refline_label_{mk}_{k}", str(label) if label else "")
            e["label"] = str(label) if label else None
            self.put(f"refline_text_{mk}_{k}", str(text) if text else "")
            e["text"] = str(text) if text else None
            if e["text"]:
                self.fontsize(f"refline_tfs_{mk}_{k}", f"{Rl}.text_fontsize")
                e["text_fontsize"] = _get(self.fc, f"{Rl}.text_fontsize")
                self.opt_color(f"refline_tcuse_{mk}_{k}", f"refline_tc_{mk}_{k}", f"{Rl}.text_color")
                e["text_color"] = _get(self.fc, f"{Rl}.text_color")
            else:
                for key in ("text_fontsize", "text_color"):
                    if rl.get(key) is not None:              # 文字が無いと体裁は画面に出ない
                        self.extra_unmapped.append(f"{Rl}.{key}")
            exp_lines.append(e)
        self.expect(f"{B}.reflines", exp_lines)

    def _section_overlay(self, M: str, mk: str, items: list) -> list:
        """地図に重ねる断面の経路 (map.section_paths)。参照先は同じ図の鉛直断面パネル。
        色・太さ・線種・端点の文字の有無は全経路に共通 (先頭の項目の値を使う)、文字サイズは 10 固定。"""
        ds0 = self.datasets[self.entries[0]["id"]]
        roles = mc_dataset.detect_coord_roles(ds0)
        pid_of = {p: j for j, p in enumerate(self.panel_ids)}
        chosen, kept = [], []
        for k, it in enumerate(items):
            ref = str(it.get("panel_id"))
            j = pid_of.get(ref)
            if j is None and ref.isdigit() and int(ref) < len(self.panel_ids):
                j = int(ref)
            ok = (j is not None and str(j) != mk[len("map"):] and str(j) not in chosen
                  and self.fc["panels"][j].get("plot_type") == "section_2d"
                  and self._section_mode(f"panels[{j}]", ds0, roles) == "vsec")
            if ok:
                chosen.append(str(j))
                kept.append((k, it))
            else:
                self.extra_unmapped.append(f"{M}.section_paths[{k}]")
        if not chosen:
            return []
        self.put(f"secov_sel_{mk}", chosen)
        k0, first = kept[0]
        I0 = f"{M}.section_paths[{k0}]"
        self.color(f"secov_color_{mk}", f"{I0}.color", default="#d62728")
        color = _get(self.fc, f"{I0}.color")
        width = self.num(f"{I0}.width", 0.2, 10.0, default=1.5)
        self.put(f"secov_width_{mk}", width)
        if self.linestyle(f"secov_ls_{mk}", f"{I0}.linestyle", GL_LINESTYLE_LABELS):
            ls = self.state[f"secov_ls_{mk}"]
        else:
            self.put(f"secov_ls_{mk}", "-")
            ls = "-"
        end_labels = first.get("end_labels") is not False
        self.put(f"secov_labels_{mk}", end_labels)
        letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        exp = []
        for n, ((k, it), p) in enumerate(zip(kept, chosen)):
            labels = [letters[(2 * n) % 26], letters[(2 * n + 1) % 26]]
            if end_labels:
                given = list(it.get("labels") or [])
                labels = [str(given[0]) if len(given) > 0 else labels[0],
                          str(given[1]) if len(given) > 1 else labels[1]]
                self.put(f"secov_lab0_{mk}_{p}", labels[0])
                self.put(f"secov_lab1_{mk}_{p}", labels[1])
            exp.append({"panel_id": p, "color": color, "width": width, "linestyle": ls,
                        "end_labels": end_labels, "labels": labels, "label_fontsize": 10.0})
            if n > 0:
                for key, v in (("color", color), ("width", width), ("linestyle", ls), ("end_labels", end_labels)):
                    if it.get(key) is not None and it.get(key) != v and _LS_SYMBOLS.get(it.get(key)) != v:
                        self.note("value_default", f"{M}.section_paths[{k}].{key}", value=v)
            if it.get("label_fontsize") not in (None, 10, 10.0):
                self.note("value_default", f"{M}.section_paths[{k}].label_fontsize", value=10)
        return exp

    def _panel_label(self, P: str, mk: str) -> None:
        L = f"{P}.label"
        show = bool(self.take(f"{L}.show"))
        self.put(f"plabel_show_{mk}", show)
        self.put(f"plabel_text_{mk}", str(self.take(f"{L}.text") or ""))
        self.put(f"plabel_x_{mk}", self.num(f"{L}.x", -0.5, 1.5, default=0.0))
        self.put(f"plabel_y_{mk}", self.num(f"{L}.y", -0.5, 1.5, default=1.02))
        self.put(f"plabel_fs_{mk}", self.num(f"{L}.fontsize", 4, 40, as_int=True, default=12))
        weight = self.take(f"{L}.weight")
        self.put(f"plabel_bold_{mk}", weight == "bold")
        self.expect(f"{L}.weight", "bold" if weight == "bold" else "normal")
        self.color(f"plabel_col_{mk}", f"{L}.color")
        if not show:
            _set(self.fc, L, {**C.default_panel_label(), "show": False})

    def _texts(self, P: str, mk: str) -> None:
        items = self.take(f"{P}.texts") or []
        self.put(f"texts_{mk}", [{"id": k} for k in range(len(items))])
        self.put(f"texts_{mk}_next", len(items))
        for k, it in enumerate(items):
            T = f"{P}.texts[{k}]"
            self.put(f"txt_{mk}_{k}", str(it.get("text") or ""))
            coord = "data" if it.get("coord") == "data" else "axes"
            self.put(f"txtcoord_{mk}_{k}", coord)
            self.expect(f"{T}.coord", coord)
            if coord == "data":
                self.put(f"txtxd_{mk}_{k}", float(it.get("x", 180.0)))
                self.put(f"txtyd_{mk}_{k}", float(it.get("y", 0.0)))
            else:
                self.put(f"txtx_{mk}_{k}", self.num(f"{T}.x", -0.5, 1.5, default=0.05))
                self.put(f"txty_{mk}_{k}", self.num(f"{T}.y", -0.5, 1.5, default=0.95))
            self.put(f"txtfs_{mk}_{k}", self.num(f"{T}.fontsize", 1, 40, as_int=True, default=12))
            self.color(f"txtc_{mk}_{k}", f"{T}.color")
            self.put(f"txtha_{mk}_{k}", it.get("ha") if it.get("ha") in ("left", "center", "right") else "left")
            self.put(f"txtva_{mk}_{k}", it.get("va") if it.get("va") in ("top", "center", "bottom") else "top")
            self.expect(f"{T}.ha", self.state[f"txtha_{mk}_{k}"])
            self.expect(f"{T}.va", self.state[f"txtva_{mk}_{k}"])
            self.put(f"txtr_{mk}_{k}", self.num(f"{T}.rotation", -180.0, 180.0, default=0.0))

    def _markers(self, P: str, mk: str) -> None:
        items = self.take(f"{P}.markers") or []
        self.put(f"markers_{mk}", [{"id": k} for k in range(len(items))])
        self.put(f"markers_{mk}_next", len(items))
        for k, it in enumerate(items):
            M = f"{P}.markers[{k}]"
            self.put(f"mk_{mk}_{k}", str(it.get("marker") or "o"))
            coord = "data" if it.get("coord") == "data" else "axes"
            self.put(f"mkcoord_{mk}_{k}", coord)
            self.expect(f"{M}.coord", coord)
            if coord == "data":
                self.put(f"mkxd_{mk}_{k}", float(it.get("x", 180.0)))
                self.put(f"mkyd_{mk}_{k}", float(it.get("y", 0.0)))
            else:
                self.put(f"mkx_{mk}_{k}", self.num(f"{M}.x", -0.5, 1.5, default=0.5))
                self.put(f"mky_{mk}_{k}", self.num(f"{M}.y", -0.5, 1.5, default=0.5))
            self.put(f"mks_{mk}_{k}", self.num(f"{M}.size", 1.0, 60.0, default=10.0))
            self.color(f"mkc_{mk}_{k}", f"{M}.color")
            ew = float(it.get("edge_width") or 0.0)
            self.put(f"mke_{mk}_{k}", ew > 0)
            if ew > 0:
                self.put(f"mkelw_{mk}_{k}", self.num(f"{M}.edge_width", 0.1, 3.0))
                self.color(f"mkec_{mk}_{k}", f"{M}.edge_color")
            else:
                self.consumed.update({f"{M}.edge_width", f"{M}.edge_color"})
                self.expect(f"{M}.edge_width", 0.0)
                self.expect(f"{M}.edge_color", "#000000")

    def _time_label(self, P: str, mk: str, tdim: str | None, panel_time: Any) -> None:
        TL = f"{P}.time_label"
        show = bool(self.take(f"{TL}.show"))
        if not tdim or panel_time is None:
            self.consumed.update({f"{TL}.{k}" for k in ("text", "loc", "format", "fontsize")})
            if show:
                self.consumed.discard(f"{TL}.show")      # 時刻が無いので写せない
            _set(self.fc, TL, C.default_time_label())
            return
        self.put(f"show_time_label_{mk}", show)
        loc = self.take(f"{TL}.loc")
        self.put(f"tl_loc_{mk}", loc if loc in ("left", "center", "right") else "left")
        self.fontsize(f"tl_fs_{mk}", f"{TL}.fontsize")
        self.strftime(f"tl_fmt_{mk}", f"{TL}.format")
        text = self.take(f"{TL}.text")
        if show:
            if text is not None and str(text) != str(panel_time):
                self.note("time_label_text", TL)
            self.expect(f"{TL}.text", str(panel_time))
            self.expect(f"{TL}.loc", self.state[f"tl_loc_{mk}"])
        else:
            _set(self.fc, TL, C.default_time_label())

    def _projection(self, P: str, mk: str, ds0, roles: dict) -> dict:
        proj = self.take(f"{P}.projection") or {}
        name = proj.get("name") or "PlateCarree"
        if name not in mc_render.PROJECTIONS:
            raise HydrateError(t("投影法 {name} は選べません", name=name))
        self.put(f"proj_name_{mk}", name)
        is_polar = name in _POLAR
        region = self.take(f"{P}.region")
        if is_polar and not region:
            bounds = mc_dataset.lonlat_bounds(ds0, roles)
            if bounds is not None and not bounds["global"]:
                region = {k: float(bounds[k]) for k in ("lon_min", "lon_max", "lat_min", "lat_max")}
            else:
                region = ({"lon_min": 0.0, "lon_max": 360.0, "lat_min": 0.0, "lat_max": 90.0}
                          if name == "NorthPolarStereo"
                          else {"lon_min": 0.0, "lon_max": 360.0, "lat_min": -90.0, "lat_max": 0.0})
            self.note("region_forced", f"{P}.region")
        self.put(f"reg_check_{mk}_{name}", bool(region))
        if region:
            region = {k: float(region[k]) for k in ("lon_min", "lon_max", "lat_min", "lat_max")}
            for k, v in region.items():
                self.put(f"reg_{k.replace('_', '')}_{mk}_{name}", v)
        self.expect(f"{P}.region", region)
        clon = float(proj.get("central_longitude", 180.0) or 0.0)
        if name == "PlateCarree" and region and region["lon_min"] <= region["lon_max"]:
            center = round((region["lon_min"] + region["lon_max"]) / 2, 1)
            if abs(center - clon) > 1e-9:
                self.note("clon_region_center", f"{P}.projection.central_longitude", value=f"{center:g}")
            clon = center
        else:
            if name in _CLON_FOLLOW_PROJECTIONS:
                self.put(f"clon_follow_{mk}_{name}", False)
            self.put(f"central_lon_{mk}_{name}", min(max(clon, -180.0), 360.0))
            clon = self.state[f"central_lon_{mk}_{name}"]
        expected = {"name": name, "central_longitude": clon, "central_latitude": 0.0}
        clat = float(proj.get("central_latitude", 0.0) or 0.0)
        if name == "Orthographic":
            self.put(f"central_lat_{mk}_{name}", min(max(clat, -90.0), 90.0))
            expected["central_latitude"] = self.state[f"central_lat_{mk}_{name}"]
        elif name == "LambertConformal":
            self.put(f"central_lat_{mk}_{name}", min(max(clat, -90.0), 90.0))
            expected["central_latitude"] = self.state[f"central_lat_{mk}_{name}"]
            sp = proj.get("standard_parallels") or [33.0, 45.0]
            self.put(f"sp1_lc_{mk}", float(sp[0]))
            self.put(f"sp2_lc_{mk}", float(sp[1]))
            expected["standard_parallels"] = [float(sp[0]), float(sp[1])]
        elif clat:
            self.consumed.discard(f"{P}.projection")      # 中心緯度はこの投影では使えない → 写せない項目
            self.changed[f"{P}.projection.central_latitude"] = clat
        if is_polar:
            circ = proj.get("circular_boundary", True)
            self.put(f"circular_boundary_{mk}", bool(circ))
            expected["circular_boundary"] = bool(circ)
        for k in ("name", "central_longitude", "central_latitude", "standard_parallels", "circular_boundary"):
            self.consumed.add(f"{P}.projection.{k}")
        self.expect(f"{P}.projection", expected)
        return expected

    def _map(self, P: str, mk: str, proj: dict) -> None:
        M = f"{P}.map"
        is_polar = proj["name"] in _POLAR
        coast_show = bool(self.take(f"{M}.coastlines.show"))
        self.put(f"coast_show_{mk}", coast_show)
        self.put(f"coast_width_{mk}", self.num(f"{M}.coastlines.width", 0.2, 3.0, default=0.8))
        self.color(f"coast_color_{mk}", f"{M}.coastlines.color")
        self.put(f"borders_show_{mk}", bool(self.take(f"{M}.borders")))
        if not coast_show:
            self.expect(f"{M}.coastlines.width", 0.8)
            self.expect(f"{M}.coastlines.color", "black")
            self.expect(f"{M}.borders", False)
        land = bool(self.take(f"{M}.land.show"))
        self.put(f"land_show_{mk}", land)
        self.color(f"land_color_{mk}", f"{M}.land.color")
        self.put(f"land_fg_{mk}", bool(self.take(f"{M}.land.above_data")))
        if not land:
            self.expect(f"{M}.land.color", "#d9d2c2")
            self.expect(f"{M}.land.above_data", False)
        ocean = bool(self.take(f"{M}.ocean.show"))
        self.put(f"ocean_show_{mk}", ocean)
        self.color(f"ocean_color_{mk}", f"{M}.ocean.color")
        if not ocean:
            self.expect(f"{M}.ocean.color", "#cfe2f3")
        res = self.take(f"{M}.resolution")
        self.put(f"ne_res_{mk}", res if res in NE_RESOLUTION_LABELS else "auto")
        self.expect(f"{M}.resolution", self.state[f"ne_res_{mk}"])
        fw = self.num(f"{M}.frame_width", 0.2, 5.0)
        self.put(f"frame_w_use_{mk}", fw is not None)
        if fw is not None:
            self.put(f"frame_w_{mk}", fw)
        self._gridlines(f"{M}.gridlines", mk, is_polar, proj)
        self._ticks(f"{M}.ticks", mk)
        self._boxes(f"{M}.boxes", mk)
        items = self.take(f"{M}.section_paths") or []
        self.expect(f"{M}.section_paths", self._section_overlay(M, mk, items) if items else [])

    def _gridlines(self, G: str, mk: str, is_polar: bool, proj: dict) -> None:
        gl = _get(self.fc, G)
        default = C.default_map_settings()["gridlines"]
        show = bool(self.take(f"{G}.show"))
        self.put(f"gl_show_{mk}", show)
        lines = bool(self.take(f"{G}.lines"))
        self.put(f"gl_lines_{mk}", lines)
        self.put(f"gl_width_{mk}", self.num(f"{G}.width", 0.1, 2.0, default=0.5))
        self.color(f"gl_color_{mk}", f"{G}.color")
        if not self.linestyle(f"gl_linestyle_{mk}", f"{G}.linestyle", GL_LINESTYLE_LABELS):
            self.consumed.discard(f"{G}.linestyle")
            self.expect(f"{G}.linestyle", ":")
        for name, key, hi in (("lon_interval", "gl_lon_interval", 180.0), ("lat_interval", "gl_lat_interval", 90.0),
                              ("label_lon_interval", "gl_lab_lon_interval", 180.0),
                              ("label_lat_interval", "gl_lab_lat_interval", 90.0)):
            v = self.num(f"{G}.{name}", 0.0, hi)
            self.put(f"{key}_{mk}", float(v) if v else 0.0)
            self.expect(f"{G}.{name}", float(v) if v else None)
        for name, key, lo, hi in (("label_lon_start", "gl_lab_lon_start", -180.0, 360.0),
                                  ("label_lat_start", "gl_lab_lat_start", -90.0, 90.0)):
            v = self.num(f"{G}.{name}", lo, hi)
            self.put(f"{key}_{mk}", float(v) if v else 0.0)
            self.expect(f"{G}.{name}", float(v) if v else None)
        labels = bool(self.take(f"{G}.labels"))
        self.put(f"gl_labels_{mk}", labels)
        sides = dict(default["label_sides"], **(self.take(f"{G}.label_sides") or {}))
        exp_sides: dict = {}
        if is_polar:
            self.put(f"gl_side_top_{mk}", bool(sides.get("top")))
            self.put(f"gl_side_bottom_{mk}", bool(sides.get("bottom")))
            exp_sides = {"left": True, "right": True, "top": bool(sides.get("top")),
                         "bottom": bool(sides.get("bottom"))}
            placement = self.take(f"{G}.lat_label_placement") or "inline"
            placement = placement if placement in ("inline", "edge", "none") else "inline"
            self.put(f"gl_lat_lab_{mk}", placement)
            exp_sides["inline"] = placement != "none"
            if proj.get("circular_boundary", True):
                self.put(f"gl_side_geo_{mk}", bool(sides.get("geo", True)))
                exp_sides["geo"] = bool(sides.get("geo", True))
                self.put(f"gl_side_pole_{mk}", bool(self.take(f"{G}.pole_label")))
            else:
                self.take(f"{G}.pole_label")
                self.expect(f"{G}.pole_label", default["pole_label"])     # 円形の枠でなければ画面に出ない
            edge = self.take(f"{G}.lat_label_edge_side") or "both"
            self.put(f"gl_lat_edge_side_{mk}", edge if edge in ("both", "left", "right") else "both")
        else:
            for side in ("left", "right", "top", "bottom"):
                self.put(f"gl_side_{side}_{mk}", bool(sides.get(side)))
                exp_sides[side] = bool(sides.get(side))
            for k in ("lat_label_placement", "pole_label", "lat_label_edge_side"):
                self.take(f"{G}.{k}")
        self.put(f"gl_lab_rot_{mk}", self.num(f"{G}.label_rotation", -90.0, 90.0, default=0.0))
        lat_rot = self.num(f"{G}.lat_label_rotation", -90.0, 90.0)
        self.put(f"gl_lat_rot_on_{mk}", lat_rot is not None)
        if lat_rot is not None:
            self.put(f"gl_lat_rot_{mk}", lat_rot)
        self.fontsize(f"gl_fs_{mk}", f"{G}.label_fontsize")
        self.put(f"gl_pad_{mk}", self.num(f"{G}.label_padding", -20, 50, as_int=True, default=5))
        # 期待値: 画面が描かない部分は既定値のまま
        if not show:
            _set(self.fc, G, {**default, "show": False})
            return
        if not lines:
            for k in ("width", "color", "linestyle", "lon_interval", "lat_interval"):
                self.expect(f"{G}.{k}", default[k])
        if not labels:
            for k in ("label_sides", "pole_label", "lat_label_placement", "lat_label_edge_side",
                      "label_padding", "label_fontsize", "label_rotation", "lat_label_rotation",
                      "label_lon_interval", "label_lat_interval", "label_lon_start", "label_lat_start"):
                self.expect(f"{G}.{k}", default[k])
        else:
            self.expect(f"{G}.label_sides", exp_sides)
            self.expect(f"{G}.label_rotation", self.state[f"gl_lab_rot_{mk}"] or None)   # 0 = 回転なし = None
            if is_polar:
                self.expect(f"{G}.lat_label_placement", self.state[f"gl_lat_lab_{mk}"])
                if self.state[f"gl_lat_lab_{mk}"] == "edge":
                    self.expect(f"{G}.lat_label_edge_side", self.state[f"gl_lat_edge_side_{mk}"])
                else:
                    self.expect(f"{G}.lat_label_edge_side", gl.get("lat_label_edge_side"))
                if proj.get("circular_boundary", True):
                    self.expect(f"{G}.pole_label", self.state[f"gl_side_pole_{mk}"])

    def _ticks(self, T: str, mk: str) -> None:
        default = C.default_map_settings()["ticks"]
        show = bool(self.take(f"{T}.show"))
        self.put(f"ticks_show_{mk}", show)
        self.put(f"tick_lon_{mk}", self.num(f"{T}.lon_interval", 1.0, 90.0, default=30.0))
        self.put(f"tick_lat_{mk}", self.num(f"{T}.lat_interval", 1.0, 45.0, default=15.0))
        self.put(f"tick_len_{mk}", self.num(f"{T}.length", 1.0, 12.0, default=4.0))
        self.put(f"tick_w_{mk}", self.num(f"{T}.width", 0.2, 3.0, default=0.8))
        d = self.take(f"{T}.direction")
        self.put(f"tick_dir_{mk}", d if d in ("out", "in", "inout") else "out")
        sides = dict(default["sides"], **(self.take(f"{T}.sides") or {}))
        for side in ("left", "right", "top", "bottom"):
            self.put(f"tick_side_{side}_{mk}", bool(sides.get(side)))
        minor = bool(self.take(f"{T}.minor.show"))
        self.put(f"tick_minor_{mk}", minor)
        self.put(f"tick_minor_lon_{mk}", self.num(f"{T}.minor.lon_interval", 0.5, 90.0, default=10.0))
        self.put(f"tick_minor_lat_{mk}", self.num(f"{T}.minor.lat_interval", 0.5, 45.0, default=5.0))
        self.put(f"tick_minor_len_{mk}", self.num(f"{T}.minor.length", 0.5, 8.0, default=2.5))
        self.put(f"tick_minor_w_{mk}", self.num(f"{T}.minor.width", 0.2, 3.0, default=0.8))
        if not show:
            _set(self.fc, T, {**default, "show": False})
        else:
            self.expect(f"{T}.direction", self.state[f"tick_dir_{mk}"])
            self.expect(f"{T}.sides", {s: bool(sides.get(s)) for s in ("left", "right", "top", "bottom")})
            if not minor:
                self.expect(f"{T}.minor", {**default["minor"], "show": False})

    def _boxes(self, B: str, mk: str) -> None:
        items = self.take(B) or []
        self.put(f"boxes_{mk}", [{"id": k} for k in range(len(items))])
        self.put(f"boxes_{mk}_next", len(items))
        for k, it in enumerate(items):
            X = f"{B}[{k}]"
            self.put(f"box_lonmin_{mk}_{k}", self.num(f"{X}.lon_min", -360.0, 360.0, default=160.0))
            self.put(f"box_lonmax_{mk}_{k}", self.num(f"{X}.lon_max", -360.0, 360.0, default=200.0))
            self.put(f"box_latmin_{mk}_{k}", self.num(f"{X}.lat_min", -90.0, 90.0, default=-10.0))
            self.put(f"box_latmax_{mk}_{k}", self.num(f"{X}.lat_max", -90.0, 90.0, default=10.0))
            self.color(f"box_color_{mk}_{k}", f"{X}.color")
            self.put(f"box_lw_{mk}_{k}", self.num(f"{X}.linewidth", 0.2, 4.0, default=1.5))
            if not self.linestyle(f"box_ls_{mk}_{k}", f"{X}.linestyle", LINESTYLE_LABELS):
                self.put(f"box_ls_{mk}_{k}", "solid")
                self.expect(f"{X}.linestyle", "solid")

    # --- レイヤー ---
    def _layers(self, P: str, mk: str, roles: dict, base_keep: tuple, panel_stub: dict, layer_sel: dict,
                panel_time: Any, *, variables_of, averaging: bool = False) -> None:
        """レイヤー群。base_keep は描画軸 (水平面図は (lat, lon)、断面は (x_dim, y_dim) か経路の 3 つ)、
        panel_stub は _layer_keep_dims に渡す panel の一部、variables_of(ds) はそのモードで描ける変数、
        averaging は固定する次元に範囲平均 (allow_averaging) が出るか。"""
        layers = _get(self.fc, f"{P}.layers") or []
        self.put(f"layers_{mk}", [{"id": j, "kind": lay["kind"]} for j, lay in enumerate(layers)])
        self.put(f"layers_{mk}_next", len(layers))
        self._variables_of = variables_of                  # bar のエラーバー・fill_between の 2 つ目の変数の候補
        for j, lay in enumerate(layers):
            L = f"{P}.layers[{j}]"
            lid = f"{mk}_{j}"
            kind = self.take(f"{L}.kind")
            self.put(f"kind_{lid}", kind)
            prefix = _KIND_PREFIX[kind]
            dsid = self.take(f"{L}.dataset_id") or self.entries[0]["id"]
            if dsid not in self.datasets:
                raise HydrateError(t("dataset_id {dsid} は datasets にありません", dsid=dsid))
            if len(self.datasets) > 1:
                self.put(f"{prefix}_{lid}_ds", dsid)
            self.expect(f"{L}.dataset_id", dsid)
            ds = self.datasets[dsid]
            if kind in ("vector", "stream"):
                self._vector_like(L, kind, prefix, lid, ds, dsid, roles, base_keep, panel_stub, layer_sel,
                                  panel_time, averaging, variables_of)
                continue
            if kind == "track":
                self._track(L, lid, ds, dsid)
                continue
            if kind == "map_scatter":
                self._map_scatter(L, lid, ds, dsid, layer_sel, panel_time)
                continue
            if kind in ("scatter", "bubble", "hist2d", "hexbin"):   # 変数はパネル側 (x / y / z)
                getattr(self, f"_{kind}")(L, lid, ds, dsid, panel_stub)
                continue
            if kind == "stackplot":
                vars_ = [str(v) for v in (self.take(f"{L}.variables") or [])]
                if not vars_:
                    raise HydrateError(t("{path}: variables に変数を 1 つ以上書いてください", path=L))
                for v in vars_:
                    if v not in variables_of(ds):
                        raise HydrateError(self._no_variable_message(v, dsid, panel_stub))
                self.put(f"sp_vars_{lid}", vars_)
                self.expect(f"{L}.variables", vars_)
                # 固定する次元は 1 つ目の変数の次元で決まる (全変数で共有)
                self._layer_selection(L, "sp", lid, ds, vars_[0], roles, base_keep, layer_sel, panel_time, averaging)
                self._stackplot(L, lid, ds, vars_)
                continue
            var = self.take(f"{L}.variable")
            if var not in variables_of(ds):
                raise HydrateError(self._no_variable_message(var, dsid, panel_stub))
            self.put(f"{prefix}_var_{lid}", var)
            if kind in ("hist", "ecdf", "box", "violin"):
                self._dist_sampling(L, f"{prefix}_{lid}", ds, var)
                getattr(self, f"_{kind}")(L, lid, ds, var, ())
                continue
            keep = _layer_keep_dims(ds, base_keep, panel_stub)
            if kind == "line_bundle":
                keep = self._bundle_dim(L, lid, ds, var, roles, keep)
            self._layer_selection(L, prefix, lid, ds, var, roles, keep, layer_sel, panel_time, averaging)
            getattr(self, f"_{kind}")(L, lid, ds, var, keep)

    def _vector_like(self, L: str, kind: str, prefix: str, lid: str, ds, dsid: str, roles: dict, base_keep: tuple,
                     panel_stub: dict, layer_sel: dict, panel_time: Any, averaging: bool, variables_of) -> None:
        """vector / stream の成分 (_vector_components_ui: x 成分の変数、y 成分のファイル (複数ファイルのとき、
        "" = x 成分と同じ) と変数) と固定する次元 (x 成分の次元で決まる)。"""
        u, v = self.take(f"{L}.u_variable"), self.take(f"{L}.v_variable")
        v_dsid = self.take(f"{L}.v_dataset_id") or dsid
        if v_dsid not in self.datasets:
            raise HydrateError(t("dataset_id {dsid} は datasets にありません", dsid=v_dsid))
        u_vars, v_vars = variables_of(ds), variables_of(self.datasets[v_dsid])
        if u not in u_vars:
            raise HydrateError(self._no_variable_message(u, dsid, panel_stub))
        if v not in v_vars:
            raise HydrateError(self._no_variable_message(v, v_dsid, panel_stub))
        if v_dsid == dsid and len(u_vars) < 2:
            raise HydrateError(t("{dsid} にはベクトル描画可能な変数が 2 つ未満です", dsid=dsid))
        self.put(f"{prefix}_u_{lid}", u)
        self.put(f"{prefix}_v_{lid}", v)
        if len(self.datasets) > 1:
            self.put(f"{prefix}_{lid}_vds", "" if v_dsid == dsid else v_dsid)
        self.expect(f"{L}.v_dataset_id", None if v_dsid == dsid else v_dsid)
        keep = _layer_keep_dims(ds, base_keep, panel_stub)
        self._layer_selection(L, prefix, lid, ds, u, roles, keep, layer_sel, panel_time, averaging)
        getattr(self, f"_{kind}")(L, lid, ds, u, keep)

    @staticmethod
    def _no_variable_message(var: str, dsid: str, panel_stub: dict) -> str:
        if panel_stub.get("plot_type") == "dist_1d":
            return t("変数 {var} は {dsid} の 1 次元プロット (集計) で描ける変数 (緯度経度の次元を持たない変数) にありません",
                     var=var, dsid=dsid)
        if panel_stub.get("plot_type") == "line_1d":
            return t("変数 {var} は {dsid} の 1 次元プロット (プロット軸 {x_dim}) で描ける変数にありません",
                     var=var, dsid=dsid, x_dim=panel_stub.get("x_dim"))
        if "x_dim" in panel_stub:
            return t("変数 {var} は {dsid} の断面で描ける変数にありません", var=var, dsid=dsid)
        return t("変数 {var} は {dsid} の水平面図で描ける変数にありません", var=var, dsid=dsid)

    def _layer_selection(self, L: str, prefix: str, lid: str, ds, var: str, roles: dict, keep: tuple,
                         layer_sel: dict, panel_time: Any, averaging: bool, *,
                         sel_key: str = "selection", avg_key: str = "averages",
                         time_from: dict | None = None) -> None:
        """固定する次元 (selectbox) と範囲平均 (averaging のとき: 固定値 / 範囲のラジオ + 範囲)。

        sel_key / avg_key / time_from は fill_between の 2 つ目の変数 (`selection_upper` / `averages_upper`、
        widget 接頭辞 `fb_upper`) 用: 時刻の固定は 1 つ目と共有 (画面の checkbox は 1 つ) なので、1 つ目の
        予想 (時刻を固定していれば {時刻の次元: 値}、していなければ {}) を time_from にもらってそれに従う。"""
        tdim = roles.get("time")
        ds_roles = _dataset_roles(ds, roles)
        sel = dict(layer_sel)
        sel.update(self.take(f"{L}.{sel_key}") or {})
        avgs = dict(_get(self.fc, f"{L}.{avg_key}") or {})
        exp: dict = {}
        exp_avg: dict = {}
        time_fixed = bool(self.take(f"{L}.time_fixed"))
        for dim in ds[var].dims:
            if dim in keep or dim not in ds.coords or dim == tdim:
                continue
            choices = dim_choices(ds[dim].values)
            is_str = bool(choices) and isinstance(choices[0], str)
            can_avg = averaging and dim != ds_roles.get("vertical") and not is_str
            A = f"{L}.{avg_key}.{dim}"
            if can_avg and dim in avgs and dim in sel:
                avgs.pop(dim)                                  # render は固定値を先に当てる → 平均は効かない
                self.consumed.add(A)
                self.note("average_ignored_fixed", A)
            if can_avg and dim in avgs:
                spec = avgs.pop(dim) or {}
                self.consumed.add(A)
                self.put(f"{prefix}_{lid}_avgmode_{dim}", "range")
                rng = spec.get("range") or [choices[0], choices[-1]]
                if dim == ds_roles.get("lon"):                 # 経度は数値入力 (規約外・日付変更線またぎも可)
                    lo, hi = float(rng[0]), float(rng[1])
                    self.put(f"{prefix}_{lid}_avgrnglo_{dim}", lo)
                    self.put(f"{prefix}_{lid}_avgrnghi_{dim}", hi)
                else:
                    lo, hi = self._snap_range(choices, rng[0], rng[1], f"{A}.range")
                    self.put(f"{prefix}_{lid}_avgrng_{dim}", (lo, hi))
                op = spec.get("op") or "mean"
                if dim == ds_roles.get("lat"):
                    self.put(f"{prefix}_{lid}_wght_{dim}", op == "weighted_mean")
                    op = "weighted_mean" if op == "weighted_mean" else "mean"
                elif op != "mean":
                    self.note("value_default", f"{A}.op", value="mean")
                    op = "mean"
                exp_avg[dim] = {"op": op, "range": [lo, hi]}
                sel.pop(dim, None)                             # 平均する次元の固定値は効かない
                continue
            if can_avg:
                self.put(f"{prefix}_{lid}_avgmode_{dim}", "fixed")
            if dim in sel:
                choice = dim_choice(ds, dim, sel.pop(dim))
            else:
                choice = choices[_default_dim_index(ds, dim, ds_roles, choices)]
            self.put(f"{prefix}_{lid}_sel_{dim}", choice)
            exp[dim] = choice
        self.expect(f"{L}.{avg_key}", exp_avg)                 # 残り (描画軸・変数に無い次元) は写せない項目
        if time_from is not None:
            # 2 つ目の変数の時刻は 1 つ目に従う (画面の「時刻をこのレイヤーで固定する」は 1 つ)
            tval = sel.pop(tdim, None) if tdim else None
            if tdim and tdim in time_from:
                exp[tdim] = time_from[tdim]
                if tval is not None and str(tval) != str(exp[tdim]):
                    self.note("value_default", f"{L}.{sel_key}.{tdim}", value=str(exp[tdim]))
            elif tval is not None:
                self.note("value_default", f"{L}.{sel_key}.{tdim}",
                          value=str(panel_time) if panel_time is not None else "-")
            self.expect(f"{L}.{sel_key}", exp)
            for dim in sel:
                self.consumed.add(f"{L}.{sel_key}.{dim}")
            return
        # 時刻: パネルの時刻と違うときだけレイヤー側で固定
        if tdim and tdim in sel:
            tval = sel.pop(tdim)
            if tdim in ds[var].dims and tdim not in keep and tdim in ds.coords:
                idx, val = time_index(ds, tdim, tval)
                same = panel_time is not None and str(val) == str(panel_time) and not time_fixed
                if same:
                    self.put(f"{prefix}_{lid}_tfix_{tdim}", False)
                else:
                    if not time_fixed:
                        self.note("layer_time_fixed", f"{L}.selection.{tdim}")
                        time_fixed = True
                    self.put(f"{prefix}_{lid}_tfix_{tdim}", True)
                    self.put(f"{prefix}_{lid}_tsel_{tdim}", idx)
                    exp[tdim] = val
        elif tdim and tdim in ds[var].dims and tdim not in keep and tdim in ds.coords:
            self.put(f"{prefix}_{lid}_tfix_{tdim}", False)
            time_fixed = False
        self.expect(f"{L}.selection", exp)
        self.expect(f"{L}.time_fixed", time_fixed and tdim in exp)
        for dim in sel:                                     # 変数に無い次元の固定値は描画に効かない
            self.consumed.add(f"{L}.selection.{dim}")

    def _levels(self, L: str, p: str, var: str, default_nlev: int, min_count: int = 2) -> None:
        """fill_levels_ui (fill は p = lid、contour は p = cont_{lid}) に写す。
        min_count は直接指定の最少個数 (fill 2 / contour 1 = fill_levels_ui の min_levels)。"""
        S_ = f"{L}.style"
        levels = self.take(f"{S_}.levels")
        vmin, vmax = self.take(f"{S_}.vmin"), self.take(f"{S_}.vmax")
        as_list = None
        if isinstance(levels, list):
            as_list = sorted({float(v) for v in levels})
            if len(as_list) < min_count:
                self.note("levels_too_few", f"{S_}.levels")
                as_list = None
            elif as_list != [float(v) for v in levels]:
                self.note("levels_sorted", f"{S_}.levels")
        if as_list is not None:
            self.put(f"fill_lveq_{p}", False)
            self.put(f"fill_lvls_{p}", ", ".join(f"{v:g}" for v in as_list))
            self.put(f"nlev_{p}", default_nlev)
            self.expect(f"{S_}.levels", as_list)
            if vmin is not None or vmax is not None:
                self.note("levels_with_range", f"{S_}.levels")
            self.expect(f"{S_}.vmin", None)
            self.expect(f"{S_}.vmax", None)
            return
        self.put(f"fill_lveq_{p}", True)
        self.put(f"nlev_{p}", self.num(f"{S_}.levels", 3, 60, as_int=True, default=default_nlev)
                 if not isinstance(levels, list) else default_nlev)
        self.expect(f"{S_}.levels", self.state[f"nlev_{p}"])
        if vmin is not None and vmax is not None:
            self.put(f"auto_{p}", False)
            self.put(f"vmin_{p}_{var}", float(vmin))
            self.put(f"vmax_{p}_{var}", float(vmax))
        else:
            self.put(f"auto_{p}", True)
            if vmin is not None or vmax is not None:                  # 片方だけは画面で表せない
                self.consumed.discard(f"{S_}.vmin" if vmin is not None else f"{S_}.vmax")
                self.expect(f"{S_}.vmin", None)
                self.expect(f"{S_}.vmax", None)

    def _cmap(self, L: str, lid: str, rev_key: str) -> None:
        self._cmap_at(f"{L}.style", lid, rev_key)

    def _cmap_at(self, S_: str, p: str, rev_key: str) -> None:
        """cmap_selector (分類 → 名前の 2 段) + 反転 checkbox に写す。S_ は style のパス、p は key の接尾辞。"""
        found = cmap_choice(str(self.take(f"{S_}.cmap")), self.take(f"{S_}.reverse_cmap"))
        if found is None:
            self.note("cmap_unknown", f"{S_}.cmap", value=_get(self.fc, f"{S_}.cmap"))
            group = DEFAULT_CMAP_GROUP
            found = (group, CMAP_GROUPS[group][0], False)
        group, cmap, rev = found
        self.put(f"cmap_group_{p}", group)
        self.put(f"cmap_{p}_{group}", cmap)
        self.put(rev_key, rev)
        self.expect(f"{S_}.cmap", cmap)
        self.expect(f"{S_}.reverse_cmap", rev)

    def _cmap_section(self, S_: str, p: str) -> None:
        """cmap_section_ui (vector 式の色付け: カラーマップ・反転・値の範囲 (両方あるときだけ)・色の離散化 (レベル数か
        直接指定、ゼロ近傍を白に)・extend) に写す。S_ は style のパス (track の観測点は style.points)、p は key の接尾辞。"""
        self._cmap_at(S_, p, f"rev_{p}")
        vmin, vmax = self.take(f"{S_}.vmin"), self.take(f"{S_}.vmax")
        if vmin is not None and vmax is not None:
            self.put(f"autorange_{p}", False)
            self.put(f"vmin_{p}", float(vmin))
            self.put(f"vmax_{p}", float(vmax))
            self.expect(f"{S_}.vmin", float(vmin))
            self.expect(f"{S_}.vmax", float(vmax))
        else:
            self.put(f"autorange_{p}", True)
            if vmin is not None or vmax is not None:                  # 片方だけは画面で表せない
                self.consumed.discard(f"{S_}.vmin" if vmin is not None else f"{S_}.vmax")
            self.expect(f"{S_}.vmin", None)
            self.expect(f"{S_}.vmax", None)
        levels = self.take(f"{S_}.levels")
        as_list = None
        if isinstance(levels, list):
            as_list = sorted({float(x) for x in levels})
            if len(as_list) < 2:
                self.note("value_default", f"{S_}.levels", value="null")
                as_list, levels = None, None
            elif as_list != [float(x) for x in levels]:
                self.note("levels_sorted", f"{S_}.levels")
        elif levels is not None and (isinstance(levels, bool) or not isinstance(levels, (int, float))):
            self.note("value_default", f"{S_}.levels", value="null")
            levels = None
        disc = levels is not None
        self.put(f"disc_{p}", disc)
        if as_list is not None:
            self.put(f"lvmode_{p}", "explicit")
            self.put(f"lvls_{p}", ", ".join(f"{x:g}" for x in as_list))
            self.expect(f"{S_}.levels", as_list)
        elif disc:
            self.put(f"lvmode_{p}", "count")
            self.put(f"nlev_{p}", self.num(f"{S_}.levels", 3, 60, as_int=True))
            self.expect(f"{S_}.levels", self.state[f"nlev_{p}"])
        else:
            self.expect(f"{S_}.levels", None)
        self.flag(f"{S_}.zero_white", f"zerow_{p}", available=disc)
        ext = self.take(f"{S_}.extend")
        self.put(f"ext_{p}", ext if ext in ("neither", "both", "min", "max") else "neither")
        self.expect(f"{S_}.extend", self.state[f"ext_{p}"])

    def _color_or_cmap(self, S_: str, p: str, color_key: str, use_cmap: bool, default_color: str, var: str) -> None:
        """「単色 / カラーマップ」ラジオの先 (vector / stream / map_scatter / track の観測点): カラーマップなら
        cmap_section_ui + カラーバー、単色なら色。画面に出ない側の項目は既定のまま (変えてあれば写せない項目)。"""
        if use_cmap:
            self._cmap_section(S_, p)
            self.colorbar(f"{S_}.colorbar", p, var)
            self.expect(f"{S_}.color", default_color)
        else:
            self.color(color_key, f"{S_}.color", default=default_color)
            for k, dv in (("cmap", "viridis"), ("reverse_cmap", False), ("vmin", None), ("vmax", None),
                          ("levels", None), ("extend", "neither"), ("zero_white", False)):
                self.expect(f"{S_}.{k}", dv)
            _set(self.fc, f"{S_}.colorbar", C.default_colorbar())

    def _edge(self, S_: str, w_key: str, c_key: str, on_key: str, col_key: str, lw_key: str, lo: float, hi: float,
              default_color: str) -> None:
        """「枠線を表示」checkbox + 色 + 太さ (vector / map_scatter)。config は太さ 0 = なし (色は画面に無い)。"""
        w = self.take(f"{S_}.{w_key}")
        on = w is not None and float(w) > 0
        self.put(on_key, on)
        if on:
            self.color(col_key, f"{S_}.{c_key}", default=default_color)
            self.put(lw_key, self.num(f"{S_}.{w_key}", lo, hi))
        else:
            self.expect(f"{S_}.{w_key}", 0.0)
            self.expect(f"{S_}.{c_key}", default_color)

    def _transform(self, L: str, p: str, *, with_offset: bool = True) -> None:
        self._transform_at(f"{L}.style", p, with_offset)

    def _transform_at(self, S_: str, p: str, with_offset: bool = True) -> None:
        """value_transform_ui (倍率 a・加算 b。vector / stream は倍率だけ) に写す。S_ は style のパス。"""
        sc = self.take(f"{S_}.value_scale")
        self.put(f"vscale_{p}", float(sc) if sc is not None else 1.0)
        self.expect(f"{S_}.value_scale", self.state[f"vscale_{p}"])
        if with_offset:
            self.put(f"voff_{p}", float(self.take(f"{S_}.value_offset") or 0.0))
            self.expect(f"{S_}.value_offset", self.state[f"voff_{p}"])

    def _transform_and_mask(self, L: str, p: str, ds, var: str, keep: tuple) -> None:
        S_ = f"{L}.style"
        self._transform(L, p)
        M = f"{S_}.maskout"
        for name, key in (("below", "maskb"), ("above", "maska")):
            v = self.take(f"{M}.{name}")
            self.put(f"{key}_on_{p}", v is not None)
            if v is not None:
                self.put(f"{key}_{p}", float(v))
        var_dims = set(ds[var].dims)
        cand = [v for v in ds.data_vars if v != var and set(keep) <= set(ds[v].dims) <= var_dims]
        mvar = self.take(f"{M}.variable")
        exp_var = None
        if mvar is not None and mvar in cand:
            self.put(f"maskv_on_{p}", True)
            self.put(f"maskv_var_{p}", mvar)
            exp_var = mvar
            for name, key in (("var_below", "maskvb"), ("var_above", "maskva")):
                v = self.take(f"{M}.{name}")
                self.put(f"{key}_on_{p}", v is not None)
                if v is not None:
                    self.put(f"{key}_{p}", float(v))
        else:
            self.put(f"maskv_on_{p}", False)
            if mvar is not None:
                self.consumed.discard(f"{M}.variable")
            for name in ("var_below", "var_above"):
                if self.take(f"{M}.{name}") is not None:
                    self.consumed.discard(f"{M}.{name}")
                self.expect(f"{M}.{name}", None)
        if cand:
            self.expect(f"{M}.variable", exp_var)
        else:
            for k in ("variable", "var_below", "var_above"):
                _get(self.fc, M).pop(k, None)             # 候補が無いとき画面は書かない

    def _vector(self, L: str, lid: str, ds, u: str, keep: tuple) -> None:
        """vector_layer_ui: 色付け・間引き・弱風マスク・基準ベクトル (キーの物理量 = スケールの基準)・スケール
        (軸幅の % に換算)・線幅・頭の長さ・枠線・ベクトルキー・値の変換 (倍率だけ)。"""
        S_ = f"{L}.style"
        p = f"vec_{lid}"
        use_cmap = bool(self.take(f"{S_}.use_cmap"))
        self.put(f"vec_cmode_{lid}", "cmap" if use_cmap else "single")
        self._color_or_cmap(S_, p, f"vec_color_{lid}", use_cmap, "black", u)
        for ax in ("x", "y"):                                     # 画面は「間引く格子数」= ステップ幅 − 1
            stride = self.num(f"{S_}.stride_{ax}", 1, 10, as_int=True, default=3)
            self.put(f"vec_skip_{ax}_{lid}", stride - 1)
            self.expect(f"{S_}.stride_{ax}", stride)
        mb = self.num(f"{S_}.mask_below", 0.0, float("inf"))
        self.put(f"vec_mask_{lid}", mb is not None)
        if mb is not None:
            self.put(f"vec_maskval_{lid}", mb)
        K = f"{S_}.key"
        ref = self.num(f"{K}.length", 0.0, float("inf"), default=10.0)
        self.put(f"vec_keylen_{lid}", ref)
        self.expect(f"{K}.length", ref)
        scale = self.take(f"{S_}.scale")
        auto = scale is None
        if not auto and ref > 0 and float(scale) > 0:
            pct = ref / float(scale) * 100.0                      # 基準ベクトルの長さ (軸幅の %)
            c = min(max(pct, 0.01), 1000.0)
            self.put(f"vec_refpct_{lid}", c)
            exp_scale = ref / (c / 100.0)                         # 画面が同じ式で戻す値
            if c != pct:
                self.note("clamped", f"{S_}.scale", value=scale, clamped=exp_scale)
            self.expect(f"{S_}.scale", exp_scale)
        elif not auto:                                            # 基準ベクトルが 0 だとスケールは自動
            self.consumed.discard(f"{S_}.scale")
            self.expect(f"{S_}.scale", None)
            auto = True
        self.put(f"vec_autoscale_{lid}", auto)
        w = self.num(f"{S_}.width", 0.001, 0.05)
        self.put(f"vec_autowidth_{lid}", w is None)
        if w is not None:
            self.put(f"vec_width_{lid}", w)
        hl = self.num(f"{S_}.headlength", 0.0, 20.0)
        self.put(f"vec_autohl_{lid}", hl is None)
        if hl is not None:
            self.put(f"vec_headlen_{lid}", hl)
        self._edge(S_, "edge_width", "edge_color", f"vec_edge_{lid}", f"vec_ecol_{lid}", f"vec_elw_{lid}",
                   0.1, 2.0, "#000000")
        show = bool(self.take(f"{K}.show"))
        self.put(f"vec_key_{lid}", show)
        if show:
            label = self.take(f"{K}.label")
            units = str(ds[u].attrs.get("units", ""))
            text = str(label) if label is not None else f"{ref:g} {units}".strip()
            self.put(f"vec_keylab_{lid}", text)
            self.expect(f"{K}.label", text)
            pos = self.take(f"{K}.labelpos")
            if pos not in ("E", "W"):
                self.note("value_default", f"{K}.labelpos", value="E")
                pos = "E"
            self.put(f"vec_keylpos_{lid}", pos)
            self.expect(f"{K}.labelpos", pos)
            self.fontsize(f"vec_keyfs_{lid}", f"{K}.fontsize")
            self.put(f"vec_keyx_{lid}", self.num(f"{K}.x", -0.5, 1.5, default=1.0))
            self.put(f"vec_keyy_{lid}", self.num(f"{K}.y", -0.5, 1.5, default=-0.07))
        else:
            _set(self.fc, K, {**C.default_vector_layer("", "", "")["style"]["key"], "show": False, "length": ref})
        self._transform(L, p, with_offset=False)

    def _stream(self, L: str, lid: str, ds, u: str, keep: tuple) -> None:
        """stream_layer_ui: 密度・太さ・矢じり・色付け・値の変換 (倍率だけ)。"""
        S_ = f"{L}.style"
        p = f"strm_{lid}"
        self.put(f"strm_dens_{lid}", self.num(f"{S_}.density", 0.2, 5.0, default=1.0))
        self.put(f"strm_lw_{lid}", self.num(f"{S_}.linewidth", 0.2, 5.0, default=1.0))
        self.put(f"strm_asz_{lid}", self.num(f"{S_}.arrowsize", 0.0, 5.0, default=1.0))
        use_cmap = bool(self.take(f"{S_}.use_cmap"))
        self.put(f"strm_cmode_{lid}", "cmap" if use_cmap else "single")
        self._color_or_cmap(S_, p, f"strm_color_{lid}", use_cmap, "black", u)
        self._transform(L, p, with_offset=False)

    def _hatch(self, L: str, lid: str, ds, var: str, keep: tuple) -> None:
        """hatch_layer_ui: 範囲 [下限, 上限] (変換後の値)・種類・密度・太さ・色・値の変換・マスクアウト。"""
        S_ = f"{L}.style"
        levels = self.take(f"{S_}.levels")
        if not (isinstance(levels, list) and len(levels) == 2):
            raise HydrateError(t("{path}: ハッチの範囲 {value} は [下限, 上限] の 2 つの値にしてください",
                                 path=f"{S_}.levels", value=levels))
        lo, hi = float(levels[0]), float(levels[1])
        self.put(f"hatch_lo_{lid}_{var}", lo)
        self.put(f"hatch_hi_{lid}_{var}", hi)
        self.expect(f"{S_}.levels", [lo, hi])
        pat = self.take(f"{S_}.pattern")
        if pat not in HATCH_PATTERNS:
            self.note("value_default", f"{S_}.pattern", value="/")
            pat = "/"
        self.put(f"hatch_pat_{lid}", pat)
        self.expect(f"{S_}.pattern", pat)
        self.put(f"hatch_den_{lid}", self.num(f"{S_}.density", 1, 6, as_int=True, default=3))
        self.put(f"hatch_lw_{lid}", self.num(f"{S_}.linewidth", 0.2, 4.0, default=1.0))
        self.color(f"hatch_col_{lid}", f"{S_}.color", default="#000000")
        self._transform_and_mask(L, f"hatch_{lid}", ds, var, keep)

    def _map_scatter(self, L: str, lid: str, ds, dsid: str, layer_sel: dict, panel_time: Any) -> None:
        """map_scatter_layer_ui: 変数 (経度・緯度を持つ変数)、点を成す次元と時刻以外の固定値 (selectbox、数値)、
        色付け・マーカー・枠線・大きさ・透明度・カラーバー・値の変換。時刻はパネル側 (レイヤーで別の時刻は選べない)。"""
        ds_roles = mc_dataset.detect_coord_roles(ds)
        lat_name, lon_name = ds_roles["lat"], ds_roles["lon"]
        cands = mc_dataset.map_scatter_variables(ds, ds_roles) if lat_name and lon_name else []
        var = self.take(f"{L}.variable")
        if var not in cands:
            raise HydrateError(t("変数 {var} は {dsid} の地図の散布図で描ける変数 (経度・緯度を持つ変数) にありません",
                                 var=var, dsid=dsid))
        self.put(f"ms_var_{lid}", var)
        hdims = mc_dataset.horizontal_dims(ds, ds_roles)
        if hdims is not None and all(d in ds[var].dims for d in hdims):
            point_dims = set(hdims)                               # 格子 (全格子点に打つ)
        else:
            point_dims = set(ds[lon_name].dims) | set(ds[lat_name].dims)   # 地点データ
        tdim = ds_roles.get("time")
        sel = dict(layer_sel)
        sel.update(self.take(f"{L}.selection") or {})
        self.consumed.discard(f"{L}.selection")
        exp: dict = {}
        for d in ds[var].dims:
            if d in point_dims or d == tdim or d not in ds.coords:
                continue
            vals = [float(x) for x in ds[d].values]
            if d in sel:
                try:
                    v = float(sel.pop(d))
                except (TypeError, ValueError):
                    raise HydrateError(t("{dim} = {value} は座標にありません", dim=d, value=sel[d]))
                choice = min(vals, key=lambda c: abs(c - v))
                if abs(choice - v) > 1e-9 * max(1.0, abs(v)):
                    self.note("value_default", f"{L}.selection.{d}", value=f"{choice:g}")
                self.consumed.add(f"{L}.selection.{d}")
            else:
                choice = vals[0]
            self.put(f"ms_sel_{lid}_{d}", choice)
            exp[d] = choice
        self.expect(f"{L}.selection", exp)
        for d, v in sel.items():
            # 時刻はパネルの時刻 (同じなら効かない)。変数に無い次元の固定値も効かない。それ以外は写せない項目
            if d != tdim or d not in ds[var].dims or (panel_time is not None and str(v) == str(panel_time)):
                self.consumed.add(f"{L}.selection.{d}")
        S_ = f"{L}.style"
        p = f"ms_{lid}"
        use_cmap = bool(self.take(f"{S_}.use_cmap"))
        self.put(f"cmode_ms_{lid}", "cmap" if use_cmap else "single")
        self._color_or_cmap(S_, p, f"ms_color_{lid}", use_cmap, "#1f77b4", var)
        marker = self.take(f"{S_}.marker")
        if marker not in _SCATTER_MARKER_LABELS:
            self.note("value_default", f"{S_}.marker", value="o")
            marker = "o"
        self.put(f"ms_marker_{lid}", marker)
        self.expect(f"{S_}.marker", marker)
        self._edge(S_, "edge_linewidth", "edge_color", f"ms_edge_{lid}", f"ms_edge_color_{lid}",
                   f"ms_edge_lw_{lid}", 0.1, 2.0, "#000000")
        self.put(f"ms_size_{lid}", self.num(f"{S_}.size", 1.0, 200.0, default=20.0))
        self.put(f"ms_alpha_{lid}", self.num(f"{S_}.alpha", 0.0, 1.0, default=1.0))
        self._transform(L, p)

    # --- トラック ---
    def _track(self, L: str, lid: str, ds, dsid: str) -> None:
        """track_layer_ui: 経度・緯度の変数、ストーム次元、トラックの選択 (発生年・月 / index / 全部)、閾値、個別選択、
        線の体裁、矢じり、凡例、マスクアウト、観測点。"""
        lon_c, lat_c = mc_dataset.track_lonlat_candidates(ds)
        if not lon_c or not lat_c:
            raise HydrateError(t("{dsid} に経度・緯度の変数 (units が degrees_east / degrees_north、"
                                 "または名前に lon / lat を含む) がありません", dsid=dsid))
        lon_var = self._track_var(L, "lon_var", lon_c, f"tr_lon_{lid}")
        lat_var = self._track_var(L, "lat_var", lat_c, f"tr_lat_{lid}")
        dims = list(ds[lon_var].dims)
        # 閾値条件に使える変数: 経度と同じ次元の数値変数 (lon / lat 自身も含む。track_layer_ui と同じ)
        cand_th = [str(n) for n, v in ds.variables.items() if set(v.dims) == set(dims) and v.dtype.kind in "fiu"]
        sdim = self.take(f"{L}.storm_dim")
        tv, yr, mo, rng = (self.take(f"{L}.time_var"), self.take(f"{L}.year_range"),
                           self.take(f"{L}.month_range"), self.take(f"{L}.storm_range"))
        if len(dims) < 2:
            # 1 本もの: ストーム次元・選択・個別選択は使われない (render も無視する)
            self.take(f"{L}.storm_pick")
            for k in ("storm_dim", "time_var", "year_range", "month_range", "storm_range", "storm_pick"):
                self.expect(f"{L}.{k}", None)
            self._track_threshold(L, lid, cand_th)
            self._track_style(L, lid, ds, None, lon_var, lat_var)
            return
        if sdim not in dims:
            self.note("value_default", f"{L}.storm_dim", value=dims[0])
            sdim = dims[0]
        self.put(f"tr_sdim_{lid}", sdim)
        self.expect(f"{L}.storm_dim", sdim)
        n = int(ds.sizes[sdim])
        tcands = [str(nm) for nm, v in ds.variables.items()
                  if v.dims == ds[lon_var].dims and np.issubdtype(v.dtype, np.datetime64)]
        by_time = bool(yr or mo) and tv in tcands
        if (yr or mo) and not by_time:                            # 時刻変数が無い / 候補でない → 発生年・月は使えない
            for k, v in (("time_var", tv), ("year_range", yr), ("month_range", mo)):
                if v:
                    self.consumed.discard(f"{L}.{k}")
        exp_tv = exp_yr = exp_mo = exp_rng = None
        if by_time:
            self.put(f"tr_how_{lid}", "by_time")
            if len(tcands) > 1:
                self.put(f"tr_tvar_{lid}", tv)
            exp_tv = tv
            tmin, tmax = ds[tv].min(skipna=True).values, ds[tv].max(skipna=True).values
            y_min = int(tmin.astype("datetime64[Y]").astype(int)) + 1970
            y_max = int(tmax.astype("datetime64[Y]").astype(int)) + 1970
            if yr:
                y0 = self._clamp_int(f"{L}.year_range[0]", yr[0], y_min, y_max)
                y1 = self._clamp_int(f"{L}.year_range[1]", yr[1], y_min, y_max)
            else:
                y0, y1 = y_min, y_max                             # 年の指定が無ければ全部の年 (描くものは同じ)
            self.put(f"tr_y0_{lid}", y0)
            self.put(f"tr_y1_{lid}", y1)
            exp_yr = [min(y0, y1), max(y0, y1)]
            self.put(f"tr_use_mon_{lid}", bool(mo))
            if mo:
                m0 = self._clamp_int(f"{L}.month_range[0]", mo[0], 1, 12)
                m1 = self._clamp_int(f"{L}.month_range[1]", mo[1], 1, 12)
                self.put(f"tr_m0_{lid}", m0)
                self.put(f"tr_m1_{lid}", m1)
                exp_mo = [m0, m1]
        elif rng is not None:
            self.put(f"tr_how_{lid}", "by_index")
            lo = self._clamp_int(f"{L}.storm_range[0]", rng[0], 0, n - 1)
            hi = self._clamp_int(f"{L}.storm_range[1]", rng[1], 0, n - 1)
            self.put(f"tr_lo_{lid}", lo)
            self.put(f"tr_hi_{lid}", hi)
            exp_rng = [lo, max(lo, hi)]
        else:
            self.put(f"tr_how_{lid}", "all")
        for k, v in (("time_var", exp_tv), ("year_range", exp_yr), ("month_range", exp_mo), ("storm_range", exp_rng)):
            self.expect(f"{L}.{k}", v)
        self._track_threshold(L, lid, cand_th)
        pick = self.take(f"{L}.storm_pick")
        self.put(f"tr_pick_on_{lid}", pick is not None)
        if pick is not None:
            # 候補 (発生年・月 / index / 全部 → 閾値条件) に無い index は画面が落とす (_track_pick_ui と同じ)
            cands = [i for i in mc_render.track_storm_indices({**_get(self.fc, L), "storm_pick": None}, {dsid: ds})
                     if i is not None]
            kept = [int(i) for i in pick if int(i) in cands]
            if len(kept) < len(pick):
                self.note("value_default", f"{L}.storm_pick", value=str(kept))
            if cands:
                self.put(f"tr_pick_{lid}", kept)
            self.expect(f"{L}.storm_pick", kept)
        self._track_style(L, lid, ds, sdim, lon_var, lat_var)

    def _track_var(self, L: str, key: str, cands: list, widget_key: str) -> str:
        v = self.take(f"{L}.{key}")
        if v is None:
            v = cands[0]
            self.note("value_default", f"{L}.{key}", value=v)
        elif v not in cands:
            raise HydrateError(t("{path}: 変数 {var} は候補 ({cands}) にありません", path=f"{L}.{key}", var=v,
                                 cands=", ".join(cands)))
        self.put(widget_key, v)
        self.expect(f"{L}.{key}", v)
        return v

    def _clamp_int(self, path: str, v: Any, lo: int, hi: int) -> int:
        c = min(max(int(round(float(v))), lo), hi)
        if c != v:
            self.note("clamped", path, value=v, clamped=c)
        return c

    def _track_threshold(self, L: str, lid: str, cand_th: list) -> None:
        """「閾値で選ぶ・切り出す」expander (_track_threshold_ui)。変数と閾値が両方あるときだけ有効。"""
        T = f"{L}.threshold"
        var, val = self.take(f"{T}.variable"), self.take(f"{T}.value")
        if var not in cand_th or val is None:
            if cand_th:
                self.put(f"tr_thvar_{lid}", _NONE_OPTION)
            if var is not None and val is not None:              # 候補に無い変数 → 写せない項目
                self.consumed.discard(f"{T}.variable")
                self.consumed.discard(f"{T}.value")
            _set(self.fc, T, dict(C.default_track_layer("")["threshold"]))
            return
        self.put(f"tr_thvar_{lid}", var)
        op = self.take(f"{T}.op")
        if op not in ("ge", "le"):
            self.note("value_default", f"{T}.op", value="ge")
            op = "ge"
        self.put(f"tr_thop_{lid}", op)
        self.put(f"tr_thval_{lid}", float(val))
        end = self.take(f"{T}.end")
        if end not in ("track_end", "until_fail"):
            self.note("value_default", f"{T}.end", value="track_end")
            end = "track_end"
        self.put(f"tr_thend_{lid}", end)
        ev = None
        if end == "until_fail":
            ev = self.take(f"{T}.end_value")
            self.put(f"tr_thend_on_{lid}", ev is not None)
            if ev is not None:
                ev = float(ev)
                self.put(f"tr_thendval_{lid}", ev)
        _set(self.fc, T, {"variable": var, "op": op, "value": float(val), "end": end, "end_value": ev})

    def _track_style(self, L: str, lid: str, ds, sdim: str | None, lon_var: str, lat_var: str) -> None:
        S_ = f"{L}.style"
        color = self.take(f"{S_}.color")
        self.put(f"tr_coluse_{lid}", color is not None)
        if color is not None:
            self.color(f"tr_col_{lid}", f"{S_}.color")
            self.expect(f"{S_}.color_cycle", None)                # 単色のときトラック毎の色は画面に無い
        else:
            cyc = self.take(f"{S_}.color_cycle")
            if cyc is not None and cyc not in _TRACK_CYCLE_LABELS:
                self.note("value_default", f"{S_}.color_cycle", value="null")
                cyc = None
            self.put(f"tr_cycle_{lid}", cyc or "cycle")
            self.expect(f"{S_}.color_cycle", cyc)
        self.put(f"tr_lw_{lid}", self.num(f"{S_}.linewidth", 0.1, 5.0, default=1.5))
        if not self.linestyle(f"tr_ls_{lid}", f"{S_}.linestyle", LINESTYLE_LABELS):
            self.put(f"tr_ls_{lid}", "solid")
            self.expect(f"{S_}.linestyle", "solid")
        self.put(f"tr_alpha_{lid}", self.num(f"{S_}.alpha", 0.0, 1.0, default=1.0))
        A = f"{S_}.arrow"
        show = bool(self.take(f"{A}.show"))
        self.put(f"tr_arrow_{lid}", show)
        if show:
            self.put(f"tr_arrow_size_{lid}", self.num(f"{A}.size", 4.0, 30.0, default=12.0))
        else:
            self.expect(f"{A}.size", 12.0)
        # 凡例 (ストーム名)。ラベルの変数は候補が 2 つ以上のときだけ選べる (1 つなら自動 = 同じ結果)
        Lg = f"{L}.legend"
        show = bool(self.take(f"{Lg}.show"))
        self.put(f"tr_leg_{lid}", show)
        if show:
            label_vars = mc_dataset.track_label_candidates(ds, sdim)
            lv = self.take(f"{Lg}.label_var")
            exp_lv = None
            if len(label_vars) > 1:
                if lv not in label_vars:
                    if lv is not None:
                        self.note("value_default", f"{Lg}.label_var", value=label_vars[0])
                    lv = label_vars[0]
                self.put(f"tr_leg_lvar_{lid}", lv)
                exp_lv = lv
            self.expect(f"{Lg}.label_var", exp_lv)
            self.put(f"tr_leg_date_{lid}", bool(self.take(f"{Lg}.with_date")))
            self.expect(f"{Lg}.with_date", self.state[f"tr_leg_date_{lid}"])
        else:
            _set(self.fc, Lg, {"show": False, "label_var": None, "with_date": True})
        # マスクアウト (値で非表示): 経度と同じ次元の数値変数 (lon / lat を除く)
        M = f"{S_}.maskout"
        lon_dims = set(ds[lon_var].dims)
        cand = [str(nm) for nm, v in ds.data_vars.items()
                if set(v.dims) == lon_dims and v.dtype.kind in "fiu" and str(nm) not in (lon_var, lat_var)]
        mvar = self.take(f"{M}.variable")
        if mvar is not None and mvar in cand:
            self.put(f"tr_movar_{lid}", mvar)
            for name, key in (("below", "mob"), ("above", "moa")):
                v = self.take(f"{M}.{name}")
                self.put(f"tr_{key}_on_{lid}", v is not None)
                if v is not None:
                    self.put(f"tr_{key}_{lid}", float(v))
                    self.expect(f"{M}.{name}", float(v))
        else:
            if cand:
                self.put(f"tr_movar_{lid}", _NONE_OPTION)
            if mvar is not None:
                self.consumed.discard(f"{M}.variable")
            _set(self.fc, M, {"variable": None, "below": None, "above": None})
        # 観測点マーカー
        Pt = f"{S_}.points"
        show = bool(self.take(f"{Pt}.show"))
        self.put(f"tr_pts_{lid}", show)
        if not show:
            _set(self.fc, Pt, {**C.default_track_layer("")["style"]["points"], "show": False})
            return
        self.put(f"tr_every_{lid}", self.num(f"{Pt}.every", 1, 100, as_int=True, default=1))
        self.put(f"tr_size_{lid}", self.num(f"{Pt}.size", 1.0, 200.0, default=12.0))
        marker = self.take(f"{Pt}.marker")
        if marker not in _SCATTER_MARKER_LABELS:
            self.note("value_default", f"{Pt}.marker", value="o")
            marker = "o"
        self.put(f"tr_marker_{lid}", marker)
        self.expect(f"{Pt}.marker", marker)
        pvar = self.take(f"{Pt}.variable")
        use_cmap = pvar is not None and pvar in cand
        if pvar is not None and not use_cmap:
            self.consumed.discard(f"{Pt}.variable")
        if cand:
            self.put(f"cmode_tr_{lid}", "cmap" if use_cmap else "single")
        p = f"tr_{lid}"
        if use_cmap:
            self.put(f"tr_pvar_{lid}", pvar)
            self.expect(f"{Pt}.variable", pvar)
            self._color_or_cmap(Pt, p, f"tr_pcol_{lid}", True, "#333333", pvar)
            self._transform_at(Pt, p)
        else:
            self.expect(f"{Pt}.variable", None)
            self._color_or_cmap(Pt, p, f"tr_pcol_{lid}", False, "#333333", "")
            self.expect(f"{Pt}.value_scale", 1.0)
            self.expect(f"{Pt}.value_offset", 0.0)

    def _fill(self, L: str, lid: str, ds, var: str, keep: tuple) -> None:
        S_ = f"{L}.style"
        method = self.take(f"{S_}.method")
        self.put(f"fill_method_{lid}", method if method in ("contourf", "pcolormesh") else "contourf")
        self.expect(f"{S_}.method", self.state[f"fill_method_{lid}"])
        self._cmap(L, lid, f"rev_{lid}")
        self._levels(L, lid, var, 21)
        ext = self.take(f"{S_}.extend")
        self.put(f"ext_{lid}", ext if ext in ("both", "neither", "min", "max") else "both")
        self.expect(f"{S_}.extend", self.state[f"ext_{lid}"])
        self.put(f"fill_alpha_{lid}", self.num(f"{S_}.alpha", 0.0, 1.0, default=1.0))
        self.put(f"zerow_{lid}", bool(self.take(f"{S_}.zero_white")))
        self.colorbar(f"{S_}.colorbar", lid, var)
        self._transform_and_mask(L, f"fill_{lid}", ds, var, keep)

    def _contour(self, L: str, lid: str, ds, var: str, keep: tuple) -> None:
        S_ = f"{L}.style"
        use_cmap = bool(self.take(f"{S_}.use_cmap"))
        self.put(f"cont_cmode_{lid}", "cmap" if use_cmap else "single")
        if use_cmap:
            self._cmap(L, lid, f"cont_rev_{lid}")
            self.consumed.add(f"{S_}.color")
            self.expect(f"{S_}.color", "black")
        else:
            self.color(f"cont_color_{lid}", f"{S_}.color")
            for k in ("cmap", "reverse_cmap"):
                self.take(f"{S_}.{k}")
            self.expect(f"{S_}.cmap", "viridis")
            self.expect(f"{S_}.reverse_cmap", False)
        self._levels(L, f"cont_{lid}", var, 11, min_count=1)
        ext = self.take(f"{S_}.extend")
        if use_cmap:
            self.put(f"ext_cont_{lid}", ext if ext in ("both", "neither", "min", "max") else "neither")
            self.expect(f"{S_}.extend", self.state[f"ext_cont_{lid}"])
        else:
            if ext not in (None, "neither"):
                self.note("extend_single_color", f"{S_}.extend")
            self.expect(f"{S_}.extend", "neither")
        self.put(f"cont_lw_{lid}", self.num(f"{S_}.linewidth", 0.2, 4.0, default=1.0))
        if not self.linestyle(f"cont_ls_{lid}", f"{S_}.linestyle", LINESTYLE_LABELS):
            self.put(f"cont_ls_{lid}", "solid")
            self.expect(f"{S_}.linestyle", "solid")
        neg = self.take(f"{S_}.negative_linestyle")
        neg = _LS_NAMES.get(neg, neg)
        if neg is None:
            self.put(f"cont_ls_neg_{lid}", "same")
        elif neg in LINESTYLE_LABELS:
            self.put(f"cont_ls_neg_{lid}", neg)
        else:
            self.put(f"cont_ls_neg_{lid}", "dashed")
            neg = "dashed"
        self.expect(f"{S_}.negative_linestyle", neg)
        if self.take(f"{S_}.interval") is not None:
            self.consumed.discard(f"{S_}.interval")
            self.expect(f"{S_}.interval", None)
        # ラベル
        lab = f"{S_}.labels"
        show = bool(self.take(f"{lab}.show"))
        self.put(f"cont_lab_{lid}", show)
        fs = self.take(f"{lab}.fontsize")
        if fs is None:
            self.note("value_default", f"{lab}.fontsize", value=8)
            fs = 8
        self.put(f"cont_labfs_{lid}", min(max(int(round(float(fs))), 4), 24))
        fmt = self.take(f"{lab}.fmt")
        self.put(f"cont_fmt_{lid}", str(fmt) if fmt else "%g")
        if show:
            self.expect(f"{lab}.fontsize", self.state[f"cont_labfs_{lid}"])
            self.expect(f"{lab}.fmt", self.state[f"cont_fmt_{lid}"])
        else:
            self.expect(f"{lab}.fontsize", 8)
            self.expect(f"{lab}.fmt", "%g")
        # 強調
        E = f"{S_}.emphasis"
        emp_levels, emp_lw, emp_color = (self.take(f"{E}.levels"), self.take(f"{E}.linewidth"),
                                         self.take(f"{E}.color"))
        on = bool(emp_levels) or emp_lw is not None or emp_color is not None
        self.put(f"cont_emp_on_{lid}", on)
        # 対象レベルの等値線ラベル (selectbox は強調 on のときだけ画面にある。off や
        # 選択肢に無い値は既定 "inherit" に戻る)
        mode = self.take(f"{E}.label_mode")
        mode = mode if (on and mode in EMPHASIS_LABEL_MODE_LABELS) else "inherit"
        self.expect(f"{E}.label_mode", mode)
        if on:
            self.put(f"cont_emp_lab_{lid}", mode)
            if mode == "on" and not show:
                # 等値線ラベル off + 対象レベルに付ける: 文字サイズ・書式の入力は強調の枠にある
                self.put(f"cont_emp_labfs_{lid}", self.state[f"cont_labfs_{lid}"])
                self.put(f"cont_emp_fmt_{lid}", self.state[f"cont_fmt_{lid}"])
                self.expect(f"{lab}.fontsize", self.state[f"cont_labfs_{lid}"])
                self.expect(f"{lab}.fmt", self.state[f"cont_fmt_{lid}"])
            lv = sorted({float(v) for v in (emp_levels or [])})
            self.put(f"cont_emp_lv_{lid}", ", ".join(f"{v:g}" for v in lv))
            self.expect(f"{E}.levels", lv or None)
            self.put(f"cont_emp_lwon_{lid}", emp_lw is not None)
            if emp_lw is not None:
                self.put(f"cont_emp_lw_{lid}", self.num(f"{E}.linewidth", 0.0, 6.0))
            self.put(f"cont_emp_colon_{lid}", emp_color is not None)
            if emp_color is not None:
                self.color(f"cont_emp_col_{lid}", f"{E}.color")
        self.colorbar(f"{S_}.colorbar", f"cont_{lid}", var)
        if not use_cmap:
            _set(self.fc, f"{S_}.colorbar", C.default_colorbar())
        self._transform_and_mask(L, f"cont_{lid}", ds, var, keep)


    # --- 1 次元系のレイヤー ---
    def _legend_label(self, L: str, key: str) -> None:
        """_legend_label_ui (空欄 = None = 凡例に出さない。key は変数名を含む)。"""
        label = self.take(f"{L}.style.label")
        self.put(key, str(label) if label else "")
        self.expect(f"{L}.style.label", str(label) if label else None)

    def _ls_marker(self, S_: str, ls_key: str, marker_key: str, msize_key: str) -> None:
        """線種 (「なし」あり)・マーカー・マーカーの大きさ (マーカーがあるときだけ画面に出る)。line と line_bundle で共通。"""
        ls = self.take(f"{S_}.linestyle")
        name = _LS_NAMES.get(ls, ls)
        if name in (None, "none", "None", " "):
            name = "None"
        if name not in LINE_LAYER_LINESTYLE_LABELS:
            self.note("value_default", f"{S_}.linestyle", value="solid")
            name = "solid"
        self.put(ls_key, name)
        self.expect(f"{S_}.linestyle", name)
        marker = self.take(f"{S_}.marker")
        if marker is not None and marker not in _LINE_MARKER_LABELS:
            self.note("value_default", f"{S_}.marker", value="o")
            marker = "o"
        self.put(marker_key, marker if marker else "none")
        self.expect(f"{S_}.marker", marker if marker and marker != "none" else None)
        msize = self.take(f"{S_}.marker_size")
        if marker and marker != "none":
            self.put(msize_key, self.num(f"{S_}.marker_size", 1.0, 15.0, default=6.0))
            self.expect(f"{S_}.marker_size", self.state[msize_key])
        else:
            if msize is not None:                           # マーカーが無いと大きさは画面に出ない
                self.consumed.discard(f"{S_}.marker_size")
            self.expect(f"{S_}.marker_size", None)

    def _line(self, L: str, lid: str, ds, var: str, keep: tuple) -> None:
        S_ = f"{L}.style"
        color = self.take(f"{S_}.color")
        self.put(f"line_autocolor_{lid}", color is None)
        if color is not None:
            self.color(f"line_color_{lid}", f"{S_}.color")
        self.put(f"line_lw_{lid}", self.num(f"{S_}.linewidth", 0.5, 4.0, default=1.5))
        self._ls_marker(S_, f"line_ls_{lid}", f"line_marker_{lid}", f"line_msize_{lid}")
        self.put(f"line_y2_{lid}", bool(self.take(f"{S_}.secondary_y")))
        self._legend_label(L, f"line_label_{lid}_{var}")
        self._transform(L, f"line_{lid}")

    def _bar(self, L: str, lid: str, ds, var: str, keep: tuple) -> None:
        S_ = f"{L}.style"
        orient = self.take(f"{S_}.orientation")
        if orient not in ("vertical", "horizontal"):
            self.note("value_default", f"{S_}.orientation", value="vertical")
            orient = "vertical"
        self.put(f"bar_orient_{lid}", orient)
        self.expect(f"{S_}.orientation", orient)
        self.color(f"bar_color_{lid}", f"{S_}.color", default="#1f77b4")
        self.put(f"bar_alpha_{lid}", self.num(f"{S_}.alpha", 0.0, 1.0, default=0.8))
        w = self.take(f"{S_}.width")
        self.put(f"bar_w_manual_{lid}", w is not None)
        if w is not None:
            self.put(f"bar_w_{lid}", float(w))
            self.expect(f"{S_}.width", float(w))
        elw, ec = self.take(f"{S_}.edge_linewidth"), self.take(f"{S_}.edge_color")
        edge_on = elw is not None and float(elw) > 0
        self.put(f"bar_edge_{lid}", edge_on)
        if edge_on:
            self.color(f"bar_edge_color_{lid}", f"{S_}.edge_color", default="#000000")
            self.put(f"bar_edge_lw_{lid}", self.num(f"{S_}.edge_linewidth", 0.1, 3.0))
        else:
            self.expect(f"{S_}.edge_linewidth", 0.0)
            if ec not in (None, "#000000"):                 # 枠線が無いと色は画面に出ない
                self.consumed.discard(f"{S_}.edge_color")
            self.expect(f"{S_}.edge_color", "#000000")
        hatch = self.take(f"{S_}.hatch_pattern")
        self.put(f"bar_hatch_{lid}", hatch is not None)
        if hatch is not None:
            if hatch not in HATCH_PATTERNS:
                self.note("value_default", f"{S_}.hatch_pattern", value=HATCH_PATTERNS[0])
                hatch = HATCH_PATTERNS[0]
            self.put(f"bar_hatch_pat_{lid}", hatch)
            self.expect(f"{S_}.hatch_pattern", hatch)
            self.put(f"bar_hatch_den_{lid}", self.num(f"{S_}.hatch_density", 1, 6, as_int=True, default=3))
            self.color(f"bar_hatch_col_{lid}", f"{S_}.hatch_color", default="#000000")
        else:
            for k, d in (("hatch_density", 3), ("hatch_color", "#000000")):
                if _get(self.fc, f"{S_}.{k}") != d:
                    self.expect(f"{S_}.{k}", d)
        # エラーバー
        E = f"{S_}.errorbar"
        default_err = C.default_bar_layer("ds0", "v")["style"]["errorbar"]
        src = self.take(f"{E}.source")
        on = src in ("variable", "constant")
        self.put(f"bar_err_{lid}", on)
        if on:
            self.put(f"bar_err_src_{lid}", src)
            exp = dict(default_err, source=src)
            if src == "variable":
                ev = self.take(f"{E}.variable")
                if ev not in self._variables_of(ds):
                    raise HydrateError(t("{path}: エラーバーの変数 {var} はこの軸で描ける変数にありません", path=E, var=ev))
                self.put(f"bar_err_var_{lid}", ev)
                exp["variable"] = ev
                if _get(self.fc, f"{E}.constant") not in (None, 0.0):
                    self.consumed.discard(f"{E}.constant")
            else:
                c = self.take(f"{E}.constant")
                self.put(f"bar_err_const_{lid}", float(c if c is not None else 1.0))
                exp["constant"] = self.state[f"bar_err_const_{lid}"]
                if _get(self.fc, f"{E}.variable") is not None:
                    self.consumed.discard(f"{E}.variable")
            self.color(f"bar_err_col_{lid}", f"{E}.color", default="#000000")
            exp["color"] = _get(self.fc, f"{E}.color")
            exp["linewidth"] = self.num(f"{E}.linewidth", 0.1, 3.0, default=1.0)
            self.put(f"bar_err_lw_{lid}", exp["linewidth"])
            exp["capsize"] = self.num(f"{E}.capsize", 0.0, 10.0, default=3.0)
            self.put(f"bar_err_cap_{lid}", exp["capsize"])
            _set(self.fc, E, exp)
        else:
            if src not in (None, "none"):
                self.consumed.discard(f"{E}.source")
            _set(self.fc, E, dict(default_err))             # 表示しないときは既定 (他の項目は写せない項目に残る)
        y2 = bool(self.take(f"{S_}.secondary_y"))
        if orient == "vertical":
            self.put(f"bar_y2_{lid}", y2)
        elif y2:                                            # 横向きの棒に第 2 軸は無い
            self.consumed.discard(f"{S_}.secondary_y")
            self.expect(f"{S_}.secondary_y", False)
        self._legend_label(L, f"bar_label_{lid}_{var}")
        self._transform(L, f"bar_{lid}")

    def _fill_between(self, L: str, lid: str, ds, var: str, keep: tuple) -> None:
        S_ = f"{L}.style"
        var_upper = self.take(f"{L}.variable_upper")
        baseline = self.take(f"{L}.baseline")
        mode = "variable" if var_upper is not None else "constant"
        self.put(f"fb_mode_{lid}", mode)
        if mode == "variable":
            if var_upper not in self._variables_of(ds):
                raise HydrateError(t("{path}: 2 つ目の変数 {var} はこの軸で描ける変数にありません", path=L, var=var_upper))
            self.put(f"fb_var2_{lid}", var_upper)
            # 2 つ目の変数の固定する次元・範囲平均 (時刻は 1 つ目に従う)
            time_from = ((_get(self.fc, f"{L}.selection") or {}) if _get(self.fc, f"{L}.time_fixed") else {})
            roles0 = mc_dataset.detect_coord_roles(self.datasets[self.entries[0]["id"]])
            self._layer_selection(L, "fb_upper", lid, ds, var_upper, roles0, keep, {}, None, True,
                                  sel_key="selection_upper", avg_key="averages_upper", time_from=time_from)
            if baseline not in (None, 0.0):
                self.consumed.discard(f"{L}.baseline")
            self.expect(f"{L}.baseline", 0.0)
        else:
            self.put(f"fb_baseline_{lid}", float(baseline or 0.0))
            self.expect(f"{L}.baseline", float(baseline or 0.0))
            for k in ("selection_upper", "averages_upper"):    # ベースラインでは 2 つ目の変数の設定は使われない
                self.expect(f"{L}.{k}", {})
        cb = self.take(f"{S_}.color_below")
        if mode == "constant":
            self.put(f"fb_split_{lid}", cb is not None)
            if cb is not None:
                self.color(f"fb_color_below_{lid}", f"{S_}.color_below")
        elif cb is not None:
            self.consumed.discard(f"{S_}.color_below")
            self.expect(f"{S_}.color_below", None)
        self.color(f"fb_color_{lid}", f"{S_}.color", default="#1f77b4")
        self.put(f"fb_alpha_{lid}", self.num(f"{S_}.alpha", 0.0, 1.0, default=0.3))
        elw, ec = self.take(f"{S_}.edge_linewidth"), self.take(f"{S_}.edge_color")
        if elw is None:
            self.put(f"fb_edge_{lid}", "auto")
        elif float(elw) <= 0:
            self.put(f"fb_edge_{lid}", "off")
            self.expect(f"{S_}.edge_linewidth", 0.0)
        else:
            self.put(f"fb_edge_{lid}", "on")
            self.color(f"fb_edge_color_{lid}", f"{S_}.edge_color", default="#000000")
            self.put(f"fb_edge_lw_{lid}", self.num(f"{S_}.edge_linewidth", 0.1, 3.0))
        if self.state[f"fb_edge_{lid}"] != "on":
            if ec not in (None, "#000000"):
                self.consumed.discard(f"{S_}.edge_color")
            self.expect(f"{S_}.edge_color", "#000000")
        self.put(f"fb_y2_{lid}", bool(self.take(f"{S_}.secondary_y")))
        key = f"fb_label_{lid}_{var}" if var_upper is None else f"fb_label_{lid}_{var}_{var_upper}"
        self._legend_label(L, key)
        self._transform(L, f"fb_{lid}")


    # --- 1 次元プロット: ライン (束)・スタックプロット ---
    def _bundle_dim(self, L: str, lid: str, ds, var: str, roles: dict, keep: tuple) -> tuple:
        """line_bundle_layer_ui の「束ねる次元」(座標を持ち、プロット軸でも時刻でもない次元)。keep に足して返す
        (束ねる次元は固定も平均もしない)。"""
        tdim = _dataset_roles(ds, roles).get("time")
        cands = [str(d) for d in ds[var].dims if d in ds.coords and d not in keep and d != tdim]
        if not cands:
            raise HydrateError(t("{path}: 変数 {var} には束ねられる次元 (プロット軸と時刻以外の座標を持つ次元) がありません",
                                 path=L, var=var))
        bdim = self.take(f"{L}.bundle_dim")
        if bdim not in cands:
            raise HydrateError(t("{path}: bundle_dim {dim} は束ねられる次元 ({dims}) にしてください", path=L, dim=bdim,
                                 dims=", ".join(cands)))
        self.put(f"bundle_dim_{lid}", bdim)
        return tuple(keep) + (bdim,)

    def _line_bundle(self, L: str, lid: str, ds, var: str, keep: tuple) -> None:
        S_ = f"{L}.style"
        self.color(f"bundle_color_{lid}", f"{S_}.color", default="#808080")
        self.put(f"bundle_lw_{lid}", self.num(f"{S_}.linewidth", 0.0, 4.0, default=0.8))
        self.put(f"bundle_alpha_{lid}", self.num(f"{S_}.alpha", 0.05, 1.0, default=0.5))
        self._ls_marker(S_, f"bundle_ls_{lid}", f"bundle_marker_{lid}", f"bundle_msize_{lid}")
        self.put(f"bundle_y2_{lid}", bool(self.take(f"{S_}.secondary_y")))
        self._legend_label(L, f"bundle_label_{lid}_{var}")
        self._transform(L, f"bundle_{lid}")
        self._bundle_summaries(L, lid)

    def _bundle_summaries(self, L: str, lid: str) -> None:
        """統計線 (「統計線 (束の集計を重ねる)」checkbox + 本数 + 統計線ごとの expander)。summaries はリストなので
        写せない項目は extra_unmapped に自分で積む。"""
        summaries = self.take(f"{L}.summaries") or []
        self.put(f"bundle_stats_{lid}", bool(summaries))
        if not summaries:
            self.expect(f"{L}.summaries", [])
            return
        if len(summaries) > 6:
            raise HydrateError(t("{path}: 統計線は 6 本までです", path=f"{L}.summaries"))
        self.put(f"bundle_nstat_{lid}", len(summaries))
        exp = []
        for i, sm in enumerate(summaries):
            Sm = f"{L}.summaries[{i}]"
            stat = sm.get("stat")
            if stat not in _BUNDLE_STAT_LABELS:
                raise HydrateError(t("{path}: 統計量 {value} は {options} のどれかにしてください", path=Sm, value=stat,
                                     options=" / ".join(_BUNDLE_STAT_LABELS)))
            self.put(f"bundle_stat_{lid}_{i}", stat)
            e = C.default_bundle_summary(stat)
            if stat == "percentile":
                e["q_low"] = self._clamp_val(f"{Sm}.q_low", sm.get("q_low"), 0.0, 100.0, 95.0)
                self.put(f"bundle_q_{lid}_{i}", e["q_low"])
            elif stat == "pct_range":
                e["q_low"] = self._clamp_val(f"{Sm}.q_low", sm.get("q_low"), 0.0, 100.0, 5.0)
                e["q_high"] = self._clamp_val(f"{Sm}.q_high", sm.get("q_high"), 0.0, 100.0, 95.0)
                self.put(f"bundle_qlo_{lid}_{i}", e["q_low"])
                self.put(f"bundle_qhi_{lid}_{i}", e["q_high"])
            elif stat == "std_range":
                e["k_std"] = self._clamp_val(f"{Sm}.k_std", sm.get("k_std"), 0.1, 5.0, 1.0)
                self.put(f"bundle_kstd_{lid}_{i}", e["k_std"])
            for k in ("q_low", "q_high", "k_std"):          # その統計量で使わない分位・倍率は画面に無い
                if sm.get(k) is not None and float(sm[k]) != e[k]:
                    self.extra_unmapped.append(f"{Sm}.{k}")
            draw = "lines"
            if stat in ("minmax", "pct_range", "std_range"):
                draw = sm.get("draw") or "lines"
                if draw not in _BUNDLE_DRAW_LABELS:
                    self.note("value_default", f"{Sm}.draw", value="lines")
                    draw = "lines"
                self.put(f"bundle_draw_{lid}_{i}", draw)
            elif sm.get("draw") not in (None, "lines"):
                self.extra_unmapped.append(f"{Sm}.draw")
            e["draw"] = draw
            ss = sm.get("style") or {}
            keys, hx = color_keys(f"bundle_scolor_{lid}_{i}", ss.get("color") or "#000000")
            self.state.update(keys)
            e["style"]["color"] = hx
            if draw != "band":
                e["style"]["linewidth"] = self._clamp_val(f"{Sm}.style.linewidth", ss.get("linewidth"), 0.0, 4.0, 2.0)
                self.put(f"bundle_slw_{lid}_{i}", e["style"]["linewidth"])
                ls = ss.get("linestyle")
                name = _LS_NAMES.get(ls, ls) if ls is not None else "solid"
                if name not in LINESTYLE_LABELS:
                    self.note("value_default", f"{Sm}.style.linestyle", value="solid")
                    name = "solid"
                self.put(f"bundle_sls_{lid}_{i}", name)
                e["style"]["linestyle"] = name
            else:
                for k, d in (("linewidth", 2.0), ("linestyle", "solid")):
                    if ss.get(k) not in (None, d):
                        self.extra_unmapped.append(f"{Sm}.style.{k}")
            if draw != "lines":
                e["style"]["alpha"] = self._clamp_val(f"{Sm}.style.alpha", ss.get("alpha"), 0.05, 1.0, 0.3)
                self.put(f"bundle_salpha_{lid}_{i}", e["style"]["alpha"])
            elif ss.get("alpha") not in (None, 0.3):
                self.extra_unmapped.append(f"{Sm}.style.alpha")
            default_label = mc_render.bundle_stat_default_label(e)
            label = ss.get("label")
            self.put(f"bundle_slabel_{lid}_{i}_{default_label}", str(label) if label else "")
            e["style"]["label"] = str(label) if label else None
            exp.append(e)
        self.expect(f"{L}.summaries", exp)

    def _clamp_val(self, path: str, v: Any, lo: float, hi: float, default: float) -> float:
        """number_input / slider の範囲に収める (None は既定、範囲外は注記)。リストの要素など num() が使えない所で。"""
        if v is None:
            return default
        c = min(max(float(v), lo), hi)
        if c != float(v):
            self.note("clamped", path, value=v, clamped=c)
        return c

    def _stackplot(self, L: str, lid: str, ds, vars_: list) -> None:
        S_ = f"{L}.style"
        self.put(f"sp_alpha_{lid}", self.num(f"{S_}.alpha", 0.0, 1.0, default=0.8))
        base = self.take(f"{S_}.baseline")
        if base not in _STACKPLOT_BASELINE_LABELS:
            self.note("value_default", f"{S_}.baseline", value="zero")
            base = "zero"
        self.put(f"sp_base_{lid}", base)
        self.expect(f"{S_}.baseline", base)
        self.put(f"sp_legend_{lid}", bool(self.take(f"{S_}.show_labels_in_legend")))
        colors = self.take(f"{S_}.colors")
        if isinstance(colors, list) and len(colors) == len(vars_):
            self.put(f"sp_color_use_{lid}", True)
            exp = []
            for i, c in enumerate(colors):
                keys, hx = color_keys(f"sp_color_{lid}_{i}", c)
                self.state.update(keys)
                exp.append(hx)
            self.expect(f"{S_}.colors", exp)
        else:
            self.put(f"sp_color_use_{lid}", False)
            if colors is not None:                          # 変数の数と合わない色は render も無視する
                self.consumed.discard(f"{S_}.colors")
            self.expect(f"{S_}.colors", None)
        self.put(f"sp_y2_{lid}", bool(self.take(f"{S_}.secondary_y")))
        self._transform(L, f"sp_{lid}")

    # --- 集計・散布・heatmap 共通: 軸 ---
    def _xy_axis(self, P: str, mk: str, *, show_log: bool = True, show_y2: bool = False, heatmap: bool = False) -> None:
        """集計・散布・集計 2 次元・heatmap の「軸」(axis_basic_ui: 対数 (heatmap には無い)・反転・左右・範囲の手動指定 (集計は
        第 2 軸も))、「ラベル」(axis_labels_ui: x / y (集計は第 2 軸も)・文字サイズ・体裁)、「目盛」(axis_ticks_ui) に写す。
        1 次元プロットと違い x ラベルの key に次元名は付かない。"""
        A = f"{P}.axis"
        self.flag(f"{A}.log_x", f"logx_{mk}", available=show_log)
        self.flag(f"{A}.log_y", f"logy_{mk}", available=show_log)
        self.put(f"invx_{mk}", bool(self.take(f"{A}.invert_x")))
        self.put(f"invy_{mk}", bool(self.take(f"{A}.invert_y")))
        self.put(f"swapy_{mk}", bool(self.take(f"{A}.swap_y_sides")))
        self._lim_pair(A, "x_lim", "xlim", mk)
        self._lim_pair(A, "y_lim", "ylim", mk)
        labels = [("x_label", f"xlab_{mk}"), ("y_label", f"ylab_{mk}")]
        if show_y2:
            self._lim_pair(A, "y2_lim", "y2lim", mk)
            labels.append(("y2_label", f"y2lab_{mk}"))
        for name, key in labels:
            v = self.take(f"{A}.{name}")
            self.put(key, str(v) if v else "")
            self.expect(f"{A}.{name}", str(v) if v else None)
        self._axis_label_style(A, mk)
        self._axis_ticks(A, mk, x_is_time=False, y_is_time=False, rotation_panel=P if heatmap else None,
                         minor=not heatmap, grid=not heatmap)

    # --- 1 次元プロット (集計) ---
    def _dist_panel(self, P: str, mk: str, ds0, roles: dict) -> None:
        """app.py `_dist_mode_ui` に写す: 描画タイプ (ヒストグラム・ECDF / 箱ひげ・バイオリン、同じパネルに混在不可)・
        箱ひげの向き・レイヤー・軸 (第 2 軸の範囲とラベルも)・凡例・図枠と背景。パネルの時刻は無い (時間は集計する次元)。"""
        if not mc_dataset.nongeo_variables(ds0, roles):
            raise HydrateError(t("{path}: 1 次元プロット (集計) には緯度経度の次元を持たない変数が {dsid} に必要です",
                                 path=P, dsid=self.entries[0]["id"]))
        kinds = {lay.get("kind") for lay in (_get(self.fc, f"{P}.layers") or [])}
        if kinds & {"box", "violin"} and kinds & {"hist", "ecdf"}:
            raise HydrateError(t("{path}: ヒストグラム・ECDF と箱ひげ・バイオリンは同じパネルに描けません", path=P))
        family = "box" if kinds & {"box", "violin"} else "hist"
        self.put(f"dist_family_{mk}", family)
        orient = self.take(f"{P}.box_orientation")
        if family == "box":
            if orient not in ("vertical", "horizontal"):
                self.note("value_default", f"{P}.box_orientation", value="vertical")
                orient = "vertical"
            self.put(f"dist_orient_{mk}", orient)
        else:
            if orient not in (None, "vertical"):             # 向きは箱ひげ・バイオリンにしか無い
                self.consumed.discard(f"{P}.box_orientation")
            orient = "vertical"
        self.expect(f"{P}.box_orientation", orient)
        self._time_label(P, mk, None, None)
        self._layers(P, mk, roles, (), {"plot_type": "dist_1d"}, {}, None,
                     variables_of=lambda ds: mc_dataset.nongeo_variables(ds))
        self._xy_axis(P, mk, show_y2=True)
        self._legend(P, mk)
        self._frame_background(P, mk, ds0, None, None, full_frame=True)

    def _dist_sampling(self, L: str, p: str, ds, var: str) -> None:
        """_dist_sampling_ui: 集計する次元 (変数が 1 次元ならその次元、selectbox 無し)・集計する範囲 (座標を持つ次元だけ)・
        残りの次元の固定値 (_fix_dims_ui)。"""
        dims = [str(d) for d in ds[var].dims]
        agg_dim = self.take(f"{L}.agg_dim")
        if agg_dim is None and len(dims) == 1:
            agg_dim = dims[0]
        if agg_dim not in dims:
            raise HydrateError(t("{path}: agg_dim {dim} は変数 {var} の次元 ({dims}) にしてください", path=L, dim=agg_dim,
                                 var=var, dims=", ".join(dims)))
        if len(dims) > 1:
            self.put(f"{p}_aggdim", agg_dim)
        self.expect(f"{L}.agg_dim", agg_dim)
        rng = self.take(f"{L}.agg_range")
        if agg_dim in ds.coords:
            self.put(f"{p}_aggrng_on", rng is not None)
            if rng is not None:
                self.expect(f"{L}.agg_range", self._drawing_range(p, ds, agg_dim, rng, f"{L}.agg_range"))
        elif rng is not None:                               # 座標の無い次元に範囲は無い
            self.consumed.discard(f"{L}.agg_range")
            self.expect(f"{L}.agg_range", None)
        self.expect(f"{L}.selection", self._fixed_dims(f"{L}.selection", ds, dims, (agg_dim,),
                                                       lambda d: f"{p}_fix_{d}"))

    def _drawing_range(self, p: str, ds, dim: str, rng: Any, path: str) -> list | None:
        """_scatter_drawing_range (select_slider。時刻はラベルの組、数値は値の組。全範囲なら None を返す) に写し、
        画面が返す値を返す。範囲は格子点に丸める (範囲内の点は変わらない)。"""
        try:
            lo, hi = rng[0], rng[1]
        except (TypeError, IndexError, KeyError):
            raise HydrateError(t("{path}: 範囲 {value} は [下限, 上限] の 2 つの値にしてください", path=path, value=rng))
        values = ds[dim].values
        if np.issubdtype(np.asarray(values).dtype, np.datetime64):
            labels, vals = time_labels_and_values(values)
            i0, i1 = self._time_bounds_values(values, lo, hi, path)
            self.put(f"{p}_drange_t_{dim}", (labels[i0], labels[i1]))
            return None if (i0, i1) == (0, len(labels) - 1) else [vals[i0], vals[i1]]
        try:
            vfloats = [float(v) for v in values]
        except (TypeError, ValueError):
            raise HydrateError(t("{path}: {dim} は非数値のため範囲を指定できません", path=path, dim=dim))
        lo_c, hi_c = self._snap_range(vfloats, lo, hi, path)
        self.put(f"{p}_drange_n_{dim}", (lo_c, hi_c))
        return None if (lo_c, hi_c) == (vfloats[0], vfloats[-1]) else [lo_c, hi_c]

    def _fixed_dims(self, path: str, ds, dims: list, skip: tuple, key_of) -> dict:
        """_fix_dims_ui (集計系・heatmap の固定する次元: 時刻は表示文字列、座標は値そのもの (int / float / str)、座標の無い
        次元は index) に写し、画面が返す selection を返す。skip 以外の次元はすべて固定が要る (画面は必ず固定する)。"""
        sel = dict(self.take(path) or {})
        exp: dict = {}
        for d in dims:
            if d in skip:
                continue
            if d not in sel:
                raise HydrateError(t("{path}: 次元 {dim} の固定値が必要です (集計・描画する次元以外は 1 点に固定する)",
                                     path=path, dim=d))
            v = sel.pop(d)
            if d in ds.coords:
                if np.issubdtype(ds[d].dtype, np.datetime64):
                    labels, _vals = time_labels_and_values(ds[d].values)
                    idx, val = time_index(ds, d, v)
                    self.put(key_of(d), labels[idx])
                    exp[d] = val
                else:
                    exp[d] = self._pick_item([x.item() for x in ds[d].values], v, d)
                    self.put(key_of(d), exp[d])
            else:
                try:
                    idx = int(v)
                except (TypeError, ValueError):
                    raise HydrateError(t("{dim} = {value} は座標にありません", dim=d, value=v))
                n = int(ds.sizes[d])
                if not 0 <= idx < n:
                    raise HydrateError(t("{dim} = {value} は座標にありません", dim=d, value=v))
                self.put(key_of(d), idx)
                exp[d] = idx
        for d in sel:                                       # 変数に無い次元の固定値は描画に効かない
            self.consumed.add(f"{path}.{d}")
        return exp

    @staticmethod
    def _pick_item(items: list, value: Any, dim: str) -> Any:
        """_fix_dims_ui の selectbox の選択肢 (座標値そのもの) のうち value に当たる要素。無ければ HydrateError。"""
        if items and isinstance(items[0], (int, float)) and not isinstance(items[0], bool):
            try:
                v = float(value)
            except (TypeError, ValueError):
                raise HydrateError(t("{dim} = {value} は座標にありません", dim=dim, value=value))
            for it in items:
                if abs(float(it) - v) <= 1e-9 * max(1.0, abs(v)):
                    return it
        else:
            texts = [str(it) for it in items]
            if str(value) in texts:
                return items[texts.index(str(value))]
        raise HydrateError(t("{dim} = {value} は座標にありません", dim=dim, value=value))

    def _hist(self, L: str, lid: str, ds, var: str, keep: tuple) -> None:
        S_ = f"{L}.style"
        bins, rng = self.take(f"{S_}.bins"), self.take(f"{S_}.range")
        if isinstance(bins, list):
            edges = sorted({float(b) for b in bins})
            if len(edges) < 2:
                raise HydrateError(t("{path}: ビン境界 {value} は 2 つ以上の値にしてください", path=f"{S_}.bins", value=bins))
            if edges != [float(b) for b in bins]:
                self.note("levels_sorted", f"{S_}.bins")
            self.put(f"hist_bineq_{lid}", False)
            self.put(f"hist_binedges_{lid}", ", ".join(_num_text(e) for e in edges))
            self.expect(f"{S_}.bins", edges)
            if rng is not None:                             # 境界指定では範囲は使われない (画面にも無い)
                self.consumed.discard(f"{S_}.range")
                self.expect(f"{S_}.range", None)
        else:
            self.put(f"hist_bineq_{lid}", True)
            self.put(f"hist_rangeon_{lid}", rng is not None)
            if rng is not None:
                try:
                    lo, hi = float(rng[0]), float(rng[1])
                except (TypeError, ValueError, IndexError, KeyError):
                    raise HydrateError(t("{path}: 範囲 {value} は [下限, 上限] の 2 つの値にしてください", path=f"{S_}.range",
                                         value=rng))
                self.put(f"hist_rmin_{lid}", lo)
                self.put(f"hist_rmax_{lid}", hi)
                self.expect(f"{S_}.range", [lo, hi])
            self.put(f"hist_nbin_{lid}", self.num(f"{S_}.bins", 2, 200, as_int=True, default=20))
            self.expect(f"{S_}.bins", self.state[f"hist_nbin_{lid}"])
        density = bool(self.take(f"{S_}.density"))
        self.put(f"hist_den_{lid}", "density" if density else "count")
        self.expect(f"{S_}.density", density)
        self.put(f"hist_cum_{lid}", bool(self.take(f"{S_}.cumulative")))
        ht = self.take(f"{S_}.histtype")
        if ht not in _HISTTYPE_LABELS:
            self.note("value_default", f"{S_}.histtype", value="bar")
            ht = "bar"
        self.put(f"hist_httype_{lid}", ht)
        self.expect(f"{S_}.histtype", ht)
        orient = self.take(f"{S_}.orientation")
        if orient not in ("vertical", "horizontal"):
            self.note("value_default", f"{S_}.orientation", value="vertical")
            orient = "vertical"
        self.put(f"hist_orient_{lid}", orient)
        self.expect(f"{S_}.orientation", orient)
        rw = self.take(f"{S_}.rwidth")
        if ht == "bar":
            self.put(f"hist_rw_manual_{lid}", rw is not None)
            if rw is not None:
                self.put(f"hist_rw_{lid}", self.num(f"{S_}.rwidth", 0.1, 1.0))
        elif rw is not None:                                # 棒の幅は「塗り (bar)」のときだけ画面に出る
            self.consumed.discard(f"{S_}.rwidth")
            self.expect(f"{S_}.rwidth", None)
        color = self.take(f"{S_}.color")
        self.put(f"hist_autocol_{lid}", color is None)
        if color is not None:
            self.color(f"hist_col_{lid}", f"{S_}.color")
        self.put(f"hist_alpha_{lid}", self.num(f"{S_}.alpha", 0.0, 1.0, default=0.7))
        self._edge(S_, "edge_linewidth", "edge_color", f"hist_edge_{lid}", f"hist_ecol_{lid}", f"hist_elw_{lid}",
                   0.1, 3.0, "#000000")
        self._legend_label(L, f"hist_label_{lid}_{var}")
        self._transform(L, f"hist_{lid}")

    def _ecdf(self, L: str, lid: str, ds, var: str, keep: tuple) -> None:
        S_ = f"{L}.style"
        self.put(f"ecdf_comp_{lid}", bool(self.take(f"{S_}.complementary")))
        color = self.take(f"{S_}.color")
        self.put(f"ecdf_autocol_{lid}", color is None)
        if color is not None:
            self.color(f"ecdf_col_{lid}", f"{S_}.color")
        self.put(f"ecdf_lw_{lid}", self.num(f"{S_}.linewidth", 0.5, 4.0, default=1.5))
        if not self.linestyle(f"ecdf_ls_{lid}", f"{S_}.linestyle", LINESTYLE_LABELS):
            self.note("value_default", f"{S_}.linestyle", value="solid")
            self.put(f"ecdf_ls_{lid}", "solid")
            self.expect(f"{S_}.linestyle", "solid")
        self.put(f"ecdf_y2_{lid}", bool(self.take(f"{S_}.secondary_y")))
        self._legend_label(L, f"ecdf_label_{lid}_{var}")
        self._transform(L, f"ecdf_{lid}")

    def _series_label(self, L: str, key: str) -> None:
        """箱ひげ・バイオリンの「系列名 (x 目盛に表示)」(既定 = 変数名。空欄 = None = 変数名)。"""
        label = self.take(f"{L}.style.label")
        self.put(key, str(label) if label else "")
        self.expect(f"{L}.style.label", str(label) if label else None)

    def _detail_color(self, key: str, path: str, default: str) -> None:
        """「体裁の詳細」の色: 組になる太さだけが指定されていて色が None なら、画面の初期値で開く (注記)。"""
        if _get(self.fc, path) is None:
            self.note("value_default", path, value=default)
        self.color(key, path, default=default)

    def _detail_width(self, key: str, path: str, lo: float, hi: float, default: float) -> None:
        if _get(self.fc, path) is None:
            self.note("value_default", path, value=f"{default:g}")
        self.put(key, self.num(path, lo, hi, default=default))
        self.expect(path, self.state[key])

    def _strip_points(self, S_: str, prefix: str, lid: str) -> None:
        """「元データの点を重ねる (strip)」checkbox + 散らし幅・大きさ・色・透明度 (box / violin 共通)。"""
        show = bool(self.take(f"{S_}.show_points"))
        self.put(f"{prefix}_strip_{lid}", show)
        if show:
            self.put(f"{prefix}_ptj_{lid}", self.num(f"{S_}.point_jitter", 0.0, 0.4, default=0.2))
            self.put(f"{prefix}_ptsz_{lid}", self.num(f"{S_}.point_size", 1.0, 80.0, default=6.0))
            self.color(f"{prefix}_ptc_{lid}", f"{S_}.point_color", default="#555555")
            self.put(f"{prefix}_pta_{lid}", self.num(f"{S_}.point_alpha", 0.05, 1.0, default=0.4))
            return
        for k, d in (("point_jitter", 0.2), ("point_size", 6.0), ("point_color", "#555555"), ("point_alpha", 0.4)):
            if _get(self.fc, f"{S_}.{k}") != d:              # 点を重ねないと画面に無い → 写せない項目
                self.expect(f"{S_}.{k}", d)

    def _box(self, L: str, lid: str, ds, var: str, keep: tuple) -> None:
        S_ = f"{L}.style"
        self._series_label(L, f"box_label_{lid}_{var}")
        self.put(f"box_leg_{lid}", bool(self.take(f"{S_}.in_legend")))
        self.put(f"box_w_{lid}", self.num(f"{S_}.width", 0.1, 1.0, default=0.5))
        whis = self.take(f"{S_}.whis")
        if isinstance(whis, (list, tuple)):
            if len(whis) != 2:
                raise HydrateError(t("{path}: 範囲 {value} は [下限, 上限] の 2 つの値にしてください", path=f"{S_}.whis",
                                     value=whis))
            self.put(f"box_whismode_{lid}", "percentile")
            lo = self._clamp_val(f"{S_}.whis", whis[0], 0.0, 50.0, 5.0)
            hi = self._clamp_val(f"{S_}.whis", whis[1], 50.0, 100.0, 95.0)
            self.put(f"box_whis_lo_{lid}", lo)
            self.put(f"box_whis_hi_{lid}", hi)
            self.expect(f"{S_}.whis", [lo, hi])
        else:
            self.put(f"box_whismode_{lid}", "iqr")
            self.put(f"box_whis_{lid}", self.num(f"{S_}.whis", 0.0, 10.0, default=1.5))
            self.expect(f"{S_}.whis", self.state[f"box_whis_{lid}"])
        self.put(f"box_notch_{lid}", bool(self.take(f"{S_}.notch")))
        showfliers = bool(self.take(f"{S_}.showfliers"))
        self.put(f"box_fliers_{lid}", showfliers)
        showcaps = bool(self.take(f"{S_}.showcaps"))
        self.put(f"box_caps_{lid}", showcaps)
        capw = self.take(f"{S_}.capwidths")
        if showcaps:
            self.put(f"box_capw_on_{lid}", capw is not None)
            if capw is not None:
                self.put(f"box_capw_{lid}", self.num(f"{S_}.capwidths", 0.05, 1.0))
        elif capw is not None:                              # キャップが無いと幅は画面に出ない
            self.consumed.discard(f"{S_}.capwidths")
            self.expect(f"{S_}.capwidths", None)
        self.put(f"box_showbox_{lid}", bool(self.take(f"{S_}.showbox")))
        showmeans = bool(self.take(f"{S_}.showmeans"))
        self.put(f"box_means_{lid}", showmeans)
        meanline = bool(self.take(f"{S_}.meanline"))
        if showmeans:
            self.put(f"box_meanline_{lid}", meanline)
        elif meanline:
            self.consumed.discard(f"{S_}.meanline")
            self.expect(f"{S_}.meanline", False)
            meanline = False
        fill = self.take(f"{S_}.fill_color")
        self.put(f"box_fill_{lid}", fill is not None)
        if fill is not None:
            self.color(f"box_fillcol_{lid}", f"{S_}.fill_color")
        self._strip_points(S_, "box", lid)
        # 体裁の詳細 (色と太さは組で画面に出る。片方だけ指定なら残りは画面の初期値、注記)
        lc, lw = _get(self.fc, f"{S_}.line_color"), _get(self.fc, f"{S_}.line_width")
        self.put(f"box_lp_on_{lid}", lc is not None or lw is not None)
        if lc is not None or lw is not None:
            self._detail_color(f"box_lc_{lid}", f"{S_}.line_color", "#000000")
            self._detail_width(f"box_lw_{lid}", f"{S_}.line_width", 0.5, 4.0, 1.0)
        mc, mw = _get(self.fc, f"{S_}.median_color"), _get(self.fc, f"{S_}.median_width")
        self.put(f"box_mp_on_{lid}", mc is not None or mw is not None)
        if mc is not None or mw is not None:
            self._detail_color(f"box_mc_{lid}", f"{S_}.median_color", "#d62728")
            self._detail_width(f"box_mw_{lid}", f"{S_}.median_width", 0.5, 4.0, 1.5)
        meanc, meanw = _get(self.fc, f"{S_}.mean_color"), _get(self.fc, f"{S_}.mean_width")
        if showmeans:
            on = meanc is not None or (meanline and meanw is not None)
            self.put(f"box_meanc_on_{lid}", on)
            if on:
                self._detail_color(f"box_meanc_{lid}", f"{S_}.mean_color", "#2ca02c")
                if meanline:
                    self._detail_width(f"box_meanw_{lid}", f"{S_}.mean_width", 0.5, 4.0, 1.5)
            if not (on and meanline) and meanw is not None:   # 平均線でないと太さは画面に出ない
                self.expect(f"{S_}.mean_width", None)
        else:
            for k in ("mean_color", "mean_width"):
                if _get(self.fc, f"{S_}.{k}") is not None:
                    self.expect(f"{S_}.{k}", None)
        fm, fs, fcol = (_get(self.fc, f"{S_}.flier_marker"), _get(self.fc, f"{S_}.flier_size"),
                        _get(self.fc, f"{S_}.flier_color"))
        if showfliers:
            on = fm is not None or fs is not None or fcol is not None
            self.put(f"box_fp_on_{lid}", on)
            if on:
                marker = self.take(f"{S_}.flier_marker")
                if marker not in _SCATTER_MARKER_LABELS:
                    self.note("value_default", f"{S_}.flier_marker", value="o")
                    marker = "o"
                self.put(f"box_fmark_{lid}", marker)
                self.expect(f"{S_}.flier_marker", marker)
                self._detail_width(f"box_fsize_{lid}", f"{S_}.flier_size", 1.0, 15.0, 6.0)
                self._detail_color(f"box_fcol_{lid}", f"{S_}.flier_color", "#555555")
        else:
            for k in ("flier_marker", "flier_size", "flier_color"):
                if _get(self.fc, f"{S_}.{k}") is not None:
                    self.expect(f"{S_}.{k}", None)
        self._transform(L, f"box_{lid}")

    def _violin(self, L: str, lid: str, ds, var: str, keep: tuple) -> None:
        S_ = f"{L}.style"
        self._series_label(L, f"vio_label_{lid}_{var}")
        self.put(f"vio_leg_{lid}", bool(self.take(f"{S_}.in_legend")))
        self.put(f"vio_w_{lid}", self.num(f"{S_}.width", 0.1, 1.0, default=0.7))
        self.put(f"vio_med_{lid}", bool(self.take(f"{S_}.showmedians")))
        self.put(f"vio_mean_{lid}", bool(self.take(f"{S_}.showmeans")))
        self.put(f"vio_ext_{lid}", bool(self.take(f"{S_}.showextrema")))
        q = self.take(f"{S_}.quantiles")
        self.put(f"vio_q_on_{lid}", q is not None)
        if q is not None:
            try:
                qs = sorted({float(x) for x in q})
            except (TypeError, ValueError):
                raise HydrateError(t("{path}: 分位数 {value} は 0〜1 の数値にしてください", path=f"{S_}.quantiles", value=q))
            if not qs or any(not 0.0 <= x <= 1.0 for x in qs):
                raise HydrateError(t("{path}: 分位数 {value} は 0〜1 の数値にしてください", path=f"{S_}.quantiles", value=q))
            if qs != [float(x) for x in q]:
                self.note("levels_sorted", f"{S_}.quantiles")
            self.put(f"vio_q_{lid}", ", ".join(_num_text(x) for x in qs))
            self.expect(f"{S_}.quantiles", qs)
        bw = self.take(f"{S_}.bw_method")
        if bw is None or bw == "scott":
            self.put(f"vio_bwmode_{lid}", "scott")
            self.expect(f"{S_}.bw_method", None)
        elif bw == "silverman":
            self.put(f"vio_bwmode_{lid}", "silverman")
        else:
            try:
                float(bw)
            except (TypeError, ValueError):
                raise HydrateError(t("{path}: KDE バンド幅 {value} は null / silverman / 数値にしてください",
                                     path=f"{S_}.bw_method", value=bw))
            self.put(f"vio_bwmode_{lid}", "value")
            self.put(f"vio_bw_{lid}", self.num(f"{S_}.bw_method", 0.01, 2.0))
            self.expect(f"{S_}.bw_method", self.state[f"vio_bw_{lid}"])
        self.put(f"vio_pts_{lid}", self.num(f"{S_}.points", 20, 1000, as_int=True, default=100))
        self.expect(f"{S_}.points", self.state[f"vio_pts_{lid}"])
        side = self.take(f"{S_}.side")
        if side not in _SIDE_LABELS:
            self.note("value_default", f"{S_}.side", value="both")
            side = "both"
        self.put(f"vio_side_{lid}", side)
        self.expect(f"{S_}.side", side)
        color = self.take(f"{S_}.color")
        self.put(f"vio_autocol_{lid}", color is None)
        if color is not None:
            self.color(f"vio_col_{lid}", f"{S_}.color")
        self.put(f"vio_alpha_{lid}", self.num(f"{S_}.alpha", 0.0, 1.0, default=0.5))
        self._strip_points(S_, "vio", lid)
        self._transform(L, f"vio_{lid}")

    # --- 2 次元プロット (散布図・バブル) ---
    def _scatter_panel(self, P: str, mk: str, ds0, roles: dict) -> None:
        """app.py `_scatter_mode_ui` (描画タイプ = 散布図・バブル) に写す: x / y / z の変数 (パネル側)・レイヤー・軸・凡例・
        図枠と背景。時刻の選択は無い (描画する次元に沿って散布)。"""
        variables = [str(v) for v in ds0.data_vars if mc_dataset.is_plottable_variable(ds0[v])]
        if not variables:
            raise HydrateError(t("{path}: 2 次元プロット (散布図) には数値の変数が {dsid} に必要です", path=P,
                                 dsid=self.entries[0]["id"]))
        self.put(f"draw2d_{mk}", "scatter_bubble")
        x_var, y_var, z_var = (self.take(f"{P}.x_variable"), self.take(f"{P}.y_variable"),
                               self.take(f"{P}.z_variable"))
        for name, v in (("x_variable", x_var), ("y_variable", y_var)):
            if v not in variables:
                raise HydrateError(t("{path}: {name} = {var} は {dsid} で選べる変数 ({vars}) にありません", path=P, name=name,
                                     var=v, dsid=self.entries[0]["id"], vars=", ".join(variables)))
        if z_var is not None and z_var not in variables:
            raise HydrateError(t("{path}: {name} = {var} は {dsid} で選べる変数 ({vars}) にありません", path=P,
                                 name="z_variable", var=z_var, dsid=self.entries[0]["id"], vars=", ".join(variables)))
        self.put(f"panel_xvar_{mk}", x_var)
        self.put(f"panel_yvar_{mk}", y_var)
        self.put(f"panel_zvar_{mk}", z_var if z_var is not None else _NONE_OPTION)
        self.expect(f"{P}.z_variable", z_var)
        self._time_label(P, mk, None, None)
        self._layers(P, mk, roles, (), {"plot_type": "scatter_2d", "x_variable": x_var, "y_variable": y_var,
                                         "z_variable": z_var}, {}, None,
                     variables_of=lambda ds: [str(v) for v in ds.data_vars if mc_dataset.is_plottable_variable(ds[v])])
        self._xy_axis(P, mk)
        self._legend(P, mk)
        self._frame_background(P, mk, ds0, None, None, full_frame=True)

    def _xy_vars(self, L: str, ds, dsid: str, stub: dict, with_z: bool = False) -> tuple:
        """パネルの x / y (/ z) の変数がレイヤーの dataset にあること (scatter / bubble / hist2d / hexbin の _agg_xy_vars)。"""
        names = [stub["x_variable"], stub["y_variable"]] + ([stub.get("z_variable")] if with_z else [])
        if with_z and names[2] is None:
            raise HydrateError(t("{path}: バブルチャートにはパネルの z_variable が必要です", path=L))
        if any(v not in ds.data_vars for v in names):
            raise HydrateError(t("{path}: {dsid} には変数 {x_var} または {y_var} がありません", path=L, dsid=dsid,
                                 x_var=names[0], y_var=" / ".join(str(v) for v in names[1:])))
        return tuple(names)

    def _drawing_dim(self, L: str, prefix: str, lid: str, ds, dim_lists: list) -> str:
        """散布・バブルの「描画する次元」(x / y (/ z) に共通の座標を持つ次元、key `{prefix}_drawing_dim_{lid}`) と範囲
        (_scatter_drawing_range、key の接頭辞 `{prefix}_{lid}`)。"""
        common = [d for d in dim_lists[0] if all(d in other for other in dim_lists[1:])]
        if not common:
            raise HydrateError(t("{path}: x / y (/ z) の変数に共通の座標次元がありません", path=L))
        ddim = self.take(f"{L}.drawing_dim")
        if ddim not in common:
            raise HydrateError(t("{path}: drawing_dim {dim} は x / y (/ z) に共通の座標次元 ({dims}) にしてください", path=L,
                                 dim=ddim, dims=", ".join(common)))
        self.put(f"{prefix}_drawing_dim_{lid}", ddim)
        rng = self.take(f"{L}.drawing_range")
        self.expect(f"{L}.drawing_range",
                    None if rng is None else self._drawing_range(f"{prefix}_{lid}", ds, ddim, rng, f"{L}.drawing_range"))
        return ddim

    def _scatter_fixed(self, path: str, p: str, ds, dims: list, ddim: str) -> dict:
        """_scatter_fixed_picker (座標を持つ次元のうち描画する次元以外を 1 点に固定。時刻は index、他は dim_choices の値)
        に写し、画面が返す dict を返す。"""
        sel = dict(self.take(path) or {})
        exp: dict = {}
        for d in dims:
            if d == ddim:
                continue
            if d not in sel:
                raise HydrateError(t("{path}: 次元 {dim} の固定値が必要です (集計・描画する次元以外は 1 点に固定する)",
                                     path=path, dim=d))
            v = sel.pop(d)
            if np.issubdtype(ds[d].dtype, np.datetime64):
                idx, val = time_index(ds, d, v)
                self.put(f"{p}_fixt_{d}", idx)
                exp[d] = val
            else:
                exp[d] = dim_choice(ds, d, v)
                self.put(f"{p}_fix_{d}", exp[d])
        for d in sel:
            if d in ds.dims:                                # 座標の無い次元の固定値は画面に無い (render は使う)
                self.extra_unmapped.append(f"{path}.{d}")
            else:
                self.consumed.add(f"{path}.{d}")
        return exp

    def _xy_errorbar(self, S_: str, prefix: str, lid: str, ds, dsid: str) -> None:
        """「エラーバー」expander (x / y の誤差の変数、どちらかがあれば色・太さ・キャップ幅)。"""
        E = f"{S_}.errorbar"
        cands = self._variables_of(ds)
        ex, ey = self.take(f"{E}.x_variable"), self.take(f"{E}.y_variable")
        for v in (ex, ey):
            if v is not None and v not in cands:
                raise HydrateError(t("{path}: エラーバーの変数 {var} は {dsid} の変数にありません", path=E, var=v, dsid=dsid))
        self.put(f"{prefix}_ebx_{lid}", ex if ex is not None else _NONE_OPTION)
        self.put(f"{prefix}_eby_{lid}", ey if ey is not None else _NONE_OPTION)
        if ex is not None or ey is not None:
            self.color(f"{prefix}_ebc_{lid}", f"{E}.color", default="#000000")
            self.put(f"{prefix}_ebw_{lid}", self.num(f"{E}.linewidth", 0.2, 3.0, default=1.0))
            self.expect(f"{E}.linewidth", self.state[f"{prefix}_ebw_{lid}"])
            self.put(f"{prefix}_ebcap_{lid}", self.num(f"{E}.capsize", 0.0, 10.0, default=3.0))
            self.expect(f"{E}.capsize", self.state[f"{prefix}_ebcap_{lid}"])
            return
        for k, d in (("color", "#000000"), ("linewidth", 1.0), ("capsize", 3.0)):
            if _get(self.fc, f"{E}.{k}") != d:
                self.expect(f"{E}.{k}", d)

    def _xy_transform(self, S_: str, prefix: str, lid: str, axes: str) -> None:
        """「値の変換 (x/y (/z) 独立)」expander (`{prefix}_xsc_` / `_xoff_` …)。"""
        for ax in axes:
            sc = self.take(f"{S_}.{ax}_value_scale")
            self.put(f"{prefix}_{ax}sc_{lid}", float(sc) if sc is not None else 1.0)
            self.expect(f"{S_}.{ax}_value_scale", self.state[f"{prefix}_{ax}sc_{lid}"])
            off = self.take(f"{S_}.{ax}_value_offset")
            self.put(f"{prefix}_{ax}off_{lid}", float(off) if off is not None else 0.0)
            self.expect(f"{S_}.{ax}_value_offset", self.state[f"{prefix}_{ax}off_{lid}"])

    def _scatter(self, L: str, lid: str, ds, dsid: str, stub: dict) -> None:
        x_var, y_var = self._xy_vars(L, ds, dsid, stub)
        x_dims = [str(d) for d in ds[x_var].dims if d in ds.coords]
        y_dims = [str(d) for d in ds[y_var].dims if d in ds.coords]
        ddim = self._drawing_dim(L, "sc", lid, ds, [x_dims, y_dims])
        self.expect(f"{L}.x_fixed", self._scatter_fixed(f"{L}.x_fixed", f"sc_x_{lid}", ds, x_dims, ddim))
        self.expect(f"{L}.y_fixed", self._scatter_fixed(f"{L}.y_fixed", f"sc_y_{lid}", ds, y_dims, ddim))
        S_ = f"{L}.style"
        self.color(f"sc_color_{lid}", f"{S_}.color", default="#1f77b4")
        self.put(f"sc_alpha_{lid}", self.num(f"{S_}.alpha", 0.0, 1.0, default=0.7))
        self._scatter_marker(S_, f"sc_marker_{lid}")
        self.put(f"sc_size_{lid}", self.num(f"{S_}.size", 1.0, 200.0, default=20.0))
        self._edge(S_, "edge_linewidth", "edge_color", f"sc_edge_{lid}", f"sc_edge_color_{lid}", f"sc_edge_lw_{lid}",
                   0.1, 2.0, "#000000")
        label = self.take(f"{S_}.label")
        self.put(f"sc_label_{lid}", str(label) if label else "")
        self.expect(f"{S_}.label", str(label) if label else None)
        self._xy_errorbar(S_, "sc", lid, ds, dsid)
        self._xy_transform(S_, "sc", lid, "xy")

    def _scatter_marker(self, S_: str, key: str) -> None:
        marker = self.take(f"{S_}.marker")
        if marker not in _SCATTER_MARKER_LABELS:
            self.note("value_default", f"{S_}.marker", value="o")
            marker = "o"
        self.put(key, marker)
        self.expect(f"{S_}.marker", marker)

    def _bubble(self, L: str, lid: str, ds, dsid: str, stub: dict) -> None:
        x_var, y_var, z_var = self._xy_vars(L, ds, dsid, stub, with_z=True)
        dims = [[str(d) for d in ds[v].dims if d in ds.coords] for v in (x_var, y_var, z_var)]
        ddim = self._drawing_dim(L, "bb", lid, ds, dims)
        for name, p, dl in (("x_fixed", f"bb_x_{lid}", dims[0]), ("y_fixed", f"bb_y_{lid}", dims[1]),
                            ("z_fixed", f"bb_z_{lid}", dims[2])):
            self.expect(f"{L}.{name}", self._scatter_fixed(f"{L}.{name}", p, ds, dl, ddim))
        S_ = f"{L}.style"
        self._scatter_marker(S_, f"bb_marker_{lid}")
        self.put(f"bb_smin_{lid}", self.num(f"{S_}.size_min", 1.0, 2000.0, default=10.0))
        self.put(f"bb_smax_{lid}", self.num(f"{S_}.size_max", 1.0, 5000.0, default=200.0))
        self._edge(S_, "edge_linewidth", "edge_color", f"bb_edge_{lid}", f"bb_ecolor_{lid}", f"bb_elw_{lid}",
                   0.1, 2.0, "#000000")
        use_cmap = bool(self.take(f"{S_}.use_cmap"))
        self.put(f"bb_usecmap_{lid}", use_cmap)
        self._color_or_cmap(S_, f"bb_{lid}", f"bb_color_{lid}", use_cmap, "#1f77b4", z_var)
        self.put(f"bb_alpha_{lid}", self.num(f"{S_}.alpha", 0.0, 1.0, default=0.6))
        label = self.take(f"{S_}.label")
        self.put(f"bb_label_{lid}", str(label) if label else "")
        self.expect(f"{S_}.label", str(label) if label else None)
        self._xy_errorbar(S_, "bb", lid, ds, dsid)
        self._xy_transform(S_, "bb", lid, "xyz")

    # --- 2 次元プロット (集計: hist2d / hexbin) ---
    def _agg_panel(self, P: str, mk: str, ds0, roles: dict) -> None:
        """app.py `_agg_mode_ui` に写す: x / y の変数 (緯度経度の次元を持たない変数)・レイヤー・軸・図枠と背景。凡例は無い。"""
        nongeo = mc_dataset.nongeo_variables(ds0, roles)
        if not nongeo:
            raise HydrateError(t("{path}: 2 次元プロット (集計) には緯度経度の次元を持たない変数が {dsid} に必要です",
                                 path=P, dsid=self.entries[0]["id"]))
        x_var, y_var = self.take(f"{P}.x_variable"), self.take(f"{P}.y_variable")
        for name, v in (("x_variable", x_var), ("y_variable", y_var)):
            if v not in nongeo:
                raise HydrateError(t("{path}: {name} = {var} は {dsid} で選べる変数 ({vars}) にありません", path=P, name=name,
                                     var=v, dsid=self.entries[0]["id"], vars=", ".join(nongeo)))
        self.put(f"panel_xvar_{mk}", x_var)
        self.put(f"panel_yvar_{mk}", y_var)
        self._time_label(P, mk, None, None)
        self._layers(P, mk, roles, (), {"plot_type": "agg_2d", "x_variable": x_var, "y_variable": y_var}, {}, None,
                     variables_of=lambda ds: mc_dataset.nongeo_variables(ds))
        self._xy_axis(P, mk)
        self._frame_background(P, mk, ds0, None, None, full_frame=True)

    def _agg_fixed(self, L: str, p: str, ds, x_var: str, y_var: str) -> None:
        """_agg_fixed_ui: x / y で共通でない次元を固定する (共通の次元は全部集計)。共通でない次元が無い側は画面に無い。"""
        common = set(ds[x_var].dims) & set(ds[y_var].dims)
        for name, var, side in (("x_fixed", x_var, "x"), ("y_fixed", y_var, "y")):
            dims = [str(d) for d in ds[var].dims]
            if [d for d in dims if d not in common]:
                self.expect(f"{L}.{name}", self._fixed_dims(f"{L}.{name}", ds, dims, tuple(common),
                                                             lambda d, side=side: f"{p}_{side}_fix_{d}"))
            elif _get(self.fc, f"{L}.{name}"):
                self.expect(f"{L}.{name}", {})

    def _agg_log(self, S_: str, p: str, log_key: str) -> None:
        """度数・点数の対数スケール checkbox (色の離散化と排他: 離散化していると画面に無い)。_cmap_section の後に呼ぶ。"""
        log = bool(self.take(f"{S_}.log_counts"))
        if self.state[f"disc_{p}"]:
            if log:
                self.consumed.discard(f"{S_}.log_counts")
                self.expect(f"{S_}.log_counts", False)
            return
        self.put(log_key, log)

    def _hist2d(self, L: str, lid: str, ds, dsid: str, stub: dict) -> None:
        x_var, y_var = self._xy_vars(L, ds, dsid, stub)
        p = f"h2d_{lid}"
        self._agg_fixed(L, p, ds, x_var, y_var)
        S_ = f"{L}.style"
        for name, key in (("bins_x", f"h2d_bx_{lid}"), ("bins_y", f"h2d_by_{lid}")):
            self.put(key, self.num(f"{S_}.{name}", 2, 200, as_int=True, default=20))
            self.expect(f"{S_}.{name}", self.state[key])
        rx, ry = self.take(f"{S_}.range_x"), self.take(f"{S_}.range_y")
        if rx is not None and ry is not None:
            try:
                vals = [float(rx[0]), float(rx[1]), float(ry[0]), float(ry[1])]
            except (TypeError, ValueError, IndexError, KeyError):
                raise HydrateError(t("{path}: 範囲 {value} は [下限, 上限] の 2 つの値にしてください", path=f"{S_}.range_x",
                                     value=[rx, ry]))
            self.put(f"h2d_rng_{lid}", True)
            for key, v in zip(("rx0", "rx1", "ry0", "ry1"), vals):
                self.put(f"h2d_{key}_{lid}", v)
            self.expect(f"{S_}.range_x", vals[:2])
            self.expect(f"{S_}.range_y", vals[2:])
        else:
            self.put(f"h2d_rng_{lid}", False)
            for name, v in (("range_x", rx), ("range_y", ry)):   # 片方だけは画面で表せない
                if v is not None:
                    self.consumed.discard(f"{S_}.{name}")
                    self.expect(f"{S_}.{name}", None)
        density = bool(self.take(f"{S_}.density"))
        self.put(f"h2d_den_{lid}", "density" if density else "count")
        self.expect(f"{S_}.density", density)
        self.put(f"h2d_hz_{lid}", bool(self.take(f"{S_}.hide_zeros")))
        self._cmap_section(S_, p)
        self._agg_log(S_, p, f"h2d_log_{lid}")
        self._edge(S_, "edge_width", "edge_color", f"h2d_edge_{lid}", f"h2d_ec_{lid}", f"h2d_ew_{lid}", 0.1, 2.0,
                   "#000000")
        self.colorbar(f"{S_}.colorbar", p, None)
        self._xy_transform(S_, "h2d", lid, "xy")

    def _hexbin(self, L: str, lid: str, ds, dsid: str, stub: dict) -> None:
        x_var, y_var = self._xy_vars(L, ds, dsid, stub)
        p = f"hx_{lid}"
        self._agg_fixed(L, p, ds, x_var, y_var)
        for k in ("drawing_dim", "drawing_range"):          # 旧 (散布) 方式は画面に無い
            if _get(self.fc, f"{L}.{k}") is not None:
                self.expect(f"{L}.{k}", None)
        S_ = f"{L}.style"
        self.put(f"hx_grid_{lid}", self.num(f"{S_}.gridsize", 5, 60, as_int=True, default=20))
        self.expect(f"{S_}.gridsize", self.state[f"hx_grid_{lid}"])
        mincnt = self.take(f"{S_}.mincnt")
        self.put(f"hx_showempty_{lid}", mincnt is None)
        if mincnt is not None:
            self.put(f"hx_mincnt_{lid}", self.num(f"{S_}.mincnt", 1, 50, as_int=True))
            self.expect(f"{S_}.mincnt", self.state[f"hx_mincnt_{lid}"])
        self._cmap_section(S_, p)
        self._agg_log(S_, p, f"hx_log_{lid}")
        self._edge(S_, "edge_width", "edge_color", f"hx_edge_{lid}", f"hx_ec_{lid}", f"hx_ew_{lid}", 0.1, 2.0,
                   "#000000")
        self.colorbar(f"{S_}.colorbar", p, None)
        self._xy_transform(S_, "hx", lid, "xy")

    # --- categorical heatmap (散布モードの「描画タイプ」) ---
    def _heatmap_panel(self, P: str, mk: str, ds0, roles: dict) -> None:
        """app.py `_build_heatmap_panel` に写す: データセット・変数・x / y の次元・残りの次元の固定値・カラーマップ・レベル・
        extend・ゼロ近傍を白に・正方形セル・セルの注記・カラーバー・値の変換・マスクアウト、軸・ラベル・目盛・図枠と背景。
        origin は画面では upper 固定 (行の向きは「縦軸を反転」)。"""
        self.put(f"draw2d_{mk}", "heatmap")
        dsid = self.take(f"{P}.dataset_id") or self.entries[0]["id"]
        if dsid not in self.datasets:
            raise HydrateError(t("dataset_id {dsid} は datasets にありません", dsid=dsid))
        if len(self.datasets) > 1:
            self.put(f"hm_ds_{mk}", dsid)
        self.expect(f"{P}.dataset_id", dsid)
        ds = self.datasets[dsid]
        ds_roles = mc_dataset.detect_coord_roles(ds)
        if ds_roles.get("lat") and ds_roles.get("lon"):
            raise HydrateError(t("{path}: categorical heatmap は緯度経度データ ({dsid}) には使えません (水平面図の塗りつぶしを使う)",
                                 path=P, dsid=dsid))
        geographic = {ds_roles.get("lat"), ds_roles.get("lon")} - {None}
        candidates = [str(n) for n, v in ds.data_vars.items()
                      if len([d for d in v.dims if d not in geographic]) >= 2]
        var = self.take(f"{P}.variable")
        if var not in candidates:
            raise HydrateError(t("{path}: 変数 {var} は {dsid} の 2 次元 (行列) にできる変数 ({vars}) にありません", path=P,
                                 var=var, dsid=dsid, vars=", ".join(candidates)))
        self.put(f"hm_var_{mk}", var)
        dims = [str(d) for d in ds[var].dims if d not in geographic]
        x_dim, y_dim = self.take(f"{P}.x_dim"), self.take(f"{P}.y_dim")
        if x_dim not in dims or y_dim not in dims or x_dim == y_dim:
            raise HydrateError(t("{path}: x_dim / y_dim ({x}, {y}) は変数 {var} の異なる 2 つの次元 ({dims}) にしてください",
                                 path=P, x=x_dim, y=y_dim, var=var, dims=", ".join(dims)))
        self.put(f"hm_xdim_{mk}", x_dim)
        self.put(f"hm_ydim_{mk}", y_dim)
        self.expect(f"{P}.selection", self._fixed_dims(f"{P}.selection", ds, [str(d) for d in ds[var].dims],
                                                       (x_dim, y_dim), lambda d: f"hm_fix_{mk}_{d}"))
        S_ = f"{P}.style"
        self._cmap_at(S_, f"hm_{mk}", f"hm_rev_{mk}")
        levels = self.take(f"{S_}.levels")
        vmin, vmax = self.take(f"{S_}.vmin"), self.take(f"{S_}.vmax")
        if isinstance(levels, list):
            lv = sorted({float(x) for x in levels})
            if len(lv) < 2:
                raise HydrateError(t("{path}: レベル {value} は 2 つ以上の値にしてください", path=f"{S_}.levels", value=levels))
            if lv != [float(x) for x in levels]:
                self.note("levels_sorted", f"{S_}.levels")
            self.put(f"hm_lveq_{mk}", False)
            self.put(f"hm_lvls_{mk}", ", ".join(_num_text(x) for x in lv))
            self.expect(f"{S_}.levels", lv)
            if vmin is not None or vmax is not None:        # 境界の直接指定では範囲は使われない (画面にも無い)
                self.note("levels_with_range", f"{S_}.levels")
            self.expect(f"{S_}.vmin", None)
            self.expect(f"{S_}.vmax", None)
        else:
            self.put(f"hm_lveq_{mk}", True)
            if levels is None:                              # 連続 (旧設定互換) は画面に無い → レベル数の既定
                self.note("value_default", f"{S_}.levels", value="21")
            self.put(f"hm_nlev_{mk}", self.num(f"{S_}.levels", 3, 60, as_int=True, default=21))
            self.expect(f"{S_}.levels", self.state[f"hm_nlev_{mk}"])
            if vmin is not None and vmax is not None:
                self.put(f"hm_autorange_{mk}", False)
                self.put(f"hm_vmin_{mk}_{var}", float(vmin))
                self.put(f"hm_vmax_{mk}_{var}", float(vmax))
                self.expect(f"{S_}.vmin", float(vmin))
                self.expect(f"{S_}.vmax", float(vmax))
            else:
                self.put(f"hm_autorange_{mk}", True)
                if vmin is not None or vmax is not None:    # 片方だけは画面で表せない
                    self.consumed.discard(f"{S_}.vmin" if vmin is not None else f"{S_}.vmax")
                self.expect(f"{S_}.vmin", None)
                self.expect(f"{S_}.vmax", None)
        ext = self.take(f"{S_}.extend")
        if ext not in ("both", "neither", "min", "max"):
            self.note("value_default", f"{S_}.extend", value="both")
            ext = "both"
        self.put(f"hm_ext_{mk}", ext)
        self.expect(f"{S_}.extend", ext)
        self.put(f"hm_zerow_{mk}", bool(self.take(f"{S_}.zero_white")))
        aspect = self.take(f"{S_}.aspect")
        if aspect not in ("auto", "equal"):
            self.note("value_default", f"{S_}.aspect", value="auto")
            aspect = "auto"
        self.put(f"hm_eq_{mk}", aspect == "equal")
        self.expect(f"{S_}.aspect", aspect)
        if _get(self.fc, f"{S_}.origin") != "upper":       # 画面は upper 固定 → 写せない項目
            self.expect(f"{S_}.origin", "upper")
        An = f"{S_}.annotate"
        show = bool(self.take(f"{An}.show"))
        self.put(f"hm_ann_{mk}", show)
        if show:
            fmt = self.take(f"{An}.fmt")
            self.put(f"hm_annfmt_{mk}", str(fmt) if fmt else "%.2g")
            self.expect(f"{An}.fmt", self.state[f"hm_annfmt_{mk}"])
            self.put(f"hm_annfs_{mk}", self.num(f"{An}.fontsize", 4, 30, as_int=True, default=8))
            self.expect(f"{An}.fontsize", self.state[f"hm_annfs_{mk}"])
            self.color(f"hm_anncol_{mk}", f"{An}.color", default="#000000")
        else:
            for k, d in (("fmt", "%.2g"), ("fontsize", 8), ("color", "#000000")):
                if _get(self.fc, f"{An}.{k}") != d:
                    self.expect(f"{An}.{k}", d)
        self.colorbar(f"{S_}.colorbar", mk, var, kp="hmcb")
        self._transform_at(S_, f"hm_{mk}")
        M = f"{S_}.maskout"
        for name, key in (("below", "maskb"), ("above", "maska")):
            v = self.take(f"{M}.{name}")
            self.put(f"{key}_on_hm_{mk}", v is not None)
            if v is not None:
                self.put(f"{key}_hm_{mk}", float(v))
        self._time_label(P, mk, None, None)
        self._xy_axis(P, mk, show_log=False, heatmap=True)
        self._frame_background(P, mk, ds, None, None, full_frame=True)


# ---------------------------------------------------------------- 入口

def check_supported(fc: dict) -> None:
    """対応範囲 (HYDRATE_PLOT_TYPES / HYDRATE_KINDS) の外なら HydrateError。"""
    panels = fc.get("panels") or []
    if not panels:
        raise HydrateError(t("パネルがありません"))
    bad = []
    for i, panel in enumerate(panels):
        pt = panel.get("plot_type")
        if pt not in HYDRATE_PLOT_TYPES:
            bad.append(f"panels[{i}]: plot_type = {pt}")
            continue
        for j, layer in enumerate(panel.get("layers") or []):
            if layer.get("kind") not in HYDRATE_KINDS[pt]:
                bad.append(f"panels[{i}].layers[{j}]: kind = {layer.get('kind')}")
    if bad:
        raise HydrateError(t("この図はまだ画面で開けません ({items})。開けるのは {supported} です",
                             items="; ".join(bad),
                             supported=", ".join(f"{pt} ({' / '.join(ks)})" if ks else pt
                                                 for pt, ks in HYDRATE_KINDS.items())))


def build_state(fc: dict, entries: list[dict], datasets: dict) -> HydrateResult:
    """figure_config を session_state の値に写す (純関数。Streamlit のセッションは使わない)。

    entries は封筒の datasets (`[{"id", "path", "coord_files"}]`、パスは解決済み)、datasets はそれを
    アプリと同じ手順で開いた dict (複数なら dim 名整列済み)。
    """
    check_supported(fc)
    if not entries or entries[0]["id"] not in datasets:
        raise HydrateError(t("datasets が空です"))
    m = _Mapper(fc, entries, datasets)
    n = len(m.fc["panels"])
    m.put("datasets", [{"id": e["id"], "path": e["path"],
                        **({"coord_paths": list(e["coord_files"])} if e.get("coord_files") else {})}
                       for e in entries])
    m.put("panels", [{"id": i} for i in range(n)])
    m.put("panels_next", n)
    m.put("panel_edit", 0)
    m.put("panel_edit_all", False)
    m.figure(n)
    for i in range(n):
        m.panel(i, i)
    for i in range(n):
        # 選択中でないパネルも最初の描画に含める (画面はパネルの設定を panel_cfg_{pid} に控える)
        cfg = copy.deepcopy(m.fc["panels"][i])
        cfg.pop("panel_id", None)
        m.put(f"panel_cfg_{i}", cfg)
    unmapped = sorted({p for p in m.changed
                       if p not in m.consumed and not any(p.startswith(c + ".") for c in m.consumed)}
                      | set(m.extra_unmapped))
    return HydrateResult(state=m.state, expected=m.fc, unmapped=unmapped, notes=m.notes)


def resolve_entries(obj: dict, base_dir: str | None) -> list[dict]:
    """封筒の datasets のパスを絶対パスにする (相対パスは封筒のディレクトリ基準)。"""
    out = []
    for e in obj.get("datasets") or []:
        e = dict(e)

        def _abs(spec: str) -> str:
            spec = os.path.expanduser(str(spec))
            if not os.path.isabs(spec) and not any(ch in spec for ch in "*?["):
                if base_dir is None:
                    raise HydrateError(t("相対パス {path} は封筒の置き場所が分からないと解決できません", path=spec))
                spec = os.path.join(base_dir, spec)
            elif not os.path.isabs(spec) and base_dir is not None:
                spec = os.path.join(base_dir, spec)
            return os.path.normpath(spec)
        e["path"] = _abs(e.get("path", ""))
        e["coord_files"] = [_abs(c) for c in (e.get("coord_files") or [])]
        out.append(e)
    return out


def compare_configs(expected: dict, actual: dict, path: str = "", out: list | None = None) -> list:
    """期待値とアプリの figure_config の違い [(パス, 期待, 実際)]。片方に無いキーは見ない
    (アプリは `_color_labels` や label_sides の一部を足し引きする)。数値は許容誤差つき。"""
    if out is None:
        out = []
    if isinstance(expected, dict) and isinstance(actual, dict):
        for k in expected:
            if k in actual and not str(k).startswith("_"):
                compare_configs(expected[k], actual[k], f"{path}.{k}" if path else str(k), out)
        return out
    if isinstance(expected, list) and isinstance(actual, list):
        if len(expected) != len(actual):
            out.append((path, expected, actual))
        else:
            for i, (a, b) in enumerate(zip(expected, actual)):
                compare_configs(a, b, f"{path}[{i}]", out)
        return out
    if isinstance(expected, bool) or isinstance(actual, bool):
        same = expected == actual
    elif isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        same = abs(float(expected) - float(actual)) <= 1e-6 * max(1.0, abs(float(expected)))
    else:
        same = expected == actual
    if not same:
        out.append((path, expected, actual))
    return out


def hydrate_into_session(obj: dict, *, base_dir: str | None, name: str, allowed_dirs: list[str]) -> int:
    """受け渡しファイル (封筒) を検査し、データを開き、session_state に写す。書いたキー数を返す。

    Streamlit のセッションの中で、他の widget を描く前に呼ぶこと (描画済み widget のキーへの代入は
    拒否される)。失敗は HydrateError (メッセージは t() 済み)。成功時は `_session_provenance` と
    `_handoff_report` (unmapped / notes / 封筒の notes) も書く。
    """
    import streamlit as st
    from climcanvas.ui.data_access import (_is_path_allowed, load_dataset_spec,
                                           load_dataset_with_coords, resolve_entry)
    from climcanvas.ui.state_io import _is_session_excluded
    problems = S.validate_handoff(obj)
    errors = [p for p in problems if p.severity == "error"]
    if errors:
        raise HydrateError(t("受け渡しファイルに誤りがあります: {msg}",
                             msg="; ".join(f"{p.path}: {p.message}" for p in errors[:5])))
    entries = resolve_entries(obj, base_dir)
    if not entries:
        raise HydrateError(t("datasets が空です"))
    datasets: dict = {}
    for e in entries:
        for p in [e["path"], *e["coord_files"]]:
            if not _is_path_allowed(p, allowed_dirs):
                raise HydrateError(t("パス `{path}` は許可ディレクトリの外にあります。許可: {dirs}",
                                     path=p, dirs=allowed_dirs))
        try:
            files, mtimes = resolve_entry(e["path"])
        except ValueError as exc:
            raise HydrateError(t("netCDFファイルを開けませんでした — {dsid} ({path}): {exc}",
                                 dsid=e["id"], path=e["path"], exc=exc))
        for p in files:
            if not _is_path_allowed(p, allowed_dirs):
                raise HydrateError(t("パス `{path}` は許可ディレクトリの外にあります。許可: {dirs}",
                                     path=p, dirs=allowed_dirs))
        try:
            if e["coord_files"]:
                datasets[e["id"]] = load_dataset_with_coords(
                    e["path"], files, mtimes, tuple(e["coord_files"]),
                    tuple(os.path.getmtime(p) for p in e["coord_files"]))
            else:
                datasets[e["id"]] = load_dataset_spec(e["path"], files, mtimes)
        except Exception as exc:  # noqa: BLE001 - 原因をそのまま見せる
            raise HydrateError(t("netCDFファイルを開けませんでした — {dsid} ({path}): {exc}",
                                 dsid=e["id"], path=e["path"], exc=exc))
    ids = [e["id"] for e in entries]
    if len(ids) > 1:
        datasets, _, _, errs = mc_dataset.align_dim_names(datasets, ids, axis_roles=[])
        if errs:
            raise HydrateError("; ".join(errs))
    result = build_state(obj.get("figure_config") or {}, entries, datasets)
    for p in problems:
        if p.severity != "error":
            result.notes.append(("schema_warning", {"path": p.path, "message": p.message}))
    n = 0
    for k, v in result.state.items():
        if _is_session_excluded(k):
            continue
        st.session_state[k] = copy.deepcopy(v)
        n += 1
    keep = {f"panel_cfg_{p['id']}" for p in result.state["panels"]}
    for k in [k for k in st.session_state if k.startswith("panel_cfg_") and k not in keep]:
        st.session_state.pop(k, None)
    st.session_state["_session_provenance"] = {"kind": "handoff", "name": name}
    st.session_state["_handoff_report"] = {
        "name": name, "unmapped": result.unmapped, "notes": result.notes,
        "agent_notes": [str(x) for x in (obj.get("notes") or [])]}
    return n
