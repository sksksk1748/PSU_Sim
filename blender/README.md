# Blender 原始檔

網頁裡「畫質：高」用的 3D 模型是在這裡用 Blender 5.3 做的。
目前完成 **4.4 kW 52 V（dc52）**；12 V、BBU 和 TE 測試台架還是網頁內建的簡化模型。

![dc52](renders/dc52_open.jpg)

## 檔案

| 檔案 | 用途 |
|---|---|
| `dc52.blend` | 52 V 機種的 Blender 檔，可以直接打開修改 |
| `build_dc52.py` | 產生 `dc52.blend` 的腳本：零件位置和尺寸都和 `index.html` 的 `MODEL_B.build()` 一樣 |
| `lib/core.py` | 共用工具：座標換算、材質、倒角、印字貼圖、預覽算圖、匯出 GLB |
| `lib/parts.py` | 零件產生器：TO-247、散熱片、環形電感、變壓器、電容、IC、繼電器、C20 插座、風扇、外殼… |
| `export_glb.py` | 把（改過的）`.blend` 匯出成網頁用的 GLB |
| `build.ps1` | 用腳本重新產生全部 `.blend`、GLB 和預覽圖 |
| `textures/` | 從網頁匯出的 PCB 絲印和上蓋貼紙，只給 Blender 預覽用 |
| `renders/` | EEVEE 預覽圖 |
| `../models/dc52.glb` | 網頁載入的模型（Draco 壓縮） |
| `make_env.py` | 產生 `../models/studio_env.png`：網頁「畫質：高」用的攝影棚環境光，取自 Blender 內附的 studio HDRI（CC0，Poly Haven），存成 RGBM 編碼的 PNG |
| `../tools/build_artifact.ps1` | 產生 claude.ai artifact 版用的檔案（放在 `.artifact/`，不進 git）。artifact 不能提供 `.glb` 檔，也不能從其他網站下載 Draco 解碼器，所以它會從 `.blend` 重新匯出沒壓縮的 GLB，轉成 base64 存成 `models/dc52_glb.json` |

## 自己修改模型

1. 用 Blender 5.3 打開 `blender/dc52.blend`。
2. 修改。倒角是保留的 Bevel 修改器，匯出時才套用，所以可以照常調整。
3. 匯出成網頁用的 GLB，二選一：
   - 在 Blender 裡：**Scripting** 分頁 → **Open** → 選 `export_glb.py` → **Run Script**。
   - 在終端機：

     ```powershell
     & 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b blender\dc52.blend --python blender\export_glb.py
     ```
4. 重新整理網頁就會看到新的 `models/dc52.glb`。
   要更新 claude.ai 的 artifact 版，再執行 `tools\build_artifact.ps1`，把 `.artifact/` 裡的檔案發布上去。

手動改過 `.blend` 之後，就以 `.blend` 為準。**不要再執行 `build.ps1`**，它會用腳本重新產生 `.blend`，覆蓋手動的修改。

## 網頁依賴的命名

網頁靠物件和材質的名稱接上互動，改名會讓功能失效：

| 名稱 | 用途 |
|---|---|
| `part__<id>`（empty） | 一個可點選的零件，`<id>` 要和 `index.html` 裡的零件 id 一樣，例如 `part__bulk` |
| `cover`（empty） | 上蓋，掀蓋和透明動畫 |
| `fanblades`（empty，原點在轉軸） | 風扇轉子，繞 X 軸旋轉 |
| `led__0`、`led__1`、`led__2` | 前面板 LED（AC A、AC B、DC OK） |
| `relayled__A`、`relayled__B` | ATS 繼電器旁的 LED |
| 材質 `pcb_silk` | PCB 絲印面，網頁會換成即時繪製的絲印 |
| 材質 `sticker` | 上蓋規格貼紙，網頁會換成即時繪製的貼紙 |

座標：模型擺在 `ROOT` empty 底下，`ROOT` 繞 X 軸轉了 90°，所以子物件的座標和網頁（three.js，Y 朝上）一樣，1 單位約 2 cm。

## 用腳本重建

```powershell
.\blender\build.ps1
```

```powershell
.\blender\build.ps1 dc52 -NoRender
```

Blender 不在預設位置時，先設定 `$env:BLENDER` 為 `blender.exe` 的路徑。
