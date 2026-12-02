# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""トラックレイヤーのストーム選択 (発生年・月 / index 範囲) のユニットテスト。

render.track_storm_indices / track_genesis_year_month を in-memory データで検証。
render↔scriptgen の画像一致は tests/test_consistency.py の track テストが担当。
"""

import numpy as np
import xarray as xr

import pytest

from climcanvas.core.config import default_track_layer
from climcanvas.core.dataset import track_label_candidates
from climcanvas.core.render import (RenderError, track_arrays,
                                    track_arrow_on, track_arrow_props,
                                    track_color_cycle,
                                    track_genesis_year_month,
                                    track_storm_indices, track_storm_label,
                                    track_storm_pick,
                                    track_threshold_config,
                                    track_threshold_window, track_time_var,
                                    track_tip_points)


def _make_ds():
    """5ストーム: 発生 2023-06 / 2023-12 / 2024-02 / 2024-08 / 全NaT。"""
    n_t = 4
    genesis = ["2023-06-01", "2023-12-30", "2024-02-05", "2024-08-10", None]
    time = np.full((5, n_t), np.datetime64("NaT", "ns"), dtype="datetime64[ns]")
    for s, g in enumerate(genesis):
        if g is None:
            continue
        t0 = np.datetime64(g + "T00", "ns")
        time[s, :] = t0 + np.arange(n_t) * np.timedelta64(6, "h")
    lat = np.ones((5, n_t), np.float32) * 20.0
    lon = np.ones((5, n_t), np.float32) * 140.0
    # 各ストームとも風速 [10, 20, 30, NaN] (maskout テスト用)
    wind = np.tile(np.array([10.0, 20.0, 30.0, np.nan], np.float32), (5, 1))
    return xr.Dataset({
        "lat": (("storm", "date_time"), lat, {"units": "degrees_north"}),
        "lon": (("storm", "date_time"), lon, {"units": "degrees_east"}),
        "wind": (("storm", "date_time"), wind, {"units": "kts"}),
        "time": (("storm", "date_time"), time),
    })


def _layer(**over):
    layer = default_track_layer("ds0")
    layer.update({"lon_var": "lon", "lat_var": "lat", "storm_dim": "storm"})
    layer.update(over)
    return layer


def test_genesis_year_month():
    ds = _make_ds()
    ok, yr, mo = track_genesis_year_month(ds, _layer(time_var="time"))
    assert list(ok) == [True, True, True, True, False]  # 全NaT は無効
    assert list(yr[:4]) == [2023, 2023, 2024, 2024]
    assert list(mo[:4]) == [6, 12, 2, 8]


def test_year_filter():
    ds = _make_ds()
    layer = _layer(time_var="time", year_range=[2024, 2024])
    assert track_storm_indices(layer, {"ds0": ds}) == [2, 3]


def test_year_and_month_filter():
    ds = _make_ds()
    layer = _layer(time_var="time", year_range=[2023, 2024],
                   month_range=[6, 8])
    assert track_storm_indices(layer, {"ds0": ds}) == [0, 3]


def test_month_wraparound():
    """開始月 > 終了月 は年またぎ (11→3 = 11,12,1,2,3月)。"""
    ds = _make_ds()
    layer = _layer(time_var="time", month_range=[11, 3])
    assert track_storm_indices(layer, {"ds0": ds}) == [1, 2]


def test_time_filter_overrides_storm_range():
    """年・月フィルタは storm_range より優先される。"""
    ds = _make_ds()
    layer = _layer(time_var="time", year_range=[2024, 2024],
                   storm_range=[0, 0])
    assert track_storm_indices(layer, {"ds0": ds}) == [2, 3]


def test_index_range_fallback():
    """time_var 未指定なら従来どおり index 範囲 (クリップ付き)。"""
    ds = _make_ds()
    assert track_storm_indices(_layer(storm_range=[1, 3]),
                               {"ds0": ds}) == [1, 2, 3]
    assert track_storm_indices(_layer(storm_range=[3, 99]),
                               {"ds0": ds}) == [3, 4]
    assert track_storm_indices(_layer(), {"ds0": ds}) == [0, 1, 2, 3, 4]


def test_empty_selection():
    ds = _make_ds()
    layer = _layer(time_var="time", year_range=[1990, 1991])
    assert track_storm_indices(layer, {"ds0": ds}) == []


def test_maskout_below_masks_positions():
    """maskout below: 変数値がしきい値以下 (と欠損) の位置の lon/lat が NaN になる。"""
    ds = _make_ds()
    layer = _layer()
    layer["style"]["maskout"] = {"variable": "wind", "below": 15.0,
                                 "above": None}
    lon, lat, _ = track_arrays(layer, {"ds0": ds}, 0)
    # wind = [10, 20, 30, NaN] → 10 (以下) と NaN (欠損) がマスクされる
    assert list(np.isnan(lon)) == [True, False, False, True]
    assert list(np.isnan(lat)) == [True, False, False, True]


def test_maskout_band_and_no_mutation():
    """below + above の帯 maskout。元の dataset の値は書き換えない。"""
    ds = _make_ds()
    layer = _layer()
    layer["style"]["maskout"] = {"variable": "wind", "below": 15.0,
                                 "above": 25.0}
    lon, _, _ = track_arrays(layer, {"ds0": ds}, 1)
    # 残るのは 15 < wind < 25 の位置 (= 20) だけ
    assert list(np.isnan(lon)) == [True, False, True, True]
    # キャッシュ済み dataset を汚していない (np.where で新配列を作っている)
    assert np.isfinite(ds["lon"].values).all()


# ------------------------------------------------ 閾値による選択と切り出し
# (docs/track_threshold_plan.md)。render.track_threshold_window は純関数、
# track_storm_indices の AND と track_arrays の切り出しを in-memory データで検証。

def test_threshold_window_ge_track_end_and_until_fail():
    """開始 = 条件を初めて満たす有限値、終了 = 満たさなくなった最初の有限値の手前。欠損は無視。"""
    v = [10.0, 40.0, 50.0, np.nan, 30.0, 20.0, 60.0]
    assert track_threshold_window(v, "ge", 40.0) == (1, 7)                  # 最後まで
    # until_fail (終了閾値 = 開始と同じ 40): 40 未満の最初の有限値は index 4 (30)。
    # index 3 の欠損は判定に使われず、区間 [1, 4) に含まれる
    assert track_threshold_window(v, "ge", 40.0, "until_fail") == (1, 4)
    # 終了閾値を別に (25): 25 未満の最初は index 5 (20) → [1, 5)
    assert track_threshold_window(v, "ge", 40.0, "until_fail", 25.0) == (1, 5)
    # 開始前の「満たさない」点 (index 0) は終了判定に使わない
    assert track_threshold_window([10.0, 50.0, 50.0], "ge", 40.0, "until_fail") == (1, 3)


def test_threshold_window_le_and_no_hit():
    """le (気圧のように小さいほど強い) と、条件を満たす点が無いとき (n, n)。"""
    p = [1000.0, 980.0, 950.0, np.nan, 970.0, 990.0]
    assert track_threshold_window(p, "le", 960.0) == (2, 6)
    assert track_threshold_window(p, "le", 960.0, "until_fail") == (2, 4)   # 970 (超) の手前
    assert track_threshold_window(p, "le", 900.0) == (6, 6)
    assert track_threshold_window([np.nan, np.nan], "ge", 0.0, "until_fail") == (2, 2)
    # 閾値は含む (以上 / 以下)
    assert track_threshold_window([30.0, 40.0], "ge", 40.0) == (1, 2)
    assert track_threshold_window([30.0, 40.0], "le", 30.0) == (0, 2)


def _make_ds_winds(rows):
    """風速の行列 (storm × date_time) を与えた合成データ。lon/lat は有限、time は 2023-06 発生。"""
    rows = np.asarray(rows, dtype=np.float32)
    n_s, n_t = rows.shape
    time = (np.datetime64("2023-06-01T00", "ns")
            + np.arange(n_t) * np.timedelta64(6, "h"))
    time = np.tile(time, (n_s, 1))
    time[:, :] = time + (np.arange(n_s) * np.timedelta64(400, "D"))[:, None]  # 発生年をずらす
    lon = np.tile(130.0 + np.arange(n_t, dtype=np.float32), (n_s, 1))
    lat = np.tile(10.0 + np.arange(n_t, dtype=np.float32), (n_s, 1))
    return xr.Dataset({
        "lat": (("storm", "date_time"), lat, {"units": "degrees_north"}),
        "lon": (("storm", "date_time"), lon, {"units": "degrees_east"}),
        "wind": (("storm", "date_time"), rows, {"units": "kts"}),
        "time": (("storm", "date_time"), time),
    })


def _th(**over):
    th = {"variable": "wind", "op": "ge", "value": 50.0,
          "end": "track_end", "end_value": None}
    th.update(over)
    return th


def test_threshold_config_inactive_cases():
    layer = _layer()
    assert track_threshold_config(layer) is None                 # 既定値 (variable None)
    layer["threshold"] = _th(value=None)
    assert track_threshold_config(layer) is None                 # value None
    layer.pop("threshold")
    assert track_threshold_config(layer) is None                 # 旧設定 (キー無し)
    layer["threshold"] = _th()
    assert track_threshold_config(layer) == _th()


def test_threshold_selects_storms_and_ands_with_other_selection():
    """閾値以上の有限値を一度でも持つストームだけ残る。欠損だけの行は落ちる。"""
    ds = _make_ds_winds([[10, 20, 30, 40],
                         [10, 60, 70, 20],
                         [np.nan, np.nan, np.nan, np.nan],
                         [55, np.nan, np.nan, np.nan],
                         [49, 49, 49, 49]])
    layer = _layer(threshold=_th(value=50.0))
    assert track_storm_indices(layer, {"ds0": ds}) == [1, 3]
    # 閾値前の選択 (scriptgen の土台)
    assert track_storm_indices(layer, {"ds0": ds}, apply_threshold=False) == [0, 1, 2, 3, 4]
    # index 範囲との AND
    layer = _layer(storm_range=[2, 4], threshold=_th(value=50.0))
    assert track_storm_indices(layer, {"ds0": ds}) == [3]
    # 発生年との AND (storm 1 は 2024 年発生、storm 3 は 2026 年)
    layer = _layer(time_var="time", year_range=[2024, 2024], threshold=_th(value=50.0))
    assert track_storm_indices(layer, {"ds0": ds}) == [1]
    # le (以下)
    layer = _layer(threshold=_th(op="le", value=10.0))
    assert track_storm_indices(layer, {"ds0": ds}) == [0, 1]
    # 誰も満たさない
    layer = _layer(threshold=_th(value=100.0))
    assert track_storm_indices(layer, {"ds0": ds}) == []


def test_threshold_selection_matches_window():
    """ストーム選択の `.any()` 式と track_threshold_window の「満たす点がある」は一致する。"""
    rng = np.random.default_rng(0)
    rows = rng.uniform(0, 100, (20, 8)).astype(np.float32)
    rows[rng.random(rows.shape) < 0.3] = np.nan
    rows[5, :] = np.nan
    ds = _make_ds_winds(rows)
    for op, val in (("ge", 70.0), ("le", 15.0)):
        layer = _layer(threshold=_th(op=op, value=val))
        got = track_storm_indices(layer, {"ds0": ds})
        exp = [i for i in range(20)
               if track_threshold_window(rows[i], op, val)[0] < rows.shape[1]]
        assert got == exp, (op, val)


def test_threshold_single_track():
    """storm_dim 無し (1 本もの): 満たせば [None]、満たさなければ [] (何も描かない)。"""
    ds = _make_ds_winds([[10, 60, 70, 20]]).isel(storm=0)
    layer = _layer(storm_dim=None, threshold=_th(value=50.0))
    assert track_storm_indices(layer, {"ds0": ds}) == [None]
    layer = _layer(storm_dim=None, threshold=_th(value=90.0))
    assert track_storm_indices(layer, {"ds0": ds}) == []


def test_threshold_trims_track_arrays_before_maskout():
    """区間外の lon/lat/色値が NaN になり、maskout はその後に掛かる。元配列は書き換えない。"""
    ds = _make_ds_winds([[10, 60, 70, np.nan, 30, 80]])
    layer = _layer(threshold=_th(value=50.0, end="until_fail"))
    layer["style"]["points"]["variable"] = "wind"
    lon, lat, val = track_arrays(layer, {"ds0": ds}, 0)
    # i0 = 1 (60)、50 未満の最初の有限値 = index 4 (30) → 区間 [1, 4)。index 3 の欠損位置は残る
    assert list(np.isnan(lon)) == [True, False, False, False, True, True]
    assert list(np.isnan(lat)) == [True, False, False, False, True, True]
    assert list(np.isnan(val)) == [True, False, False, True, True, True]
    # 最後まで (track_end) なら index 4, 5 も残る
    layer["threshold"]["end"] = "track_end"
    lon, _, _ = track_arrays(layer, {"ds0": ds}, 0)
    assert list(np.isnan(lon)) == [True, False, False, False, False, False]
    # maskout (65 以下を描かない) は切り出しの後 → 60 (index 1) も消える
    layer["style"]["maskout"] = {"variable": "wind", "below": 65.0, "above": None}
    lon, _, _ = track_arrays(layer, {"ds0": ds}, 0)
    assert list(np.isnan(lon)) == [True, True, False, True, True, False]
    assert np.isfinite(ds["lon"].values).all()      # キャッシュ済み dataset を汚さない


def test_threshold_variable_length_mismatch_is_render_error():
    ds = _make_ds_winds([[10, 60, 70, 20]])
    ds["numobs"] = ("storm", np.array([4], np.int16))
    layer = _layer(threshold=_th(variable="numobs", value=1.0))
    with pytest.raises(RenderError) as exc:
        track_arrays(layer, {"ds0": ds}, 0)
    assert exc.value.msg_id == "track_threshold_len_mismatch"


# ------------------------------------------------ 候補から個別のストームを選ぶ
# (docs/track_storm_pick_plan.md)。layer["storm_pick"] は候補との AND を最後に掛ける。

def test_storm_pick_ands_last_and_ignores_unknown():
    ds = _make_ds()
    assert track_storm_pick(_layer()) is None                       # 既定 = 個別選択なし
    layer = _layer(); layer.pop("storm_pick")
    assert track_storm_pick(layer) is None                          # 旧設定 (キー無し)
    # 全部 (0〜4) から 3 本。候補に無い 99 は無視、順序は候補の順
    assert track_storm_indices(_layer(storm_pick=[4, 1, 99, 2]), {"ds0": ds}) == [1, 2, 4]
    # 発生年 2024 (index 2, 3) との AND
    layer = _layer(time_var="time", year_range=[2024, 2024], storm_pick=[0, 3])
    assert track_storm_indices(layer, {"ds0": ds}) == [3]
    # index 範囲との AND
    assert track_storm_indices(_layer(storm_range=[1, 3], storm_pick=[0, 1, 3]),
                               {"ds0": ds}) == [1, 3]
    # [] は何も描かない。apply_pick=False で個別選択前の候補 (scriptgen の土台)
    assert track_storm_indices(_layer(storm_pick=[]), {"ds0": ds}) == []
    assert track_storm_indices(_layer(storm_pick=[]), {"ds0": ds},
                               apply_pick=False) == [0, 1, 2, 3, 4]
    # 文字列化された index (セッション JSON 由来) も int として扱う
    assert track_storm_indices(_layer(storm_pick=["2", 3.0]), {"ds0": ds}) == [2, 3]


def test_storm_pick_after_threshold_and_single_track():
    ds = _make_ds_winds([[10, 20, 30, 40],
                         [10, 60, 70, 20],
                         [55, np.nan, np.nan, np.nan],
                         [49, 49, 49, 49]])
    layer = _layer(threshold=_th(value=50.0), storm_pick=[0, 2])
    # 閾値後の候補 [1, 2] と個別選択 [0, 2] の AND
    assert track_storm_indices(layer, {"ds0": ds}) == [2]
    assert track_storm_indices(layer, {"ds0": ds}, apply_pick=False) == [1, 2]
    # 1 本もの (storm_dim 無し) では個別選択を無視
    one = ds.isel(storm=1)
    assert track_storm_indices(_layer(storm_dim=None, storm_pick=[]), {"ds0": one}) == [None]


# --- 凡例のラベル (docs/track_legend_plan.md) ---

def _make_ds_names():
    """4 ストーム: name = bytes " ALPHA" / 空 / object の "GAMMA" 相当 / 空、sid あり、
    発生時刻 2024-07-01 / 2024-08-15 / NaT / 2024-09-01。"""
    ds = _make_ds().isel(storm=slice(0, 4))
    ds["name"] = ("storm", np.array([b" ALPHA", b"", b"GAMMA", b""], dtype="S8"))
    ds["sid"] = ("storm", np.array(["2401", "2402", "2403", ""], dtype=object))
    ds["basin"] = (("storm", "date_time"), np.full((4, 4), b"WP", dtype="S2"))
    time = np.full((4, 4), np.datetime64("NaT", "ns"), dtype="datetime64[ns]")
    for s, g in enumerate(["2024-07-01", "2024-08-15", None, "2024-09-01"]):
        if g is not None:
            time[s] = np.datetime64(g + "T12", "ns") + np.arange(4) * np.timedelta64(6, "h")
    ds["time"] = (("storm", "date_time"), time)
    return ds


def test_track_label_candidates_and_time_var():
    ds = _make_ds_names()
    # ストーム次元だけの文字列変数 (name → sid の順。basin は 2 次元なので対象外)
    assert track_label_candidates(ds, "storm") == ["name", "sid"]
    ds2 = ds.rename({"name": "zz_name"})
    assert track_label_candidates(ds2, "storm") == ["sid", "zz_name"]
    # 1 本もの (storm_dim None) は 0 次元の文字列変数
    one = ds.isel(storm=0)
    assert track_label_candidates(one, None) == ["name", "sid"]
    assert track_label_candidates(ds, None) == []
    # 時刻変数: layer.time_var 優先、無ければ経度と同じ次元の datetime64 変数
    assert track_time_var(ds, _layer(time_var="time")) == "time"
    assert track_time_var(ds, _layer()) == "time"
    assert track_time_var(ds.drop_vars("time"), _layer(time_var="time")) is None


def test_track_storm_label_rules():
    ds = _make_ds_names()
    layer = _layer(legend={"show": True, "label_var": None, "with_date": True})
    # bytes は decode して前後の空白を除く + 発生日。無名は sid。NaT は日付なし。
    # name も sid も空なら "#index"
    assert [track_storm_label(ds, layer, i) for i in range(4)] == [
        "ALPHA (2024-07-01)", "2402 (2024-08-15)", "GAMMA", "#3 (2024-09-01)"]
    # 発生日なし
    layer["legend"]["with_date"] = False
    assert [track_storm_label(ds, layer, i) for i in range(4)] == [
        "ALPHA", "2402", "GAMMA", "#3"]
    # ラベル変数を sid に指定 → sid が空なら name にフォールバック
    layer["legend"]["label_var"] = "sid"
    assert [track_storm_label(ds, layer, i) for i in range(4)] == [
        "2401", "2402", "2403", "#3"]
    # 無効な label_var は自動 (name → sid) と同じ
    layer["legend"]["label_var"] = "nope"
    assert track_storm_label(ds, layer, 1) == "2402"
    # 旧設定 (legend キー無し) でも呼べる (with_date 既定 True)
    layer = _layer(); layer.pop("legend")
    assert track_storm_label(ds, layer, 0) == "ALPHA (2024-07-01)"
    # 1 本もの (idx None): 0 次元の name、全部空なら "track"
    one = ds.isel(storm=0)
    assert track_storm_label(one, _layer(storm_dim=None), None) == "ALPHA (2024-07-01)"
    assert track_storm_label(ds.isel(storm=3), _layer(storm_dim=None), None) == "track (2024-09-01)"
    # 文字列変数が無いデータ
    bare = ds.drop_vars(["name", "sid"])
    assert track_storm_label(bare, _layer(), 2) == "#2"


def test_track_color_cycle():
    import matplotlib.pyplot as plt

    style = {"color": None, "color_cycle": None}
    assert track_color_cycle(style, 5) is None                       # カラーサイクル (既定)
    style["color_cycle"] = "tab20"
    cols = track_color_cycle(style, 17)
    assert cols.shape == (17, 4)
    np.testing.assert_allclose(cols, plt.get_cmap("tab20")(np.linspace(0, 1, 17)))
    assert len({tuple(c) for c in cols}) == 17                       # 20 本までは全部違う色
    np.testing.assert_allclose(track_color_cycle(style, 1)[0], plt.get_cmap("tab20")(0.0))
    assert track_color_cycle(style, 0) is None
    assert track_color_cycle({"color": "#ff0000", "color_cycle": "tab20"}, 3) is None  # 単色が優先


# --- 先端の矢じり (docs/track_arrow_plan.md) ---

def test_track_tip_points_and_arrow_props():
    lon = np.array([130., 132., np.nan, 136., np.nan])
    lat = np.array([10., 12., 14., 16., np.nan])
    lo, la = track_tip_points(lon, lat)
    assert lo.tolist() == [132., 136.] and la.tolist() == [12., 16.]   # lon も lat も有限な点だけ
    assert track_tip_points(np.array([130., np.nan]), np.array([10., 12.])) is None  # 有効点 1 つ
    assert track_tip_points(np.array([np.nan]), np.array([np.nan])) is None
    assert track_tip_points(np.array([]), np.array([])) is None
    # arrowprops は線の太さ・透明度を引き継ぎ、大きさの既定は 12 pt。旧設定 (arrow キー無し) は off
    st = {"linewidth": 2.0, "alpha": 0.5, "arrow": {"show": True, "size": 9.0}}
    assert track_arrow_on(st)
    assert track_arrow_props(st) == {"arrowstyle": "-|>", "mutation_scale": 9.0, "lw": 2.0,
                                     "alpha": 0.5, "shrinkA": 0, "shrinkB": 0}
    assert not track_arrow_on({"linewidth": 1.5})
    assert not track_arrow_on(default_track_layer("ds0")["style"])
    assert track_arrow_props({})["mutation_scale"] == 12.0
