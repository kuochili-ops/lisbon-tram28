# 里斯本 28 路電車 — Calçada de São Francisco (Three.js)

以 Three.js 打造的互動式 3D 場景，重現里斯本老城區 Calçada de São Francisco 的陡峭 S 形石板坡道與黃色 28 路 Remodelado 老電車。可於瀏覽器中自由拖曳旋轉、縮放、切換日夜氛圍與多種視角。

## 場景預覽

| 白天街道視角 | 黃昏模式 |
| :---: | :---: |
| ![白天街道視角](./screenshots/01_street_default.png) | ![黃昏模式](./screenshots/05_dusk_mode.png) |

## 功能特色

- **3D 引擎與操作**：採用 Three.js `v0.170.0` 與 `OrbitControls`，支援滑鼠拖曳旋轉、滾輪縮放、右鍵平移與觸控操作。
- **Remodelado 28 路電車**：短而高的四輪老電車比例（約 8.0 × 2.4 × 3.2 m），奶油黃車身、清晰路線牌（「28」、「CARREIRA 28」、「CARRIS」）、車內座椅與乘客剪影、金屬後視鏡與銅鈴；軌距 900 mm 鋼軌嵌入路面，車頂集電裝置與架空電線保持貼合。
- **街道與建築**：陡峭 S 形石板坡道（約 9.7°），兩側 4–5 層粉彩與藍白瓷磚建築隨坡度階梯式錯落，含高窗、鐵欄陽台、盆栽與晾衣細節、紅陶瓦斜屋頂與葡文店面招牌。
- **光線與動態**：支援白天陰天柔光與黃昏暖光切換（車燈與窗光亮起）；電車沿軌道循環爬坡、過彎自動減速並輕微搖晃，車輪轉速與車速一致。
- **互動控制**：提供播放／暫停、速度調整、白天／黃昏切換與三種視角（街道視角／俯瞰／跟隨電車）。

## 貼圖來源（本地 ComfyUI 生成）

本專案場景本體皆為 Three.js 幾何建模，僅表面無縫貼圖（1024×1024）由本地 ComfyUI 工作流生成：

- 模型：`flux3-image-klein-bf16.safetensors` + `qwen3vl_4b_int8_convrot.safetensors` + `flux2-vae.safetensors`
- `assets/calcada_portuguesa.png`（葡萄牙石板路面，seed `282101`，經整石單元平行正弦波紋處理）
- `assets/azulejos.png`（藍白阿茲勒霍瓷磚，seed `281201`）
- `assets/plaster_wall.png`（風化灰泥牆面，seed `280301`）
- `assets/terracotta_roof.png`（紅色陶瓦屋頂，seed `281401`）

## 執行方式

- **線上版／本機靜態伺服器**：直接部署本儲存庫，或於專案根目錄啟動任一本機靜態伺服器（如 `python -m http.server`）開啟 `index.html`。
- **單檔離線版**：直接雙擊開啟 `lisbon_tram28_offline.html`（已內嵌 Three.js `v0.170.0`、`OrbitControls` 與 WebP 貼圖，無需網路與本機伺服器）。若更新定版內容，可執行 `build_offline.py` 重新打包。
