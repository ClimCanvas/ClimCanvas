# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""コマンドライン `python -m climcanvas` (climcanvas/cli.py) のテスト。

- examples/ の見本 (封筒) がすべて validate を通り、render の PNG と script が書いた
  再現スクリプトの PNG がピクセル一致すること (CLI の配線がアプリと同じ経路であることの確認)
- validate が Schema の誤り・データとの不一致を終了コード 1 で報告し、--strict で warning も落とすこと
- 封筒の相対パス・素の figure_config + --data・inspect --json・モジュールの入口
"""
from __future__ import annotations

import io
import json
import os
import pathlib
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout

import numpy as np
import pytest

from climcanvas import __version__, cli
from climcanvas.core import schema as S
from scripts import make_examples as ME
from scripts.make_sample_1d_data import create_time_dataset
from scripts.make_sample_2d_data import create_matrix_dataset

ROOT = pathlib.Path(__file__).resolve().parents[1]
PY = sys.executable


@pytest.fixture(scope="module")
def ts_path(tmp_path_factory) -> str:
    path = tmp_path_factory.mktemp("cli_1d") / "sample_1d_time.nc"
    create_time_dataset(str(path))
    return str(path)


@pytest.fixture(scope="module")
def matrix_path(tmp_path_factory) -> str:
    path = tmp_path_factory.mktemp("cli_2d") / "sample_matrix.nc"
    create_matrix_dataset(str(path))
    return str(path)


def _run(args: list[str]) -> tuple[int, str, str]:
    """cli.main をプロセス内で実行し (code, stdout, stderr) を返す。"""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(args)
    return code, out.getvalue(), err.getvalue()


def _write_example(name: str, dest: pathlib.Path, files: dict[str, str]) -> pathlib.Path:
    """scripts/make_examples.py の見本 name を dest に書く。データのパスはテスト用の
    サンプル (files: ファイル名 → 絶対パス) への **dest からの相対パス** に置き換える。"""
    env = ME.EXAMPLES[name]()
    for entry in env["datasets"]:
        base = os.path.basename(entry["path"])
        entry["path"] = os.path.relpath(files[base], dest)
    path = dest / f"{name}.json"
    path.write_text(json.dumps(env, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


@pytest.fixture
def files(sample_path, ts_path, matrix_path, track_sample_copy_path) -> dict[str, str]:
    return {"sample_atmos.nc": sample_path, "sample_1d_time.nc": ts_path,
            "sample_matrix.nc": matrix_path, "sample_besttrack.nc": track_sample_copy_path}


def _png(path) -> np.ndarray:
    from PIL import Image
    return np.asarray(Image.open(path).convert("RGB"))


# ---------- 見本 ----------

def test_examples_in_repo_match_generator():
    """examples/*.json はスクリプトの出力そのもの (created と version 以外)。ずれたら再生成する。"""
    for name, build in ME.EXAMPLES.items():
        path = ROOT / "examples" / f"{name}.json"
        assert path.exists(), f"examples/{name}.json is missing: run scripts/make_examples.py"
        stored = json.loads(path.read_text(encoding="utf-8"))
        fresh = build()
        for key in ("created", "climcanvas_version"):
            stored.pop(key, None)
            fresh.pop(key, None)
        assert stored == fresh, f"examples/{name}.json differs from scripts/make_examples.py: re-run the script"
        assert (ROOT / "examples" / f"{name}.png").exists()
    listed = {ln.split("`")[1].removesuffix(".json") for ln in
              (ROOT / "examples" / "README.md").read_text(encoding="utf-8").splitlines()
              if ln.startswith("| `")}
    assert listed == set(ME.EXAMPLES), "examples/README.md の表と見本の一覧がずれている"


@pytest.mark.parametrize("name", list(ME.EXAMPLES))
def test_example_validates_renders_and_script_matches(name, files, tmp_path):
    env_path = _write_example(name, tmp_path, files)
    code, out, err = _run(["validate", str(env_path)])
    assert code == 0, out + err
    assert "handoff envelope OK" in out

    # render は別プロセスで (再現スクリプトと同じ条件)。同じプロセスで先に別の地図
    # (map_fill_contour 等) を描いていると、cartopy の海岸線のラスタが 1 画素だけ変わり
    # (頂点・線幅・位置は完全に同じ、描画状態の持ち越し)、新規プロセスで動く再現
    # スクリプトの PNG と一致しなくなる (2026-12-08、docs/implementation_checklist.md E)
    png = tmp_path / "render.png"
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["MPLBACKEND"] = "Agg"
    run = subprocess.run([PY, "-m", "climcanvas", "render", str(env_path), "-o", str(png),
                          "--dpi", "72"], cwd=ROOT, env=env, capture_output=True, text=True,
                         timeout=300)
    assert run.returncode == 0, run.stderr[-2000:]
    assert png.exists()

    script = tmp_path / "repro.py"
    code, out, err = _run(["script", str(env_path), "-o", str(script),
                           "--figure-output", "script.png", "--dpi", "72"])
    assert code == 0, out + err
    text = script.read_text(encoding="utf-8")
    assert "climcanvas" not in text, "再現スクリプトがアプリに依存している"
    # 別ディレクトリ・PYTHONPATH なしで実行 (スタンドアロン)
    run = subprocess.run([PY, str(script)], cwd=tmp_path, env=env, capture_output=True, text=True,
                         timeout=300)
    assert run.returncode == 0, run.stderr[-2000:]
    a, b = _png(png), _png(tmp_path / "script.png")
    assert a.shape == b.shape and (a == b).all(), f"{name}: render と再現スクリプトの PNG が一致しない"


# ---------- validate ----------

def test_validate_reports_schema_and_data_problems(files, tmp_path):
    env_path = _write_example("map_fill_contour", tmp_path, files)
    env = json.loads(env_path.read_text(encoding="utf-8"))
    fc = env["figure_config"]
    fc["panels"][0]["layers"][0]["style"]["cmpa"] = "viridis"          # 綴り違い → warning
    bad = tmp_path / "bad_key.json"
    bad.write_text(json.dumps(env), encoding="utf-8")
    code, out, _ = _run(["validate", str(bad)])
    assert code == 0 and "warning:" in out and "cmpa" in out and "OK (1 warning(s))" in out
    code, out, _ = _run(["validate", str(bad), "--strict"])
    assert code == 1

    fc["panels"][0]["layers"][0]["style"].pop("cmpa")
    fc["panels"][0]["layers"][0]["variable"] = "temp"                    # 変数が無い
    fc["panels"][0]["selection"] = {"time": "2030-01-01T00:00:00"}        # 時刻が無い
    fc["panels"][0]["projection"]["name"] = "Mercator"                   # 選択肢に無い
    bad.write_text(json.dumps(env), encoding="utf-8")
    code, out, _ = _run(["validate", str(bad)])
    assert code == 1
    assert "Mercator" in out
    # Schema のエラーがあるときはデータの検査に進まない (位置の分かる報告を優先)
    assert "temp" not in out
    fc["panels"][0]["projection"]["name"] = "PlateCarree"
    bad.write_text(json.dumps(env), encoding="utf-8")
    code, out, _ = _run(["validate", str(bad)])
    assert code == 1 and "variable 'temp' is not in dataset" in out
    fc["panels"][0]["layers"][0]["variable"] = "t"
    bad.write_text(json.dumps(env), encoding="utf-8")
    code, out, _ = _run(["validate", str(bad)])
    assert code == 1 and "2030-01-01T00:00:00" in out and "is not in that dataset's 'time' coordinate" in out


def test_validate_plain_config_needs_data_and_accepts_data_option(files, tmp_path):
    env = ME.EXAMPLES["map_fill_contour"]()
    plain = tmp_path / "plain.json"
    plain.write_text(json.dumps(env["figure_config"]), encoding="utf-8")
    code, out, _ = _run(["validate", str(plain)])
    assert code == 1 and "no file is given" in out
    code, out, _ = _run(["validate", str(plain), "--data", f"ds0={files['sample_atmos.nc']}"])
    assert code == 0, out
    code, out, _ = _run(["validate", str(plain), "--data", files["sample_atmos.nc"]])   # ID 省略 = ds0
    assert code == 0, out
    code, out, _ = _run(["validate", str(plain), "--no-data"])
    assert code == 1 and "no file is given" in out                      # dataset_id の対応だけは見る
    code, out, _ = _run(["validate", str(plain), "--no-data", "--data", "ds0=/nonexistent/file.nc"])
    assert code == 0                                                     # ファイルは開かない


def test_validate_missing_file_and_track_requirements(files, tmp_path):
    env = ME.EXAMPLES["map_track"]()
    env["datasets"][0]["path"] = "/nonexistent/track.nc"
    p = tmp_path / "missing.json"
    p.write_text(json.dumps(env), encoding="utf-8")
    code, out, _ = _run(["validate", str(p)])
    assert code == 1 and "cannot open" in out
    env_path = _write_example("map_track", tmp_path, files)
    env = json.loads(env_path.read_text(encoding="utf-8"))
    env["figure_config"]["panels"][0]["layers"][0]["lon_var"] = None
    env_path.write_text(json.dumps(env), encoding="utf-8")
    code, out, _ = _run(["validate", str(env_path)])
    assert code == 1 and "lon_var" in out


def test_render_rejects_wrong_kind_for_plot_type(files, tmp_path):
    env_path = _write_example("line_timeseries", tmp_path, files)
    env = json.loads(env_path.read_text(encoding="utf-8"))
    env["figure_config"]["panels"][0]["layers"][0]["kind"] = "fill"
    env_path.write_text(json.dumps(env), encoding="utf-8")
    code, out, err = _run(["render", str(env_path), "-o", str(tmp_path / "x.png")])
    assert code == 1 and "cannot be used in plot_type 'line_1d'" in out


def test_render_track_overlay_on_grid_dataset(files, tmp_path):
    """格子データ (ds0) の地図にトラック専用データ (ds1) を重ねた封筒が validate と render を通る。

    回帰テスト (2026-12-07): アプリと同じ軸座標の整合性チェックが ds1 に lat / lon 役割を
    要求して `error: ds1 に lat 役割の座標がありません` で止まった。
    """
    env = ME.EXAMPLES["map_fill_contour"]()
    track_env = ME.EXAMPLES["map_track"]()
    env["datasets"].append({"id": "ds1", "path": "sample_besttrack.nc"})
    for entry in env["datasets"]:
        entry["path"] = os.path.relpath(files[os.path.basename(entry["path"])], tmp_path)
    track_layer = track_env["figure_config"]["panels"][0]["layers"][0]
    track_layer["dataset_id"] = "ds1"
    env["figure_config"]["panels"][0]["layers"].append(track_layer)
    env_path = tmp_path / "overlay.json"
    env_path.write_text(json.dumps(env, ensure_ascii=False), encoding="utf-8")
    code, out, _ = _run(["validate", str(env_path)])
    assert code == 0, out
    png = tmp_path / "overlay.png"
    code, out, _ = _run(["render", str(env_path), "-o", str(png)])
    assert code == 0, out
    assert png.exists()


# ---------- schema / inspect / 入口 ----------

def test_schema_command_matches_module(tmp_path):
    out_path = tmp_path / "fc.json"
    code, _, _ = _run(["schema", "-o", str(out_path)])
    assert code == 0
    assert json.loads(out_path.read_text(encoding="utf-8")) == S.build_schema()
    code, out, _ = _run(["schema", "--handoff"])
    assert code == 0 and json.loads(out) == S.build_handoff_schema()


def test_inspect_json_and_text(sample_path):
    code, out, _ = _run(["inspect", sample_path, "--json"])
    assert code == 0
    info = json.loads(out)
    assert info["roles"] == {"lat": "lat", "lon": "lon", "vertical": "level", "time": "time"}
    assert {v["name"] for v in info["variables"]} >= {"t", "z", "u", "v"}
    level = next(c for c in info["coords"] if c["name"] == "level")
    assert level["role"] == "vertical" and level["units"] == "hPa" and level["ascending"] is False
    code, out, _ = _run(["inspect", sample_path])
    assert code == 0 and "roles: lat=lat, lon=lon, vertical=level, time=time" in out
    code, _, err = _run(["inspect", "/nonexistent/file.nc"])
    assert code == 2 and "error:" in err


def test_script_relative_paths(files, tmp_path, monkeypatch):
    env_path = _write_example("line_timeseries", tmp_path, files)
    monkeypatch.chdir(tmp_path)
    code, out, _ = _run(["script", str(env_path), "-o", "-", "--paths", "relative"])
    assert code == 0
    line = next(ln for ln in out.splitlines() if "open_dataset(" in ln)
    assert os.path.relpath(files["sample_1d_time.nc"], tmp_path) in line
    assert tmp_path.as_posix() not in line


def test_module_entry_point():
    run = subprocess.run([PY, "-m", "climcanvas", "--version"], cwd=ROOT, capture_output=True,
                         text=True, timeout=120)
    assert run.returncode == 0 and run.stdout.strip() == f"ClimCanvas {__version__}"
    run = subprocess.run([PY, "-m", "climcanvas"], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert run.returncode == 2 and "usage:" in run.stderr
