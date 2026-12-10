# 原生溪流缸 Blender 3D 建模与动态 WebGL 360° 项目说明

本目录包含一套完整的 **120 × 40 × 40 cm 原生溪流缸** 程序化建模、Cycles CUDA 渲染、动态动画视频及免依赖实时 WebGL 360° 交互视图工程，方便后续 Agent 直接读取参数、二次修改造型/设备、重渲染或同步更新网页。

---

## 1. 两个独立版本（修改时请注意隔离）

目录内同时维护两套版本。**除非用户明确要求修改原版，否则请始终保留 V3 纯生态版文件不被覆盖**：

| 版本 | 定位说明 | Blender 工程 | 导出 3D / 网页 | 渲染目录 |
| :--- | :--- | :--- | :--- | :--- |
| **V3 纯生态版（只读保留）** | 仅水下硬景与生态、无外部塑料管件与鱼类 | `stream_tank.blend` | `stream_tank.glb`<br>`webgl_scene_data.json`<br>`stream_tank_360.html` | `renders/` |
| **周转箱滴滤 + 动态环流版（当前主力）** | 保留 V3 造景，在缸体左侧新增三层 PP 周转箱滴滤与 2020 铝型材架；右后砂坑外露水泵抽水至左塔顶部喷淋，经左后鸭嘴出水口形成水平环流 | `stream_tank_filtered.blend`<br>`stream_tank_filtered_animated.blend` | `stream_tank_filtered.glb`<br>`webgl_filtered_data.json`<br>`stream_tank_filtered_360.html`<br>`stream_tank_dynamic_360.html` | `renders_filtered/` |

---

## 2. 空间坐标系、尺寸与造景约束

所有脚本均采用真实米制单位（`1 Blender Unit = 1 m`），缸体底面中心位于 `(0, 0, 0)`：

- **缸体尺寸**：`TANK_W = 1.20`（`x ∈ [-0.60, +0.60]`），`TANK_D = 0.40`（`y ∈ [-0.20, +0.20]`），`TANK_H = 0.40`（`z ∈ [0.00, 0.40]`），超白玻璃厚 `GLASS_T = 0.008`，水面高度 `WATER_Z = 0.360`。
- **前 / 后方向**：`-Y` 为鱼缸正面观赏面，`+Y` 为后壁，`-X` 为左侧，`+X` 为右侧。
- **造景设计约束（来自用户手绘俯视草图与多轮审校）**：
  - **61.8% 黄金分割转折点**：`GOLDEN_X = 0.142`，由 `arch_y(x)` 划出马蹄形石组与前右开阔河沙湾的边界。
  - **石景分布与造型**：后弧中段偏右体量小且退后；左右两侧石块体量大且前延；左侧石组通过嵌石紧密咬合无松散空洞；石块通过 `Bisect Planes -> Voxel Remesh (3.2 mm)` 与多尺度起伏生成，避免倒角褶皱；水下石材 `Specular IOR Level = 0.12`、`Roughness 0.72–0.90` 以消除塑料感反光。
  - **底床梯度**：前右区域低洼细沙留白，往石脚逐级平滑过渡为砾石与鹅卵石。
  - **无鱼类**：按用户要求保持纯生态、不放鱼类模型。
- **滴滤系统关键坐标（`04_generate_tank_with_filter.py`）**：
  - **右后水泵砂坑**：`excavate_pump_sand_pit(px=0.540, py=0.140, floor_z=0.036, r_inner=0.062, r_outer=0.138)`。泵底胶垫位于 `z = 0.040`，泵体与前/左进水格栅完全露出沙面之上。
  - **左端后移鸭嘴出水口**：下水弯头与 `Duckbill_Nozzle` 位于 `y = +0.105`（靠近后壁水道，向左后→右侧→前右→回流泵口形成环形水流 `水流环流`）。
  - **左置周转箱滴滤架**：位于缸体左侧（`x ≈ -0.835`），共三层半透明 PP 周转箱（上层喷淋管 + 白过滤棉 + 黑生化棉 + 网格板；中层细菌屋 + 陶瓷环；下层蓄水池与滤材），下水穿壁管回入主缸。

---

## 3. 目录文件结构与脚本流水线

### 3.1 Python 建模与导出脚本
1. **`01_generate_tank.py`**：生成 V3 纯生态基础场景 `stream_tank.blend`。
2. **`02_render_views.py`**：使用 Cycles CUDA 渲染 `stream_tank.blend` 的 4 个视角到 `renders/`（`Cam1_Front.png`、`Cam2_LeftLow.png`、`Cam3_RightLow.png`、`Cam4_TopOverview.png`）。
3. **`03_export_360.py`**：将 `stream_tank.blend` 导出为 `stream_tank.glb` 和量化 JSON `webgl_scene_data.json`（提供 `triangulate_mesh_quantized()` 通用工具函数，被 `05` 复用）。
4. **`04_generate_tank_with_filter.py`**：通过 `importlib` 复用 `01_generate_tank.py`（不修改 V3 文件），叠加左侧滴滤架、周转箱、滤材、UPVC 管路、右后砂坑水泵及后移鸭嘴出水口，保存为 `stream_tank_filtered.blend`（另定义相机 `Cam1_FrontWide`、`Cam2_FilterDetail`、`Cam3_RightIntake`、`Cam4_TopOverview`）。
5. **`05_export_and_render_filtered.py`**：将 `stream_tank_filtered.blend` 导出为 `stream_tank_filtered.glb` 与 `webgl_filtered_data.json`（含 `filterParts` 颜色/透明度分类），并渲染 4 张 `renders_filtered/*.png`。
6. **`06_animate_filtered_tank.py`**：读取 `stream_tank_filtered.blend`，生成 48 帧 / 24 fps（2.0 秒无缝循环）动画并保存 `stream_tank_filtered_animated.blend`，默认渲染 `renders_filtered/stream_tank_dynamic.mp4`（含水面波纹、苦草周期性 Sin/Cos Shape Key 摇曳、水底焦散光斑晃动、鸭嘴气泡流、箱内雨淋水滴）。

