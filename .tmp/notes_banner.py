#!/usr/bin/env python3
"""在每份筆記的 H1 後面插入狀態說明，並修正搬移後失效的連結。"""
import pathlib, re

ROOT = pathlib.Path("/home/h/tmp/AndroidTestTool/Notes")

BANNERS = {
    "A17/a17_status.md": (
        "> **整理說明（2026-12-01）**：原「a17代辦事項.md」（875 行）已依主題拆分，內文未改動。本檔包含原檔開頭的「略過了什麼／可能有什麼問題要驗證」、"
        "2026-11-17 的未完成事項與重開機指令，以及「已解決」。\n"
        "> 其他部分：[非正規解法總表](a17_workarounds_2026-11-12.md)、[調度策略實驗](a17_sched_experiment_2026-11-17.md)、"
        "[開機排查日誌](../archive/a17_bringup_diary_2026-11-12.md)、[相機 app sepolicy 決策](../archive/a17_camera_app_sepolicy_decisions_2026-11.md)、"
        "[libsdmextension 比對](../archive/a17_libsdmextension_comparison_2026-11-12.md)。\n"
        ">\n"
        "> **過期提醒**：下方「尚未編譯驗證」一類字句是最早期（編譯成功前）寫的。2026-11-17 整包 `m` 已成功、刷入 vendor 後後鏡頭 `test_camera.py -c` 全部通過"
        "（見檔尾「已解決」）。前鏡頭未測試等項目則是 2026-11-17 當時的狀態。"
    ),
    "A17/a17_workarounds_2026-11-12.md": (
        "> **【2026-11-12 的快照，部分已過期】** 後續已知變化：B5「移除 libsdmextension」已改成改用 ederevx 版（見 "
        "[比對紀錄](../archive/a17_libsdmextension_comparison_2026-11-12.md)）；D1 的 `init.debug_logcat.rc` 與 C2 的 adb 兩行已在 2026-11-17 移除"
        "（見 [a17_status.md](a17_status.md)「已解決」最後一行）。其餘各項是否已正式化，請以實際 repo 為準。"
    ),
    "A17/a17_sched_experiment_2026-11-17.md": (
        "> **【進行中的實驗，尚無定案紀錄】** 是否採用 uclamp＋Pixel power HAL 方案待決定；此檔記錄到 2026-11-17 為止。"
    ),
    "archive/a17_camera_app_sepolicy_decisions_2026-11.md": (
        "> **【已定案（歸檔）】** 這是 treble labeling 檢查失敗後選項 1／選項 2 的來回紀錄。結論：app 留在 system、恢復 `coredomain`（選項 1）；"
        "2026-11-17 整包 `m` 已成功。下方標題「目前阻擋」已過期，僅供回頭查當時為何排除選項 2。"
    ),
    "archive/a17_bringup_diary_2026-11-12.md": (
        "> **【歷史日誌（歸檔）】** 2026-11-11～12 A17 開機排查過程，最後進到 Setup Wizard。結論與暫時手段的整理見 "
        "[非正規解法總表](../A17/a17_workarounds_2026-11-12.md)，後續處理見 [a17_status.md](../A17/a17_status.md)。"
    ),
    "archive/a17_libsdmextension_comparison_2026-11-12.md": (
        "> **【已結案（歸檔）】** 結論：Sony 版 libsdmextension 與源碼版 core 不配對，ederevx 版可配對（見第三個比對表）。"
        "文末提到的 `md/a17_libsdmextension_重建狀況與待辦.md` 目前不在 Notes 內。"
    ),
    "archive/msm8998_4.19_stage1_port_notes_2026-10-25.md": (
        "> **【已過期（歸檔）】** 下文「尚未編過」「尚未 commit」都已不成立：4.19 核心 2026-10-27 已開到 Android，"
        "見 [移植分析總整 §34](../Kernel_4.19/msm8998_4.19_port_analysis_summary_2026-10-25.md)。僅供查閱當時的 DTB 對齊做法。"
    ),
    "archive/g8342_red_screen_test_log_2026-10-29.md": (
        "> **【已解決（歸檔）】** §1「紅屏根因仍未查出」已過期。根因：Sony hook 把 `pp_gamut_set_config()` 的 64 位元 LUT 寫入改成 "
        "`writeq_relaxed_no_log()`，該巨集會先轉成 32 位元而截斷高位；改回 `writeq_relaxed()` 後 MISR 與 4.4 一致、面板顏色正確。"
        "見 §38，修補提交的 hash 變化見 §40。"
    ),
    "Kernel_4.19/msm8998_4.19_port_analysis_summary_2026-10-25.md": (
        "> **【歷史紀錄】** 按時間累積的 41 節。開頭「全部為靜態分析或 DTB 編譯，未編核心、未上機」只描述 §1–§14；§15 起已編譯並上機，"
        "§33–§34（2026-10-27）完整開機到 Android。紅屏後續見 [紅屏測試總紀錄](../archive/g8342_red_screen_test_log_2026-10-29.md)（已解決）。"
    ),
    "Kernel_4.19/msm8998_4.19_slow_boot_2026-10-30.md": (
        "> **【已落實，內容有前後矛盾】** 「映像與回滾」段寫「目前刷入 boot 分區」是 test106，但前面「pstore ramoops 位置」段寫的是 test112"
        "（`ramoops@ffc00000`）。以 test112 那段為準；映像名稱只是當時的裝置狀態，不代表現在。"
    ),
    "Kernel_4.19/g8342_wifi_4_19_test_log_2026-10-30.md": (
        "> **【部分過期】** 開頭「WiFi 仍然無法使用」是 2026-10-30 的結論，已被文末「2026-10-31 追加」更正：`setenforce 0` 下 WiFi 已連上，"
        "缺口是 vendor sepolicy 的 `qipcrtr_socket` 規則與 `WIFI_DRIVER_STATE_*`（需重編 vendor）；「IPA Q6 instance 要改 1」是錯的，已還原。"
        "請以文末追加段為準。"
    ),
    "Modem_VoLTE/701so_volte_cht_fix.md": (
        "> **【A9 原廠系統的配方（2026-10-14），部分已被取代】** LineageOS 15 上的最新做法與結論見 "
        "[701so_lineageos_volte_efs_app_2026-10-18.md](701so_lineageos_volte_efs_app_2026-10-18.md)（12 個 EFS 檔，需等 modem 穩定）；"
        "A9 上 `ims_operation_mode` 留 02 也能起來的測試見 [701so_volte_working_state_2026-10-17.md](701so_volte_working_state_2026-10-17.md) §0，"
        "與本文 §6 的二分結論不一致。"
    ),
    "Modem_VoLTE/modem_switch_stock_vs_whatawurst_vs_ours.md": (
        "> **【部分過期】** §1–§5（原廠 vs OpenCS 比對）仍有效；§6「實機現況」與 §7「要補的東西」是 2026-10-16 的狀態。之後 "
        "`/cache/modem` 權限已修（switcher 主要群組改 `radio`）、app 加了「SIM 自動」，見 "
        "[701so_lineageos_volte_efs_app_2026-10-18.md](701so_lineageos_volte_efs_app_2026-10-18.md) §9.7。"
    ),
    "Modem_VoLTE/ims_app_java_rebuild_plan.md": (
        "> **【交接計畫（2026-10-14）】** 內文的 `/home/h/tmp/SemcCameraUI/.tmp/...` 與 `AGENTS.md` 都是搬移前的位置"
        "（專案已搬到 `AndroidTestTool/Camera`，規則在 `Camera/AGENTS.md`）；該 `.tmp` 內容目前找不到，使用前請先確認檔案是否還在。"
        "已完成進度見文末「執行紀錄」。"
    ),
    "Display/poplardcm_hdr_investigation.md": (
        "> **【部分過期】** §1 結論與 §5 實作以 2026-10-06 為準；§8「尚未 push」、§9 手機狀態、§11 待決定都是當時的狀態。"
        "之後的新發現請看記憶檔 `project_yoshino_libsdmcore_is_sony_prebuilt`（64 位元 libsdmcore 是 Sony 預編譯 blob）與 "
        "`project_poplardcm_stock_hdr_somc_hwc`（原廠 HDR = Sony HWCSOMC + br2tm.xml + tminv_dat）。"
    ),
}

