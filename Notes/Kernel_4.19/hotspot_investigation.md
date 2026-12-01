# BH904YZF9A Wi-Fi 熱點重啟調查

更新日期為 2026-11-24。本文件記錄目前已驗證的結果，調查仍在進行。

## 問題現象

CB512EABC3 連線至 BH904YZF9A 的 Wi-Fi 熱點 `AndroidAP_7322` 時，基地台在用戶端關聯後重新啟動。兩台裝置的系統時間不一致，跨裝置事件應依連線流程與相對時間判讀。

## 已確認的直接錯誤

啟用 WLAN IPA 微控制器加速、關閉 IPA 時脈調整的測試中，首台用戶端關聯後，核心記錄以下事件。

- `arm-smmu 16c0000.arm,smmu-anoc2` 發生 context fault。
- 存取的 IOVA 為 `0xe36c9228`，頁表查詢顯示該位址未映射。
- Stream ID 為 `0x18e1`。MSM8998 裝置樹將此 SID 指派給 IPA 的 WLAN context bank。
- 核心隨後在 `drivers/iommu/arm-smmu.c:2139` 觸發 BUG。

證據見 [基地台 fault 日誌](.tmp/ipa-mask109-235412/ap.log)及 [MSM8998 裝置樹](/home/h/lineageos/kernel/sony/msm8998/arch/arm64/boot/dts/vendor/qcom/msm8998.dtsi)。

該 IOVA 屬於哪個緩衝區，以及它未曾建立映射或曾被提早解除映射，目前仍未確認。現有證據尚不足以定位具體的 WLAN 驅動、IPA 驅動或韌體缺陷。

## 對照測試

| 測試條件 | 結果 |
| --- | --- |
| 同一份診斷核心啟用原始 WLAN IPA 設定 | 首台用戶端關聯後重啟，最後可見 WDI 管線啟用要求 |
| 完全停用 WLAN IPA | WPA2、DHCP 與網際網路連線成功，三輪閘道及網際網路 ping 均無封包遺失 |
| 關閉 IPA STA 加速，保留其餘設定 | 用戶端關聯後重啟 |
| 關閉 IPA 資源管理，保留其餘設定 | 用戶端關聯後重啟 |
| 關閉 IPA 時脈調整，保留其餘設定 | 用戶端關聯後重啟，捕捉到上述 SMMU fault |
| 關閉 IPA 微控制器加速，保留其餘設定 | 成功取得 IP、連上網際網路，三次重連成功，基地台 boot ID 一致 |
| 關閉基地台上游 Wi-Fi，改由行動數據作為上游 | 用戶端關聯後仍重啟 |

主要證據包括 [IPA 開啟組](.tmp/ipa-on-control-233105/ap.log)、[IPA 完全關閉組](.tmp/ipa-ab/20261123_232610/reconnect-2.txt)、[STA 加速關閉組](.tmp/ipa-mask61-234604/ap.log)、[資源管理關閉組](.tmp/ipa-mask117-235152/ap.log)、[時脈調整關閉組](.tmp/ipa-mask109-235412/ap.log)、[微控制器加速關閉組](.tmp/ipa-mask93-234813/reconnect-2.txt)及[行動數據上游組](.tmp/hotspot_no_upstream_20261123_230437/ap-manual.log)。

對照結果支持 WLAN IPA 微控制器加速路徑與重啟之間的因果關聯。關閉該功能是目前已測通的暫時處置。

## 裝置狀態與診斷限制

BH904YZF9A 已刷回 `wlan.ipa_mask=93` 診斷映像，該設定關閉 IPA 微控制器加速。系統已正常開機，先前三次重連測試均成功。原 boot 分割區已備份於 [original-boot-partition.img](.tmp/ipa-ab/original-boot-partition.img)。

診斷核心已啟用 pstore 與 ramoops，實機確認 ramoops 註冊以及 `/sys/fs/pstore` 掛載。先前經 OrangeFox 暖重啟後，Android 未找到上次 console 記錄，因此跨重啟留存尚未確認。上述 SMMU fault 是由即時 logcat 擷取。

已加入暫時性診斷程式，準備在 IPA WLAN SMMU fault 發生時列出出錯 IOVA 頁面的近期映射與解除映射記錄。診斷核心正在建置，尚未實機驗證。追蹤完成後須清理暫時診斷程式與輸出。

## 2026-11-24 診斷核心實測

以 `fastboot boot` 暫時開機診斷映像（`ipa_mask=109`，未寫入分割區），再以 [test_ipa_on.py](.tmp/fault-diag/test_ipa_on.py) 重現（輸出於 [20261124_001729](.tmp/fault-diag/20261124_001729/)）。

