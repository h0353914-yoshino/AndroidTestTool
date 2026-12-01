# a17：libsdmextension（Sony vs ederevx）比對（2026-11-12）

> **【已結案（歸檔）】** 結論：Sony 版 libsdmextension 與源碼版 core 不配對，ederevx 版可配對（見「三種狀態的行為比較」）。文末提到的 `md/a17_libsdmextension_重建狀況與待辦.md` 目前不在 Notes 內。

## 2026-11-12 ederevx 原廠 SDM 庫比對（來源：github.com/ederevx/proprietary_vendor_oneplus_msm8998-common-4-19 @ lineage-23.2-msm8998-4.19，淺層複製到 .tmp/ederevx/blobs）
| 檔案 | ederevx 大小 / 匯出符號 | Sony yoshino 大小 / 匯出符號 | 符號差異 |
|---|---|---|---|
| lib64/libsdmextension.so | 360,144 B / 585 | 366,008 B / 586 | 僅 1 個 libc++ 樣板實例化不同 |
| lib64/libsdm-disp-vndapis.so | 95,760 B / 159 | 94,160 B / 159 | 無 |
| lib64/libsdm-color.so | 260,704 B / 438 | 267,240 B / 438 | 僅 1 個 libc++ 樣板實例化不同 |
| lib64/libsdm-diag.so | 119,992 B / 145 | 123,376 B / 145 | 無 |
| lib64/libhdr_tm.so | 119,168 B / 60 | 118,824 B / 60 | 無 |
- 三者 NEEDED 相同(libsdmextension:libsdmutils、libc++、libc、libm、libdl)。
- 字串差異:Sony 版含 "SDM-EXTENSION Version: Date: %s, Commit: %s, Change: %s" 與 10/31/19 日期;ederevx 版含 "sdm.strategy.blit"(Sony 版無)。
- 結論:匯出 API 幾乎完全相同 → 「介面不相容」的假說證據變弱。差異可能在內部行為(strategy blit 路徑、CacheManager/ResourceImpl 實作)或結構體版型,無法僅由匯出符號判定。
- 待辦:(a) 以 ederevx 版 libsdmextension 替換測試 Error=2 迴圈是否消失(成本低,可直接做);(b) 若仍失敗,反組譯比對 CreateStrategyExtn/GetNextStrategy 的實作差異。

## 2026-11-12 14:55 ★ 以 ederevx 版 libsdmextension.so 替換 → 合成錯誤迴圈消失
- 裝置:/vendor/lib64/libsdmextension.so 由 Sony 版(366,008 B,sha1 e8ce23da…)換成 ederevx 版(360,144 B,sha1 2d746945…),recovery 內推送,權限/標籤沿用 vendor_file;Sony 原檔備份於 .tmp/sdm_orig/libsdmextension.sony.so。
- 結果(開機後約 2 分鐘,logcat 全量統計):GPU target 錯誤 0、Prepare failed 0、strategies exhausted 0、GPU fault/hang 0、system_server 崩潰 0;sys.boot_completed=1;前景為 Setup Wizard 的 NetworkSetupActivity。
- 對照:Sony 版擴充 + 源碼 core → Prepare failed 1390 次、exhausted 695 次;完全移除擴充 → 同樣 0 次錯誤。
- 結論:問題是 Sony libsdmextension 與源碼 core 不配對;ederevx 版可配對。B5 項(移除 libsdmextension)應改為「改用 ederevx 版 libsdmextension」。
- 注意:此檔來自 OnePlus 映像(ederevx 的 msm8998 4.19 blob 倉庫),非 Sony 原廠;授權與來源需確認後才能進正式提交。目前仍屬【裝置】推送,重刷 vendor 後會被覆蓋,需正式納入 proprietary-files 才能持久。
- 待辦:截圖確認畫面;長時間穩定度;確認 libsdm-color/libsdm-disp-vndapis 等 Sony 版是否也需換成 ederevx 版(目前仍是 Sony 版,API 相同但內部可能不同)。

