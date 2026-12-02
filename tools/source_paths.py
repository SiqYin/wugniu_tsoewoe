# -*- coding: utf-8 -*-
"""source_paths.py —— 詞庫來源路徑的唯一解析入口。

背景（2026-12-02 排查）
---------------------------------------------------------------
`build_lexicon.py` 與 `build_readings.py` 原本把吳語詞庫路徑寫死在
    D:\\Wu\\Chrome\\wugniu_suwu-main\\wugniu_suwu-main
該目錄於 **2026-11-30 23:38:44** 被移入資源回收筒（同批還有 wugniu_lumozy），
而讀檔函式在檔案不存在時只往 stderr 打一行 `(missing) …` 就回傳空清單，
於是：
    · lexicon.json 由 32486 詞塌成 1067 詞（只剩常見實詞＋單字）
    · words.json   由 19491 詞塌成 24 詞（且這一步早在 2026-11-07 就已發生，
      因為 wugniu_suwu_romazy.dict.yaml 當時已不在路徑上）
整條鏈路仍然「成功」退出，資料卻靜默殘缺。

本模組的職責
---------------------------------------------------------------
1. 按固定優先序解析來源目錄，並在找不到時 **直接 SystemExit**，
   不再容許靜默產出殘缺資料。
2. 來源優先序：
     ① 環境變數 WUGNIU_SUWU_SRC（臨時指向別的目錄）
     ② 倉庫內 refs/wuphin/（隨 git 版本化，永久可用）
     ③ 舊外部路徑（僅作相容，已失效也無妨）
3. 單字詞庫（wuphin.*.dict.yaml）與詞組碼表（wugniu_suwu_romazy.dict.yaml）
   分開校驗，缺失時報錯文字明確指出缺哪一個檔。
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: 倉庫內隨版本控管的詞庫快照（首選，離線可重建）
VENDOR_DIR = os.path.join(ROOT, "refs", "wuphin")

#: 舊外部路徑（2026-11-30 已刪，僅作相容回退）
LEGACY_DIR = r"D:\Wu\Chrome\wugniu_suwu-main\wugniu_suwu-main"

ENV_SRC = "WUGNIU_SUWU_SRC"
ENV_ROM = "WUGNIU_SUWU_ROM"

VOCAB_NAMES = (
    "wuphin.word.dict.yaml",
    "wuphin.map.dict.yaml",
    "wuphin.phrases.dict.yaml",
)
ROM_NAME = "wugniu_suwu_romazy.dict.yaml"


def _dir_candidates():
    env = os.environ.get(ENV_SRC)
    if env:
        yield ("環境變數 " + ENV_SRC, env)
    yield ("倉庫快照", VENDOR_DIR)
    yield ("舊外部路徑", LEGACY_DIR)


def resolve_src(require=VOCAB_NAMES):
    """回傳含指定詞庫檔的目錄；找不到就中止整個建置。"""
    tried = []
    for label, d in _dir_candidates():
        missing = [n for n in require if not os.path.exists(os.path.join(d, n))]
        if not missing:
            return d
        tried.append(f"  {label}: {d}" + (f"（缺 {', '.join(missing)}）" if os.path.isdir(d) else "（目錄不存在）"))
    sys.exit(
        "找不到吳語詞庫來源，建置中止（避免靜默產出殘缺資料）。\n"
        + "\n".join(tried)
        + f"\n請確認 refs/wuphin/ 是否完整，或設 {ENV_SRC}=<含 "
        + " / ".join(require) + " 的目錄>。"
    )


def resolve_rom():
    """回傳詞組碼表（romazy）路徑；找不到就中止。"""
    env = os.environ.get(ENV_ROM)
    cands = []
    if env:
        cands.append(("環境變數 " + ENV_ROM, env))
    cands.append(("倉庫快照", os.path.join(VENDOR_DIR, ROM_NAME)))
    cands.append(("舊外部路徑", os.path.join(LEGACY_DIR, ROM_NAME)))
    tried = []
    for label, p in cands:
        if os.path.exists(p):
            return p
        tried.append(f"  {label}: {p}（不存在）")
    sys.exit(
        "找不到詞組碼表，建置中止（避免 words.json 靜默塌成只剩常見實詞）。\n"
        + "\n".join(tried)
        + f"\n請確認 refs/wuphin/{ROM_NAME} 是否存在，或設 {ENV_ROM}=<完整路徑>。"
    )


if __name__ == "__main__":
    print("來源目錄 :", resolve_src())
    print("詞組碼表 :", resolve_rom())
    for n in VOCAB_NAMES:
        print(f"  {n}: {os.path.getsize(os.path.join(resolve_src(), n))} bytes")
