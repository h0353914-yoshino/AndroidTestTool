# libexcal_hal_ctrl_plugin.so 完整反編譯重建規劃

目標：把 poplar 的 `libexcal_hal_ctrl_plugin.so` 反編譯成可編譯的原始碼，重建出的庫能直接取代原廠庫，相機功能正常。

規範依 [Camera/AGENTS.md](../AGENTS.md) 6.1（邏輯 100% 符合原版、不得添加原版沒有的函數、提交前清掉開發用 log）與 [AGENTS_so.md](../AGENTS_so.md)。RAW 改動屬 6.2，等還原完成後再併入。

---

## 1. 目標檔案

| 項目 | 內容 |
|---|---|
| 版本 | poplar（手機上的 `/vendor/lib/camera/libexcal_hal_ctrl_plugin.so`） |
| sha256 | `30e4c1ca15c0b281a5f065f49beb9769fd3d12d12e6356b963276a5c12dfe8a5` |
| 架構 | 32 位元 ARM（Thumb-2），已開 `BIND_NOW` |
| 大小 | 檔案 375,676 bytes；`.text` 225,840、`.rodata` 19,852、`.data.rel.ro` 15,052、`.bss` 21,337 |
| 函式數 | `.ARM.exidx` 624 筆（函式總數的估計值）；匯出符號中不重複位址 453 個、合計 185,172 bytes |
| 打包方式 | `vendor/sony/yoshino-common/Android.bp` 的 `cc_prebuilt_library_shared`；`device/sony/yoshino-common/proprietary-files.txt` |

lilac 版（sha256 `d6c0fd56…`）不同，本規劃只涵蓋 poplar 版。

原始路徑（由字串得知）：`vendor/semc/system/caladbolg/excalibur/hal_ctrl/`

```
excal_hal_ctrl.cpp
excal_cammw_camera_base.cpp
excal_cammw_camera_bayer_base.cpp
excal_cammw_flash.cpp
yoshino/excal_cammw_camera_bayer_platform.cpp
```

## 2. 工作量分布（匯出函式）

| 類別 | 函式數 | bytes | 性質 | 難度 |
|---|---:|---:|---|---|
| `CammwCameraBayerPlatform::Debug` | 10 | 49,512 | 其中 `updateSnapshotDebugData` 一個就 49,256 | 單調但量大 |
| `CammwCameraBayerPlatform` | 56 | 41,342 | IQ 參數換算（色彩、雜訊、銳化、LSC） | **高**（定點／浮點、大結構） |
| `HalCtrl` | 154 | 32,386 | 狀態機、訊息、串流與拍照流程 | **高**（時序） |
| `CammwCameraBase` | 109 | 25,414 | cammw 開關埠、buffer、metadata | 中高 |
| `HalCtrl::Debug` | 14 | 19,276 | `updateSnapshotDebugData` 17,528 | 單調但量大 |
| `CammwCameraBayerBase` | 28 | 8,216 | LSC 內插等運算 | 中高（數值） |
| `CammwFlash` | 19 | 3,064 | 閃光燈 | 低 |
| `CammwPort` | 12 | 1,698 | 埠狀態 | 低 |
| `HalCtrlFactory`、`CammwCameraBayerSoc`、thunk | 21 | 324 | 工廠與薄包裝 | 低 |
| 全域（含 libunwind 等） | 30 | 3,940 | 大多是工具鏈自帶，不重寫 | — |

- 兩個 `updateSnapshotDebugData` 合計約 66.8 KB，約占 `.text` 的 30%。
- 624 與 453 的差額（約 170 個）是未匯出的函式（模板、內部函式），要跟呼叫者一起重建。
- 大小分布：小於 64 bytes 198 個、64–255 134 個、256–1023 94 個、1024 以上 27 個。

## 3. 對外介面（重建後必須相容）

1. **載入方式**：`libexcal_<名稱>_plugin.so` 由 excalibur 框架動態載入，入口是 `RegisterComponents`。掃過 `/vendor/lib/camera/` 全部外掛、core／pal／system 與 `camera.qcom.so`，沒有任何庫在連結期引用本庫符號。
2. **相依**：`libexcal_pal`、`libexcal_core`、`libexcal_system`、`libcammw`、`libc++`。未定義符號 205 個，其中 excalibur 151 個（26 個外部類別，主要是 `CtrlBase` 39、`CompBase` 28、`Serial` 12）、`cammw_*` 15 個、`PAL_*` 16 個。
3. **vtable**：`HalCtrl` 98 格、`CammwCameraBayerBase`／`Platform` 各 72 格、`CammwCameraBase`／`BayerSoc` 各 66 格；另有大量 Event／Config／Metadata／Item 類別。順序與數量要完全一致。
4. **跨庫資料**：Event／Config／Metadata 物件會在元件間傳遞（含 `Serial` 序列化），欄位配置要一致。
5. **調校檔**：`/vendor/camera/<感光元件>/hal_ctrl*.dat`，解析結構要與檔案格式一致。

