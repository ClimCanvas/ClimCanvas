# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""UI層 (app.py) のスモークテスト。

Streamlit の AppTest でアプリを実行し、ファイル読み込みから描画・スクリプト生成
までが例外なく動くことを確認する。ウィジェットの細かい挙動は対象外。
"""

from streamlit.testing.v1 import AppTest
from pathlib import Path

# app.py の絶対パス。streamlit 1.63 以降の AppTest.from_file は相対パスを「呼び出し元の
# テストファイルの場所」基準で解決する (1.58 までは cwd 基準) ので、絶対パスで渡す
_APP_PATH = str(Path(__file__).resolve().parents[1] / "app.py")


def _button(at, key):
    return next(b for b in at.get("button") if b.key == key)


def _load_app(sample_path):
    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    assert not at.exception
    at.text_input(key="_new_file_path").set_value(sample_path)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    datasets = at.session_state["datasets"]
    assert len(datasets) == 1
    assert datasets[0]["path"] == sample_path
    assert datasets[0]["id"] == "ds0"
    return at


def test_horizontal_map_mode(sample_path):
    at = _load_app(sample_path)
    assert len(at.selectbox) > 0
    assert not at.error

    # レイヤーを追加しても例外なく再描画される
    _button(at, "add_map0").set_value(True)
    at.run()
    assert not at.exception
    assert len(at.session_state["layers_map0"]) == 2
    assert not at.error

    # 時刻送り (次の時刻 ▶)
    assert at.session_state["sel_map0_time"] == 0
    _button(at, "next_map0_time").set_value(True)
    at.run()
    assert not at.exception
    assert at.session_state["sel_map0_time"] == 1


def test_polar_label_sides_ui(sample_path):
    """極投影ではラベルの辺 UI が「上下 + 緯度ラベルのラジオ + 円周沿い経度」に切り替わる。

    左右チェックは極投影では対応するラベルが存在しないため出さない
    (cartopy は緯度ラベルを図中 inline、経度ラベルを境界沿い geo に分類する)。
    geo・極チェックは円形枠のときだけ出す。緯度ラベルはラジオ
    (図中 / 枠沿い / 非表示)。
    """
    at = _load_app(sample_path)

    def keys():
        return {cb.key for cb in at.checkbox}

    def radio_keys():
        return {r.key for r in at.radio}

    assert {"gl_side_left_map0", "gl_side_right_map0"} <= keys()
    assert "gl_side_geo_map0" not in keys()
    assert "gl_lat_lab_map0" not in radio_keys()

    at.selectbox(key="proj_name_map0").set_value("NorthPolarStereo")
    at.run()
    assert not at.exception
    assert not at.error
    assert {"gl_side_geo_map0", "gl_side_pole_map0",
            "gl_side_top_map0", "gl_side_bottom_map0"} <= keys()
    assert "gl_side_left_map0" not in keys()
    assert "gl_lat_lab_map0" in radio_keys()

    # 緯度ラベルのラジオを切り替えても例外なく描画される。
    # 「枠沿い」を選ぶと「表示する縁」のサブラジオが現れる
    assert "gl_lat_edge_side_map0" not in radio_keys()
    at.radio(key="gl_lat_lab_map0").set_value("edge")
    at.run()
    assert not at.exception
    assert not at.error
    assert "gl_lat_edge_side_map0" in radio_keys()
    at.radio(key="gl_lat_edge_side_map0").set_value("left")
    at.run()
    assert not at.exception
    assert not at.error

    # 緯度ラベルの回転指定 (チェック → 角度入力が現れる) も例外なく描画される
    at.checkbox(key="gl_lat_rot_on_map0").set_value(True)
    at.run()
    assert not at.exception
    assert not at.error
    at.number_input(key="gl_lat_rot_map0").set_value(0.0)
    at.run()
    assert not at.exception
    assert not at.error

    # 円形枠を外すと geo・極チェックは消え、緯度ラベルのラジオは残る
    at.checkbox(key="circular_boundary_map0").set_value(False)
    at.run()
    assert not at.exception
    assert "gl_side_geo_map0" not in keys()
    assert "gl_side_pole_map0" not in keys()
    assert "gl_lat_lab_map0" in radio_keys()


def test_notes_box_only_when_processing_is_used(sample_path):
    """図の直下の「この図に適用した処理」は、値の変換や範囲平均を使ったときだけ出る。"""
    at = _load_app(sample_path)
    assert not any("この図に適用した処理" in m.value for m in at.markdown)

    # 塗りつぶしレイヤーの「値の変換」倍率を変えると枠が出て、変数名と a, b が載る
    at.number_input(key="vscale_fill_map0_0").set_value(0.5)
    at.run()
    assert not at.exception
    box = [m.value for m in at.markdown if "この図に適用した処理" in m.value]
    assert len(box) == 1
    assert "`t`" in box[0] and "a = 0.5, b = 0" in box[0]

    # 恒等変換に戻すと枠ごと消える
    at.number_input(key="vscale_fill_map0_0").set_value(1.0)
    at.run()
    assert not at.exception
    assert not any("この図に適用した処理" in m.value for m in at.markdown)


def test_vertical_and_time_section_modes(sample_path):
    at = _load_app(sample_path)

    at.selectbox(key="plot_mode_0").set_value("vsec")
    at.run()
    assert not at.exception
    assert not at.error

    at.selectbox(key="plot_mode_0").set_value("tsec")
    at.run()
    assert not at.exception
    assert not at.error


def test_line_1d_mode(sample_path):
    """1次元プロットモードに切り替えても例外なく描画されること。"""
    at = _load_app(sample_path)
    at.selectbox(key="plot_mode_0").set_value("line")
    at.run()
    assert not at.exception
    assert not at.error
    # 初期レイヤーは line になっている
    assert at.session_state["layers_line0"][0]["kind"] == "line"


def test_multi_file_layer_switch(sample_path):
    """同じファイルを2つ読み込み、レイヤーが ds1 を参照する状態でも描画できること。

    回帰テスト: 以前は描画関数に `datasets = {"ds0": ds}` の決め打ちが残っていて、
    レイヤーが ds1 を参照すると `KeyError: 'ds1'` で描画が落ちた。
    """
    at = _load_app(sample_path)
    # 2 つ目のファイル (同じパス) を追加
    at.text_input(key="_new_file_path").set_value(sample_path)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    assert len(at.session_state["datasets"]) == 2

    # レイヤー1 のファイル selectbox は (fill, lid=map0_0) → key="fill_map0_0_ds"
    # ds0 → ds1 に切替
    at.selectbox(key="fill_map0_0_ds").set_value("ds1")
    at.run()
    assert not at.exception
    assert not at.error


def test_multipanel_add_and_duplicate(sample_path):
    """パネルを追加・複製しても例外なく描画されること (第6段階)。"""
    at = _load_app(sample_path)
    # 2x1 グリッドにしてからパネルを追加
    at.number_input(key="grid_nrows").set_value(2)
    at.run()
    _button(at, "add_panel").set_value(True)
    at.run()
    assert not at.exception
    assert len(at.session_state["panels"]) == 2
    # 新パネル (pid=1) が編集対象になっている
    assert at.session_state["panel_edit"] == 1
    # 新パネルは未設定でも警告のみで、既存パネルは描画される
    assert not at.exception
    # 新パネルのモードを設定して描画 → panel_cfg_1 がキャッシュされる
    at.selectbox(key="plot_mode_1").set_value("vsec")
    at.run()
    assert not at.exception
    assert not at.error
    assert at.session_state["panel_cfg_1"]["plot_type"] == "section_2d"

    # パネル1 (pid=0, 水平断面図) を複製 → 3 枚目 (pid=2) ができる
    at.number_input(key="grid_ncols").set_value(2)
    at.run()
    _button(at, "dup_panel_0").set_value(True)
    at.run()
    assert not at.exception
    assert len(at.session_state["panels"]) == 3
    # 複製されたパネルの状態がコピーされている (レイヤー構成)
    assert at.session_state["layers_map2"] == at.session_state["layers_map0"]
    at.run()
    assert not at.exception
    assert not at.error

def test_multipanel_reorder(sample_path):
    """パネルの並べ替えボタン (← / →) でリスト順 = 配置順が入れ替わること。"""
    at = _load_app(sample_path)
    at.number_input(key="grid_ncols").set_value(2)
    at.run()
    _button(at, "add_panel").set_value(True)
    at.run()
    assert [p["id"] for p in at.session_state["panels"]] == [0, 1]
    # パネル1 (pid=0) を後ろへ → [1, 0]
    _button(at, "_mv_next_0").set_value(True)
    at.run()
    assert not at.exception
    assert [p["id"] for p in at.session_state["panels"]] == [1, 0]
    # 先頭になった pid=1 の「←」は disabled
    assert next(b for b in at.get("button") if b.key == "_mv_prev_1").disabled
    at.run()
    assert not at.exception

def test_layer_reorder(sample_path):
    """レイヤーの並べ替えボタン (↑ / ↓) でリスト順 = 描画順が入れ替わり、
    各レイヤーの設定 (変数選択) が入れ替え後もそのレイヤーに付いて回ること。"""
    at = _load_app(sample_path)
    at.selectbox(key="plot_mode_0").set_value("line")
    at.run()
    assert not at.exception
    # 1枚のときは並べ替えボタンを出さない
    assert not [b for b in at.get("button") if b.key.startswith("_mvup_")]
    _button(at, "add_line0").set_value(True)
    at.run()
    at.run()
    ids = [it["id"] for it in at.session_state["layers_line0"]]
    assert len(ids) == 2
    id0, id1 = ids
    at.selectbox(key=f"line_var_line0_{id0}").set_value("t")
    at.selectbox(key=f"line_var_line0_{id1}").set_value("u")
    at.run()
    assert not at.exception
    layers = at.session_state["panel_cfg_0"]["layers"]
    assert [ly["variable"] for ly in layers] == ["t", "u"]
    # 先頭の「↑」と末尾の「↓」は disabled
    assert _button(at, f"_mvup_line0_{id0}").disabled
    assert _button(at, f"_mvdn_line0_{id1}").disabled
    assert not _button(at, f"_mvdn_line0_{id0}").disabled
    # レイヤー2 (u) を上へ → 構成リストも cfg の layers も [u, t] の順になる
    _button(at, f"_mvup_line0_{id1}").set_value(True)
    at.run()
    at.run()  # st.rerun() を含む run の後は素の run を1回挟む (stale 要素の掃除)
    assert not at.exception
    assert [it["id"] for it in at.session_state["layers_line0"]] == [id1, id0]
    layers = at.session_state["panel_cfg_0"]["layers"]
    assert [ly["variable"] for ly in layers] == ["u", "t"]
    # 入れ替え後も widget の値はそれぞれのレイヤーに残っている
    assert at.selectbox(key=f"line_var_line0_{id1}").value == "u"
    assert at.selectbox(key=f"line_var_line0_{id0}").value == "t"
    assert _button(at, f"_mvup_line0_{id1}").disabled
    # 下へ戻す → 元の順
    _button(at, f"_mvdn_line0_{id1}").set_value(True)
    at.run()
    assert not at.exception
    assert [it["id"] for it in at.session_state["layers_line0"]] == [id0, id1]
    assert [ly["variable"]
            for ly in at.session_state["panel_cfg_0"]["layers"]] == ["t", "u"]


def test_panel_state_survives_duplicate_and_switch(sample_path):
    """複製・パネル切替・削除で他パネルの widget 状態が破棄されないこと。

    回帰テスト: パネル編集 UI は選択中パネルの widget しか描画しないため、
    以前は複製 (st.rerun) の run で元パネルの widget 状態が Streamlit の
    stale-widget 掃除で消え、「パネル1 (未設定)」になっていた。
    app.py のパネル構成セクションが毎 run パネルスコープ key を自己代入して
    保持することで防いでいる。
    """
    at = _load_app(sample_path)
    at.text_input(key="title_map0").set_value("KEEP-ME")
    at.run()
    at.number_input(key="grid_ncols").set_value(2)
    at.run()
    _button(at, "dup_panel_0").set_value(True)
    at.run()
    assert not at.exception
    # 元パネル (pid=0) の状態が残っている
    assert at.session_state["plot_mode_0"] == "map"
    assert at.session_state["title_map0"] == "KEEP-ME"
    # 複製先 (pid=1) にコピーされている
    assert at.session_state["plot_mode_1"] == "map"
    assert at.session_state["title_map1"] == "KEEP-ME"
    assert at.session_state["panel_edit"] == 1
    # 選択ボタンでパネル1 (pid=0) に切り替えても状態が残る
    _button(at, "_panel_sel_0").set_value(True)
    at.run()
    assert not at.exception
    assert at.session_state["panel_edit"] == 0
    assert at.session_state["title_map0"] == "KEEP-ME"
    # パネル2 (pid=1) を削除してもパネル1の設定は消えない
    _button(at, "del_panel_1").set_value(True)
    at.run()
    assert not at.exception
    assert at.session_state["plot_mode_0"] == "map"
    assert at.session_state["title_map0"] == "KEEP-ME"

def test_output_background_settings_are_preset_keys(sample_path):
    """画像出力の背景 (白 / 色を指定 / 透明) と背景色が起動時プリセットの対象であること。

    回帰テスト (2026-09-29): 背景を 3 択のラジオ out_bg_mode にしたとき、プリセットの
    一覧が旧 out_transparent のままで、背景の設定がプリセットに入らなかった。
    実際に描画された widget の key (色選択の内部 key を含む) で確かめる。
    """
    from climcanvas.ui.state_io import _is_preset_key
    at = _load_app(sample_path)
    at.radio(key="out_bg_mode").set_value("color")
    at.run()
    assert not at.exception
    bg_keys = [k for k in at.session_state.filtered_state if k.startswith("out_bg_")]
    assert "out_bg_mode" in bg_keys
    assert any(k.startswith("out_bg_color") for k in bg_keys), bg_keys
    assert [k for k in bg_keys if not _is_preset_key(k)] == []


def test_global_settings_survive_panel_switch(sample_path):
    """パネル切替で「図全体の書式」「出力」の widget 状態が破棄されないこと。

    回帰テスト: パネル切替ボタンの st.rerun() はスクリプトを「パネル構成」の
    途中で打ち切るため、それより後に描画される共通カラーバー・出力形式などの
    widget が stale 扱いで破棄されていた (ユーザー報告: 共通カラーバーが消える)。
    app.py 冒頭の全 key 自己代入ループで防いでいる。
    """
    at = _load_app(sample_path)
    at.number_input(key="grid_ncols").set_value(2)
    at.run()
    _button(at, "add_panel").set_value(True)
    at.run()
    # 共通カラーバー ON + 出力形式 PDF
    at.checkbox(key="scbar_show").set_value(True)
    at.run()
    at.selectbox(key="out_format").set_value("PDF")
    at.run()
    assert at.session_state["scbar_show"] is True
    # パネル1 (pid=0) へ切替 → 設定が残っている
    _button(at, "_panel_sel_0").set_value(True)
    at.run()
    assert not at.exception
    assert at.session_state["scbar_show"] is True
    assert at.session_state["out_format"] == "PDF"

def test_common_edit_mode_propagates_changes(sample_path):
    """全パネル共通モード: 代表パネルでの変更が全パネルへ反映されること。

    - 変更した設定は widget 状態と panel_cfg キャッシュの両方に伝播する
    - タイトル等の個別設定は同期されない
    - モード解除後は伝播しない
    """
    at = _load_app(sample_path)
    at.number_input(key="grid_ncols").set_value(2)
    at.run()
    _button(at, "dup_panel_0").set_value(True)
    at.run()
    # パネル2 のタイトルを個別化してからパネル1 + 共通モードへ
    at.text_input(key="title_map1").set_value("P2")
    at.run()
    _button(at, "_panel_sel_0").set_value(True)
    at.run()
    _button(at, "_panel_sel_all").set_value(True)
    at.run()
    assert at.session_state["panel_edit_all"] is True

    # 代表 (パネル1) でカラーレベル数を変更 → パネル2 に伝播
    at.number_input(key="nlev_map0_0").set_value(11)
    at.run()
    assert not at.exception
    assert at.session_state["nlev_map1_0"] == 11
    assert at.session_state["panel_cfg_1"]["layers"][0]["style"]["levels"] == 11

    # タイトルは個別のまま
    at.text_input(key="title_map0").set_value("P1")
    at.run()
    assert at.session_state["title_map1"] == "P2"
    assert at.session_state["panel_cfg_1"]["title"] == "P2"

    # 共通モード解除後は伝播しない
    _button(at, "_panel_sel_all").set_value(True)
    at.run()
    assert at.session_state["panel_edit_all"] is False
    at.number_input(key="nlev_map0_0").set_value(7)
    at.run()
    assert at.session_state["nlev_map1_0"] == 11


def test_common_edit_propagates_list_length_change(sample_path):
    """全パネル共通モードで、長さの変わるリスト値 (目盛位置の直接指定から 1 つ消す等) も
    他パネルの panel_cfg に伝播する。

    回帰テスト (2026-12-09): _cfg_diff_paths が長さの違うリストをすべて構造変更として
    スキップしていたため、widget 状態は写っても panel_cfg が古いままで、図は代表パネル
    にしか反映されなかった (QBO の 5 段で y 軸の目盛 7 hPa を消したときに発覚)。
    """
    at = _load_app(sample_path)
    at.selectbox(key="plot_mode_0").set_value("vsec")
    at.run()
    at.number_input(key="grid_ncols").set_value(2)
    at.run()
    _button(at, "dup_panel_0").set_value(True)
    at.run()
    _button(at, "_panel_sel_0").set_value(True)
    at.run()
    _button(at, "_panel_sel_all").set_value(True)
    at.run()
    assert at.session_state["panel_edit_all"] is True

    at.radio(key="ytmode_vsec0").set_value("positions")
    at.run()
    at.text_input(key="ytick_pos_vsec0").set_value("1000, 500, 300")
    at.run()
    assert not at.exception
    assert at.session_state["panel_cfg_1"]["axis"]["y_tick_positions"] == [1000.0, 500.0, 300.0]
    # 1 つ消す (リストの長さが変わる) → 他パネルの panel_cfg にも反映される
    at.text_input(key="ytick_pos_vsec0").set_value("1000, 300")
    at.run()
    assert not at.exception
    assert at.session_state["ytick_pos_vsec1"] == "1000, 300"
    assert at.session_state["panel_cfg_1"]["axis"]["y_tick_positions"] == [1000.0, 300.0]
    assert at.session_state["panel_cfg_0"]["axis"]["y_tick_positions"] == [1000.0, 300.0]


def test_common_edit_mode_change_keeps_individual_settings(sample_path):
    """全パネル共通モードで描画モードを変えても、タイトル・パネルラベル等は
    代表パネルのもので上書きされない (モードごとに各パネル自身の設定)。

    回帰テスト (2026-09-29): モード変更の経路だけ全設定コピー (_copy_panel_state) で、
    他パネルの全モードのタイトル・ラベルと panel_cfg が代表パネルのものになっていた。
    """
    at = _load_app(sample_path)
    at.number_input(key="grid_ncols").set_value(2)
    at.run()
    _button(at, "dup_panel_0").set_value(True)
    at.run()
    # パネル2 (pid=1、複製直後に選択中) にタイトルとラベル (b)
    at.text_input(key="title_map1").set_value("P2")
    at.run()
    at.checkbox(key="plabel_show_map1").set_value(True)
    at.run()
    at.text_input(key="plabel_text_map1").set_value("(b)")
    at.run()
    # パネル1 (pid=0) を代表に共通モード
    _button(at, "_panel_sel_0").set_value(True)
    at.run()
    at.text_input(key="title_map0").set_value("P1")
    at.run()
    _button(at, "_panel_sel_all").set_value(True)
    at.run()
    assert at.session_state["panel_edit_all"] is True

    # 代表のモードを鉛直断面に → パネル2 もモードは変わるが個別設定は自分のもの
    at.selectbox(key="plot_mode_0").set_value("vsec")
    at.run()
    assert not at.exception
    assert at.session_state["plot_mode_1"] == "vsec"
    assert at.session_state["panel_cfg_1"]["plot_type"] == "section_2d"
    assert at.session_state["title_map1"] == "P2"          # 地図のときの設定は残る
    assert at.session_state["plabel_text_map1"] == "(b)"
    assert at.session_state["panel_cfg_1"]["title"] is None   # 断面では初めて = 既定
    assert at.session_state["panel_cfg_1"]["label"]["show"] is False

    # 地図に戻すと、パネル2 のタイトルとラベルが戻る
    at.selectbox(key="plot_mode_0").set_value("map")
    at.run()
    assert not at.exception
    assert at.session_state["plot_mode_1"] == "map"
    assert at.session_state["panel_cfg_1"]["title"] == "P2"
    assert at.session_state["panel_cfg_1"]["label"]["show"] is True
    assert at.session_state["panel_cfg_1"]["label"]["text"] == "(b)"
    assert at.session_state["panel_cfg_0"]["title"] == "P1"


def test_allowed_dirs_blocks_injected_path(sample_path, tmp_path, monkeypatch):
    """WIP 復元・アップロードで session_state に注入された許可外パスも読み込み時に弾く。

    「追加」ボタンの _is_path_allowed 検証は WIP 経由の注入には効かないため、
    app.py の読み込みループが第二の検証点になっていることを確認する。
    """
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    monkeypatch.setenv("CC_ALLOWED_DIRS", str(allowed))

    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    # WIP 復元をシミュレート: 許可ディレクトリ外の実在ファイルを直接注入
    at.session_state["datasets"] = [{"id": "ds0", "path": sample_path}]
    at.run()
    assert not at.exception
    assert at.error, "許可ディレクトリ外のパスがエラーなしで読み込まれた"
    assert "許可ディレクトリの外" in at.error[0].value


def test_allowed_dirs_accepts_inside_path(sample_path, monkeypatch):
    """許可ディレクトリ内のパスは注入経由でも通常どおり読み込める。"""
    import os as _os
    monkeypatch.setenv("CC_ALLOWED_DIRS", _os.path.dirname(sample_path))

    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    at.session_state["datasets"] = [{"id": "ds0", "path": sample_path}]
    at.run()
    assert not at.exception
    assert not at.error


def test_session_path_rejects_traversal(tmp_path):
    """スロット名のパストラバーサル (wip_dirs 外への書き込み・削除) を拒否する。"""
    import pytest
    from climcanvas.ui.state_io import _session_path

    # 正常系
    p = _session_path(str(tmp_path), "el-nino-2015")
    assert p == tmp_path / "el-nino-2015.json"

    # 異常系
    for bad in ("../evil", "a/b", "/etc/x", "..", ".", ""):
        with pytest.raises(ValueError):
            _session_path(str(tmp_path), bad)


def test_single_variable_dimensionless_offers_2d_plot(tmp_path):
    """単一変数・無次元データでも「2次元プロット」が選べ、x=y で散布図が描ける。

    2次元プロットモードの出現条件を「変数2つ以上」から「1つ以上」へ緩和した
    回帰テスト (x軸とy軸に同じ変数を選べるため)。
    """
    import numpy as np
    import xarray as xr

    a = xr.DataArray(np.random.rand(8, 8), dims=("y", "x"),
                     coords={"y": np.arange(8), "x": np.arange(8)}, name="A")
    path = str(tmp_path / "mono.nc")
    a.to_dataset().to_netcdf(path)

    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    at.text_input(key="_new_file_path").set_value(path)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception

    # AppTest の .options は format_func 適用後の表示ラベルなので、
    # 選択可否は set_value → session_state で確認する (ラベル非依存)
    mode_sb = at.selectbox(key="plot_mode_0")
    mode_sb.set_value("scatter")
    at.run()
    assert not at.exception
    assert not at.error
    assert at.session_state["plot_mode_0"] == "scatter"
    # 単一変数なので x/y とも同じ変数が選ばれる
    assert at.selectbox(key="panel_xvar_scatter0").value == "A"
    assert at.selectbox(key="panel_yvar_scatter0").value == "A"


def test_map_scatter_pure_station_data(tmp_path):
    """格子変数の無い純・地点データでも水平断面図で散布図 (map_scatter) を描ける。

    地図モードのガード緩和 (map_scatter_variables があれば入れる) の回帰テスト。
    """
    import numpy as np
    import xarray as xr

    rng = np.random.default_rng(2)
    n = 25
    path = str(tmp_path / "station.nc")
    xr.Dataset(
        {"temp": (("station",), (rng.standard_normal(n) * 4 + 12).astype("float32"),
                  {"units": "degC"})},
        coords={"lon": ("station", rng.uniform(100, 180, n).astype("float32")),
                "lat": ("station", rng.uniform(0, 60, n).astype("float32")),
                "station": np.arange(n)}).to_netcdf(path)

    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    at.text_input(key="_new_file_path").set_value(path)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    at.selectbox(key="plot_mode_0").set_value("map")
    at.run()
    assert not at.exception  # 格子変数ゼロでもモードに入れる
    at.selectbox(key="kind_map0_0").set_value("map_scatter")
    at.run()
    assert not at.exception
    assert not at.error
    assert at.selectbox(key="ms_var_map0_0").value == "temp"


def test_dist_1d_hist_mode(tmp_path):
    """非地理の時系列データで「1次元プロット(集計)」に入り hist を描ける。

    lat/lon 次元を持つ変数の除外 (nongeo_variables) と dist_1d モードの
    スモークテスト。
    """
    import numpy as np
    import xarray as xr

    rng = np.random.default_rng(5)
    n = 200
    path = str(tmp_path / "series.nc")
    time = (np.datetime64("2024-01-01", "ns")
            + np.arange(n) * np.timedelta64(1, "D"))
    bins = np.linspace(0.0, 20.0, 30)
    xr.Dataset(
        {"ts": (("time",), rng.standard_normal(n).astype("float32") * 3 + 10,
                {"units": "degC"}),
         "pdf_ref": (("bin",),
                     np.exp(-0.5 * ((bins - 10) / 3.0) ** 2).astype("float32"))},
        coords={"time": time, "bin": bins}).to_netcdf(path)

    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    at.text_input(key="_new_file_path").set_value(path)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    at.selectbox(key="plot_mode_0").set_value("dist")
    at.run()
    assert not at.exception
    assert not at.error
    assert at.session_state["layers_dist0"][0]["kind"] == "hist"
    assert at.selectbox(key="hist_var_dist0_0").value == "ts"
    # ECDF に切替 (第2軸チェック ON でも例外なし)
    at.selectbox(key="kind_dist0_0").set_value("ecdf")
    at.run()
    assert not at.exception
    at.checkbox(key="ecdf_y2_dist0_0").set_value(True)
    at.run()
    assert not at.exception
    assert not at.error
    # ライン (参照 PDF) に切替: x軸にする次元は数値座標 bin だけが候補
    at.selectbox(key="kind_dist0_0").set_value("line")
    at.run()
    assert not at.exception
    at.selectbox(key="line_var_dist0_0").set_value("pdf_ref")
    at.run()
    assert not at.exception
    assert not at.error
    # 描画タイプを箱ひげ・バイオリンに切替 → 既存レイヤーの kind は box に落ちる
    at.radio(key="dist_family_dist0").set_value("box")
    at.run()
    assert not at.exception
    assert at.session_state["layers_dist0"][0]["kind"] == "box"
    at.selectbox(key="kind_dist0_0").set_value("violin")
    at.run()
    assert not at.exception
    assert not at.error


def test_agg_2d_mode(tmp_path):
    """「2次元プロット(集計)」で hist2d / hexbin (移設後) を描ける。"""
    import numpy as np
    import xarray as xr

    rng = np.random.default_rng(6)
    n = 300
    path = str(tmp_path / "series_agg.nc")
    time = (np.datetime64("2024-01-01", "ns")
            + np.arange(n) * np.timedelta64(6, "h"))
    xr.Dataset(
        {"a": (("time",), rng.standard_normal(n).astype("float32")),
         "b": (("time",), (rng.standard_normal(n) * 2 + 1).astype("float32"))},
        coords={"time": time}).to_netcdf(path)

    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    at.text_input(key="_new_file_path").set_value(path)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    at.selectbox(key="plot_mode_0").set_value("agg")
    at.run()
    assert not at.exception
    assert not at.error
    assert at.session_state["layers_agg0"][0]["kind"] == "hist2d"

    # 色の離散化 ON → 対数スケール checkbox が消える (LogNorm と排他)
    at.checkbox(key="disc_h2d_agg0_0").set_value(True)
    at.run()
    assert not at.exception
    assert all(cb.key != "h2d_log_agg0_0" for cb in at.checkbox)
    _style = at.session_state["panel_cfg_0"]["layers"][0]["style"]
    assert _style["levels"] == 11
    at.checkbox(key="disc_h2d_agg0_0").set_value(False)
    at.run()

    # 対数スケール ON → 離散化 checkbox が消える
    at.checkbox(key="h2d_log_agg0_0").set_value(True)
    at.run()
    assert not at.exception
    assert all(cb.key != "disc_h2d_agg0_0" for cb in at.checkbox)
    _style = at.session_state["panel_cfg_0"]["layers"][0]["style"]
    assert _style["levels"] is None and _style["log_counts"] is True
    at.checkbox(key="h2d_log_agg0_0").set_value(False)
    at.run()

    at.selectbox(key="kind_agg0_0").set_value("hexbin")
    at.run()
    assert not at.exception
    assert not at.error


def test_track_only_dataset_map_mode(track_sample_path):
    """トラック専用データ (lat/lon 役割なし) でも地図モードでトラックを描ける。

    地図モードの入場ガード緩和 (track_capable) と track_layer_ui の回帰テスト。
    """
    at = _load_app(track_sample_path)
    # lat/lon 役割・座標が無いので選べるモードは水平断面図だけ
    assert at.session_state["plot_mode_0"] == "map"
    at.selectbox(key="kind_map0_0").set_value("track")
    at.run()
    assert not at.exception
    assert not at.error
    # lon/lat 変数が自動候補から選ばれる
    assert at.selectbox(key="tr_lon_map0_0").value == "lon"
    assert at.selectbox(key="tr_lat_map0_0").value == "lat"
    # 点の色付けの既定は単色 (radio は 単色/カラーマップ の順)。
    # カラーマップに切り替えると色付け変数の既定は wind
    at.radio(key="cmode_tr_map0_0").set_value("cmap")
    at.run()
    assert not at.exception
    assert at.selectbox(key="tr_pvar_map0_0").value in ("wind", "pres")


def test_track_only_dataset_region_defaults(track_sample_path, track_sample_copy_path):
    """トラック専用データ (lat/lon が座標でなく役割なし) の「緯度経度範囲を指定」。

    RSMC Tokyo のベストトラックで、チェックを入れると `KeyError: No variable named None`
    (`ds[roles["lon"]]` が `ds[None]`) で落ちた回帰テスト (2026-12-02)。範囲の初期値は
    トラック全体の範囲 (lonlat_bounds がトラック候補の lon/lat に落ちる) で、領域データ
    なので既定 ON。極投影 (範囲指定が常に有効) でも落ちない。
    """
    from climcanvas.core import dataset as mc_dataset
    at = _load_app(track_sample_path)
    # 期待値は**別ファイル** (同じ内容) から取る。アプリ (別スレッド) が開いたままのファイルを
    # 主スレッドで開いて閉じると netCDF4/HDF5 が segfault する (conftest.track_sample_copy_path)
    with mc_dataset.open_dataset(track_sample_copy_path) as tr:
        b = mc_dataset.lonlat_bounds(tr)
    assert b is not None and not b["global"]
    # 領域データ扱い: 既定 ON で初期値はトラック全体の範囲
    assert at.checkbox(key="reg_check_map0_PlateCarree").value is True
    reg = at.session_state["panel_cfg_0"]["region"]
    assert reg == {k: b[k] for k in ("lon_min", "lon_max", "lat_min", "lat_max")}
    assert not at.error
    # 外して戻しても落ちない
    at.checkbox(key="reg_check_map0_PlateCarree").set_value(False)
    at.run()
    assert not at.exception and not at.error
    assert at.session_state["panel_cfg_0"]["region"] is None
    at.checkbox(key="reg_check_map0_PlateCarree").set_value(True)
    at.run()
    assert not at.exception and not at.error
    assert at.session_state["panel_cfg_0"]["region"] == reg
    # 極投影は範囲指定が常に有効 (チェックボックスなし) — ここも ds[None] で落ちていた
    at.selectbox(key="proj_name_map0").set_value("NorthPolarStereo")
    at.run()
    assert not at.exception and not at.error
    assert at.session_state["panel_cfg_0"]["region"]["lat_min"] == b["lat_min"]


def test_track_overlay_on_grid_dataset(sample_path, track_sample_path):
    """格子データ (ds0) の地図にトラック専用データ (ds1) のトラックを重ねられる。

    回帰テスト (2026-12-07): 描画直前の軸座標の整合性チェックがトラック専用 dataset にも
    lat / lon 役割を要求し、「`ds1` に `lat` 役割の座標がありません」で描画が止まった。
    """
    at = _load_app(sample_path)
    at.text_input(key="_new_file_path").set_value(track_sample_path)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    assert [d["id"] for d in at.session_state["datasets"]] == ["ds0", "ds1"]
    # レイヤー 2 をトラックにして ds1 を選ぶ
    _button(at, "add_map0").set_value(True)
    at.run()
    at.selectbox(key="kind_map0_1").set_value("track")
    at.run()
    at.selectbox(key="tr_map0_1_ds").set_value("ds1")
    at.run()
    assert not at.exception
    assert not at.error, [e.value for e in at.error]
    layers = at.session_state["panel_cfg_0"]["layers"]
    assert [(l["kind"], l["dataset_id"]) for l in layers] == [("fill", "ds0"), ("track", "ds1")]
    assert layers[1]["lon_var"] == "lon" and layers[1]["lat_var"] == "lat"


def test_common_edit_mode_layer_structure_sync(sample_path):
    """全パネル共通モード: レイヤーの追加・削除・種類変更も他パネルへ反映される。

    同じ描画モードのパネルにのみ反映され、id と kind が引き継がれたレイヤーの
    個別設定 (対象パネル側の変数選択など) は保持される (_sync_common_layers)。
    """
    at = _load_app(sample_path)
    at.number_input(key="grid_ncols").set_value(2)
    at.run()
    _button(at, "dup_panel_0").set_value(True)
    at.run()
    # パネル2 の既存レイヤーの変数を個別化 (保持されることを後で確認)
    at.selectbox(key="fill_var_map1_0").set_value("t")
    at.run()
    _button(at, "_panel_sel_0").set_value(True)
    at.run()
    _button(at, "_panel_sel_all").set_value(True)
    at.run()
    assert at.session_state["panel_edit_all"] is True

    # レイヤー追加 → パネル2 の構成と cfg にも追加される
    _button(at, "add_map0").set_value(True)
    at.run()
    at.run()  # 追加直後の rerun で新レイヤーの widget と cfg が確定
    assert not at.exception
    assert len(at.session_state["layers_map0"]) == 2
    assert at.session_state["layers_map1"] == at.session_state["layers_map0"]
    assert len(at.session_state["panel_cfg_1"]["layers"]) == 2
    # 引き継がれたレイヤーのパネル2 個別設定は保持されている
    assert at.session_state["panel_cfg_1"]["layers"][0]["variable"] == "t"

    # 種類変更 (レイヤー2 を等値線に) → パネル2 にも反映
    at.selectbox(key="kind_map0_1").set_value("contour")
    at.run()
    assert not at.exception
    assert at.session_state["layers_map1"][1]["kind"] == "contour"
    assert at.session_state["panel_cfg_1"]["layers"][1]["kind"] == "contour"

    # 並べ替え (レイヤー2 を上へ) → パネル2 の構成も同じ順になり、
    # 引き継がれたレイヤーの個別設定は id に付いて回る
    _button(at, "_mvup_map0_1").set_value(True)
    at.run()
    at.run()  # st.rerun() を含む run の後は素の run を1回挟む (stale 要素の掃除)
    assert not at.exception
    assert [it["id"] for it in at.session_state["layers_map0"]] == [1, 0]
    assert at.session_state["layers_map1"] == at.session_state["layers_map0"]
    assert at.session_state["panel_cfg_1"]["layers"][0]["kind"] == "contour"
    assert at.session_state["panel_cfg_1"]["layers"][1]["variable"] == "t"

    # レイヤー削除 (id=1 の等値線) → パネル2 も 1 枚に戻る
    # (残ったレイヤーの個別設定は保持)
    _button(at, "del_map0_1").set_value(True)
    at.run()
    assert not at.exception
    assert len(at.session_state["layers_map0"]) == 1
    assert at.session_state["layers_map1"] == at.session_state["layers_map0"]
    assert len(at.session_state["panel_cfg_1"]["layers"]) == 1
    assert at.session_state["panel_cfg_1"]["layers"][0]["variable"] == "t"


def test_role_time_override_ui(tmp_path):
    """時刻役割の手動上書き: lag 次元を時刻扱いにすると時刻セクションで送れる。

    units="days" の lag 座標 (decode_timedelta=False で数値のまま読まれる) を
    持つデータで「時刻として扱う次元」を lag にすると、レイヤー側の固定
    selectbox からパネルの「時刻」セクション (前後ボタン + インデックス選択) に
    移る。自動へ戻しても widget 状態の残留で落ちないこと。
    """
    import numpy as np
    import xarray as xr

    path = str(tmp_path / "lagcorr.nc")
    xr.Dataset(
        {"corr": (("lag", "lat", "lon"),
                  np.linspace(-1.0, 1.0, 5 * 4 * 6)
                  .astype("float32").reshape(5, 4, 6))},
        coords={
            "lag": ("lag", np.arange(-2, 3), {"units": "days"}),
            "lat": ("lat", np.linspace(-30.0, 30.0, 4),
                    {"units": "degrees_north"}),
            "lon": ("lon", np.linspace(0.0, 300.0, 6),
                    {"units": "degrees_east"}),
        }).to_netcdf(path)

    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    at.text_input(key="_new_file_path").set_value(path)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    assert not at.error
    # 上書き前: lag はレイヤー側の固定 selectbox で選ぶ
    assert any(sb.key == "fill_map0_0_sel_lag" for sb in at.selectbox)

    at.selectbox(key="role_time_override").set_value("lag")
    at.run()
    assert not at.exception
    assert not at.error
    # 上書き後: 時刻セクション (インデックス選択) に移り、前後ボタンで送れる
    assert at.session_state["sel_map0_lag"] == 0
    _button(at, "next_map0_lag").set_value(True)
    at.run()
    assert not at.exception
    assert at.session_state["sel_map0_lag"] == 1

    # 自動認識へ戻す → レイヤー側の固定 selectbox に戻り、例外なし
    at.selectbox(key="role_time_override").set_value("")
    at.run()
    assert not at.exception
    assert not at.error
    assert any(sb.key == "fill_map0_0_sel_lag" for sb in at.selectbox)


def test_curvilinear_map_mode(curvilinear_sample_path):
    """2 次元座標 (lon(y,x) / lat(y,x)) のデータ: 地図モードが開き、時間断面は出ない
    (鉛直断面は 2026-09-30 から出る: test_curvilinear_vsection_orientations)。

    レイヤーの「固定する次元」には鉛直 (lev) だけが出て、水平面の dim (y / x) は
    固定対象にならないこと。ランベルト図法 + 領域指定 (2 次元座標の min/max が
    既定値) でも描けること。
    """
    at = _load_app(curvilinear_sample_path)
    assert not at.exception
    assert not at.error
    # 使えるモード = 水平断面図 / 鉛直断面図 / 1次元プロット / 2次元プロット (tsec / 集計系は出ない)
    assert at.selectbox(key="plot_mode_0").options == ["水平断面図", "鉛直断面図",
                                                        "1次元プロット", "2次元プロット"]
    assert at.session_state["plot_mode_0"] == "map"
    keys = {w.key for w in at.selectbox}
    assert "fill_map0_0_sel_lev" in keys
    assert "fill_map0_0_sel_y" not in keys and "fill_map0_0_sel_x" not in keys
    assert "sel_map0_y" not in keys and "sel_map0_x" not in keys
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["layers"][0]["selection"] == {"lev": 1000.0}
    assert "time" in cfg["selection"]

    # 等値線レイヤーを追加 + 時刻送り
    _button(at, "add_map0").set_value(True)
    at.run()
    assert not at.exception
    _button(at, "next_map0_time").set_value(True)
    at.run()
    assert not at.exception and not at.error

    # 2 次元座標格子では範囲指定は既定 OFF (render が投影座標の範囲を表示範囲にする)。
    # チェックすると初期値はデータの経緯度範囲
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["projection"]["name"] == "LambertConformal"  # 格子から推定
    assert cfg["region"] is None
    assert any("余白なし" in c.value for c in at.caption)
    at.checkbox(key="reg_check_map0_LambertConformal").set_value(True)
    at.run()
    assert not at.exception and not at.error
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["region"] is not None
    assert 90.0 < cfg["region"]["lon_min"] < 100.0


def test_curvilinear_and_regular_grid_mixed(sample_path, curvilinear_sample_path):
    """1 次元格子 (ds0) と curvilinear (ds1) の混在: ds1 のレイヤーでも水平面の dim (y / x)
    が「固定する次元」に出ないこと (レイヤーの dataset 自身の水平 dim で判定)。逆順も同じ。"""
    for first, second in ((sample_path, curvilinear_sample_path),
                          (curvilinear_sample_path, sample_path)):
        at = _load_app(first)
        at.text_input(key="_new_file_path").set_value(second)
        at.run()
        _button(at, "add_file").set_value(True)
        at.run()
        assert not at.exception
        assert len(at.session_state["datasets"]) == 2
        at.selectbox(key="fill_map0_0_ds").set_value("ds1")
        at.run()
        assert not at.exception
        assert not at.error
        keys = {w.key for w in at.selectbox}
        for d in ("y", "x", "lat", "lon"):
            assert f"fill_map0_0_sel_{d}" not in keys, d
        sel = at.session_state["panel_cfg_0"]["layers"][0]["selection"]
        assert set(sel) <= {"lev", "level"}, sel


def test_coord_files_ui(curvilinear_bare_paths):
    """経緯度が別ファイルのデータ (ClimCORE 形式): 座標ファイルを「適用」すると地図モードが
    開き、再現スクリプトに座標ファイルの open + assign_coords が入る。「解除」で元に戻る。"""
    bare_path, lonlat_path = curvilinear_bare_paths
    at = _load_app(bare_path)
    assert not at.exception
    # 経緯度が無いので地図モードは出ない (時間断面 (time × lev)・1次元・集計系は出る)
    assert "水平断面図" not in at.selectbox(key="plot_mode_0").options
    assert at.session_state["datasets"][0].get("coord_paths") is None

    at.text_input(key="_coord_lon_0").set_value(lonlat_path)
    at.run()
    _button(at, "_coord_apply_0").set_value(True)
    at.run()
    assert not at.exception
    at.run()  # st.rerun() 後の stale 要素を掃除
    assert not at.exception
    assert not at.error, [e.value for e in at.error]
    assert at.session_state["datasets"][0]["coord_paths"] == [lonlat_path]
    # 経緯度が付いたので地図モードが開き、断面・集計系は消える
    assert at.selectbox(key="plot_mode_0").options == ["水平断面図", "鉛直断面図",
                                                        "1次元プロット", "2次元プロット"]
    at.selectbox(key="plot_mode_0").set_value("map")
    at.run()
    assert not at.exception and not at.error, [e.value for e in at.error]
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["layers"][0]["selection"] == {"lev": 1000.0}
    keys = {w.key for w in at.selectbox}
    assert "fill_map0_0_sel_y" not in keys and "fill_map0_0_sel_x" not in keys
    # 再現スクリプト (メインエリアの st.code) に座標ファイルの行が入る
    codes = [c.value for c in at.code if "xr.open_dataset(" in c.value]
    assert codes, "再現スクリプトが表示されていない"
    assert "ds0.assign_coords({'FLON':" in codes[0]
    assert repr(lonlat_path) in codes[0]

    # 解除 → 地図モードが消える
    _button(at, "_coord_clear_0").set_value(True)
    at.run()
    at.run()
    assert not at.exception
    assert at.session_state["datasets"][0].get("coord_paths") is None
    assert "水平断面図" not in at.selectbox(key="plot_mode_0").options


def test_coord_files_ignored_when_lonlat_present(curvilinear_sample_path,
                                                 curvilinear_bare_paths):
    """本体に経緯度がある dataset に座標ファイルを指定しても無視され、通知だけ出る。"""
    _, lonlat_path = curvilinear_bare_paths
    at = _load_app(curvilinear_sample_path)
    at.text_input(key="_coord_lon_0").set_value(lonlat_path)
    at.run()
    _button(at, "_coord_apply_0").set_value(True)
    at.run()
    at.run()
    assert not at.exception
    assert not at.error, [e.value for e in at.error]
    assert any("座標ファイルは無視" in i.value for i in at.info)
    assert at.session_state["panel_cfg_0"]["layers"][0]["selection"] == {"lev": 1000.0}


def test_coord_files_browser_in_allowed_dirs_mode(curvilinear_bare_paths, monkeypatch):
    """許可ディレクトリ運用: 座標ファイル欄にも「許可ディレクトリから選ぶ」ブラウザが出て、
    選んだファイルが入れ先 (経度 / 緯度) の欄に入り、「適用」で地図モードが開く。"""
    import os as _os
    bare_path, lonlat_path = curvilinear_bare_paths
    monkeypatch.setenv("CC_ALLOWED_DIRS", _os.path.dirname(bare_path))
    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    at.text_input(key="_new_file_path").set_value(bare_path)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    # 参照 (tkinter) ボタンは無く、ブラウザのトグルがある
    keys = {b.key for b in at.get("button")}
    assert "_coord_browse_lon_0" not in keys
    at.toggle(key="_coord_showbrowse_0").set_value(True)
    at.run()
    assert not at.exception
    fname = _os.path.basename(lonlat_path)
    _button(at, f"_coordbrowse_0_file_{fname}").set_value(True)
    at.run()
    at.run()
    assert not at.exception
    assert at.session_state["_coord_lon_0"] == lonlat_path
    # 入れ先を緯度に切り替えて同じファイルを選ぶ → 緯度の欄に入る
    at.radio(key="_coord_target_0").set_value("lat")
    at.run()
    _button(at, f"_coordbrowse_0_file_{fname}").set_value(True)
    at.run()
    at.run()
    assert at.session_state["_coord_lat_0"] == lonlat_path
    _button(at, "_coord_apply_0").set_value(True)
    at.run()
    at.run()
    assert not at.exception
    assert not at.error, [e.value for e in at.error]
    # 同じファイルは 1 つにまとまる
    assert at.session_state["datasets"][0]["coord_paths"] == [lonlat_path]
    assert "水平断面図" in at.selectbox(key="plot_mode_0").options


def test_map_region_defaults_to_data_bounds(sample_path, curvilinear_sample_path, tmp_path):
    """水平面図の領域指定の初期値: 領域データ (2 次元座標 / 切り出した 1 次元格子) では
    データの経緯度範囲が既定で ON、全球データは従来どおり OFF (全球表示)。"""
    import numpy as np
    import xarray as xr
    # 全球データ: 変わらず範囲指定 OFF
    at = _load_app(sample_path)
    assert at.session_state["panel_cfg_0"]["region"] is None

    # 2 次元座標: 全格子点を含む矩形 (経度は日付変更線をまたぐ弧) が既定で ON。
    # 投影法は格子から推定した LambertConformal で、中心経度は格子の中心経線 140
    from climcanvas.core import dataset as mc_dataset
    at = _load_app(curvilinear_sample_path)
    cfg = at.session_state["panel_cfg_0"]
    cv = xr.open_dataset(curvilinear_sample_path)
    # 2 次元座標格子は範囲指定が既定 OFF (投影座標の範囲で表示)。チェックすると
    # 初期値は lonlat_bounds (経度は日付変更線をまたぐ弧)
    assert cfg["region"] is None
    assert cfg["projection"]["name"] == "LambertConformal"
    assert cfg["projection"]["central_longitude"] == 140.0
    at.checkbox(key="reg_check_map0_LambertConformal").set_value(True)
    at.run()
    reg = at.session_state["panel_cfg_0"]["region"]
    b = mc_dataset.lonlat_bounds(cv)
    assert reg == {k: b[k] for k in ("lon_min", "lon_max", "lat_min", "lat_max")}
    assert reg["lat_min"] == float(np.nanmin(cv["lat"].values))
    assert not at.error

    # 1 次元格子の領域切り出し (経度 100–200、緯度 0–60)
    sub = tmp_path / "regional.nc"
    xr.open_dataset(sample_path).sel(lon=slice(100.0, 200.0), lat=slice(0.0, 60.0)).to_netcdf(sub)
    at = _load_app(str(sub))
    reg = at.session_state["panel_cfg_0"]["region"]
    assert reg == {"lon_min": 100.0, "lon_max": 200.0, "lat_min": 0.0, "lat_max": 60.0}
    assert not at.error

    # 経度が全周・緯度が北半球だけ: 経度は規約の全周 (0–360)、緯度はデータ範囲
    nh = tmp_path / "nh.nc"
    xr.open_dataset(sample_path).sel(lat=slice(0.0, 90.0)).to_netcdf(nh)
    at = _load_app(str(nh))
    reg = at.session_state["panel_cfg_0"]["region"]
    assert reg == {"lon_min": 0.0, "lon_max": 360.0, "lat_min": 0.0, "lat_max": 90.0}
    assert not at.error
    # 極投影でも領域データはデータ範囲 (半球固定ではなく)
    at.selectbox(key="proj_name_map0").set_value("NorthPolarStereo")
    at.run()
    assert not at.exception and not at.error
    assert at.session_state["panel_cfg_0"]["region"]["lat_min"] == 0.0


def test_grid_projection_sets_initial_projection(curvilinear_sample_path,
                                                 curvilinear_bare_paths, sample_path):
    """2 次元座標格子の投影法を推定できたら、初期の投影法・中心経度・標準緯線・中心緯度に
    使う (埋め込み版でも座標ファイル経由でも)。1 次元格子は従来どおり PlateCarree。"""
    at = _load_app(sample_path)
    assert at.session_state["panel_cfg_0"]["projection"]["name"] == "PlateCarree"

    at = _load_app(curvilinear_sample_path)
    proj = at.session_state["panel_cfg_0"]["projection"]
    assert proj["name"] == "LambertConformal"
    assert proj["standard_parallels"] == [30.0, 60.0]
    assert proj["central_longitude"] == 140.0
    assert not at.error, [e.value for e in at.error]
    assert any("自動認識" in c.value for c in at.caption)

    # 座標ファイルで後から経緯度を付けた場合も同じ
    bare_path, lonlat_path = curvilinear_bare_paths
    at = _load_app(bare_path)
    at.text_input(key="_coord_lon_0").set_value(lonlat_path)
    at.run()
    _button(at, "_coord_apply_0").set_value(True)
    at.run()
    at.run()
    at.selectbox(key="plot_mode_0").set_value("map")
    at.run()
    assert not at.exception and not at.error, [e.value for e in at.error]
    proj = at.session_state["panel_cfg_0"]["projection"]
    assert proj["name"] == "LambertConformal" and proj["central_longitude"] == 140.0


def test_coord_files_survive_session_roundtrip(curvilinear_bare_paths):
    """座標ファイルの指定 (datasets エントリの coord_paths) がセッションのスロット保存 →
    別セッションでの復元で戻り、復元直後から地図モードが使える。"""
    from test_session_roundtrip_fuzz import _save_wip, _restore_wip
    bare_path, lonlat_path = curvilinear_bare_paths
    at = _load_app(bare_path)
    at.text_input(key="_coord_lon_0").set_value(lonlat_path)
    at.run()
    _button(at, "_coord_apply_0").set_value(True)
    at.run()
    at.run()
    at.selectbox(key="plot_mode_0").set_value("map")
    at.run()
    assert not at.exception
    _save_wip(at, "coordtest")

    at2 = AppTest.from_file(_APP_PATH, default_timeout=60)
    at2.run()
    _restore_wip(at2, "coordtest")
    assert at2.session_state["datasets"][0]["coord_paths"] == [lonlat_path]
    assert at2.session_state["plot_mode_0"] == "map"
    assert not at2.error, [e.value for e in at2.error]
    cfg = at2.session_state["panel_cfg_0"]
    assert cfg["projection"]["name"] == "LambertConformal"
    assert cfg["layers"][0]["selection"] == {"lev": 1000.0}


def test_curvilinear_vsection_orientations(curvilinear_sample_path):
    """2 次元座標格子の鉛直断面 (docs/section_extension_guide.md 4 節): 向きは 格子の行 /
    列 (内挿なし) と 等緯度線 / 等経度線 / 大円 (双一次内挿) の 5 つ。

    - 格子の行 (既定): x_dim = x、固定する行 y はレイヤーの selection、目盛の経緯度併記が
      既定 ON、固定した行の緯度・経度の範囲が caption に出る
    - 等緯度線: x_dim = "path"、section_path が入り、レイヤーに水平の固定は無い、
      x 軸ラベルの既定値は経度、経路長の caption
    - 大円: 併記 ON、x 軸ラベルの既定値は distance、点の数を手動にできる
    - 図が描けて (エラーなし)、図の下の枠に内挿の注記が出る
    """
    at = _load_app(curvilinear_sample_path)
    at.selectbox(key="plot_mode_0").set_value("vsec")
    at.run()
    assert not at.exception and not at.error
    radio = at.radio(key="vsec_orient_vsec0")
    assert radio.value == "grid_row"
    assert len(radio.options) == 5
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["x_dim"] == "x" and cfg["y_dim"] == "lev" and cfg["section_path"] is None
    assert "y" in cfg["layers"][0]["selection"]
    assert cfg["axis"]["x_lonlat_ticks"] is True
    assert any("に沿う断面" in c.value and "緯度" in c.value for c in at.caption)
    assert any("内挿なし" in m.value for m in at.markdown)

    at.radio(key="vsec_orient_vsec0").set_value("parallel")
    at.run()
    assert not at.exception and not at.error
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["x_dim"] == "path"
    assert cfg["section_path"]["kind"] == "parallel"
    assert cfg["section_path"]["npoints"] is None
    assert cfg["layers"][0]["selection"] == {}
    assert cfg["axis"]["x_label"].startswith("lon")
    assert cfg["axis"]["x_lonlat_ticks"] is False
    assert any("経路長" in c.value for c in at.caption)
    assert any("双一次内挿" in m.value for m in at.markdown)

    at.radio(key="vsec_orient_vsec0").set_value("great_circle")
    at.run()
    assert not at.exception and not at.error
    at.checkbox(key="vsec_np_auto_vsec0").set_value(False)
    at.run()
    at.number_input(key="vsec_np_vsec0").set_value(150)
    at.run()
    assert not at.exception and not at.error
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["section_path"]["kind"] == "great_circle"
    assert cfg["section_path"]["npoints"] == 150
    assert len(cfg["section_path"]["start"]) == 2
    assert cfg["axis"]["x_label"] == "distance [km]"
    assert cfg["axis"]["x_lonlat_ticks"] is True
    assert any("大円に沿う断面" in m.value for m in at.markdown)


def test_regular_grid_vsection_offers_great_circle(sample_path):
    """1 次元格子では従来の 経度–高度 / 緯度–高度 に「2 点間の大円」が加わる。
    従来の向きの設定 (固定緯度はレイヤー、x 範囲のスライダー) は変わらない。"""
    at = _load_app(sample_path)
    at.selectbox(key="plot_mode_0").set_value("vsec")
    at.run()
    assert not at.exception and not at.error
    radio = at.radio(key="vsec_orient_vsec0")
    assert radio.options == ["経度–高度 (緯度を固定)", "緯度–高度 (経度を固定)",
                             "2 点間の大円に沿う (距離–高度、内挿)"]
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["x_dim"] == "lon" and cfg["section_path"] is None
    assert "lat" in cfg["layers"][0]["selection"]
    assert cfg["axis"]["x_lonlat_ticks"] is False
    assert any(w.key == "vsec_xrange_vsec0" for w in at.select_slider)

    at.radio(key="vsec_orient_vsec0").set_value("great_circle")
    at.run()
    assert not at.exception and not at.error
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["x_dim"] == "path" and cfg["section_path"]["kind"] == "great_circle"
    assert cfg["layers"][0]["selection"] == {}
    assert not any(w.key == "vsec_xrange_vsec0" for w in at.select_slider)


def test_curvilinear_section_path_session_roundtrip(curvilinear_sample_path, tmp_path,
                                                    monkeypatch):
    """大円断面の設定 (向き・端点・点の数・併記) がセッションの保存 → 復元で戻る。"""
    monkeypatch.setenv("CC_SESSION_DIRS", str(tmp_path))
    at = _load_app(curvilinear_sample_path)
    at.selectbox(key="plot_mode_0").set_value("vsec")
    at.run()
    at.radio(key="vsec_orient_vsec0").set_value("great_circle")
    at.run()
    at.number_input(key="vsec_gc_lon0_vsec0").set_value(120.5)
    at.number_input(key="vsec_gc_lat1_vsec0").set_value(41.0)
    at.checkbox(key="vsec_np_auto_vsec0").set_value(False)
    at.run()
    at.number_input(key="vsec_np_vsec0").set_value(90)
    at.checkbox(key="vsec_llticks_vsec0").set_value(False)
    at.run()
    assert not at.exception and not at.error
    at.text_input(key="_session_save_name").set_value("gc")
    at.run()
    _button(at, "_session_save_btn").set_value(True)
    at.run()
    assert not at.exception
    cfg_before = at.session_state["panel_cfg_0"]
    assert cfg_before["section_path"] == {"kind": "great_circle",
                                          "start": [120.5, cfg_before["section_path"]["start"][1]],
                                          "end": [cfg_before["section_path"]["end"][0], 41.0],
                                          "npoints": 90}
    assert cfg_before["axis"]["x_lonlat_ticks"] is False

    at2 = _load_app(curvilinear_sample_path)
    at2.selectbox(key="_session_restore_slot").set_value("gc")
    at2.run()
    _button(at2, "_session_restore_btn").set_value(True)
    at2.run()
    assert not at2.exception
    at2.run()
    assert not at2.exception and not at2.error
    cfg_after = at2.session_state["panel_cfg_0"]
    assert cfg_after == cfg_before


def test_terrain_mask_ui(curvilinear_sample_path, curvilinear_terrain_path):
    """地形マスクの UI (docs/section_extension_guide.md 5 節): 気圧座標では方法が 地上気圧 /
    高度の変数と地形高度 の 2 つ、変数の候補は単位が換算できるもの (ps [Pa]) が先頭、
    方法を切り替えると変数の選択は方法ごとに別 (zs)。図が描けて注記が出る。"""
    at = _load_app(curvilinear_sample_path)
    at.text_input(key="_new_file_path").set_value(curvilinear_terrain_path)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    at.selectbox(key="plot_mode_0").set_value("vsec")
    at.run()
    at.radio(key="vsec_orient_vsec0").set_value("great_circle")
    at.run()
    assert not at.exception and not at.error
    assert at.session_state["panel_cfg_0"]["terrain"]["show"] is False

    at.checkbox(key="vsec_ter_show_vsec0").set_value(True)
    at.run()
    assert not at.exception and not at.error
    assert at.selectbox(key="vsec_ter_method_vsec0").options == [
        "地上気圧の変数 (鉛直座標が気圧)", "高度の変数と地形高度の変数 (鉛直座標が気圧)"]
    var_sb = at.selectbox(key="vsec_ter_var_surface_pressure_vsec0")
    assert var_sb.options[0] == "ds1: ps [Pa]" and var_sb.value == "ds1: ps"
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["terrain"] == {"show": True, "method": "surface_pressure", "dataset_id": "ds1",
                              "variable": "ps", "height_dataset_id": None,
                              "height_variable": None, "color": "#7f7f7f"}
    assert any("地形マスク" in m.value and "地上気圧" in m.value for m in at.markdown)

    at.selectbox(key="vsec_ter_method_vsec0").set_value("height_field")
    at.run()
    assert not at.exception and not at.error
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["terrain"]["method"] == "height_field"
    assert (cfg["terrain"]["dataset_id"], cfg["terrain"]["variable"]) == ("ds1", "zs")
    assert (cfg["terrain"]["height_dataset_id"], cfg["terrain"]["height_variable"]) == ("ds0", "z")
    assert any("高度の変数と地形高度" in m.value for m in at.markdown)


def test_section_overlay_ui(curvilinear_sample_path):
    """地図の「断面の経路」(docs/section_extension_guide.md 6 節): 鉛直断面のパネルが無ければ
    caption だけ、あれば multiselect に出て、選ぶと map.section_paths に panel_id
    (= セッションのパネル ID) 付きで入り、2 パネルの図が描ける。断面パネルを地図に変えると
    参照は外れる。"""
    at = _load_app(curvilinear_sample_path)
    assert any("鉛直断面のパネルを追加" in c.value for c in at.caption)
    at.number_input(key="grid_ncols").set_value(2)
    at.run()
    _button(at, "add_panel").set_value(True)
    at.run()
    at.selectbox(key="plot_mode_1").set_value("vsec")
    at.run()
    at.radio(key="vsec_orient_vsec1").set_value("great_circle")
    at.run()
    assert not at.exception and not at.error
    _button(at, "_panel_sel_0").set_value(True)
    at.run()
    assert at.multiselect(key="secov_sel_map0").options == ["パネル 2"]
    at.multiselect(key="secov_sel_map0").set_value(["1"])
    at.run()
    assert not at.exception and not at.error
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["map"]["section_paths"] == [
        {"panel_id": "1", "color": "#d62728", "width": 1.5, "linestyle": "-",
         "end_labels": True, "labels": ["A", "B"], "label_fontsize": 10.0}]
    # 端点の文字は自由に変えられる (空欄はその端に文字を出さない)
    at.text_input(key="secov_lab0_map0_1").set_value("西")
    at.text_input(key="secov_lab1_map0_1").set_value("")
    at.run()
    assert not at.exception and not at.error
    assert at.session_state["panel_cfg_0"]["map"]["section_paths"][0]["labels"] == ["西", ""]

    # 断面パネルを地図モードに変えると候補が消え、参照も外れる
    _button(at, "_panel_sel_1").set_value(True)
    at.run()
    at.selectbox(key="plot_mode_1").set_value("map")
    at.run()
    _button(at, "_panel_sel_0").set_value(True)
    at.run()
    assert not at.exception and not at.error
    assert at.session_state["panel_cfg_0"]["map"]["section_paths"] == []


def test_coord_files_same_as_first_file_checkbox(curvilinear_bare_paths, curvilinear_terrain_path,
                                                 tmp_path):
    """2 つ目のファイル (経緯度の無い地表ファイル) の座標ファイル欄に「ds0 と同じ座標
    ファイルを使う」チェックが出て、入れると ds0 の FLON/FLAT が付き、経路断面の地形マスクに
    使える (ユーザー要望 2026-09-30)。1 つ目のファイルにはチェックは出ない。"""
    import xarray as xr

    bare_path, lonlat_path = curvilinear_bare_paths
    with xr.open_dataset(curvilinear_terrain_path) as ter:
        ter.drop_vars(["lon", "lat"]).to_netcdf(str(tmp_path / "terrain_bare.nc"))
    ter_bare = str(tmp_path / "terrain_bare.nc")
    at = _load_app(bare_path)
    assert not any(cb.key == "_coord_same_0" for cb in at.checkbox)
    at.text_input(key="_coord_lon_0").set_value(lonlat_path)
    at.run()
    _button(at, "_coord_apply_0").set_value(True)
    at.run()
    at.run()
    assert at.session_state["datasets"][0]["coord_paths"] == [lonlat_path]

    at.text_input(key="_new_file_path").set_value(ter_bare)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    same = at.checkbox(key="_coord_same_1")
    assert same.value is False
    same.set_value(True)
    at.run()
    at.run()
    assert not at.exception and not at.error
    assert at.session_state["datasets"][1]["coord_paths"] == [lonlat_path]
    assert at.text_input(key="_coord_lon_1").value == lonlat_path
    assert at.checkbox(key="_coord_same_1").value is True

    # 経路断面 + 地上気圧の地形マスク (2 つ目のファイルの経緯度が要る)
    at.selectbox(key="plot_mode_0").set_value("vsec")
    at.run()
    at.radio(key="vsec_orient_vsec0").set_value("great_circle")
    at.run()
    at.checkbox(key="vsec_ter_show_vsec0").set_value(True)
    at.run()
    assert not at.exception and not at.error
    cfg = at.session_state["panel_cfg_0"]
    assert cfg["terrain"]["show"] and cfg["terrain"]["variable"] == "ps"
    assert any("地形マスク" in m.value for m in at.markdown)


# --- 複数ファイルの時間結合 (docs/multifile_glob_plan.md Step 3) ---
# データは conftest の multifile_sample_dir (sample_atmos.nc を時刻ごとに 8 ファイルへ分割)

def _multifile_spec(multifile_sample_dir):
    import os as _os
    return _os.path.join(multifile_sample_dir, "sample_atmos_*.nc")


def test_multifile_glob_add_and_file_info(multifile_sample_dir):
    """パス欄にワイルドカードを書いて「追加」: エントリの path はパターンのまま保存され、
    一覧に「(8 ファイル)」、ファイル情報に結合したファイルの範囲と一覧が出て、
    地図モードが 8 時刻ぶん開く。再現スクリプトは open_mfdataset を使う。"""
    spec = _multifile_spec(multifile_sample_dir)
    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    at.text_input(key="_new_file_path").set_value(spec)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    assert not at.error, [e.value for e in at.error]
    assert at.session_state["datasets"] == [{"id": "ds0", "path": spec}]
    assert any("(8 ファイル)" in m.value for m in at.markdown)
    assert any("8 ファイルを結合" in c.value
               and "sample_atmos_2024010100.nc 〜 sample_atmos_2024010218.nc" in c.value
               for c in at.caption)
    listing = [c.value for c in at.code if "sample_atmos_2024010112.nc" in c.value]
    assert listing and listing[0].count("\n") == 7
    assert "水平断面図" in at.selectbox(key="plot_mode_0").options
    # 時刻送りが 8 時刻ぶん (結合された time 軸) 動く
    at.session_state["sel_map0_time"] = 7
    at.run()
    assert not at.exception
    assert not at.error, [e.value for e in at.error]
    scripts = [c.value for c in at.code if "xr.open_mfdataset(" in c.value]
    assert scripts and "needs dask" in scripts[0]
    assert not any("xr.open_dataset(" in c.value for c in at.code)


def test_multifile_glob_no_match_is_rejected(multifile_sample_dir):
    """一致 0 件のワイルドカードは「追加」で弾かれ (エントリは増えない)、
    セッション復元で注入されたときは読み込み時に弾かれる。"""
    import os as _os
    bad = _os.path.join(multifile_sample_dir, "nothing_*.nc")
    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    at.text_input(key="_new_file_path").set_value(bad)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    assert at.error and "パターンに一致するファイルがありません" in at.error[0].value
    assert at.session_state["datasets"] == []  # AppTest の session_state に .get は無い
    # セッション復元をシミュレート
    at.session_state["datasets"] = [{"id": "ds0", "path": bad}]
    at.run()
    assert not at.exception
    assert at.error and "パターンに一致するファイルがありません" in at.error[0].value


def test_multifile_list_file_add(multifile_sample_dir, tmp_path):
    """一覧テキスト (.lst、1 行 1 絶対パス、行内ワイルドカード可) を欄に書いて「追加」できる。
    相対パスの行があれば行番号つきで弾かれる。"""
    import os as _os
    files = sorted(_os.listdir(multifile_sample_dir))
    lst = tmp_path / "files.lst"
    lst.write_text("# 3 時刻ぶん\n"
                   f"{_os.path.join(multifile_sample_dir, files[1])}\n"
                   f"{_os.path.join(multifile_sample_dir, '*_2024010112.nc')}\n"
                   f"{_os.path.join(multifile_sample_dir, files[0])}\n", encoding="utf-8")
    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    at.text_input(key="_new_file_path").set_value(str(lst))
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    assert not at.error, [e.value for e in at.error]
    assert at.session_state["datasets"][0]["path"] == str(lst)
    assert any("(3 ファイル)" in m.value for m in at.markdown)
    scripts = [c.value for c in at.code if "_files_ds0 = [" in c.value]
    assert scripts and scripts[0].count("sample_atmos_") == 3
    # 相対パスの行
    bad = tmp_path / "rel.lst"
    bad.write_text(f"{_os.path.join(multifile_sample_dir, files[0])}\n{files[1]}\n",
                   encoding="utf-8")
    at.text_input(key="_new_file_path").set_value(str(bad))
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    assert at.error and "rel.lst:2: relative path is not allowed" in at.error[0].value
    assert len(at.session_state["datasets"]) == 1


def test_multifile_glob_allowed_dirs(sample_path, multifile_sample_dir, monkeypatch):
    """許可ディレクトリ運用: 展開後のファイルが許可外に出るワイルドカードは「追加」でも
    注入でも弾く。許可内のワイルドカードは通り、ブラウザの「このフォルダの *.nc をすべて」
    ボタンがパターンを欄に入れる。"""
    import os as _os
    monkeypatch.setenv("CC_ALLOWED_DIRS", multifile_sample_dir)
    outside = _os.path.join(_os.path.dirname(sample_path), "*.nc")
    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    at.text_input(key="_new_file_path").set_value(outside)
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    assert at.error and "許可ディレクトリの外" in at.error[0].value
    assert at.session_state["datasets"] == []  # AppTest の session_state に .get は無い
    # 注入
    at.session_state["datasets"] = [{"id": "ds0", "path": outside}]
    at.run()
    assert not at.exception
    assert at.error and "許可ディレクトリの外" in at.error[0].value
    at.session_state["datasets"] = []
    at.run()
    # ブラウザのボタン → 欄に {dir}/*.nc → 追加できる
    _button(at, "_browse_allnc").set_value(True)
    at.run()
    at.run()
    assert at.session_state["_new_file_path"] == _os.path.join(multifile_sample_dir, "*.nc")
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    assert not at.error, [e.value for e in at.error]
    assert at.session_state["datasets"][0]["path"] == _os.path.join(multifile_sample_dir, "*.nc")
    assert any("(8 ファイル)" in m.value for m in at.markdown)
    # 座標ファイルの欄のブラウザにはこのボタンは出ない
    keys = {b.key for b in at.get("button")}
    assert not any(k.startswith("_coordbrowse_") and k.endswith("_allnc") for k in keys)


def test_multifile_list_file_from_allowed_dir_browser(multifile_sample_dir, tmp_path, monkeypatch):
    """許可ディレクトリのブラウザは一覧テキスト (.lst) も一覧し、選ぶと欄に入って「追加」できる
    (ユーザー要望 2026-10-21。.txt は一覧扱いせず並べもしない)。許可ディレクトリが 2 つ (一覧の置き場とデータ)
    でも、一覧の各行が許可内なら通る。座標ファイルの欄のブラウザには .lst を出さない。"""
    import os as _os
    files = sorted(_os.listdir(multifile_sample_dir))
    lst_dir = tmp_path / "lists"
    lst_dir.mkdir()
    (lst_dir / "jan.lst").write_text(
        "\n".join(_os.path.join(multifile_sample_dir, f) for f in files[:2]) + "\n",
        encoding="utf-8")
    (lst_dir / "notes.txt").write_text("not a list\n", encoding="utf-8")
    monkeypatch.setenv("CC_ALLOWED_DIRS", f"{lst_dir}:{multifile_sample_dir}")
    at = AppTest.from_file(_APP_PATH, default_timeout=60)
    at.run()
    keys = {b.key for b in at.get("button")}
    assert "_browse_file_jan.lst" in keys
    assert "_browse_file_notes.txt" not in keys
    _button(at, "_browse_file_jan.lst").set_value(True)
    at.run()
    at.run()
    assert at.session_state["_new_file_path"] == str(lst_dir / "jan.lst")
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    assert not at.error, [e.value for e in at.error]
    assert at.session_state["datasets"][0]["path"] == str(lst_dir / "jan.lst")
    assert any("(2 ファイル)" in m.value for m in at.markdown)


def test_session_name_json_suffix_is_stripped(sample_path, tmp_path):
    """「名前」欄に `test.json` と書いても `test.json.json` にはならず `test.json` に保存され、
    由来バナー・上書きの選択肢・欄の下の表示が同じ名前 `test` を指す
    (リモート運用での報告 2026-10-21)。既存の `old.json.json` は従来どおり `old.json` として
    一覧に出て上書きできる。"""
    import os as _os
    from climcanvas.ui.state_io import normalize_session_name
    assert normalize_session_name("  test.json ") == "test"
    assert normalize_session_name("test.JSON") == "test"
    assert normalize_session_name("test") == "test"
    assert normalize_session_name("a.json.json") == "a.json"   # 1 つだけ外す
    assert normalize_session_name(".json") == ""
    session_dir = _os.environ["CC_SESSION_DIRS"].split(":")[0]
    _os.makedirs(session_dir, exist_ok=True)
    with open(_os.path.join(session_dir, "old.json.json"), "w", encoding="utf-8") as f:
        f.write("{}")
    at = _load_app(sample_path)
    at.text_input(key="_session_save_name").set_value("test.json")
    at.run()
    assert any(c.value.endswith("test.json") and "保存されるファイル" in c.value
               for c in at.caption)
    _button(at, "_session_save_btn").set_value(True)
    at.run()
    assert not at.exception and not at.error, [e.value for e in at.error]
    assert _os.path.isfile(_os.path.join(session_dir, "test.json"))
    assert not _os.path.exists(_os.path.join(session_dir, "test.json.json"))
    assert at.session_state["_session_provenance"] == {"kind": "slot", "name": "test"}
    assert at.session_state["_session_overwrite_slot"] == "test"
    assert any("『test』" in m.value for m in at.markdown)
    # 既存の二重拡張子のスロットは stem のまま一覧に出て、上書きも同じファイルに向かう
    assert "old.json" in at.selectbox(key="_session_overwrite_slot").options
    at.selectbox(key="_session_overwrite_slot").set_value("old.json")
    at.run()
    _button(at, "_session_overwrite_btn").set_value(True)
    at.run()
    assert not at.exception and not at.error, [e.value for e in at.error]
    assert _os.path.getsize(_os.path.join(session_dir, "old.json.json")) > 2


def test_session_subdir_browser_save_and_restore(sample_path, tmp_path, monkeypatch):
    """セッションの保存先・復元元は session_dirs のルートから 📂 で下の階層へ辿れる (2026-10-26 要望。
    netCDF の許可ディレクトリブラウザと同じ流儀)。サブディレクトリに保存 → 復元側も同じ階層を辿ると
    一覧に出る → 復元すると保存側の現在地がそのディレクトリになる。ドット始まりのディレクトリは出ない、
    ルートでは「上へ」は出ない、ルートの外を指す現在地 (注入) はルートに戻る。"""
    root = tmp_path / "sessions"
    (root / "proj" / "sub").mkdir(parents=True)
    (root / ".hidden").mkdir()
    monkeypatch.setenv("CC_SESSION_DIRS", str(root))
    at = _load_app(sample_path)
    keys = {b.key for b in at.get("button")}
    assert "_sessdir_save_dir_proj" in keys and "_sessdir_restore_dir_proj" in keys
    assert "_sessdir_save_dir_.hidden" not in keys
    assert "_sessdir_save_up" not in keys and "_sessdir_restore_up" not in keys
    _button(at, "_sessdir_save_dir_proj").set_value(True)
    at.run()
    _button(at, "_sessdir_save_dir_sub").set_value(True)
    at.run()
    assert not at.exception
    assert at.session_state["_sessdir_save_cur"] == str(root / "proj" / "sub")
    assert any("proj" in c.value and "sub" in c.value for c in at.caption)
    assert any("sessions/proj/sub" in m.value and "保存先" in m.value for m in at.markdown)
    assert all(w.key != "_session_save_dir" for w in at.selectbox)   # ルート 1 つなら selectbox なし
    at.text_input(key="_session_save_name").set_value("deep")
    at.run()
    _button(at, "_session_save_btn").set_value(True)
    at.run()
    assert not at.exception and not at.error, [e.value for e in at.error]
    assert (root / "proj" / "sub" / "deep.json").is_file()
    # 保存後も現在地はそのサブディレクトリのまま (pending 経由) で、上書き候補に自動選択
    assert at.session_state["_sessdir_save_cur"] == str(root / "proj" / "sub")
    assert at.session_state["_session_overwrite_slot"] == "deep"
    _button(at, "_sessdir_save_up").set_value(True)
    at.run()
    assert at.session_state["_sessdir_save_cur"] == str(root / "proj")
    # ルートの外を指す現在地はルートに戻す
    at.session_state["_sessdir_save_cur"] = str(tmp_path / "outside")
    at.run()
    assert not at.exception
    assert at.session_state["_sessdir_save_cur"] == str(root)
    # 復元側: ルート直下にセッションは無く、proj/sub まで辿ると一覧に出る
    at2 = _load_app(sample_path)
    assert all(w.key != "_session_restore_slot" for w in at2.selectbox)
    _button(at2, "_sessdir_restore_dir_proj").set_value(True)
    at2.run()
    _button(at2, "_sessdir_restore_dir_sub").set_value(True)
    at2.run()
    assert at2.selectbox(key="_session_restore_slot").options == ["deep"]
    _button(at2, "_session_restore_btn").set_value(True)
    at2.run()
    assert not at2.exception
    at2.run()
    assert not at2.exception and not at2.error
    assert at2.session_state["_sessdir_save_cur"] == str(root / "proj" / "sub")
    assert at2.session_state["_session_overwrite_slot"] == "deep"
    assert at2.session_state["_session_provenance"] == {"kind": "slot", "name": "deep"}


def test_session_subdir_create(sample_path, tmp_path, monkeypatch):
    """保存側の「新しいサブディレクトリ」: 現在地の直下に作って現在地をそこへ移し、保存はそこに書かれる。
    パス区切り・`..`・ドット始まりは拒んでエラーを出し、何も作らない。ルートが未作成でも作れる。"""
    root = tmp_path / "sessions"          # 未作成
    monkeypatch.setenv("CC_SESSION_DIRS", str(root))
    at = _load_app(sample_path)
    at.text_input(key="_sessdir_save_mkdir_name").set_value(" exp2026 ")
    at.run()
    _button(at, "_sessdir_save_mkdir_btn").set_value(True)
    at.run()
    assert not at.exception and not at.error, [e.value for e in at.error]
    assert (root / "exp2026").is_dir()
    assert at.session_state["_sessdir_save_cur"] == str(root / "exp2026")
    for bad in ("../x", "a/b", ".hidden", ".."):
        at.text_input(key="_sessdir_save_mkdir_name").set_value(bad)
        at.run()
        _button(at, "_sessdir_save_mkdir_btn").set_value(True)
        at.run()
        assert not at.exception
        assert at.error and "サブディレクトリ名" in at.error[0].value, bad
        assert at.session_state["_sessdir_save_cur"] == str(root / "exp2026")
    assert not (tmp_path / "x").exists() and not (root / "a").exists()
    assert not (root / "exp2026" / ".hidden").exists()
    at.text_input(key="_session_save_name").set_value("s1")
    at.run()
    _button(at, "_session_save_btn").set_value(True)
    at.run()
    assert not at.exception and not at.error, [e.value for e in at.error]
    assert (root / "exp2026" / "s1.json").is_file()


def test_session_dir_guard_rejects_outside(tmp_path, monkeypatch):
    """保存・復元・サブディレクトリ作成は session_dirs の配下以外のディレクトリを拒む (選択中の
    ディレクトリは session_state 経由なので、設定の書き換え・注入で外を指しうる)。配下判定
    (root_of) は realpath で比べ、ルートの外を指す symlink と隠しディレクトリは一覧 (list_subdirs)
    に出ない。"""
    import pytest
    from climcanvas.ui.data_access import list_subdirs, root_of
    from climcanvas.ui.state_io import (_load_session_from_disk, _make_session_subdir,
                                        _save_session_to_disk)
    root = tmp_path / "sessions"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.setenv("CC_SESSION_DIRS", str(root))
    with pytest.raises(ValueError):
        _save_session_to_disk(str(outside), "x")
    with pytest.raises(ValueError):
        _load_session_from_disk(str(outside), "x")
    with pytest.raises(ValueError):
        _make_session_subdir(str(outside), "y")
    assert not (outside / "y").exists()
    assert root_of(str(root / "a" / "b"), [str(outside), str(root)]) == str(root)
    assert root_of(str(root), [str(root)]) == str(root)
    assert root_of(str(outside / "a"), [str(root)]) is None
    assert root_of(str(root), []) is None
    (root / "in").mkdir()
    (root / ".hid").mkdir()
    (root / "esc").symlink_to(outside, target_is_directory=True)
    (root / "file.json").write_text("{}", encoding="utf-8")
    assert list_subdirs(str(root)) == ["in"]
    assert list_subdirs(str(root / "nope")) == []


# --- 公開デモ運用 (CC_MODE=demo、docs/public_demo_plan.md Step 1) ---
# サンプルだけ開ける・サーバー側の保存と起動時プリセットが消える・バナーが出る・出力の上限。
# 最初の画面の簡略化 (2026-12-10、同「最初の画面の簡略化」): セッション復元が丸ごと無い・見出しは
# 「データの読み込み」・許可ディレクトリのファイル一覧は expander に隠さずそのまま出る

def test_demo_mode_hides_server_side_saving_and_shows_banner(sample_path, tmp_path, monkeypatch):
    import os as _os
    monkeypatch.setenv("CC_MODE", "demo")
    monkeypatch.setenv("CC_ALLOWED_DIRS", _os.path.dirname(sample_path))
    at = _load_app(sample_path)
    # バナー (メインエリア)
    assert any("公開デモ" in i.value and "install.html" in i.value for i in at.info)
    # サーバー側のセッション保存・復元と起動時プリセットのボタンが無い
    keys = {b.key for b in at.get("button")}
    for k in ("_session_save_btn", "_session_overwrite_btn", "_session_restore_btn",
              "save_startup_preset", "delete_startup_preset"):
        assert k not in keys, k
    # セッション復元は expander ごと無い (アップロードも無い)。見出しは「データの読み込み」
    assert not any("セッション復元" in e.label for e in at.expander)
    assert not any(u.key == "cfg_upload" for u in at.get("file_uploader"))
    headers = [h.value for h in at.header]
    assert "データの読み込み" in headers and "データ・セッション読み込み" not in headers
    # 保存側の caption は「このデモでは復元できません」(復元へ誘導しない)
    assert any("このデモでは復元できません" in c.value for c in at.caption)
    # 許可ディレクトリ (サンプル) のファイル一覧は expander に隠さずそのまま出る。許可ディレクトリの
    # caption・現在地の行・ワイルドカードのボタンは出ない。クリックでパス欄に入る
    assert not any("許可ディレクトリから選ぶ" in e.label for e in at.expander)
    assert not any("許可されているディレクトリ" in c.value for c in at.caption)
    assert not any("現在地" in m.value for m in at.sidebar.markdown)
    assert "_browse_allnc" not in keys
    _sample_name = _os.path.basename(sample_path)
    assert f"_browse_file_{_sample_name}" in keys
    at.text_input(key="_new_file_path").set_value("")
    at.run()
    _button(at, f"_browse_file_{_sample_name}").set_value(True)
    at.run()
    assert not at.exception
    assert at.session_state["_new_file_path"] == _os.path.join(_os.path.dirname(sample_path), _sample_name)
    # 手元 PC とのやり取り (セッションのダウンロード) は残る。download_button は AppTest の
    # 要素ツリーに専用クラスが無く UnknownElement (type だけ) として入るので type で探す
    assert any(getattr(e, "type", None) == "download_button" for e in at.sidebar), \
        "セッションのダウンロードボタンが無い"
    # 許可ディレクトリ (サンプル) の外は開けない
    outside = tmp_path / "outside.nc"
    outside.write_bytes(b"")
    at.text_input(key="_new_file_path").set_value(str(outside))
    at.run()
    _button(at, "add_file").set_value(True)
    at.run()
    assert any("許可ディレクトリの外" in e.value for e in at.error)


def test_demo_mode_caps_output_dpi(sample_path, monkeypatch):
    import os as _os
    monkeypatch.setenv("CC_MODE", "demo")
    monkeypatch.setenv("CC_ALLOWED_DIRS", _os.path.dirname(sample_path))
    at = _load_app(sample_path)
    at.selectbox(key="png_dpi").set_value(600)
    at.run()
    assert not at.exception
    assert any("300 dpi" in c.value for c in at.caption), "dpi の上限の注記が出ない"


def test_local_mode_has_no_demo_banner_or_cap(sample_path):
    at = _load_app(sample_path)
    at.selectbox(key="png_dpi").set_value(600)
    at.run()
    assert not any("公開デモ" in i.value for i in at.info)
    assert not any("300 dpi" in c.value for c in at.caption)
    keys = {b.key for b in at.get("button")}
    assert {"_session_save_btn", "save_startup_preset"} <= keys
    # セッション復元 (expander + アップロード) と見出し「データ・セッション読み込み」は local のまま
    assert any("セッション復元" in e.label for e in at.expander)
    assert any(u.key == "cfg_upload" for u in at.get("file_uploader"))
    assert "データ・セッション読み込み" in [h.value for h in at.header]


def test_demo_entry_point_runs_real_app(monkeypatch):
    """demo/app.py (ラッパー) が環境変数を設定して本体を実行し、サンプルだけが開ける。

    ラッパーは os.environ を書き換えるので、monkeypatch で元の値を記録して後片付けする
    (conftest が CC_MODE="" / CC_ALLOWED_DIRS="" を全テストの前提にしている)。
    """
    import os as _os
    root = Path(__file__).resolve().parents[1]
    for name in ("CC_MODE", "CC_ALLOWED_DIRS"):
        monkeypatch.setenv(name, "")
    for name in ("CC_SESSION_DIRS", "CLIMCANVAS_PRESET_PATH", "CC_LANG"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(root)
    at = AppTest.from_file(str(root / "demo" / "app.py"), default_timeout=120)
    at.run()
    assert not at.exception
    assert _os.environ["CC_MODE"] == "demo"
    demo_dir = root / "data" / "demo"
    assert _os.environ["CC_ALLOWED_DIRS"] == str(demo_dir)
    # 公開デモは英語から始める (CC_LANG=en)。バナーも英語
    assert _os.environ["CC_LANG"] == "en"
    assert at.session_state["ui_lang"] == "en"
    assert any("This is a public demo" in i.value for i in at.info)
    # 最初の画面 (英語): 見出し「Load data」、案内は「サンプルを選んで Add」、セッション復元は無い
    assert "Load data" in [h.value for h in at.header]
    assert any("Choose a sample file" in i.value for i in at.info)
    assert not at.expander
    # タイトル下の一行は公開デモ専用の長い版 (検索エンジンの説明文に拾われる前提。版も入る)
    assert any("Public demo (ver " in c.value and "climate" in c.value and "MP4 / GIF" in c.value
               for c in at.caption)
    # デモが開けるのは data/demo の 2 ファイルだけ (ラッパーが生成する)
    assert sorted(p.name for p in demo_dir.glob("*.nc")) == ["sample_1d_time.nc", "sample_atmos.nc"]
    # データ未読み込みの最初の画面には見本の図 (demo/example_figure.png、ギャラリーの写し) と
    # ギャラリーへのリンクが出る (検索エンジンとプレビュー画像が読む画面)
    assert (root / "demo" / "example_figure.png").is_file()
    imgs = at.get("imgs")
    assert len(imgs) == 1 and "JRA-3Q" in imgs[0].proto.imgs[0].caption
    assert any("gallery.html" in m.value for m in at.markdown)
    # 2 つのサンプルがボタンで並ぶ (expander なし)。既定のパス欄が sample_atmos.nc を指し、
    # そのまま「追加」で開ける
    keys = {b.key for b in at.get("button")}
    assert {"_browse_file_sample_atmos.nc", "_browse_file_sample_1d_time.nc"} <= keys
    sample = demo_dir / "sample_atmos.nc"
    assert at.session_state["_new_file_path"] == str(sample)
    _button(at, "add_file").set_value(True)
    at.run()
    assert not at.exception
    assert not at.error
    assert at.session_state["datasets"][0]["path"] == str(sample)


def test_ibtracs_like_dataset_map_mode(ibtracs_like_path):
    """IBTrACS 本物の構造 (featureType = trajectory、2 次元の補助座標 lat/lon/time、
    文字列変数 basin) で地図モードが落ちずに開き、トラックの既定が統合位置 lon/lat になる。

    回帰 (2026-12-01): lat(storm, date_time) を curvilinear 格子と誤判定 → 文字列の
    basin が既定の fill レイヤーの変数に選ばれ ``float(b'WP')`` で落ちた。
    時間断面は 2 次元の時刻座標では軸が作れないので選択肢に出さない。
    """
    at = _load_app(ibtracs_like_path)
    assert not at.exception
    assert not at.error
    assert at.session_state["plot_mode_0"] == "map"
    # 時刻役割 time(storm, date_time) は次元ではないので時間断面モードは出ない
    assert "時間断面図" not in at.selectbox(key="plot_mode_0").options
    # 既定の fill レイヤーには描ける変数が無い (警告だけで例外にならず、文字列変数 basin が
    # 選ばれることもない。変数の無いレイヤーは panel_cfg から落ちる)
    assert all(l.get("var") != "basin" for l in at.session_state["panel_cfg_0"]["layers"])

    at.selectbox(key="kind_map0_0").set_value("track")
    at.run()
    assert not at.exception
    assert not at.error
    # standard_name 付きの統合位置が既定 (ファイル順で前にある usa_lon/usa_lat ではなく)
    assert at.selectbox(key="tr_lon_map0_0").value == "lon"
    assert at.selectbox(key="tr_lat_map0_0").value == "lat"
    assert "usa_lon" in at.selectbox(key="tr_lon_map0_0").options
    layer = at.session_state["panel_cfg_0"]["layers"][0]
    assert layer["kind"] == "track" and layer["lon_var"] == "lon" and layer["lat_var"] == "lat"

    # 地点散布 (map_scatter) も数値変数だけが対象になり落ちない
    at.selectbox(key="kind_map0_0").set_value("map_scatter")
    at.run()
    assert not at.exception
    layers = at.session_state["panel_cfg_0"]["layers"]
    assert layers and layers[0]["kind"] == "map_scatter"
    assert all(l.get("var") != "basin" for l in layers)


def test_ibtracs_like_track_threshold(ibtracs_like_path):
    """IBTrACS 風データでトラックの閾値条件 (wind 80 kt 以上、60 kt 未満になる手前まで) を
    設定しても例外なく描ける。lat / lon が座標でも条件の変数に選べる。"""
    at = _load_app(ibtracs_like_path)
    at.selectbox(key="kind_map0_0").set_value("track")
    at.run()
    at.radio(key="tr_how_map0_0").set_value("all")
    at.run()
    names = [o.split(" — ")[0] for o in at.selectbox(key="tr_thvar_map0_0").options]
    assert "wind" in names and "lat" in names and "basin" not in names
    at.selectbox(key="tr_thvar_map0_0").set_value("wind")
    at.run()
    at.number_input(key="tr_thval_map0_0").set_value(80.0)
    at.radio(key="tr_thend_map0_0").set_value("until_fail")
    at.run()
    at.checkbox(key="tr_thend_on_map0_0").set_value(True)
    at.run()
    at.number_input(key="tr_thendval_map0_0").set_value(60.0)
    at.run()
    assert not at.exception
    assert not at.error
    layer = at.session_state["panel_cfg_0"]["layers"][0]
    assert layer["threshold"] == {"variable": "wind", "op": "ge", "value": 80.0,
                                  "end": "until_fail", "end_value": 60.0}
    assert any("4 本" in c.value for c in at.caption)


def test_ibtracs_like_track_storm_pick(ibtracs_like_path):
    """IBTrACS 風データ (ストーム名の変数なし) でも候補から個別に選べ、ラベルは index と発生日。"""
    at = _load_app(ibtracs_like_path)
    at.selectbox(key="kind_map0_0").set_value("track")
    at.run()
    at.checkbox(key="tr_pick_on_map0_0").set_value(True)
    at.run()
    assert not at.exception
    ms = at.multiselect(key="tr_pick_map0_0")
    assert len(ms.options) >= 1
    # 名前の変数が無いのでラベルは「index (発生日)」。set_value は生の値 (index)
    first = int(ms.options[0].split(" ")[0].rstrip(":"))
    assert "(" in ms.options[0] and ":" not in ms.options[0]
    ms.set_value([first])
    at.run()
    assert not at.exception
    assert not at.error
    assert at.session_state["panel_cfg_0"]["layers"][0]["storm_pick"] == [first]
    assert any("1 本" in c.value for c in at.caption)


def test_track_legend_in_map_mode(track_sample_path):
    """トラックの凡例 (ストーム名) を on にしても地図モードが落ちず、凡例の設定 expander は
    on のときだけ出る。座標指定の位置も落ちない (docs/track_legend_plan.md)。"""
    at = _load_app(track_sample_path)
    at.selectbox(key="kind_map0_0").set_value("track")
    at.run()
    assert not at.exception
    assert not [c for c in at.checkbox if c.key == "legend_show_map0"]
    at.checkbox(key="tr_leg_map0_0").set_value(True)
    at.run()
    assert not at.exception
    assert not at.error
    assert at.checkbox(key="legend_show_map0").value is True
    at.selectbox(key="tr_cycle_map0_0").set_value("tab20")
    at.checkbox(key="legend_xy_map0").set_value(True)
    at.run()
    assert not at.exception
    assert not at.error
    legend = at.session_state["panel_cfg_0"]["legend"]
    assert legend["x"] == 1.02 and legend["y"] == 0.0
    assert at.session_state["panel_cfg_0"]["layers"][0]["style"]["color_cycle"] == "tab20"
