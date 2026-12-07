# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""figure_config の JSON Schema (climcanvas/core/schema.py) のテスト。

- schema/*.schema.json が生成器の出力と一致する (ずれたら `python -m climcanvas schema -o ...`)
- 多態の表 (PANEL_DEFAULTS / LAYER_DEFAULTS / KINDS_BY_PLOT_TYPE) と列挙 (ENUMS) が
  config.py / render.py / UI の定義と一致する (新しい描画種別の触り忘れを検出)
- 既定値・ランダム config・旧 fixture・**UI が組み立てた panel 設定 (全モード)** が合格する
- 綴り違い・型違い・選択肢外・モードに置けない kind を検出する。jsonschema 無しの自前検査も同じ結果
"""
from __future__ import annotations

import ast
import builtins
import copy
import json
import pathlib
import re

import pytest

from climcanvas.core import config as C
from climcanvas.core import render as mc_render
from climcanvas.core import schema as S
from climcanvas.ui import constants as UC
from scripts.make_sample_1d_data import create_time_dataset
from scripts.make_sample_2d_data import create_matrix_dataset

ROOT = pathlib.Path(__file__).resolve().parents[1]
REGEN = "regenerate with: python -m climcanvas schema -o schema/figure_config.schema.json (and --handoff -o schema/handoff.schema.json)"


# ---------- 生成物 ----------

def test_schema_files_match_generator():
    stored = json.loads((ROOT / "schema" / "figure_config.schema.json").read_text(encoding="utf-8"))
    assert stored == S.build_schema(), REGEN
    stored = json.loads((ROOT / "schema" / "handoff.schema.json").read_text(encoding="utf-8"))
    assert stored == S.build_handoff_schema(), REGEN


def test_schema_is_valid_draft_2020_12():
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.Draft202012Validator.check_schema(S.build_schema())
    jsonschema.Draft202012Validator.check_schema(S.build_handoff_schema())


# ---------- 表の整合 ----------

def test_tables_cover_every_plot_type_and_kind():
    assert set(S.LAYER_DEFAULTS) == set(UC.KIND_LABELS), "LAYER_DEFAULTS と KIND_LABELS がずれている"
    assert set().union(*S.KINDS_BY_PLOT_TYPE.values()) == set(UC.KIND_LABELS), \
        "どの plot_type にも置けない kind がある (KINDS_BY_PLOT_TYPE)"
    src = (ROOT / "climcanvas" / "core" / "config.py").read_text(encoding="utf-8")
    plot_types = set(re.findall(r'_panel_common\("(\w+)"\)', src))
    assert plot_types == set(S.PANEL_DEFAULTS) == set(S.KINDS_BY_PLOT_TYPE)
    for pt, build in S.PANEL_DEFAULTS.items():
        assert build()["plot_type"] == pt
    for kind, build in S.LAYER_DEFAULTS.items():
        assert build()["kind"] == kind
    for name in S.LIST_ITEM_DEFAULTS:
        assert f'"{name}"' in src


def _literal_list(text: str) -> list[str]:
    return list(ast.literal_eval("[" + text.strip().strip(",") + "]"))   # 先頭・末尾の "," を除く


def test_kinds_by_plot_type_matches_app():
    """app.py の各モードの許可 kind (layers_ui の引数) と KINDS_BY_PLOT_TYPE が一致する。
    app.py の書き方が変わって正規表現が合わなくなったら、ここと schema.py を揃えて直す。"""
    # 改行をまたぐ呼び出しを 1 行に正規化してから照合する
    src = re.sub(r"\s+", " ", (ROOT / "app.py").read_text(encoding="utf-8"))
    all_kinds = list(UC.KIND_LABELS)

    def excluded(anchor: str) -> set[str]:
        m = re.search(anchor + r" \[k for k in KIND_LABELS if k not in \(([^)]*)\)\]", src)
        assert m, f"app.py: layers_ui の許可 kind の書き方が変わった ({anchor})"
        return {k for k in all_kinds if k not in _literal_list(m.group(1))}

    allowed = {pt: set(kinds) for pt, kinds in S.KINDS_BY_PLOT_TYPE.items()}
    assert excluded(r"layers_ui\(datasets, variables_by_ds, hdims,") == allowed["horizontal_map"]
    # section_2d は鉛直断面 (vsec) と時間断面 (tsec) で共有。Schema は和集合 (= vsec の許可リスト) で、
    # tsec の許可リスト (kinds_allowed、ベクトル・流線なし) はその部分集合
    assert excluded(r"layers_ui\(datasets, variables_by_ds, keep_dims,") == allowed["section_2d"]
    assert excluded(r"kinds_allowed =") < allowed["section_2d"]
    m = re.search(r"layers_ui\(datasets, variables_by_ds, \(x_dim,\), \[([^\]]*)\]", src)
    assert m and set(_literal_list(m.group(1))) == allowed["line_1d"]
    m = re.search(r'_dist_kinds = \(\[([^\]]*)\] if dist_family == "hist" else \[([^\]]*)\]\)', src)
    assert m and set(_literal_list(m.group(1)) + _literal_list(m.group(2))) == allowed["dist_1d"]
    m = re.search(r'layers_ui\(datasets, variables_by_ds, \(\), \["hist2d"([^\]]*)\]', src)
    assert m and {"hist2d", *_literal_list(m.group(1))} == allowed["agg_2d"]
    m = re.search(r'layers_ui\(datasets, variables_by_ds, \(\), \["scatter"([^\]]*)\]', src)
    assert m and {"scatter", *_literal_list(m.group(1))} == allowed["scatter_2d"]
    assert S.KINDS_BY_PLOT_TYPE["heatmap"] == []


def test_enums_match_sources():
    assert S.ENUMS["projection.name"] == list(mc_render.PROJECTIONS) == list(UC.PROJECTION_LABELS)
    assert S.ENUMS["hatch.pattern"] == list(UC.HATCH_PATTERNS)
    assert S.ENUMS["gridlines.linestyle"] == list(UC.GL_LINESTYLE_LABELS)
    assert set(UC.LINESTYLE_LABELS) <= set(S.ENUMS["linestyle"])
    assert set(S.ENUMS["plot_type"]) == set(S.PANEL_DEFAULTS)
    assert set(S.ENUMS["kind"]) == set(S.LAYER_DEFAULTS)
    lui = (ROOT / "climcanvas" / "ui" / "layer_ui.py").read_text(encoding="utf-8")
    m = re.search(r"_FILL_METHOD_LABELS = \{([^}]*)\}", lui)
    assert m and re.findall(r'"(\w+)":', m.group(1)) == S.ENUMS["fill.method"]
    extend_lists = re.findall(r'extend \(範囲外の扱い\)"\),\s*\[([^\]]*)\]', lui)
    assert extend_lists, "layer_ui.py: extend の selectbox の書き方が変わった"
    for text in extend_lists:
        assert set(_literal_list(text)) == set(S.ENUMS["extend"])
    m = re.search(r'cb\["location"\] = st\.selectbox\(t\("位置"\), \[([^\]]*)\]', lui)
    assert m and _literal_list(m.group(1)) == S.ENUMS["colorbar.location"]


# ---------- 合格すべきもの ----------

def test_default_config_and_every_plot_type_kind_validate():
    assert S.validate_config(C.default_figure_config()) == []
    for pt, build_panel in S.PANEL_DEFAULTS.items():
        cfg = C.default_figure_config()
        panel = build_panel()
        cfg["panels"] = [panel]
        assert S.validate_config(cfg) == [], pt
        for kind in S.KINDS_BY_PLOT_TYPE[pt]:
            panel["layers"] = [S.LAYER_DEFAULTS[kind]()]
            assert S.validate_config(cfg) == [], (pt, kind)


def test_random_configs_validate():
    import test_fuzz_configs as fuzz
    base = fuzz._seed_base()
    for seed in range(40):
        cfg = fuzz._random_config(base, seed)
        problems = S.validate_config(cfg)
        assert problems == [], f"seed={seed}: {problems[:5]}"


def test_legacy_fixtures_validate_without_errors():
    for path in sorted((ROOT / "tests" / "fixtures" / "legacy_configs").glob("*.json")):
        cfg = json.loads(path.read_text(encoding="utf-8"))
        errors = [p for p in S.validate_config(cfg) if p.severity == "error"]
        assert errors == [], (path.name, errors[:5])


@pytest.fixture(scope="module")
def ts_path(tmp_path_factory) -> str:
    path = tmp_path_factory.mktemp("schema_1d") / "sample_1d_time.nc"
    create_time_dataset(str(path))
    return str(path)


@pytest.fixture(scope="module")
def matrix_path(tmp_path_factory) -> str:
    path = tmp_path_factory.mktemp("schema_2d") / "sample_matrix.nc"
    create_matrix_dataset(str(path))
    return str(path)


_UI_MODES = {
    # mode: (使うデータ, plot_type, 追加操作)
    "map": ("atmos", "horizontal_map", None),
    "vsec": ("atmos", "section_2d", None),
    "tsec": ("atmos", "section_2d", None),
    "line": ("atmos", "line_1d", None),
    "scatter": ("ts", "scatter_2d", None),
    "heatmap": ("matrix", "heatmap", "draw2d"),
    "dist": ("ts", "dist_1d", None),
    "agg": ("ts", "agg_2d", None),
}


@pytest.mark.parametrize("mode", list(_UI_MODES))
def test_ui_panel_config_validates(mode, sample_path, ts_path, matrix_path):
    """UI が組み立てた panel 設定 (panel_cfg_0) が、どのモードでも Schema に合格する
    (UI が書くキー = Schema が知るキー。test_schema_consistency の AST 検査の実行版)。"""
    from streamlit.testing.v1 import AppTest
    data, plot_type, extra = _UI_MODES[mode]
    path = {"atmos": sample_path, "ts": ts_path, "matrix": matrix_path}[data]
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    at.run()
    at.text_input(key="_new_file_path").set_value(path)
    at.run()
    next(b for b in at.get("button") if b.key == "add_file").set_value(True)
    at.run()
    at.selectbox(key="plot_mode_0").set_value("scatter" if mode == "heatmap" else mode)
    at.run()
    if extra == "draw2d":
        at.radio(key="draw2d_scatter0").set_value("heatmap")    # 描画タイプ: 散布図 → heatmap
        at.run()
    assert not at.exception
    panel = copy.deepcopy(at.session_state["panel_cfg_0"])
    assert panel["plot_type"] == plot_type
    cfg = C.default_figure_config()
    cfg["panels"] = [panel]
    problems = S.validate_config(cfg)
    assert problems == [], f"{mode}: {problems}"


# ---------- 検出すべきもの ----------

def _broken_config() -> dict:
    cfg = C.default_figure_config()
    fill = C.default_fill_layer("ds0", "t")
    fill["style"]["cmpa"] = "viridis"                     # 綴り違い (warning)
    fill["style"]["vmin"] = "low"                         # 型違い
    cfg["panels"][0]["projection"]["name"] = "Mercator"   # 選択肢外
    cfg["panels"][0]["layers"] = [fill, C.default_line_layer("ds0", "t")]   # 地図に置けない kind
    return cfg


def test_detects_typo_type_choice_and_kind_mismatch():
    problems = S.validate_config(_broken_config())
    by_path = {p.path: p for p in problems}
    assert by_path["$.panels[0].layers[0].style"].severity == "warning"
    assert "cmpa" in by_path["$.panels[0].layers[0].style"].message
    assert by_path["$.panels[0].layers[0].style.vmin"].severity == "error"
    assert "Mercator" in by_path["$.panels[0].projection.name"].message
    assert "cannot be used in plot_type 'horizontal_map'" in by_path["$.panels[0].layers[1].kind"].message
    assert len(problems) == 4
    assert S.validate_config({"figure": {}})[0].message.startswith("'panels' is a required property")
    assert S.validate_config([])[0].message == "figure_config must be an object"
    assert "not one of" in S.validate_config({"panels": [{"plot_type": "pie"}]})[0].message


def test_mini_validator_agrees_with_jsonschema(monkeypatch):
    pytest.importorskip("jsonschema")
    with_lib = {(p.severity, p.path) for p in S.validate_config(_broken_config())}
    real_import = builtins.__import__

    def no_jsonschema(name, *args, **kwargs):
        if name.startswith("jsonschema"):
            raise ImportError(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_jsonschema)
    without_lib = {(p.severity, p.path) for p in S.validate_config(_broken_config())}
    assert with_lib == without_lib
    assert S.validate_config(C.default_figure_config()) == []


def test_handoff_envelope_validation():
    env = {"format": S.HANDOFF_FORMAT, "datasets": [{"id": "ds0", "path": "a.nc"}],
           "figure_config": C.default_figure_config()}
    assert S.validate_handoff(env) == []
    assert S.is_handoff(env) and not S.is_handoff(C.default_figure_config())
    bad = copy.deepcopy(env)
    bad["format"] = "climcanvas-session/1"
    bad["datasets"] = []
    bad["figure_config"]["panels"][0]["projection"]["name"] = "Mercator"
    paths = {p.path for p in S.validate_handoff(bad)}
    assert {"$.format", "$.datasets", "$.figure_config.panels[0].projection.name"} <= paths