# 連結／路徑修正：(檔案, 舊字串, 新字串)
FIXES = [
    ("archive/msm8998_4.19_stage1_port_notes_2026-10-25.md",
     "](msm8998_4.4_to_4.19_sony_port_list_2026-10-25.md)",
     "](../Kernel_4.19/msm8998_4.4_to_4.19_sony_port_list_2026-10-25.md)"),
    ("Kernel_4.19/msm8998_4.19_port_analysis_summary_2026-10-25.md",
     "](msm8998_4.19_stage1_port_notes_2026-10-25.md)",
     "](../archive/msm8998_4.19_stage1_port_notes_2026-10-25.md)"),
    ("archive/g8342_red_screen_test_log_2026-10-29.md",
     "`md/msm8998_4.19_slow_boot_2026-10-30.md`",
     "[msm8998_4.19_slow_boot_2026-10-30.md](../Kernel_4.19/msm8998_4.19_slow_boot_2026-10-30.md)"),
    ("Modem_VoLTE/g8342_modem_qsr4_log_decode_2026-10-19.md",
     "`md/poplardcm_modem_diag_log_capture.md`",
     "[poplardcm_modem_diag_log_capture.md](poplardcm_modem_diag_log_capture.md)"),
    ("Display/poplardcm_hdr_investigation.md",
     "> 文件位置：`/home/h/tmp/SemcCameraUI/poplardcm_hdr_investigation.md`（提交紀錄見第 8 節）。",
     "> 文件位置：`AndroidTestTool/Notes/Display/poplardcm_hdr_investigation.md`（提交紀錄見第 8 節）。"),
    ("Modem_VoLTE/701so_volte_working_state_2026-10-17.md",
     "- 最小集檔案與套用腳本：[701so_volte_min_files/](701so_volte_min_files/)",
     "- 最小集檔案與套用腳本：`701so_volte_min_files/`（目前 Notes 內沒有這個資料夾）"),
]


