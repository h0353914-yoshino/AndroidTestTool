# 相機拍照卡住／綠色照片 調查紀錄（LineageOS 24.0 / A17，poplar = G8342 Xperia XZ1）

最後更新：2026-11-20。本文件記錄目前已確認、已推論、未驗證的所有資訊。

---

## 1. 結論摘要

- **根因（已實測驗證）**：提交 `78e38ac`（`vendor/sony/yoshino-common`，2026-11-19 06:10，「sync core graphics with SDM660」）把整套 Adreno 32/64 位元使用者空間 GPU 函式庫換成新版驅動（編譯器版本 `EV031.32.02.09`，2021 年）。Sony 相機 HAL 內嵌的預編譯 shader（`libsomc_*rsc.so` 內的加密二進位）是用舊驅動（`EV031.25.03.00`，2018-09-20 build）編的，新編譯器的版本雜湊檢查不符，直接回報 `Load program binary failed`。
- **症狀**：
  - Sony 相機 app：拍照卡住（`FocusStatsConv` 的 `Ckb apply fail` 每幀失敗），最後顯示「未知的錯誤」。
  - LineageOS Aperture：預覽正常，拍出純綠色照片（YUV 全 0 → 約 RGB(0,136,0)）。
- **已驗證的修法**：只把 **32 位元（provider 用）** GPU 函式庫換回舊版（19 個檔案，見第 5 節），`test_camera.py -c` 第 1 輪全部 ✅、Aperture 拍照正常。
- **尚未做**：把舊 32 位元庫正式併入建置（修改 `vendor/sony/yoshino-common` 的 blob 清單，重編約 25 分鐘）。目前裝置是**新驅動**狀態，相機拍照仍會卡住／變綠。

---

## 2. 問題鏈（時間序）

| 階段 | 現象 | 原因 | 狀態 |
|---|---|---|---|
| 早期 | 測試後「未知的錯誤」 | cacaoserver `ProcessCtrlGatewayBase::stop()` 死鎖（`RequestList::cancelAll` 等不到請求完成） | 已修，提交 cacao `8ce41f1`（本地，未推送） |
| 早期 | provider 長跑後 VA 4GB 耗盡 | 32 位元程序位址空間累積（kgsl/chokoball 映射未釋放） | 獨立現象，未解決，已記錄 |
| 開機 | 後鏡頭 `sony_camera_0` 偵測失敗（EEPROM 讀取 CCI NACK，`MASTER_0 error 0x10000000`），相機數 0 | 硬體／電源狀態（推測，未證實）；完整斷電後一度恢復 | 偶發，未解決 |
| 拍照 | Sony 相機拍照卡住 | `ModuleStatsStill::initShaders` 的 program 全部 `Load program binary failed` → `Ckb apply fail` | 根因見上 |
| 拍照 | Aperture 拍出純綠照片 | 同一條 Sony HAL 管線，後處理 shader 未寫入緩衝區 | 同一根因（推論，與數值吻合） |

附帶事項（與本調查無關）：
- `vendor.somc.hardware.secd` 的 HMAC 堆疊損毀：獨立雜訊，未處理。
- 超級慢動作 960 的 `B_960停止錄影` 轉場逾時：獨立問題，未查。

---

## 3. 根因的技術細節（已驗證）

### 3.1 預編譯 shader 的所在與載入路徑
- 位置：`/vendor/lib/libsomc_*rsc.so`（alfort、bordeaux、buttercake、canele、cheesescone、dars、marble、melonpan、mugichoco、pretzchoco、raisin、shortcake、spica、sumomo、toppo、yummy）。
- 內容：AES-256-CBC 加密的資料；解密後是「格式碼 0x8740 + 長度 + 程式二進位」，交給 `glProgramBinary`。
- 使用者：`libsomc_alfort.so`、`libsomc_raisin.so` 等功能庫，經 `libsomc_chokoballcmn.so`（GL/CL 資源池）；`libexcal_system.so`（cald 的 `CkbMgr::precompileThreadFunc`）在 provider 啟動時預編譯。整個系統只有這條相機管線用它們（已查相依關係）。
- 失敗的模組：`alfort`（對焦統計，Device ID 61）與 `raisin`（ModuleRaisin::init）。

