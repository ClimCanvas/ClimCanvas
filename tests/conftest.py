# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")

# --- 実ユーザーの ~/.climcanvas からテストを隔離する ---
# ユーザーが config.toml (allowed_dirs / session_dirs) や preset.json を作っていても
# テスト結果が変わらないように、環境変数で明示的に上書きする。
# (CC_ALLOWED_DIRS は「設定されていれば空でも優先」— 空 = 制限なし)
import os as _os
import tempfile as _tempfile

_os.environ["CC_ALLOWED_DIRS"] = ""
_os.environ["CC_MODE"] = ""  # 常に local 扱い (config.toml の mode を無視)
_os.environ["CC_LANG"] = ""  # 起動時の UI 言語は既定の日本語 (config.toml の lang を無視)
_isolated = _tempfile.mkdtemp(prefix="cc_test_climcanvas_")
_os.environ["CC_SESSION_DIRS"] = str(Path(_isolated) / "sessions")
_os.environ["CLIMCANVAS_PRESET_PATH"] = str(Path(_isolated) / "preset.json")

import pytest

from scripts.make_sample_data import create_sample_dataset, create_terrain_dataset
from scripts.make_sample_track_data import create_track_dataset
from scripts.make_sample_multifile_data import split_by_time
from scripts.make_sample_curvilinear_data import (create_curvilinear_dataset,
                                                  create_curvilinear_terrain)


@pytest.fixture(scope="session")
def sample_path(tmp_path_factory) -> str:
    path = tmp_path_factory.mktemp("data") / "sample_atmos.nc"
    create_sample_dataset(str(path))
    return str(path)


@pytest.fixture(scope="session")
def shifted_time_sample_path(sample_path, tmp_path_factory) -> str:
    """sample_atmos.nc の時刻軸を 3 時間ずらした複製 (ds0 と 1 つも一致しない時刻軸。
    別ファイルのレイヤーの時刻固定 (time_fixed) のテスト用)。"""
    import numpy as np
    import xarray as xr
    out = tmp_path_factory.mktemp("shifted") / "sample_atmos_shifted.nc"
    with xr.open_dataset(sample_path) as ds:
        ds.assign_coords(time=ds["time"] + np.timedelta64(3, "h")).to_netcdf(str(out))
    return str(out)


@pytest.fixture(scope="session")
def multifile_sample_dir(sample_path, tmp_path_factory) -> str:
    """sample_atmos.nc を時刻ごとに 8 ファイルへ分割したディレクトリ
    (sample_atmos_{YYYYMMDDhh}.nc。複数ファイルの時間結合のテスト用)。"""
    out = tmp_path_factory.mktemp("multi")
    split_by_time(sample_path, str(out))
    return str(out)


@pytest.fixture(scope="session")
def _curvilinear_files(tmp_path_factory) -> dict[str, str]:
    """2 次元座標 (ランベルト格子) の合成サンプル 3 ファイル (埋め込み / 経緯度なし / 座標ファイル)。"""
    d = tmp_path_factory.mktemp("data")
    paths = {"embedded": str(d / "sample_curvilinear.nc"),
             "bare": str(d / "sample_curvilinear_bare.nc"),
             "lonlat": str(d / "sample_curvilinear_lonlat.nc"),
             "terrain": str(d / "sample_curvilinear_terrain.nc")}
    create_curvilinear_dataset(paths["embedded"], paths["bare"], paths["lonlat"])
    create_curvilinear_terrain(paths["terrain"])
    return paths


@pytest.fixture(scope="session")
def terrain_sample_path(tmp_path_factory) -> str:
    """sample_atmos と同じ格子の地表変数 (zs [m] / ps [hPa]) — 地形マスク用。"""
    path = tmp_path_factory.mktemp("data") / "sample_terrain.nc"
    create_terrain_dataset(str(path))
    return str(path)


@pytest.fixture(scope="session")
def curvilinear_terrain_path(_curvilinear_files) -> str:
    """curvilinear サンプルと同じ格子の地表変数 (zs [m] / ps [Pa]) — 地形マスク用。"""
    return _curvilinear_files["terrain"]


@pytest.fixture(scope="session")
def curvilinear_sample_path(_curvilinear_files) -> str:
    """lon(y,x) / lat(y,x) を 2 次元座標として埋め込んだ curvilinear サンプル。"""
    return _curvilinear_files["embedded"]