- 基地台在用戶端 `AndroidAP_7322` 完成 WPA 4-way 第一步、送出 EAPOL-1 後當機；診斷核心的 pstore 紀錄見 [pstore-dmesg-1.txt](.tmp/fault-diag/p1.txt)。
- 故障時 `WDI_DIAG fault=c2152228 events=0 live=0`，`no matching page in history`。也就是**整個開機期間，identity 映射函式 `ipa3_wdi_pg_get` 從未被呼叫**。這次的 IOVA 與先前 `0xe36c9228` 不同。
- 故障前的順序：`first sap client connected` → `WDI Pipe activation deferred`（RM 非同步）→ HTT `WDI_IPA_OP_REQ(1)/(3)` → 約 6 ms 後 uC 存取未映射位址。
- `ipa_mask` 位元解碼（`wlan_ipa_priv.h`）：109 = ENABLE、IPV6、RM、**UC_ENABLE(bit5)**、UC_STA；93 = bit5 未設，即關閉 UC 加速。
- 開機日誌中的 `cb_type(3) not valid` 是 11AD 的查詢，不是 WLAN 錯誤。

目前結論：故障位址沒有經過 identity 映射的歷史紀錄，因此它要麼走了未被診斷的 `ipa3_iommu_map` 非 identity 路徑，要麼根本沒有映射。下一步在非 identity 路徑與 `identity_map` 判斷處加追蹤。BH904YZF9A 目前因故障重開，已回到 `ipa_mask=93` 的既有映像。

### 探針實測（2026-11-24 00:35 版核心，`#45`，`ipa_mask=109`）

重現成功：用戶端關聯後 SMMU fault 再次出現（`iova=0x10a2fa228`，SID `0x18e1`，cb=1），隨後 BUG 與 panic。pstore 紀錄見 [probe2-p1.txt](.tmp/fault-diag/probe2-p1.txt)。

探針顯示：

- `WDI_DIAG cds wlan_smmu=0 ipa_present=1`：WLAN 端判定 S1 bypass（`pld_smmu_get_domain` 無有效 domain 或 bypass 屬性），因此 `osdev->smmu_s1_enabled=false`。
- `WDI_DIAG publish enabled=0 identity=0 ipa_en=0 ipa_id=0`：發布給 datapath 的 SMMU 參數全為 0。`ipa_en/ipa_id` 皆為 0，是因為 `CONFIG_IPA_WDI_UNIFIED_API` 未啟用，WLAN 走舊版 `wlan_ipa_wdi_init` 路徑，從未設定 `is_smmu_enabled` / `is_smmu_identity`。
- `WDI_DIAG htt_smmu map=1 uc=1 smmu=0`：HTT 的 SMMU 映射入口因 `ipa_wdi_smmu_enabled=0` 直接返回，從未執行映射。
- 故障時 IPA 的 WLAN context bank（`ipa_smmu_wlan`，`iommus = <&anoc2_smmu 0x18e1>`）已啟用 stage-1 轉譯，卻沒有任何對應映射。

結論（以探針證據支持）：**WLAN 端與 IPA 端的 SMMU 狀態不一致**。IPA 端啟用轉譯，WLAN 端判定為 bypass，所以映射從未建立，uC 存取未映射位址而 fault。這解釋了先前所有實測（位址每次不同、`events=0`）。

現行 DT：`qcom,msm_ath10k_wlan` 無 `iommus`，且其 `status = "disabled"`（live DT 確認）。WLAN 驅動實際使用的 platform device 與其 SMMU domain 的對應關係尚未查明。

下一步（尚未執行）：
1. 查明 WLAN 驅動的 `osdev->dev` 對應的 platform device 與其 `iommus` 屬性。
2. 修復方向二選一：(a) 讓 WLAN device 掛上與 IPA CB 一致的 SMMU；(b) 讓 IPA WLAN CB 改為 bypass／identity，與 WLAN 端一致。需先比對原版 Sony 4.4 設定再定案。
3. 移除所有探針（`ipa_uc_wdi.c`、`ipa.c`、`wlan_ipa_core.c`、`cds_api.c`、`htt_rx_ll.c`）後再提交。

裝置目前已恢復為 `ipa_mask=93` 既有映像（探針核心 crash 後自動回到 flash 的 boot）。

## 未提交變更

`/home/h/lineageos/kernel/sony/msm8998` 核心倉庫包含 ramoops 裝置樹、Poplar pstore 設定、WLAN IPA 測試參數，以及進行中的 IPA 映射與 SMMU fault 暫時診斷變更。`SemcCameraUI` 主倉庫另有既存的 `AGENTS.md` 修改與本文件。各倉庫尚未提交。

## 2026-11-24 清理後的未提交變更

- 已移除所有 WDI_DIAG 探針、SMMU fault 診斷鉤子、ramoops/pstore 診斷設定，以及 `ipa_mask`/`ipa_disable` 測試參數。完整改動備份於 [full-before-cleanup.patch](.tmp/cleanup/full-before-cleanup.patch)。
- 保留的候選修法：`msm8998.dtsi` 的 `ipa_smmu_wlan` 由 `qcom,iommu-dma = "atomic"` 改為 `"bypass"`。
- 保留的 4.4 行為：`cds_api.c` 在 WLAN 端 bypass 而 IPA 端啟用時回傳 `E_FAILURE`（`cds_err`）。這項是否必要尚未單獨驗證。
- 實機結果：DT bypass 映像上，有效的新關聯 3 次皆成功，未觀察到 SMMU fault 或 kernel panic；重複測試的穩定性仍不足。
