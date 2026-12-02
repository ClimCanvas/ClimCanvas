# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""図の直下に出す「この図に適用した処理」の整形 (core.notes の項目 → Markdown)。

core.notes.collect_notes が返す中立キーの項目を、パネルごと・レイヤーごとに
まとめた Markdown 1 本にする。表示用の文字列はここで t() で包む (core 層は
i18n を持たない。docs/i18n_guide.md 4 節 7)。負号は全角マイナス (−) で出す
(2026-09-27 ユーザー判断)。app.py は該当項目が 1 つでもあるときだけ枠
(st.container(border=True)) を作ってこの Markdown を置く。
"""

from __future__ import annotations

from climcanvas.ui.constants import KIND_LABELS
from climcanvas.ui.i18n import t

# レイヤーを持たない plot_type の見出し (KIND_LABELS に無いもの)
_NOTE_HEAD_LABELS = {"heatmap": "ヒートマップ"}
# 平均した次元の座標役割 → 見出し。役割の無い dim は "other"
_AVG_ROLE_LABELS = {"lat": "緯度平均", "lon": "経度平均", "time": "時間平均",
                    "vertical": "鉛直平均", "other": "範囲平均"}
_AVG_OP_LABELS = {"mean": "算術平均", "weighted_mean": "cos(lat) 重み付き平均"}
# 1 次元プロットの値の軸 (axis_units_mixed の value_axis) → 見出し
_VALUE_AXIS_LABELS = {"y": "縦軸", "y2": "第 2 軸 (右の縦軸)", "x": "横軸 (横棒)"}


def fmt_num(v) -> str:
    """数値を %g 書式にし、負号を全角マイナス (−) にして返す。数値以外は str のまま。"""
    try:
        s = f"{float(v):g}"
    except (TypeError, ValueError):
        return str(v)
    return s.replace("-", "−")


def _head(note: dict) -> str:
    """項目の見出し: レイヤー種別 (+ 散布系の軸) と変数名。"""
    kind = note.get("kind")
    if kind in KIND_LABELS:
        label = t(KIND_LABELS[kind])
    else:
        label = t(_NOTE_HEAD_LABELS.get(kind, kind))
    axis = f" {note['axis']}" if note.get("axis") else ""
    units = note.get("units") or {}
    names = ", ".join(f"`{v}`" + (f" [{units[v]}]" if units.get(v) else "")
                      for v in note.get("variables") or [])
    return f"{label}{axis} {names}".rstrip()


def _var_label(var: str, units: str | None) -> str:
    return f"`{var}`" + (f" [{units}]" if units else "")


def _axis_mixed_line(note: dict) -> str:
    """同じ値の軸に単位か値の変換が違う量が重なっているときの 1 行。"""
    items = []
    for e in note.get("entries") or []:
        s = _var_label(e["variable"], e.get("units"))
        if not (float(e["scale"]) == 1.0 and float(e["offset"]) == 0.0):
            s += f" (a = {fmt_num(e['scale'])}, b = {fmt_num(e['offset'])})"
        items.append(s)
    axis = t(_VALUE_AXIS_LABELS.get(note.get("value_axis"), "縦軸"))
    return t("{axis}: 単位か値の変換が違う可能性のある量が重なっている — {items}",
             axis=axis, items=", ".join(items))


def _body(note: dict) -> str:
    kind = note["type"]
    if kind == "error_untransformed":
        if note.get("err_variable"):
            return t("エラー量 {err} には値の変換を掛けていない (誤差は図の単位で用意する)",
                     err=_var_label(note["err_variable"], note.get("err_units")))
        return t("エラー量 (定数 {c}) には値の変換を掛けていない (誤差は図の単位で用意する)",
                 c=fmt_num(note["err_constant"]))
    if kind == "error_units_mismatch":
        return t("エラー量 {err} の単位が本体の [{units}] と違う可能性がある",
                 err=_var_label(note["err_variable"], note.get("err_units")),
                 units=note["main_units"])
    if kind == "value_transform":
        if note.get("offset") is None:
            return t("倍率 a = {a} (加算なし)", a=fmt_num(note["scale"]))
        return t("値の変換 a = {a}, b = {b}",
                 a=fmt_num(note["scale"]), b=fmt_num(note["offset"]))
    if kind == "maskout":
        v = fmt_num(note["value"])
        cond = note.get("cond")
        if cond == "below":
            return t("マスクアウト: {v} 以下を描かない", v=v)
        if cond == "above":
            return t("マスクアウト: {v} 以上を描かない", v=v)
        if cond == "var_below":
            return t("マスクアウト: `{var}` が {v} 以下の位置を描かない",
                     var=note.get("mask_variable"), v=v)
        return t("マスクアウト: `{var}` が {v} 以上の位置を描かない",
                 var=note.get("mask_variable"), v=v)
    if kind == "track_threshold":
        v, var = fmt_num(note["value"]), note["variable"]
        if note.get("end") == "until_fail":
            ev = fmt_num(note["end_value"])
            if note.get("op") == "le":
                return t("閾値で選ぶ・切り出す: `{var}` が {v} 以下に達したトラックだけ、"
                         "達した点から {ev} 超になる手前まで", var=var, v=v, ev=ev)
            return t("閾値で選ぶ・切り出す: `{var}` が {v} 以上に達したトラックだけ、"
                     "達した点から {ev} 未満になる手前まで", var=var, v=v, ev=ev)
        if note.get("op") == "le":
            return t("閾値で選ぶ・切り出す: `{var}` が {v} 以下に達したトラックだけ、"
                     "達した点から最後まで", var=var, v=v)
        return t("閾値で選ぶ・切り出す: `{var}` が {v} 以上に達したトラックだけ、"
                 "達した点から最後まで", var=var, v=v)
    if kind == "vector_mask":
        return t("|V| が {v} 以下のベクトルを描かない", v=fmt_num(note["value"]))
    if kind == "vector_no_rotation":
        return t("2 次元座標格子: 成分を東西・南北とみなして描く (格子相対風の回転なし)")
    if kind == "section_vector_components":
        return t("断面のベクトル・流線の成分は選んだ変数のまま (断面方向への射影はしない)")
    if kind == "layer_time_fixed":
        pv = note.get("panel_value")
        if pv is not None and pv != note["value"]:
            return t("時刻をこのレイヤーで固定: {dim} = {value} (パネルの時刻 {panel_value} とは別。"
                     "時刻送りでも変わらない)",
                     dim=note["dim"], value=note["value"], panel_value=pv)
        return t("時刻をこのレイヤーで固定: {dim} = {value} (時刻送りでも変わらない)",
                 dim=note["dim"], value=note["value"])
    if kind == "section_path":
        return _section_path_line(note)
    if kind == "terrain_mask":
        return _terrain_line(note)
    if kind == "section_grid_line":
        return t("格子線に沿う断面 ({dim} = {v}: 緯度 {lat0}〜{lat1}°N、経度 {lon0}〜{lon1}°E)、内挿なし",
                 dim=note["fixed_dim"], v=fmt_num(note["fixed_value"]),
                 lat0=f"{note['lat_range'][0]:.1f}", lat1=f"{note['lat_range'][1]:.1f}",
                 lon0=f"{note['lon_range'][0]:.1f}", lon1=f"{note['lon_range'][1]:.1f}")
    if kind == "average_missing":
        return t("平均範囲内の欠損 {n} / {total} 要素 (平均から除外)",
                 n=note["n_nan"], total=note["n_total"])
    role = note.get("role") if note.get("role") in _AVG_ROLE_LABELS else "other"
    lo, hi = note["range"]
    op = note.get("op", "mean")
    return t("{what} {dim} {lo}〜{hi} ({op}、{n} 格子点)",
             what=t(_AVG_ROLE_LABELS[role]), dim=note["dim"],
             lo=fmt_num(lo), hi=fmt_num(hi),
             op=t(_AVG_OP_LABELS.get(op, op)), n=note["n_points"])


def _section_path_line(note: dict) -> str:
    """経路断面の 1 行: 経路の種類と位置、点数・点の間隔・格子間隔、双一次内挿。"""
    spec = note["spec"]
    n = note["npoints"]
    common = t("{n} 点、点の間隔 約 {step} km (格子間隔 約 {grid} km)、周りの 4 格子点から双一次内挿",
               n=n, step=f"{note['length_km'] / max(n - 1, 1):.1f}",
               grid=f"{note['spacing_km']:.1f}")
    kind = note["path_kind"]
    if kind == "parallel":
        head = t("等緯度線 {lat}°N に沿う断面 (経度 {lo}〜{hi})",
                 lat=fmt_num(spec["lat"]), lo=fmt_num(spec["lon_range"][0]),
                 hi=fmt_num(spec["lon_range"][1]))
    elif kind == "meridian":
        head = t("等経度線 {lon}°E に沿う断面 (緯度 {lo}〜{hi})",
                 lon=fmt_num(spec["lon"]), lo=fmt_num(spec["lat_range"][0]),
                 hi=fmt_num(spec["lat_range"][1]))
    else:
        head = t("大円に沿う断面 ({lon1}, {lat1}) → ({lon2}, {lat2})、長さ {length} km",
                 lon1=fmt_num(spec["start"][0]), lat1=fmt_num(spec["start"][1]),
                 lon2=fmt_num(spec["end"][0]), lat2=fmt_num(spec["end"][1]),
                 length=f"{note['length_km']:.0f}")
    return f"{head}: {common}"


_TERRAIN_METHOD_LABELS = {"surface_pressure": "地上気圧", "surface_height": "地形高度",
                          "height_field": "高度の変数と地形高度"}


def _terrain_line(note: dict) -> str:
    """地形マスクの 1 行: 方法と変数、覆うだけで欠損にしないこと、自動範囲の注意。"""
    units = note.get("units") or {}
    names = ", ".join(f"`{v}`" + (f" [{units[v]}]" if units.get(v) else "")
                      for v in note.get("variables") or [])
    text = t("地形マスク: 地面より下もデータの値のまま描き、{method} ({vars}) から求めた地面で覆う (欠損にはしない)",
             method=t(_TERRAIN_METHOD_LABELS.get(note["method"], note["method"])), vars=names)
    if note.get("auto_color_range"):
        text += t("。色の自動範囲には地面より下の値も含まれる")
    return text


def format_notes(notes: list[dict]) -> str:
    """項目をパネル → レイヤー (変数・軸) の順にまとめた Markdown を返す。

    1 レイヤーに項目が 1 つなら 1 行、複数なら見出しの下に入れ子の箇条書き。
    項目の順序 (= collect_notes の走査順 = 図の配置順・レイヤー順) は保つ。
    """
    lines = [f"**{t('この図に適用した処理')}**"]
    by_panel: dict[int, list[dict]] = {}
    for note in notes:
        by_panel.setdefault(note["panel_index"], []).append(note)
    for pidx, items in by_panel.items():
        head = t("パネル {n}", n=pidx + 1)
        if items[0].get("panel_label"):
            head += f" {items[0]['panel_label']}"
        lines.append("")
        lines.append(f"**{head}**")
        groups: dict[tuple, list[dict]] = {}
        for note in items:
            if note["type"] == "axis_units_mixed":
                # パネル単位の項目 (レイヤーに属さない)。軸ごとに 1 行
                key = ("axis", note.get("value_axis"))
            elif note["type"] in ("section_path", "section_grid_line", "terrain_mask"):
                key = ("section", note["type"])
            else:
                key = (note.get("layer_index"), tuple(note.get("variables") or ()),
                       note.get("axis"))
            groups.setdefault(key, []).append(note)
        for group in groups.values():
            if group[0]["type"] == "axis_units_mixed":
                lines.append(f"- {_axis_mixed_line(group[0])}")
            elif group[0]["type"] in ("section_path", "section_grid_line", "terrain_mask"):
                lines.append(f"- {_body(group[0])}")
            elif len(group) == 1:
                lines.append(f"- {_head(group[0])}: {_body(group[0])}")
            else:
                lines.append(f"- {_head(group[0])}")
                lines.extend(f"    - {_body(n)}" for n in group)
    return "\n".join(lines)
