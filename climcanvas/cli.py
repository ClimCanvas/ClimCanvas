# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""ClimCanvas のコマンドライン (`python -m climcanvas ...`)。Streamlit なしでコア層だけを使う。

目的 (docs/agent_handoff_plan.md、案 3): AI エージェントや外部ツールが、アプリの画面を開かずに
figure_config を検査し、アプリと同じ描画エンジンで図を描き、再現スクリプトを出し、netCDF の
座標の役割を調べられるようにする。出力メッセージは英語 (利用者とエージェントの共通語。
CHANGELOG と同じ方針)、コメントと docstring は日本語。

サブコマンド:
  schema    figure_config (または --handoff で封筒) の JSON Schema を出す
  validate  figure_config / 封筒を Schema と実データで検査する
  render    figure_config / 封筒を PNG 等に描く (アプリの表示と同じ render_figure)
  script    再現スクリプト (.py) を出す (アプリのダウンロードと同じ generate_script)
  inspect   netCDF の次元・座標の役割・変数・時刻範囲を表示する

入力ファイルは「封筒」(climcanvas-handoff/1: datasets のパスと figure_config を一緒に持つ) か、
素の figure_config (datasets は --data ID=PATH で与える)。封筒の中の相対パスは封筒のある
ディレクトリ基準で解決する。
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
from typing import Any

from climcanvas import __version__
from climcanvas.core import dataset as mc_dataset
from climcanvas.core import schema as mc_schema

_EXIT_OK, _EXIT_PROBLEMS, _EXIT_ERROR = 0, 1, 2


def _err(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)


# ---------- 入力ファイルと datasets ----------

def _parse_data_args(items: list[str] | None) -> list[dict]:
    """--data ID=PATH (ID= を省けば ds0) を封筒の datasets と同じ形にする。"""
    out = []
    for i, item in enumerate(items or []):
        if "=" in item:
            dsid, path = item.split("=", 1)
        else:
            dsid, path = (f"ds{i}", item)
        out.append({"id": dsid.strip(), "path": os.path.abspath(os.path.expanduser(path.strip()))})
    return out


def load_input(path: str, data_args: list[str] | None) -> tuple[dict, list[dict], dict]:
    """入力 JSON を読み、(figure_config, datasets の一覧, 封筒のメタ) を返す。"""
    p = pathlib.Path(path)
    try:
        obj = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"error: cannot read {path}: {exc}")
    if mc_schema.is_handoff(obj):
        base = str(p.resolve().parent)
        entries = []
        for e in obj.get("datasets") or []:
            e = dict(e)
            def _abs(spec: str) -> str:
                spec = os.path.expanduser(str(spec))
                if not os.path.isabs(spec):
                    spec = os.path.join(base, spec)           # 封筒のディレクトリからの相対パス
                return os.path.normpath(spec)
            e["path"] = _abs(e.get("path", ""))
            e["coord_files"] = [_abs(c) for c in (e.get("coord_files") or [])]
            entries.append(e)
        if data_args:
            entries = _parse_data_args(data_args) + [e for e in entries
                                                     if e["id"] not in {d["id"] for d in _parse_data_args(data_args)}]
        meta = {k: v for k, v in obj.items() if k not in ("figure_config", "datasets")}
        return obj.get("figure_config") or {}, entries, meta
    return obj, _parse_data_args(data_args), {}


def referenced_dataset_ids(cfg: dict) -> list[str]:
    """figure_config が参照する dataset_id (出現順)。"""
    from climcanvas.core import render as mc_render
    ids: list[str] = []
    for panel in cfg.get("panels") or []:
        if not isinstance(panel, dict):
            continue
        if panel.get("dataset_id"):                       # heatmap はパネルがデータを持つ
            ids.append(panel["dataset_id"])
        for layer in panel.get("layers") or []:
            if isinstance(layer, dict):
                try:
                    ids.extend(mc_render.layer_dataset_ids(layer))
                except Exception:  # noqa: BLE001 - 壊れたレイヤーは validate 側で報告する
                    if layer.get("dataset_id"):
                        ids.append(layer["dataset_id"])
    return list(dict.fromkeys(i for i in ids if i))


