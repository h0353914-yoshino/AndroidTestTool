# 交接：libexcal_hal_ctrl_plugin.so 重建（第十三批起）

給接手的 AI。整體規劃與目前狀態見 [hal_ctrl_rebuild_plan.md](hal_ctrl_rebuild_plan.md)，逐批紀錄見 [hal_ctrl_rebuild_log.md](hal_ctrl_rebuild_log.md)。
專案根目錄：`/home/h/tmp/AndroidTestTool`（下文路徑皆相對於此）。

## 1. 目標與現況

把 poplar 的原廠 `libexcal_hal_ctrl_plugin.so`（32 位元 ARM Thumb-2）逐函式還原成 C++ 原始碼。

| 項目 | 內容 |
|---|---|
| 原廠庫（唯讀） | `.tmp/noise_probe/libexcal_hal_ctrl_plugin.so`，sha256 `30e4c1ca15c0b281a5f065f49beb9769fd3d12d12e6356b963276a5c12dfe8a5` |
| 重建原始碼 | `/home/h/lineageos/vendor/sony/camera/cacao/libexcal_hal_ctrl_plugin/{include,src}` |
| 缺少的匯出符號 | 231（開始第 9 批時缺 280，起始缺 538） |
| 尚未重建的函式 | 98 個位址，共 137,230 bytes |
| 驗證狀態 | 第 9–12 批的 49 個匯出與既有實作均通過模擬差分，實機驗證待完成 |
| 建置 | 還沒有 `Android.bp`；整顆庫不能替換原廠版本 |

## 2. 必守規則

- 先讀根目錄 `AGENTS.md`、`Camera/AGENTS.md`（6.1 還原原始碼）、`Camera/AGENTS_so.md`。
- 回覆、註解、文件用繁體中文（台灣）。
- 邏輯 100% 依原廠反組譯。不得添加原版沒有的檢查、回退、log 或匯出函式。
- 暫存只放 `.tmp/halctrl/`。不得使用 `/tmp`，不要搜尋整個磁碟。
- **不要提交、推送、開分支**（`~/lineageos/vendor/sony/camera` 及子模組不交給 AI 管理）。
- 本批工作**不需要碰手機**。不要執行 adb。
- 不得修改驗證工具來讓測試通過：`diff_*.py`、`diff_*.sh`、`annotate.py`、`make_packs.py`、`Camera/tools_Libcacao/simverify/emu.py`。若確認工具本身有錯，先向使用者說明再改。
- 不可針對測試輸入寫特判。

## 3. 本批工作

資料包已預先產生（反組譯已解析呼叫目標、字串與 GOT 符號，附 Ghidra 偽碼與本庫無名內部函式）。每個 `packNN.md` 配一份 `packNN_syms.txt`。**不含** Debug 類別。

| 順序 | 目錄（`.tmp/halctrl/` 下） | 內容 | 已通過匯出 | 剩餘位址 | 剩餘 bytes | 尚有待處理的資料包 |
|---|---|---|---:|---:|---:|---:|
| 1 | `packs9A/` | 非影像參數、≤700 bytes（含前幾批跳過者） | 18 | 17 | 5,584 | 5 |
| 2 | `packs9C/` | `CammwCameraBayerBase`／`Platform`、≤700 bytes | 22 | 24 | 10,172 | 8 |
| 3 | `packs9B/` | 非影像參數、>700 bytes（狀態機、串流、metadata） | 5 | 18 | 22,480 | 7 |
| 4 | `packs9D/` | 影像參數運算、>700 bytes | 4 | 14 | 30,180 | 6 |

剩餘位址與 bytes 皆以原廠函式起點去重。部分資料包仍含已通過的入口，續做前請核對 `.tmp/halctrl/batch{9,10,11,12}_done.txt`。逐符號跳過原因見各批 `_skipped.txt`，最新盤點見 `.tmp/halctrl/batch13_remaining.txt`。

另有 Debug 類別 22 個、約 68.7 K（清單 `.tmp/halctrl/batch9_debug.txt`，尚未產生資料包）。其中 `CammwCameraBayerPlatform::Debug::updateSnapshotDebugData`（49 K）與 `HalCtrl::Debug::updateSnapshotDebugData`（17.5 K）是單調的欄位輸出，建議另案處理（可考慮寫腳本由反組譯產生）。

建議照順序做。下一輪從第 13 批開始，每輪使用新的批次編號。

重新產生資料包（缺少清單變動後）：

```bash
cd /home/h/tmp/AndroidTestTool/.tmp/halctrl && PYTHONDONTWRITEBYTECODE=1 python3 batch.py 0 700 '^excalibur::' > mybatch.txt && PYTHONDONTWRITEBYTECODE=1 python3 make_packs.py mybatch.txt mypacks 6
```

`batch.py` 依 `partial_abi.log` 判斷缺哪些，先跑過 `run_all.sh` 才是最新的。

## 4. 做法

1. 一次處理一包。新檔命名 `src/excal_batch<N>_pack<MM>.cpp`，不改既有原始碼檔。
2. 寫法照 `src/excal_hal_ctrl_medium.cpp`、`src/excal_batch7_pack03.cpp`：`extern "C"` 加 `__asm__("mangled 名稱")`、以位元組偏移存取物件、不宣告類別、log 巨集可複製。
3. 反組譯中的 `GOT:_ZTV...` 是取匯出 vtable 位址：`extern "C" const uint8_t x[] __asm__("_ZTV...");`，物件寫入 `x + 8`。
4. 本庫無名內部函式（例如 `Array::operator[]`，含自己的越界 log）寫成檔內匿名 namespace 的輔助函式，不可當外部呼叫。
5. 匯出符號跨檔不可重複定義；同一位址的別名符號都要匯出。
6. 同族函式（只差常數）先做通一個，再寫成檔內模板套用，逐一核對差異。
7. 通過的符號逐行附加到 `.tmp/halctrl/batch<N>_done.txt`；跳過的寫到 `batch<N>_skipped.txt` 並註明原因。

