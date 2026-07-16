# 🌉 Lively Bridge

> 静态壁纸 → Lively 动态桌面 | AI 生成 + 自动轮播 + 粒子特效

把 AI 生成的静态壁纸（wallpaper-lab / Stable Diffusion / ComfyUI）自动变成 [Lively Wallpaper](https://github.com/rocksdanister/lively) 动态桌面。

---

## ✨ 功能

| 功能 | 说明 |
|------|------|
| 📂 **文件夹监控** | 监控 output 目录，新壁纸自动推送到桌面 |
| 🎞️ **AI 轮播** | HTML 淡入淡出轮播（省内存，~5MB） |
| ✨ **粒子梦境** | Canvas 金色粒子浮动叠加（~15MB） |
| 🌌 **极光着色器** | WebGL GPU 渲染极光（~2MB 显存） |
| ⏰ **定时生成** | 周期性触发 wallpaper-lab AI 出图 |

---

## 🚀 快速开始

### 前提
- Windows 10/11
- [Lively Wallpaper](https://github.com/rocksdanister/lively) v2.0+ 已安装
- Python 3.8+

### 安装
```bash
git clone https://github.com/xingchuanshibazi-pixel/lively-bridge.git
cd lively-bridge
pip install -r requirements.txt
```

### 使用

```bash
# 把图片文件夹变成动态轮播壁纸
python bridge.py slideshow ./my-wallpapers

# 监控 wallpaper-lab 输出目录，自动更新桌面
python bridge.py watch F:/claude/wallpaper-lab/output

# 手动导入一张 AI 壁纸
python bridge.py import sunset_anime.png

# 每30分钟自动生成一批抽象壁纸
python bridge.py schedule --interval 30 --preset abstract

# 查看可用模板
python bridge.py list
```

---

## 📁 项目结构

```
lively-bridge/
├── bridge.py              # 主程序（CLI）
├── config.yaml            # 配置文件
├── wallpapers/
│   ├── ai-slideshow/      # HTML 图片轮播
│   ├── particle-dream/    # Canvas 粒子特效
│   └── shader-aurora/     # WebGL 极光着色器
└── scripts/               # 辅助脚本
```

---

## 🧩 与 wallpaper-lab 配合

```
wallpaper-lab (AI 出图)  →  output/  →  Lively Bridge (监控)  →  Lively (桌面)
     ↓                         ↓                    ↓
  ComfyUI SD              PNG/MP4 文件         HTML/Canvas/WebGL
```

### 典型工作流

1. **启动 ComfyUI**（如果要用 SD 模式）
2. **启动 wallpaper-lab** 批量出图：`python wallpaper.py batch --preset sd`
3. **启动 Lively Bridge** 监控：`python bridge.py watch`
4. 壁纸自动轮播，新图出现自动切换

---

## 💾 4GB 内存优化

| 模板 | 内存占用 | 说明 |
|------|----------|------|
| `ai-slideshow` | ~5MB | 纯 DOM + CSS transition |
| `particle-dream` | ~15MB | 80个粒子 Canvas |
| `shader-aurora` | ~2MB VRAM | GPU 渲染，不占 RAM |

Lively Wallpaper 本身 ~150MB（空闲时自动暂停）。

---

## 📄 许可

MIT License

---

🤖 Generated with [Claude Code](https://claude.com/claude-code)
