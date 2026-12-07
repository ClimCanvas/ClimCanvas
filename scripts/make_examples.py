# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""examples/ の figure_config の見本 (受け渡し封筒 .json と描画結果 .png) を作る。

    $PY scripts/make_sample_data.py && $PY scripts/make_sample_1d_data.py && \
    $PY scripts/make_sample_2d_data.py && $PY scripts/make_sample_track_data.py
    $PY scripts/make_examples.py            # examples/*.json と examples/*.png を書く

見本は AI エージェントや外部ツールが figure_config を書くときの手本 (docs/agent_handoff_plan.md
Step 1、案 3)。各ファイルは封筒 (climcanvas-handoff/1) で、データは examples/ からの相対パスで
data/sample/ のサンプル netCDF を指す。tests/test_cli.py が全ての見本を検査・描画する。
plot_type を増やしたらここにも見本を 1 つ足す (docs/new_drawing_playbook.md)。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("MPLBACKEND", "Agg")

from climcanvas import __version__  # noqa: E402
from climcanvas.core import config as C  # noqa: E402
from climcanvas.core import schema as S  # noqa: E402

OUT = ROOT / "examples"
ATMOS = "../data/sample/sample_atmos.nc"
TS = "../data/sample/sample_1d_time.nc"
MATRIX = "../data/sample/sample_matrix.nc"
TRACK = "../data/sample/sample_besttrack.nc"
T0 = "2024-01-01T06:00:00"


def envelope(cfg: dict, datasets: list[tuple[str, str]], notes: list[str]) -> dict:
    return {
        "format": S.HANDOFF_FORMAT,
        "created": dt.date.today().isoformat(),
        "generator": {"name": "scripts/make_examples.py"},
        "climcanvas_version": __version__,
        "datasets": [{"id": i, "path": p} for i, p in datasets],
        "figure_config": cfg,
        "notes": notes,
    }


def map_fill_contour() -> dict:
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [8.0, 4.5]
    p = cfg["panels"][0]
    p["title"] = "500 hPa temperature and geopotential height"
    p["selection"] = {"time": T0}
    p["projection"] = {"name": "PlateCarree", "central_longitude": 180.0, "central_latitude": 0.0}
    p["region"] = {"lon_min": 60.0, "lon_max": 240.0, "lat_min": -20.0, "lat_max": 70.0}
    p["map"]["gridlines"]["labels"] = True
    fill = C.default_fill_layer("ds0", "t")
    fill["selection"] = {"level": 500.0}
    fill["style"].update({"cmap": "RdYlBu", "reverse_cmap": True, "vmin": 230.0, "vmax": 280.0,
                          "levels": 11, "extend": "both"})
    fill["style"]["colorbar"].update({"label": "Temperature [K]", "location": "bottom",
                                      "shrink": 0.8, "aspect": 40.0})
    cont = C.default_contour_layer("ds0", "z")
    cont["selection"] = {"level": 500.0}
    cont["style"].update({"vmin": 4200.0, "vmax": 5000.0, "levels": 9, "color": "#000000",
                          "linewidth": 0.8})
    cont["style"]["labels"].update({"show": True, "fontsize": 7})
    p["layers"] = [fill, cont]
    return envelope(cfg, [("ds0", ATMOS)],
                    ["Horizontal map: filled contours (fill) plus contour lines (contour) at 500 hPa.",
                     "Time is selected on the panel (panel.selection), the level on each layer."])


def map_vector() -> dict:
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [8.0, 4.5]
    p = cfg["panels"][0]
    p["title"] = "Precipitation and 850 hPa wind"
    p["selection"] = {"time": T0}
    p["projection"]["central_longitude"] = 120.0
    p["region"] = {"lon_min": 60.0, "lon_max": 180.0, "lat_min": -20.0, "lat_max": 50.0}
    fill = C.default_fill_layer("ds0", "precip")
    fill["style"].update({"cmap": "Blues", "vmin": 0.0, "vmax": 20.0, "levels": 11, "extend": "max"})
    fill["style"]["colorbar"]["label"] = "Precipitation [mm/day]"
    vec = C.default_vector_layer("ds0", "u", "v")
    vec["selection"] = {"level": 850.0}
    vec["style"].update({"stride_x": 4, "stride_y": 4, "color": "#333333"})
    vec["style"]["key"].update({"length": 10.0, "label": "10 m/s"})
    p["layers"] = [fill, vec]
    return envelope(cfg, [("ds0", ATMOS)],
                    ["Horizontal map: fill plus a vector (quiver) layer with a reference arrow (style.key)."])


