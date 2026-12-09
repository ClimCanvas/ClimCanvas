# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""figure_config → 画面のつまみ (climcanvas/ui/hydrate.py) の往復テスト (docs/agent_handoff_plan.md Step 3)。

- 往復: figure_config → build_state → AppTest に注入 → アプリが組み立て直した figure_config が
  ハイドレータの予想 (expected) と一致し、写せない項目が無く、render の絵が元の figure_config と
  ピクセル一致すること (= 封筒の図をそのまま画面で手直しできる)。
  画面のつまみの名前・既定・範囲を変えるとここが落ちる (hydrate.py を合わせる合図)。
- 写せない項目の列挙と注記、対応範囲外・データに無い値の HydrateError
- 入口: 「セッション復元」の一覧から封筒 (climcanvas-handoff/1) を選ぶと開けること
  (バナー・報告欄・閉じるボタン)
- 断面 (section_2d): 鉛直断面 (経度–高度・緯度–高度・大円経路、範囲・範囲平均・軸・目盛・目盛線・
  図枠と背景・地形マスク) と時間断面 (時刻–鉛直・経度–時刻、時刻範囲・時間軸の塗り範囲と直線)、
  地図に断面の経路を重ねる 2 パネル
- 集計 (dist_1d の hist / ecdf / box / violin)・散布 (scatter / bubble)・集計 2 次元 (hist2d / hexbin)・heatmap と、
  1 次元の line_bundle / stackplot (2026-12-07): 見本 4 本 + 合成の時系列 (obs / model(time, member) / sigma / wind /
  noise(time, sample)) と行列サンプルで全項目を既定値以外にした変種
