# Blender 原始檔

網頁裡「畫質：高」用的 3D 模型都是在這裡用 Blender 5.3 做的：

| 模型 | Blender 檔 | 網頁模型 | 預覽 |
|---|---|---|---|
| 3 kW 12 V CRPS | `crps12.blend` | `../models/crps12.glb` | ![crps12](renders/crps12_open.jpg) |
| 4.4 kW 52 V | `dc52.blend` | `../models/dc52.glb` | ![dc52](renders/dc52_open.jpg) |
| 30 kW 800 V DC → 50 V | `dc800.blend` | `../models/dc800.glb` | ![dc800](renders/dc800_open.jpg) |
| BBU 電池備援 | `bbu.blend` | `../models/bbu.glb` | ![bbu](renders/bbu_open.jpg) |
| 52 V 機櫃 Rack | `rack.blend` | `../models/rack.glb` | ![rack](renders/rack_hero.jpg) |
| TE 測試台架（52 V 用） | `bench.blend` | `../models/bench.glb` | ![bench](renders/bench_fixture.jpg) |
| TE 測試台架（800 V 用） | `bench_dc800.blend` | `../models/bench_dc800.glb` | ![bench_dc800](renders/bench_dc800_fixture.jpg) |

「畫質：標準」和直接雙擊 `index.html` 開啟時，用的是網頁內建的簡化模型。

## 檔案

| 檔案 | 用途 |
|---|---|
| `<model>.blend` | 各模型的 Blender 檔，可以直接打開修改 |
| `build_<model>.py` | 產生 `<model>.blend` 的腳本，零件位置和尺寸都和 `index.html` 的簡化模型一樣：`build_crps12.py` ↔ `MODEL_A.build()`、`build_dc52.py` ↔ `MODEL_B.build()`、`build_dc800.py` ↔ `MODEL_D.build()`、`build_bbu.py` ↔ `MODEL_C.build()`、`build_rack.py` ↔ `MODEL_R.build()`、`build_bench.py` ↔ `buildFixture()`、`build_bench_dc800.py` ↔ `bench800Proc()` |
| `lib/core.py` | 共用工具：座標換算、材質、倒角、印字貼圖、預覽算圖、匯出 GLB |
| `lib/parts.py` | 零件產生器：TO-247、散熱片、環形電感、變壓器、電容、IC、繼電器、C20 插座、風扇、外殼… |
| `export_glb.py` | 把（改過的）`.blend` 匯出成網頁用的 GLB |
| `build.ps1` | 用腳本重新產生全部 `.blend`、GLB 和預覽圖 |
| `textures/` | 從網頁匯出的 PCB 絲印、上蓋貼紙、治具板絲印和儀器螢幕畫面，只給 Blender 預覽用 |
| `renders/` | EEVEE 預覽圖 |
| `../models/<model>.glb` | 網頁載入的模型（Draco 壓縮） |
| `../tools/build_artifact.ps1` | 產生 claude.ai artifact 版用的檔案（放在 `.artifact/`，不進 git）。artifact 不能提供 `.glb` 檔，也不能從其他網站下載 Draco 解碼器，所以它會從每個 `.blend` 重新匯出沒壓縮的 GLB，轉成 base64 存成 `models/<model>_glb.json` |

## 自己修改模型

1. 用 Blender 5.3 打開 `blender/<model>.blend`，例如 `blender/dc52.blend`。
2. 修改。倒角是保留的 Bevel 修改器，匯出時才套用，所以可以照常調整。
3. 匯出成網頁用的 GLB，二選一：
   - 在 Blender 裡：**Scripting** 分頁 → **Open** → 選 `export_glb.py` → **Run Script**。
   - 在終端機：

     ```powershell
     & 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b blender\dc52.blend --python blender\export_glb.py
     ```
4. 重新整理網頁就會看到新的 `models/<model>.glb`。
   要更新 claude.ai 的 artifact 版，再執行 `tools\build_artifact.ps1`，把 `.artifact/` 裡的檔案發布上去。

手動改過 `.blend` 之後，就以 `.blend` 為準。**不要再執行 `build.ps1`**，它會用腳本重新產生 `.blend`，覆蓋手動的修改。

## 網頁依賴的命名

網頁靠物件和材質的名稱接上互動，改名會讓功能失效：