def map_track() -> dict:
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [7.0, 5.0]
    p = cfg["panels"][0]
    p["title"] = "Best tracks coloured by maximum wind"
    p["projection"]["central_longitude"] = 140.0
    p["region"] = {"lon_min": 100.0, "lon_max": 180.0, "lat_min": 0.0, "lat_max": 50.0}
    p["map"]["land"]["show"] = True
    tr = C.default_track_layer("ds0")
    tr.update({"lon_var": "lon", "lat_var": "lat", "storm_dim": "storm", "time_var": "time"})
    tr["style"]["points"].update({"variable": "wind", "cmap": "plasma", "size": 10.0})
    tr["style"]["points"]["colorbar"]["label"] = "Max wind [kts]"
    tr["legend"].update({"show": True, "label_var": "name", "with_date": False})
    p["layers"] = [tr]
    return envelope(cfg, [("ds0", TRACK)],
                    ["Track layer (IBTrACS-like file: lat/lon(storm, date_time)). lon_var / lat_var name the "
                     "position variables, storm_dim the dimension that separates storms."])


def section_vertical() -> dict:
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [8.0, 4.5]
    p = C.default_section_panel()
    p["title"] = "Vertical section along 35N"
    p["x_dim"], p["y_dim"] = "lon", "level"
    p["selection"] = {"time": T0, "lat": 35.0}
    p["axis"].update({"invert_y": True, "log_y": True, "y_label": "Pressure [hPa]",
                      "x_lon_east_west": True})
    fill = C.default_fill_layer("ds0", "t")
    fill["style"].update({"cmap": "viridis", "levels": 15})
    fill["style"]["colorbar"]["label"] = "Temperature [K]"
    cont = C.default_contour_layer("ds0", "u")
    cont["style"].update({"levels": 9, "color": "#ffffff", "linewidth": 0.8})
    p["layers"] = [fill, cont]
    cfg["panels"] = [p]
    return envelope(cfg, [("ds0", ATMOS)],
                    ["Vertical section (section_2d): x_dim = lon, y_dim = level; the latitude and time are "
                     "fixed in panel.selection. The pressure axis is inverted and logarithmic."])


def line_timeseries() -> dict:
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [8.0, 3.5]
    p = C.default_line_panel()
    p["title"] = "Observed and modelled temperature"
    p["x_dim"] = "time"
    p["axis"].update({"y_label": "Temperature [K]", "time_axis_format": "%m-%d"})
    p["axis"]["grid"]["show_y"] = True
    obs = C.default_line_layer("ds0", "obs")
    obs["style"].update({"color": "#1f77b4", "linewidth": 1.5, "marker": "o", "marker_size": 3.0,
                         "label": "Observation"})
    model = C.default_line_layer("ds0", "model")
    model["style"].update({"color": "#d62728", "linewidth": 1.5, "linestyle": "dashed", "label": "Model"})
    p["layers"] = [obs, model]
    p["legend"].update({"show": True, "loc": "upper left"})
    cfg["panels"] = [p]
    return envelope(cfg, [("ds0", TS)],
                    ["1-D plot (line_1d): two line layers from one file, legend labels in style.label."])


def dist_histogram() -> dict:
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [6.0, 4.0]
    p = C.default_dist_panel()
    p["title"] = "Distribution of observed temperature"
    p["axis"].update({"x_label": "Temperature [K]", "y_label": "Count", "y2_label": "ECDF"})
    hist = C.default_hist_layer("ds0")
    hist["variable"], hist["agg_dim"] = "obs", "time"
    hist["style"].update({"bins": 10, "color": "#1f77b4", "label": "Histogram"})
    ecdf = C.default_ecdf_layer("ds0")
    ecdf["variable"], ecdf["agg_dim"] = "obs", "time"
    ecdf["style"].update({"color": "#d62728", "secondary_y": True, "label": "ECDF"})
    p["layers"] = [hist, ecdf]
    cfg["panels"] = [p]
    return envelope(cfg, [("ds0", TS)],
                    ["Aggregated 1-D plot (dist_1d): histogram plus an empirical CDF on the secondary y axis. "
                     "agg_dim is the dimension that is collapsed into the distribution."])


def scatter_points() -> dict:
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [5.0, 5.0]
    p = C.default_scatter_panel()
    p["title"] = "Model vs observation"
    p["x_variable"], p["y_variable"] = "obs", "model"
    p["axis"].update({"x_label": "Observation [K]", "y_label": "Model [K]"})
    sc = C.default_scatter_layer("ds0")
    sc["drawing_dim"] = "time"
    sc["style"].update({"color": "#2ca02c", "size": 30.0, "edge_linewidth": 0.5})
    p["layers"] = [sc]
    p["legend"]["show"] = False
    cfg["panels"] = [p]
    return envelope(cfg, [("ds0", TS)],
                    ["Scatter plot (scatter_2d): x_variable / y_variable on the panel, one point per element "
                     "of drawing_dim."])


