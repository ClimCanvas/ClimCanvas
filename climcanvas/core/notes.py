# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""図に適用した処理 (値の変換・範囲平均) の通知を figure_config から集める。

docs/scientific_safeguard_plan.md A-1 (「実際に描いた値」の明細) の第 1 段階。
値の変換 (a, b) と範囲平均 (次元・範囲・方法・含まれた格子数) は設定に宣言
されている情報なので、描画結果ではなく figure_config と座標値から集める
(描画には触らない)。どの dim を実際に平均するかの除外規則と範囲の切り出しは
render.effective_averages / render.averaging_slice を呼び、解決ロジックを
二重に持たない。返す dict は中立キーだけで UI 文字列を持たない (表示点で
ui/notes_ui.py が訳す)。

項目 (dict) の形:

- ``{"type": "value_transform", "panel_index", "panel_id", "panel_label",
  "layer_index", "kind", "variables": [...], "axis": None | "x" | "y" | "z",
  "scale": a, "offset": b | None}``
  offset None = 加算の無い種別 (vector / stream は倍率だけ)。axis は散布系
  (scatter / hist2d / hexbin / bubble) の軸ごとの変換。
- ``{"type": "average", "panel_index", "panel_id", "panel_label", "layer_index",
  "kind", "variables": [...], "dim", "role": "lat"|"lon"|"time"|"vertical"|None,
  "op": "mean"|"weighted_mean", "range": [lo, hi], "n_points": int}``
  n_points は render と同じ切り出し (averaging_slice) に含まれた格子点の数。
- ``{"type": "average_missing", ..., "variables", "dims": [...], "n_nan", "n_total"}``
  平均に使ったブロック (全対象 dim を切り出した平均前の配列) の要素数と欠損数
  (render.layer_averaging_stats = 描画と同じ経路の記録)。欠損が 1 つ以上あるときだけ。
- ``{"type": "maskout", ..., "cond": "below"|"above"|"var_below"|"var_above",
  "value": float, "mask_variable": str | None}``
  値で描かない設定 (fill / hatch / contour / heatmap の maskout、track の maskout)。
  below / above は描画変数の値 (値の変換後)、var_* は別変数 mask_variable の生の値。
- ``{"type": "track_threshold", ..., "variable": str, "op": "ge"|"le",
  "value": float, "end": "track_end"|"until_fail", "end_value": float}``
  track の閾値条件 (layer.threshold、docs/track_threshold_plan.md): 条件変数の
  生の値が閾値以上 (以下) に一度でも達したストームだけを、達した点から描く。
  end_value は until_fail のときの終了閾値 (別指定が無ければ value と同じ)。
- ``{"type": "vector_mask", ..., "value": float}`` ベクトルの |V| がこの値以下の
  矢印を描かない (style.mask_below)。
- ``{"type": "vector_no_rotation", ...}`` 2 次元座標格子 (curvilinear) の
  ベクトル・流線は成分を東西・南北とみなして描く (格子相対風を回転しない)。
- ``{"type": "error_untransformed", ..., "variables": [本体], "axis",
  "err_variable": str | None, "err_constant": float | None, "err_units",
  "scale", "offset"}`` エラー量 (棒グラフ・散布図・バブル) には値の変換を掛けない
  (2026-09-29 の仕様) ので、本体に変換があるときに知らせる。err_variable None =
  定数のエラー量。
- ``{"type": "error_units_mismatch", ..., "err_variable", "err_units",
  "main_units"}`` 本体に変換が無く、誤差変数と本体の units 属性の文字列が違うとき。
- ``{"type": "axis_units_mixed", "layer_index": None, "kind": None,
  "value_axis": "y"|"y2"|"x", "entries": [{"variable", "dataset_id", "units",
  "scale", "offset"}, ...]}`` 1 次元プロットで同じ値の軸 (左の縦軸 / 右の第 2 軸 /
  横棒の横軸) に、units 属性 (分かるものどうし) か値の変換が違う量が重なるとき。
  units の比較は文字列だけ (「m/s」と「m s-1」も違うと判定する) なので、表示は
  「違う可能性」に留める。