**最大風險**：沒有任何原廠標頭。26 個外部基底類別的大小與 vtable 要從 core／system 反推；只要錯一格，編得過但上機會當。

## 4. 做法：逐步替換，最後才換整顆

不要一次寫完 600 個函式才上機。沿用 RAW10 已驗證的符號插入架構：

1. 重建好一組函式，先編進 shim 覆蓋原廠對應函式，其餘仍走原廠。
2. 上機比對，通過才收進正式原始碼。
3. 全部完成後，改編成獨立的 `libexcal_hal_ctrl_plugin.so` 取代 prebuilt。

限制（P0 要先驗證）：
- 只有經 PLT 呼叫的匯出函式能插入。vtable 項目若是以符號重定位（`R_ARM_ABS32`）填入，虛擬函式也能插入，需實測確認。
- 未匯出函式無法單獨替換。
- 有靜態狀態的函式要整組一起換，避免原版與重建版各有一份狀態。

## 5. 階段

| 階段 | 內容 | 完成條件 |
|---|---|---|
| **P0 基礎** | Ghidra 專案；函式清冊（位址、大小、呼叫關係、狀態）；dump vtable／RTTI；錄原版基準 log 與照片；確認虛擬函式能否插入、`updateSnapshotDebugData` 量產版是否會執行 | 624 筆清冊可由腳本重產；基準資料齊全 |
| **P1 標頭** | 外部基底類別、本庫類別、cammw 結構、Event／Config／Metadata | 每個類別有 `static_assert` 檢查大小與重要偏移；vtable 格數與原版一致 |
| **P2 小類別** | `CammwPort`、`CammwFlash`、`HalCtrlFactory`、`BayerSoc`、各 Config／Event 的建構與序列化 | 差分模擬通過；上機閃光燈、手電筒、開關相機正常 |
| **P3 HalCtrl** | 狀態機與訊息處理，依「開啟 → 預覽 → 拍照 → 錄影 → 超級慢動作 → 關閉」分組 | 各流程 log 序列與原版一致 |
| **P4 CammwCameraBase** | `init`、`startStreaming`、埠與 buffer、`onReceiveMetadata`、`onSetExposureCtrlData` | 全模式出圖正常，fd／dmabuf 不外洩 |
| **P5 IQ** | `BayerBase` LSC 運算與 `Platform` 各 `update*`，一次一個 | 相同輸入下寫給 cammw 的參數逐位元組相同 |
| **P6 Debug** | 兩個 `updateSnapshotDebugData` 與其他 Debug 函式 | 相同輸入下輸出緩衝逐位元組相同 |
| **P7 整顆替換** | 獨立編譯、符號比對、取代 prebuilt、併入 RAW 改動（6.2）、移除 `libexcal_hal_ctrl_plugin_shim` | 第 7 節測試全過 |

建議順序 P0 → P1 → P2 → P4 → P3 → P5 → P6 → P7。P5、P6 的函式彼此獨立，P1 完成後可以穿插進行。

## 6. 驗證方法

| 方法 | 用途 | 現況 |
|---|---|---|
| Unicorn 差分模擬（`tools_Libcacao/simverify/`） | 同一組輸入跑原版與重建版，比回傳值、外部呼叫序列、記憶體雜湊 | 支援 ARM；要擴充 cammw／PAL 的假實作與物件初始資料 |
| 裝置端參數攔截 | 攔 `cammw_camera_set_config` 與 `port_queue_buf`，dump 參數比對（P4–P6 的主要依據） | 要新寫 |
| excalibur log 比對 | `echo "ALL FFFFFFFF" > /data/vendor/camera/excal_pal_log.dat`，tag `cald`，比序列與行號 | 已用過 |
| 符號／vtable 比對腳本 | 匯出符號、vtable 順序、`RegisterComponents` | 要新寫 |
| 功能測試 | `test_camera/test_camera.py -c`、RAW10 探針 `.tmp/raw_shim_work/raw_device_probe.py` | 已有 |

照片受雜訊影響，不拿來逐位元組比對；要比的是送進硬體的參數。

## 7. 上機測試矩陣（P7 驗收）

