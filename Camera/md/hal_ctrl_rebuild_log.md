# libexcal_hal_ctrl_plugin.so 重建紀錄

依時間順序的詳細紀錄。目標、做法與目前狀態見 [hal_ctrl_rebuild_plan.md](hal_ctrl_rebuild_plan.md)。
段落中的缺少匯出數是當時的數字。

### P0 靜態清冊（2026-12-03）

- 原廠檔案 `.tmp/noise_probe/libexcal_hal_ctrl_plugin.so` 的 SHA-256 與第 1 節一致。
- `python .tmp/halctrl/inventory.py` 產生 `.tmp/halctrl/function_inventory.csv`，共 624 筆 EXIDX，其中 320 個起點對應動態函式符號，以 Thumb 線性反組譯列出 4000 條直接呼叫候選。EXIDX 區間可能包含多個函式，內嵌資料可能誤判為指令，間接呼叫不在清冊中，呼叫關係仍須交叉核對。
- `python .tmp/halctrl/vtables.py > .tmp/halctrl/vtables.txt` 產生 118 個匯出 vtable 的逐欄清冊，未發現匯出 RTTI，表格含 719 筆 `R_ARM_ABS32`。複合 vtable 的次級表頭與 `R_ARM_RELATIVE` 目標需個別辨識；下方記載 `HalCtrl::onInit` 的實機結果。
- 兩份清冊已重新執行，vtable 輸出逐位元組一致。既有 Ghidra 專案在 `.tmp/raw_shim_work/ghidra/halctrl/`。原廠實機基準和 Debug 結果見下方紀錄。

- 2026-12-03 實機虛擬函式插入嘗試失敗，測試產物使用了過期來源路徑，產生無效的 camera.rawwrap.so。provider 隨後崩潰，裝置從 ADB 消失，尚未進入受測函式，不能判斷插入是否生效。裝置重新連線後已確認掛載消失、清除測試暫存與除錯設定，provider 已恢復 running。

- CammwPort 的 `matchBuffer`、`close` 已有初稿並成功交叉編譯，六組定向模擬比對一致，測試使用外部函式 mock。其餘入口、完整類別佈局與實機驗證尚未完成。證據見 `.tmp/halctrl/port_diff.log`。

- 實機攔截 `HalCtrl::onInit` 時，物件 vtable 第 8 格與插入函式位址相同，原廠函式回傳 0，證據 `.tmp/halctrl/insertion_vtable.log`。另一次 RAW 拍照的工作階段遭拒，尚未確認該組測試的拍照功能。測試掛載、APK 與除錯設定已清除，provider 已恢復。

### 原廠基準與 Debug 觀測

- Aperture 原廠路徑取得三張 JPEG，五項拍照事件各出現三次，拍照流程錯誤為零。照片雜湊和事件計數見 `.tmp/halctrl/baseline/report.txt`。
- 加入 Debug 探針後三張 JPEG 仍成功。實機記錄中 `HalCtrl::Debug::updateSnapshotDebugData` 命中 297 次，並轉呼叫原廠函式。複測讀回 BayerPlatform Debug 的 GOT 欄位，確認指向探針。三張 JPEG 完成，HalCtrl 命中 293 次，BayerPlatform 零次。結果涵蓋本次一般 Aperture JPEG 路徑。複測的原廠階段仍取得三張 JPEG，但記錄兩筆取 buffer 失敗，測試腳本因此回傳 1。獨立原廠基準的拍照錯誤為零。證據見 `.tmp/halctrl/debug_probe_got2/`。

### ABI 盤點與定向差分