全項目に ``"dataset_id"`` と ``"units": {変数名: units 属性 | None}`` を付ける
(表示は変数名の横に単位を添える。二重の単位換算に気づくため)。

panel_index は figure_config["panels"] 内の位置 (= 図の配置順)。layer_index は
panel["layers"] 内の位置 (heatmap のようにレイヤーを持たない plot_type は None)。
同じレイヤーの複数変数 (stackplot、ベクトルの u/v、fill_between の 2 本) は
結果が同じなら 1 項目にまとめる (variables に列挙)。
"""

from __future__ import annotations

from .dataset import detect_coord_roles, horizontal_dims, is_curvilinear
from .render import (RenderError, averaging_slice, effective_averages, grid_spacing_km,
                     layer_averaging_stats, line_uses_secondary_axis, maskout_var_config,
                     track_threshold_config,
                     section_path_length_km, section_path_spec, section_terrain_spec,
                     section_x_lonlat, terrain_enabled, vector_v_dataset_id)

# 加算 (value_offset) を持たない種別 (両成分に同じ倍率だけ掛ける)
_SCALE_ONLY_KINDS = ("vector", "stream")
# 軸ごとの変換 ({axis}_value_scale / {axis}_value_offset) を持つ種別と、その軸
_AXIS_KINDS = {"scatter": ("x", "y"), "hist2d": ("x", "y"), "hexbin": ("x", "y"),
               "bubble": ("x", "y", "z")}
# render が layer.averages を適用する plot_type (水平面図・集計・散布は適用しない)
_AVERAGING_PLOT_TYPES = ("section_2d", "line_1d")
_ROLE_ORDER = ("lat", "lon", "time", "vertical")


def _is_identity(scale, offset) -> bool:
    """render.apply_value_transform が何もしない条件と同じ。"""
    return float(scale) == 1.0 and float(offset) == 0.0


def _panel_base(index: int, panel: dict) -> dict:
    label = panel.get("label")
    text = (label.get("text") if isinstance(label, dict) and label.get("show")
            else None)
    return {"panel_index": index, "panel_id": panel.get("panel_id"),
            "panel_label": text or None}


def _layer_variables(layer: dict) -> list[str]:
    """値の変換が掛かる変数名 (種別ごとの在処)。未設定 (None) は除く。"""
    kind = layer.get("kind")
    if kind in _SCALE_ONLY_KINDS:
        names = [layer.get("u_variable"), layer.get("v_variable")]
    elif kind == "stackplot":
        names = list(layer.get("variables") or [])
    elif kind == "fill_between":
        names = [layer.get("variable"), layer.get("variable_upper")]
    elif kind == "track":
        pts = (layer.get("style") or {}).get("points") or {}
        names = [pts.get("variable")] if pts.get("show", True) else []
    else:
        names = [layer.get("variable")]
    return [n for n in names if n]


def _transform_entry(base: dict, variables: list[str], style: dict,
                     axis: str | None, scale_only: bool) -> dict | None:
    prefix = f"{axis}_" if axis else ""
    scale = float(style.get(f"{prefix}value_scale", 1.0))
    offset = float(style.get(f"{prefix}value_offset", 0.0))
    if not variables or _is_identity(scale, offset):
        return None
    return {**base, "type": "value_transform", "variables": list(variables),
            "axis": axis, "scale": scale,
            "offset": None if (scale_only and offset == 0.0) else offset}


def _transform_entries(panel: dict, layer: dict, base: dict) -> list[dict]:
    kind = layer.get("kind")
    style = layer.get("style") or {}
    if kind in _AXIS_KINDS:
        out = []
        for axis in _AXIS_KINDS[kind]:
            var = panel.get(f"{axis}_variable")
            e = _transform_entry(base, [var] if var else [], style, axis, False)
            if e:
                out.append(e)
        return out
    if kind == "track":
        style = style.get("points") or {}
    e = _transform_entry(base, _layer_variables(layer), style, None,
                         kind in _SCALE_ONLY_KINDS)
    return [e] if e else []


def _heatmap_entries(panel: dict, base: dict) -> list[dict]:
    """heatmap はレイヤーを持たず panel 直下の variable / style を使う。"""
    var = panel.get("variable")
    hbase = {**base, "layer_index": None, "kind": "heatmap",
             "dataset_id": panel.get("dataset_id")}
    style = panel.get("style") or {}
    out = []
    e = _transform_entry(hbase, [var] if var else [], style, None, False)
    if e:
        out.append(e)
    out.extend(_maskout_entries(style, hbase, [var] if var else []))
    return out


def _maskout_entries(style: dict, base: dict, variables: list[str]) -> list[dict]:
    """maskout (値で描かない) の条件を 1 条件 1 項目で返す。

    below / above は描画変数の値 (render.apply_maskout と同じ「以下 / 以上」)、
    var_below / var_above は別変数 (maskout_var_config が有効と判定したときだけ)。
    """
    m = style.get("maskout") or {}
    out = []
    for cond in ("below", "above"):
        if m.get(cond) is not None:
            out.append({**base, "type": "maskout", "variables": list(variables),
                        "cond": cond, "value": float(m[cond]), "mask_variable": None})
    cfg = maskout_var_config(style)
    if cfg:
        var, vb, va = cfg
        for cond, val in (("var_below", vb), ("var_above", va)):
            if val is not None:
                out.append({**base, "type": "maskout", "variables": list(variables),
                            "cond": cond, "value": float(val), "mask_variable": var})
    return out


def _time_fixed_entries(panel: dict, layer: dict, base: dict, datasets: dict) -> list[dict]:
    """レイヤーごとの時刻固定 (layer.time_fixed) を 1 項目で返す。

    図の時刻ラベルはパネルの時刻 1 つなので、別の時刻で描いた層があることは図からは
    分からない。読者 (と将来の自分) が気づけるよう、固定した層は**パネルの時刻と同じ値でも**
    必ず出す (時刻送りで動かないことも伝える)。docs/layer_time_fixed_plan.md 弊害 1・2a。
    時刻次元名はそのレイヤーの dataset の役割から取る (align_dim_names で ds0 の名前に
    揃っている)。selection にその次元が無い (UI を経ていない設定) なら出さない。
    """
    if not layer.get("time_fixed"):
        return []
    ds = datasets.get(layer.get("dataset_id"))
    time_dim = detect_coord_roles(ds).get("time") if ds is not None else None
    sel = layer.get("selection") or {}
    if not time_dim or time_dim not in sel:
        return []
    panel_value = (panel.get("selection") or {}).get(time_dim)
    return [{**base, "type": "layer_time_fixed", "variables": _layer_variables(layer),
             "dim": time_dim, "value": str(sel[time_dim]),
             "panel_value": None if panel_value is None else str(panel_value)}]


def _track_maskout_entries(layer: dict, base: dict) -> list[dict]:
    """track の maskout {variable, below, above} は別変数の生の値による条件。"""
    m = (layer.get("style") or {}).get("maskout") or {}
    var = m.get("variable")
    if not var:
        return []
    out = []
    for cond, key in (("var_below", "below"), ("var_above", "above")):
        if m.get(key) is not None:
            out.append({**base, "type": "maskout", "variables": _layer_variables(layer),
                        "cond": cond, "value": float(m[key]), "mask_variable": var})
    return out


def _track_threshold_entries(layer: dict, base: dict) -> list[dict]:
    """track の閾値条件 (layer["threshold"]): 条件変数の生の値によるストームの選択と区間の切り出し。"""
    th = track_threshold_config(layer)
    if th is None:
        return []
    ev = th["value"] if th.get("end_value") is None else th["end_value"]
    return [{**base, "type": "track_threshold", "variables": [th["variable"]],
             "variable": th["variable"], "op": th.get("op") or "ge",
             "value": float(th["value"]), "end": th.get("end") or "track_end",
             "end_value": float(ev)}]


def _vector_entries(layer: dict, base: dict, datasets: dict) -> list[dict]:
    """ベクトル・流線に固有の通知: 弱風の省略 (mask_below) と 2 次元座標格子の非回転。"""
    kind = layer.get("kind")
    if kind not in _SCALE_ONLY_KINDS:
        return []
    out = []
    style = layer.get("style") or {}
    variables = _layer_variables(layer)
    if style.get("mask_below") is not None:
        out.append({**base, "type": "vector_mask", "variables": variables,
                    "value": float(style["mask_below"])})
    ds = datasets.get(layer.get("dataset_id"))
    if ds is not None and is_curvilinear(ds):
        out.append({**base, "type": "vector_no_rotation", "variables": variables})
    return out


def _units_of(ds, var: str | None) -> str | None:
    """変数の units 属性 (空・無しは None)。_attach_units と同じ取り方。"""
    if ds is None or not var or var not in ds:
        return None
    u = ds[var].attrs.get("units")
    return None if u in (None, "") else str(u)


def _same_units(a: str, b: str) -> bool:
    """units 属性の文字列比較 (前後と連続する空白の差だけは無視する)。"""
    return " ".join(a.split()) == " ".join(b.split())


def _error_specs(panel: dict, layer: dict) -> list[tuple]:
    """(軸, 本体の変数, 誤差変数 | None, 定数の誤差 | None) の組。

    render._bar_error_values / _scatter_error_arrays が誤差を描く条件と同じ
    (棒の定数 0 は描かない。散布系の誤差変数は x / y 独立。hexbin は誤差なし)。
    """
    kind = layer.get("kind")
    eb = (layer.get("style") or {}).get("errorbar") or {}
    if kind == "bar":
        src = eb.get("source", "none")
        if src == "variable" and eb.get("variable"):
            return [(None, layer.get("variable"), eb["variable"], None)]
        if src == "constant" and float(eb.get("constant", 0.0)) != 0.0:
            return [(None, layer.get("variable"), None, abs(float(eb["constant"])))]
        return []
    if kind in ("scatter", "bubble"):
        return [(axis, panel.get(f"{axis}_variable"), eb[f"{axis}_variable"], None)
                for axis in ("x", "y") if eb.get(f"{axis}_variable")]
    return []


def _error_entries(panel: dict, layer: dict, base: dict, datasets: dict) -> list[dict]:
    """エラー量に値の変換を掛けないことの通知と、誤差と本体の units の食い違い。"""
    ds = datasets.get(layer.get("dataset_id"))
    style = layer.get("style") or {}
    out = []
    for axis, main, err_var, err_const in _error_specs(panel, layer):
        if not main or (err_var is not None and (ds is None or err_var not in ds)):
            continue
        prefix = f"{axis}_" if axis else ""
        scale = float(style.get(f"{prefix}value_scale", 1.0))
        offset = float(style.get(f"{prefix}value_offset", 0.0))
        err_units = _units_of(ds, err_var)
        common = {**base, "variables": [main], "axis": axis, "err_variable": err_var,
                  "err_constant": err_const, "err_units": err_units}
        if not _is_identity(scale, offset):
            out.append({**common, "type": "error_untransformed",
                        "scale": scale, "offset": offset})
        elif err_var is not None:
            main_units = _units_of(ds, main)
            if main_units and err_units and not _same_units(main_units, err_units):
                out.append({**common, "type": "error_units_mismatch",
                            "main_units": main_units})
    return out


def _line_value_axis(panel: dict, layer: dict) -> str:
    """1 次元プロットでレイヤーの値が載る軸 (render._render_line_1d の描き分けと同じ)。

    横棒 (barh) は値が横軸。secondary_y のレイヤーは右の第 2 軸 (twinx)。
    """
    style = layer.get("style") or {}
    if layer.get("kind") == "bar" and style.get("orientation") == "horizontal":
        return "x"
    if style.get("secondary_y") and line_uses_secondary_axis(panel):
        return "y2"
    return "y"


def _line_axis_entries(panel: dict, base: dict, datasets: dict) -> list[dict]:
    """同じ値の軸に units 属性か値の変換が違う量が重なっていれば、軸ごとに 1 項目。

    量 = 各レイヤーの描画変数 (_layer_variables: 線・束・棒は 1 つ、帯は下側と上側、
    積み上げは全変数)。エラー量は含めない (_error_entries で扱う)。units の分からない
    量は units の比較から外す (値の変換の比較には入れる)。
    """
    if panel.get("plot_type") != "line_1d":
        return []
    by_axis: dict[str, list[dict]] = {}
    for layer in panel.get("layers") or []:
        ds = datasets.get(layer.get("dataset_id"))
        style = layer.get("style") or {}
        scale = float(style.get("value_scale", 1.0))
        offset = float(style.get("value_offset", 0.0))
        for var in _layer_variables(layer):
            by_axis.setdefault(_line_value_axis(panel, layer), []).append(
                {"variable": var, "dataset_id": layer.get("dataset_id"),
                 "units": _units_of(ds, var), "scale": scale, "offset": offset})
    out = []
    for axis in ("y", "y2", "x"):
        entries = by_axis.get(axis) or []
        known = []
        for e in entries:
            if e["units"] and not any(_same_units(e["units"], k) for k in known):
                known.append(e["units"])
        transforms = {(e["scale"], e["offset"]) for e in entries}
        if len(known) > 1 or len(transforms) > 1:
            # 同じ (変数, データセット, 変換) は 1 つにまとめる (帯の上下が同じ変数など)
            uniq = []
            for e in entries:
                if e not in uniq:
                    uniq.append(e)
            out.append({**base, "type": "axis_units_mixed", "layer_index": None,
                        "kind": None, "dataset_id": None, "variables": [],
                        "value_axis": axis, "entries": uniq})
    return out


def _average_specs(layer: dict) -> list[tuple[str | None, str, dict | None]]:
    """(変数名, dataset_id, averages) の組。fill_between の上側は averages_upper。"""
    kind = layer.get("kind")
    dsid = layer.get("dataset_id")
    avg = layer.get("averages")
    if kind == "fill_between":
        specs = [(layer.get("variable"), dsid, avg)]
        if layer.get("variable_upper"):
            specs.append((layer["variable_upper"], dsid, layer.get("averages_upper")))
        return specs
    if kind == "stackplot":
        return [(v, dsid, avg) for v in (layer.get("variables") or [])]
    if kind in _SCALE_ONLY_KINDS:
        return [(layer.get("u_variable"), dsid, avg),
                (layer.get("v_variable"), vector_v_dataset_id(layer), avg)]
    return [(layer.get("variable"), dsid, avg)]


def _average_items(ds, var: str, averages: dict, exclude) -> list[dict]:
    """1 変数に実際に適用される平均を dim ごとに解決する (render と同じ規則)。"""
    roles = detect_coord_roles(ds)
    items = []
    for dim, cfg in effective_averages(ds[var].dims, averages, exclude=exclude).items():
        lo, hi = cfg["range"]
        if dim not in ds.coords:
            # 座標の無い dim は render も切り出せない (UI は提供しない)
            continue
        n = int(averaging_slice(ds[dim], dim, lo, hi, ds).sizes[dim])
        role = next((r for r in _ROLE_ORDER if roles.get(r) == dim), None)
        items.append({"dim": dim, "role": role, "op": cfg.get("op", "mean"),
                      "range": [lo, hi], "n_points": n})
    return items


def _average_entries(panel: dict, layer: dict, base: dict, datasets: dict) -> list[dict]:
    if panel.get("plot_type") not in _AVERAGING_PLOT_TYPES:
        return []
    exclude: tuple = ()
    if panel.get("plot_type") == "line_1d":
        # 1 次元プロットは x 軸を平均しない。ライン (束) は束の次元も平均しない
        exclude = (panel.get("x_dim"),)
        if layer.get("kind") == "line_bundle":
            exclude += (layer.get("bundle_dim"),)
    per_var = []
    for var, dsid, averages in _average_specs(layer):
        if not var or not averages or dsid not in datasets or var not in datasets[dsid]:
            continue
        items = _average_items(datasets[dsid], var, averages, exclude)
        if items:
            per_var.append((var, items))
    if not per_var:
        return []
    # 平均ブロックの要素数・欠損数は描画と同じ経路 (render.layer_averaging_stats)
    # の記録から取る (変数名 → 記録)。実際に平均する変数があるときだけ走らせる
    stats = {st["variable"]: st for st in layer_averaging_stats(panel, layer, datasets)}
    groups: list[tuple[str, list[str], list[dict], dict | None]] = []
    for var, items in per_var:
        st = stats.get(var)
        missing = (None if not st or st["n_nan"] <= 0
                   else {"dims": list(st["dims"]), "n_nan": int(st["n_nan"]),
                         "n_total": int(st["n_total"])})
        key = repr((items, missing))
        for g in groups:
            if g[0] == key:
                g[1].append(var)
                break
        else:
            groups.append((key, [var], items, missing))
    out = []
    for _, variables, items, missing in groups:
        out.extend({**base, "type": "average", "variables": list(variables), **item}
                   for item in items)
        if missing:
            out.append({**base, "type": "average_missing", "variables": list(variables),
                        **missing})
    return out


def _attach_units(notes: list[dict], datasets: dict) -> None:
    """各項目の variables に units 属性を添える ({変数名: units | None})。"""
    for note in notes:
        if note.get("units") is not None:
            continue            # 項目側で付けた units (別データセットの変数を含む地形マスク)
        ds = datasets.get(note.get("dataset_id"))
        note["units"] = {
            v: (str(ds[v].attrs.get("units")) if ds is not None and v in ds
                and ds[v].attrs.get("units") not in (None, "") else None)
            for v in note.get("variables") or []}


def _section_entries(panel: dict, base: dict, datasets: dict) -> list[dict]:
    """鉛直断面の経路の注記 (docs/section_extension_guide.md)。

    - ``section_path``: 経路断面 (等緯度線・等経度線・大円)。点数・経路長・格子間隔
      (render と同じ関数で計算)。内挿は値を作る処理なので必ず出す
    - ``section_grid_line``: 2 次元座標格子の格子線断面。固定した行・列と、その行・列に
      沿った緯度・経度の範囲 (格子が緯線・経線からずれていることに気づけるように)
    - ``section_vector_components``: 大円断面・格子線断面のベクトル・流線は、成分を
      選んだ変数のまま描く (断面方向への射影はしない)
    パネル単位の項目は layer_index None、レイヤー単位 (ベクトル) はそのレイヤー。
    """
    if panel.get("plot_type") != "section_2d":
        return []
    layers = panel.get("layers") or []
    if not layers:
        return []
    ds = datasets.get(layers[0].get("dataset_id"))
    if ds is None:
        return []
    pbase = {**base, "layer_index": None, "kind": None, "dataset_id": None, "variables": []}
    out: list[dict] = []
    spec = panel.get("section_path")
    grid_line = False
    if spec:
        try:
            full = section_path_spec(spec, ds)
            length = section_path_length_km(full)
        except RenderError:
            return []          # 描画側で同じエラーになるので注記は出さない
        kind = full["kind"]
        if kind == "parallel":
            lat_ref = float(full["lat"])
        elif kind == "meridian":
            lat_ref = float(sum(full["lat_range"]) / 2)
        else:
            lat_ref = float((full["start"][1] + full["end"][1]) / 2)
        out.append({**pbase, "type": "section_path", "path_kind": kind, "spec": full,
                    "npoints": int(full["npoints"]), "length_km": float(length),
                    "spacing_km": float(grid_spacing_km(ds, detect_coord_roles(ds), lat_ref))})
    else:
        roles = detect_coord_roles(ds)
        hd = horizontal_dims(ds, roles) if is_curvilinear(ds, roles) else None
        if hd and panel.get("x_dim") in hd:
            grid_line = True
            other = hd[1] if panel["x_dim"] == hd[0] else hd[0]
            selection = {**(panel.get("selection") or {}), **(layers[0].get("selection") or {})}
            ref = section_x_lonlat(panel, datasets)
            if ref is not None and other in selection:
                _x, lon, lat = ref
                out.append({**pbase, "type": "section_grid_line", "x_dim": panel["x_dim"],
                            "fixed_dim": other, "fixed_value": selection[other],
                            "lon_range": [float(_np_min(lon)), float(_np_max(lon))],
                            "lat_range": [float(_np_min(lat)), float(_np_max(lat))]})
    if (spec and spec.get("kind") == "great_circle") or grid_line:
        for j, layer in enumerate(layers):
            if layer.get("kind") in ("vector", "stream"):
                out.append({**base, "layer_index": j, "kind": layer["kind"],
                            "dataset_id": layer.get("dataset_id"),
                            "type": "section_vector_components",
                            "variables": [layer.get("u_variable"), layer.get("v_variable")]})
    # 地形マスク: 地下はデータの値のまま描いて地面で覆う (覆うだけで欠損にはしない)。
    # 色の範囲が自動 (vmin / vmax 未指定) の塗りがあれば、地下の値も範囲に入ることを添える
    if terrain_enabled(panel):
        try:
            tspec = section_terrain_spec(panel, datasets)
        except RenderError:
            tspec = None
        if tspec is not None:
            variables = [tspec["var"]] + ([tspec["hvar"]] if tspec["hvar"] else [])
            units = {tspec["var"]: _units_of(datasets.get(tspec["dsid"]), tspec["var"])}
            if tspec["hvar"]:
                units[tspec["hvar"]] = _units_of(datasets.get(tspec["hdsid"]), tspec["hvar"])
            auto_range = any(
                lay.get("kind") == "fill"
                and ((lay.get("style") or {}).get("vmin") is None
                     or (lay.get("style") or {}).get("vmax") is None)
                for lay in layers)
            out.append({**pbase, "type": "terrain_mask", "method": tspec["method"],
                        "variables": variables, "dataset_id": tspec["dsid"], "units": units,
                        "auto_color_range": bool(auto_range)})
    return out


def _np_min(a):
    import numpy as np
    return np.nanmin(np.asarray(a, dtype=float))


def _np_max(a):
    import numpy as np
    return np.nanmax(np.asarray(a, dtype=float))


def collect_notes(figure_config: dict, datasets: dict) -> list[dict]:
    """figure_config を走査し、値の変換・範囲平均・レイヤーの時刻固定などの項目を図の配置順に返す。

    該当が無ければ空リスト (UI は枠ごと出さない)。datasets は dataset_id →
    xr.Dataset (render_figure に渡すものと同じ)。
    """
    notes: list[dict] = []
    for i, panel in enumerate(figure_config.get("panels") or []):
        base = _panel_base(i, panel)
        if panel.get("plot_type") == "heatmap":
            notes.extend(_heatmap_entries(panel, base))
            continue
        for j, layer in enumerate(panel.get("layers") or []):
            lbase = {**base, "layer_index": j, "kind": layer.get("kind"),
                     "dataset_id": layer.get("dataset_id")}
            notes.extend(_time_fixed_entries(panel, layer, lbase, datasets))
            notes.extend(_transform_entries(panel, layer, lbase))
            if layer.get("kind") == "track":
                notes.extend(_track_threshold_entries(layer, lbase))
                notes.extend(_track_maskout_entries(layer, lbase))
            else:
                notes.extend(_maskout_entries(layer.get("style") or {}, lbase,
                                              _layer_variables(layer)))
            notes.extend(_vector_entries(layer, lbase, datasets))
            notes.extend(_error_entries(panel, layer, lbase, datasets))
            notes.extend(_average_entries(panel, layer, lbase, datasets))
        notes.extend(_line_axis_entries(panel, base, datasets))
        notes.extend(_section_entries(panel, base, datasets))
    _attach_units(notes, datasets)
    return notes