### 3.2 二進位格式（舊 Sony vs 新驅動）
- 共同點：魔術字 `0xb10bcace`，版本 `0xb`，區段表在 +0x50，每筆 32 位元組。區段類型 2/4/5/3 作用一致。
- 差異（標頭）：區段數 13 → 10；+0x20 版本字 `0x1e → 0x20`；+0x2c 版本雜湊 `0xb4a0ccc2 → 0xa5aec842`。
- 差異（type 2 表）：w0/w6/w8/w9 = `0x1e/0x38/6/0x21c` → `0x20/0x39/3/0x05040001`（0x21c = 540，0x05040001 = 晶片 ID）。
- 差異（區段）：舊有 type 6（每階段一個空區段），新沒有；後段類型編號 10→9、11→10。

### 3.3 版本檢查（`QGLCLoadProgramBinary` → `0x7829e8`，已反組譯）
依序檢查，任一不符即失敗：
1. 長度 ≥ 0x50，且 +0x1c 等於實際長度。
2. 魔術字 `0xb10bcace`，版本 `0xb`。
3. +0x14 的 `& 0xfe00` ≤ 0x900。
4. **+0x2c 必須等於編譯器內建版本字串的雜湊**（`EV031.32.02.09` → `0xa5aec842`）。
5. **+0x24 必須等於整份內容（清零該欄位後）的完整性雜湊**。

雜湊函式（已還原，對 2 個版本字串與 70 個 Sony blob、新驅動樣本全部吻合）：
```
h = 0; for each byte b: x = h ^ b; h = ROTL32(x, 7)
```
- `EV031.25.03.00` → `0xb4a0ccc2`（= Sony blob +0x2c）
- `EV031.32.02.09` → `0xa5aec842`（= 新驅動 +0x2c）

### 3.4 失敗的嘗試（記錄以免重複）
- 只改標頭第 3、9 個字，或把 blob 包進新驅動的 zlib 容器：仍全部失敗（不過第 4 項檢查）。
- 偽造版本雜湊 + 重算完整性雜湊：通過檢查，但 provider 在 `libllvm-glnext` 的解析階段 SIGSEGV（讀到無效指標）。**不可用**，兩版內容結構不相容。
- 轉換原型（改區段類型、版本常數、加 type 6 略過）：通過版本檢查，但全部 `link_status=0`，provider 之後當機。**未完成**。

### 3.5 驅動版本對照
| 來源 | 編譯器版本字串 | 雜湊 | 用途 |
|---|---|---|---|
| XZ1 原廠 Sony blob | `EV031.25.03.00` | `0xb4a0ccc2` | Sony 預編譯 shader |
| XZ1 新 yoshino-common（`78e38ac`，目前建置） | `EV031.32.02.09` | `0xa5aec842` | 目前裝置 |
| I4293 原廠（SDM660） | `EV031.27.05.02` | — | 不同晶片，無 ckb |

---

## 4. 驗證結果（實機）

| 測試 | 舊 32 位元庫 | 新驅動（目前） |
|---|---|---|
| `test_camera.py -c` 第 1 輪 | ✅ 通過（拍照、拍照選項、影片、超級慢動作） | ❌ 拍照卡住（`B_模式通用` 逾時） |
| `Ckb apply fail` 次數 | 0 | 845 |
| `initShaders glError` | 0 | 3 |
| Aperture 拍照 | 正常照片（3 MB，3792×5056） | 純綠色照片（366 KB） |
| provider 穩定性 | 無崩潰（Fatal signal 0） | 無崩潰（但拍照失敗） |

注意：
- 舊庫的測試只做了 **1 輪**（完整流程），沒有多輪穩定性測試。
- 「舊 32 位元 + 新 64 位元」混用：實測可運作，但是手動替換，未放進建置，重開機後長時間行為未測。

---

## 5. 舊 32 位元 GPU 函式庫清單（修法所需的 19 個檔案）

來源：`git show 78e38ac^:proprietary/vendor/lib/<檔案>`（`vendor/sony/yoshino-common`）。
- 第一組（驅動核心，12 個）：
  `egl/eglSubDriverAndroid.so`、`egl/libEGL_adreno.so`、`egl/libGLESv1_CM_adreno.so`、`egl/libGLESv2_adreno.so`、`egl/libq3dtools_adreno.so`、`egl/libq3dtools_esx.so`、`egl/libQTapGLES.so`、`libCB.so`、`libgsl.so`、`libllvm-glnext.so`、`libllvm-qcom.so`、`libadreno_utils.so`
- 第二組（OpenCL/C2D/RenderScript，7 個）：
  `libOpenCL.so`、`libC2D2.so`、`libc2d30_bltlib.so`、`librs_adreno.so`、`librs_adreno_sha1.so`、`libRSDriver_adreno.so`、`libbccQTI.so`