TITLES = {  # 拆分後開頭不是 H1 的檔案，補標題
    "archive/a17_camera_app_sepolicy_decisions_2026-11.md": "# a17：相機 app 的 treble labeling／sepolicy 決策紀錄（2026-11）",
    "archive/a17_bringup_diary_2026-11-12.md": "# a17 開機排查日誌（2026-11-11～12）",
    "archive/a17_libsdmextension_comparison_2026-11-12.md": "# a17：libsdmextension（Sony vs ederevx）比對（2026-11-12）",
    "A17/a17_sched_experiment_2026-11-17.md": "# a17：調度策略實驗（PELT + uclamp，2026-11-17）",
}


def main():
    for rel, text in BANNERS.items():
        p = ROOT / rel
        lines = p.read_text(encoding="utf-8").split("\n")
        if rel in TITLES:
            assert lines[0].startswith("## "), rel
            lines[0:0] = [TITLES[rel], ""]
        assert lines[0].startswith("# "), rel
        lines[1:1] = ["", text]
        p.write_text("\n".join(lines), encoding="utf-8")
        print("banner", rel)
    for rel, old, new in FIXES:
        p = ROOT / rel
        s = p.read_text(encoding="utf-8")
        n = s.count(old)
        assert n >= 1, (rel, old)
        p.write_text(s.replace(old, new), encoding="utf-8")
        print(f"fix x{n}", rel)


main()