def open_datasets(entries: list[dict], cfg: dict | None = None
                  ) -> tuple[dict, dict[str, str], dict, list[str]]:
    """封筒の datasets を開く。アプリと同じ手順 (単一 / ワイルドカード / 一覧テキスト → 座標ファイル →
    複数ファイルの dim 名整列)。(datasets, スクリプト用パス, rename 辞書, 注記) を返す。"""
    datasets: dict = {}
    paths: dict[str, str] = {}
    for e in entries:
        spec = e["path"]
        files = mc_dataset.resolve_path_spec(spec)         # 失敗は ValueError (英語)
        ds = (mc_dataset.open_dataset(files[0]) if len(files) == 1 and not any(ch in spec for ch in "*?[")
              and not spec.endswith(".lst")
              else mc_dataset.open_dataset_multi(files, spec=spec))
        coords = e.get("coord_files") or []
        if coords:
            ds = mc_dataset.attach_coord_files(ds, [(c, mc_dataset.open_coord_file(c)) for c in coords])
        datasets[e["id"]] = ds
        paths[e["id"]] = spec
    renames: dict = {}
    notes: list[str] = []
    ids = list(datasets)
    if len(ids) > 1:
        datasets, renames, notes, errors = mc_dataset.align_dim_names(datasets, ids, axis_roles=[])
        if errors:
            raise SystemExit("error: " + "; ".join(errors))
    if cfg is not None and len(ids) > 1:
        # パネルごとの軸座標の値チェック (アプリの描画直前と同じ)
        from climcanvas.core import render as mc_render
        for panel in cfg.get("panels") or []:
            # トラック専用 dataset (座標役割なし) は検査の対象外 (アプリと同じ)
            used = mc_render.axis_check_dataset_ids(panel.get("layers") or [])
            if len(used) < 2:
                continue
            if panel.get("plot_type") == "horizontal_map":
                axis_roles = ["lat", "lon"]
            else:
                roles = mc_dataset.detect_coord_roles(datasets[used[0]])
                dim_to_role = {v: k for k, v in roles.items() if v}
                axis_roles = [r for r in (dim_to_role.get(panel.get("x_dim")),
                                          dim_to_role.get(panel.get("y_dim"))) if r]
            _, _, more, errors = mc_dataset.align_dim_names(datasets, used, axis_roles=axis_roles)
            notes.extend(more)
            if errors:
                raise SystemExit("error: " + "; ".join(errors))
    return datasets, paths, renames, list(dict.fromkeys(notes))


def _prepare_cmaps() -> None:
    """外部 cmap パッケージ (cmocean 等) とカスタム cmap (~/.climcanvas/cmaps) をアプリと同じく登録する。"""
    from climcanvas.core import external_cmaps, render as mc_render
    external_cmaps.discover()
    mc_render.load_custom_cmaps()


# ---------- サブコマンド ----------

def cmd_schema(a: argparse.Namespace) -> int:
    text = mc_schema.schema_json(handoff=a.handoff)
    if a.output:
        pathlib.Path(a.output).write_text(text, encoding="utf-8")
        print(f"wrote {a.output}")
    else:
        sys.stdout.write(text)
    return _EXIT_OK