| 名稱 | 用途 |
|---|---|
| `part__<id>`（empty） | 一個可點選的零件，`<id>` 要和 `index.html` 裡的零件 id 一樣，例如 `part__bulk` |
| `var__pmbus`、`var__can`（empty，在 `part__comm` 底下） | 3 kW 12 V 的 PMBus 版和 CAN bus 版通訊電路，網頁一次只顯示其中一組。兩組在電路板上的位置重疊，編輯時可以先隱藏一組，匯出前兩組都要顯示，否則隱藏的那組不會被匯出 |
| `cover`（empty） | 上蓋，掀蓋和透明動畫 |
| `fanblades`（empty，原點在轉軸） | 風扇轉子，繞 X 軸旋轉；800 V DC 機種有兩顆風扇，第二顆的轉子叫 `fanblades_2` |
| `led__0`、`led__1`、`led__2` | 前面板 LED（AC A、AC B、DC OK；800 V DC 機種只有 `led__0` 藍燈：50 V 輸出，`led__1` 琥珀燈：故障或沒有輸出） |
| `relayled__A`、`relayled__B` | ATS 繼電器旁的 LED（800 V DC 機種：A 在突波限制繼電器旁，B 是 DC-link 帶電警示燈） |
| 材質 `pcb_silk` | PCB 絲印面，網頁會換成即時繪製的絲印 |
| 材質 `sticker` | 上蓋規格貼紙，網頁會換成即時繪製的貼紙 |
| `socled__0`…`socled__4` | BBU 前面板的電量燈 |
| 材質 `cellcap` | BBU 電芯頂端的絕緣環，網頁依電量改顏色 |

52 V 機櫃（`rack.blend`）另外用到：

| 名稱 | 用途 |
|---|---|
| `grp__psu_0`…`grp__psu_5`、`grp__bbu_0`…`grp__bbu_5`（empty） | 電源架上的 PSU 和 BBU 架上的 BBU，機櫃供電模擬拔出時整組往前滑出 |
| `rled__psu_<i>`、`rled__bbu_<i>`、`rled__srv_0`…`rled__srv_13` | PSU、BBU 和運算節點的狀態燈，網頁依模擬狀態改顏色 |
| `part__frame` 底下的 `cover`（empty） | 側板、頂板和背門，開外殼時淡出 |

`grp__` 底下的網格和每個狀態燈都要用自己的網格資料（不能是 linked duplicate）。共用網格資料的物件匯出時會合併成一個 GPU instancing 網格，就沒辦法單獨滑出或變色。機櫃的比例比 PSU 小，1 單位約 8 cm。

TE 測試台架（`bench.blend`、`bench_dc800.blend`）另外用到：

| 名稱 | 用途 |
|---|---|
| `part__fx_<id>`（empty） | 可點選的治具零件或儀器，`<id>` 要和 `index.html` 的 `FIX` 一樣，例如 `part__fx_scope` |
| `part__bench_base` | 底板、銅柱、治具板（不能點選） |
| `part__bench_hidden` 底下的 `hp__plugA`、`hp__plugB`、`hp__secbar` | 耐壓測試的一次側短路插頭和二次側短路銅排，平常隱藏，依耐壓接線顯示。800 V 台架只有 `hp__plugA`（插在 HV 測試埠的 HV+ / HV− 短接頭） |
| `hp__cord_0`…`hp__cord_5` | 輸入線，耐壓和接地連續性測試時拔掉（隱藏）：52 V 台架是 AC 電源線和插頭，800 V 台架是直流電源到 HV 介面盒的兩條橘色高壓線（`hp__cord_0`、`hp__cord_1`） |
| `hp__beacon`（材質 `hp_beacon`） | 耐壓測試器上的高壓警示燈 |
| 材質 `fx_silk` | 治具板絲印，網頁會換成即時繪製的絲印 |
| 材質 `screen_acA`、`screen_acB`、`screen_pa`、`screen_scope`、`screen_hipot`、`screen_eload` | 儀器螢幕，網頁會換成即時更新的畫面。800 V 台架用 `screen_dcs`（直流電源）取代 `screen_acA` / `screen_acB` |

座標：模型擺在 `ROOT` empty 底下，`ROOT` 繞 X 軸轉了 90°，所以子物件的座標和網頁（three.js，Y 朝上）一樣，1 單位約 2 cm。

## 用腳本重建

```powershell
.\blender\build.ps1
```

```powershell
.\blender\build.ps1 dc52 -NoRender
```

Blender 不在預設位置時，先設定 `$env:BLENDER` 為 `blender.exe` 的路徑。