### 3.2 成品输出文件
- **Blender 工程**：`stream_tank.blend`、`stream_tank_filtered.blend`、`stream_tank_filtered_animated.blend`
- **3D 网格与数据**：`stream_tank.glb`、`stream_tank_filtered.glb`、`webgl_scene_data.json`、`webgl_filtered_data.json`
- **交互式 360° 独立单文件 HTML**：
  - `stream_tank_360.html`（V3 纯生态版）
  - `stream_tank_filtered_360.html`（滴滤静态 360°）
  - `stream_tank_dynamic_360.html`（滴滤实时动态 WebGL 360°，含水速调节、箱体透视开关、环流示踪线、气泡、雨淋水滴、波纹与水草摇曳）
- **渲染图与视频**：`renders/*.png`、`renders_filtered/Cam*.png`、`renders_filtered/stream_tank_dynamic.mp4`

---

## 4. 常用调用命令（PowerShell / Windows）

> **运行环境前提**：推荐使用 Blender 4.2+ / 5.3.0 与支持 CUDA 的 NVIDIA GPU（脚本中也兼容回退 CPU 或其他本地环境）。请在 `blender-stream-tank/` 目录下执行以下脚本（将 `blender` 替换为你的 Blender 可执行文件路径）。

### 4.1 修改带过滤版本（推荐标准流程）
修改 `04_generate_tank_with_filter.py` 后，按顺序执行：

```powershell
# 1. 重建 stream_tank_filtered.blend
blender --background --python "04_generate_tank_with_filter.py"

# 2. 导出 stream_tank_filtered.glb、webgl_filtered_data.json 并渲染 4 个静态视角（支持环境变量加速）
$env:RENDER_SAMPLES = "80"   # 默认 80，快速预览可设 24~32
$env:RENDER_W = "1600"
$env:RENDER_H = "900"
blender --background --python "05_export_and_render_filtered.py"

# 3. 重建动态动画工程并渲染 48 帧 H.264 MP4
$env:RENDER_VIDEO = "1"      # 仅生成 .blend 不渲染视频可设为 "0"
blender --background --python "06_animate_filtered_tank.py"
```

若只需重渲染某一个 V3 视角（例如 `02_render_views.py`）：
```powershell
$env:RENDER_ONLY = "Cam1_Front"
blender --background --python "02_render_views.py"
```

### 4.2 同步更新 360° 网页内嵌 JSON
`stream_tank_filtered_360.html` 与 `stream_tank_dynamic_360.html` 均为零外网数据依赖的单文件 HTML，几何数据直接内联在 `<script id="scene-json" type="application/json">...</script>` 标签内。

重新运行 `05_export_and_render_filtered.py` 生成新的 `webgl_filtered_data.json` 后，必须用新 JSON 替换两个 HTML 中的 `<script id="scene-json" ...>...</script>` 内容；**如果修改了出水口或水泵坐标**，还需同步更新 `stream_tank_dynamic_360.html` 与 `06_animate_filtered_tank.py` 中的波纹中心、气泡起点和 `pathPts` 环流坐标（当前为鸭嘴 `(-0.49, 0.105, 0.316)` 与水泵 `(0.540, 0.140, 0.10)`）。

---

## 5. 后续 Agent 必看避坑要点

1. **Cycles 必须强制使用 CUDA，不要用 OptiX / HIP**
   当前显卡驱动版本对 Blender 5.3.0 的 OptiX 和 HIP 过旧，脚本内均已显式设置 `prefs.compute_device_type = "CUDA"` 且只启用 `d.type == "CUDA"`。新增渲染脚本时请沿用此配置。
2. **Blender 5.3 FFmpeg 视频输出参数顺序**
   在 Blender 5.3 中设置 `scene.render.ffmpeg.format = "MPEG4"` 之前，必须先设置 `scene.render.image_settings.media_type = "VIDEO"`，否则会报错或无法正确编码 MP4。
3. **WebGL 360° 防黑屏规范（已修复，二开时请勿破坏）**
   - `VS_MAIN` 与 `FS_MAIN` 必须统一声明 `precision mediump float; precision mediump int;`，避免 `uMode` / `uTime` 在不同阶段精度不一致导致链接失败黑屏。
   - 帧循环必须保护 `dt = Math.max(0, Math.min(0.05, (now - last) * 0.001))` 且 `samplePath(pts, t)` 对参数做 `[0, 1]` 钳位，防止首帧 `now < last` 算出负索引 `TypeError`。
4. **验证网页渲染是否正常（无头浏览器截屏自检）**
   修改 HTML 后可用本地 Chrome / Edge 无头模式快速检验（确认输出图非纯黑且无 Shader 报错）：
   ```powershell
   msedge --headless=new --enable-gpu --use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --enable-webgl --ignore-gpu-blocklist --window-size=900,450 --virtual-time-budget=2500 --screenshot="check.png" "stream_tank_dynamic_360.html"
   ```
5. **保护 V3 原版文件**
   `04`、`05`、`06` 均以只读方式导入 `01_generate_tank.py` 或打开 `stream_tank_filtered.blend`，切勿在调试时顺手执行覆写 `stream_tank.blend`、`stream_tank_360.html` 或 `renders/` 的命令。