def _semantic_problems(cfg: dict, entries: list[dict], check_data: bool) -> list[mc_schema.Problem]:
    """Schema では見えない検査: dataset_id の対応、ファイルの実在、変数名、選択した次元、cmap 名。"""
    P = mc_schema.Problem
    problems: list[P] = []
    known = {e["id"]: e for e in entries}
    for dsid in referenced_dataset_ids(cfg):
        if dsid not in known:
            problems.append(P("$.datasets", f"dataset_id {dsid!r} is used by the figure but no file is given for it "
                                            f"(add it to 'datasets' or pass --data {dsid}=PATH)"))
    if not check_data or any(p.severity == "error" for p in problems):
        return problems
    datasets: dict = {}
    for e in entries:
        try:
            files = mc_dataset.resolve_path_spec(e["path"])
            datasets[e["id"]] = (mc_dataset.open_dataset(files[0]) if len(files) == 1
                                 else mc_dataset.open_dataset_multi(files, spec=e["path"]))
        except Exception as exc:  # noqa: BLE001
            problems.append(P(f"$.datasets[{e['id']}]", f"cannot open {e['path']}: {exc}"))
    if any(p.severity == "error" for p in problems):
        return problems
    # 固定値 (selection) が座標にあるか: 描画前の照合と同じ関数 (時刻の ISO 文字列・float の完全一致)
    from climcanvas.core import render as mc_render
    try:
        mc_render.check_selections_in_index(cfg, datasets)
    except mc_render.RenderError as exc:
        problems.append(P("$.panels", str(exc)))
    try:
        _prepare_cmaps()
        import matplotlib
        cmaps = set(matplotlib.colormaps)
    except Exception:  # noqa: BLE001
        cmaps = set()
    for i, panel in enumerate(cfg.get("panels") or []):
        if panel.get("dataset_id") and panel["dataset_id"] in datasets:
            ds = datasets[panel["dataset_id"]]
            for key in ("variable", "x_variable", "y_variable"):
                v = panel.get(key)
                if isinstance(v, str) and v not in ds.variables:
                    problems.append(P(f"$.panels[{i}].{key}", f"variable {v!r} is not in the dataset "
                                                             f"(available: {sorted(ds.data_vars)!r})"))
        for j, layer in enumerate(panel.get("layers") or []):
            ds = datasets.get(layer.get("dataset_id"))
            if ds is None:
                continue
            for key, val in layer.items():
                if key.endswith("variable") and isinstance(val, str) and val not in ds.variables:
                    problems.append(P(f"$.panels[{i}].layers[{j}].{key}",
                                      f"variable {val!r} is not in dataset {layer['dataset_id']!r} "
                                      f"(available: {sorted(ds.data_vars)!r})"))
                if key.endswith("variables") and isinstance(val, list):
                    for v in val:
                        if isinstance(v, str) and v not in ds.variables:
                            problems.append(P(f"$.panels[{i}].layers[{j}].{key}",
                                              f"variable {v!r} is not in dataset {layer['dataset_id']!r}"))
            for dim in (layer.get("selection") or {}):
                if dim not in ds.dims and dim not in ds.coords:
                    problems.append(P(f"$.panels[{i}].layers[{j}].selection", f"dimension {dim!r} is not in the dataset "
                                                                             f"(dims: {list(ds.dims)!r})"))
            if layer.get("kind") == "track":
                # UI は経度・緯度の変数を必ず選ぶ。render は None のままだと分かりにくい KeyError になる
                for key in ("lon_var", "lat_var"):
                    if not layer.get(key):
                        problems.append(P(f"$.panels[{i}].layers[{j}].{key}",
                                          f"a track layer needs {key} (name of the longitude/latitude variable, "
                                          f"e.g. one of {sorted(ds.variables)!r})"))
            cmap = (layer.get("style") or {}).get("cmap")
            if cmaps and isinstance(cmap, str) and cmap not in cmaps and cmap.removesuffix("_r") not in cmaps:
                problems.append(P(f"$.panels[{i}].layers[{j}].style.cmap",
                                  f"colormap {cmap!r} is not registered (matplotlib, cmocean/cmcrameri/cmaps if "
                                  f"installed, or ~/.climcanvas/cmaps)", "warning"))
        for dim in (panel.get("selection") or {}):
            for layer in panel.get("layers") or []:
                if layer.get("kind") == "track":
                    continue  # トラックはパネルの selection を使わない (render._layer_selection_refs と同じ)
                ds = datasets.get(layer.get("dataset_id"))
                if ds is not None and dim not in ds.dims and dim not in ds.coords:
                    problems.append(P(f"$.panels[{i}].selection", f"dimension {dim!r} is not in dataset "
                                                                 f"{layer['dataset_id']!r} (dims: {list(ds.dims)!r})"))
                    break
    return problems


