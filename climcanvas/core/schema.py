# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""figure_config の JSON Schema を `config.py` の `default_*()` から生成し、設定を検査する。

目的 (docs/agent_handoff_plan.md、案 3): AI エージェントや外部ツールが figure_config を
ソースを読まずに正しく書けるように、項目名・型・選択肢を機械可読な形で公開する。
手書きの表は実装とずれていくので、既定値の辞書 (`default_*()`) から型を推論し、
選択肢 (列挙) はこのモジュールの表に置いて `tests/test_schema.py` がコアや UI の定義と
一致することを検査する。

設計:
- 既定値 → 型。bool → boolean、int / float → number、str → string、list → array、
  dict → object (`additionalProperties: false`、**未知のキー = 綴り違いを検出する**のが主目的)。
  空の dict (`selection` / `averages` / `ranges` 等、次元名がキーになるもの) は自由形式。
  None の既定値は型を限定しない。既定値が非 None でも null は常に許す (UI は None を書くことがある)。
- `_` で始まるキー (例 `_color_labels`) はどの object でも許す (render / scriptgen が読まない透過メタ)。
- パネルは `plot_type`、レイヤーは `kind` で形が決まる (多態)。全体の Schema では `oneOf` で表し、
  `validate_config()` は Python 側で先に振り分けて、該当する定義だけで検査する (エラーの位置が
  分かりやすい)。
- 検査は `jsonschema` があればそれを使い、無ければ最小限の自前検査 (`_MiniValidator`) で代用する。