- `python .tmp/halctrl/imports.py` 產生 `imports.csv`，205 個原廠匯入符號均有候選定義。候選取自原廠 ELF 及本機 ROM 建置產物，實際執行期選用由 Android linker 決定。
- `core_layout.log`、`system_layout.log` 與對應的 `*_vtables.txt` 記錄 ObjectBase、CompFactoryBase 與 CtrlBase 的建構證據。ObjectBase 建構中初始化主 vptr，亦寫入 `0x08` 與 `0x94`。CtrlBase 建構在 `0xa4`、`0xa8`、`0xac` 安裝次級 vptr。這些偏移可作欄位證據，完整基底類別尺寸仍須驗證。
- `.tmp/halctrl/abi_compare.py` 比較動態匯出屬性、資料符號尺寸及有 ABS32 符號的 vtable 欄位。原檔自比通過，部分重建產物可正確列出缺少的匯出。相對重定位的欄位仍須另行核對。
- `HalCtrlFactory::getCompInfo` 已還原 `mPortInfo` 的 38 筆兩字資料與原廠錯誤碼。三組差分的回傳和記憶體一致，見 `.tmp/halctrl/factory_diff.log`。CompInfo 標頭只宣告已核對的前段，工廠類別的其餘入口仍待重建。
- `CammwFlash::setReqId` 的五組 ARM 堆疊參數與物件記憶體差分一致。`deinit` 的兩組差分中，18 次模擬釋放呼叫的順序、參數與物件記憶體一致。可用 `bash .tmp/halctrl/run_factory_flash_diff.sh` 重跑。`getDeviceCaps` 六組、`close` 三組也通過定向比對，LED 服務使用模擬資料。完整的 CammwFlash 類別與實機閃光燈時序仍待驗證。

- CammwPort 目前涵蓋原廠 13 個匯出符號，包括 9 個一般入口與建構／解構的別名。ARM 差分涵蓋開關埠、佇列、緩衝註冊、dump 和建構／解構。ObjectBase、Mutex、PtrLockList、cammw 服務使用模擬，vtable 指標遮罩後比較，日誌字串與完整堆疊參數尚待驗證。見 `.tmp/halctrl/port_diff.log`。完整 ABI、Soong 整合及實機 P2 測試皆待完成。

### 接續紀錄（2026-12-03，接手 Codex 中斷處）