只換第一組會讓 provider 在 `CLContextEGL::onInit` 崩潰（OpenCL 版本混用），兩組都要換。

舊檔 md5（供核對）：
- `egl/libGLESv2_adreno.so` = `4392692ec72a37670691dcb02ca55076`
- `libllvm-glnext.so` = `d9cf4288219b6ce9d70fc7bef0933d78`
- `libCB.so` = `5124162a…`（新版）；舊版請由 git 重新取得核對。

新版（目前建置，`/home/h/lineageos/out/target/product/poplar/vendor/lib/`）md5 已核對：
- `egl/libGLESv2_adreno.so` = `f780fe2c…`，`libllvm-glnext.so` = `1283d0df…`，`libCB.so` = `5124162a…`，`libgsl.so` = `17558b9a…`

---

## 6. 目前裝置狀態

- 測試裝置序號：`BH904YZF9A`，核心 `4.19.325-cip136-st20-perf-gf8c336dbc438`，版本 `24.0-20261119-UNOFFICIAL-poplar`。
- GPU 函式庫：**新驅動**（與建置一致，15 個檔案 md5 核對通過；舊版 4 個多餘檔已刪）。
- SELinux：Enforcing。
- 已移除：所有除錯用的 `glshim.so`、`lab.so`、provider rc 修改（已還原）。
- 測試照片與截圖已刪除（副本在 `.tmp/aperture/`）。
- 目前狀態下，相機拍照會卡住（Sony 相機）或變綠（Aperture）。

---

## 7. 建置相關（已完成的變更）

- `vendor/sony/yoshino-common/yoshino.mk`：boot control HAL（`android.hardware.boot-service.qti`）的加入已還原到已提交狀態（`git checkout`）。該套件對 A/B 分區沒有用（此裝置 `ro.build.ab_update=false`，分區只有單一 boot/system/vendor）；移除後開機正常，vold 只記錄 `Error getting bootctrl`，無 vold-failed。
- 該次編譯（`lineage_poplar-cp2a-userdebug`，25 分鐘）產出的 vendor/system/boot 已刷入裝置，sha 與建置一致。
- 提交 `78e38ac` 是造成驅動不相容的來源，**尚未修改**。
- 本調查中沒有在任何 repo 做 commit。`git status` 中 `AGENTS_build.md`、`md/` 下的變更是既有狀態，非本次產生。

---

## 8. 其他韌體的調查結果

| 韌體 | 平台 | 有無 ckb 預編譯 shader | 有無明文 GLSL（ckb 相關） | 備註 |
|---|---|---|---|---|
| G8342 TW 47.2.A.11.228-R3C（XZ1） | msm8998，Adreno 540，EV031.25.03.00 | 有（加密，`libsomc_*rsc.so`） | 無（kernel/oem 0；vendor 83 次，全在 Adreno/Vulkan/Qualcomm 相機庫；system 3695 次，全在一般元件） | 與我們的 blob 逐位元組相同（`.rodata` 比對） |
| H8216 UK 52.1.A.3.49-R8C（XZ2） | SDM845 | 有（16 個 `libsomc_*rsc.so`，熵高，全加密） | 無（ckb 相關 0；`attribute vec3 vPosition` 範例 shader 是一般 Java 資料） | 解包工具 `.tmp/xz2/sin2raw` 可用，LZ4 區塊 `0xCAC5` |
| I4293 TW 53.1.A.3.105-R4C | SDM660，Adreno 512，EV031.27.05.02 | **無**（沒有 `libsomc_*`、`libexcal_*`、`libcammw*`） | — | 相機架構不同，無直接用途 |

**結論**：Sony 的 ckb 預編譯 shader 是 Sony 相機管線專用、加密、綁定特定驅動版本。沒有通用替代，也沒有明文 GLSL 原始碼。

---

## 9. 還原 shader 為 GLSL 的可行性

