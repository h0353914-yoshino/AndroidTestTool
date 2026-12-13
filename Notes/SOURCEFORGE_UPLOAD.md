# OrangeFox 上傳到 SourceForge

專案：`sony-xperia-xz1-evolution-x`　帳號：`h0353914`
網頁：https://sourceforge.net/projects/sony-xperia-xz1-evolution-x/files/OrangeFox/

用 SSH 金鑰上傳，不需要把密碼交給任何人或程式。

## 一次性設定（已完成 2026-11-26）

1. 產生專用金鑰（無密語，只用於上傳，不放進任何 git 倉庫）：

   ```bash
   ssh-keygen -t ed25519 -N "" -C "sf-upload-fox" -f ~/.ssh/sf_upload_ed25519
   chmod 600 ~/.ssh/sf_upload_ed25519
   ```

2. 把公鑰（`~/.ssh/sf_upload_ed25519.pub` 的整行）貼到
   https://sourceforge.net/auth/shell_services 的 SSH Keys 並儲存。
3. 核對主機指紋後寫入 known_hosts。官方指紋頁：
   https://sourceforge.net/p/forge/documentation/SSH%20Key%20Fingerprints/
   （`frs.sourceforge.net` 的 ED25519 為 `SHA256:209BDmH3jsRyO9UeGPPgLWPSegKmYCBIya0nR/AWWCY`）

   ```bash
   ssh-keyscan -t ed25519,rsa frs.sourceforge.net > .tmp/sf_hostkeys.txt
   ssh-keygen -lf .tmp/sf_hostkeys.txt     # 和官方頁面逐項比對後才加入
   cat .tmp/sf_hostkeys.txt >> ~/.ssh/known_hosts
   ```

4. 測試連線：

   ```bash
   printf 'ls /home/frs/project/sony-xperia-xz1-evolution-x/OrangeFox\n' > sftp_cmd.txt
   sftp -i ~/.ssh/sf_upload_ed25519 -o BatchMode=yes -o IdentitiesOnly=yes \
        -b sftp_cmd.txt h0353914@frs.sourceforge.net
   ```

## 每次上傳

編譯輸出：`~/fox_16.0/out/target/product/<機型>/OrangeFox-R12.0-Unofficial-<機型>.img`
機型：`poplar`、`lilac`、`maple`

遠端路徑與檔名（沿用現有格式，日期換成當天，不會覆蓋舊檔）：

```
/home/frs/project/sony-xperia-xz1-evolution-x/OrangeFox/<機型>/OrangeFox-R12.0-16.0-<YYYYMMDD>-Unofficial-<機型>.img
```

```bash
cd ~/fox_16.0/out/target/product
D=20261126
SSHO="ssh -i $HOME/.ssh/sf_upload_ed25519 -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes"
BASE=h0353914@frs.sourceforge.net:/home/frs/project/sony-xperia-xz1-evolution-x/OrangeFox
for d in poplar lilac maple; do
  rsync -e "$SSHO" --progress -t "$d/OrangeFox-R12.0-Unofficial-$d.img" \
        "$BASE/$d/OrangeFox-R12.0-16.0-$D-Unofficial-$d.img"
done
```

驗證（比對大小）：

```bash
printf 'ls -l /home/frs/project/sony-xperia-xz1-evolution-x/OrangeFox/poplar\n' > sftp_cmd.txt
sftp -i ~/.ssh/sf_upload_ed25519 -o BatchMode=yes -o IdentitiesOnly=yes \
     -b sftp_cmd.txt h0353914@frs.sourceforge.net
```

網頁上的檔案清單可能要幾分鐘才會更新。

## 注意

- 上傳後檔案是公開的，上傳前先確認清單。
- 私鑰 `~/.ssh/sf_upload_ed25519` 不可進入 git、不可貼到對話；不再使用時，到 SourceForge 的 SSH Keys 刪掉 `sf-upload-fox` 那一把即可讓它失效。
- 這份文件含帳號名稱，若要提交到公開倉庫，請先改成佔位字串。
- lilac、maple 僅確認編譯成功；poplar 在 SO-01K 上測過，G8342 未測。