生成した Schema は `schema/figure_config.schema.json` にコミットし、`tests/test_schema.py` が
生成結果と一致することを確かめる (ずれたら `python -m climcanvas schema -o schema/figure_config.schema.json`)。
"""
from __future__ import annotations

import copy
import json
from typing import Any, Callable, Iterator

from climcanvas.core import config as C
from climcanvas.core.render import PROJECTIONS

SCHEMA_DIALECT = "https://json-schema.org/draft/2020-12/schema"
SCHEMA_ID = "https://github.com/ClimCanvas/ClimCanvas/schema/figure_config.schema.json"
HANDOFF_SCHEMA_ID = "https://github.com/ClimCanvas/ClimCanvas/schema/handoff.schema.json"
HANDOFF_FORMAT = "climcanvas-handoff/1"

# --- 多態の表 (新しい plot_type / kind を足したらここにも足す。docs/new_drawing_playbook.md) ---

PANEL_DEFAULTS: dict[str, Callable[[], dict]] = {
    "horizontal_map": C.default_panel,
    "section_2d": C.default_section_panel,
    "line_1d": C.default_line_panel,
    "dist_1d": C.default_dist_panel,
    "scatter_2d": C.default_scatter_panel,
    "heatmap": C.default_heatmap_panel,
    "agg_2d": C.default_agg_panel,
}

LAYER_DEFAULTS: dict[str, Callable[[], dict]] = {
    "fill": lambda: C.default_fill_layer("ds0", "var"),
    "hatch": lambda: C.default_hatch_layer("ds0", "var"),
    "contour": lambda: C.default_contour_layer("ds0", "var"),
    "vector": lambda: C.default_vector_layer("ds0", "u", "v"),
    "stream": lambda: C.default_stream_layer("ds0", "u", "v"),
    "map_scatter": lambda: C.default_map_scatter_layer("ds0", "var"),
    "track": lambda: C.default_track_layer("ds0"),
    "line": lambda: C.default_line_layer("ds0", "var"),
    "line_bundle": lambda: C.default_line_bundle_layer("ds0", "var"),
    "fill_between": lambda: C.default_fill_between_layer("ds0", "var"),
    "stackplot": lambda: C.default_stackplot_layer("ds0", ["a", "b"]),
    "bar": lambda: C.default_bar_layer("ds0", "var"),
    "hist": lambda: C.default_hist_layer("ds0"),
    "ecdf": lambda: C.default_ecdf_layer("ds0"),
    "box": lambda: C.default_box_layer("ds0"),
    "violin": lambda: C.default_violin_layer("ds0"),
    "scatter": lambda: C.default_scatter_layer("ds0"),
    "bubble": lambda: C.default_bubble_layer("ds0"),
    "hist2d": lambda: C.default_hist2d_layer("ds0"),
    "hexbin": lambda: C.default_hexbin_layer("ds0"),
}

# plot_type ごとに置けるレイヤー kind (app.py の layers_ui の allowed_kinds と同じ。tests が照合)
KINDS_BY_PLOT_TYPE: dict[str, list[str]] = {
    "horizontal_map": ["fill", "hatch", "contour", "vector", "stream", "map_scatter", "track"],
    "section_2d": ["fill", "hatch", "contour", "vector", "stream"],
    "line_1d": ["line", "line_bundle", "fill_between", "stackplot", "bar"],
    "dist_1d": ["hist", "ecdf", "line", "box", "violin"],   # ヒストグラム系は line (理論曲線等) も置ける
    "scatter_2d": ["scatter", "bubble"],
    "heatmap": [],
    "agg_2d": ["hist2d", "hexbin"],
}

# リスト項目の既定値 (親のキー名 → 要素の default_*)。
LIST_ITEM_DEFAULTS: dict[str, Callable[[], dict]] = {
    "texts": C.default_text_annotation,
    "markers": C.default_marker_annotation,
    "reflines": C.default_refline,
    "spans": C.default_background_span,
    "summaries": C.default_bundle_summary,
}

# 列挙値 (UI の定数・render の分岐と一致することを tests/test_schema.py が検査する)
ENUMS: dict[str, list[str]] = {
    "plot_type": list(PANEL_DEFAULTS),
    "kind": list(LAYER_DEFAULTS),
    "projection.name": list(PROJECTIONS),
    "extend": ["both", "neither", "min", "max"],
    "fill.method": ["contourf", "pcolormesh"],
    "colorbar.location": ["right", "bottom", "left", "top"],
    "title_loc": ["left", "center", "right"],       # panel.title_loc / panel.time_label.loc
    # 名前と matplotlib の短い記号の両方を受ける (UI は名前、render は両方を解釈する)
    "linestyle": ["solid", "dashed", "dotted", "dashdot", "-", "--", ":", "-."],
    "gridlines.linestyle": [":", "-", "--"],
    "hatch.pattern": ["/", "\\", "-", "|", "+", "x", "o", "."],
    "emphasis.label_mode": ["inherit", "on", "off"],   # 等値線の対象レベルのラベル
}

_NUMBER = {"type": ["number", "null"]}
_STRING = {"type": ["string", "null"]}
_BOOL = {"type": ["boolean", "null"]}
_ANY: dict = {}
# 次元名をキーにする辞書 (値 = 座標の値。時刻は ISO 文字列 "2024-01-01T06:00:00"、数値はそのまま)
_SELECTION = {"type": ["object", "null"],
              "description": "dimension name -> coordinate value to fix (time as an ISO string)",
              "additionalProperties": {"type": ["number", "string", "null"]}}
# 範囲平均: {次元名: {"op": "mean" | "weighted_mean", "range": [下限, 上限]}}
_AVERAGES = {"type": ["object", "null"],
             "description": "dimension name -> average over [lo, hi] (op: mean or weighted_mean)",
             "additionalProperties": {"type": "object",
                                      "properties": {"op": {"enum": ["mean", "weighted_mean"]},
                                                     "range": {"type": ["array", "null"], "items": {"type": "number"},
                                                               "minItems": 2, "maxItems": 2}},
                                      "additionalProperties": False}}
# 軸方向の範囲制限: {次元名: [下限, 上限]}
_RANGES = {"type": ["object", "null"], "description": "dimension name -> [lo, hi] limits along an axis",
           "additionalProperties": {"type": ["array", "null"], "items": {"type": ["number", "string", "null"]},
                                    "minItems": 2, "maxItems": 2}}


def _enum(name: str) -> dict:
    return {"enum": list(ENUMS[name]) + [None]}


# 既定値からの推論を上書きする項目 (パスは親からの相対。"*" はリスト要素)
_OVERRIDES: dict[str, dict] = {
    "figure.figsize": {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2},
    "figure.layout.mosaic": _STRING,
    "figure.layout.width_ratios": {"type": ["array", "null"], "items": {"type": "number"}},
    "figure.layout.height_ratios": {"type": ["array", "null"], "items": {"type": "number"}},
    "panel.plot_type": {"type": "string", "enum": ENUMS["plot_type"]},
    "panel.title_loc": _enum("title_loc"),
    "panel.time_label.loc": _enum("title_loc"),
    "panel.selection": _SELECTION,
    "panel.ranges": _RANGES,
    "layer.selection": _SELECTION,
    "layer.averages": _AVERAGES,
    "layer.x_fixed": _SELECTION,
    "layer.y_fixed": _SELECTION,
    "panel.projection.name": {"type": "string", "enum": ENUMS["projection.name"]},
    "panel.region": {"type": ["object", "null"],
                     "properties": {k: {"type": "number"} for k in ("lon_min", "lon_max", "lat_min", "lat_max")},
                     "required": ["lon_min", "lon_max", "lat_min", "lat_max"],
                     "additionalProperties": False},
    "panel.map.boxes": {"type": "array", "items": {
        "type": "object",
        "properties": {k: {"type": "number"} for k in ("lon_min", "lon_max", "lat_min", "lat_max")},
        "required": ["lon_min", "lon_max", "lat_min", "lat_max"]}},
    "panel.map.section_paths": {"type": "array", "items": {
        "type": "object",
        "properties": {"panel_id": _STRING, "color": _STRING, "width": _NUMBER, "linestyle": _STRING,
                       "end_labels": _BOOL, "labels": {"type": ["array", "null"], "items": {"type": "string"}}}}},
    "panel.map.gridlines.linestyle": _enum("gridlines.linestyle"),
    "layer.kind": {"type": "string", "enum": ENUMS["kind"]},
    "layer.style.vmin": _NUMBER,
    "layer.style.vmax": _NUMBER,
    "layer.style.levels": {"type": ["integer", "array", "null"], "items": {"type": "number"}},
    "layer.style.cmap": _STRING,
    "layer.style.extend": _enum("extend"),
    "layer.style.method": _enum("fill.method"),
    "layer.style.colorbar.location": _enum("colorbar.location"),
    "layer.style.pattern": _enum("hatch.pattern"),
    "layer.style.linestyle": _enum("linestyle"),
    "layer.style.negative_linestyle": _enum("linestyle"),
    "layer.style.emphasis.label_mode": _enum("emphasis.label_mode"),
}


# ---------- 既定値 → Schema ----------

def _leaf(value: Any) -> dict:
    if isinstance(value, bool):
        return dict(_BOOL)
    if isinstance(value, (int, float)):
        return dict(_NUMBER)
    if isinstance(value, str):
        return dict(_STRING)
    return dict(_ANY)


def _schema_from_default(value: Any, path: str, scope: str) -> dict:
    """既定値 value の Schema。path は scope ("figure" / "panel" / "layer") からのドット区切り。"""
    key = f"{scope}.{path}" if path else scope
    if key in _OVERRIDES:
        return copy.deepcopy(_OVERRIDES[key])
    if isinstance(value, dict):
        if not value:
            return {"type": ["object", "null"]}            # 次元名などがキーになる自由形式
        props = {k: _schema_from_default(v, f"{path}.{k}" if path else k, scope)
                 for k, v in value.items()}
        return {"type": ["object", "null"], "properties": props,
                "patternProperties": {"^_": {}}, "additionalProperties": False}
    if isinstance(value, list):
        leaf = path.rsplit(".", 1)[-1]
        if leaf in LIST_ITEM_DEFAULTS:
            item = _schema_from_default(LIST_ITEM_DEFAULTS[leaf](), f"{path}.*", scope)
            return {"type": ["array", "null"], "items": item}
        if value:
            return {"type": ["array", "null"], "items": _schema_from_default(value[0], f"{path}.*", scope)}
        return {"type": ["array", "null"]}
    return _leaf(value)


def _strip_root_null(schema: dict) -> dict:
    """トップレベル (figure / panel / layer) は null にしない。"""
    s = dict(schema)
    s["type"] = "object"
    return s


def layer_schema(kind: str) -> dict:
    s = _strip_root_null(_schema_from_default(LAYER_DEFAULTS[kind](), "", "layer"))
    s["properties"]["kind"] = {"const": kind}
    s["required"] = ["kind"]
    s["title"] = f"layer kind={kind}"
    return s


def panel_schema(plot_type: str) -> dict:
    s = _strip_root_null(_schema_from_default(PANEL_DEFAULTS[plot_type](), "", "panel"))
    s["properties"]["plot_type"] = {"const": plot_type}
    s["required"] = ["plot_type"]
    s["title"] = f"panel plot_type={plot_type}"
    kinds = KINDS_BY_PLOT_TYPE[plot_type]
    if "layers" in s["properties"]:
        s["properties"]["layers"] = {
            "type": ["array", "null"],
            "items": {"oneOf": [{"$ref": f"#/$defs/layer_{k}"} for k in kinds]} if kinds else {},
        }
    return s


def figure_schema() -> dict:
    fig = C.default_figure_config()["figure"]
    return _strip_root_null(_schema_from_default(fig, "", "figure"))


def build_schema() -> dict:
    """figure_config 全体の JSON Schema (draft 2020-12)。"""
    defs = {f"layer_{k}": layer_schema(k) for k in LAYER_DEFAULTS}
    defs.update({f"panel_{p}": panel_schema(p) for p in PANEL_DEFAULTS})
    defs["figure"] = figure_schema()
    return {
        "$schema": SCHEMA_DIALECT,
        "$id": SCHEMA_ID,
        "title": "ClimCanvas figure_config",
        "description": ("Figure configuration consumed by climcanvas.core.render.render_figure and "
                        "climcanvas.core.scriptgen.generate_script. Generated from "
                        "climcanvas/core/config.py default_*() by climcanvas.core.schema; do not edit by hand."),
        "type": "object",
        "properties": {
            "figure": {"$ref": "#/$defs/figure"},
            "panels": {"type": "array", "minItems": 1,
                       "items": {"oneOf": [{"$ref": f"#/$defs/panel_{p}"} for p in PANEL_DEFAULTS]}},
        },
        "required": ["panels"],
        "patternProperties": {"^_": {}},
        "additionalProperties": False,
        "$defs": defs,
    }


def build_handoff_schema() -> dict:
    """受け渡しファイル (封筒) の Schema。figure_config とデータファイルのパスを一緒に運ぶ。"""
    return {
        "$schema": SCHEMA_DIALECT,
        "$id": HANDOFF_SCHEMA_ID,
        "title": "ClimCanvas handoff envelope",
        "description": ("A figure_config together with the netCDF files it refers to. 'datasets' maps "
                        "layer dataset_id values to files (a path, a glob pattern or a .lst list file; "
                        "relative paths are resolved from the envelope's directory). 'notes' records "
                        "what an agent changed or dropped when it re-drew a figure for ClimCanvas."),
        "type": "object",
        "properties": {
            "format": {"const": HANDOFF_FORMAT},
            "created": _STRING,
            "generator": {"type": ["object", "null"]},
            "climcanvas_version": _STRING,
            "datasets": {"type": "array", "minItems": 1, "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "path": {"type": "string"},
                               "coord_files": {"type": ["array", "null"], "items": {"type": "string"}}},
                "required": ["id", "path"], "additionalProperties": False}},
            "figure_config": {"$ref": SCHEMA_ID},
            "notes": {"type": ["array", "null"], "items": {"type": "string"}},
        },
        "required": ["format", "datasets", "figure_config"],
        "additionalProperties": False,
    }


def schema_json(handoff: bool = False) -> str:
    return json.dumps(build_handoff_schema() if handoff else build_schema(),
                      ensure_ascii=False, indent=2) + "\n"


# ---------- 検査 ----------

class Problem:
    """検査で見つかった 1 件。severity は "error" か "warning" (未知のキー)。"""

    def __init__(self, path: str, message: str, severity: str = "error"):
        self.path, self.message, self.severity = path, message, severity

    def __repr__(self) -> str:
        return f"{self.severity}: {self.path or '$'}: {self.message}"


def _json_path(parts) -> str:
    out = "$"
    for p in parts:
        out += f"[{p}]" if isinstance(p, int) else f".{p}"
    return out


class _MiniValidator:
    """jsonschema が無い環境向けの最小検査 (type / enum / const / properties / additionalProperties /
    patternProperties / required / items / minItems / maxItems / oneOf / $ref)。"""

    def __init__(self, root: dict):
        self.root = root

    def _resolve(self, ref: str) -> dict:
        node: Any = self.root
        for part in ref.split("#", 1)[1].strip("/").split("/"):
            node = node[part]
        return node

    def iter_errors(self, value: Any, schema: dict, parts: tuple = ()) -> Iterator[Problem]:
        if "$ref" in schema:
            schema = self._resolve(schema["$ref"])
        if "const" in schema and value != schema["const"]:
            yield Problem(_json_path(parts), f"must be {schema['const']!r}")
            return
        if "enum" in schema and value not in schema["enum"]:
            yield Problem(_json_path(parts), f"{value!r} is not one of {schema['enum']!r}")
            return
        types = schema.get("type")
        if types is not None:
            allowed = types if isinstance(types, list) else [types]
            if not any(self._is_type(value, t) for t in allowed):
                yield Problem(_json_path(parts), f"{value!r} is not of type {', '.join(allowed)}")
                return
        if "oneOf" in schema:
            ok = 0
            for sub in schema["oneOf"]:
                if not list(self.iter_errors(value, sub, parts)):
                    ok += 1
            if ok != 1:
                yield Problem(_json_path(parts), f"is valid under {ok} of the alternatives, expected exactly 1")
        if isinstance(value, dict):
            props = schema.get("properties", {})
            for req in schema.get("required", []):
                if req not in value:
                    yield Problem(_json_path(parts), f"'{req}' is a required property")
            import re
            patterns = [re.compile(p) for p in schema.get("patternProperties", {})]
            for k, v in value.items():
                if k in props:
                    yield from self.iter_errors(v, props[k], parts + (k,))
                elif any(p.search(k) for p in patterns):
                    continue
                elif schema.get("additionalProperties") is False:
                    yield Problem(_json_path(parts), f"unknown key(s) [{k!r}] (not in the schema; check the spelling)",
                                  severity="warning")
        if isinstance(value, list):
            if "minItems" in schema and len(value) < schema["minItems"]:
                yield Problem(_json_path(parts), f"{value!r} is too short")
            if "maxItems" in schema and len(value) > schema["maxItems"]:
                yield Problem(_json_path(parts), f"{value!r} is too long")
            if "items" in schema and schema["items"]:
                for i, v in enumerate(value):
                    yield from self.iter_errors(v, schema["items"], parts + (i,))

    @staticmethod
    def _is_type(value: Any, t: str) -> bool:
        if t == "null":
            return value is None
        if t == "boolean":
            return isinstance(value, bool)
        if t == "integer":
            return isinstance(value, int) and not isinstance(value, bool) or (
                isinstance(value, float) and value.is_integer())
        if t == "number":
            return isinstance(value, (int, float)) and not isinstance(value, bool)
        if t == "string":
            return isinstance(value, str)
        if t == "array":
            return isinstance(value, list)
        if t == "object":
            return isinstance(value, dict)
        return True


def _iter_errors(value: Any, schema: dict, root: dict, parts: tuple) -> Iterator[Problem]:
    """jsonschema があればそれで、無ければ _MiniValidator で検査する。未知のキーは warning。"""
    try:
        from jsonschema import validators
    except ImportError:
        yield from _MiniValidator(root).iter_errors(value, schema, parts)
        return
    cls = validators.validator_for(root)
    sub = dict(schema)
    sub["$defs"] = root.get("$defs", {})
    validator = cls(sub)
    for err in sorted(validator.iter_errors(value), key=lambda e: list(e.absolute_path)):
        path = _json_path(parts + tuple(err.absolute_path))
        if err.validator == "additionalProperties":
            known = set((err.schema or {}).get("properties", {}))
            extras = [k for k in err.instance if k not in known and not str(k).startswith("_")]
            yield Problem(path, f"unknown key(s) {extras!r} (not in the schema; check the spelling)", "warning")
        else:
            yield Problem(path, err.message, "error")


def validate_config(cfg: Any) -> list[Problem]:
    """figure_config を検査して問題の一覧を返す (空なら合格)。

    panels / layers は plot_type / kind で先に振り分け、該当する定義だけで検査する
    (全体 Schema の oneOf より位置と理由が分かりやすい)。
    """
    root = build_schema()
    problems: list[Problem] = []
    if not isinstance(cfg, dict):
        return [Problem("$", "figure_config must be an object")]
    top = {k: v for k, v in root.items() if k not in ("properties", "required")}
    top.update({"type": "object", "properties": {"figure": root["properties"]["figure"],
                                                  "panels": {"type": "array", "minItems": 1}},
                "required": ["panels"]})
    problems += list(_iter_errors(cfg, top, root, ()))
    panels = cfg.get("panels")
    if not isinstance(panels, list):
        return problems
    for i, panel in enumerate(panels):
        pparts = ("panels", i)
        if not isinstance(panel, dict):
            problems.append(Problem(_json_path(pparts), "panel must be an object"))
            continue
        pt = panel.get("plot_type")
        if pt not in PANEL_DEFAULTS:
            problems.append(Problem(_json_path(pparts + ("plot_type",)),
                                    f"{pt!r} is not one of {list(PANEL_DEFAULTS)!r}"))
            continue
        pschema = copy.deepcopy(root["$defs"][f"panel_{pt}"])
        pschema["properties"]["layers"] = {"type": ["array", "null"]}     # レイヤーは下で個別に
        problems += list(_iter_errors(panel, pschema, root, pparts))
        for j, layer in enumerate(panel.get("layers") or []):
            lparts = pparts + ("layers", j)
            if not isinstance(layer, dict):
                problems.append(Problem(_json_path(lparts), "layer must be an object"))
                continue
            kind = layer.get("kind")
            allowed = KINDS_BY_PLOT_TYPE[pt]
            if kind not in LAYER_DEFAULTS:
                problems.append(Problem(_json_path(lparts + ("kind",)),
                                        f"{kind!r} is not one of {list(LAYER_DEFAULTS)!r}"))
                continue
            if kind not in allowed:
                problems.append(Problem(_json_path(lparts + ("kind",)),
                                        f"layer kind {kind!r} cannot be used in plot_type {pt!r} "
                                        f"(allowed: {allowed!r})"))
            problems += list(_iter_errors(layer, root["$defs"][f"layer_{kind}"], root, lparts))
    return problems


def validate_handoff(env: Any) -> list[Problem]:
    """封筒 (handoff) の検査。figure_config 部分は validate_config に委ねる。"""
    root = build_handoff_schema()
    if not isinstance(env, dict):
        return [Problem("$", "handoff must be an object")]
    outer = copy.deepcopy(root)
    outer["properties"]["figure_config"] = {"type": "object"}
    problems = list(_iter_errors(env, outer, outer, ()))
    fc = env.get("figure_config")
    if isinstance(fc, dict):
        for p in validate_config(fc):
            p.path = "$.figure_config" + p.path[1:]
            problems.append(p)
    return problems


def is_handoff(obj: Any) -> bool:
    return isinstance(obj, dict) and str(obj.get("format", "")).startswith("climcanvas-handoff/")
