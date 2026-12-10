# 原生溪流缸 3D 建模 & 水族水化学交互原理图

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)

本项目开源了一套完整的 **120 × 40 × 40 cm 原生溪流缸** Blender 程序化 3D 建模工程、免依赖 WebGL 360° 实时交互页面，以及配套的水族水化学交互式原理图与科普分镜工程。

> **在线交互体验（GitHub Pages）**：开启 Pages 后可直接浏览  
> - **交互导航首页**：`https://littlesix66.github.io/stream-tank-3d-diagrams/`  
> - **动态环流 360° 鱼缸**：`.../blender-stream-tank/stream_tank_dynamic_360.html`  
> - **氮循环全景原理图**：`.../diagrams/nitrogen-cycle/`  
> - **跌酸 (H⁺) 机理全景图**：`.../diagrams/acid-crash-ph/`

---

## 目录结构

```text
stream-tank-3d-diagrams/
├── index.html                        # GitHub Pages 导航首页
├── blender-stream-tank/              # 溪流缸 Blender 程序化建模与 WebGL 360° 工程
│   ├── 01_generate_tank.py           # V3 纯生态基础鱼缸与造景建模
│   ├── 02_render_views.py            # V3 四视角 Cycles CUDA 渲染
│   ├── 03_export_360.py              # 导出 GLB 与量化 WebGL 360° 数据
│   ├── 04_generate_tank_with_filter.py  # 叠加左置三层周转箱滴滤、铝型材架与右后水泵
│   ├── 05_export_and_render_filtered.py # 导出过滤版 GLB / JSON 并渲染静态图
│   ├── 06_animate_filtered_tank.py   # 水波、苦草摇曳、焦散、气泡与雨淋循环动画
│   ├── 07_~12_nitrogen_*.py          # 氮循环科普微观 3D 分子/生物膜与一镜到底脚本
│   ├── *.blend / *.glb               # Blender 工程与通用 3D 模型资产
│   ├── stream_tank_*_360.html        # 零依赖单文件 WebGL 360° 交互网页
│   ├── renders/ & renders_filtered/  # Cycles 渲染预览图与循环动效视频
│   └── README.md                     # 详细坐标系、造景约束与脚本流水线文档
├── diagrams/                         # 鱼缸水化学交互原理图（单文件 HTML，可直接打开）
│   ├── nitrogen-cycle/index.html     # 鱼缸氮循环全景：氧化（硝化）、同化与还原（反硝化）
│   └── acid-crash-ph/index.html      # 鱼缸水体氢离子 (H⁺) 动态平衡与“跌酸”机理全景图
├── nitrogen-lecture-stage/           # 基于原理图的长科普口播舞台与渲染脚本
│   ├── build_stage.py                # 从氮循环原理图抽取并构建 1920×1080 舞台
│   ├── gen_voiceover.py              # 章节断点续传 TTS 配音生成脚本
│   ├── render_video.py               # 无头浏览器确定性 1080p 视频渲染
│   ├── concat_and_mux.py             # FFmpeg 分段拼接与 -16 LUFS 响度混流
│   ├── scripts/                      # 分镜台词 JSON 示例
│   └── stage/                        # stage.html 与时间轴数据
└── storyboards/                      # 科普短视频 18 镜分镜设计文稿与制作复盘笔记
```

---

## 快速使用

### 1. 直接浏览器查看 3D 鱼缸与原理图
无需搭建后端，直接双击或通过本地静态服务器打开以下任一 HTML 即可交互：
- 3D 鱼缸动态环流：`blender-stream-tank/stream_tank_dynamic_360.html`
- 氮循环原理图：`diagrams/nitrogen-cycle/index.html`
- 跌酸机理原理图：`diagrams/acid-crash-ph/index.html`

> 注：原理图页面引用了 Tailwind CSS CDN；WebGL 360° 页面完全离线自包含。

### 2. 重新运行或二开 Blender 建模脚本
推荐使用 **Blender 4.2+ / 5.3.0**（默认配置 Cycles CUDA，可在脚本内切换 CPU/GPU）：

```bash
cd blender-stream-tank

# 生成带三层周转箱滴滤的鱼缸工程
blender --background --python 04_generate_tank_with_filter.py

# 导出 GLB / JSON 并渲染 4 张视角图
blender --background --python 05_export_and_render_filtered.py

# 生成 48 帧无缝循环动态动画
blender --background --python 06_animate_filtered_tank.py
```

更多坐标系参数、造景黄金分割约束与避坑细节请查阅 [`blender-stream-tank/README.md`](./blender-stream-tank/README.md)。

---

## 关联开源项目

- 视频卡点渲染引擎：[`beat-video-studio`](https://github.com/littlesix66/beat-video-studio)
- 本地配音与混流工具：[`qwen3-tts-voiceover`](https://github.com/littlesix66/qwen3-tts-voiceover)

---

## 开源协议

本项目代码、3D 模型与文档采用 [MIT License](./LICENSE) 开源，欢迎学习、二开与引用。