- [ ] 前後鏡頭預覽、開關相機連續 50 次
- [ ] 原廠相機、Aperture、Lilac（含 RAW10 兩種比例）拍照
- [ ] 錄影：1080p、4K、慢動作、960 fps 超級慢動作
- [ ] 閃光燈（自動／強制）、手電筒
- [ ] HDR、人臉偵測、變焦、手動 ISO／快門
- [ ] 連拍 200 張無當機；provider 的 fd 數與記憶體穩定
- [ ] 待機喚醒、拍照中切換 app

每項都與原版在同條件下對照。

## 8. 目錄、分支、部署

```
~/lineageos/vendor/sony/camera/cacao/libexcal_hal_ctrl_plugin/
 ├─ Android.bp
 ├─ include/        # excalibur 類別宣告（日後其他外掛可共用）
 └─ src/            # 依原始檔名分檔（含 yoshino/）
```

- 分支建議從 `lineage-24.0_raw` 另開 `lineage-24.0_halctrl`；提交與推送由使用者決定。
- 暫存、清冊、反編譯輸出放 `AndroidTestTool/.tmp/halctrl/`。本次盤點腳本在 `.tmp/halctrl_plan/`。
- 測試一律用暫時 bind mount（重開機即還原）；P7 通過後才改 prebuilt 打包設定。
- 還原：停 provider → `umount -l` → 啟動 provider。

## 9. 分工與成本

- 簡單、量大的工作（Config／Event 的建構與解構、序列化、Debug 欄位表、清冊整理）交給低階子 AI，一次只開 1 個。
- 狀態機、類別佈局、IQ 數值運算由主 AI 處理。
- 子 AI 的產出一律以差分模擬或參數比對驗收，不以「看起來一樣」為準。
- 每階段結束更新本檔的進度表，讓其他 AI 能接手。

## 10. 里程碑與停損

| 檢查點 | 若不成立 |
|---|---|
| P1 結束：能插入一個虛擬函式並上機正常 | 虛擬函式無法插入時，改為「整個類別一起換」，上機驗證會延後、風險提高 |
| P2 結束：差分模擬能跑本庫函式 | 模擬成本過高就改以裝置端攔截為主 |
| P5 前三個 `update*` 能做到逐位元組相同 | 浮點結果對不上時，先找出原版的編譯旗標（`-ffp-contract` 等）再繼續 |

這是遠大於 RAW10 的工作：RAW10 只完整重建 1 個函式（2.7 KB），本案是約 200 KB。若實際需求只是改某幾項行為，維持現在的 shim 做法成本低得多。

## 11. 目前狀態（2026-12-03，第 12 批後）

| 項目 | 數字 |
|---|---|
| 缺少的匯出符號 | 231（起始 538） |
| 尚未重建的函式 | 98 個位址、137,230 bytes（含 Debug 類別 22 個、約 68.7 K） |
| 匯出屬性差異 | 4 個 `excal_pal` vtable |
| 建置與實機 | 尚無 `Android.bp`；重建版未上機，整顆庫還不能替換原廠版本 |
| 版本控制 | 兩份原始碼樹內容一致，皆為未追蹤檔案，未提交 |

| 階段 | 狀態 |
|---|---|
| P0 基礎 | 完成 |
| P1 標頭 | 進行中。目前以位元組偏移寫死，外部基底類別的正式佈局待做 |
| P2 小類別 | 大部分入口已重建並通過模擬差分 |
| P3 HalCtrl／P4 CammwCameraBase／P5 影像參數 | 進行中。分批重建，剩餘多為大函式 |
| P6 Debug | 未開始 |
| P7 整顆替換 | 未開始 |

### 分批成果

| 批次 | 內容 | 通過匯出 | 之後缺少的匯出 |
|---|---|---:|---:|
| P0–P2 初期（Codex 與接手） | CammwPort、Factory、Flash、設定類別 vtable、HalCtrl 建構／解構／onInit | — | 536 |
| 1 | HalCtrl 設定讀寫小函式 | 46 | 490 |
| 2 | CammwCamera 小函式 | 66 | 424 |
| 3 | HalCtrl 中小型函式 | 33 | 391 |
| 4 | ≤256 bytes | 33 | 358 |
| 5 | ≤256 bytes（資料包） | 24 | 334 |
| 6 | ≤256 bytes（資料包） | 23 | 311 |
| 7 | process*／change* 族 | 20 | 291 |
| 8 | notify*Evt 族等 | 11 | 280 |
| 9–12 | 資料包 9A／9C／9B／9D（另一個 AI，3 個子 AI 並行） | 49 | 231 |

接手下一批看 [hal_ctrl_next_batch.md](hal_ctrl_next_batch.md)。逐批的詳細紀錄、驗證覆蓋與跳過原因在 [hal_ctrl_rebuild_log.md](hal_ctrl_rebuild_log.md)。