@pytest.fixture(scope="session")
def curvilinear_bare_paths(_curvilinear_files) -> tuple[str, str]:
    """(経緯度なしのデータファイル, FLON/FLAT だけの座標ファイル) — ClimCORE 形式。"""
    return _curvilinear_files["bare"], _curvilinear_files["lonlat"]


@pytest.fixture(scope="session")
def track_sample_path(tmp_path_factory) -> str:
    """IBTrACS 風の合成ベストトラック (storm × date_time、NaN パディング)。"""
    path = tmp_path_factory.mktemp("data") / "sample_besttrack.nc"
    create_track_dataset(str(path))
    return str(path)


@pytest.fixture(scope="session")
def track_sample_copy_path(tmp_path_factory) -> str:
    """track_sample_path と同じ内容の**別ファイル** — 主スレッド (テスト本体・フィクスチャ) で
    xarray を使って開くときはこちらを使う。

    AppTest (別スレッド) が開いたままの netCDF を主スレッドで開いて閉じ、その後だれかが
    同じファイルを開くと netCDF4 1.7.4 / HDF5 1.14.6 が Segmentation fault で落ちる
    (2026-12-02)。NC_STRING (vlen 文字列) 変数 `name(storm)` を持つファイルだけで起き、
    sample_atmos.nc では起きない。AppTest が開くファイル (track_sample_path) と主スレッドが
    開くファイルを分ければ HDF5 の同一ファイル共有が起きないので安全
    (docs/implementation_checklist.md E 章)。
    """
    path = tmp_path_factory.mktemp("data") / "sample_besttrack_main.nc"
    create_track_dataset(str(path))
    return str(path)


@pytest.fixture(scope="session")
def ibtracs_like_path(track_sample_copy_path, tmp_path_factory) -> str:
    """IBTrACS 本物のファイル構造を再現したベストトラック。

    track_sample_path (lat/lon/time が普通の変数) との違い:

    - 全体属性 ``featureType = "trajectory"`` (CF の離散サンプリング幾何)
    - lat / lon / time が 2 次元 (storm, date_time) の**補助座標** (各変数の
      ``coordinates`` 属性で結び付く。xarray は開くと coords に昇格させる) で
      standard_name を持つ
    - NC_CHAR の文字列変数 ``basin(storm, date_time)`` (読むと dtype ``|S2``)
    - standard_name の無い機関別の位置 ``usa_lat`` / ``usa_lon`` が、ファイル順で
      統合位置 lat / lon より前にある

    2026-12-01 の回帰 (lat(storm, date_time) を curvilinear 格子と誤判定し、basin
    が既定レイヤーの変数に選ばれて ``float(b'WP')`` で落ちた) の再現用。
    """
    import numpy as np
    import xarray as xr

    # AppTest が開いたままの track_sample_path ではなく、主スレッド用の複製を読む
    # (同じファイルを主スレッドで開閉すると HDF5 が落ちる。track_sample_copy_path 参照)
    src = xr.open_dataset(track_sample_copy_path)
    valid = np.isfinite(src["lat"].values)
    basin = np.where(valid, b"WP", b"").astype("S2")
    ds = xr.Dataset(
        {
            "numobs": ("storm", valid.sum(axis=1).astype(np.int16),
                       {"long_name": "Number of observations per system", "units": "1"}),
            "basin": (("storm", "date_time"), basin, {"long_name": "Current basin"}),
            "usa_lat": (("storm", "date_time"), src["lat"].values + 0.1,
                        {"long_name": "Latitude (U.S. Agency)", "units": "degrees_north"}),
            "usa_lon": (("storm", "date_time"), src["lon"].values + 0.1,
                        {"long_name": "Longitude (U.S. Agency)", "units": "degrees_east"}),
            "wind": src["wind"],
            "pres": src["pres"],
        },
        coords={
            "time": (("storm", "date_time"), src["time"].values,
                     {"long_name": "time", "standard_name": "time"}),
            "lat": (("storm", "date_time"), src["lat"].values,
                    {"long_name": "latitude", "standard_name": "latitude",
                     "units": "degrees_north"}),
            "lon": (("storm", "date_time"), src["lon"].values,
                    {"long_name": "longitude", "standard_name": "longitude",
                     "units": "degrees_east"}),
        },
        attrs={"title": "IBTrACS-like synthetic best track", "featureType": "trajectory"},
    )
    path = tmp_path_factory.mktemp("data") / "ibtracs_like.nc"
    ds.to_netcdf(str(path))
    ds.close()
    src.close()
    return str(path)