- Codex 於 02:22 因用量上限停止。接手後以 `bash .tmp/halctrl/run_all.sh` 重編全部原始碼並重跑定向差分與 ABI 比對。`cammw_port.cpp` 的 `storage_` 在 `-Werror` 下編不過，加上 `[[maybe_unused]]`；先前 `port.so` 的 PASS 是舊產物。
- 新增 `src/excal_hal_ctrl_init.cpp`：`HalCtrl::onInit`、`HalCtrl::onDeinit` 與本庫內部的 `CommonCamDevInfoItem` 建構函式（0x22f5c）。差分 `halctrl_init_diff.py` 33 組一致（有無 logger、各失敗點、兩種感光元件型別），比對呼叫序列、log 字串與參數、回傳值、物件記憶體；相依函式全部是替身，尚未上機。
- 工具：`.tmp/halctrl/annotate.py 起 訖` 反組譯並解析 PLT／長跳 thunk 與字串。
- 目前全部差分通過；ABI 比對仍缺 536 個匯出符號，另有 4 個 `excal_pal` 清單／陣列 vtable 的匯出屬性不同。整顆庫還不能替換原廠版本。
- 下一步：`HalCtrl::onCreateConfigFuncTable`（0x23104）、`receiveFrame`／`receiveEvent` 與其 thunk（0x23252、0x235d0，反編譯在 `halctrl_init.log`）。
- `~/lineageos/.../cacao/libexcal_hal_ctrl_plugin/` 只同步原始碼，尚無 `Android.bp`，不參與建置。
- 同日以低階子 AI（一次一個）分批還原：batch1＝HalCtrl set／get／validate…Config 46 個（`excal_hal_ctrl_config_access.cpp`）；batch2＝CammwCamera 系列小函式 66 個符號（`excal_cammw_camera_small.cpp`）。驗收用 `diff_generic.py`（通用差分，未知呼叫只比前兩個參數）、`diff_forward.py`（轉送類比 r0–r3 與堆疊字）、`sweep_quick.py`（邊界值），主 AI 重跑全部通過。尚未上機。
- batch2 跳過 4 個：`getScanAfFrameRateInfo`、`CammwCameraBase::deleteList`、`onReceiveShadingStats`、`onGetThresholdGainDb`。
- 目前缺少匯出符號 424（起始 538）。
- batch3＝HalCtrl 中小型函式 33 個（`excal_hal_ctrl_medium.cpp`），以 `diff_strict3.py` 獨立驗收 33/33（匯入符號固定替身位址、提供堆疊參數）。原廠的堆疊金絲雀未重現，P7 的 Android.bp 需確認 stack protector 旗標。目前缺少匯出符號見 `partial_abi.log`；`bash .tmp/halctrl/run_all.sh` 涵蓋全部測試。
- batch4（限時 30 分鐘，實際約 12 分鐘）＝≤256 bytes 函式 33 個符號、約 1.8 KB（`excal_batch4.cpp`），重跑 `run_all.sh` 全部通過。缺少匯出符號 358；尚未重建 216 個位址、約 170 KB。部分函式多數差分情境兩邊同時 fault，覆蓋有限。跳過類型：尾呼叫本庫無名函式、帶 log 字串、含迴圈／大結構。子 AI 用量 batch1–4 約 128k／268k／338k／230k token。
- batch5：先用 `.tmp/halctrl/make_packs.py batch清單 輸出目錄 8` 產生資料包（反組譯、呼叫目標與字串、Ghidra 偽碼、本庫無名內部函式），子 AI 只讀資料包。限時 30 分、約 12 分鐘收尾，24 個符號約 4.3 KB、約 32 萬 token（每 KB 約 7.4 萬；batch3／4 約 13 萬）。主 AI 驗收時更正 `setBayerStatsConfig`／`setHistStatsConfig`：子 AI 誤判為 void，實際回傳虛擬呼叫結果。更正後 `run_all.sh` 全部通過；缺少匯出符號 334，尚未重建 192 個位址、約 166 KB。跳過清單 `batch5_skipped.txt`；多個卡在資料包未解出的 PLT 尾呼叫目標（0x4da40、0x4dd90–0x4ddd0、0x4e0d0、0x4e2b0–0x4e2e0），下次先補 `annotate.py`。
- batch6：資料包方式，限時 30 分、約 16 分鐘收尾，23 個符號約 3.5 KB、約 36 萬 token（每 KB 約 10 萬）。子 AI 在原始碼留下 8 個未通過差分的定義（openInPorts、doSofInterruption、兩個 deleteList、getScanAfFrameRateInfo、updateBlackLevelSubtraction、blendLscTable、clipLscTableGain），主 AI 已移除（原版備份 `.tmp/halctrl/b6_removed/`）。`run_all.sh` 全部通過；缺少匯出符號 311，尚未重建 169 個位址、約 162 KB（113 個超過 256 bytes）。
- batch7（257–600 bytes 重複族系）：約 11 分鐘、約 22 萬 token，通過 20 個函式（process*Stats／Streaming 14 個、change* 6 個），約 6 KB（每 KB 約 3.6 萬）。主 AI 以 `diff_strict.py` 重跑 20/20，另以 `diff_fuzz.py`（隨機狀態與回傳值，各 100 次）無不一致，原廠位元組覆蓋 61–85%；多數隨機情境兩邊同時 fault。notify*Evt 8 個卡在事件 vtable 的 GOT 槽（0x5a490、0x5a4a8）未解析，下次先在 `annotate.py` 解出本地重定位。
- batch8：約 12 分鐘、約 27 萬 token，通過 11 個（notify*Evt 8 個、`CammwFlash::appendConfigToPool`、`CammwCameraBase::updateZoom`／`appendConfigToPool`），約 4 KB（每 KB 約 6.9 萬）。主 AI 重跑嚴格差分 11/11、隨機狀態差分無不一致（兩個 appendConfigToPool 覆蓋僅 38%／45%），`run_all.sh` 全部通過。缺少匯出符號 280，尚未重建 138 個位址、約 152 KB。多個函式卡在資料包漏掉 EXIDX 區間內的內部函式，`make_packs.py` 已修正。