- **工具**：REA 的 Ghidra 12.1.4 沒有 Adreno 指令集模組（只有 ARM/AArch64/Hexagon/x86 等），**無法反組譯 GPU 指令**，但 REA 對 Sony 的 ARM 程式碼（載入器、解密、雜湊）很有用。
- **GPU 指令解碼**：已建置 Mesa freedreno 的 Adreno 540 解碼器 `.tmp/ir3/disasm540`。依原廠 ARM 載入器離線抽出 Alfort 73 筆及 Raisin 68 筆共 141 個程式、423 個階段，原有 124 筆獨立傾印均逐位元組吻合。
- **GLSL 還原**：Alfort 73 筆與 Raisin 68 筆均有 GLSL 頂點與片段對應，合計 133 種搭配通過本機 Mesa GLES 編譯與連結。XZ1 的新舊 32 位元 Adreno 驅動實測均以 GLES 2 請求取得 GLSL ES 3.20，並成功匯出全部 141 筆。用舊驅動重編的 binary 與 Sony 原廠比對，20 筆片段指令相同，其中 12 筆三個階段指令全相同，完整 binary 相同數為 0。程式對應及實機比對見 [GLSL 還原記錄](camera_shader_glsl/README.md#xz1-實機-program-binary-比對)。
- **驗證思路**（未完成）：用舊驅動編譯還原的 GLSL，與 Sony 原二進位逐位元組比對。前提未驗證：(a) 同一份 GLSL 兩次編譯是否確定性；(b) 寫法不同時指令是否會不同；(c) Sony 是否用了特殊編譯選項。
- **已驗證的一點**：5 組簡單 shader 在新舊驅動下，**指令區位元組相同**，只有外層結構不同。
- **外層格式轉換器**（`.tmp/lab/`）：type 2 區段的表格轉換規則已用 15 組成對資料驗證；名稱池（type 5）、資源區塊（type 4）、新格式中 0x996560cc 這類雜湊欄位的來源尚未解。

**判斷**：技術上可行，但工作量大；若只要相機能用，**退回舊 32 位元庫是已驗證、最快的做法**。

---

## 10. 工作目錄與產物（`/home/h/tmp/SemcCameraUI/.tmp/`）

| 路徑 | 內容 |
|---|---|
| `lab/` | GL 實驗工具（`lab.so`、`cases/c1-c5`、`out/` 成對二進位、`oldlibs/`、`oldlibs2/`、`run_cases.sh`） |
| `glshim/` | GL 錯誤攔截庫原始碼（`glshim.c`，含傾印與格式實驗模式） |
| `shdump/`、`shdump2/` | 第一批為 Alfort 70 筆，第二批前 54 筆為 Raisin、後 16 筆為重複 Alfort，另有新驅動原生二進位 `native01.bin` |
| `drv_old/` | 舊版 `libllvm-glnext`、`libGLESv2_adreno`、`libCB` |
| `fwscan/` | G8342 韌體掃描結果（`glsl_*.txt`、`names_*.txt`、`stock/` rsc 原檔） |
| `xz2/` | H8216 韌體解包：`sin2raw`（轉換器）、`vendor_xz2.raw`（1 GB）、`libs/` |
| `i4293/` | I4293 vendor 解包（`vendor_i4293.raw`，約 0.9 GB） |
| `ir3/` | Mesa Adreno 540 解碼器、批次指令擷取工具，以及 `sony/`、`sony2/` 兩批反組譯 |
| `aperture/` | Aperture 測試照片（`photo.jpg` 綠色、`photo_oldlibs.jpg` 正常）與截圖 |
| `test_camera_*.log` | test_camera 測試紀錄（`test_camera_oldlibs2.log` 為舊庫通過的完整紀錄） |

大型暫存（`vendor_xz2.raw`、`vendor_i4293.raw`）可在不需要時刪除以釋放空間。

---

## 11. 未驗證／待決事項

1. **舊 32 位元庫正式併入建置**：尚未做。需要決定：只換 32 位元（19 個檔案）還是整組；修改 `vendor/sony/yoshino-common` 的 blob 清單與 `extract-files.py`；重編與長時間穩定性測試。
2. 舊庫混用新 64 位元庫的長時間行為未測；多輪測試未做。
3. 後鏡頭偶發偵測失敗（CCI NACK）的硬體／電源原因未證實。
4. VA 耗盡（provider 長跑）的根本修法未找到。
5. 超級慢動作 960 轉場逾時、secd HMAC 堆疊損毀：未查。
6. Alfort、Raisin 已全部在 XZ1 以新舊驅動匯出 program binary，尚待逐像素比對原廠輸出，以及整合 HAL 後執行 `test_camera.py -c`。
7. cacao 的 `8ce41f1` 尚未推送；`libcammw_util` 的建置修正狀態需以 git 確認。
8. Aperture 是否也走 GL 預覽：只推論，未檢查其 APK。