def _print_problems(problems: list[mc_schema.Problem]) -> tuple[int, int]:
    n_err = n_warn = 0
    for p in problems:
        if p.severity == "error":
            n_err += 1
        else:
            n_warn += 1
        print(f"{p.severity}: {p.path}: {p.message}")
    return n_err, n_warn


def cmd_validate(a: argparse.Namespace) -> int:
    raw = json.loads(pathlib.Path(a.file).read_text(encoding="utf-8"))
    if mc_schema.is_handoff(raw):
        problems = mc_schema.validate_handoff(raw)
    else:
        problems = mc_schema.validate_config(raw)
    cfg, entries, _meta = load_input(a.file, a.data)
    if isinstance(cfg, dict) and not any(p.severity == "error" for p in problems):
        problems += _semantic_problems(cfg, entries, check_data=not a.no_data)
    n_err, n_warn = _print_problems(problems)
    kind = "handoff envelope" if mc_schema.is_handoff(raw) else "figure_config"
    if n_err or (a.strict and n_warn):
        print(f"{a.file}: {kind} has {n_err} error(s) and {n_warn} warning(s)")
        return _EXIT_PROBLEMS
    print(f"{a.file}: {kind} OK" + (f" ({n_warn} warning(s))" if n_warn else ""))
    return _EXIT_OK


def _load_for_drawing(a: argparse.Namespace) -> tuple[dict, dict, dict[str, str], dict]:
    cfg, entries, _meta = load_input(a.file, a.data)
    problems = [p for p in mc_schema.validate_config(cfg) if p.severity == "error"]
    if problems:
        _print_problems(problems)
        raise SystemExit(_EXIT_PROBLEMS)
    missing = [d for d in referenced_dataset_ids(cfg) if d not in {e["id"] for e in entries}]
    if missing:
        raise SystemExit(f"error: no file given for dataset_id {missing!r} (use a handoff envelope or --data ID=PATH)")
    try:
        datasets, paths, renames, notes = open_datasets(entries, cfg)
    except ValueError as exc:
        raise SystemExit(f"error: {exc}")
    for n in notes:
        print(f"note: {n}", file=sys.stderr)
    return cfg, datasets, paths, renames


def cmd_render(a: argparse.Namespace) -> int:
    os.environ.setdefault("MPLBACKEND", "Agg")
    cfg, datasets, _paths, _renames = _load_for_drawing(a)
    _prepare_cmaps()
    from climcanvas.core import render as mc_render
    import matplotlib.pyplot as plt
    try:
        fig = mc_render.render_figure(cfg, datasets)
    except mc_render.RenderError as exc:
        raise SystemExit(f"error: {exc}")
    kwargs: dict[str, Any] = {"dpi": a.dpi}
    if not a.no_tight:
        kwargs["bbox_inches"] = "tight"
    if a.transparent:
        kwargs["transparent"] = True
    elif a.facecolor:
        kwargs["facecolor"] = a.facecolor
    fig.savefig(a.output, **kwargs)
    plt.close(fig)
    print(f"wrote {a.output}")
    return _EXIT_OK