def heatmap_matrix() -> dict:
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [6.0, 5.0]
    p = C.default_heatmap_panel()
    p["title"] = "Matrix A"
    p["dataset_id"], p["variable"] = "ds0", "A"
    p["x_dim"], p["y_dim"] = "x", "y"
    p["style"].update({"cmap": "coolwarm", "levels": 11})
    p["style"]["annotate"].update({"show": True, "fmt": "%.1f", "fontsize": 7})
    p["style"]["colorbar"]["label"] = "A"
    cfg["panels"] = [p]
    return envelope(cfg, [("ds0", MATRIX)],
                    ["Categorical heatmap: the panel itself names the dataset and variable (no layers)."])


def agg_hist2d() -> dict:
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [6.0, 5.0]
    p = C.default_agg_panel()
    p["title"] = "Joint distribution"
    p["x_variable"], p["y_variable"] = "obs", "model"
    p["axis"].update({"x_label": "Observation [K]", "y_label": "Model [K]"})
    h = C.default_hist2d_layer("ds0")
    h["style"].update({"bins_x": 8, "bins_y": 8, "cmap": "magma"})
    h["style"]["colorbar"]["label"] = "Count"
    p["layers"] = [h]
    cfg["panels"] = [p]
    return envelope(cfg, [("ds0", TS)],
                    ["Aggregated 2-D plot (agg_2d): 2-D histogram of two variables."])


def multi_panel() -> dict:
    cfg = C.default_figure_config()
    cfg["figure"]["figsize"] = [11.0, 4.0]
    cfg["figure"]["layout"].update({"nrows": 1, "ncols": 2, "wspace": 0.25})
    a = C.default_panel()
    a["panel_id"] = "a"
    a["title"] = "T at 500 hPa"
    a["selection"] = {"time": T0}
    a["label"].update({"show": True, "text": "(a)"})
    fa = C.default_fill_layer("ds0", "t")
    fa["selection"] = {"level": 500.0}
    fa["style"].update({"cmap": "RdYlBu", "reverse_cmap": True, "vmin": 230.0, "vmax": 280.0, "levels": 11})
    a["layers"] = [fa]
    b = C.default_section_panel()
    b["panel_id"] = "b"
    b["title"] = "Zonal mean T"
    b["x_dim"], b["y_dim"] = "lat", "level"
    b["selection"] = {"time": T0}
    b["axis"].update({"invert_y": True, "log_y": True})
    b["label"].update({"show": True, "text": "(b)"})
    fb = C.default_fill_layer("ds0", "t")
    fb["averages"] = {"lon": {"op": "mean", "range": [0.0, 357.5]}}
    fb["style"].update({"cmap": "RdYlBu", "reverse_cmap": True, "vmin": 200.0, "vmax": 300.0, "levels": 11})
    b["layers"] = [fb]
    cfg["panels"] = [a, b]
    return envelope(cfg, [("ds0", ATMOS)],
                    ["Two panels of different plot_type in one figure (figure.layout: 1 row x 2 columns), "
                     "with panel labels (a) and (b). Panel (b) averages over lon (layer.averages)."])


EXAMPLES = {
    "map_fill_contour": map_fill_contour,
    "map_vector": map_vector,
    "map_track": map_track,
    "section_vertical": section_vertical,
    "line_timeseries": line_timeseries,
    "dist_histogram": dist_histogram,
    "scatter_points": scatter_points,
    "heatmap_matrix": heatmap_matrix,
    "agg_hist2d": agg_hist2d,
    "multi_panel": multi_panel,
}


def main() -> int:
    from climcanvas import cli
    from climcanvas.core import render as mc_render
    import matplotlib.pyplot as plt

    OUT.mkdir(exist_ok=True)
    failed = 0
    for name, build in EXAMPLES.items():
        env = build()
        path = OUT / f"{name}.json"
        path.write_text(json.dumps(env, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        problems = S.validate_handoff(env)
        if problems:
            print(f"{name}: schema problems: {problems}")
            failed += 1
            continue
        cfg, entries, _ = cli.load_input(str(path), None)
        try:
            datasets, _, _, _ = cli.open_datasets(entries, cfg)
            fig = mc_render.render_figure(cfg, datasets)
        except Exception as exc:  # noqa: BLE001
            print(f"{name}: render failed: {exc}")
            failed += 1
            continue
        fig.savefig(OUT / f"{name}.png", dpi=72, bbox_inches="tight")
        plt.close(fig)
        print(f"wrote {path.name} and {name}.png")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