"""
from __future__ import annotations

import copy
import io
import json
import pathlib

import numpy as np
import pytest
import xarray as xr

from climcanvas import cli
from climcanvas.core import config as C
from climcanvas.core import render as mc_render
from climcanvas.ui import hydrate as H

ROOT = pathlib.Path(__file__).resolve().parents[1]
T0 = "2024-01-01T06:00:00"
T1 = "2024-01-01T12:00:00"


# ---------------------------------------------------------------- figure_config の変種

def _fill(var="t", **style) -> dict:
    lay = C.default_fill_layer("ds0", var)
    lay["selection"] = {"level": 500.0}
    lay["style"].update(style)
    return lay


def _example() -> dict:
    env = json.loads((ROOT / "examples/map_fill_contour.json").read_text(encoding="utf-8"))
    return env["figure_config"]


def _example_fc(name: str) -> dict:
    """examples/{name}.json の figure_config。"""
    return json.loads((ROOT / "examples" / f"{name}.json").read_text(encoding="utf-8"))["figure_config"]


def _kitchen_sink() -> dict:
    """PlateCarree + 範囲、fill (レベル直接指定・値の変換・マスク変数・カラーバー詳細) + 単色 contour
    (強調・ラベル書式)、地図の装飾・経緯線・ティック・box・文字列・記号・パネルラベル・時刻ラベル、
    図の余白。対応表のほぼ全項目を既定値以外にする。"""
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [9.0, 5.5]
    cfg["figure"]["layout"].update({"left": 0.08, "right": 0.95, "bottom": 0.12, "top": 0.9})
    fill = _fill("t", method="pcolormesh", cmap="RdBu", reverse_cmap=True,
                 levels=[240.0, 250.0, 260.0, 270.0, 280.0], extend="max", alpha=0.9)
    fill["style"]["maskout"].update({"below": 235.0, "variable": "v", "var_above": 6.0})
    fill["style"]["colorbar"].update({
        "show": True, "label": "T [K]", "location": "bottom", "shrink": 0.7, "aspect": 35.0,
        "pad": 0.1, "label_fontsize": 9, "tick_fontsize": 7, "outline_width": 0.5, "tick_width": 0.6,
        "label_pad": 6.0, "tick_pad": 2.0, "flip_ticks": True, "label_opposite": True})
    cont = C.default_contour_layer("ds0", "z")
    cont["selection"] = {"level": 500.0}
    cont["style"].update({
        "vmin": 4200.0, "vmax": 5000.0, "levels": 9, "color": "#1f77b4", "linewidth": 1.4,
        "linestyle": "dashdot", "negative_linestyle": None,
        "labels": {"show": True, "fontsize": 6, "fmt": "%.0f"},
        "emphasis": {"levels": [4600.0, 4800.0], "linewidth": 2.5, "color": "#d00000",
                     "label_mode": "off"}})
    cont["style"]["maskout"]["above"] = 5100.0
    panel = C.default_panel()
    panel.update({"title": "Kitchen sink", "title_fontsize": 14, "title_loc": "left",
                  "selection": {"time": T1, "level": 500.0},
                  "region": {"lon_min": 100.0, "lon_max": 200.0, "lat_min": 0.0, "lat_max": 60.0},
                  "projection": {"name": "PlateCarree", "central_longitude": 150.0, "central_latitude": 0.0}})
    panel["label"].update({"show": True, "text": "(b)", "x": 0.02, "y": 1.01, "fontsize": 11,
                           "weight": "normal", "color": "#2ca02c"})
    # 時刻ラベルの text は時刻の文字列 (CLI の render は text が空だと何も描かない。アプリはパネルの時刻を入れる)
    panel["time_label"].update({"show": True, "text": T1, "loc": "right", "format": "%Y-%m-%d", "fontsize": 9})
    panel["texts"] = [
        {"text": "note A", "coord": "axes", "x": 0.1, "y": 0.9, "fontsize": 10, "color": "#ff7f0e",
         "ha": "center", "va": "bottom", "rotation": 15.0},
        {"text": "Tokyo", "coord": "data", "x": 139.7, "y": 35.7, "fontsize": 8, "color": "#123456",
         "ha": "left", "va": "top", "rotation": 0.0}]
    panel["markers"] = [
        {"marker": "s", "coord": "data", "x": 139.7, "y": 35.7, "size": 14.0, "color": "#9467bd",
         "edge_width": 0.8, "edge_color": "#000000"},
        {"marker": "*", "coord": "axes", "x": 0.8, "y": 0.2, "size": 20.0, "color": "#abcdef",
         "edge_width": 0.0, "edge_color": "#000000"}]
    m = panel["map"]
    m["coastlines"].update({"show": True, "color": "#404040", "width": 1.2})
    m["borders"] = True
    m["land"].update({"show": True, "color": "#eeeeee", "above_data": True})
    m["ocean"].update({"show": True, "color": "#cfe2f3"})
    m["resolution"] = "50m"
    m["frame_width"] = 1.5
    m["gridlines"].update({
        "show": True, "lines": True, "labels": True, "color": "#808080", "width": 0.7, "linestyle": "--",
        "lon_interval": 20.0, "lat_interval": 10.0, "label_lon_interval": 40.0, "label_lat_interval": 20.0,
        "label_lon_start": 10.0, "label_lat_start": 5.0, "label_rotation": 30.0, "lat_label_rotation": 0.0,
        "label_fontsize": 8, "label_padding": 3,
        "label_sides": {"left": True, "right": True, "top": True, "bottom": False, "geo": True, "inline": True}})
    m["ticks"].update({
        "show": True, "lon_interval": 20.0, "lat_interval": 10.0, "length": 5.0, "width": 1.0, "direction": "in",
        "sides": {"left": True, "right": True, "top": False, "bottom": True},
        "minor": {"show": True, "lon_interval": 5.0, "lat_interval": 2.5, "length": 2.0, "width": 0.6}})
    m["boxes"] = [{"lon_min": 120.0, "lon_max": 150.0, "lat_min": 20.0, "lat_max": 40.0,
                   "color": "#d62728", "linewidth": 2.0, "linestyle": "dashed"}]
    panel["layers"] = [fill, cont]
    cfg["panels"] = [panel]
    return cfg


def _contour_single_level() -> dict:
    """等値線 1 本だけの直接指定 (0 線・等温線 1 本の用途、2026-12-07) と右寄せタイトル。単色の 1 本と、
    カラーマップの線色 + カラーバー on の 1 本 (1 本ではカラーバーが付かない = render.contour_has_colorbar)。
    封筒の levels が 1 要素でも levels_too_few の注記なしに画面で開ける。"""
    cfg = C.default_figure_config()
    c1 = C.default_contour_layer("ds0", "z")
    c1["style"].update({"levels": [4700.0], "color": "#d00000", "linewidth": 2.0})
    c2 = C.default_contour_layer("ds0", "t")
    c2["style"].update({"levels": [250.0], "use_cmap": True, "cmap": "viridis"})
    c2["style"]["colorbar"].update({"show": True, "label": "T [K]"})
    panel = C.default_panel()
    panel.update({"title": "Single level", "title_loc": "right", "selection": {"time": T0, "level": 500.0}})
    panel["layers"] = [c1, c2]
    cfg["panels"] = [panel]
    return cfg


def _robinson() -> dict:
    """Robinson + 範囲 + 中心経度 (追従 off)、fill 自動範囲・レベル数、contour をカラーマップで
    (カラーバー付き)、経緯線の線のみ、陸・海、共通カラーバー表示。"""
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [8.0, 4.0]
    cfg["figure"]["shared_colorbar"].update({
        "show": True, "label": "shared", "location": "bottom", "shrink": 0.6, "aspect": 40.0,
        "pad": 0.08, "label_fontsize": 8, "tick_fontsize": 7})
    fill = _fill("t", cmap="viridis", levels=15, extend="neither")
    fill["style"]["colorbar"]["show"] = False
    cont = C.default_contour_layer("ds0", "z")
    cont["selection"] = {"level": 500.0}
    cont["style"].update({
        "use_cmap": True, "cmap": "plasma", "reverse_cmap": True,
        "levels": [4300.0, 4500.0, 4700.0, 4900.0], "extend": "both", "linewidth": 0.8,
        # 等値線ラベル off + 対象レベルに「付ける」: 文字サイズ・書式は強調の枠の入力から写す
        "labels": {"show": False, "fontsize": 9, "fmt": "%.1f"},
        "emphasis": {"levels": [4700.0], "linewidth": 2.0, "color": None, "label_mode": "on"}})
    cont["style"]["colorbar"].update({"show": True, "label": "Z", "location": "right"})
    panel = C.default_panel()
    panel.update({"title": "Robinson", "selection": {"time": T0},
                  "region": {"lon_min": 60.0, "lon_max": 240.0, "lat_min": -30.0, "lat_max": 70.0},
                  "projection": {"name": "Robinson", "central_longitude": 120.0, "central_latitude": 0.0}})
    panel["map"]["gridlines"].update({"labels": False, "color": "gray", "linestyle": "-"})
    panel["map"]["land"].update({"show": True, "color": "#d9d2c2"})
    panel["map"]["ocean"]["show"] = True
    panel["layers"] = [fill, cont]
    cfg["panels"] = [panel]
    return cfg


def _polar() -> dict:
    """極投影 (範囲なし → 既定の範囲、枠は円形でない)、経緯線の極向けの辺、fill のみ。"""
    cfg = C.default_figure_config()
    panel = C.default_panel()
    panel.update({"title": "Polar", "selection": {"time": T0, "level": 850.0},
                  "projection": {"name": "NorthPolarStereo", "central_longitude": 140.0,
                                 "central_latitude": 0.0, "circular_boundary": False}})
    panel["map"]["gridlines"].update({
        "label_sides": {"left": True, "right": False, "top": True, "bottom": True, "geo": False, "inline": True},
        "lat_label_placement": "edge", "lat_label_edge_side": "left", "pole_label": False})
    fill = C.default_fill_layer("ds0", "t")
    fill["style"].update({"cmap": "coolwarm", "vmin": 250.0, "vmax": 290.0, "levels": 9})
    panel["layers"] = [fill]
    cfg["panels"] = [panel]
    return cfg


def _two_panels(ds1_time: str) -> dict:
    """1 行 2 列 + パネル間の余白、2 枚目は別ファイル (ds1) のレイヤーを時刻固定で重ねる。"""
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [10.0, 4.0]
    cfg["figure"]["layout"].update({"nrows": 1, "ncols": 2, "wspace": 0.15})
    p1 = C.default_panel()
    p1.update({"title": "left", "selection": {"time": T0}})
    p1["layers"] = [_fill("t", cmap="viridis")]
    p2 = C.default_panel()
    p2.update({"title": "right", "selection": {"time": T1},
               "projection": {"name": "EqualEarth", "central_longitude": 0.0, "central_latitude": 0.0}})
    f2 = C.default_fill_layer("ds0", "t")
    f2["selection"] = {"level": 850.0}
    c2 = C.default_contour_layer("ds1", "z")
    c2["selection"] = {"level": 500.0, "time": ds1_time}
    c2["time_fixed"] = True
    c2["style"].update({"levels": 7, "color": "red"})
    p2["layers"] = [f2, c2]
    cfg["panels"] = [p1, p2]
    return cfg


def _vsec_lon_height() -> dict:
    """鉛直断面 (経度–高度) の全部盛り: 範囲 (両軸)・レイヤーの固定値と cos(lat) 重み付き範囲平均・
    軸 (反転・対数・東経西経・ラベルの体裁・回転)・目盛 (位置の直接指定 + カスタムラベル、等間隔、補助目盛、
    太さ)・目盛線・図枠の太さ・背景色・塗り範囲・直線 (凡例ラベル・端の文字)・地形マスク (別ファイルの地上気圧)・
    時刻ラベル・文字列・記号・パネルラベル・プロットサイズ。"""
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [9.0, 5.0]
    p = C.default_section_panel()
    p.update({"title": "Section 35N", "title_fontsize": 13, "box_aspect": 0.6,
              "x_dim": "lon", "y_dim": "level", "selection": {"time": T1},
              "ranges": {"level": [1000.0, 300.0], "lon": [100.0, 200.0]}})
    p["label"].update({"show": True, "text": "(c)"})
    p["time_label"].update({"show": True, "text": T1, "loc": "center", "format": "%d %b %HZ", "fontsize": 10})
    p["texts"] = [{"text": "jet", "coord": "data", "x": 150.0, "y": 300.0, "fontsize": 9, "color": "#ff7f0e",
                   "ha": "center", "va": "bottom", "rotation": 0.0}]
    p["markers"] = [{"marker": "o", "coord": "data", "x": 140.0, "y": 500.0, "size": 8.0, "color": "#9467bd",
                     "edge_width": 0.0, "edge_color": "#000000"}]
    p["axis"].update({
        "invert_y": True, "log_y": True, "x_lon_east_west": True, "x_label": "Longitude", "y_label": "p [hPa]",
        "label_fontsize": 11, "label_color": "#333333", "label_weight": "bold", "label_italic": True,
        "label_pad": 6.0, "x_label_rotation": 0.0, "y_label_rotation": 90.0, "tick_fontsize": 9,
        "x_tick_rotation": 30.0, "x_tick_positions": [120.0, 150.0, 180.0], "x_tick_labels": ["120E", "150E", "180"],
        "y_tick_interval": 100.0, "show_x_minor_ticks": True, "tick_width": 1.2})
    p["axis"]["grid"].update({"show_x": True, "color": "#1f77b4", "width": 0.8, "linestyle": "--"})
    p["frame"]["width"] = 1.5
    p["background"].update({
        "color": "#f7f7f7",
        "spans": [{"orientation": "x", "lo": 130.0, "hi": 150.0, "color": "#ffd7d7", "alpha": 0.4}],
        "reflines": [{"orientation": "y", "value": 500.0, "color": "#d62728", "linewidth": 1.5, "linestyle": "dotted",
                      "alpha": 0.8, "label": "500 hPa", "text": "mid", "text_fontsize": 9, "text_color": "#2ca02c"}]})
    p["terrain"].update({"show": True, "method": "surface_pressure", "dataset_id": "ds1", "variable": "ps",
                         "color": "#7f7f7f"})
    fill = C.default_fill_layer("ds0", "t")
    fill["selection"] = {"lat": 35.0}
    fill["style"].update({"cmap": "RdBu_r", "levels": 15, "vmin": 220.0, "vmax": 300.0})
    cont = C.default_contour_layer("ds0", "u")
    cont["averages"] = {"lat": {"op": "weighted_mean", "range": [30.0, 40.0]}}
    cont["style"].update({"levels": [-20.0, -10.0, 0.0, 10.0, 20.0, 30.0], "color": "#000000", "linewidth": 1.0})
    p["layers"] = [fill, cont]
    cfg["panels"] = [p]
    return cfg


def _vsec_lat_height() -> dict:
    """鉛直断面 (緯度–高度): 格子に無い値の範囲 (丸められる)、プロットサイズ既定 (0.75)、横軸反転・縦軸を右・
    等間隔目盛と位置指定・補助目盛・目盛線 (色などは既定)、pcolormesh、カラーマップの等値線、経度の範囲平均。"""
    cfg = C.default_figure_config()
    p = C.default_section_panel()
    p.update({"title": "Lat-height", "box_aspect": 0.75, "x_dim": "lat", "y_dim": "level",
              "selection": {"time": T0}, "ranges": {"level": [900.0, 250.0]}})
    p["axis"].update({"invert_x": True, "invert_y": True, "swap_y_sides": True, "x_tick_interval": 30.0,
                      "y_tick_positions": [850.0, 500.0, 300.0], "show_y_minor_ticks": True})
    p["axis"]["grid"]["show_y"] = True
    fill = C.default_fill_layer("ds0", "z")
    fill["selection"] = {"lon": 140.0}
    fill["style"].update({"method": "pcolormesh", "levels": 11})
    fill["style"]["colorbar"]["label"] = "Z [m]"
    cont = C.default_contour_layer("ds0", "t")
    cont["averages"] = {"lon": {"op": "mean", "range": [130.0, 150.0]}}
    cont["style"].update({"use_cmap": True, "cmap": "plasma", "levels": 7, "extend": "both", "linewidth": 0.9})
    cont["style"]["colorbar"]["show"] = False
    p["layers"] = [fill, cont]
    cfg["panels"] = [p]
    return cfg


def _vsec_great_circle() -> dict:
    """鉛直断面 (大円経路、点の数を指定、目盛に経緯度を併記)。"""
    cfg = C.default_figure_config()
    p = C.default_section_panel()
    p.update({"title": "Great circle", "x_dim": "path", "y_dim": "level", "selection": {"time": T0},
              "section_path": {"kind": "great_circle", "start": [120.0, 20.0], "end": [160.0, 50.0], "npoints": 60}})
    p["axis"].update({"invert_y": True, "log_y": True, "x_lonlat_ticks": True, "y_label": "Pressure [hPa]"})
    fill = C.default_fill_layer("ds0", "t")
    fill["style"]["levels"] = 9
    cont = C.default_contour_layer("ds0", "u")
    cont["style"].update({"levels": 7, "color": "#000000"})
    p["layers"] = [fill, cont]
    cfg["panels"] = [p]
    return cfg


def _tsec_time_height() -> dict:
    """時間断面 (時刻–鉛直): 時刻範囲、時間軸の書式 (カスタム)、時間軸の塗り範囲と直線 (時刻)、数値軸の直線、
    固定値と範囲平均 (緯度・経度)。"""
    cfg = C.default_figure_config()
    p = C.default_section_panel()
    p.update({"title": "Time-height", "x_dim": "time", "y_dim": "level",
              "ranges": {"time": [T0, "2024-01-02T06:00:00"], "level": [850.0, 300.0]}})
    # 時間軸の手動範囲 (x_lim、ISO 文字列) はデータの開始より前まで延ばす (その期間は空白)
    p["axis"].update({"invert_y": True, "log_y": True, "time_axis_format": "%d %HZ", "x_tick_rotation": 45.0,
                      "y_tick_positions": [1000.0, 500.0, 200.0],
                      "x_lim": ["2023-12-31T12:00:00", "2024-01-02T06:00:00"],
                      "x_time_ticks": {"unit": "hour", "step": 12, "minor_unit": "hour", "minor_step": 6}})
    p["background"]["spans"] = [{"orientation": "x", "lo": "2024-01-01T12:00:00", "hi": "2024-01-02T00:00:00",
                                 "color": "#ffd7d7", "alpha": 0.3}]
    p["background"]["reflines"] = [
        {"orientation": "x", "value": "2024-01-01T18:00:00", "color": "#000000", "linewidth": 1.0,
         "linestyle": "solid", "alpha": 1.0},
        {"orientation": "y", "value": 500.0, "color": "#d62728", "linewidth": 1.2, "linestyle": "dashed",
         "alpha": 1.0, "text": "500"}]
    fill = C.default_fill_layer("ds0", "t")
    fill["selection"] = {"lat": 35.0, "lon": 140.0}
    fill["style"].update({"cmap": "coolwarm", "levels": 13})
    cont = C.default_contour_layer("ds0", "z")
    cont["averages"] = {"lat": {"op": "mean", "range": [30.0, 40.0]}, "lon": {"op": "mean", "range": [130.0, 150.0]}}
    cont["style"].update({"levels": 9, "color": "#000000"})
    p["layers"] = [fill, cont]
    cfg["panels"] = [p]
    return cfg


def _tsec_time_lon() -> dict:
    """時間断面 (経度–時刻、Hovmöller): 時間軸の書式 (プリセット)、東経西経 + 目盛のカスタムラベル、目盛線、
    cos(lat) 重み付きの範囲平均。"""
    cfg = C.default_figure_config()
    p = C.default_section_panel()
    p.update({"title": "Hovmoller", "x_dim": "lon", "y_dim": "time", "ranges": {"lon": [60.0, 300.0]}})
    # 時間軸 (縦・反転) の手動範囲 (y_lim) はデータの終わりの後まで延ばす
    p["axis"].update({"invert_y": True, "x_lon_east_west": True, "time_axis_format": "%Y-%m-%d",
                      "x_tick_positions": [0.0, 90.0, 180.0, 270.0], "x_tick_labels": ["0", "90E", "180", "90W"],
                      "y_lim": [T0, "2024-01-03T12:00:00"],
                      # 補助目盛の単位なし + show_y_minor_ticks → 画面の「補助目盛」は「自動」
                      "show_y_minor_ticks": True,
                      "y_time_ticks": {"unit": "day", "step": 1, "minor_unit": None, "minor_step": 1}})
    p["axis"]["grid"].update({"show_x": True, "show_y": True, "minor": True})
    fill = C.default_fill_layer("ds0", "precip")
    fill["averages"] = {"lat": {"op": "weighted_mean", "range": [-10.0, 10.0]}}
    fill["style"].update({"cmap": "Blues", "levels": 11, "extend": "max"})
    p["layers"] = [fill]
    cfg["panels"] = [p]
    return cfg


def _section_example() -> dict:
    env = json.loads((ROOT / "examples/section_vertical.json").read_text(encoding="utf-8"))
    return env["figure_config"]


def _multi_panel_example() -> dict:
    """見本 multi_panel.json (地図 fill + 鉛直断面 fill の 2 パネル)。"""
    env = json.loads((ROOT / "examples/multi_panel.json").read_text(encoding="utf-8"))
    return env["figure_config"]


def _map_and_section() -> dict:
    """1 行 2 列: 地図 (断面の経路を重ねる) + 鉛直断面 (経度–高度)。経路の参照は封筒の panel_id。"""
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [10.0, 4.0]
    cfg["figure"]["layout"].update({"nrows": 1, "ncols": 2})
    m = C.default_panel()
    m.update({"panel_id": "a", "title": "map", "selection": {"time": T0}})
    m["layers"] = [_fill("t", cmap="viridis", levels=11)]
    m["map"]["section_paths"] = [{"panel_id": "b", "color": "#d62728", "width": 2.0, "linestyle": "--",
                                  "end_labels": True, "labels": ["P", "Q"], "label_fontsize": 10.0}]
    s = C.default_section_panel()
    s.update({"panel_id": "b", "title": "section", "x_dim": "lon", "y_dim": "level", "selection": {"time": T0},
              "ranges": {"lon": [100.0, 200.0]}})
    s["axis"].update({"invert_y": True, "log_y": True})
    f = C.default_fill_layer("ds0", "t")
    f["selection"] = {"lat": 35.0}
    f["style"]["levels"] = 11
    s["layers"] = [f]
    cfg["panels"] = [m, s]
    return cfg


# ---- 2 次元座標格子 (curvilinear。ランベルト格子の合成サンプル: dims time / lev / y / x、lon(y,x) / lat(y,x)、
#      y・x は 1 始まりの格子番号。鉛直断面の向きは 格子の行 / 列 (内挿なし) と 等緯度線 / 等経度線 / 大円 (内挿))

def _curvi_grid_row() -> dict:
    """格子の行に沿う断面 (x_dim = x、行 y をレイヤーで固定、横軸 = 格子番号に経緯度を併記): 両軸の範囲 (格子番号)、
    行の範囲平均 (格子番号、重みなし)、別ファイル (同じ格子) の地上気圧 [Pa] の地形マスク (hPa に換算)、目盛線。"""
    cfg = C.default_figure_config()
    p = C.default_section_panel()
    p.update({"title": "Grid row", "x_dim": "x", "y_dim": "lev", "selection": {"time": T0},
              "ranges": {"lev": [850.0, 300.0], "x": [10.0, 50.0]}})
    p["axis"].update({"invert_y": True, "x_lonlat_ticks": True, "x_label": "x grid number", "y_label": "p [hPa]"})
    p["axis"]["grid"].update({"show_x": True, "show_y": True})
    p["terrain"].update({"show": True, "method": "surface_pressure", "dataset_id": "ds1", "variable": "ps",
                         "color": "#555555"})
    fill = C.default_fill_layer("ds0", "t")
    fill["selection"] = {"y": 25.0}
    fill["style"].update({"cmap": "viridis", "levels": 11})
    cont = C.default_contour_layer("ds0", "z")
    cont["averages"] = {"y": {"op": "mean", "range": [20.0, 30.0]}}
    cont["style"].update({"levels": 9, "color": "#000000", "linewidth": 0.8})
    p["layers"] = [fill, cont]
    cfg["panels"] = [p]
    return cfg


def _curvi_grid_col() -> dict:
    """格子の列に沿う断面 (x_dim = y、列 x を固定、併記なし = 画面の既定と逆): 格子番号の範囲、プロットサイズ既定、
    対数軸、等間隔目盛、pcolormesh、カラーマップの等値線。"""
    cfg = C.default_figure_config()
    p = C.default_section_panel()
    p.update({"title": "Grid column", "box_aspect": 0.75, "x_dim": "y", "y_dim": "lev", "selection": {"time": T1},
              "ranges": {"y": [5.0, 45.0]}})
    p["axis"].update({"invert_y": True, "log_y": True, "x_tick_interval": 10.0})
    fill = C.default_fill_layer("ds0", "t")
    fill["selection"] = {"x": 30.0}
    fill["style"].update({"method": "pcolormesh", "levels": 11})
    cont = C.default_contour_layer("ds0", "u")
    cont["selection"] = {"x": 30.0}
    cont["style"].update({"use_cmap": True, "cmap": "plasma", "levels": 7, "linewidth": 0.9})
    cont["style"]["colorbar"]["show"] = False
    p["layers"] = [fill, cont]
    cfg["panels"] = [p]
    return cfg


def _curvi_parallel() -> dict:
    """等緯度線に沿う経路断面 (2 次元座標格子だけで選べる。横軸 = 経度、東経西経表記、点の数は自動)。"""
    cfg = C.default_figure_config()
    p = C.default_section_panel()
    p.update({"title": "Along 38N", "x_dim": "path", "y_dim": "lev", "selection": {"time": T0},
              "section_path": {"kind": "parallel", "lat": 38.0, "lon_range": [120.0, 160.0], "npoints": None}})
    p["axis"].update({"invert_y": True, "log_y": True, "x_lon_east_west": True, "x_label": "Longitude"})
    fill = C.default_fill_layer("ds0", "t")
    fill["style"]["levels"] = 11
    cont = C.default_contour_layer("ds0", "z")
    cont["style"].update({"levels": 9, "color": "#000000"})
    p["layers"] = [fill, cont]
    cfg["panels"] = [p]
    return cfg


def _curvi_meridian() -> dict:
    """等経度線に沿う経路断面 (横軸 = 緯度、点の数を指定、レベル範囲、等間隔目盛、目盛線の体裁、pcolormesh)。"""
    cfg = C.default_figure_config()
    p = C.default_section_panel()
    p.update({"title": "Along 140E", "x_dim": "path", "y_dim": "lev", "selection": {"time": T1},
              "ranges": {"lev": [850.0, 300.0]},
              "section_path": {"kind": "meridian", "lon": 140.0, "lat_range": [22.0, 48.0], "npoints": 80}})
    p["axis"].update({"invert_y": True, "x_tick_interval": 5.0, "y_label": "hPa"})
    p["axis"]["grid"].update({"show_y": True, "color": "#1f77b4", "width": 0.6, "linestyle": "--"})
    fill = C.default_fill_layer("ds0", "t")
    fill["style"].update({"method": "pcolormesh", "cmap": "RdBu_r", "levels": 13, "vmin": 220.0, "vmax": 300.0})
    cont = C.default_contour_layer("ds0", "z")
    cont["style"].update({"levels": 7, "color": "#333333", "linewidth": 1.0})
    p["layers"] = [fill, cont]
    cfg["panels"] = [p]
    return cfg


def _curvi_map_and_great_circle() -> dict:
    """2 次元座標格子の 1 行 2 列: 地図 (格子と同じランベルト正角円錐、範囲なし、経緯線ラベル、陸、断面の経路を重ねる)
    + 大円の経路断面 (点の数を指定、目盛に経緯度を併記)。"""
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [10.0, 4.0]
    cfg["figure"]["layout"].update({"nrows": 1, "ncols": 2})
    m = C.default_panel()
    m.update({"panel_id": "map", "title": "500 hPa", "selection": {"time": T0}, "region": None,
              "projection": {"name": "LambertConformal", "central_longitude": 140.0, "central_latitude": 30.0,
                             "standard_parallels": [30.0, 60.0]}})
    m["map"]["gridlines"]["labels"] = True
    m["map"]["land"]["show"] = True
    fill = C.default_fill_layer("ds0", "z")
    fill["selection"] = {"lev": 500.0}
    fill["style"]["levels"] = 11
    m["layers"] = [fill]
    m["map"]["section_paths"] = [{"panel_id": "sec", "color": "#d62728", "width": 2.0, "linestyle": "-",
                                  "end_labels": True, "labels": ["A", "B"], "label_fontsize": 10.0}]
    s = C.default_section_panel()
    s.update({"panel_id": "sec", "title": "A-B", "x_dim": "path", "y_dim": "lev", "selection": {"time": T0},
              "section_path": {"kind": "great_circle", "start": [118.0, 27.0], "end": [160.0, 44.0], "npoints": 60}})
    s["axis"].update({"invert_y": True, "x_lonlat_ticks": True, "x_label": "distance [km]"})
    f = C.default_fill_layer("ds0", "t")
    f["style"].update({"cmap": "coolwarm", "vmin": 210.0, "vmax": 290.0, "levels": 17})
    s["layers"] = [f]
    cfg["panels"] = [m, s]
    return cfg


# ---- 1 次元プロット (line_1d。sample_atmos の時系列・経度プロファイル、1 次元サンプル sample_1d_time / sample_1d_x)

def _line_example() -> dict:
    env = json.loads((ROOT / "examples/line_timeseries.json").read_text(encoding="utf-8"))
    return env["figure_config"]


def _line_time_series() -> dict:
    """時系列 (x = 時刻) の全部盛り: 時刻の範囲、時間軸の書式 (カスタム)、y の範囲の手動指定、余白なし、
    ラベルの体裁、等間隔目盛・補助目盛、第 2 軸 (ラベル・範囲・目盛位置とカスタムラベル・補助目盛・目盛線) に描く線、
    目盛線の体裁、凡例 (位置・文字サイズ)、図枠 (辺・太さ・色)、背景色・時刻の塗り範囲・直線 (凡例ラベル)、
    レイヤーの固定値 (3 次元) と範囲平均 (cos(lat) 重み + 経度の数値入力)、線の色・太さ・マーカー・凡例ラベル、
    パネルラベル・プロットサイズ。"""
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [9.0, 4.0]
    p = C.default_line_panel()
    p.update({"title": "T and U at 35N 140E", "title_fontsize": 12, "box_aspect": 0.5, "x_dim": "time",
              "ranges": {"time": [T0, "2024-01-02T12:00:00"]}})
    p["label"].update({"show": True, "text": "(b)"})
    p["axis"].update({"x_label": "Date", "y_label": "T [K]", "time_axis_format": "%d %HZ", "tight_x": True,
                      "y_lim": [230.0, 270.0], "label_fontsize": 11, "label_weight": "bold", "tick_fontsize": 9,
                      "y_tick_interval": 10.0, "show_y_minor_ticks": True,
                      "y2_label": "U [m/s]", "y2_lim": [-10.0, 40.0], "show_y2_ticklabels": True,
                      "y2_tick_positions": [0.0, 10.0, 20.0, 30.0], "y2_tick_labels": ["0", "10", "20", "30"],
                      "show_y2_minor_ticks": True,
                      # 単位の補助目盛と show_x_minor_ticks の両方 → 単位が勝ち、checkbox 側は False に正規化される
                      "show_x_minor_ticks": True,
                      "x_time_ticks": {"unit": "hour", "step": 6, "minor_unit": "hour", "minor_step": 1}})
    p["axis"]["grid"].update({"show_y": True, "show_y2": True, "color": "#1f77b4", "width": 0.8, "linestyle": "--",
                              "minor": True})
    p["legend"].update({"loc": "upper right", "fontsize": 9})
    p["frame"].update({"show_top": False, "width": 1.2, "color": "#333333"})
    p["background"].update({
        "color": "#fafafa",
        "spans": [{"orientation": "x", "lo": "2024-01-01T12:00:00", "hi": "2024-01-02T00:00:00", "color": "#ffd7d7",
                   "alpha": 0.4}],
        "reflines": [{"orientation": "y", "value": 250.0, "color": "#d62728", "linewidth": 1.0, "linestyle": "dotted",
                      "alpha": 1.0, "label": "250 K"}]})
    lt = C.default_line_layer("ds0", "t")
    lt["selection"] = {"level": 500.0, "lat": 35.0, "lon": 140.0}
    lt["style"].update({"color": "#d62728", "linewidth": 2.0, "marker": "o", "marker_size": 4.0, "label": "T"})
    lu = C.default_line_layer("ds0", "u")
    lu["selection"] = {"level": 500.0}
    lu["averages"] = {"lat": {"op": "weighted_mean", "range": [30.0, 40.0]}, "lon": {"op": "mean", "range": [130.0, 150.0]}}
    lu["style"].update({"linestyle": "dashed", "label": "U (30-40N, 130-150E)", "secondary_y": True})
    p["layers"] = [lt, lu]
    cfg["panels"] = [p]
    return cfg


def _line_lon_profile() -> dict:
    """経度プロファイル (x = 経度、周期的展開 + 360° を超える範囲)、パネルの時刻と時刻ラベル、縦軸を右、
    x の等間隔目盛、目盛線、凡例を枠外に (x/y + 基準点)、色が自動の線、線なし + マーカーの線 (緯度の範囲平均)、
    2 変数 (同じ変数の別レベル) の帯 (枠線あり)。"""
    cfg = C.default_figure_config()
    p = C.default_line_panel()
    p.update({"title": "Zonal profile", "x_dim": "lon", "selection": {"time": T1}, "ranges": {"lon": [100.0, 460.0]}})
    p["time_label"].update({"show": True, "text": T1, "loc": "right"})
    p["axis"].update({"cyclic_x": True, "x_label": "Longitude", "swap_y_sides": True, "x_tick_interval": 60.0,
                      "label_italic": True})
    p["axis"]["grid"]["show_x"] = True
    p["legend"].update({"loc": "best", "x": 1.02, "y": 1.0, "anchor": "upper left", "fontsize": 8})
    l1 = C.default_line_layer("ds0", "t")
    l1["selection"] = {"level": 850.0, "lat": 35.0}
    l1["style"].update({"linewidth": 1.0, "label": "850 hPa"})
    fb = C.default_fill_between_layer("ds0", "t", "t")
    fb["selection"] = {"level": 850.0, "lat": 35.0}
    fb["selection_upper"] = {"level": 500.0, "lat": 35.0}
    fb["style"].update({"color": "#2ca02c", "alpha": 0.25, "edge_linewidth": 1.0, "edge_color": "#2ca02c",
                        "label": "850-500"})
    l2 = C.default_line_layer("ds0", "t")
    l2["selection"] = {"level": 500.0}
    l2["averages"] = {"lat": {"op": "mean", "range": [30.0, 40.0]}}
    l2["style"].update({"linestyle": "None", "marker": "s", "marker_size": 3.0, "color": "#9467bd",
                        "label": "500 hPa (30-40N)"})
    p["layers"] = [l1, fb, l2]
    cfg["panels"] = [p]
    return cfg


def _line_bars_bands() -> dict:
    """役割の無い軸 x (sample_1d_x): 格子に無い範囲 (入力値そのまま)、x の範囲の手動指定、目盛位置とカスタムラベル・
    回転・太さ・補助目盛、ラベルの距離と回転、第 2 軸 (反転・値揃え・目盛文字なし・等間隔目盛)、凡例なし、図枠の辺、
    数値の塗り範囲と直線 (端の文字)、棒 2 本を横並び (枠線 + ハッチ + 定数のエラーバー / 幅の手動指定 + 変数のエラーバー)、
    ベースラインの帯 (上下で色を変える、枠線なし)、第 2 軸の線 (一点鎖線 + マーカー、値の変換)。"""
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [8.0, 4.0]
    p = C.default_line_panel()
    p.update({"title": "Bars and bands", "x_dim": "x", "ranges": {"x": [2.5, 26.0]}})
    p["axis"].update({"bar_mode": "dodge", "bar_dodge_gap": 0.1, "x_label": "x", "y_label": "value",
                      "x_lim": [0.0, 28.0], "x_tick_positions": [0.0, 10.0, 20.0], "x_tick_labels": ["zero", "ten", "twenty"],
                      "tick_width": 1.0, "show_x_minor_ticks": True, "x_tick_rotation": 20.0, "label_pad": 8.0,
                      "x_label_rotation": 0.0, "y_label_rotation": 0.0,
                      "y2_label": "y2", "invert_y2": True, "y2_align_value": 0.0, "show_y2_ticklabels": False,
                      "y2_tick_interval": 5.0})
    p["legend"]["show"] = False
    p["frame"].update({"show_right": False, "show_top": False})
    p["background"].update({
        "spans": [{"orientation": "y", "lo": -5.0, "hi": 5.0, "color": "#e0e0ff", "alpha": 0.5}],
        "reflines": [{"orientation": "x", "value": 15.0, "color": "#000000", "linewidth": 1.0, "linestyle": "dashed",
                      "alpha": 0.7, "text": "mid", "text_fontsize": 9, "text_color": "#555555"}]})
    b1 = C.default_bar_layer("ds0", "y1")
    b1["style"].update({"color": "#1f77b4", "alpha": 0.7, "edge_linewidth": 1.0, "edge_color": "#000000",
                        "hatch_pattern": "/", "hatch_density": 2, "label": "y1",
                        "errorbar": {"source": "constant", "variable": None, "constant": 1.5, "color": "#333333",
                                     "linewidth": 0.8, "capsize": 2.0}})
    b2 = C.default_bar_layer("ds0", "y2")
    b2["style"].update({"color": "#ff7f0e", "alpha": 0.9, "width": 0.6, "label": "y2",
                        "errorbar": {"source": "variable", "variable": "y_gap", "constant": 0.0, "color": "#000000",
                                     "linewidth": 1.0, "capsize": 3.0}})
    fb = C.default_fill_between_layer("ds0", "y_gap", None, 5.0)
    fb["style"].update({"color": "#2ca02c", "color_below": "#d62728", "alpha": 0.3, "edge_linewidth": 0.0,
                        "label": "gap vs 5"})
    ln = C.default_line_layer("ds0", "y2")
    ln["style"].update({"color": "#9467bd", "linestyle": "dashdot", "marker": "x", "marker_size": 5.0,
                        "secondary_y": True, "label": "y2 (right)", "value_scale": 2.0, "value_offset": 1.0})
    p["layers"] = [b1, b2, fb, ln]
    cfg["panels"] = [p]
    return cfg


def _map_vector_example() -> dict:
    env = json.loads((ROOT / "examples/map_vector.json").read_text(encoding="utf-8"))
    return env["figure_config"]


def _map_track_example() -> dict:
    env = json.loads((ROOT / "examples/map_track.json").read_text(encoding="utf-8"))
    return env["figure_config"]


def _map_vector_stream_hatch() -> dict:
    """PlateCarree 全球に fill (背景) + vector (大きさのカラーマップ: 反転・範囲・離散化レベル直接指定・extend、
    間引き、弱風マスク、スケール手動 (軸幅の % に換算)、線幅、頭の長さ、枠線、ベクトルキーの文字・位置・配置・文字サイズ、
    カラーバーのラベル・位置) + stream (単色、密度・太さ・矢じり、時刻をレイヤーで固定) + hatch (範囲・種類・密度・太さ・色、
    値の変換、マスク変数)。"""
    cfg = C.default_figure_config()
    fill = _fill("t", levels=11, extend="both")
    vec = C.default_vector_layer("ds0", "u", "v")
    vec["selection"] = {"level": 850.0}
    vec["style"].update({
        "use_cmap": True, "cmap": "plasma", "reverse_cmap": True, "vmin": 2.0, "vmax": 30.0,
        "levels": [5.0, 10.0, 15.0, 20.0, 25.0], "extend": "max", "mask_below": 3.0, "width": 0.004, "scale": 400.0,
        "headlength": 6.0, "edge_width": 0.4, "edge_color": "#ffffff", "stride_x": 6, "stride_y": 4})
    vec["style"]["key"].update({"length": 20.0, "label": "20 m/s", "x": 0.9, "y": -0.12, "labelpos": "W",
                               "fontsize": 9})
    vec["style"]["colorbar"].update({"label": "|V| [m/s]", "location": "bottom", "shrink": 0.8})
    strm = C.default_stream_layer("ds0", "u", "v")
    strm["selection"] = {"level": 300.0, "time": T1}
    strm["time_fixed"] = True
    strm["style"].update({"color": "#2ca02c", "density": 0.8, "linewidth": 0.7, "arrowsize": 1.5})
    hatch = C.default_hatch_layer("ds0", "precip")
    hatch["style"].update({"levels": [0.5, 100.0], "pattern": "x", "density": 4, "linewidth": 0.6,
                           "color": "#d62728", "value_scale": 0.1, "value_offset": 0.0})
    hatch["style"]["maskout"].update({"variable": "sst", "var_below": 285.0})
    panel = C.default_panel()
    panel.update({"title": "Vectors, streamlines and hatching", "selection": {"time": T0}})
    panel["layers"] = [fill, vec, strm, hatch]
    cfg["panels"] = [panel]
    return cfg


def _map_scatter_points() -> dict:
    """Robinson に地図の散布図 2 層: 格子の t (レベル固定、カラーマップ: 範囲・離散化レベル数・extend・ゼロ近傍を白・
    マーカー・枠線・大きさ・透明度・カラーバー・値の変換 K → °C) + sst (単色・マーカー・枠線なし)。"""
    cfg = C.default_figure_config()
    ms1 = C.default_map_scatter_layer("ds0", "t")
    ms1["selection"] = {"level": 700.0}
    ms1["style"].update({
        "use_cmap": True, "cmap": "coolwarm", "vmin": -30.0, "vmax": 10.0, "levels": 9, "extend": "both",
        "zero_white": True, "marker": "s", "size": 6.0, "alpha": 0.85, "edge_color": "#222222", "edge_linewidth": 0.3,
        "value_offset": -273.15})
    ms1["style"]["colorbar"].update({"label": "T [°C]", "shrink": 0.6, "location": "left"})
    ms2 = C.default_map_scatter_layer("ds0", "sst")
    ms2["style"].update({"color": "#9467bd", "marker": "^", "size": 3.0, "alpha": 0.5})
    panel = C.default_panel()
    panel.update({"selection": {"time": T1}, "projection": {"name": "Robinson", "central_longitude": 150.0}})
    panel["layers"] = [ms1, ms2]
    cfg["panels"] = [panel]
    return cfg


def _map_track_full() -> dict:
    """トラック 2 層 (sample_besttrack)。A = 発生年 2024〜2025 + 月 7〜10、閾値 (wind ≥ 64、34 未満の手前まで)、
    個別選択、トラック毎の色 tab20、太さ・線種・透明度、先端の矢じり、凡例 (発生日なし)、マスクアウト (pres 以上)、
    観測点 (間隔 2、大きさ、マーカー、wind で色付け: 反転・離散化レベル直接指定・extend、カラーバー、kt → m/s)。
    B = index 0〜2、単色、観測点なし。パネルの凡例 (左上・文字サイズ)、PlateCarree + 範囲。"""
    cfg = C.default_figure_config()
    a = C.default_track_layer("ds0")
    a.update({"lon_var": "lon", "lat_var": "lat", "storm_dim": "storm", "time_var": "time",
              "year_range": [2024, 2025], "month_range": [7, 10],
              "threshold": {"variable": "wind", "op": "ge", "value": 64.0, "end": "until_fail", "end_value": 34.0},
              "storm_pick": [3, 6], "legend": {"show": True, "label_var": None, "with_date": False}})
    a["style"].update({"color_cycle": "tab20", "linewidth": 2.0, "linestyle": "dashed", "alpha": 0.9,
                       "maskout": {"variable": "pres", "below": None, "above": 1005.0},
                       "arrow": {"show": True, "size": 16.0}})
    a["style"]["points"].update({
        "variable": "wind", "size": 24.0, "marker": "D", "every": 2, "reverse_cmap": True,
        "levels": [20.0, 30.0, 40.0, 50.0, 60.0], "extend": "both", "value_scale": 0.514444})
    a["style"]["points"]["colorbar"].update({"label": "wind [m/s]", "location": "bottom", "shrink": 0.7})
    b = C.default_track_layer("ds0")
    b.update({"lon_var": "lon", "lat_var": "lat", "storm_dim": "storm", "storm_range": [0, 2]})
    b["style"].update({"color": "#d62728", "linewidth": 1.0, "alpha": 0.6})
    b["style"]["points"]["show"] = False
    panel = C.default_panel()
    panel.update({"title": "Tracks", "region": {"lon_min": 110.0, "lon_max": 200.0, "lat_min": 0.0, "lat_max": 50.0},
                  "projection": {"name": "PlateCarree", "central_longitude": 155.0}})
    panel["legend"].update({"loc": "upper left", "fontsize": 7})
    panel["layers"] = [a, b]
    cfg["panels"] = [panel]
    return cfg


def _vsec_vector_hatch() -> dict:
    """鉛直断面 (緯度–高度) に fill (経度の範囲平均) + vector (単色、経度を固定、間引き、キー非表示) +
    hatch (経度の範囲平均、マスクアウト)。断面でのベクトル・ハッチの往復。"""
    cfg = C.default_figure_config()
    p = C.default_section_panel()
    p.update({"x_dim": "lat", "y_dim": "level", "selection": {"time": T0},
              "ranges": {"level": [1000.0, 200.0], "lat": [-60.0, 60.0]}})
    p["axis"]["invert_y"] = True
    fill = C.default_fill_layer("ds0", "t")
    fill["averages"] = {"lon": {"op": "mean", "range": [120.0, 150.0]}}
    fill["style"]["levels"] = 15
    vec = C.default_vector_layer("ds0", "u", "v")
    vec["selection"] = {"lon": 140.0}
    vec["style"].update({"color": "#ff7f0e", "stride_x": 2, "stride_y": 1})
    vec["style"]["key"]["show"] = False
    hatch = C.default_hatch_layer("ds0", "u")
    hatch["averages"] = {"lon": {"op": "mean", "range": [120.0, 150.0]}}
    hatch["style"].update({"levels": [8.0, 100.0], "pattern": "\\", "density": 2, "linewidth": 0.8,
                           "color": "#1f77b4"})
    hatch["style"]["maskout"]["above"] = 60.0
    p["layers"] = [fill, vec, hatch]
    cfg["panels"] = [p]
    return cfg



def _dist_hist_ecdf() -> dict:
    """集計 (ヒストグラム・ECDF): 集計する次元と範囲・固定値 (int 座標・座標の無い次元の index)、ビン数と範囲・棒の幅・色・
    枠線・ラベル / ビン境界の直接指定・階段・値の変換 / 補分布の ECDF を第 2 軸に (色・太さ・線種)、軸 (範囲・第 2 軸の
    範囲とラベル・等間隔目盛・補助目盛・目盛線)、凡例、図枠、背景色と直線。"""
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [7.0, 4.5]
    p = C.default_dist_panel()
    p.update({"title": "Model vs obs distribution", "box_aspect": 0.75})
    p["axis"].update({"x_label": "T [K]", "y_label": "Count", "y2_label": "1 - ECDF", "y2_lim": [0.0, 1.0],
                      "x_lim": [270.0, 295.0], "label_fontsize": 11, "tick_fontsize": 9, "x_tick_interval": 5.0,
                      "show_x_minor_ticks": True})
    p["axis"]["grid"].update({"show_y": True, "color": "#999999", "width": 0.6, "linestyle": "--"})
    p["legend"].update({"loc": "upper left", "fontsize": 9})
    p["frame"].update({"show_top": False, "show_right": False})
    p["background"].update({"color": "#fcfcfc",
                            "reflines": [{"orientation": "x", "value": 280.0, "color": "#2ca02c", "linestyle": "dotted",
                                          "label": "280 K"}]})
    h = C.default_hist_layer("ds0")
    h.update({"variable": "model", "agg_dim": "time", "agg_range": ["2024-01-05", "2024-01-30"], "selection": {"member": 3}})
    h["style"].update({"bins": 12, "range": [270.0, 295.0], "histtype": "bar", "rwidth": 0.9, "color": "#1f77b4", "alpha": 0.6,
                       "edge_color": "#222222", "edge_linewidth": 0.8, "label": "member 3"})
    h2 = C.default_hist_layer("ds0")
    h2.update({"variable": "noise", "agg_dim": "time", "selection": {"sample": 1}})
    h2["style"].update({"bins": [265.0, 275.0, 280.0, 285.0, 295.0], "histtype": "step", "color": "#ff7f0e", "alpha": 1.0,
                        "edge_linewidth": 1.2, "edge_color": "#ff7f0e", "label": "noise (scaled)", "value_scale": 5.0,
                        "value_offset": 280.0})
    e = C.default_ecdf_layer("ds0")
    e.update({"variable": "obs", "agg_dim": "time"})
    e["style"].update({"complementary": True, "color": "#d62728", "linewidth": 2.0, "linestyle": "dashed",
                       "label": "1 - ECDF(obs)", "secondary_y": True})
    p["layers"] = [h, h2, e]
    cfg["panels"] = [p]
    return cfg


def _dist_box_violin() -> dict:
    """集計 (箱ひげ・バイオリン、横向き): ひげのパーセンタイル・ノッチ・キャップ幅・平均線・塗り・体裁の詳細 (線・中央値・
    平均・外れ値)・元データの点、IQR 倍率のひげ、バイオリンの分位数・バンド幅 (数値 / silverman)・評価点数・半分・色、
    系列名と凡例、集計する範囲、値の変換。"""
    cfg = C.default_figure_config()
    p = C.default_dist_panel()
    p.update({"title": "Spread by member", "box_orientation": "horizontal"})
    p["axis"].update({"x_label": "T [degC]", "swap_y_sides": True})
    p["legend"].update({"loc": "lower right"})
    b = C.default_box_layer("ds0")
    b.update({"variable": "model", "agg_dim": "time", "selection": {"member": 1}})
    b["style"].update({"label": "m1", "in_legend": True, "width": 0.6, "whis": [5.0, 95.0], "notch": True, "capwidths": 0.3,
                       "showmeans": True, "meanline": True, "fill_color": "#aec7e8", "line_color": "#1f77b4",
                       "line_width": 1.5, "median_color": "#d62728", "median_width": 2.0, "mean_color": "#2ca02c",
                       "mean_width": 1.2, "flier_marker": "D", "flier_size": 4.0, "flier_color": "#9467bd",
                       "show_points": True, "point_jitter": 0.1, "point_size": 8.0, "point_color": "#333333",
                       "point_alpha": 0.5, "value_offset": -273.15})
    b2 = C.default_box_layer("ds0")
    b2.update({"variable": "obs", "agg_dim": "time"})
    b2["style"].update({"whis": 2.0, "showmeans": True, "value_offset": -273.15})
    v = C.default_violin_layer("ds0")
    v.update({"variable": "model", "agg_dim": "time", "agg_range": ["2024-01-10", "2024-02-05"], "selection": {"member": 5}})
    v["style"].update({"label": "m5 (violin)", "in_legend": True, "width": 0.8, "showmeans": True, "showextrema": False,
                       "quantiles": [0.1, 0.9], "bw_method": 0.4, "points": 200, "side": "high", "color": "#ff7f0e",
                       "alpha": 0.4, "show_points": True, "point_jitter": 0.15, "point_size": 5.0, "point_color": "#555555",
                       "point_alpha": 0.3, "value_offset": -273.15})
    v2 = C.default_violin_layer("ds0")
    v2.update({"variable": "obs", "agg_dim": "time"})
    v2["style"].update({"bw_method": "silverman", "side": "low", "showmedians": False, "value_offset": -273.15})
    p["layers"] = [b, b2, v, v2]
    cfg["panels"] = [p]
    return cfg


def _scatter_bubble() -> dict:
    """散布 (散布図 + バブル): x / y / z の変数、描画する次元と範囲、y / z の固定値、色・透明度・マーカー・大きさ・枠線・
    凡例ラベル・y のエラーバー (色・太さ・キャップ)・値の変換、バブルの大きさの範囲と z の値で色付け (離散化・範囲・
    カラーバー)、軸 (範囲・目盛位置とラベル・目盛線・太字)、凡例、図枠、直線 (文字つき)、プロットサイズ 1:1。"""
    cfg = C.default_figure_config()
    p = C.default_scatter_panel()
    p.update({"title": "Obs vs model", "x_variable": "obs", "y_variable": "model", "z_variable": "wind", "box_aspect": 1.0})
    p["axis"].update({"x_label": "obs [K]", "y_label": "model [K]", "x_lim": [270.0, 295.0], "y_lim": [270.0, 295.0],
                      "x_tick_positions": [270.0, 280.0, 290.0], "x_tick_labels": ["270", "280", "290"],
                      "label_weight": "bold"})
    p["axis"]["grid"].update({"show_x": True, "show_y": True})
    p["legend"].update({"loc": "upper left"})
    p["frame"].update({"width": 1.5})
    p["background"].update({"reflines": [{"orientation": "y", "value": 282.0, "color": "#888888", "linestyle": "dashed",
                                          "text": "282 K", "text_fontsize": 8}]})
    sc = C.default_scatter_layer("ds0")
    sc.update({"drawing_dim": "time", "drawing_range": ["2024-01-03", "2024-02-02"], "y_fixed": {"member": 2}})
    sc["style"].update({"color": "#2ca02c", "alpha": 0.8, "marker": "D", "size": 36.0, "edge_color": "#004400",
                        "edge_linewidth": 0.6, "label": "member 2", "y_value_offset": 0.5})
    sc["style"]["errorbar"].update({"y_variable": "sigma", "color": "#2ca02c", "linewidth": 0.8, "capsize": 2.0})
    bb = C.default_bubble_layer("ds0")
    bb.update({"drawing_dim": "time", "y_fixed": {"member": 4}, "z_fixed": {"member": 4}})
    bb["style"].update({"size_min": 20.0, "size_max": 300.0, "use_cmap": True, "cmap": "plasma", "reverse_cmap": True,
                        "vmin": 5.0, "vmax": 8.0, "levels": 6, "extend": "both", "alpha": 0.5, "edge_color": "#000000",
                        "edge_linewidth": 0.3, "label": "member 4 (wind)"})
    bb["style"]["colorbar"].update({"label": "wind [m/s]", "location": "bottom", "shrink": 0.8})
    p["layers"] = [sc, bb]
    cfg["panels"] = [p]
    return cfg


def _agg_hist2d_hexbin() -> dict:
    """集計 2 次元 (hist2d + hexbin): y の固定値、ビン数・集計範囲・確率密度・0 のビン・離散化 (境界の直接指定)・枠線・
    カラーバー / 六角ビン数・空のビンも塗る・対数・カラーマップ・枠線、軸ラベルの体裁、プロットサイズ 1:1。"""
    cfg = C.default_figure_config()
    p = C.default_agg_panel()
    p.update({"title": "Joint distribution", "x_variable": "obs", "y_variable": "model", "box_aspect": 1.0})
    p["axis"].update({"x_label": "obs", "y_label": "model", "label_italic": True, "tick_fontsize": 8})
    h = C.default_hist2d_layer("ds0")
    h.update({"y_fixed": {"member": 2}})
    h["style"].update({"bins_x": 10, "bins_y": 12, "range_x": [270.0, 295.0], "range_y": [270.0, 295.0], "density": True,
                       "cmap": "Blues", "levels": [0.0, 0.005, 0.01, 0.02, 0.04], "extend": "max", "edge_width": 0.4,
                       "edge_color": "#333333"})
    h["style"]["colorbar"].update({"label": "density"})
    x = C.default_hexbin_layer("ds0")
    x.update({"y_fixed": {"member": 3}})
    x["style"].update({"gridsize": 12, "log_counts": True, "mincnt": None, "cmap": "Greens", "edge_width": 0.5,
                       "edge_color": "#ffffff"})
    x["style"]["colorbar"].update({"label": "count (log)", "location": "bottom"})
    p["layers"] = [h, x]
    cfg["panels"] = [p]
    return cfg


def _heatmap_full() -> dict:
    """heatmap (行列サンプル B、x / y の次元を入れ替え): 境界の直接指定・反転・extend・ゼロ近傍を白に・正方形セル・
    セルの注記・カラーバー (左・長さ・厚み・目盛の反対側)・マスクアウト・軸 (反転・左右)・ラベルの体裁・目盛の回転 (パネル側)・
    目盛位置の直接指定・図枠・背景色・プロットサイズ 1:1。"""
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [6.0, 5.0]
    p = C.default_heatmap_panel()
    p.update({"title": "Matrix B", "dataset_id": "ds0", "variable": "B", "x_dim": "y", "y_dim": "x",
              "xtick_rotation": 45.0, "box_aspect": 1.0})
    p["style"].update({"cmap": "RdBu", "reverse_cmap": True, "levels": [-2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0],
                       "extend": "min", "zero_white": True, "aspect": "equal"})
    p["style"]["maskout"].update({"above": 1.9})
    p["style"]["annotate"].update({"show": True, "fmt": "%.1f", "fontsize": 6, "color": "#202020"})
    p["style"]["colorbar"].update({"label": "B", "location": "left", "shrink": 0.9, "aspect": 25.0, "tick_fontsize": 8,
                                   "flip_ticks": True})
    p["axis"].update({"x_label": "y index", "y_label": "x index", "invert_y": True, "swap_y_sides": True,
                      "label_fontsize": 10, "tick_fontsize": 8, "y_tick_positions": [0.0, 3.0, 6.0, 9.0]})
    p["frame"].update({"width": 1.0, "color": "#444444"})
    p["background"].update({"color": "#f5f5f5"})
    cfg["panels"] = [p]
    return cfg


def _heatmap_range() -> dict:
    """heatmap (座標の無い行列): レベル数と値の範囲・値の変換・注記の既定書式。"""
    cfg = C.default_figure_config()
    p = C.default_heatmap_panel()
    p.update({"title": "A (bare dims)", "dataset_id": "ds0", "variable": "A", "x_dim": "x", "y_dim": "y",
              "ytick_rotation": 90.0})
    p["style"].update({"cmap": "viridis", "levels": 9, "vmin": -1.0, "vmax": 1.0, "extend": "neither", "value_scale": 1.0,
                       "value_offset": 0.0})
    p["style"]["annotate"].update({"show": True})
    p["style"]["colorbar"].update({"label": "A", "pad": 0.08})
    cfg["panels"] = [p]
    return cfg


def _line_bundle_stack() -> dict:
    """1 次元プロット (経度軸) のライン (束) とスタックプロット: 束ねる次元 (レベル / 緯度)・範囲平均 (cos 重み)・固定値・
    束の体裁・統計線 4 本 (平均の線・分位の帯 + 縁の線・±kσ の帯・分位 1 本) と 2 本 (最小と最大の線)・マーカーだけの束・
    第 2 軸、スタックの変数 (積み順)・ベースライン・各変数の色・透明度・第 2 軸。"""
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [8.0, 4.5]
    p = C.default_line_panel()
    p.update({"title": "Bundle and stack", "x_dim": "lon", "selection": {"time": T1}})
    p["axis"].update({"x_label": "lon", "y_label": "T [K]", "y2_label": "U + V (stacked) / U", "tight_x": True})
    p["legend"].update({"loc": "upper right", "fontsize": 8})
    lb = C.default_line_bundle_layer("ds0", "t", "level")
    lb["averages"] = {"lat": {"op": "weighted_mean", "range": [20.0, 50.0]}}
    lb["style"].update({"color": "#7f7f7f", "linewidth": 0.6, "alpha": 0.4, "label": "levels"})
    lb["summaries"] = [
        {"stat": "mean", "style": {"color": "#000000", "linewidth": 2.0, "linestyle": "solid", "label": "mean"}},
        {"stat": "pct_range", "q_low": 10.0, "q_high": 90.0, "draw": "band_lines",
         "style": {"color": "#1f77b4", "linewidth": 1.0, "linestyle": "dashed", "alpha": 0.2, "label": "p10-p90"}},
        {"stat": "std_range", "k_std": 1.5, "draw": "band", "style": {"color": "#d62728", "alpha": 0.15}},
        {"stat": "percentile", "q_low": 50.0, "style": {"color": "#2ca02c", "linewidth": 1.0, "linestyle": "dotted"}},
    ]
    lb2 = C.default_line_bundle_layer("ds0", "u", "lat")
    lb2["selection"] = {"level": 850.0}
    lb2["style"].update({"color": "#17becf", "linewidth": 0.5, "linestyle": "None", "marker": ".", "marker_size": 3.0,
                         "alpha": 0.3, "secondary_y": True, "value_scale": 0.5})
    lb2["summaries"] = [{"stat": "minmax", "draw": "lines",
                         "style": {"color": "#17becf", "linewidth": 1.5, "label": "min-max u/2"}}]
    sp = C.default_stackplot_layer("ds0", ["u", "v"])
    sp["selection"] = {"level": 500.0, "lat": 35.0}
    sp["style"].update({"alpha": 0.5, "baseline": "sym", "colors": ["#ff7f0e", "#9467bd"], "secondary_y": True})
    p["layers"] = [lb, lb2, sp]
    cfg["panels"] = [p]
    return cfg

def _unmapped_items() -> dict:
    """写せない項目: dpi、box_aspect、レイヤーの範囲平均、vmin だけ、凡例、断面の経路。"""
    cfg = C.default_figure_config()
    cfg["figure"]["dpi"] = 200
    panel = C.default_panel()
    panel.update({"selection": {"time": T0}, "box_aspect": 0.5})
    panel["legend"]["loc"] = "upper left"
    panel["map"]["section_paths"] = [{"panel_id": "1"}]
    fill = _fill("t", vmin=240.0)
    fill["averages"] = {"lon": {"op": "mean", "range": [0.0, 100.0]}}
    panel["layers"] = [fill]
    cfg["panels"] = [panel]
    return cfg


# ---------------------------------------------------------------- 補助

@pytest.fixture(scope="module")
def sample_1d_time_path(tmp_path_factory) -> str:
    """1 次元の時系列サンプル (obs / model、time 30 日)。examples/line_timeseries.json が参照する。"""
    from scripts.make_sample_1d_data import create_time_dataset
    path = tmp_path_factory.mktemp("d1") / "sample_1d_time.nc"
    create_time_dataset(str(path))
    return str(path)


@pytest.fixture(scope="module")
def sample_1d_x_path(tmp_path_factory) -> str:
    """役割の無い次元 x の 1 次元サンプル (y1 / y2 / y_gap)。"""
    from scripts.make_sample_1d_data import create_x_dataset
    path = tmp_path_factory.mktemp("d1") / "sample_1d_x.nc"
    create_x_dataset(str(path))
    return str(path)


@pytest.fixture(scope="module")
def sample_matrix_path(tmp_path_factory) -> str:
    """無次元の行列サンプル (A / B、x / y 10 点)。examples/heatmap_matrix.json が参照する。"""
    from scripts.make_sample_2d_data import create_matrix_dataset
    path = tmp_path_factory.mktemp("d2") / "sample_matrix.nc"
    create_matrix_dataset(str(path))
    return str(path)


@pytest.fixture(scope="module")
def sample_matrix_bare_path(tmp_path_factory) -> str:
    """座標の無い行列サンプル。"""
    from scripts.make_sample_2d_data import create_baredims_dataset
    path = tmp_path_factory.mktemp("d2") / "sample_matrix_baredims.nc"
    create_baredims_dataset(str(path))
    return str(path)


@pytest.fixture(scope="module")
def series_path(tmp_path_factory) -> str:
    """集計・散布用の合成時系列: obs(time)、model(time, member)、sigma(time)、wind(time, member)、
    noise(time, sample) (sample は座標の無い次元)。member は int 座標。"""
    rng = np.random.default_rng(7)
    n, m = 40, 5
    time = np.datetime64("2024-01-01", "ns") + np.arange(n) * np.timedelta64(1, "D")
    obs = 280.0 + 5.0 * np.sin(np.arange(n) / 6.0) + rng.normal(0.0, 1.0, n)
    model = obs[:, None] + rng.normal(0.0, 1.5, (n, m)) + np.linspace(-1.0, 1.0, m)[None, :]
    ds = xr.Dataset(
        {"obs": (("time",), obs, {"units": "K", "long_name": "observed"}),
         "model": (("time", "member"), model, {"units": "K", "long_name": "model"}),
         "sigma": (("time",), 0.5 + rng.random(n), {"units": "K"}),
         "wind": (("time", "member"), 5.0 + 3.0 * rng.random((n, m)), {"units": "m/s"}),
         "noise": (("time", "sample"), rng.normal(0.0, 1.0, (n, 3)))},
        coords={"time": time, "member": np.arange(1, m + 1)})
    path = tmp_path_factory.mktemp("series") / "series.nc"
    ds.to_netcdf(path)
    return str(path)


@pytest.fixture(scope="module")
def ds1_time(shifted_time_sample_path) -> str:
    with xr.open_dataset(shifted_time_sample_path) as ds:
        return str(np.datetime_as_string(ds["time"].values[2], unit="s"))


def _entries(sample_path, second=None) -> list[dict]:
    out = [{"id": "ds0", "path": sample_path}]
    if second:
        out.append({"id": "ds1", "path": second})
    return out


def _inject_and_run(monkeypatch, state: dict, runs: int = 2, at=None):
    """build_state の結果を AppTest に注入して run し、(AppTest, アプリが render に渡した figure_config) を返す。
    at を渡すと既存の AppTest を続けて run する (パネルの切り替えなど)。"""
    from streamlit.testing.v1 import AppTest
    captured: dict = {}
    orig = mc_render.render_figure

    def spy(figure_config, datasets, **kw):
        captured["fc"] = copy.deepcopy(figure_config)
        return orig(figure_config, datasets, **kw)
    monkeypatch.setattr(mc_render, "render_figure", spy)
    if at is None:
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=240)
    for k, v in state.items():
        at.session_state[k] = v
    for _ in range(runs):
        at.run()
    assert not at.exception, at.exception[0].message
    return at, captured.get("fc")


def _png(fc: dict, datasets: dict) -> np.ndarray:
    import matplotlib.pyplot as plt
    fig = mc_render.render_figure(fc, datasets)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=72)
    plt.close(fig)
    buf.seek(0)
    return plt.imread(buf)


# 絵を変えうる注記 (これが付く場合は fc との画素比較ではなく expected との画素比較にする。
# 例: PlateCarree + 範囲の中心経度は範囲の中央に置き換わり、経緯線の破線の位相などが僅かに変わる)
_VISUAL_NOTES = {"clon_region_center", "region_forced", "font_missing", "cmap_unknown", "levels_too_few",
                 "levels_with_range", "extend_single_color", "clamped", "layer_time_fixed",
                 "time_label_text", "value_default", "time_default_first"}

_CASES = {
    "example": lambda t: _example(),
    "kitchen_sink": lambda t: _kitchen_sink(),
    "contour_single_level": lambda t: _contour_single_level(),
    "robinson": lambda t: _robinson(),
    "polar": lambda t: _polar(),
    "two_panels": _two_panels,
    "vsec_lon_height": lambda t: _vsec_lon_height(),
    "vsec_lat_height": lambda t: _vsec_lat_height(),
    "vsec_great_circle": lambda t: _vsec_great_circle(),
    "tsec_time_height": lambda t: _tsec_time_height(),
    "tsec_time_lon": lambda t: _tsec_time_lon(),
    "section_example": lambda t: _section_example(),
    "multi_panel_example": lambda t: _multi_panel_example(),
    "map_and_section": lambda t: _map_and_section(),
    "curvi_grid_row": lambda t: _curvi_grid_row(),
    "curvi_grid_col": lambda t: _curvi_grid_col(),
    "curvi_parallel": lambda t: _curvi_parallel(),
    "curvi_meridian": lambda t: _curvi_meridian(),
    "curvi_map_and_great_circle": lambda t: _curvi_map_and_great_circle(),
    "line_example": lambda t: _line_example(),
    "line_time_series": lambda t: _line_time_series(),
    "line_lon_profile": lambda t: _line_lon_profile(),
    "line_bars_bands": lambda t: _line_bars_bands(),
    "map_vector_example": lambda t: _map_vector_example(),
    "map_track_example": lambda t: _map_track_example(),
    "map_vector_stream_hatch": lambda t: _map_vector_stream_hatch(),
    "map_scatter_points": lambda t: _map_scatter_points(),
    "map_track_full": lambda t: _map_track_full(),
    "vsec_vector_hatch": lambda t: _vsec_vector_hatch(),
    "dist_example": lambda t: _example_fc("dist_histogram"),
    "scatter_example": lambda t: _example_fc("scatter_points"),
    "agg_example": lambda t: _example_fc("agg_hist2d"),
    "heatmap_example": lambda t: _example_fc("heatmap_matrix"),
    "dist_hist_ecdf": lambda t: _dist_hist_ecdf(),
    "dist_box_violin": lambda t: _dist_box_violin(),
    "scatter_bubble": lambda t: _scatter_bubble(),
    "agg_hist2d_hexbin": lambda t: _agg_hist2d_hexbin(),
    "heatmap_full": lambda t: _heatmap_full(),
    "heatmap_range": lambda t: _heatmap_range(),
    "line_bundle_stack": lambda t: _line_bundle_stack(),
}
# 1 つ目のファイル (ds0) が sample_atmos でない変種 (2 次元座標格子のサンプル、1 次元のサンプル)
_PRIMARY_FILE = {**{c: "curvilinear" for c in _CASES if c.startswith("curvi_")},
                 "line_example": "1d_time", "line_bars_bands": "1d_x",
                 "map_track_example": "track", "map_track_full": "track",
                 "dist_example": "1d_time", "scatter_example": "1d_time", "agg_example": "1d_time",
                 "heatmap_example": "matrix", "heatmap_full": "matrix", "heatmap_range": "matrix_bare",
                 "dist_hist_ecdf": "series", "dist_box_violin": "series", "scatter_bubble": "series",
                 "agg_hist2d_hexbin": "series"}
# 2 つ目のファイル (ds1) を使う変種
_SECOND_FILE = {"two_panels": "shifted", "vsec_lon_height": "terrain", "curvi_grid_row": "curvi_terrain"}


# ---------------------------------------------------------------- 往復

@pytest.mark.parametrize("case", list(_CASES))
def test_roundtrip_matches_expected_and_pixels(case, sample_path, shifted_time_sample_path, terrain_sample_path,
                                               curvilinear_sample_path, curvilinear_terrain_path,
                                               sample_1d_time_path, sample_1d_x_path, track_sample_path,
                                               track_sample_copy_path, sample_matrix_path, sample_matrix_bare_path,
                                               series_path, ds1_time, monkeypatch):
    fc = _CASES[case](ds1_time)
    primary = {"curvilinear": curvilinear_sample_path, "1d_time": sample_1d_time_path,
               "1d_x": sample_1d_x_path, "track": track_sample_path, "matrix": sample_matrix_path,
               "matrix_bare": sample_matrix_bare_path, "series": series_path}.get(_PRIMARY_FILE.get(case), sample_path)
    second = {"shifted": shifted_time_sample_path, "terrain": terrain_sample_path,
              "curvi_terrain": curvilinear_terrain_path}.get(_SECOND_FILE.get(case))
    entries = _entries(primary, second)
    # 主スレッドではトラックのサンプルを AppTest と別のファイルで開く (NC_STRING 入りの同じファイルを
    # 主スレッドで開閉すると segfault、conftest.track_sample_copy_path)。内容は同じ
    main_primary = track_sample_copy_path if _PRIMARY_FILE.get(case) == "track" else primary
    datasets, *_ = cli.open_datasets(_entries(main_primary, second), fc)
    result = H.build_state(fc, entries, datasets)
    assert result.unmapped == [], result.unmapped
    at, app_fc = _inject_and_run(monkeypatch, result.state)
    assert app_fc is not None, [e.value for e in at.error]
    assert len(app_fc["panels"]) == len(fc["panels"])          # 選択中でないパネルも最初から描かれる
    diffs = H.compare_configs(result.expected, app_fc)
    assert diffs == [], diffs
    # 2 枚目以降のパネルは最初は panel_cfg の控えで描かれる → 編集対象に切り替えて widget から組み立て直しても同じ
    for i in range(1, len(fc["panels"])):
        at.session_state["panel_edit"] = i
        at, app_fc_i = _inject_and_run(monkeypatch, {}, runs=1, at=at)
        diffs = H.compare_configs(result.expected, app_fc_i)
        assert diffs == [], (i, diffs)
    # 予想した figure_config の絵とアプリの絵は常に一致。見た目を変えない注記しか無ければ、
    # 元の figure_config の絵 (= CLI の render) ともピクセル一致する (封筒の図をそのまま手直しできる)
    b = _png(app_fc, datasets)
    e = _png(result.expected, datasets)
    assert e.shape == b.shape and np.array_equal(e, b), f"{case}: expected と app の絵が違う"
    if not any(code in _VISUAL_NOTES for code, _ in result.notes):
        a = _png(fc, datasets)
        assert a.shape == b.shape and np.array_equal(a, b), f"{case}: fc と app の絵が違う"
    else:
        assert case == "example" or case == "polar", case      # 絵を変えうる注記が付く変種はこの 2 つだけ


def test_roundtrip_notes(sample_path, ds1_time, shifted_time_sample_path):
    datasets, *_ = cli.open_datasets(_entries(sample_path), _kitchen_sink())
    r = H.build_state(_kitchen_sink(), _entries(sample_path), datasets)
    assert [c for c, _ in r.notes] == ["panel_selection_to_layers"]
    r = H.build_state(_example(), _entries(sample_path), datasets)
    assert [(c, p["value"]) for c, p in r.notes] == [("clon_region_center", "150")]
    r = H.build_state(_polar(), _entries(sample_path), datasets)
    assert {c for c, _ in r.notes} == {"panel_selection_to_layers", "region_forced"}
    assert r.expected["panels"][0]["region"] == {"lon_min": 0.0, "lon_max": 360.0, "lat_min": 0.0, "lat_max": 90.0}
    for code in {c for c, _ in r.notes}:
        assert code in H.HYDRATE_NOTE_LABELS
    # 断面: 格子に無い範囲は格子点に丸める (選ばれる格子点は同じなので絵は変わらない)、固定する緯度はレイヤー側
    r = H.build_state(_vsec_lat_height(), _entries(sample_path), datasets)
    assert [(c, p["snapped"]) for c, p in r.notes] == [("range_snapped", "850〜300")]
    assert r.expected["panels"][0]["ranges"] == {"level": [850.0, 300.0]}
    r = H.build_state(_section_example(), _entries(sample_path), datasets)
    assert [(c, p["dims"]) for c, p in r.notes] == [("panel_selection_to_layers", "lat")]
    assert r.expected["panels"][0]["layers"][0]["selection"] == {"lat": 35.0}
    # 固定値がある次元の範囲平均は render が使わない → 固定値のまま開く (注記)
    fc = _tsec_time_height()
    fc["panels"][0]["layers"][1]["selection"] = {"lat": 35.0}
    r = H.build_state(fc, _entries(sample_path), datasets)
    assert ("average_ignored_fixed", {"path": "panels[0].layers[1].averages.lat"}) in r.notes
    assert r.expected["panels"][0]["layers"][1]["averages"] == {"lon": {"op": "mean", "range": [130.0, 150.0]}}


def test_unmapped_items_are_listed_and_app_still_opens(sample_path, monkeypatch):
    fc = _unmapped_items()
    entries = _entries(sample_path)
    datasets, *_ = cli.open_datasets(entries, fc)
    r = H.build_state(fc, entries, datasets)
    assert r.unmapped == ["figure.dpi", "panels[0].box_aspect", "panels[0].layers[0].averages.lon",
                          "panels[0].layers[0].style.vmin", "panels[0].legend.loc",
                          "panels[0].map.section_paths[0]"]
    at, app_fc = _inject_and_run(monkeypatch, r.state)
    assert app_fc is not None
    assert H.compare_configs(r.expected, app_fc) == []
    assert app_fc["figure"]["dpi"] == 100 and app_fc["panels"][0]["layers"][0]["style"]["vmin"] is None


def test_unsupported_and_missing_values_raise(sample_path):
    entries = _entries(sample_path)
    datasets, *_ = cli.open_datasets(entries, None)
    sec = C.default_figure_config()
    sec["panels"] = [C.default_section_panel()]
    sec["panels"][0]["layers"] = [C.default_map_scatter_layer("ds0", "t")]     # 断面に地図の散布図は無い
    with pytest.raises(H.HydrateError, match="map_scatter"):
        H.build_state(sec, entries, datasets)
    bundle = C.default_figure_config()
    bundle["panels"][0]["layers"] = [{"kind": "line_bundle", "dataset_id": "ds0"}]   # 未対応の kind
    with pytest.raises(H.HydrateError, match="line_bundle"):
        H.build_state(bundle, entries, datasets)
    bad_time = C.default_figure_config()
    bad_time["panels"][0]["selection"] = {"time": "1999-01-01"}
    bad_time["panels"][0]["layers"] = [_fill("t")]
    with pytest.raises(H.HydrateError, match="1999-01-01"):
        H.build_state(bad_time, entries, datasets)
    bad_level = C.default_figure_config()
    bad_level["panels"][0]["layers"] = [_fill("t")]
    bad_level["panels"][0]["layers"][0]["selection"] = {"level": 123.0}
    with pytest.raises(H.HydrateError, match="123"):
        H.build_state(bad_level, entries, datasets)
    grid = C.default_figure_config()
    grid["panels"] = [C.default_panel(), C.default_panel()]
    for p in grid["panels"]:
        p["layers"] = [_fill("t")]
    with pytest.raises(H.HydrateError, match="2"):
        H.build_state(grid, entries, datasets)


def test_section_errors(sample_path):
    """断面で画面に無い指定: 1 次元格子の等緯度線経路、鉛直でない y_dim、使えない地形の変数、格子点の無い範囲、
    画面に無い時間断面の軸の組。"""
    entries = _entries(sample_path)
    datasets, *_ = cli.open_datasets(entries, None)

    def build(fn):
        fc = fn()
        return fc, lambda: H.build_state(fc, entries, datasets)

    fc, run = build(_vsec_great_circle)
    fc["panels"][0]["section_path"] = {"kind": "parallel", "lat": 35.0, "lon_range": [100.0, 200.0], "npoints": None}
    with pytest.raises(H.HydrateError, match="parallel"):
        run()
    fc, run = build(_vsec_lat_height)
    fc["panels"][0]["y_dim"] = "lat"
    fc["panels"][0]["x_dim"] = "lon"
    with pytest.raises(H.HydrateError, match="level"):
        run()
    fc, run = build(_vsec_lat_height)
    fc["panels"][0]["terrain"].update({"show": True, "method": "surface_pressure", "dataset_id": "ds0", "variable": "t"})
    with pytest.raises(H.HydrateError, match="ds0: t"):
        run()
    fc, run = build(_vsec_lat_height)
    fc["panels"][0]["ranges"] = {"level": [50.0, 100.0]}
    with pytest.raises(H.HydrateError, match="50"):
        run()
    fc, run = build(_tsec_time_height)
    fc["panels"][0]["x_dim"], fc["panels"][0]["y_dim"] = "level", "time"
    with pytest.raises(H.HydrateError, match="x_dim = level"):
        run()
    fc, run = build(_tsec_time_height)
    fc["panels"][0]["ranges"] = {"time": ["2030-01-01", "2030-01-02"]}
    with pytest.raises(H.HydrateError, match="2030"):
        run()


def test_curvilinear_section_errors(curvilinear_sample_path):
    """2 次元座標格子で画面に無い指定: x_dim に経緯度の座標名 (格子の次元 y / x ではない)、
    時間断面 (2 次元座標格子では画面に出ない)、1 次元格子向けの x_dim。"""
    entries = _entries(curvilinear_sample_path)
    datasets, *_ = cli.open_datasets(entries, None)
    fc = _curvi_grid_row()
    fc["panels"][0]["x_dim"] = "lon"
    fc["panels"][0]["terrain"] = C.default_section_panel()["terrain"]
    with pytest.raises(H.HydrateError, match="y, x"):
        H.build_state(fc, entries, datasets)
    fc = _curvi_grid_col()
    fc["panels"][0].update({"x_dim": "time", "y_dim": "lev", "selection": {}})
    with pytest.raises(H.HydrateError, match=r"panels\[0\]"):
        H.build_state(fc, entries, datasets)


def test_line_errors(sample_path, sample_1d_x_path):
    """1 次元プロットで画面に無い指定: 座標の無い x_dim、プロット軸を持たない変数、2 つの値でない範囲、
    エラーバーの変数が軸を持たない、2 つ目の変数が無い。"""
    entries = _entries(sample_path)
    datasets, *_ = cli.open_datasets(entries, None)
    fc = _line_time_series()
    fc["panels"][0]["x_dim"] = "nope"
    with pytest.raises(H.HydrateError, match="nope"):
        H.build_state(fc, entries, datasets)
    fc = _line_time_series()
    fc["panels"][0]["axis"]["y_lim"] = [1.0]
    with pytest.raises(H.HydrateError, match="y_lim"):
        H.build_state(fc, entries, datasets)
    entries = _entries(sample_1d_x_path)
    datasets, *_ = cli.open_datasets(entries, None)
    fc = _line_bars_bands()
    fc["panels"][0]["layers"][0]["variable"] = "x"
    with pytest.raises(H.HydrateError, match="1 次元プロット|1-D plot"):
        H.build_state(fc, entries, datasets)
    fc = _line_bars_bands()
    fc["panels"][0]["layers"][1]["style"]["errorbar"]["variable"] = "x"
    with pytest.raises(H.HydrateError, match="errorbar"):
        H.build_state(fc, entries, datasets)
    fc = _line_bars_bands()
    fc["panels"][0]["layers"][2]["variable_upper"] = "nope"
    with pytest.raises(H.HydrateError, match="nope"):
        H.build_state(fc, entries, datasets)


def test_map_layer_errors(sample_path, track_sample_copy_path, sample_1d_x_path):
    """地図の残りのレイヤー (hatch / vector / stream / map_scatter / track) の HydrateError。"""
    entries = _entries(sample_path)
    datasets, *_ = cli.open_datasets(entries, None)
    fc = _map_vector_stream_hatch()
    fc["panels"][0]["layers"][1]["v_variable"] = "nope"
    with pytest.raises(H.HydrateError, match="水平面図|horizontal map"):
        H.build_state(fc, entries, datasets)
    fc = _map_vector_stream_hatch()
    fc["panels"][0]["layers"][1]["v_dataset_id"] = "ds9"
    with pytest.raises(H.HydrateError, match="ds9"):
        H.build_state(fc, entries, datasets)
    fc = _map_vector_stream_hatch()
    fc["panels"][0]["layers"][3]["style"]["levels"] = [1.0]
    with pytest.raises(H.HydrateError, match="ハッチ|hatch"):
        H.build_state(fc, entries, datasets)
    fc = _map_scatter_points()
    fc["panels"][0]["layers"][0]["variable"] = "nope"
    with pytest.raises(H.HydrateError, match="散布図|scatter"):
        H.build_state(fc, entries, datasets)
    fc = _tsec_time_height()
    fc["panels"][0]["layers"].append(C.default_vector_layer("ds0", "u", "v"))
    with pytest.raises(H.HydrateError, match="時間断面|time section"):
        H.build_state(fc, entries, datasets)
    # トラック: 経度の変数が候補に無い / 経度・緯度の変数が無いファイル
    tr_entries = _entries(track_sample_copy_path)
    tr_datasets, *_ = cli.open_datasets(tr_entries, None)
    fc = _map_track_full()
    fc["panels"][0]["layers"][0]["lon_var"] = "wind"
    with pytest.raises(H.HydrateError, match="候補|candidates"):
        H.build_state(fc, tr_entries, tr_datasets)
    fc = _map_track_full()                                   # 経度・緯度の変数が無いファイル (1 次元の x だけ)
    x_entries = _entries(sample_1d_x_path)
    x_datasets, *_ = cli.open_datasets(x_entries, None)
    with pytest.raises(H.HydrateError, match="経度・緯度|longitude/latitude"):
        H.build_state(fc, x_entries, x_datasets)


def test_map_layer_unmapped(sample_path, track_sample_copy_path):
    """画面に出ない側の項目は写せない項目: 単色ベクトルのカラーマップ・非表示のキーのラベル、枠線なしの枠線の色、
    矢じりなしの矢じりの大きさ、候補に無い閾値の変数。"""
    entries = _entries(sample_path)
    datasets, *_ = cli.open_datasets(entries, None)
    fc = _map_vector_stream_hatch()
    vec = fc["panels"][0]["layers"][1]
    vec["style"].update({"use_cmap": False, "color": "#000000", "cmap": "magma", "edge_width": 0.0,
                         "edge_color": "#ff0000"})
    vec["style"]["key"]["show"] = False
    r = H.build_state(fc, entries, datasets)
    assert {u for u in r.unmapped if "layers[1]" in u} == {
        "panels[0].layers[1].style.cmap", "panels[0].layers[1].style.reverse_cmap", "panels[0].layers[1].style.vmin",
        "panels[0].layers[1].style.vmax", "panels[0].layers[1].style.levels", "panels[0].layers[1].style.extend",
        "panels[0].layers[1].style.edge_color", "panels[0].layers[1].style.colorbar.label",
        "panels[0].layers[1].style.colorbar.location", "panels[0].layers[1].style.colorbar.shrink",
        "panels[0].layers[1].style.key.label", "panels[0].layers[1].style.key.x", "panels[0].layers[1].style.key.y",
        "panels[0].layers[1].style.key.labelpos", "panels[0].layers[1].style.key.fontsize"}
    assert r.expected["panels"][0]["layers"][1]["style"]["key"]["length"] == 20.0
    tr_entries = _entries(track_sample_copy_path)
    tr_datasets, *_ = cli.open_datasets(tr_entries, None)
    fc = _map_track_full()
    a = fc["panels"][0]["layers"][0]
    a["style"]["arrow"] = {"show": False, "size": 20.0}
    a["threshold"]["variable"] = "name"
    r = H.build_state(fc, tr_entries, tr_datasets)
    assert r.unmapped == ["panels[0].layers[0].style.arrow.size", "panels[0].layers[0].threshold.end",
                          "panels[0].layers[0].threshold.end_value", "panels[0].layers[0].threshold.value",
                          "panels[0].layers[0].threshold.variable"]
    assert r.expected["panels"][0]["layers"][0]["threshold"] == C.default_track_layer("")["threshold"]



def test_rest_errors(sample_path, series_path, sample_matrix_path):
    """集計・散布・集計 2 次元・heatmap・ライン (束)・スタックプロットの HydrateError: モードが出ないデータ、描画タイプの混在、
    agg_dim・固定値・drawing_dim・z・エラーバーの変数、heatmap の緯度経度データと次元、bundle_dim、variables、統計線の本数。"""
    atmos = _entries(sample_path)
    ds_atmos, *_ = cli.open_datasets(atmos, None)
    ser = _entries(series_path)
    ds_ser, *_ = cli.open_datasets(ser, None)

    def dist(*layers):
        cfg = C.default_figure_config()
        cfg["panels"] = [C.default_dist_panel()]
        cfg["panels"][0]["layers"] = list(layers)
        return cfg

    hist = C.default_hist_layer("ds0")
    hist.update({"variable": "obs", "agg_dim": "time"})
    with pytest.raises(H.HydrateError, match="緯度経度の次元を持たない変数"):        # sample_atmos に非地理の変数は無い
        H.build_state(dist(hist), atmos, ds_atmos)
    box = C.default_box_layer("ds0")
    box.update({"variable": "obs", "agg_dim": "time"})
    with pytest.raises(H.HydrateError, match="同じパネルに描けません"):
        H.build_state(dist(hist, box), ser, ds_ser)
    bad = C.default_hist_layer("ds0")
    bad.update({"variable": "model", "agg_dim": "lat"})
    with pytest.raises(H.HydrateError, match="agg_dim"):
        H.build_state(dist(bad), ser, ds_ser)
    bad["agg_dim"] = "member"                                       # time の固定値が無い
    with pytest.raises(H.HydrateError, match="固定値が必要"):
        H.build_state(dist(bad), ser, ds_ser)
    bad.update({"agg_dim": "time", "selection": {"member": 9}})
    with pytest.raises(H.HydrateError, match="member = 9"):
        H.build_state(dist(bad), ser, ds_ser)

    sc_cfg = _scatter_bubble()
    sc_cfg["panels"][0]["layers"][0]["drawing_dim"] = "member"      # obs に member は無い
    with pytest.raises(H.HydrateError, match="drawing_dim"):
        H.build_state(sc_cfg, ser, ds_ser)
    sc_cfg = _scatter_bubble()
    sc_cfg["panels"][0]["z_variable"] = None
    with pytest.raises(H.HydrateError, match="z_variable"):
        H.build_state(sc_cfg, ser, ds_ser)
    sc_cfg = _scatter_bubble()
    sc_cfg["panels"][0]["layers"][0]["style"]["errorbar"]["y_variable"] = "nope"
    with pytest.raises(H.HydrateError, match="エラーバー"):
        H.build_state(sc_cfg, ser, ds_ser)
    sc_cfg = _scatter_bubble()
    sc_cfg["panels"][0]["x_variable"] = "nope"
    with pytest.raises(H.HydrateError, match="x_variable"):
        H.build_state(sc_cfg, ser, ds_ser)

    hm = _heatmap_full()
    with pytest.raises(H.HydrateError, match="categorical heatmap"):
        H.build_state(hm, atmos, ds_atmos)
    mat = _entries(sample_matrix_path)
    ds_mat, *_ = cli.open_datasets(mat, None)
    hm["panels"][0]["y_dim"] = "y"
    with pytest.raises(H.HydrateError, match="x_dim / y_dim"):
        H.build_state(hm, mat, ds_mat)
    hm = _heatmap_full()
    hm["panels"][0]["style"]["levels"] = [1.0]
    with pytest.raises(H.HydrateError, match="2 つ以上"):
        H.build_state(hm, mat, ds_mat)

    lb = _line_bundle_stack()
    lb["panels"][0]["layers"][0]["bundle_dim"] = "lon"               # プロット軸は束ねられない
    with pytest.raises(H.HydrateError, match="bundle_dim"):
        H.build_state(lb, atmos, ds_atmos)
    lb = _line_bundle_stack()
    lb["panels"][0]["layers"][2]["variables"] = []
    with pytest.raises(H.HydrateError, match="variables"):
        H.build_state(lb, atmos, ds_atmos)
    lb = _line_bundle_stack()
    lb["panels"][0]["layers"][0]["summaries"] = [{"stat": "mean"}] * 7
    with pytest.raises(H.HydrateError, match="6 本"):
        H.build_state(lb, atmos, ds_atmos)
    lb = _line_bundle_stack()
    lb["panels"][0]["layers"][0]["summaries"] = [{"stat": "mode"}]
    with pytest.raises(H.HydrateError, match="統計量"):
        H.build_state(lb, atmos, ds_atmos)


def test_rest_unmapped(sample_path, series_path, sample_matrix_path):
    """画面に無い側の項目は写せない項目: 階段のヒストグラムの棒の幅、ECDF の透明度、キャップ無しのキャップ幅、離散化と
    併用できない対数、heatmap の origin・対数軸・目盛線・axis 側の回転、統計線の使わない分位・1 本の統計線の描き方。"""
    ser = _entries(series_path)
    ds_ser, *_ = cli.open_datasets(ser, None)
    fc = _dist_hist_ecdf()
    layers = fc["panels"][0]["layers"]
    layers[1]["style"]["rwidth"] = 0.5                       # 階段 (step) に棒の幅は無い
    layers[2]["style"]["alpha"] = 0.5                        # ECDF に透明度の widget は無い
    r = H.build_state(fc, ser, ds_ser)
    assert r.unmapped == ["panels[0].layers[1].style.rwidth", "panels[0].layers[2].style.alpha"]
    assert r.expected["panels"][0]["layers"][1]["style"]["rwidth"] is None
    fc = _dist_box_violin()
    fc["panels"][0]["layers"][0]["style"]["showcaps"] = False
    r = H.build_state(fc, ser, ds_ser)
    assert r.unmapped == ["panels[0].layers[0].style.capwidths"]
    fc = _agg_hist2d_hexbin()
    fc["panels"][0]["layers"][0]["style"]["log_counts"] = True   # 離散化していると対数は画面に無い
    r = H.build_state(fc, ser, ds_ser)
    assert r.unmapped == ["panels[0].layers[0].style.log_counts"]
    assert r.expected["panels"][0]["layers"][0]["style"]["log_counts"] is False
    assert r.state["hx_log_agg0_1"] is True                  # hexbin (離散化なし) の対数は写る

    mat = _entries(sample_matrix_path)
    ds_mat, *_ = cli.open_datasets(mat, None)
    fc = _heatmap_full()
    fc["panels"][0]["style"]["origin"] = "lower"
    fc["panels"][0]["axis"].update({"log_y": True, "x_tick_rotation": 30.0, "show_x_minor_ticks": True})
    fc["panels"][0]["axis"]["grid"]["show_x"] = True
    r = H.build_state(fc, mat, ds_mat)
    assert r.unmapped == ["panels[0].axis.grid.show_x", "panels[0].axis.log_y", "panels[0].axis.show_x_minor_ticks",
                          "panels[0].axis.x_tick_rotation", "panels[0].style.origin"]
    assert r.state["hm_xrot_scatter0"] == 45.0

    atmos = _entries(sample_path)
    ds_atmos, *_ = cli.open_datasets(atmos, None)
    fc = _line_bundle_stack()
    sm = fc["panels"][0]["layers"][0]["summaries"]
    sm[0].update({"draw": "band", "q_low": 20.0})            # 1 本の統計線に描き方と分位は無い
    sm[1]["k_std"] = 2.0                                     # 分位の範囲に k は無い
    fc["panels"][0]["layers"][2]["style"]["colors"] = ["#ff0000"]   # 変数の数と合わない色
    r = H.build_state(fc, atmos, ds_atmos)
    assert r.unmapped == ["panels[0].layers[0].summaries[0].draw", "panels[0].layers[0].summaries[0].q_low",
                          "panels[0].layers[0].summaries[1].k_std", "panels[0].layers[2].style.colors"]
    assert r.expected["panels"][0]["layers"][2]["style"]["colors"] is None

def test_cmap_choice_and_color_keys():
    # 一覧は RdBu_r のように反転名で載せている → 同じ見た目になる組を返す
    assert H.cmap_choice("RdBu", True) == ("Diverging", "RdBu_r", False)
    assert H.cmap_choice("RdBu_r", False) == ("Diverging", "RdBu_r", False)
    assert H.cmap_choice("viridis", True)[1:] == ("viridis", True)
    assert H.cmap_choice("no_such_cmap", False) is None
    keys, hx = H.color_keys("k", "black")
    assert keys == {"k_cat": "basecolor", "k_sel_basecolor": "black"} and hx.lower() == "#000000"
    keys, hx = H.color_keys("k", "#123456")
    assert keys == {"k_cat": "other", "k_sel_other": "custom", "k_picker": "#123456"} and hx == "#123456"


# ---------------------------------------------------------------- 入口 (セッション復元の一覧から封筒を開く)

def test_restore_list_opens_handoff_envelope(sample_path, tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("CC_SESSION_DIRS", str(tmp_path))
    env = json.loads((ROOT / "examples/map_fill_contour.json").read_text(encoding="utf-8"))
    env["datasets"][0]["path"] = "../sample_atmos.nc"            # 封筒のディレクトリからの相対パス
    env["notes"] = ["stippling replaced by hatching"]
    env["figure_config"]["panels"][0]["layers"][0]["averages"] = {"lon": {"op": "mean", "range": [0.0, 100.0]}}
    (tmp_path / "handoff").mkdir()
    (tmp_path / "handoff" / "t500.handoff.json").write_text(json.dumps(env), encoding="utf-8")
    (tmp_path / "sample_atmos.nc").write_bytes(pathlib.Path(sample_path).read_bytes())
    captured: dict = {}
    orig = mc_render.render_figure

    def spy(figure_config, datasets, **kw):
        captured["fc"] = copy.deepcopy(figure_config)
        return orig(figure_config, datasets, **kw)
    monkeypatch.setattr(mc_render, "render_figure", spy)
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=240)
    at.run()
    next(b for b in at.get("button") if b.key == "_sessdir_restore_dir_handoff").set_value(True)
    at.run()
    assert at.selectbox(key="_session_restore_slot").options == ["t500.handoff"]
    at.selectbox(key="_session_restore_slot").set_value("t500.handoff")
    at.run()
    next(b for b in at.get("button") if b.key == "_session_restore_btn").set_value(True)
    at.run()
    assert not at.exception, at.exception[0].message
    assert at.error == [] or [e.value for e in at.error] == []
    assert at.session_state["_session_provenance"] == {"kind": "handoff", "name": "t500.handoff"}
    assert at.session_state["datasets"] == [{"id": "ds0", "path": str(tmp_path / "sample_atmos.nc")}]
    fc = captured["fc"]
    assert [lay["kind"] for lay in fc["panels"][0]["layers"]] == ["fill", "contour"]
    assert fc["panels"][0]["layers"][0]["style"]["cmap"] == "RdYlBu_r"
    texts = " ".join(m.value for m in at.markdown)
    assert "🤝" in texts and "stippling replaced by hatching" in texts
    assert any("averages.lon" in w.value for w in at.warning)
    assert any("中心経度" in i.value for i in at.info)
    # 報告欄を閉じる
    next(b for b in at.get("button") if b.key == "_handoff_report_close").set_value(True)
    at.run()
    assert not at.exception
    assert "_handoff_report" not in at.session_state