def cmd_script(a: argparse.Namespace) -> int:
    cfg, datasets, paths, renames = _load_for_drawing(a)
    _prepare_cmaps()
    from climcanvas.core import render as mc_render
    from climcanvas.core import scriptgen as mc_scriptgen
    if a.paths == "relative":
        paths = {k: os.path.relpath(v) for k, v in paths.items()}
    try:
        text = mc_scriptgen.generate_script(
            cfg, datasets, paths, figure_output=a.figure_output, figure_dpi=a.dpi,
            include_save=not a.no_save, include_show=a.show, figure_tight=not a.no_tight,
            dataset_renames=renames or None)
    except mc_render.RenderError as exc:
        raise SystemExit(f"error: {exc}")
    if a.output == "-":
        sys.stdout.write(text)
    else:
        pathlib.Path(a.output).write_text(text, encoding="utf-8")
        print(f"wrote {a.output}")
    return _EXIT_OK


def inspect_dataset(spec: str) -> dict:
    """netCDF (1 ファイル / ワイルドカード / 一覧テキスト) の要約を dict で返す。"""
    import numpy as np
    files = mc_dataset.resolve_path_spec(spec)
    ds = mc_dataset.open_dataset(files[0]) if len(files) == 1 else mc_dataset.open_dataset_multi(files, spec=spec)
    roles = mc_dataset.detect_coord_roles(ds)
    role_of = {v: k for k, v in roles.items() if v}
    coords = []
    for name in list(ds.dims) + [c for c in ds.coords if c not in ds.dims]:
        da = ds[name] if name in ds.variables else None
        item: dict[str, Any] = {"name": str(name), "size": int(ds.sizes.get(name, da.size if da is not None else 0)),
                                "role": role_of.get(str(name)), "dims": list(map(str, da.dims)) if da is not None else []}
        if da is not None and da.ndim == 1 and da.size:
            vals = da.values
            item["first"], item["last"] = str(vals[0]), str(vals[-1])
            if np.issubdtype(vals.dtype, np.number) and vals.size > 1:
                item["ascending"] = bool(vals[1] > vals[0])
            if da.size <= 12 and not np.issubdtype(vals.dtype, np.datetime64):
                item["values"] = [v.item() if hasattr(v, "item") else str(v) for v in vals]
        if da is not None:
            for attr in ("units", "standard_name", "long_name", "calendar"):
                if attr in da.attrs:
                    item[attr] = str(da.attrs[attr])
        coords.append(item)
    variables = [{"name": str(v), "dims": list(map(str, ds[v].dims)),
                  **{k: str(ds[v].attrs[k]) for k in ("units", "long_name", "standard_name") if k in ds[v].attrs}}
                 for v in ds.data_vars]
    out = {"files": files, "roles": roles, "curvilinear": bool(mc_dataset.is_curvilinear(ds, roles)),
           "coords": coords, "variables": variables}
    try:
        proj = mc_dataset.detect_grid_projection(ds)
        if proj:
            out["grid_projection"] = proj
    except Exception:  # noqa: BLE001 - 推定できないデータは黙って省く
        pass
    return out


def cmd_inspect(a: argparse.Namespace) -> int:
    try:
        info = inspect_dataset(os.path.abspath(os.path.expanduser(a.file)))
    except ValueError as exc:
        raise SystemExit(f"error: {exc}")
    if a.json:
        print(json.dumps(info, ensure_ascii=False, indent=2, default=str))
        return _EXIT_OK
    files = info["files"]
    print(f"files: {files[0]}" + (f" (+{len(files) - 1} more)" if len(files) > 1 else ""))
    print("roles: " + ", ".join(f"{k}={v}" for k, v in info["roles"].items()))
    if info["curvilinear"]:
        print("grid: curvilinear (2-D lat/lon)")
    if info.get("grid_projection"):
        print(f"grid projection: {info['grid_projection']}")
    print("coordinates:")
    for c in info["coords"]:
        extra = []
        if c.get("role"):
            extra.append(f"role={c['role']}")
        if c.get("units"):
            extra.append(f"units={c['units']}")
        if "first" in c:
            extra.append(f"{c['first']} .. {c['last']}")
        if "values" in c:
            extra.append(f"values={c['values']}")
        print(f"  {c['name']} [{c['size']}] " + ", ".join(extra))
    print("variables:")
    for v in info["variables"]:
        extra = [f"units={v['units']}"] if v.get("units") else []
        if v.get("long_name"):
            extra.append(v["long_name"])
        print(f"  {v['name']} ({', '.join(v['dims'])}) " + ", ".join(extra))
    return _EXIT_OK


