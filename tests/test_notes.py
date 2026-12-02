# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""図の直下の通知 (core.notes.collect_notes / ui.notes_ui.format_notes) のテスト。

docs/scientific_safeguard_plan.md A-1 の第 1 段階。通知は描画結果ではなく
設定から集めるので、ここでは

- 値の変換 (a, b) が config と一致し、恒等変換 (a=1, b=0) は出ないこと
- 範囲平均の格子数が numpy の独立計算 (render のヘルパーを使わない) と一致すること
- render が平均を適用しない場所 (水平面図・1 次元プロットの x 軸・束の次元・
  変数に無い次元) では通知も出ないこと
- 通知の a, b と平均の行が生成スクリプトにも同じ値で現れること (scriptgen との整合)
- 表示整形 (全角マイナス・パネル/レイヤーのまとめ方)

を固定する。
"""

import numpy as np
import pytest
import xarray as xr

from climcanvas.core import config as mc_config
from climcanvas.core import dataset as mc_dataset
from climcanvas.core import notes as mc_notes
from climcanvas.core import scriptgen as mc_scriptgen
from climcanvas.ui.notes_ui import fmt_num, format_notes

_T0 = "2024-01-01T06:00:00"


@pytest.fixture(scope="module")
def datasets(sample_path):
    return {"ds0": mc_dataset.open_dataset(sample_path)}


def _figure(*panels):
    cfg = mc_config.default_figure_config()
    cfg["panels"] = list(panels)
    return cfg


def _map_panel(*layers):
    panel = mc_config.default_panel()
    panel["selection"] = {"time": _T0, "level": 500.0}
    panel["layers"] = list(layers)
    return panel


def _vsec_panel(*layers):
    """緯度-高度断面 (経度方向の平均を取る典型)。"""
    panel = mc_config.default_section_panel()
    panel["x_dim"] = "lat"
    panel["y_dim"] = "level"
    panel["selection"] = {"time": _T0}
    panel["layers"] = list(layers)
    return panel


def _line_panel(x_dim, *layers):
    panel = mc_config.default_line_panel()
    panel["x_dim"] = x_dim
    panel["selection"] = {"level": 500.0} if x_dim != "level" else {}
    if x_dim != "time":
        panel["selection"]["time"] = _T0
    panel["layers"] = list(layers)
    return panel


def _by_type(notes, kind):
    return [n for n in notes if n["type"] == kind]


# --- 値の変換 ---

def test_default_config_has_no_notes(datasets):
    fill = mc_config.default_fill_layer("ds0", "t")
    contour = mc_config.default_contour_layer("ds0", "z")
    vector = mc_config.default_vector_layer("ds0", "u", "v")
    assert mc_notes.collect_notes(_figure(_map_panel(fill, contour, vector)), datasets) == []


def test_value_transform_entries_match_config(datasets):
    fill = mc_config.default_fill_layer("ds0", "t")
    fill["style"].update({"value_scale": 1.0, "value_offset": -273.15})
    contour = mc_config.default_contour_layer("ds0", "z")
    contour["style"].update({"value_scale": 0.1})   # b = 0 のまま
    vector = mc_config.default_vector_layer("ds0", "u", "v")
    vector["style"]["value_scale"] = 0.01            # 倍率だけ (加算なし)
    hatch = mc_config.default_hatch_layer("ds0", "t")  # 恒等 → 出ない
    notes = mc_notes.collect_notes(_figure(_map_panel(fill, contour, vector, hatch)), datasets)
    assert [n["type"] for n in notes] == ["value_transform"] * 3
    assert [(n["layer_index"], n["kind"], n["variables"], n["scale"], n["offset"])
            for n in notes] == [
        (0, "fill", ["t"], 1.0, -273.15),
        (1, "contour", ["z"], 0.1, 0.0),
        (2, "vector", ["u", "v"], 0.01, None),
    ]
    assert all(n["panel_index"] == 0 and n["axis"] is None for n in notes)


def test_scatter_axes_and_bubble_z(datasets):
    panel = mc_config.default_scatter_panel()
    panel.update({"x_variable": "t", "y_variable": "z", "z_variable": "u"})
    sc = mc_config.default_scatter_layer("ds0")
    sc["style"].update({"y_value_scale": 0.001})
    bb = mc_config.default_bubble_layer("ds0")
    bb["style"].update({"x_value_offset": -273.15, "z_value_scale": 2.0})
    panel["layers"] = [sc, bb]
    notes = mc_notes.collect_notes(_figure(panel), datasets)
    assert [(n["layer_index"], n["axis"], n["variables"], n["scale"], n["offset"])
            for n in notes] == [
        (0, "y", ["z"], 0.001, 0.0),
        (1, "x", ["t"], 1.0, -273.15),
        (1, "z", ["u"], 2.0, 0.0),
    ]


def test_fill_between_and_stackplot_list_all_variables(datasets):
    fb = mc_config.default_fill_between_layer("ds0", "t", variable_upper="z")
    fb["style"]["value_offset"] = 1.0
    sp = mc_config.default_stackplot_layer("ds0", ["t", "u", "v"])
    sp["style"]["value_scale"] = 3.0
    notes = mc_notes.collect_notes(_figure(_line_panel("lon", fb, sp)), datasets)
    assert [(n["kind"], n["variables"]) for n in _by_type(notes, "value_transform")] == [
        ("fill_between", ["t", "z"]), ("stackplot", ["t", "u", "v"])]


def test_panel_index_and_label_follow_figure_order(datasets):
    p1 = _map_panel(mc_config.default_fill_layer("ds0", "t"))
    fill2 = mc_config.default_fill_layer("ds0", "t")
    fill2["style"]["value_offset"] = -273.15
    p2 = _map_panel(fill2)
    p2["label"].update({"show": True, "text": "(b)"})
    notes = mc_notes.collect_notes(_figure(p1, p2), datasets)
    assert len(notes) == 1
    assert (notes[0]["panel_index"], notes[0]["panel_label"]) == (1, "(b)")
    # ラベル非表示ならラベル文字列は付けない
    p2["label"]["show"] = False
    assert mc_notes.collect_notes(_figure(p1, p2), datasets)[0]["panel_label"] is None


# --- 範囲平均 ---

def test_section_averages_count_grid_points_independently(datasets):
    ds = datasets["ds0"]
    lon = ds["lon"].values
    fill = mc_config.default_fill_layer("ds0", "t")
    fill["averages"] = {"lon": {"op": "mean", "range": [120.0, 150.0]}}
    contour = mc_config.default_contour_layer("ds0", "z")
    # 30W〜30E 相当の wrap-around (サンプルは 0–360 系)
    contour["averages"] = {"lon": {"op": "mean", "range": [330.0, 30.0]}}
    vector = mc_config.default_vector_layer("ds0", "u", "v")
    vector["averages"] = {"lon": {"op": "mean", "range": [60.0, 200.0]}}
    notes = mc_notes.collect_notes(_figure(_vsec_panel(fill, contour, vector)), datasets)
    avg = _by_type(notes, "average")
    assert len(avg) == 3 and not _by_type(notes, "value_transform")
    n_plain = int(((lon >= 120.0) & (lon <= 150.0)).sum())
    n_wrap = int(((lon >= 330.0) | (lon <= 30.0)).sum())
    n_vec = int(((lon >= 60.0) & (lon <= 200.0)).sum())
    assert [(n["layer_index"], n["variables"], n["dim"], n["role"], n["op"],
             n["range"], n["n_points"]) for n in avg] == [
        (0, ["t"], "lon", "lon", "mean", [120.0, 150.0], n_plain),
        (1, ["z"], "lon", "lon", "mean", [330.0, 30.0], n_wrap),
        (2, ["u", "v"], "lon", "lon", "mean", [60.0, 200.0], n_vec),
    ]


def test_line_averages_weighted_and_x_dim_excluded(datasets):
    ds = datasets["ds0"]
    lat, lon = ds["lat"].values, ds["lon"].values
    line = mc_config.default_line_layer("ds0", "t")
    line["averages"] = {
        "lat": {"op": "weighted_mean", "range": [20.0, 40.0]},
        "lon": {"op": "mean", "range": [120.0, 150.0]},
        # x 軸 (time) の平均は render が無視する → 通知にも出ない
        "time": {"op": "mean", "range": ["2024-01-01", "2024-01-02"]},
    }
    notes = mc_notes.collect_notes(_figure(_line_panel("time", line)), datasets)
    assert [(n["dim"], n["role"], n["op"], n["n_points"]) for n in notes] == [
        ("lat", "lat", "weighted_mean", int(((lat >= 20.0) & (lat <= 40.0)).sum())),
        ("lon", "lon", "mean", int(((lon >= 120.0) & (lon <= 150.0)).sum())),
    ]


def test_line_bundle_excludes_bundle_dim(datasets):
    bundle = mc_config.default_line_bundle_layer("ds0", "t", bundle_dim="level")
    bundle["averages"] = {"level": {"op": "mean", "range": [1000.0, 200.0]},
                          "lat": {"op": "mean", "range": [0.0, 10.0]}}
    panel = _line_panel("lon", bundle)
    panel["selection"] = {"time": _T0}
    notes = mc_notes.collect_notes(_figure(panel), datasets)
    assert [n["dim"] for n in notes] == ["lat"]


def test_averages_ignored_where_render_ignores_them(datasets):
    # 水平面図の fill: render (_layer_data) は averages を読まない
    fill = mc_config.default_fill_layer("ds0", "t")
    fill["averages"] = {"lon": {"op": "mean", "range": [120.0, 150.0]}}
    assert mc_notes.collect_notes(_figure(_map_panel(fill)), datasets) == []
    # 変数に無い次元の平均は読み飛ばされる
    contour = mc_config.default_contour_layer("ds0", "z")
    contour["averages"] = {"no_such_dim": {"op": "mean", "range": [0.0, 1.0]}}
    assert mc_notes.collect_notes(_figure(_vsec_panel(contour)), datasets) == []


def test_fill_between_upper_uses_averages_upper(datasets):
    ds = datasets["ds0"]
    lat = ds["lat"].values
    fb = mc_config.default_fill_between_layer("ds0", "t", variable_upper="z")
    fb["averages"] = {"lat": {"op": "mean", "range": [0.0, 20.0]}}
    fb["averages_upper"] = {"lat": {"op": "weighted_mean", "range": [0.0, 20.0]}}
    notes = mc_notes.collect_notes(_figure(_line_panel("lon", fb)), datasets)
    n = int(((lat >= 0.0) & (lat <= 20.0)).sum())
    assert [(tuple(x["variables"]), x["op"], x["n_points"])
            for x in _by_type(notes, "average")] == [
        (("t",), "mean", n), (("z",), "weighted_mean", n)]
    # 同じ設定なら 1 項目にまとまる
    fb["averages_upper"] = fb["averages"]
    notes = mc_notes.collect_notes(_figure(_line_panel("lon", fb)), datasets)
    assert [(tuple(x["variables"]), x["op"])
            for x in _by_type(notes, "average")] == [(("t", "z"), "mean")]


# --- 生成スクリプトとの整合 ---

def test_notes_agree_with_generated_script(datasets, sample_path):
    fill = mc_config.default_fill_layer("ds0", "t")
    fill["style"].update({"value_scale": 0.5, "value_offset": -273.15})
    fill["averages"] = {"lon": {"op": "mean", "range": [120.0, 150.0]}}
    contour = mc_config.default_contour_layer("ds0", "z")
    contour["averages"] = {"lon": {"op": "mean", "range": [330.0, 30.0]}}
    cfg = _figure(_vsec_panel(fill, contour))
    notes = mc_notes.collect_notes(cfg, datasets)
    script = mc_scriptgen.generate_script(cfg, datasets, {"ds0": sample_path})
    for n in _by_type(notes, "value_transform"):
        assert f"* {n['scale']!r} + {n['offset']!r}" in script
    for n in _by_type(notes, "average"):
        assert f".mean(dim={n['dim']!r})" in script
    # 経度平均の切り出し行に現れる格子数 = 通知の格子数 (wrap-around は 2 片の合計)
    lon = datasets["ds0"]["lon"].values
    for n in _by_type(notes, "average"):
        lo, hi = n["range"]
        mask = ((lon >= lo) & (lon <= hi)) if lo <= hi else ((lon >= lo) | (lon <= hi))
        assert n["n_points"] == int(mask.sum())


# --- 表示整形 ---

def test_fmt_num_uses_fullwidth_minus():
    assert fmt_num(-273.15) == "−273.15"
    assert fmt_num(1.0) == "1"
    assert fmt_num(0.01) == "0.01"
    assert fmt_num("2024-01-01") == "2024-01-01"


def test_format_notes_groups_by_panel_and_layer(datasets):
    fill = mc_config.default_fill_layer("ds0", "t")
    fill["style"].update({"value_offset": -273.15})
    fill["averages"] = {"lon": {"op": "mean", "range": [120.0, 150.0]}}
    contour = mc_config.default_contour_layer("ds0", "z")
    contour["averages"] = {"lon": {"op": "mean", "range": [120.0, 150.0]}}
    p1 = _vsec_panel(fill, contour)
    p1["label"].update({"show": True, "text": "(a)"})
    vector = mc_config.default_vector_layer("ds0", "u", "v")
    vector["style"]["value_scale"] = 0.01
    p2 = _map_panel(vector)
    md = format_notes(mc_notes.collect_notes(_figure(p1, p2), datasets))
    lines = md.splitlines()
    assert lines[0] == "**この図に適用した処理**"
    assert "**パネル 1 (a)**" in lines and "**パネル 2**" in lines
    # 2 項目のレイヤーは見出し + 入れ子、1 項目のレイヤーは 1 行
    i = lines.index("- 塗りつぶし `t` [K]")
    assert lines[i + 1] == "    - 値の変換 a = 1, b = −273.15"
    assert lines[i + 2].startswith("    - 経度平均 lon 120〜150 (算術平均、")
    assert lines[i + 2].endswith(" 格子点)")
    assert any(line.startswith("- 等値線 `z` [m]: 経度平均 lon 120〜150") for line in lines)
    assert "- ベクトル `u` [m s-1], `v` [m s-1]: 倍率 a = 0.01 (加算なし)" in lines
    assert "-273" not in md   # 負号は全角マイナス


# --- マスクアウト・単位・ベクトル固有の通知 ---

def test_maskout_entries_one_per_condition(datasets):
    fill = mc_config.default_fill_layer("ds0", "t")
    fill["style"]["maskout"].update({"below": 250.0, "above": 300.0})
    contour = mc_config.default_contour_layer("ds0", "z")
    contour["style"]["maskout"].update({"variable": "t", "var_below": 260.0})
    hatch = mc_config.default_hatch_layer("ds0", "t")
    hatch["style"]["maskout"].update({"variable": "t"})  # 閾値なし → 無効 (出ない)
    vector = mc_config.default_vector_layer("ds0", "u", "v")
    vector["style"]["mask_below"] = 2.0
    notes = mc_notes.collect_notes(_figure(_map_panel(fill, contour, hatch, vector)), datasets)
    assert [(n["type"], n["layer_index"], n.get("cond"), n.get("value"), n.get("mask_variable"))
            for n in notes] == [
        ("maskout", 0, "below", 250.0, None),
        ("maskout", 0, "above", 300.0, None),
        ("maskout", 1, "var_below", 260.0, "t"),
        ("vector_mask", 3, None, 2.0, None),
    ]


def test_track_maskout_uses_raw_mask_variable(datasets):
    tr = mc_config.default_track_layer("ds0")
    tr.update({"lon_var": "lon", "lat_var": "lat"})
    tr["style"]["maskout"] = {"variable": "wind", "below": 30.0, "above": None}
    tr["style"]["points"].update({"variable": "wind", "value_scale": 0.514444})
    notes = mc_notes.collect_notes(_figure(_map_panel(tr)), datasets)
    assert [(n["type"], n["variables"]) for n in notes] == [
        ("value_transform", ["wind"]), ("maskout", ["wind"])]
    assert (notes[1]["cond"], notes[1]["value"], notes[1]["mask_variable"]) == \
        ("var_below", 30.0, "wind")


def test_heatmap_panel_transform_and_maskout(datasets):
    panel = mc_config.default_heatmap_panel()
    panel.update({"dataset_id": "ds0", "variable": "t", "x_dim": "lon", "y_dim": "lat"})
    panel["style"].update({"value_offset": -273.15})
    panel["style"]["maskout"]["below"] = 0.0
    notes = mc_notes.collect_notes(_figure(panel), datasets)
    assert [(n["type"], n["kind"], n["layer_index"], n["variables"]) for n in notes] == [
        ("value_transform", "heatmap", None, ["t"]), ("maskout", "heatmap", None, ["t"])]


def test_units_attached_from_variable_attrs(datasets):
    fill = mc_config.default_fill_layer("ds0", "t")
    fill["style"]["value_offset"] = -273.15
    vector = mc_config.default_vector_layer("ds0", "u", "v")
    vector["style"]["value_scale"] = 0.01
    notes = mc_notes.collect_notes(_figure(_map_panel(fill, vector)), datasets)
    assert notes[0]["units"] == {"t": "K"}
    assert notes[1]["units"] == {"u": "m s-1", "v": "m s-1"}
    md = format_notes(notes)
    assert "塗りつぶし `t` [K]: 値の変換 a = 1, b = −273.15" in md
    assert "ベクトル `u` [m s-1], `v` [m s-1]: 倍率 a = 0.01 (加算なし)" in md


def test_curvilinear_vector_reports_no_rotation(datasets, curvilinear_sample_path):
    dsets = {**datasets, "dsc": mc_dataset.open_dataset(curvilinear_sample_path)}
    vec_c = mc_config.default_vector_layer("dsc", "u", "v")
    strm_c = mc_config.default_stream_layer("dsc", "u", "v")
    vec_r = mc_config.default_vector_layer("ds0", "u", "v")   # 1 次元格子 → 出ない
    panel = mc_config.default_panel()
    panel["layers"] = [vec_c, strm_c, vec_r]
    notes = mc_notes.collect_notes(_figure(panel), dsets)
    assert [(n["type"], n["layer_index"], n["kind"]) for n in notes] == [
        ("vector_no_rotation", 0, "vector"), ("vector_no_rotation", 1, "stream")]
    assert "格子相対風の回転なし" in format_notes(notes)


# --- 平均範囲内の欠損 (描画と同じ経路の記録 = render.layer_averaging_stats) ---

def test_average_missing_counts_nan_in_averaged_block(datasets):
    ds = datasets["ds0"]
    lat, lon = ds["lat"].values, ds["lon"].values
    # sst は |lat| > 60 が NaN。1 次元プロット (x = time) で lat 50–70 × lon 120–150 を平均
    line = mc_config.default_line_layer("ds0", "sst")
    line["averages"] = {"lat": {"op": "weighted_mean", "range": [50.0, 70.0]},
                        "lon": {"op": "mean", "range": [120.0, 150.0]}}
    panel = mc_config.default_line_panel()
    panel.update({"x_dim": "time", "selection": {}, "layers": [line]})
    notes = mc_notes.collect_notes(_figure(panel), datasets)
    missing = [n for n in notes if n["type"] == "average_missing"]
    assert len(missing) == 1
    block = ds["sst"].values[:, (lat >= 50.0) & (lat <= 70.0), :][:, :, (lon >= 120.0) & (lon <= 150.0)]
    assert missing[0]["n_total"] == block.size
    assert missing[0]["n_nan"] == int(np.isnan(block).sum()) > 0
    # 記録の dims は通知の平均項目と同じ dim 集合
    assert missing[0]["dims"] == [n["dim"] for n in notes if n["type"] == "average"]
    # 欠損の無い変数 (t) では出ない
    line_t = mc_config.default_line_layer("ds0", "t")
    line_t["averages"] = dict(line["averages"])
    panel_t = mc_config.default_line_panel()
    panel_t.update({"x_dim": "time", "selection": {"level": 500.0}, "layers": [line_t]})
    assert not [n for n in mc_notes.collect_notes(_figure(panel_t), datasets)
                if n["type"] == "average_missing"]


def test_average_missing_section_path(datasets):
    ds = datasets["ds0"]
    lat = ds["lat"].values
    # 時間–経度断面 (ホフメラー) で緯度 50–70 を平均: _section_data の経路
    fill = mc_config.default_fill_layer("ds0", "sst")
    fill["averages"] = {"lat": {"op": "mean", "range": [50.0, 70.0]}}
    panel = mc_config.default_section_panel()
    panel.update({"x_dim": "lon", "y_dim": "time", "selection": {}, "layers": [fill]})
    notes = mc_notes.collect_notes(_figure(panel), datasets)
    missing = [n for n in notes if n["type"] == "average_missing"]
    block = ds["sst"].values[:, (lat >= 50.0) & (lat <= 70.0), :]
    assert [(m["dims"], m["n_total"], m["n_nan"]) for m in missing] == [
        (["lat"], block.size, int(np.isnan(block).sum()))]
    md = format_notes(notes)
    assert f"平均範囲内の欠損 {int(np.isnan(block).sum())} / {block.size} 要素 (平均から除外)" in md


# --- エラー量と、同じ軸に重なる量の単位 (2026-09-29) ---

def test_error_untransformed_bar_variable_and_constant(datasets):
    """エラー量には値の変換を掛けないので、本体に変換があれば知らせる (変数・定数とも)。"""
    bar_v = mc_config.default_bar_layer("ds0", "u")
    bar_v["style"]["value_scale"] = 2.0
    bar_v["style"]["errorbar"].update({"source": "variable", "variable": "v"})
    bar_c = mc_config.default_bar_layer("ds0", "t")
    bar_c["style"]["value_offset"] = -273.15
    bar_c["style"]["errorbar"].update({"source": "constant", "constant": -1.5})
    bar_none = mc_config.default_bar_layer("ds0", "u")   # 変換なし → 通知なし
    bar_none["style"]["errorbar"].update({"source": "variable", "variable": "v"})
    notes = mc_notes.collect_notes(
        _figure(_line_panel("lon", bar_v), _line_panel("lon", bar_c),
                _line_panel("lon", bar_none)), datasets)
    errs = _by_type(notes, "error_untransformed")
    assert [(n["panel_index"], n["variables"], n["err_variable"], n["err_constant"],
             n["err_units"]) for n in errs] == [
        (0, ["u"], "v", None, "m s-1"), (1, ["t"], None, 1.5, None)]
    assert _by_type(notes, "error_units_mismatch") == []
    md = format_notes(notes)
    i = md.splitlines().index("- 棒グラフ `u` [m s-1]")
    assert md.splitlines()[i + 2] == (
        "    - エラー量 `v` [m s-1] には値の変換を掛けていない (誤差は図の単位で用意する)")
    assert "エラー量 (定数 1.5) には値の変換を掛けていない" in md


def test_error_units_mismatch_without_transform(datasets):
    """変換が無いときは、誤差変数と本体の units 属性の文字列が違えば知らせる。"""
    bar = mc_config.default_bar_layer("ds0", "t")            # K
    bar["style"]["errorbar"].update({"source": "variable", "variable": "u"})  # m s-1
    panel = mc_config.default_scatter_panel()
    panel.update({"x_variable": "t", "y_variable": "u"})
    sc = mc_config.default_scatter_layer("ds0")
    sc["style"]["x_value_scale"] = 0.5                       # x: 変換あり
    sc["style"]["errorbar"] = {"x_variable": "t", "y_variable": "v",  # y: 同じ単位
                               "color": "#000000", "linewidth": 1.0, "capsize": 3.0}
    panel["layers"] = [sc]
    notes = mc_notes.collect_notes(_figure(_line_panel("lon", bar), panel), datasets)
    mis = _by_type(notes, "error_units_mismatch")
    assert [(n["variables"], n["err_variable"], n["err_units"], n["main_units"])
            for n in mis] == [(["t"], "u", "m s-1", "K")]
    un = _by_type(notes, "error_untransformed")
    assert [(n["panel_index"], n["axis"], n["err_variable"]) for n in un] == [(1, "x", "t")]
    assert "エラー量 `u` [m s-1] の単位が本体の [K] と違う可能性がある" in format_notes(notes)


def test_line_axis_units_mixed_per_value_axis(datasets):
    """1 次元プロットの同じ値の軸に units か値の変換が違う量が重なれば、軸ごとに 1 行。"""
    lt = mc_config.default_line_layer("ds0", "t")            # K
    lu = mc_config.default_line_layer("ds0", "u")            # m s-1
    notes = mc_notes.collect_notes(_figure(_line_panel("lon", lt, lu)), datasets)
    mixed = _by_type(notes, "axis_units_mixed")
    assert [(n["value_axis"], [(e["variable"], e["units"]) for e in n["entries"]])
            for n in mixed] == [("y", [("t", "K"), ("u", "m s-1")])]
    assert ("- 縦軸: 単位か値の変換が違う可能性のある量が重なっている — "
            "`t` [K], `u` [m s-1]") in format_notes(notes).splitlines()
    # 第 2 軸に分ければ、どちらの軸も 1 種類なので通知なし
    lu2 = mc_config.default_line_layer("ds0", "u")
    lu2["style"]["secondary_y"] = True
    assert _by_type(mc_notes.collect_notes(
        _figure(_line_panel("lon", lt, lu2)), datasets), "axis_units_mixed") == []
    # 同じ変数・同じ単位でも値の変換が違えば通知 (K と ℃ の重ね描き)
    tc = mc_config.default_line_layer("ds0", "t")
    tc["style"]["value_offset"] = -273.15
    mixed = _by_type(mc_notes.collect_notes(
        _figure(_line_panel("lon", lt, tc)), datasets), "axis_units_mixed")
    assert len(mixed) == 1
    assert "`t` [K] (a = 1, b = −273.15)" in format_notes(mixed)
    # 同じ量の重ね描き (変換も同じ) は通知なし
    assert _by_type(mc_notes.collect_notes(
        _figure(_line_panel("lon", lt, mc_config.default_line_layer("ds0", "t"))),
        datasets), "axis_units_mixed") == []


def test_line_axis_units_mixed_stackplot_and_unknown_units():
    """積み上げ図の変数どうしも比べる。units の分からない量は units の比較から外す。"""
    lon = np.arange(0.0, 40.0, 10.0)
    ds = xr.Dataset({"a": ("lon", np.ones(4), {"units": "mm"}),
                     "b": ("lon", np.ones(4), {"units": "mm "}),   # 空白の差は同じ扱い
                     "c": ("lon", np.ones(4)),                     # units なし
                     "d": ("lon", np.ones(4), {"units": "kg"})},
                    coords={"lon": lon})
    dss = {"ds0": ds}

    def panel(*layers):
        p = mc_config.default_line_panel()
        p["x_dim"] = "lon"
        p["selection"] = {}
        p["layers"] = list(layers)
        return p

    same = mc_config.default_stackplot_layer("ds0", ["a", "b", "c"])
    assert _by_type(mc_notes.collect_notes(_figure(panel(same)), dss),
                    "axis_units_mixed") == []
    mixed = mc_config.default_stackplot_layer("ds0", ["a", "d"])
    notes = _by_type(mc_notes.collect_notes(_figure(panel(mixed)), dss), "axis_units_mixed")
    assert [e["variable"] for e in notes[0]["entries"]] == ["a", "d"]
    # 横棒は値が横軸なので、縦軸の線とは比べない
    hbar = mc_config.default_bar_layer("ds0", "d")
    hbar["style"]["orientation"] = "horizontal"
    assert _by_type(mc_notes.collect_notes(
        _figure(panel(mc_config.default_line_layer("ds0", "a"), hbar)), dss),
        "axis_units_mixed") == []


# --- 鉛直断面の経路 (section_path / 格子線) ---

def _section_panel(dsid, x_dim, section_path=None, selection=None, vector=False):
    panel = mc_config.default_section_panel()
    panel["x_dim"] = x_dim
    panel["y_dim"] = "lev" if dsid == "dsc" else "level"
    panel["section_path"] = section_path
    panel["selection"] = {"time": _T0, **(selection or {})}
    panel["layers"] = [mc_config.default_fill_layer(dsid, "t")]
    if vector:
        panel["layers"].append(mc_config.default_vector_layer(dsid, "u", "v"))
    return panel


def test_section_path_and_grid_line_entries(datasets, curvilinear_sample_path):
    """経路断面はパネル単位の項目 (種類・点数・経路長・格子間隔)、2 次元座標格子の
    格子線断面は固定した行・列と経緯度の範囲、大円・格子線のベクトルは成分の注記。
    1 次元格子の従来の断面には何も出ない。"""
    dsets = {**datasets, "dsc": mc_dataset.open_dataset(curvilinear_sample_path)}
    # 従来の断面 (1 次元格子、固定緯度): 注記なし
    assert mc_notes.collect_notes(
        _figure(_section_panel("ds0", "lon", selection={"lat": 35.0})), dsets) == []

    # 等緯度線 (2 次元座標格子): section_path 1 件、ベクトル成分の注記は出ない
    path = {"kind": "parallel", "lat": 38.0, "lon_range": [120.0, 160.0], "npoints": None}
    notes = mc_notes.collect_notes(
        _figure(_section_panel("dsc", "path", path, vector=True)), dsets)
    kinds = [n["type"] for n in notes]
    assert kinds == ["vector_no_rotation", "section_path"]
    sp = notes[-1]
    assert sp["layer_index"] is None and sp["path_kind"] == "parallel"
    assert sp["npoints"] > 2 and sp["length_km"] > 0 and sp["spacing_km"] == pytest.approx(101.1, abs=1.0)
    text = format_notes(notes)
    assert "等緯度線 38°N に沿う断面" in text and "双一次内挿" in text

    # 大円 (1 次元格子): section_path + ベクトル成分の注記 (レイヤー単位)
    gc = {"kind": "great_circle", "start": [100.0, 20.0], "end": [220.0, 60.0], "npoints": 40}
    notes = mc_notes.collect_notes(_figure(_section_panel("ds0", "path", gc, vector=True)), dsets)
    assert [n["type"] for n in notes] == ["section_path", "section_vector_components"]
    assert notes[0]["npoints"] == 40
    assert notes[1]["layer_index"] == 1 and notes[1]["variables"] == ["u", "v"]
    text = format_notes(notes)
    assert "大円に沿う断面 (100, 20) → (220, 60)" in text and "射影はしない" in text

    # 格子の列 (2 次元座標格子): 固定した列と経緯度の範囲、ベクトル成分の注記
    notes = mc_notes.collect_notes(
        _figure(_section_panel("dsc", "y", selection={"x": 30.0}, vector=True)), dsets)
    assert [n["type"] for n in notes] == ["vector_no_rotation", "section_grid_line",
                                          "section_vector_components"]
    gl = notes[1]
    assert gl["fixed_dim"] == "x" and gl["fixed_value"] == 30.0
    assert gl["lat_range"][0] < gl["lat_range"][1]
    assert "格子線に沿う断面 (x = 30" in format_notes(notes)

    # 経路が壊れている (対蹠点) ときは注記を出さない (描画側でエラーになる)
    bad = {"kind": "great_circle", "start": [0.0, 0.0], "end": [180.0, 0.0], "npoints": 5}
    assert mc_notes.collect_notes(_figure(_section_panel("ds0", "path", bad)), dsets) == []


def test_terrain_mask_entry(datasets, curvilinear_sample_path, curvilinear_terrain_path):
    """地形マスクの注記: 方法と変数 (別データセットの units 付き)、色の自動範囲の注意は
    vmin / vmax 未指定の塗りがあるときだけ。設定が壊れていれば出さない。"""
    dsets = {**datasets, "dsc": mc_dataset.open_dataset(curvilinear_sample_path),
             "dst": mc_dataset.open_dataset(curvilinear_terrain_path)}
    path = {"kind": "parallel", "lat": 36.0, "lon_range": [120.0, 160.0], "npoints": 30}
    panel = _section_panel("dsc", "path", path)
    panel["terrain"] = {**mc_config.default_section_panel()["terrain"], "show": True,
                        "method": "height_field", "dataset_id": "dst", "variable": "zs",
                        "height_dataset_id": "dsc", "height_variable": "z"}
    notes = mc_notes.collect_notes(_figure(panel), dsets)
    assert [n["type"] for n in notes] == ["section_path", "terrain_mask"]
    tm = notes[1]
    assert tm["variables"] == ["zs", "z"] and tm["units"] == {"zs": "m", "z": "m"}
    assert tm["auto_color_range"] is True
    text = format_notes(notes)
    assert "地形マスク" in text and "高度の変数と地形高度 (`zs` [m], `z` [m])" in text
    assert "色の自動範囲" in text
    # 色の範囲を指定すると注意は消える
    panel["layers"][0]["style"].update({"vmin": 200.0, "vmax": 300.0})
    notes = mc_notes.collect_notes(_figure(panel), dsets)
    assert notes[1]["auto_color_range"] is False
    assert "色の自動範囲" not in format_notes(notes)
    # 壊れた設定 (単位が合わない) は注記なし
    panel["terrain"].update({"method": "surface_pressure", "variable": "zs"})
    assert [n["type"] for n in mc_notes.collect_notes(_figure(panel), dsets)] == ["section_path"]


def test_layer_time_fixed_entry(datasets):
    """レイヤーごとの時刻固定 (docs/layer_time_fixed_plan.md Step 4): time_fixed の層は、パネルの時刻と
    同じ値でも 1 項目出る (図の時刻ラベルからは分からないため)。追従層 (time_fixed=False) は出ない。
    整形はパネルの時刻と違うときだけ「とは別」を添える。"""
    fill = mc_config.default_fill_layer("ds0", "t")           # 追従 (パネルの時刻)
    contour = mc_config.default_contour_layer("ds0", "z")      # 固定、パネルと別の時刻
    contour["time_fixed"] = True
    contour["selection"] = {"time": "2024-01-02T00:00:00"}
    hatch = mc_config.default_hatch_layer("ds0", "t")          # 固定、パネルと同じ時刻
    hatch["time_fixed"] = True
    hatch["selection"] = {"time": "2024-01-01T06:00:00"}
    panel = _map_panel(fill, contour, hatch)
    panel["selection"] = {"time": "2024-01-01T06:00:00", "level": 500.0}
    notes = mc_notes.collect_notes(_figure(panel), datasets)
    fixed = _by_type(notes, "layer_time_fixed")
    assert [(n["layer_index"], n["kind"], n["variables"], n["dim"], n["value"], n["panel_value"])
            for n in fixed] == [
        (1, "contour", ["z"], "time", "2024-01-02T00:00:00", "2024-01-01T06:00:00"),
        (2, "hatch", ["t"], "time", "2024-01-01T06:00:00", "2024-01-01T06:00:00"),
    ]
    md = format_notes(notes)
    assert "2024-01-02T00:00:00" in md and "とは別" in md
    assert md.count("時刻をこのレイヤーで固定") == 2
    # フラグだけで selection に時刻が無い設定 (UI を経ていない) は出さない
    contour["selection"] = {}
    assert _by_type(mc_notes.collect_notes(_figure(panel), datasets), "layer_time_fixed") == [
        n for n in _by_type(mc_notes.collect_notes(_figure(panel), datasets), "layer_time_fixed")
        if n["layer_index"] == 2]


def test_track_threshold_entry(datasets):
    """track の閾値条件は 1 項目 (変数・以上/以下・閾値・終点・終了閾値)。無効なら項目なし。"""
    from climcanvas.ui import notes_ui
    tr = mc_config.default_track_layer("ds0")
    tr.update({"lon_var": "lon", "lat_var": "lat",
               "threshold": {"variable": "wind", "op": "ge", "value": 64.0,
                             "end": "until_fail", "end_value": None}})
    notes = mc_notes.collect_notes(_figure(_map_panel(tr)), datasets)
    assert [(n["type"], n["variables"]) for n in notes] == [("track_threshold", ["wind"])]
    n = notes[0]
    assert (n["variable"], n["op"], n["value"], n["end"], n["end_value"]) == \
        ("wind", "ge", 64.0, "until_fail", 64.0)      # 終了閾値の別指定なし = 開始と同じ
    assert "64" in notes_ui._body(n) and "未満" in notes_ui._body(n)
    tr["threshold"].update({"op": "le", "value": 980.0, "end_value": 995.0})
    n = mc_notes.collect_notes(_figure(_map_panel(tr)), datasets)[0]
    assert (n["op"], n["value"], n["end_value"]) == ("le", 980.0, 995.0)
    assert "995" in notes_ui._body(n) and "超" in notes_ui._body(n)
    tr["threshold"].update({"end": "track_end"})
    assert "最後まで" in notes_ui._body(mc_notes.collect_notes(_figure(_map_panel(tr)), datasets)[0])
    # maskout と併用すれば 2 項目 (閾値 → maskout の順)
    tr["style"]["maskout"] = {"variable": "wind", "below": 30.0, "above": None}
    assert [n["type"] for n in mc_notes.collect_notes(_figure(_map_panel(tr)), datasets)] == \
        ["track_threshold", "maskout"]
    # 無効 (value None / 旧設定のキー無し) なら項目なし
    tr["style"]["maskout"] = {"variable": None, "below": None, "above": None}
    tr["threshold"]["value"] = None
    assert mc_notes.collect_notes(_figure(_map_panel(tr)), datasets) == []
    tr.pop("threshold")
    assert mc_notes.collect_notes(_figure(_map_panel(tr)), datasets) == []
