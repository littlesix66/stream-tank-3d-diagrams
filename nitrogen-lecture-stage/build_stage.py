# -*- coding: utf-8 -*-
"""Build self-contained 1920x1080 deterministic lecture stage HTML from code_artifact.html."""

from __future__ import annotations

import re
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = PROJECT_DIR.parent
SOURCE_HTML = WORKSPACE_DIR / "diagrams" / "nitrogen-cycle" / "index.html"
STAGE_DIR = PROJECT_DIR / "stage"
OUT_HTML = STAGE_DIR / "stage.html"


def extract_svg(html_text: str) -> str:
    m = re.search(r"(<svg\s+id=\"flowchart-svg\"[\s\S]*?</svg>)", html_text)
    if not m:
        raise RuntimeError("Could not find <svg id=\"flowchart-svg\"> in code_artifact.html")
    svg = m.group(1)
    svg = re.sub(
        r'class="theme-dark w-full h-auto block select-none"',
        'class="theme-dark" width="1640" height="1060"',
        svg,
        count=1,
    )
    return svg


STAGE_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <title>鱼缸氮循环长科普舞台</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 1920px;
      height: 1080px;
      overflow: hidden;
      background: #070a0f;
      color: #f1f5f9;
      font-family: 'Microsoft YaHei', 'PingFang SC', 'Noto Sans SC', 'Segoe UI', sans-serif;
      -webkit-font-smoothing: antialiased;
    }

    #viewport {
      position: relative;
      width: 1920px;
      height: 1080px;
      overflow: hidden;
      background:
        radial-gradient(circle at 50% 45%, rgba(16, 26, 40, 0.85) 0%, #070a0f 75%);
    }

    /* Top Minimal Chapter Progress Bar */
    #top-bar {
      position: absolute;
      top: 0;
      left: 0;
      width: 1920px;
      height: 58px;
      background: rgba(9, 13, 20, 0.94);
      border-bottom: 1px solid rgba(51, 65, 85, 0.55);
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 36px;
      z-index: 40;
    }
    .brand-tag {
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 16px;
      font-weight: 700;
      color: #e2e8f0;
      letter-spacing: 0.4px;
      white-space: nowrap;
    }
    .brand-dots {
      display: inline-flex;
      gap: 5px;
      align-items: center;
    }
    .brand-dots i {
      display: inline-block;
      width: 8px;
      height: 8px;
      border-radius: 50%;
    }
    .dot-as { background: #34d399; }
    .dot-ox { background: #fbbf24; }
    .dot-red { background: #22d3ee; }

    #chapter-strip {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .ch-pill {
      position: relative;
      padding: 6px 14px;
      border-radius: 7px;
      font-size: 14px;
      font-weight: 600;
      color: #64748b;
      background: rgba(15, 23, 42, 0.5);
      border: 1px solid rgba(51, 65, 85, 0.35);
      white-space: nowrap;
    }
    .ch-pill.done {
      color: #94a3b8;
      border-color: rgba(100, 116, 139, 0.45);
      background: rgba(30, 41, 59, 0.45);
    }
    .ch-pill.active {
      color: #fef3c7;
      background: rgba(180, 83, 9, 0.24);
      border-color: rgba(245, 158, 11, 0.8);
      box-shadow: 0 0 14px rgba(245, 158, 11, 0.22);
    }
    .ch-pill.active.accent-as {
      color: #d1fae5;
      background: rgba(6, 95, 70, 0.3);
      border-color: rgba(16, 185, 129, 0.85);
      box-shadow: 0 0 14px rgba(16, 185, 129, 0.22);
    }
    .ch-pill.active.accent-red {
      color: #cffafe;
      background: rgba(14, 116, 144, 0.3);
      border-color: rgba(34, 211, 238, 0.85);
      box-shadow: 0 0 14px rgba(34, 211, 238, 0.22);
    }

    #time-readout {
      font-family: 'Consolas', 'JetBrains Mono', monospace;
      font-size: 14px;
      color: #94a3b8;
      min-width: 112px;
      text-align: right;
    }

    /* SVG Camera Stage */
    #camera-layer {
      position: absolute;
      top: 0;
      left: 0;
      width: 1920px;
      height: 1080px;
      overflow: hidden;
      z-index: 10;
    }
    #flowchart-svg {
      position: absolute;
      top: 0;
      left: 0;
      transform-origin: 0 0;
      will-change: transform;
      display: block;
    }

    #flowchart-svg *,
    #flowchart-svg {
      transition: none !important;
    }

    #flowchart-svg.has-spotlight .interactive-item {
      opacity: 0.38;
    }
    #flowchart-svg.has-spotlight .interactive-item.is-spot {
      opacity: 1 !important;
    }
    #flowchart-svg .interactive-item.is-spot .node-box {
      stroke-width: 3.4;
      filter: drop-shadow(0 0 14px rgba(251, 191, 36, 0.55));
    }
    #flowchart-svg.focus-assimilation .interactive-item.is-spot .node-box {
      filter: drop-shadow(0 0 14px rgba(52, 211, 153, 0.55));
    }
    #flowchart-svg.focus-reduction .interactive-item.is-spot .node-box {
      filter: drop-shadow(0 0 14px rgba(34, 211, 238, 0.55));
    }
    #flowchart-svg .interactive-item.is-spot .selection-ring {
      opacity: 0.95 !important;
    }

    /* Optional dark scrim behind modal-scale lecture cards */
    #modal-scrim {
      position: absolute;
      inset: 0;
      background: rgba(5, 8, 14, 0.78);
      pointer-events: none;
      z-index: 26;
      opacity: 0;
    }

    #bottom-fade {
      position: absolute;
      left: 0;
      bottom: 0;
      width: 1920px;
      height: 140px;
      background: linear-gradient(to top, rgba(7, 10, 15, 0.96) 0%, rgba(7, 10, 15, 0.68) 55%, rgba(7, 10, 15, 0) 100%);
      pointer-events: none;
      z-index: 25;
    }

    /* Floating Context Callout Cards */
    #callout-layer {
      position: absolute;
      inset: 0;
      pointer-events: none;
      z-index: 30;
    }
    .callout-card {
      position: absolute;
      border-radius: 16px;
      background: rgba(11, 17, 27, 0.95);
      border: 1.5px solid rgba(71, 85, 105, 0.78);
      box-shadow: 0 22px 54px rgba(0, 0, 0, 0.68);
      padding: 22px 26px;
      color: #f1f5f9;
    }

    /* Zone Tag Card */
    .card-zone-tag {
      top: 84px;
      right: 48px;
      width: 470px;
    }
    .card-zone-tag.pos-bottom {
      top: auto;
      bottom: 142px;
    }
    .card-zone-tag.ox { border-color: rgba(245, 158, 11, 0.85); }
    .card-zone-tag.as { border-color: rgba(16, 185, 129, 0.85); }
    .card-zone-tag.red { border-color: rgba(34, 211, 238, 0.85); }
    .card-eyebrow {
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 1px;
      text-transform: uppercase;
      margin-bottom: 6px;
    }
    .card-title {
      font-size: 24px;
      font-weight: 700;
      margin-bottom: 8px;
      line-height: 1.3;
    }
    .card-body {
      font-size: 17px;
      color: #cbd5e1;
      line-height: 1.55;
    }

    /* Generic Info Pill Card */
    .card-info-pill {
      width: 560px;
      padding: 20px 26px;
    }
    .card-info-pill.top-left { top: 90px; left: 56px; }
    .card-info-pill.top-right { top: 90px; right: 56px; }
    .card-info-pill.bottom-right { bottom: 138px; right: 56px; }
    .card-info-pill.danger { border-color: rgba(239, 68, 68, 0.85); }
    .card-info-pill.ox { border-color: rgba(245, 158, 11, 0.85); }
    .card-info-pill.as { border-color: rgba(16, 185, 129, 0.85); }

    /* Valence Scale Guide Card */
    .card-valence {
      bottom: 126px;
      left: 50%;
      transform: translateX(-50%);
      width: 980px;
      border-color: rgba(251, 191, 36, 0.7);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 28px;
      padding: 18px 28px;
    }
    .val-col {
      flex: 1;
      display: flex;
      align-items: center;
      gap: 16px;
    }
    .val-arrow-badge {
      padding: 8px 14px;
      border-radius: 10px;
      font-size: 18px;
      font-weight: 800;
      white-space: nowrap;
    }
    .val-up {
      background: rgba(245, 158, 11, 0.18);
      border: 1.5px solid #f59e0b;
      color: #fde68a;
    }
    .val-down {
      background: rgba(6, 182, 212, 0.18);
      border: 1.5px solid #22d3ee;
      color: #a5f3fc;
    }
    .val-divider {
      width: 1px;
      height: 46px;
      background: rgba(71, 85, 105, 0.65);
    }

    /* Ammonia Equilibrium Card (Ch.1) */
    .card-ammonia {
      top: 158px;
      right: 64px;
      width: 850px;
      border-color: rgba(248, 113, 113, 0.72);
      padding: 28px 32px;
    }
    .eq-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 18px;
      padding-bottom: 14px;
      border-bottom: 1px solid rgba(51, 65, 85, 0.7);
    }
    .eq-badge {
      padding: 4px 12px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 700;
      background: rgba(239, 68, 68, 0.18);
      border: 1px solid rgba(248, 113, 113, 0.65);
      color: #fecaca;
    }
    .eq-boxes {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 18px;
      margin-bottom: 22px;
    }
    .eq-species {
      flex: 1;
      border-radius: 12px;
      padding: 16px 18px;
      text-align: center;
      border: 1.5px solid #334155;
      background: rgba(15, 23, 42, 0.8);
    }
    .eq-species.mild {
      border-color: rgba(245, 158, 11, 0.65);
      background: rgba(45, 28, 10, 0.35);
    }
    .eq-species.toxic {
      border-color: rgba(239, 68, 68, 0.85);
      background: rgba(69, 10, 10, 0.45);
    }
    .eq-species.toxic-glow {
      box-shadow: 0 0 26px rgba(239, 68, 68, 0.42);
      border-width: 2.5px;
    }
    .eq-formula { font-size: 32px; font-weight: 800; margin-bottom: 4px; }
    .eq-name { font-size: 16px; font-weight: 700; margin-bottom: 6px; }
    .eq-desc { font-size: 14px; color: #cbd5e1; line-height: 1.45; }
    .eq-arrows { font-size: 34px; font-weight: 700; color: #94a3b8; padding: 0 4px; }
    .eq-meter-wrap {
      background: rgba(15, 23, 42, 0.9);
      border: 1px solid rgba(51, 65, 85, 0.8);
      border-radius: 12px;
      padding: 16px 20px;
      margin-bottom: 16px;
    }
    .eq-switches {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 12px;
      font-size: 15px;
      font-weight: 700;
    }
    .eq-bar-track {
      position: relative;
      height: 18px;
      border-radius: 9px;
      background: linear-gradient(90deg, #f59e0b 0%, #f97316 45%, #ef4444 100%);
      overflow: hidden;
    }
    .eq-bar-split {
      position: absolute;
      top: 0;
      bottom: 0;
      left: 0;
      background: rgba(251, 191, 36, 0.92);
      border-right: 3px solid #ffffff;
    }
    .eq-bar-labels {
      display: flex;
      justify-content: space-between;
      margin-top: 8px;
      font-size: 13px;
      color: #94a3b8;
    }
    .eq-takeaway {
      border-radius: 10px;
      padding: 12px 16px;
      background: rgba(127, 29, 29, 0.35);
      border-left: 4px solid #ef4444;
      font-size: 16px;
      font-weight: 600;
      color: #fee2e2;
      line-height: 1.45;
    }

    /* Ch.2 Nitrification 4 Takeaways Strip (top bar, leaves middle zone completely visible) */
    .card-nit4 {
      top: 78px;
      left: 50%;
      transform: translateX(-50%);
      width: 1760px;
      padding: 16px 20px;
      border-color: rgba(245, 158, 11, 0.65);
    }
    .nit4-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 14px;
    }
    .nit4-item {
      border-radius: 12px;
      padding: 14px 16px;
      background: rgba(15, 23, 42, 0.85);
      border: 1.5px solid rgba(51, 65, 85, 0.7);
      opacity: 0.28;
    }
    .nit4-item.shown { opacity: 0.82; }
    .nit4-item.current {
      opacity: 1;
      border-color: #fbbf24;
      background: rgba(45, 28, 10, 0.55);
      box-shadow: 0 0 20px rgba(245, 158, 11, 0.25);
    }
    .nit4-item.current.danger {
      border-color: #f87171;
      background: rgba(69, 10, 10, 0.52);
      box-shadow: 0 0 20px rgba(239, 68, 68, 0.28);
    }
    .nit4-num {
      font-size: 13px;
      font-weight: 800;
      color: #fcd34d;
      margin-bottom: 4px;
    }
    .nit4-title {
      font-size: 18px;
      font-weight: 700;
      color: #f8fafc;
      margin-bottom: 5px;
    }
    .nit4-desc {
      font-size: 14px;
      color: #cbd5e1;
      line-height: 1.42;
    }

    /* Large Centered Practical Lecture Boards (Ch.3 & Ch.6) */
    .board-center {
      top: 96px;
      left: 50%;
      transform: translateX(-50%);
      width: 1580px;
      padding: 28px 34px;
      border-color: rgba(245, 158, 11, 0.65);
    }
    .board-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding-bottom: 16px;
      margin-bottom: 22px;
      border-bottom: 1px solid rgba(51, 65, 85, 0.75);
    }
    .board-h1 {
      font-size: 28px;
      font-weight: 800;
      color: #f8fafc;
    }
    .board-pill {
      padding: 6px 14px;
      border-radius: 999px;
      font-size: 14px;
      font-weight: 700;
      background: rgba(245, 158, 11, 0.16);
      border: 1px solid rgba(245, 158, 11, 0.65);
      color: #fde68a;
    }
    .step-row-4 {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 14px;
      margin-top: 20px;
    }
    .step-box {
      border-radius: 12px;
      padding: 16px 18px;
      background: rgba(15, 23, 42, 0.85);
      border: 1.5px solid rgba(51, 65, 85, 0.75);
      opacity: 0.32;
    }
    .step-box.shown { opacity: 0.85; }
    .step-box.active {
      opacity: 1;
      border-color: #fbbf24;
      background: rgba(45, 28, 10, 0.45);
      box-shadow: 0 0 18px rgba(245, 158, 11, 0.2);
    }
    .step-box.active-as {
      opacity: 1;
      border-color: #34d399;
      background: rgba(6, 78, 59, 0.42);
      box-shadow: 0 0 18px rgba(16, 185, 129, 0.22);
    }

    /* Water Test Grid */
    .test-grid-4 {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 16px;
      margin-bottom: 20px;
    }
    .metric-card {
      border-radius: 14px;
      padding: 20px 18px;
      background: rgba(15, 23, 42, 0.9);
      border: 1.5px solid rgba(51, 65, 85, 0.8);
      text-align: center;
    }
    .metric-val {
      font-size: 32px;
      font-weight: 800;
      margin: 10px 0 6px;
    }
    .metric-note {
      font-size: 14px;
      color: #cbd5e1;
      line-height: 1.45;
    }
    .compare-2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
      margin-bottom: 18px;
    }
    .cmp-box {
      border-radius: 14px;
      padding: 20px 24px;
      background: rgba(15, 23, 42, 0.88);
      border: 1.5px solid rgba(51, 65, 85, 0.75);
    }
    .warn-strip {
      border-radius: 12px;
      padding: 15px 22px;
      background: rgba(127, 29, 29, 0.4);
      border-left: 5px solid #ef4444;
      font-size: 18px;
      font-weight: 700;
      color: #fee2e2;
    }
    .good-strip {
      border-radius: 12px;
      padding: 16px 22px;
      background: rgba(6, 78, 59, 0.45);
      border-left: 5px solid #34d399;
      font-size: 19px;
      font-weight: 700;
      color: #d1fae5;
    }

    /* Ch.4 Assimilation Cards */
    .card-energy-cmp {
      bottom: 126px;
      left: 50%;
      transform: translateX(-50%);
      width: 1320px;
      border-color: rgba(16, 185, 129, 0.78);
      padding: 20px 26px;
    }
    .card-exits {
      top: 150px;
      right: 64px;
      width: 780px;
      border-color: rgba(16, 185, 129, 0.75);
      padding: 26px 28px;
    }
    .exit-row {
      border-radius: 14px;
      padding: 20px 22px;
      background: rgba(15, 23, 42, 0.86);
      border: 1.5px solid rgba(51, 65, 85, 0.75);
      margin-bottom: 16px;
    }
    .exit-row:last-child { margin-bottom: 0; }
    .exit-row.hl-orange {
      border-color: #fb923c;
      background: rgba(67, 20, 7, 0.46);
      box-shadow: 0 0 22px rgba(251, 146, 60, 0.25);
    }
    .exit-row.hl-green {
      border-color: #4ade80;
      background: rgba(6, 78, 59, 0.46);
      box-shadow: 0 0 22px rgba(74, 222, 128, 0.25);
    }

    /* Ch.5 Reduction Cards (placed in top half so bottom zone stays crystal clear) */
    .card-top-banner {
      top: 86px;
      left: 50%;
      transform: translateX(-50%);
      width: 1540px;
      border-color: rgba(34, 211, 238, 0.72);
      padding: 22px 28px;
    }
    .denit-grid-3 {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 16px;
      margin-bottom: 16px;
    }

    /* Ch.6 Tank Types & Four Valves */
    .tank-grid-3 {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 20px;
    }
    .tank-col {
      border-radius: 16px;
      padding: 24px 24px;
      background: rgba(15, 23, 42, 0.92);
      border: 1.5px solid rgba(51, 65, 85, 0.75);
      opacity: 0.3;
    }
    .tank-col.shown { opacity: 0.85; }
    .tank-col.active-ox {
      opacity: 1;
      border-color: #fbbf24;
      background: rgba(45, 28, 10, 0.48);
      box-shadow: 0 0 24px rgba(245, 158, 11, 0.22);
    }
    .tank-col.active-as {
      opacity: 1;
      border-color: #34d399;
      background: rgba(6, 78, 59, 0.45);
      box-shadow: 0 0 24px rgba(16, 185, 129, 0.22);
    }
    .tank-col.active-red {
      opacity: 1;
      border-color: #22d3ee;
      background: rgba(8, 51, 68, 0.48);
      box-shadow: 0 0 24px rgba(34, 211, 238, 0.22);
    }
    .valve-grid-2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
    }
    .valve-card {
      border-radius: 16px;
      padding: 24px 26px;
      background: rgba(15, 23, 42, 0.92);
      border: 1.5px solid rgba(51, 65, 85, 0.75);
      opacity: 0.28;
    }
    .valve-card.shown { opacity: 0.85; }
    .valve-card.active {
      opacity: 1;
      border-color: #fbbf24;
      background: rgba(45, 28, 10, 0.45);
      box-shadow: 0 0 22px rgba(245, 158, 11, 0.22);
    }
    .valve-card.active-as {
      opacity: 1;
      border-color: #34d399;
      background: rgba(6, 78, 59, 0.45);
    }
    .valve-card.active-red {
      opacity: 1;
      border-color: #22d3ee;
      background: rgba(8, 51, 68, 0.48);
    }

    /* Outro Credit Card */
    .card-outro {
      top: 50%;
      left: 50%;
      transform: translate(-50%, -56%);
      width: 920px;
      text-align: center;
      padding: 46px 56px;
      border-color: rgba(148, 163, 184, 0.55);
      background: rgba(9, 13, 21, 0.94);
    }

    /* Crisp Subtitle Strip */
    #subtitle-wrap {
      position: absolute;
      left: 0;
      bottom: 24px;
      width: 1920px;
      display: flex;
      justify-content: center;
      align-items: center;
      padding: 0 96px;
      z-index: 50;
      pointer-events: none;
    }
    #subtitle-box {
      max-width: 1580px;
      padding: 13px 30px;
      border-radius: 12px;
      background: rgba(7, 10, 15, 0.90);
      border: 1px solid rgba(51, 65, 85, 0.65);
      box-shadow: 0 10px 28px rgba(0, 0, 0, 0.65);
      font-size: 32px;
      font-weight: 600;
      line-height: 1.38;
      letter-spacing: 0.4px;
      text-align: center;
      color: #f8fafc;
    }
    #subtitle-box.empty {
      opacity: 0;
    }
    .hl-ox { color: #fcd34d; font-weight: 700; }
    .hl-as { color: #6ee7b7; font-weight: 700; }
    .hl-red { color: #67e8f9; font-weight: 700; }
    .hl-danger { color: #fca5a5; font-weight: 700; }
  </style>
</head>
<body>
  <div id="viewport">
    <header id="top-bar">
      <div class="brand-tag">
        <span class="brand-dots"><i class="dot-as"></i><i class="dot-ox"></i><i class="dot-red"></i></span>
        <span>鱼缸氮循环全景科普</span>
      </div>
      <nav id="chapter-strip"></nav>
      <div id="time-readout">00:00 / 00:00</div>
    </header>

    <div id="camera-layer">
      __EMBEDDED_SVG__
    </div>

    <div id="bottom-fade"></div>
    <div id="modal-scrim"></div>
    <div id="callout-layer"></div>

    <div id="subtitle-wrap">
      <div id="subtitle-box" class="empty"></div>
    </div>
  </div>

  <script>
    (function () {
      'use strict';

      const STAGE_CX = 960;
      const STAGE_CY = 486;
      const BASE_SCALE = 0.795;

      const FLOW_PATHS = {
        o1: { x1: 216, y1: 540, x2: 303, y2: 540, color: '#fbbf24' },
        o2: { x1: 452, y1: 540, x2: 555, y2: 540, color: '#fbbf24' },
        o3: { x1: 716, y1: 540, x2: 815, y2: 540, color: '#fbbf24' },
        o4: { x1: 976, y1: 540, x2: 1055, y2: 540, color: '#fbbf24' },
        o5: { x1: 1216, y1: 540, x2: 1339, y2: 540, color: '#fbbf24' },
        a1: { x1: 1348, y1: 254, x2: 1225, y2: 254, color: '#34d399' },
        a2: { x1: 1064, y1: 254, x2: 725, y2: 254, color: '#34d399' },
        a3: { x1: 564, y1: 254, x2: 461, y2: 254, color: '#34d399' },
        a4: { x1: 312, y1: 254, x2: 225, y2: 254, color: '#34d399' },
        r1: { x1: 1348, y1: 878, x2: 1225, y2: 878, color: '#22d3ee' },
        r2: { x1: 1064, y1: 878, x2: 965, y2: 878, color: '#22d3ee' },
        r3: { x1: 804, y1: 878, x2: 705, y2: 878, color: '#22d3ee' },
        r4: { x1: 544, y1: 878, x2: 425, y2: 878, color: '#22d3ee' },
        r_gas: { x1: 264, y1: 878, x2: 210, y2: 878, color: '#4ade80' },
        b_loop: { x1: 130, y1: 298, x2: 130, y2: 486, color: '#fb923c' },
        b_export: { x1: 130, y1: 210, x2: 130, y2: 177, color: '#84cc16' },
        b_nh4: { x1: 640, y1: 496, x2: 640, y2: 308, color: '#22c55e' },
        b_no2: { x1: 1140, y1: 496, x2: 1140, y2: 308, color: '#34d399' },
        b_no3: { x1: 1430, y1: 496, x2: 1430, y2: 308, color: '#34d399' },
        b_anaerobic: { x1: 1430, y1: 584, x2: 1430, y2: 824, color: '#22d3ee' }
      };

      const MODAL_TYPES = new Set([
        'cycling_curve',
        'water_test_card',
        'bacteria_truth_card',
        'tank_types',
        'four_valves',
        'outro_credit'
      ]);

      const svgEl = document.getElementById('flowchart-svg');
      const chapterStrip = document.getElementById('chapter-strip');
      const timeReadout = document.getElementById('time-readout');
      const modalScrim = document.getElementById('modal-scrim');
      const calloutLayer = document.getElementById('callout-layer');
      const subtitleBox = document.getElementById('subtitle-box');

      const ns = 'http://www.w3.org/2000/svg';
      const particleLayer = document.createElementNS(ns, 'g');
      particleLayer.setAttribute('id', 'dynamic-particles');
      svgEl.appendChild(particleLayer);

      const itemMap = new Map();
      svgEl.querySelectorAll('.interactive-item').forEach(el => {
        itemMap.set(el.getAttribute('data-id'), el);
      });

      const valenceGroups = [];
      svgEl.querySelectorAll('.interactive-item').forEach(el => {
        const badge = el.querySelector('g[filter="url(#badge-shadow)"]');
        if (badge) {
          valenceGroups.push({
            id: el.getAttribute('data-id'),
            el: badge,
            baseTransform: badge.getAttribute('transform') || ''
          });
        }
      });

      let TIMELINE = null;
      let chapterPills = [];

      function easeInOutCubic(x) {
        const c = Math.max(0, Math.min(1, x));
        return c < 0.5 ? 4 * c * c * c : 1 - Math.pow(-2 * c + 2, 3) / 2;
      }

      function easeOutCubic(x) {
        const c = Math.max(0, Math.min(1, x));
        return 1 - Math.pow(1 - c, 3);
      }

      function lerp(a, b, p) {
        return a + (b - a) * p;
      }

      function fmtTime(sec) {
        const s = Math.max(0, Math.floor(sec));
        const m = Math.floor(s / 60);
        const r = s % 60;
        return String(m).padStart(2, '0') + ':' + String(r).padStart(2, '0');
      }

      function buildChapterStrip(chaptersMeta) {
        chapterStrip.innerHTML = '';
        chapterPills = chaptersMeta.map(ch => {
          const div = document.createElement('div');
          div.className = 'ch-pill';
          div.textContent = ch.label;
          div.dataset.id = ch.id;
          chapterStrip.appendChild(div);
          return div;
        });
      }

      function updateChapters(activeChapterId, focus) {
        let seenActive = false;
        for (const pill of chapterPills) {
          pill.className = 'ch-pill';
          if (pill.dataset.id === activeChapterId) {
            seenActive = true;
            pill.classList.add('active');
            if (focus === 'assimilation') pill.classList.add('accent-as');
            else if (focus === 'reduction') pill.classList.add('accent-red');
          } else if (!seenActive) {
            pill.classList.add('done');
          }
        }
      }

      function renderParticles(flowIds, t) {
        while (particleLayer.firstChild) {
          particleLayer.removeChild(particleLayer.firstChild);
        }
        if (!flowIds || flowIds.length === 0) return;

        for (const fid of flowIds) {
          const fp = FLOW_PATHS[fid];
          if (!fp) continue;
          const dist = Math.hypot(fp.x2 - fp.x1, fp.y2 - fp.y1);
          const count = Math.max(2, Math.min(5, Math.round(dist / 52)));
          const speed = 0.65;
          for (let i = 0; i < count; i++) {
            const p = ((t * speed) + i / count) % 1;
            const x = lerp(fp.x1, fp.x2, p);
            const y = lerp(fp.y1, fp.y2, p);
            const alpha = Math.sin(p * Math.PI);

            const glow = document.createElementNS(ns, 'circle');
            glow.setAttribute('cx', x.toFixed(1));
            glow.setAttribute('cy', y.toFixed(1));
            glow.setAttribute('r', '7.5');
            glow.setAttribute('fill', fp.color);
            glow.setAttribute('opacity', (alpha * 0.32).toFixed(3));
            particleLayer.appendChild(glow);

            const core = document.createElementNS(ns, 'circle');
            core.setAttribute('cx', x.toFixed(1));
            core.setAttribute('cy', y.toFixed(1));
            core.setAttribute('r', '3.6');
            core.setAttribute('fill', '#ffffff');
            core.setAttribute('opacity', (alpha * 0.95).toFixed(3));
            particleLayer.appendChild(core);
          }
        }
      }

      function renderCallout(callout, prevCallout, segProgress, t) {
        if (!callout) {
          modalScrim.style.opacity = '0';
          calloutLayer.innerHTML = '';
          return;
        }

        const sameType = prevCallout && prevCallout.type === callout.type;
        const enter = sameType ? 1 : easeOutCubic(Math.min(1, segProgress * 4.5));
        const yOff = (1 - enter) * 14;
        modalScrim.style.opacity = MODAL_TYPES.has(callout.type) ? (enter * 0.92).toFixed(3) : '0';

        // 1. Zone Tag
        if (callout.type === 'zone_tag') {
          const accent = callout.accent || 'ox';
          const eyebrowColor = accent === 'as' ? '#34d399' : (accent === 'red' ? '#22d3ee' : '#fbbf24');
          const posClass = accent === 'as' ? 'pos-bottom' : '';
          calloutLayer.innerHTML = `
            <div class="callout-card card-zone-tag ${accent} ${posClass}" style="opacity:${enter.toFixed(3)}; transform:translateY(${yOff.toFixed(1)}px);">
              <div class="card-eyebrow" style="color:${eyebrowColor};">三层功能分区</div>
              <div class="card-title">${callout.title}</div>
              <div class="card-body">${callout.body}</div>
            </div>`;
          return;
        }

        // 2. Generic Info Pill
        if (callout.type === 'info_pill') {
          const accent = callout.accent || 'ox';
          const pos = callout.pos || 'top-left';
          const colorMap = { danger: '#f87171', ox: '#fbbf24', as: '#34d399' };
          calloutLayer.innerHTML = `
            <div class="callout-card card-info-pill ${pos} ${accent}" style="opacity:${enter.toFixed(3)}; transform:translateY(${yOff.toFixed(1)}px);">
              <div class="card-eyebrow" style="color:${colorMap[accent] || '#fbbf24'};">${callout.eyebrow || '核心要点'}</div>
              <div class="card-title">${callout.title}</div>
              <div class="card-body">${callout.body}</div>
            </div>`;
          return;
        }

        // 3. Valence Guide (Ch.0)
        if (callout.type === 'valence_guide') {
          calloutLayer.innerHTML = `
            <div class="callout-card card-valence" style="opacity:${enter.toFixed(3)}; transform:translate(-50%, ${yOff.toFixed(1)}px);">
              <div class="val-col">
                <div class="val-arrow-badge val-up">▲ 数值上升 (-3 → +5)</div>
                <div>
                  <div style="font-size:18px;font-weight:700;color:#fde68a;">氧化反应（硝化）</div>
                  <div style="font-size:14px;color:#cbd5e1;margin-top:2px;">通常需要消耗氧气（O<sub>2</sub>）</div>
                </div>
              </div>
              <div class="val-divider"></div>
              <div class="val-col">
                <div class="val-arrow-badge val-down">▼ 数值下降 (+5 → 0 / -3)</div>
                <div>
                  <div style="font-size:18px;font-weight:700;color:#a5f3fc;">还原反应（同化 / 反硝化）</div>
                  <div style="font-size:14px;color:#cbd5e1;margin-top:2px;">需要消耗光照能量或有机碳电子</div>
                </div>
              </div>
            </div>`;
          return;
        }

        // 4. Ammonia Equilibrium (Ch.1)
        if (callout.type === 'ammonia_eq') {
          const stage = callout.stage || 1;
          let nh4Pct = 82;
          if (stage === 2) nh4Pct = 78;
          else if (stage === 3) nh4Pct = lerp(78, 34, easeInOutCubic(segProgress));
          else if (stage >= 4) nh4Pct = 34;

          const toxicGlow = stage >= 2 ? 'toxic-glow' : '';
          const switchHighlight = stage >= 3 ? 'color:#fca5a5;' : 'color:#cbd5e1;';
          const showTakeaway = stage >= 4;
          const takeawayOpacity = stage === 4 ? easeOutCubic(Math.min(1, segProgress * 3.5)) : 0;

          calloutLayer.innerHTML = `
            <div class="callout-card card-ammonia" style="opacity:${enter.toFixed(3)}; transform:translateY(${yOff.toFixed(1)}px);">
              <div class="eq-header">
                <div style="font-size:22px;font-weight:700;color:#f8fafc;">水体动态平衡：铵根 vs 分子氨</div>
                <span class="eq-badge">高频致死雷区</span>
              </div>
              <div class="eq-boxes">
                <div class="eq-species mild">
                  <div class="eq-formula" style="color:#fde68a;">NH<sub>4</sub><sup>+</sup></div>
                  <div class="eq-name" style="color:#fcd34d;">铵根离子（温和）</div>
                  <div class="eq-desc">带正电荷，较难直接穿透鱼鳃细胞膜</div>
                </div>
                <div class="eq-arrows">⇌</div>
                <div class="eq-species toxic ${toxicGlow}">
                  <div class="eq-formula" style="color:#fca5a5;">NH<sub>3</sub></div>
                  <div class="eq-name" style="color:#f87171;">分子氨（剧毒）</div>
                  <div class="eq-desc">不带电荷，直接穿透鱼鳃、烧伤鳃丝与神经</div>
                </div>
              </div>
              <div class="eq-meter-wrap" style="opacity:${stage >= 3 ? 1 : 0.45};">
                <div class="eq-switches" style="${switchHighlight}">
                  <span>低温 · 弱酸性水（安全偏移）</span>
                  <span>▲ 水温升高 + pH 偏碱（剧毒飙升）</span>
                </div>
                <div class="eq-bar-track">
                  <div class="eq-bar-split" style="width:${nh4Pct.toFixed(1)}%;"></div>
                </div>
                <div class="eq-bar-labels">
                  <span>NH<sub>4</sub><sup>+</sup> 占比</span>
                  <span>剧毒 NH<sub>3</sub> 占比</span>
                </div>
              </div>
              ${showTakeaway ? `
              <div class="eq-takeaway" style="opacity:${takeawayOpacity.toFixed(3)};">
                高温天 / 碱性水缸中，同样总氨氮浓度下毒性成倍放大 —— 多喂一口或漏捞死鱼极易一夜暴毙。
              </div>` : ''}
            </div>`;
          return;
        }

        // 5. Ch.2 Four Nitrification Takeaways
        if (callout.type === 'nitrification_4') {
          const st = callout.stage || 1;
          const items = [
            { n: '01 · 重度耗氧', t: '怕停电 / 滤材堵死', d: '3 步全吃 O₂；停流缺氧直接停工死菌，氨与亚盐瞬间失控。', danger: true },
            { n: '02 · 开缸双峰', t: '氨归零仍会死鱼', d: '硝酸菌繁殖慢于亚硝酸菌，氨峰之后必迎更磨人的亚盐峰。', danger: false },
            { n: '03 · 老缸跌酸', t: '只加水不换水 pH 暴跌', d: '硝化持续释放 H⁺ 耗光碱度缓冲；pH < 6.0 反过来抑制硝化。', danger: false },
            { n: '04 · 认知纠偏', t: '只降毒，不脱氮', d: '氮全堆在 NO₃⁻ 仓库里，高硝酸盐导致鱼体弱烂鳍与爆藻。', danger: true }
          ];
          const htmlItems = items.map((it, i) => {
            const idx = i + 1;
            const cls = idx === st ? ('current' + (it.danger ? ' danger' : '')) : (idx < st ? 'shown' : '');
            return `<div class="nit4-item ${cls}">
              <div class="nit4-num">${it.n}</div>
              <div class="nit4-title">${it.t}</div>
              <div class="nit4-desc">${it.d}</div>
            </div>`;
          }).join('');
          calloutLayer.innerHTML = `
            <div class="callout-card card-nit4" style="opacity:${enter.toFixed(3)}; transform:translate(-50%, ${yOff.toFixed(1)}px);">
              <div class="nit4-grid">${htmlItems}</div>
            </div>`;
          return;
        }

        // 6. Ch.3 Cycling Double-Peak Curve Board
        if (callout.type === 'cycling_curve') {
          const st = callout.stage || 1;
          // Smooth reveal of curve clip width by stage
          let clipW = 140;
          if (st === 1) clipW = lerp(40, 160, easeOutCubic(segProgress));
          else if (st === 2) clipW = lerp(160, 480, easeInOutCubic(segProgress));
          else if (st === 3) clipW = lerp(480, 1080, easeInOutCubic(segProgress));
          else if (st >= 4) clipW = 1260;

          const steps = [
            { k: 'STEP 1', t: '备齐硬件与水温', d: '足量滤材 + 稳定水流溶氧，水温 24~28℃' },
            { k: 'STEP 2', t: '引入可控氨源', d: '极少量鱼粮或 1~2 条皮实闯缸鱼（切忌空转纯水）' },
            { k: 'STEP 3', t: '走完双峰（3~4 周）', d: '等氨峰与亚硝酸盐峰先后回落归零' },
            { k: 'STEP 4', t: '换水降盐 · 分批下鱼', d: '换水 1/3~1/2 降 NO₃⁻，分批进鱼匹配菌群负荷' }
          ];
          const stepHtml = steps.map((s, i) => {
            const idx = i + 1;
            const cls = idx === st ? (st === 4 ? 'active-as' : 'active') : (idx < st ? 'shown' : '');
            return `<div class="step-box ${cls}">
              <div style="font-size:12px;font-weight:800;color:${idx===4&&st===4?'#6ee7b7':'#fcd34d'};margin-bottom:4px;">${s.k}</div>
              <div style="font-size:19px;font-weight:700;color:#f8fafc;margin-bottom:6px;">${s.t}</div>
              <div style="font-size:14px;color:#cbd5e1;line-height:1.45;">${s.d}</div>
            </div>`;
          }).join('');

          calloutLayer.innerHTML = `
            <div class="callout-card board-center" style="opacity:${enter.toFixed(3)}; transform:translate(-50%, ${yOff.toFixed(1)}px);">
              <div class="board-head">
                <div class="board-h1">开缸养水实操：新缸硝化“双峰”演化曲线</div>
                <span class="board-pill">实操 ① · 周期约 3~4 周</span>
              </div>
              <div style="background:rgba(15,23,42,0.85);border:1px solid #334155;border-radius:14px;padding:18px 24px;">
                <svg viewBox="0 0 1320 320" width="100%" height="320" xmlns="http://www.w3.org/2000/svg">
                  <defs>
                    <clipPath id="curve-reveal">
                      <rect x="70" y="0" width="${clipW.toFixed(1)}" height="320" />
                    </clipPath>
                  </defs>
                  <!-- Grid -->
                  <line x1="80" y1="270" x2="1280" y2="270" stroke="#475569" stroke-width="2" />
                  <line x1="80" y1="30" x2="80" y2="270" stroke="#475569" stroke-width="2" />
                  <line x1="80" y1="190" x2="1280" y2="190" stroke="#1e293b" stroke-dasharray="6 6" />
                  <line x1="80" y1="110" x2="1280" y2="110" stroke="#1e293b" stroke-dasharray="6 6" />
                  <!-- Week ticks -->
                  <text x="80" y="300" fill="#94a3b8" font-size="15" font-weight="600">Day 1</text>
                  <text x="380" y="300" fill="#94a3b8" font-size="15" font-weight="600" text-anchor="middle">第 1 周</text>
                  <text x="680" y="300" fill="#94a3b8" font-size="15" font-weight="600" text-anchor="middle">第 2 周</text>
                  <text x="980" y="300" fill="#94a3b8" font-size="15" font-weight="600" text-anchor="middle">第 3 周</text>
                  <text x="1250" y="300" fill="#6ee7b7" font-size="15" font-weight="700" text-anchor="middle">第 4 周（稳定）</text>
                  <text x="32" y="155" fill="#94a3b8" font-size="14" transform="rotate(-90 32 155)" text-anchor="middle">浓度相对值</text>

                  <!-- Animated Curves -->
                  <g clip-path="url(#curve-reveal)">
                    <!-- Ammonia Peak (Red-Orange) -->
                    <path d="M 80 268 C 160 265, 220 78, 330 78 C 430 78, 510 258, 630 267 L 1280 268"
                          fill="none" stroke="#f87171" stroke-width="4.5" stroke-linecap="round" />
                    <circle cx="330" cy="78" r="7" fill="#f87171" />
                    <text x="330" y="58" fill="#fca5a5" font-size="17" font-weight="700" text-anchor="middle">① 氨氮峰 (NH₃/NH₄⁺)</text>

                    <!-- Nitrite Peak (Amber) -->
                    <path d="M 80 268 L 310 268 C 450 268, 560 56, 710 56 C 850 56, 940 260, 1080 267 L 1280 268"
                          fill="none" stroke="#fbbf24" stroke-width="4.5" stroke-linecap="round" />
                    <circle cx="710" cy="56" r="7" fill="#fbbf24" />
                    <text x="710" y="38" fill="#fde68a" font-size="17" font-weight="700" text-anchor="middle">② 亚硝酸盐峰 (NO₂⁻ · 更磨人)</text>

                    <!-- Nitrate Climb + Water Change Drop (Cyan) -->
                    <path d="M 80 268 L 540 268 C 720 268, 860 155, 1110 112 L 1145 190 L 1280 185"
                          fill="none" stroke="#22d3ee" stroke-width="4.5" stroke-linecap="round" />
                    <text x="1030" y="102" fill="#a5f3fc" font-size="17" font-weight="700" text-anchor="middle">③ 硝酸盐 (NO₃⁻)</text>
                    <text x="1185" y="218" fill="#6ee7b7" font-size="15" font-weight="700" text-anchor="middle">换水稀释后分批下鱼</text>
                  </g>
                </svg>
              </div>
              <div class="step-row-4">${stepHtml}</div>
            </div>`;
          return;
        }

        // 7. Ch.3 Water Test Card
        if (callout.type === 'water_test_card') {
          const st = callout.stage || 1;
          calloutLayer.innerHTML = `
            <div class="callout-card board-center" style="opacity:${enter.toFixed(3)}; transform:translate(-50%, ${yOff.toFixed(1)}px);">
              <div class="board-head">
                <div class="board-h1">水质检测实操：盯死四项与健康金标准</div>
                <span class="board-pill">实操 ② · 测试剂 vs 试纸</span>
              </div>
              <div class="test-grid-4">
                <div class="metric-card" style="border-color:${st>=3?'#34d399':'#334155'};">
                  <div style="font-size:15px;font-weight:700;color:#94a3b8;">氨氮 (NH₃ / NH₄⁺)</div>
                  <div class="metric-val" style="color:#6ee7b7;">必须 = 0</div>
                  <div class="metric-note">任何检出即存在剧毒氨风险</div>
                </div>
                <div class="metric-card" style="border-color:${st>=3?'#34d399':'#334155'};">
                  <div style="font-size:15px;font-weight:700;color:#94a3b8;">亚硝酸盐 (NO₂⁻)</div>
                  <div class="metric-val" style="color:#6ee7b7;">必须 = 0</div>
                  <div class="metric-note">开缸最易翻车的隐形杀手</div>
                </div>
                <div class="metric-card" style="border-color:${st>=3?'#22d3ee':'#334155'};">
                  <div style="font-size:15px;font-weight:700;color:#94a3b8;">硝酸盐 (NO₃⁻)</div>
                  <div class="metric-val" style="color:#67e8f9;">≤ 20~40 mg/L</div>
                  <div class="metric-note">有读数说明循环在转；虾 / 溪流鱼压在 20 以下</div>
                </div>
                <div class="metric-card" style="border-color:${st>=3?'#fbbf24':'#334155'};">
                  <div style="font-size:15px;font-weight:700;color:#94a3b8;">酸碱度 (pH)</div>
                  <div class="metric-val" style="color:#fde68a;">保持稳定</div>
                  <div class="metric-note">警惕长期不换水导致断崖跌酸（&lt; 6.0）</div>
                </div>
              </div>
              <div class="compare-2" style="opacity:${st>=2?1:0.35};">
                <div class="cmp-box" style="border-color:${st===2?'#fbbf24':'#334155'};">
                  <div style="font-size:19px;font-weight:700;color:#fde68a;margin-bottom:8px;">液体滴定测试剂（强烈推荐：氨氮 &amp; 亚盐）</div>
                  <div style="font-size:15px;color:#cbd5e1;line-height:1.55;">低浓度显色区分度高，适合开缸期跟踪双峰、以及死鱼排查时一锤定音。</div>
                </div>
                <div class="cmp-box">
                  <div style="font-size:19px;font-weight:700;color:#cbd5e1;margin-bottom:8px;">多合一试纸（仅作日常快筛）</div>
                  <div style="font-size:15px;color:#94a3b8;line-height:1.55;">几秒出结果方便，但受潮易氧化、低浓度色差极小，亚盐已超标时容易误判为白色。</div>
                </div>
              </div>
              <div class="warn-strip" style="opacity:${st>=4?1:0.25};">
                常见误区：新缸开三天测出“氨 0 · 亚盐 0 · 硝酸盐 0” ≠ 水质完美 —— 恰恰说明硝化循环压根还没启动！
              </div>
            </div>`;
          return;
        }

        // 8. Ch.3 Bottled Bacteria Truth Card
        if (callout.type === 'bacteria_truth_card') {
          const st = callout.stage || 1;
          calloutLayer.innerHTML = `
            <div class="callout-card board-center" style="opacity:${enter.toFixed(3)}; transform:translate(-50%, ${yOff.toFixed(1)}px);">
              <div class="board-head">
                <div class="board-h1">瓶装硝化细菌真相：为什么多数买来只“清浑”不“降氨”？</div>
                <span class="board-pill">实操 ③ · 生物学避坑</span>
              </div>
              <div class="compare-2">
                <div class="cmp-box" style="border-color:${st===1?'#fbbf24':'#334155'}; opacity:${st>=1?1:0.35};">
                  <div style="font-size:13px;font-weight:800;color:#fcd34d;margin-bottom:6px;">真正负责降氨 / 降亚盐的主角</div>
                  <div style="font-size:22px;font-weight:700;color:#f8fafc;margin-bottom:10px;">亚硝酸菌 &amp; 硝酸菌（好氧自养菌）</div>
                  <div style="font-size:16px;color:#cbd5e1;line-height:1.6;">
                    • <b>不产生芽孢</b>，无法像酵母粉一样晒干长期保存<br/>
                    • <b>重度耗氧</b>，密封在无氧常温塑料瓶里数月，活菌率极低<br/>
                    • 仅少数正规低温 / 特殊休眠活菌液可缩短开缸至 1~2 周（仍需滤材 + 氧气 + 氨源）
                  </div>
                </div>
                <div class="cmp-box" style="border-color:${st===2?'#f87171':'#334155'}; opacity:${st>=2?1:0.35};">
                  <div style="font-size:13px;font-weight:800;color:#fca5a5;margin-bottom:6px;">十几元大瓶、保质期 2~3 年的常见成分</div>
                  <div style="font-size:22px;font-weight:700;color:#f8fafc;margin-bottom:10px;">枯草芽孢杆菌 / 乳酸菌 / 光合菌（异养菌）</div>
                  <div style="font-size:16px;color:#cbd5e1;line-height:1.6;">
                    • 能分解有机碎屑、絮凝悬浮物，让浑水第二天看起来很清澈<br/>
                    • <b>无法替代硝化菌</b>把 NH₄⁺ 氧化成 NO₂⁻ 和 NO₃⁻<br/>
                    • 视觉上水变空气感，实测氨氮和亚硝酸盐照样爆表
                  </div>
                </div>
              </div>
              <div style="border-radius:12px;padding:15px 22px;background:rgba(30,41,59,0.75);border:1px solid #475569;margin-bottom:16px;font-size:16px;color:#e2e8f0;opacity:${st>=3?1:0.3};">
                正规休眠活菌液只是“火种”，前提依然是缸里有<b>滤材、溶氧、可控氨源</b>，不存在“今天倒菌明天满缸下鱼”。
              </div>
              <div class="good-strip" style="opacity:${st>=4?1:0.25};">
                最省钱也最快的启动方案：从确定无鱼病的健康老缸里，剪一块老滤棉或抓一把老滤材直接放入新过滤。
              </div>
            </div>`;
          return;
        }

        // 9. Ch.4 NH4+ vs NO3- Energy Card
        if (callout.type === 'nh4_vs_no3_energy') {
          const st = callout.stage || 1;
          calloutLayer.innerHTML = `
            <div class="callout-card card-energy-cmp" style="opacity:${enter.toFixed(3)}; transform:translate(-50%, ${yOff.toFixed(1)}px);">
              <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-bottom:${st>=2?'14px':'0'};">
                <div style="border-radius:12px;padding:16px 20px;background:rgba(6,78,59,0.45);border:1.5px solid #22c55e;">
                  <div style="font-size:18px;font-weight:800;color:#86efac;margin-bottom:4px;">NH<sub>4</sub><sup>+</sup> (-3) · 现成原料（零还原耗能）</div>
                  <div style="font-size:15px;color:#d1fae5;line-height:1.45;">本身已是 -3 价，抓进细胞直接合成氨基酸，所有水草和藻类都会优先抢食。</div>
                </div>
                <div style="border-radius:12px;padding:16px 20px;background:rgba(15,23,42,0.88);border:1.5px solid #334155;">
                  <div style="font-size:18px;font-weight:800;color:#fcd34d;margin-bottom:4px;">NO<sub>3</sub><sup>−</sup> (+5) · 需先耗能还原</div>
                  <div style="font-size:15px;color:#cbd5e1;line-height:1.45;">必须消耗光照还原力，逐步注入 8 个电子从 +5 拉回 -3 才能利用。</div>
                </div>
              </div>
              ${st >= 2 ? `
              <div class="warn-strip" style="font-size:16px;padding:12px 18px;">
                新缸爆藻根源：藻类结构简单、繁殖快于水草，水体一冒出富余 NH<sub>4</sub><sup>+</sup> 立刻抢食爆发 —— 先查过滤与氨源，别猛倒除藻剂。
              </div>` : ''}
            </div>`;
          return;
        }

        // 10. Ch.4 Assimilation Two Exits Card
        if (callout.type === 'assim_exits') {
          const st = callout.stage || 1;
          calloutLayer.innerHTML = `
            <div class="callout-card card-exits" style="opacity:${enter.toFixed(3)}; transform:translateY(${yOff.toFixed(1)}px);">
              <div class="eq-header">
                <div style="font-size:22px;font-weight:800;color:#f8fafc;">同化终点的胜负手：氮到底走没走？</div>
                <span class="board-pill" style="background:rgba(16,185,129,0.18);border-color:#10b981;color:#a7f3d0;">两个分岔口</span>
              </div>
              <div class="exit-row ${st===1?'hl-orange':''}">
                <div style="font-size:20px;font-weight:800;color:#fdba74;margin-bottom:6px;">▼ 向下橙色：闭环回流（死循环）</div>
                <div style="font-size:15.5px;color:#e2e8f0;line-height:1.55;">
                  氮只是暂存在草和藻里。枯叶、死藻、脏滤棉不清理，腐烂后直接掉回中层蛋白质重新氨化 → <b>烂草 · 冒氨 · 爆藻恶性循环</b>。
                </div>
              </div>
              <div class="exit-row ${st===2?'hl-green':''}">
                <div style="font-size:20px;font-weight:800;color:#86efac;margin-bottom:6px;">▲ 向上亮绿：物理移出（真正脱氮）</div>
                <div style="font-size:15.5px;color:#e2e8f0;line-height:1.55;">
                  <b>修剪水草拿出缸 · 刮藻抽走 · 洗滤棉 · 换水</b>。<br/>
                  植物和藻负责把水里的氮打包，把垃圾袋拎出门还得靠你。
                </div>
              </div>
            </div>`;
          return;
        }

        // 11. Ch.5 Assimilation vs Dissimilation Card (top half)
        if (callout.type === 'assim_vs_dissim') {
          calloutLayer.innerHTML = `
            <div class="callout-card card-top-banner" style="opacity:${enter.toFixed(3)}; transform:translate(-50%, ${yOff.toFixed(1)}px);">
              <div style="font-size:22px;font-weight:800;color:#f8fafc;margin-bottom:14px;">一句话分清：同化还原 vs 异化还原（反硝化）</div>
              <div class="compare-2" style="margin-bottom:0;">
                <div class="cmp-box" style="border-color:rgba(16,185,129,0.75);background:rgba(6,78,59,0.35);">
                  <div style="font-size:19px;font-weight:800;color:#6ee7b7;margin-bottom:6px;">顶层 · 同化型还原（氮留缸内）</div>
                  <div style="font-size:15.5px;color:#e2e8f0;line-height:1.5;">水草 / 藻 / 菌把 NO<sub>3</sub><sup>−</sup> 还原成 -3 价用来长身体，氮依然留在鱼缸系统里。</div>
                </div>
                <div class="cmp-box" style="border-color:rgba(34,211,238,0.85);background:rgba(8,51,68,0.45);">
                  <div style="font-size:19px;font-weight:800;color:#67e8f9;margin-bottom:6px;">底层 · 异化型还原（氮变气体排出）</div>
                  <div style="font-size:15.5px;color:#e2e8f0;line-height:1.5;">缺氧角落的反硝化菌被迫把 NO<sub>3</sub><sup>−</sup> 当“氧气替代品”呼吸产能，顺手把氮变成 N<sub>2</sub> 气泡排掉。</div>
                </div>
              </div>
            </div>`;
          return;
        }

        // 12. Ch.5 Denitrification Reality Check (top half)
        if (callout.type === 'denit_reality') {
          const st = callout.stage || 1;
          calloutLayer.innerHTML = `
            <div class="callout-card card-top-banner" style="opacity:${enter.toFixed(3)}; transform:translate(-50%, ${yOff.toFixed(1)}px); border-color:rgba(34,211,238,0.75);">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
                <div style="font-size:24px;font-weight:800;color:#f8fafc;">普通淡水缸反硝化祛魅：为什么不建议迷信“免换水神滤材”？</div>
                <span class="board-pill" style="background:rgba(34,211,238,0.16);border-color:#22d3ee;color:#a5f3fc;">三项严苛条件</span>
              </div>
              <div class="denit-grid-3">
                <div class="cmp-box" style="padding:16px 20px;border-color:${st===1?'#22d3ee':'#334155'};">
                  <div style="font-size:18px;font-weight:800;color:#67e8f9;margin-bottom:4px;">① 严格低氧</div>
                  <div style="font-size:14.5px;color:#cbd5e1;line-height:1.45;">氧化亚氮还原酶 (Nos) 极怕氧，稍进富氧水立刻停摆。</div>
                </div>
                <div class="cmp-box" style="padding:16px 20px;border-color:${st===1?'#22d3ee':'#334155'};">
                  <div style="font-size:18px;font-weight:800;color:#67e8f9;margin-bottom:4px;">② 极慢渗流</div>
                  <div style="font-size:14.5px;color:#cbd5e1;line-height:1.45;">大流量冲刷会带氧失效；彻底死水区又会滋生硫化氢。</div>
                </div>
                <div class="cmp-box" style="padding:16px 20px;border-color:${st===1?'#22d3ee':'#334155'};">
                  <div style="font-size:18px;font-weight:800;color:#67e8f9;margin-bottom:4px;">③ 足量有机碳</div>
                  <div style="font-size:14.5px;color:#cbd5e1;line-height:1.45;">缺乏匹配比例的有机碳作电子供体，还原无法走完。</div>
                </div>
              </div>
              ${st >= 2 ? `
              <div class="warn-strip" style="font-size:16.5px;padding:13px 20px;margin-bottom:${st>=3?'12px':'0'};">
                半吊子厌氧区风险：卡死在第一步 → 剧毒 NO<sub>2</sub><sup>−</sup> 倒灌回主缸；彻底死水区 → 产生臭鸡蛋味剧毒硫化氢 (H<sub>2</sub>S)。
              </div>` : ''}
              ${st >= 3 ? `
              <div class="good-strip" style="font-size:16.5px;padding:12px 20px;">
                结论：普通裸缸 / 薄底砂淡水缸很难稳定建立足量反硝化，懂原理即可，别为“免换水滤材”交学费。
              </div>` : ''}
            </div>`;
          return;
        }

        // 13. Ch.6 Three Tank Types Mapping
        if (callout.type === 'tank_types') {
          const st = callout.stage || 1;
          calloutLayer.innerHTML = `
            <div class="callout-card board-center" style="opacity:${enter.toFixed(3)}; transform:translate(-50%, ${yOff.toFixed(1)}px); top:140px;">
              <div class="board-head">
                <div class="board-h1">三种常见淡水缸：对号入座看核心引擎</div>
                <span class="board-pill">理论落回现实</span>
              </div>
              <div class="tank-grid-3">
                <div class="tank-col ${st===1?'active-ox':(st>1?'shown':'')}">
                  <div style="font-size:13px;font-weight:800;color:#fcd34d;margin-bottom:6px;">TYPE 01 · 仅中层发力</div>
                  <div style="font-size:24px;font-weight:800;color:#f8fafc;margin-bottom:12px;">裸缸 / 无草石景缸</div>
                  <div style="font-size:16px;color:#e2e8f0;line-height:1.65;">
                    • 主战场：<b>中层有氧硝化</b><br/>
                    • 做好滤材、稳定水流与充足溶氧<br/>
                    • 靠<b>每周规律换水</b>稀释排出 NO₃⁻，最干净省心
                  </div>
                </div>
                <div class="tank-col ${st===2?'active-as':(st>2?'shown':'')}">
                  <div style="font-size:13px;font-weight:800;color:#6ee7b7;margin-bottom:6px;">TYPE 02 · 中层 + 顶层双核</div>
                  <div style="font-size:24px;font-weight:800;color:#f8fafc;margin-bottom:12px;">常规水草缸</div>
                  <div style="font-size:16px;color:#e2e8f0;line-height:1.65;">
                    • 主战场：<b>硝化 + 水草同化吸收</b><br/>
                    • 稳住光照与草况，让水草抢赢藻类<br/>
                    • 关键：<b>勤剪老叶烂叶并拿出缸</b>，斩断橙色回流线
                  </div>
                </div>
                <div class="tank-col ${st===3?'active-red':''}">
                  <div style="font-size:13px;font-weight:800;color:#67e8f9;margin-bottom:6px;">TYPE 03 · 三层慢速协同</div>
                  <div style="font-size:24px;font-weight:800;color:#f8fafc;margin-bottom:12px;">厚砂古法 / 生态缸</div>
                  <div style="font-size:16px;color:#e2e8f0;line-height:1.65;">
                    • 三层都在低负荷下缓慢运转<br/>
                    • 能少换水的底层秘密：<b>极低鱼密度 + 大量植物</b><br/>
                    • 一旦贪心多塞鱼，负荷超标照样崩盘
                  </div>
                </div>
              </div>
            </div>`;
          return;
        }

        // 14. Ch.6 Four Daily Control Valves
        if (callout.type === 'four_valves') {
          const st = callout.stage || 1;
          const v = [
            { cls: st===1?'active':(st>1?'shown':''), tag: 'VALVE 01 · 卡死源头', c: '#fcd34d', t: '少喂 · 勤吸便 · 立刻捞烂叶死鱼', d: '把污染掐死在最左边的蛋白质阶段，减轻整条氮循环负荷。' },
            { cls: st===2?'active':(st>2?'shown':''), tag: 'VALVE 02 · 护住中层', c: '#fcd34d', t: '保水流溶氧 · 原缸水轻漂滤材', d: '绝不用自来水猛冲滤材，也绝不一次性把所有旧滤材全换新。' },
            { cls: st===3?'active-as':(st>3?'shown':''), tag: 'VALVE 03 · 用好顶层', c: '#6ee7b7', t: '开缸看双峰 · 爆藻先查氨 · 养草靠修剪', d: '用植物把氮打包后，务必通过物理修剪与清理把氮请出鱼缸。' },
            { cls: st===4?'active-red':'', tag: 'VALVE 04 · 换水兜底', c: '#67e8f9', t: '规律适量换水 = 终极稳妥开关', d: '普通淡水缸成本最低、最稳定，同时解决硝酸盐堆积与老缸跌酸。' }
          ];
          calloutLayer.innerHTML = `
            <div class="callout-card board-center" style="opacity:${enter.toFixed(3)}; transform:translate(-50%, ${yOff.toFixed(1)}px); top:126px;">
              <div class="board-head">
                <div class="board-h1">忘记化学式也没关系：记住这 4 条日常控制阀门</div>
                <span class="board-pill">淡水养鱼执行清单</span>
              </div>
              <div class="valve-grid-2">
                ${v.map(x => `
                  <div class="valve-card ${x.cls}">
                    <div style="font-size:14px;font-weight:800;color:${x.c};margin-bottom:8px;">${x.tag}</div>
                    <div style="font-size:23px;font-weight:800;color:#f8fafc;margin-bottom:10px;">${x.t}</div>
                    <div style="font-size:16px;color:#cbd5e1;line-height:1.55;">${x.d}</div>
                  </div>`).join('')}
              </div>
            </div>`;
          return;
        }

        // 15. Outro Credit
        if (callout.type === 'outro_credit') {
          calloutLayer.innerHTML = `
            <div class="callout-card card-outro" style="opacity:${enter.toFixed(3)};">
              <div style="display:inline-flex;gap:10px;margin-bottom:20px;">
                <span style="width:12px;height:12px;border-radius:50%;background:#34d399;display:inline-block;"></span>
                <span style="width:12px;height:12px;border-radius:50%;background:#fbbf24;display:inline-block;"></span>
                <span style="width:12px;height:12px;border-radius:50%;background:#22d3ee;display:inline-block;"></span>
              </div>
              <div style="font-size:36px;font-weight:800;color:#f8fafc;letter-spacing:1px;margin-bottom:14px;">
                鱼缸氮循环全景 · 无跳步长科普
              </div>
              <div style="font-size:19px;color:#94a3b8;margin-bottom:30px;">
                同化（生物合成） · 氧化（有氧硝化） · 还原（厌氧反硝化）
              </div>
              <div style="height:1px;background:rgba(71,85,105,0.6);margin:0 auto 26px;width:72%;"></div>
              <div style="font-size:20px;font-weight:700;color:#e2e8f0;margin-bottom:10px;">
                策划 / 讲述：小六 &nbsp;&nbsp;·&nbsp;&nbsp; 流程图与视觉协同：Gemini
              </div>
              <div style="font-size:16px;color:#94a3b8;">
                建议收藏备用 · 排查爆藻、开缸双峰与水质波动时随时对照
              </div>
            </div>`;
        }
      }

      function getSegmentState(t) {
        const segs = TIMELINE.segments;
        if (!segs.length) return null;

        let idx = segs.length - 1;
        for (let i = 0; i < segs.length; i++) {
          const nextStart = i + 1 < segs.length ? segs[i + 1].start_sec : TIMELINE.total_duration_sec + 1;
          if (t < nextStart) {
            idx = i;
            break;
          }
        }
        return { idx, seg: segs[idx], prev: idx > 0 ? segs[idx - 1] : segs[idx] };
      }

      window.renderAt = function (t) {
        if (!TIMELINE) return;
        const clampedT = Math.max(0, Math.min(t, TIMELINE.total_duration_sec));
        const info = getSegmentState(clampedT);
        if (!info) return;

        const { seg, prev } = info;
        const segDur = Math.max(0.05, seg.end_sec - seg.start_sec);
        const localT = clampedT - seg.start_sec;
        const segProgress = Math.max(0, Math.min(1, localT / segDur));

        updateChapters(seg.chapter, seg.focus);
        timeReadout.textContent = fmtTime(clampedT) + ' / ' + fmtTime(TIMELINE.total_duration_sec);

        const glideDur = Math.min(0.85, segDur * 0.45);
        const camP = easeInOutCubic(Math.max(0, Math.min(1, localT / Math.max(0.001, glideDur))));
        const cx = lerp(prev.camera.cx, seg.camera.cx, camP);
        const cy = lerp(prev.camera.cy, seg.camera.cy, camP);
        const zoom = lerp(prev.camera.zoom, seg.camera.zoom, camP);

        const scale = BASE_SCALE * zoom;
        const tx = STAGE_CX - cx * scale;
        const ty = STAGE_CY - cy * scale;
        svgEl.style.transform = `translate3d(${tx.toFixed(2)}px, ${ty.toFixed(2)}px, 0) scale(${scale.toFixed(5)})`;

        svgEl.classList.remove('focus-assimilation', 'focus-oxidation', 'focus-reduction');
        if (seg.focus && seg.focus !== 'all') {
          svgEl.classList.add('focus-' + seg.focus);
        }

        const hlSet = new Set(seg.highlights || []);
        svgEl.classList.toggle('has-spotlight', hlSet.size > 0);
        itemMap.forEach((el, id) => {
          el.classList.toggle('is-spot', hlSet.has(id));
        });

        const pulseScale = seg.pulse_valence ? (1 + 0.14 * (0.5 + 0.5 * Math.sin(clampedT * 4.8))) : 1;
        for (const vg of valenceGroups) {
          if (seg.pulse_valence && (hlSet.size === 0 || hlSet.has(vg.id))) {
            vg.el.setAttribute('transform', `${vg.baseTransform} scale(${pulseScale.toFixed(3)})`);
          } else {
            vg.el.setAttribute('transform', vg.baseTransform);
          }
        }

        renderParticles(seg.flows, clampedT);
        renderCallout(seg.callout, prev.callout, segProgress, clampedT);

        const inVoiceWindow = clampedT >= seg.start_sec - 0.02 && clampedT <= seg.end_sec + 0.12;
        if (inVoiceWindow && seg.sub_html) {
          subtitleBox.innerHTML = seg.sub_html;
          subtitleBox.classList.remove('empty');
        } else {
          subtitleBox.innerHTML = '';
          subtitleBox.classList.add('empty');
        }
      };

      async function boot() {
        try {
          const resp = await fetch('./timeline_data.json?ts=' + Date.now());
          if (!resp.ok) throw new Error('HTTP ' + resp.status);
          TIMELINE = await resp.json();
          buildChapterStrip(TIMELINE.chapters_meta || []);
          window.renderAt(0);
          window.__READY__ = true;
        } catch (err) {
          window.__ERROR__ = String(err && err.stack ? err.stack : err);
          window.__READY__ = true;
        }
      }

      boot();
    })();
  </script>
</body>
</html>
"""


def main() -> None:
    if not SOURCE_HTML.is_file():
        raise FileNotFoundError(f"Missing {SOURCE_HTML}")
    svg = extract_svg(SOURCE_HTML.read_text(encoding="utf-8"))
    STAGE_DIR.mkdir(parents=True, exist_ok=True)
    html = STAGE_TEMPLATE.replace("__EMBEDDED_SVG__", svg)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Built stage: {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