編譯單一包：

```bash
cd /home/h/tmp/AndroidTestTool && ~/lineageos/prebuilts/clang/host/linux-x86/clang-r596125/bin/clang++ --target=armv7a-linux-android -mthumb -O2 -fno-vectorize -fno-slp-vectorize -fPIC -ffreestanding -Wall -Wextra -Werror -shared -nostdlib -Wl,--hash-style=sysv /home/h/lineageos/vendor/sony/camera/cacao/libexcal_hal_ctrl_plugin/src/excal_batch13_pack01.cpp -o .tmp/halctrl/b13p01.so
```

驗證單一包（兩種都要過）：

```bash
cd /home/h/tmp/AndroidTestTool && PYTHONPATH=.tmp/halctrl/portdeps PYTHONDONTWRITEBYTECODE=1 timeout 300 python3 -u .tmp/halctrl/diff_strict.py .tmp/halctrl/b13p01.so .tmp/halctrl/packs9A/pack01_syms.txt .tmp/halctrl/batch13_void.txt
```

```bash
cd /home/h/tmp/AndroidTestTool && PYTHONPATH=.tmp/halctrl/portdeps PYTHONDONTWRITEBYTECODE=1 timeout 300 python3 -u .tmp/halctrl/diff_fuzz.py .tmp/halctrl/b13p01.so .tmp/halctrl/packs9A/pack01_syms.txt .tmp/halctrl/batch13_void.txt 80
```

（`batch13_void.txt` 不存在時先建立空檔。）

## 5. 驗收（回報前必做）

```bash
bash /home/h/tmp/AndroidTestTool/.tmp/halctrl/diff_batchN.sh 13
```

它會檢查：原始碼沒有定義未列入通過清單的匯出符號、嚴格差分、隨機狀態差分。結束碼 0 才算過。

接著跑整套（批次 9 以後有 `batch<N>_done.txt` 就會自動納入）：

```bash
bash /home/h/tmp/AndroidTestTool/.tmp/halctrl/run_all.sh
```

缺少的匯出數量看 `.tmp/halctrl/partial_abi.log` 開頭。

通過後：

1. 在 `hal_ctrl_rebuild_log.md` 末尾加一段本批紀錄（通過數、bytes、跳過原因、覆蓋不足處、缺少匯出數），並更新 `hal_ctrl_rebuild_plan.md` 第 11 節的數字。
2. 更新本檔第 1、3 節的數字。

## 6. 前幾批踩過的坑

| 問題 | 做法 |
|---|---|
| 誤判 `void`：返回前最後寫 r0 的是某個呼叫的回傳值，其實不是 void | 只有所有返回路徑的 r0 都不承載有意義的值才可列入 `batch<N>_void.txt`，依據寫到 `batch<N>_void_evidence.txt`。Ghidra 寫 `void` 不算依據 |
| Ghidra 偽碼的型別與參數個數常錯 | 一律以反組譯為準 |
| 差分對未知外部／虛擬呼叫只比 r0、r1 | 第 3 個以上參數、堆疊參數、64 位元值、浮點要逐條對照；轉送類可參考 `diff_forward.py` |
| 多數情境「兩邊都 fault」，通過不代表驗過 | 看輸出的有效組數與覆蓋率；覆蓋低的分支列為需人工核對 |
| 未通過的函式留在原始碼，缺少數量虛高 | 回報前移除定義與因此未使用的輔助函式 |
| 輸出指標與堆疊參數指向同一位址，編譯器重排寫入造成假差異 | `diff_strict.py` 已避開；自寫測試時注意 |
| 模擬器執行原廠 `vseleq.f64` 會 fault（`calcLscPosInfo`） | 該類函式需另找驗證方式（裝置端比對），不可因無法比對就當通過 |
| 例行 fuzz 沒有有效組或覆蓋很低（開關埠、RAW 快照、部分影像參數） | 另寫定向差分並在紀錄列明；沒有任何有效組的實作移除 |
| 原廠的堆疊金絲雀沒有重現 | 屬已知差異；日後寫 `Android.bp` 時再決定 stack protector 旗標 |
| `diff_strict.py` 把匯入資料符號固定到替身位址 | 比對本庫表格內容時參考 `msgtable_check.py` 的做法 |

各批跳過清單：`.tmp/halctrl/batch5_skipped.txt` ～ `batch12_skipped.txt`。其中多項是舊資料包缺內部函式或未解析尾端跳轉所致，本次資料包已修正。

## 7. 後續（不在本批）

- 外部基底類別的完整佈局與正式標頭（目前以位元組偏移寫死）。
- 資料表、4 個 `excal_pal` vtable 的匯出屬性差異（見 `partial_abi.log`）。
- `Android.bp`、整顆替換、上機測試矩陣（`hal_ctrl_rebuild_plan.md` 第 7 節）。
- 完成後併入 RAW 改動，移除 `cacao/libexcal_hal_ctrl_plugin_shim`。

## 8. 其他工作狀態

- RAW10 功能（另一條線）已提交在 `~/lineageos/vendor/sony/camera/cacao` 的分支 `lineage-24.0_raw`（4756575，未推送），交接見 `.tmp/RAW10_HANDOFF.md`。
- 本重建的原始碼在兩份原始碼樹都是**未追蹤檔案**，沒有提交。