# ---------- 引数 ----------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m climcanvas",
        description="ClimCanvas command line: inspect netCDF files, validate and render figure_config files "
                    "and generate standalone reproduction scripts, without the Streamlit app.")
    p.add_argument("--version", action="version", version=f"ClimCanvas {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("schema", help="print the JSON Schema of figure_config (or of the handoff envelope)")
    s.add_argument("--handoff", action="store_true", help="schema of the handoff envelope instead of figure_config")
    s.add_argument("-o", "--output", help="write to this file instead of stdout")
    s.set_defaults(func=cmd_schema)

    data_help = "netCDF file for a dataset_id, as ID=PATH (PATH alone means ds0); repeatable. Not needed with a handoff envelope"
    v = sub.add_parser("validate", help="check a figure_config or handoff file against the schema and the data")
    v.add_argument("file")
    v.add_argument("--data", action="append", metavar="ID=PATH", help=data_help)
    v.add_argument("--no-data", action="store_true", help="skip the checks that open the netCDF files")
    v.add_argument("--strict", action="store_true", help="treat warnings (unknown keys, unknown colormaps) as errors")
    v.set_defaults(func=cmd_validate)

    r = sub.add_parser("render", help="draw the figure with the app's renderer (PNG/PDF/SVG/EPS by extension)")
    r.add_argument("file")
    r.add_argument("-o", "--output", required=True)
    r.add_argument("--data", action="append", metavar="ID=PATH", help=data_help)
    r.add_argument("--dpi", type=int, default=150)
    r.add_argument("--no-tight", action="store_true", help='do not pass bbox_inches="tight" (the app\'s download does)')
    r.add_argument("--transparent", action="store_true")
    r.add_argument("--facecolor", help="background colour of the whole image")
    r.set_defaults(func=cmd_render)

    c = sub.add_parser("script", help="write the standalone reproduction script (xarray + matplotlib + cartopy)")
    c.add_argument("file")
    c.add_argument("-o", "--output", required=True, help="output .py ('-' for stdout)")
    c.add_argument("--data", action="append", metavar="ID=PATH", help=data_help)
    c.add_argument("--figure-output", default="figure.png", help="file name the script saves (default figure.png)")
    c.add_argument("--dpi", type=int, default=300)
    c.add_argument("--paths", choices=("absolute", "relative"), default="absolute",
                   help="how the script refers to the netCDF files (relative = from the current directory)")
    c.add_argument("--no-save", action="store_true", help="omit fig.savefig(...)")
    c.add_argument("--show", action="store_true", help="append plt.show()")
    c.add_argument("--no-tight", action="store_true")
    c.set_defaults(func=cmd_script)

    i = sub.add_parser("inspect", help="show dimensions, coordinate roles, variables and ranges of a netCDF file")
    i.add_argument("file", help="a file, a glob pattern or a .lst list file")
    i.add_argument("--json", action="store_true")
    i.set_defaults(func=cmd_inspect)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except SystemExit as exc:
        # SystemExit("error: ...") は文字列のまま stderr へ出して 2。整数 (検査で止めた 1、argparse の
        # --version = 0 / 用法エラー = 2) はそのまま戻り値に (プロセス内から呼んでも例外にしない)
        if isinstance(exc.code, str):
            print(exc.code, file=sys.stderr)
            return _EXIT_ERROR
        return int(exc.code or 0)
    except BrokenPipeError:
        return _EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