### 第 9–12 批（2026-12-03）

三個輕子 AI 依資料包並行還原，主流程整合後逐批以 `diff_batchN.sh` 驗收。原廠 SHA-256 一致。下表位元組依原廠函式位址去重。

| 批次 | 資料包 | 通過匯出 | 函式位址 | 原廠 bytes | 仍缺位址 |
|---|---|---:|---:|---:|---:|
| 9 | 9A | 18 | 16 | 2,758 | 17 |
| 10 | 9C | 22 | 15 | 3,454 | 24 |
| 11 | 9B | 5 | 5 | 4,780 | 18 |
| 12 | 9D | 4 | 4 | 3,960 | 14 |
| 合計 | | 49 | 40 | 14,952 | 73 |

- 整批嚴格與隨機差分均一致。隨機工具每個符號最多 80 組，部分清單迴圈達時間限制而提前結束。通過與跳過理由見 `.tmp/halctrl/batch{9,10,11,12}_{done,skipped}.txt`，各符號的有效組數、雙方 fault 與覆蓋率見各批 `_diff.log`、`_fuzz.log`。本輪 void 清單為空。
- 第 9 批補測 SOF 的 64 位元參數、開關埠與 Flash 解構及兩種鎖定清單的非空路徑。例行隨機測試對 `openInPorts` 和 `CammwCameraBase::deleteList` 沒有有效組，定向原廠對照見 `.tmp/halctrl/root_b9_*.log`。
- 第 10 批補測解析度插值、LSC 外插、IIR 四通道、Gamma、黑階及 Bayer 高位址設定區。例行 fuzz 對 `expandLscData` 覆蓋 8%、`getResoInterpRatio` 26%、`applyIirFilter` 30%、`updateLocalToneMapping` 39%。定向對照見 `.tmp/halctrl/root_b10_*.log`。
- 第 11 批的兩個 RAW 快照各僅 3 組有效 fuzz，覆蓋 26%。兩個 Ready 狀態轉換各 6 組有效，覆蓋 58%／67%。`CammwCameraBase::open` 的 fuzz 沒有有效組。另以外部呼叫替身驗證開啟成功、配置失敗、開啟失敗與 RAW 快照的缺緩衝、拒絕、計數及開始／結束通知。證據見 `.tmp/halctrl/root_b11_open.log`、`root_b11_raw.log`。其餘 Streaming／Snapshot 主路徑的標準輸入原廠側多為未映射讀取，當中兩個 Snapshot 試作因嚴格差分無有效組而移除。
- 第 12 批例行 fuzz 對 `makeGammaTable`、`updateSkinNoiseReduction` 與 `updateGreenImbalanceCorrection` 的原廠指令覆蓋率分別為 13%、16%、26%。已加做非零 ISP 旗標、三通道 Gamma、配置失敗、浮點查表與完整高位址輸出差分。插值與外部服務仍以替身驗證，相關紀錄見 `.tmp/halctrl/root_b12_*.log`。有效網格的 `calcLscPosInfo` 在現有模擬器執行原廠 `vseleq.f64` 時 fault，轉換模式 0–7 均重現，見 `.tmp/halctrl/worker34/b12p01_probe.log`。
- 全套重編、模擬差分及 ABI 盤點見 `.tmp/halctrl/run_all_batches9_12.log`。仍缺 231 個匯出符號、98 個函式位址共 137,230 bytes，另有 4 個 `excal_pal` vtable 匯出屬性差異。整顆庫尚未進入 Soong 建置或上機驗證。
