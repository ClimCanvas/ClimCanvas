# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""右上メニュー「About」の中身 — 版と、フィードバック・バグ報告の入口。

docs/feedback_channels_plan.md 4.2 節。メニューのうち About だけを使う (Get help /
Report a bug は出さない)。リンクを開くだけで、アプリからは何も送信しない。

フォームの URL は `.github/ISSUE_TEMPLATE/config.yml` と同じもの
(tests/test_issue_templates.py が一致を検査)。
"""

from urllib.parse import quote

import streamlit as st
from streamlit.errors import StreamlitAPIException

from climcanvas import __version__
from climcanvas.ui.i18n import current_lang, t

# Google フォーム (climcanvas@gmail.com 所有)。ja 以外の UI 言語は英語版へ
FEEDBACK_FORMS = {
    "ja": "https://docs.google.com/forms/d/e/1FAIpQLSe-zXza-DXr8eGdOIgLKBH98luuLQdCooD6fcjCO3fA3gvuKw/viewform",
    "en": "https://docs.google.com/forms/d/e/1FAIpQLSc-tnfYzsqcctESephPCJqbht_TQRl6TPw8NE7sgkmlcAZ68w/viewform",
}
# 版の質問の entry 番号 (英語版を日本語版のコピーで作ったので両版で同じ)。
# 版の質問を作り直すと番号が変わり、版が事前入力されなくなる
FEEDBACK_VERSION_ENTRY = "entry.2010447076"
REPO_URL = "https://github.com/ClimCanvas/ClimCanvas"
SITE_URL = "https://www.atmos.rcast.u-tokyo.ac.jp/climcanvas/"   # 公式サイト (日本語。マニュアル・FAQ。CITATION.cff の url と同じ)
SITE_URL_EN = SITE_URL + "en/"                                   # 英語版 (README・Issue フォームの前書きが指す。2026-10-03)
# UI 言語 → サイトの言語ディレクトリ。サイト側の言語コードは中国語だけ zh (UI は zh_CN)。無い言語は英語版へ
# (韓国語版・中国語版のサイトは 2026-10-15、スペイン語版は 2026-12-04 に追加)
SITE_LANG_DIRS = {"ja": "", "en": "en/", "ko": "ko/", "zh_CN": "zh/", "es": "es/"}
# Issue フォーム (bug.yml / feature.yml) の版の欄の id。選択画面 (issues/new/choose) は
# クエリを選んだフォームに引き継がない (2026-09-27 に公開側で確認) ので、テンプレートを
# 直接指定した URL を種別ごとに出す
ISSUE_VERSION_FIELD = "version"
ISSUE_TEMPLATES = {"bug": "bug.yml", "feature": "feature.yml"}


def display_version(version: str = __version__) -> str:
    """表示用の版。`__version__` はリリースタグから v を外した文字列 (1.00 / 1.00.1) なのでそのまま。
    旧形式 (0.98.0) の末尾のパッチ .0 だけ落とす (0.90.1 等はそのまま)。"""
    return version.removesuffix(".0")


def feedback_form_url(lang: str, version: str) -> str:
    base = FEEDBACK_FORMS.get(lang, FEEDBACK_FORMS["en"])
    return f"{base}?usp=pp_url&{FEEDBACK_VERSION_ENTRY}={quote(version)}"


def new_issue_url(version: str, template: str = "bug.yml") -> str:
    return f"{REPO_URL}/issues/new?template={template}&{ISSUE_VERSION_FIELD}={quote(version)}"


def site_url(lang: str) -> str:
    """UI 言語に応じた公式サイトの URL (ja → 日本語版、en / ko / zh_CN / es → その言語版、それ以外 → 英語版)。"""
    return SITE_URL + SITE_LANG_DIRS.get(lang, "en/")


def install_url(lang: str) -> str:
    """UI 言語に応じたサイトのインストールページ (公開デモのバナーが指す。docs/public_demo_plan.md)。"""
    return site_url(lang) + "install.html"


def site_label(lang: str) -> str:
    """About に表示するサイトのリンク文字列 (scheme と末尾の / を除いた URL)。"""
    return site_url(lang).removeprefix("https://").rstrip("/")


def about_markdown() -> str:
    ver = display_version()
    return "\n".join([
        "**ClimCanvas** — " + t("netCDF 大気・海洋データ可視化 — ver {ver}", ver=ver),
        "",
        "- " + t("ご意見・ご要望 (GitHub アカウント不要): [Google フォーム]({url})",
                 url=feedback_form_url(current_lang(), ver)),
        "- " + t("バグ報告・機能の要望 (GitHub Issues): [バグ報告]({bug_url}) / [機能の要望]({feature_url})",
                 bug_url=new_issue_url(ver, ISSUE_TEMPLATES["bug"]),
                 feature_url=new_issue_url(ver, ISSUE_TEMPLATES["feature"])),
        "- " + t("Web サイト (マニュアル・FAQ): [{label}]({url})",
                 label=site_label(current_lang()), url=site_url(current_lang())),
        "- " + t("ライセンス: [{license}]({url})", license="AGPL-3.0-only",
                 url=f"{REPO_URL}/blob/main/LICENSE"),
    ])


def set_about_menu() -> None:
    """UI 言語が決まった後に呼び、About の中身をその言語で設定する。

    `st.set_page_config` の 2 回目の呼び出しは Streamlit 1.46 以降でだけ許される
    (それ以前は例外)。古い版では About を出さずに進む。
    """
    try:
        st.set_page_config(menu_items={"About": about_markdown()})
    except StreamlitAPIException:
        pass