## 2026-11-12 libsdmextension 反編譯比對（llvm-objdump aarch64；.tmp/dis/）
- 共同函式 913 個,相同 40 個、不同 873 個 → 兩者不是同一版建置。
- 僅 ederevx 有:vsnprintf 呼叫、sdm.strategy.blit 字串(blit 策略路徑);僅 Sony 有:Debug::GetSimulationFlag 呼叫、"SDM-EXTENSION Version … 10/31/19" 橫幅。
- StrategyImpl::Start:Sony 的層數上限判斷為 33(cmp #0x21),ederevx 為 32(cmp #0x20);兩者的 StrategyImpl 內部狀態偏移不同(Sony 0x15c0 系列 / ederevx 0x1680 系列)→ 內部結構版型不同。
- GetNextStrategy 開頭結構相近,但全函式差異未逐行比對。
- 待辦:找出源碼 core 的 kMaxSDELayers 值,確認 33/32 哪個與源碼 core 的 layer 陣列相符;逐函式比對 GetNextStrategy、TrySDEOnly、ResourceImpl::PreConfig 的分支。

## 2026-11-12 ederevx 版 libsdmextension 來源
- 來源:ederevx/device_common 的 proprietary-files.txt 標頭 "OnePlus/OnePlus5/OnePlus5:10/QKQ1.191014.012/2010292059"(OnePlus 5 原廠 Android 10 映像,未另行 pin)。libsdmextension 條目(第 540 行)不是 pinned 項目,沿用此來源。
- 同一批的 libsdm-color/libsdm-diag/libsdm-disp-vndapis 也來自此映像;libhdr_tm 等同。
- 此 blob 在 ederevx/proprietary_vendor_oneplus_msm8998-common-4-19 的提交 fd57b2a(2026-10-17,RIL 修正)一併重新加入;該提交訊息未說明 libsdmextension 的來源版本。
- 注意:OnePlus 5 與 Sony 的 yoshino 同為 msm8998 但不同機型與不同 SDM 建置;此檔對應的是 OnePlus 的 Android 10 SDM 版本,與我們源碼 core 配合較佳的原因需另行驗證。
- 授權:屬 OnePlus 原廠 proprietary 二進位,使用前需確認授權條款。

## 2026-11-12 Sony 版 libsdmextension 來源
- 來源:device/sony/yoshino-common/proprietary-files.txt 標頭 "All proprietary files from this list, unless pinned and noted otherwise, are from G8342 (47.2.A.11.228 - Customized VN)"。libsdmextension.so(第 624 行)未標 pin,沿用此來源。
- sha1 e8ce23da…,與同一清單的 libsdm-diag(db4c495e…)、libsdm-disp-vndapis(92fe3602…)、libsdmcore(a388e9c7…)同源,即 G8342 的 Sony 原廠映像(Android 9 系)。
- 注意:清單中 libsdmcore 也是同來源 Sony 預編(a388e9c7…);我們先前以源碼版取代的就是這一組。
- 提交紀錄:檔案於 vendor/sony/yoshino-common 的 0f4464f(2026-10-23)一併加入,該提交訊息未列來源 build,以清單標頭為準。

## 2026-11-12 三種狀態的行為比較(源碼 core 固定)
| 狀態 | 來源 | 實測 | 行為 |
|---|---|---|---|
| A. Sony 擴充 | G8342 A9 原廠 47.2.A.11.228 | Prepare failed 1390、exhausted 695、開機未完成 | 策略失敗,無法合成 |
| B. ederevx 擴充 | OnePlus 5 A10 QKQ1.191014.012 | 錯誤 0、boot_completed=1、進 Setup Wizard | 正常 |
| C. 無擴充 | (移除) | 錯誤 0、boot_completed=1 | 純 GPU 合成,無硬體策略 |
- 匯出 API:A/B 相同(585/586 符號,差異為樣板實例化)。
- 呼叫的外部函式:B 另有 ResourceImpl/BlitResourceImpl 建構子與 vsnprintf(blit 資源路徑與日誌);A 只有 __vsnprintf_chk、無 blit 路徑。
- 函式層:913 個共同函式僅 40 個相同;StrategyImpl 內部狀態偏移與層數上限(A=33、B=32)不同。
- 「原始設計」:源碼樹中沒有 extension 原始碼,無法以源碼為基準;此處以 A/B 二進位本身的行為為準。

## 2026-11-12 兩版 libsdmextension 關鍵函式差異(結構相似度,指令序列 SequenceMatcher)
| 函式 | 相似度 | 指令數 ED/Sony | 觀察 |
|---|---|---|---|
| StrategyImpl::GetNextStrategy | 0.73 | 104/104 | 邏輯幾乎相同(差異為框架設定與位址) |
| StrategyImpl::TryFullSDE | 0.58 | 120/117 | 中度差異 |
| CacheManager::IsLayerChanged | 0.71 | 25/23 | 小差異 |
| StrategyImpl::TrySDEOnly | 0.43 | 348/466 | 大差異 |
| StrategyImpl::TryPartialFB | 0.46 | 340/378 | 大差異 |
| StrategyImpl::Start | 0.25 | 296/169 | 最大差異;Sony 版層數判斷 33、狀態初始化方式不同 |
| ResourceImpl::PreConfig | 0.39 | 611/562 | 大差異 |
| ResourceImpl::Config | 0.37 | 398/351 | 大差異 |
- 結論:策略選擇入口 GetNextStrategy 本身相同;真正的差異在 Start(初始化與層數上限)與被呼叫的 TrySDEOnly、TryPartialFB、ResourceImpl::Config/PreConfig。
- 待辦:列出 GetNextStrategy 的實際被呼叫函式(目前以 <T> 正規化遮蔽),逐一對應兩版後比較回傳錯誤碼的路徑。

## 2026-11-12 GetNextStrategy 呼叫對照
- 直接 bl 呼叫(兩版相同、順序相同):StrategyImpl::GetStrategyTableIndex、memcpy、StrategyImpl::Reset ×2、__stack_chk_fail。
- 間接呼叫 blr ×2(兩版都有);目標由查表決定,尚未解析。
- GetStrategyTableIndex 差異:
  - 讀取模式欄位 ED: [this+0x17bc];Sony: [this+0x17b4](同一角色、不同偏移,表示 StrategyImpl 內部版型不同)。
  - 兩版都會呼叫 AreLayersScaled,並檢查 [this+0x15c0]==0x20 與旗標位元組 [this+0x1685]。Sony 版的表格索引計算為 w10 乘 8 的位址偏移(add x13,x19,w10,uxtw#3)。
- 下一步:找出寫入 0x17bc(ED)與 0x17b4(Sony)的位置與值,並解析 blr 的表格目標。

## 2026-11-12 REA(Ghidra 12.1.4)反編譯比對 — 更正與結果
- 更正:先前「Start 層數上限 Sony=33、ederevx=32」有誤。REA 反編譯顯示兩版都是 `if (count < 0x21)`(即 count ≤ 32 才初始化),判斷相同。
- GetNextStrategy:兩版 REA 偽碼邏輯完全相同(SAFE mode 判斷 `0x10 < app_layer_count`、表格索引 `GetStrategyTableIndex`、0x228 位元組表格項目、迴圈呼叫函式指標、Reset)。差異僅 Ghidra 把同一 GOT 槽標成 __Znwm / __ZdlPv。
- StrategyImpl::Start:邏輯相同;兩版都呼叫 IsFrameAnimating、ApplyROI、UpdateLayerStats、InitSDEOnly,回傳 0 或 2。
- 內部版型差異(真正差異):與 GetStrategyTableIndex 的 0x17bc(ED)/0x17b4(Sony) 一致,所有後段成員在 ED 比 Sony 多 +8 位元組:
  - 模式欄位 0x17bc vs 0x17b4
  - HDR 旗標 0x1aa8 vs 0x1aa0;向量 0x1ac0 vs 0x1ab8
  - CacheManager 參數 0x1a88 vs 0x1a80;0x1a80 vs 0x1a78
  - 0x1ba0 vs 0x1b98
  → 15d0 與 17b4 之間,ED 版多了一個 8 位元組成員。
- 解讀:StrategyImpl 由擴充內部配置,只要該 blob 內部一致,單靠內部偏移不同不會造成介面錯誤;真正的互通點是核心的 StrategyInterface 虛表與 HWLayersInfo/StrategyConstraints 結構。
- 待辦:(a) 比對 StrategyInterface 虛表順序與 HWLayersInfo 的使用;(b) 反編譯 TrySDEOnly、TryPartialFB、InitSDEOnly、ApplyROI 的分支,找出 Sony 版回傳錯誤的位置。


## libsdmextension.so 重建狀況（已搬移）

重建狀況、覆蓋統計、剩餘待辦與完整批次紀錄已整理至 `md/a17_libsdmextension_重建狀況與待辦.md`。

