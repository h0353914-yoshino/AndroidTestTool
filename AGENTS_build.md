# 編譯設定（LineageOS / AOSP）

LineageOS / AOSP 編譯（`m`、`mm`、`mma`、`make bacon`）前必須設定的環境變數與指令。
適用於 `~/lineageos/vendor/sony/camera/cacao/`、`~/lineageos/vendor/sony/camera/rsc/` 等 Native 編譯，以及 `Camera/tools_Libcacao/build_push_libcacao.py`。

總規範見 [AGENTS.md](AGENTS.md)；刷機見 [AGENTS_install.md](AGENTS_install.md)。

---

# 1. 必要環境變數

| 變數名稱 | 錯誤 / 預設值 | 正確值 |
|---|---|---|
| `CCACHE_EXEC` | （空） | `/usr/bin/ccache` |
| `USE_CCACHE` | （空） | `1` |

未設定時 ccache 不會生效，每次都是全量重編，耗時極長。

**務必用 `CCACHE_EXEC`，不要只設 `CC_WRAPPER`。**
原因：`build/soong/ui/build/sandbox_linux.go` 的 ninja nsjail sandbox 只在偵測到 `CCACHE_EXEC` 時，才會把 `~/.cache/ccache` 以 `-B`（read-write）掛進沙箱；只設 `CC_WRAPPER` 的話，快取目錄在沙箱內是唯讀，編到一半會出現：

```
ccache: error: failed to create temporary file for ~/.cache/ccache/tmp/xxx: Read-only file system
```

`CC_WRAPPER` 會由 `build/make/core/ccache.mk` 依 `CCACHE_EXEC` 自動推導，不必手動設定。

---

# 2. 編譯指令

用 `breakfast` 選擇產品（取代 `lunch`）。在互動終端機直接執行（第 1 節的變數已寫在 `~/.bashrc`）：

```bash
cd ~/lineageos
. build/envsetup.sh
breakfast poplar
mka bacon -j14
```

AI 代理或腳本等**非互動 shell** 必須包在 `bash -ic` 裡執行：

```bash
bash -ic 'cd ~/lineageos && . build/envsetup.sh && breakfast poplar && mka bacon -j14' < /dev/null
```

* 非互動 shell 不會載入 `~/.bashrc`，缺少 `CCACHE_EXEC`、`USE_CCACHE`、`ANDROID_HOME` 等變數，會和終端機的編譯環境不一致（見第 3 節）。
* Claude Code 的 shell 另外覆寫了 `grep`／`find` 函式，直接執行 `breakfast` 會出現 `Don't have a product spec`；`bash -ic` 開的子程序不受影響。
* `bash -ic` 開頭的 `cannot set terminal process group`、`no job control` 訊息可忽略。
* 全系統打包（`bacon` OTA / ROM 包）用 `mka bacon`；只編單一模組用 `m <模組名>`。
* `-j14` 為既定平行編譯數，不要自行更改。
* 指令列表沒有 `breakfast` 的產品時，先確認 `device/sony/poplar/lineage_poplar.mk` 存在。

---

# 3. 檢查編譯輸出

`m` / `mm` 開頭若出現 `"舊值" -> "新值"` 的箭頭格式，代表 Soong 偵測到環境變數或產品設定和上一次不同，會讓 `out/soong` 快取失效、重新分析整棵樹（`soong_build` 會吃到滿記憶體、跑上好幾分鐘）：

```
[100% 1/1] bootstrap blueprint
environment variables changed value:
   CC_WRAPPER ("" -> "/usr/bin/ccache")
   TARGET_RELEASE ("ap4a" -> "bp1a")
   USE_CCACHE ("" -> "1")
```

出現這個輸出代表這次或上一次的指令下錯了，常見原因：

* `TARGET_RELEASE` 和上次不同（例如上次 `ap4a`、這次 `bp1a`）。
* 忘記先 export `CCACHE_EXEC` 與 `USE_CCACHE`。

看到就要停下來，照第 2 節重下指令，不要在錯的設定上繼續編，產物也會是錯的。

---

# 4. ccache 檢查

編譯開始後確認 ccache 是否生效（cache hit 應隨編譯次數增加）：

```bash
ccache -s
```

---

# 5. 刷機

刷機（`twrp install`、fastboot）已移至 [AGENTS_install.md](AGENTS_install.md)。
