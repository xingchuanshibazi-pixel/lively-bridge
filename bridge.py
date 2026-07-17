#!/usr/bin/env python
"""
Lively Bridge — 静态壁纸 → Lively 动态桌面
============================================
把 AI 生成的静态壁纸自动变成 Lively Wallpaper 的动态桌面。

用法:
  python bridge.py watch                    # 监控文件夹，自动导入 Lively
  python bridge.py import <图片/视频>       # 手动导入单个文件
  python bridge.py slideshow <文件夹>       # 生成 HTML 轮播壁纸
  python bridge.py schedule --interval 30   # 定时触发 AI 生成
  python bridge.py list                     # 列出可用动态壁纸模板

依赖: Python 3.8+, Lively Wallpaper v2.0+ (已安装)
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import argparse
import json
import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Optional

# ─── 路径常量 ───
SCRIPT_DIR = Path(__file__).parent
WALLPAPERS_DIR = SCRIPT_DIR / "wallpapers"
LIVELY_LIBRARY = Path(os.environ.get("LOCALAPPDATA", "")) / "Lively Wallpaper" / "Library" / "wallpapers"
LIVELY_LAYOUT = Path(os.environ.get("LOCALAPPDATA", "")) / "Lively Wallpaper" / "WallpaperLayout.json"

# wallpaper-lab 集成（可选）
WALLPAPER_LAB_DIR = Path("F:/claude/projects/wallpaper-lab")


# ═══════════════════════════════════════════════════════════
# 核心功能
# ═══════════════════════════════════════════════════════════

def cmd_watch(args):
    """监控文件夹 → 自动导入 Lively"""
    watch_dir = Path(args.folder).resolve()
    if not watch_dir.exists():
        print(f"❌ 文件夹不存在: {watch_dir}")
        print(f"💡 创建它: mkdir {watch_dir}")
        return

    interval = args.interval
    template = args.template or "ai-slideshow"

    print(f"👁️  监控: {watch_dir}")
    print(f"⏱️  间隔: {interval}s | 模板: {template}")
    print(f"📂 Lively: {LIVELY_LIBRARY}")
    print(f"\n按 Ctrl+C 停止...\n")

    seen = set()
    # 扫描已有文件
    for f in _scan_images(watch_dir):
        seen.add(f.name)

    try:
        while True:
            for f in _scan_images(watch_dir):
                if f.name not in seen:
                    seen.add(f.name)
                    print(f"🆕 新壁纸: {f.name}")
                    _create_slideshow_wallpaper(watch_dir, template)
                    _set_lively_wallpaper(template)
                    break  # 只更新一次，等下一轮
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n👋 停止监控")


def cmd_import(args):
    """手动导入文件到 Lively"""
    src = Path(args.file).resolve()
    if not src.exists():
        print(f"❌ 文件不存在: {src}")
        return

    ext = src.suffix.lower()

    if ext in (".mp4", ".webm", ".avi", ".mov"):
        _import_video_wallpaper(src)
    elif ext in (".gif"):
        _import_gif_wallpaper(src)
    elif ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
        # 单张图片 → 创建 slideshow 并复制进去
        dest_dir = _ensure_wallpaper_dir("ai-import")
        shutil.copy2(str(src), str(dest_dir / src.name))
        _create_slideshow_wallpaper(dest_dir, "ai-import")
        _set_lively_wallpaper("ai-import")
        print(f"✅ 已导入并设为桌面: {src.name}")
    else:
        print(f"⚠️ 不支持格式: {ext}")


def cmd_slideshow(args):
    """从文件夹生成 HTML 轮播壁纸"""
    folder = Path(args.folder).resolve()
    if not folder.exists():
        print(f"❌ 文件夹不存在: {folder}")
        return

    images = _scan_images(folder)
    if not images:
        print(f"❌ 文件夹中没有图片: {folder}")
        return

    name = args.name or "my-slideshow"
    interval = args.interval
    effect = args.effect or "fade"

    _create_slideshow_wallpaper(folder, name, interval, effect)
    _set_lively_wallpaper(name)
    print(f"✅ 轮播壁纸已创建: {name} ({len(images)} 张, {interval}s/{effect})")


def cmd_schedule(args):
    """定时触发 wallpaper-lab 生成壁纸"""
    if not WALLPAPER_LAB_DIR.exists():
        print(f"❌ wallpaper-lab 未找到: {WALLPAPER_LAB_DIR}")
        print("💡 请修改 bridge.py 中的 WALLPAPER_LAB_DIR")
        return

    interval_min = args.interval
    preset = args.preset or "sd"
    orientation = args.orientation or "landscape"

    print(f"⏰ 定时生成: 每 {interval_min} 分钟")
    print(f"🎨 预设: {preset} | 方向: {orientation}")
    print(f"\n按 Ctrl+C 停止...\n")

    try:
        while True:
            print(f"\n🖼️  [{time.strftime('%H:%M:%S')}] 生成壁纸...")
            import subprocess
            result = subprocess.run(
                ["python", str(WALLPAPER_LAB_DIR / "wallpaper.py"), "batch",
                 "--preset", preset, "--orientation", orientation],
                cwd=str(WALLPAPER_LAB_DIR),
                capture_output=True, text=True, timeout=600
            )
            if result.returncode == 0:
                print("   ✅ 生成完成")
            else:
                print(f"   ⚠️ 错误: {result.stderr[:200]}")
            time.sleep(interval_min * 60)
    except KeyboardInterrupt:
        print("\n👋 停止定时")


def cmd_list(args):
    """列出可用动态壁纸模板"""
    print("╔══════════════════════════════════════════╗")
    print("║   Lively Bridge — 动态壁纸模板           ║")
    print("╠══════════════════════════════════════════╣")

    templates = {
        "ai-slideshow": "AI 图片幻灯片（淡入淡出轮播）",
        "particle-dream": "Canvas 粒子梦境（粒子浮动 + 背景图）",
        "shader-aurora": "WebGL 极光着色器（纯 GPU 渲染）",
    }

    for name, desc in templates.items():
        dir_path = WALLPAPERS_DIR / name
        exists = "✅" if dir_path.exists() else "⏳"
        size_kb = sum(f.stat().st_size for f in dir_path.rglob("*") if f.is_file()) / 1024 if dir_path.exists() else 0
        print(f"║  {exists} {name:<20s} {size_kb:>6.0f}KB  {desc}")

    print("║")
    print("║  🚀 快速开始:")
    print("║    python bridge.py slideshow ./my-images")
    print("║    python bridge.py watch ./my-images")
    print("║    python bridge.py import wallpaper.png")
    print("╚══════════════════════════════════════════╝")

    # 显示已安装的 Lively 壁纸
    if LIVELY_LIBRARY.exists():
        custom = [d.name for d in LIVELY_LIBRARY.iterdir() if d.is_dir() and not d.name.startswith(".")]
        if custom:
            print(f"\n📂 Lively 库中壁纸 ({len(custom)} 个):")
            for c in custom:
                info_path = LIVELY_LIBRARY / c / "LivelyInfo.json"
                if info_path.exists():
                    with open(info_path, "r", encoding="utf-8") as f:
                        info = json.load(f)
                    print(f"   • {info.get('Title', c)} — {info.get('Desc', '')}")


# ═══════════════════════════════════════════════════════════
# 内部工具函数
# ═══════════════════════════════════════════════════════════

def _scan_images(folder: Path):
    """扫描文件夹中的图片文件（排除 4x 超分和预览文件）"""
    exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
    files = []
    for f in sorted(folder.iterdir()):
        if f.suffix.lower() in exts and f.is_file():
            name = f.stem
            # 跳过超分和预览文件
            if name.endswith("_4x") or name.endswith("_preview"):
                continue
            files.append(f)
    return files


def _ensure_wallpaper_dir(name: str) -> Path:
    """确保 Lively wallpaper 目录存在"""
    # 找到或创建同名目录
    for d in LIVELY_LIBRARY.iterdir() if LIVELY_LIBRARY.exists() else []:
        info_path = d / "LivelyInfo.json"
        if info_path.exists():
            try:
                with open(info_path, "r", encoding="utf-8") as f:
                    info = json.load(f)
                if info.get("Title") == name:
                    return d
            except:
                pass

    # 创建新的
    uid = name.replace(" ", "-").lower()[:8] + "-" + uuid.uuid4().hex[:6]
    dest = LIVELY_LIBRARY / uid
    dest.mkdir(parents=True, exist_ok=True)
    return dest


def _create_slideshow_wallpaper(image_folder: Path, name: str = "ai-slideshow",
                                 interval: int = 30, effect: str = "fade"):
    """创建 HTML 图片轮播壁纸（复制图片到 Lively 目录避免 file:// 问题）"""
    dest = _ensure_wallpaper_dir(name)

    images = _scan_images(image_folder)
    if not images:
        print("⚠️ 没有找到图片")
        return

    # 复制图片到 Lively 壁纸目录
    img_dir = dest / "images"
    img_dir.mkdir(exist_ok=True)
    image_names = []
    for img in images:
        dst_name = img.name
        shutil.copy2(str(img), str(img_dir / dst_name))
        image_names.append("images/" + dst_name)

    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ background:#000; overflow:hidden; width:100vw; height:100vh; }}
.slide {{ position:absolute; top:0; left:0; width:100%; height:100%;
  background-size:cover; background-position:center;
  background-repeat:no-repeat;
  opacity:0; transition: opacity {1 if effect == 'fade' else 0}s ease-in-out; }}
.slide.active {{ opacity:1; }}
</style></head><body>
<div id="container"></div>
<script>
const IMAGES = {json.dumps(image_names)};
const INTERVAL = {interval * 1000};
let idx = 0;
const container = document.getElementById('container');

const slides = [document.createElement('div'), document.createElement('div')];
slides.forEach(s => {{ s.className = 'slide'; container.appendChild(s); }});

function preload(url) {{
  return new Promise((resolve) => {{
    const img = new Image();
    img.onload = () => resolve();
    img.onerror = () => resolve();
    img.src = url;
  }});
}}

async function show(nextIdx) {{
  const n = nextIdx % 2;
  const img = slides[n];
  img.style.backgroundImage = 'url(' + IMAGES[nextIdx] + ')';
  await preload(IMAGES[nextIdx]);
  slides.forEach(s => s.classList.remove('active'));
  img.classList.add('active');
  idx = nextIdx;
}}

show(0);
setInterval(() => {{
  const next = (idx + 1) % IMAGES.length;
  show(next);
}}, INTERVAL);
</script></body></html>"""

    with open(dest / "index.html", "w", encoding="utf-8") as f:
        f.write(html)

    # LivelyInfo.json
    info = {
        "AppVersion": "2.2.1.0",
        "Title": name,
        "Thumbnail": "",
        "Preview": "",
        "Desc": f"AI壁纸轮播 ({len(images)}张, {interval}s/{effect})",
        "Author": "Lively Bridge",
        "License": "MIT",
        "Contact": "https://github.com/xingchuanshibazi-pixel/lively-bridge",
        "Type": 1,
        "FileName": "index.html",
        "Arguments": None,
        "IsAbsolutePath": False
    }
    with open(dest / "LivelyInfo.json", "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2, ensure_ascii=False)

    print(f"   📄 HTML壁纸 → {dest.name}/index.html")


def _set_lively_wallpaper(name: str):
    """设置 Lively 当前壁纸（通过修改 WallpaperLayout.json）"""
    # 查找壁纸目录
    target_dir = None
    for d in LIVELY_LIBRARY.iterdir() if LIVELY_LIBRARY.exists() else []:
        info_path = d / "LivelyInfo.json"
        if info_path.exists():
            try:
                with open(info_path, "r", encoding="utf-8") as f:
                    info = json.load(f)
                if info.get("Title") == name:
                    target_dir = d
                    break
            except:
                pass

    if not target_dir:
        print(f"⚠️ 找不到壁纸: {name}")
        return

    # 读取当前布局
    if LIVELY_LAYOUT.exists():
        with open(LIVELY_LAYOUT, "r", encoding="utf-8") as f:
            layout = json.load(f)
    else:
        layout = []

    # 更新
    info_path = str(target_dir).replace(chr(92), "/")
    if layout and len(layout) > 0:
        layout[0]["LivelyInfoPath"] = info_path
    else:
        layout = [{
            "LivelyInfoPath": info_path,
            "LivelyScreen": {
                "isStale": False,
                "Bounds": "0, 0, 1920, 1080",
                "DeviceName": "\\\\.\\DISPLAY1",
                "DisplayName": "Generic PnP Monitor",
                "Index": 1,
                "IsPrimary": True,
                "WorkingArea": "0, 0, 1920, 1080"
            }
        }]

    with open(LIVELY_LAYOUT, "w", encoding="utf-8") as f:
        json.dump(layout, f, indent=2, ensure_ascii=False)

    print(f"   🖥️  Lively 桌面已切换 → {name}")


def _import_video_wallpaper(video_path: Path):
    """导入视频壁纸"""
    dest = _ensure_wallpaper_dir(f"video-{video_path.stem}")
    shutil.copy2(str(video_path), str(dest / video_path.name))

    info = {
        "AppVersion": "2.2.1.0",
        "Title": f"Video - {video_path.stem}",
        "Desc": f"视频壁纸: {video_path.name}",
        "Author": "Lively Bridge",
        "Type": 2,  # video type
        "FileName": video_path.name,
        "Arguments": "--loop",
        "IsAbsolutePath": False
    }
    with open(dest / "LivelyInfo.json", "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2, ensure_ascii=False)

    _set_lively_wallpaper(f"video-{video_path.stem}")
    print(f"✅ 视频壁纸已导入: {video_path.name}")


def _import_gif_wallpaper(gif_path: Path):
    """导入 GIF 壁纸"""
    dest = _ensure_wallpaper_dir(f"gif-{gif_path.stem}")
    shutil.copy2(str(gif_path), str(dest / gif_path.name))

    info = {
        "AppVersion": "2.2.1.0",
        "Title": f"GIF - {gif_path.stem}",
        "Desc": f"GIF壁纸: {gif_path.name}",
        "Author": "Lively Bridge",
        "Type": 3,
        "FileName": gif_path.name,
        "IsAbsolutePath": False
    }
    with open(dest / "LivelyInfo.json", "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2, ensure_ascii=False)

    _set_lively_wallpaper(f"gif-{gif_path.stem}")
    print(f"✅ GIF壁纸已导入: {gif_path.name}")


# ═══════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="Lively Bridge — 静态壁纸 → Lively 动态桌面",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python bridge.py slideshow ./my-wallpapers
  python bridge.py watch F:/claude/wallpaper-lab/output
  python bridge.py schedule --interval 60
  python bridge.py list
        """
    )
    sub = parser.add_subparsers(dest="command", help="子命令")

    # watch
    p_watch = sub.add_parser("watch", help="监控文件夹，自动更新 Lively 壁纸")
    p_watch.add_argument("folder", nargs="?", default="F:/claude/wallpaper-lab/output",
                         help="监控的文件夹路径")
    p_watch.add_argument("--interval", "-i", type=int, default=10,
                         help="扫描间隔（秒，默认10）")
    p_watch.add_argument("--template", "-t", default="ai-slideshow",
                         help="动态模板名 (默认: ai-slideshow)")

    # import
    p_import = sub.add_parser("import", help="手动导入文件到 Lively")
    p_import.add_argument("file", help="图片/视频/GIF 文件路径")

    # slideshow
    p_ss = sub.add_parser("slideshow", help="从文件夹生成 HTML 轮播壁纸")
    p_ss.add_argument("folder", help="图片文件夹路径")
    p_ss.add_argument("--name", "-n", default=None, help="壁纸名称")
    p_ss.add_argument("--interval", "-i", type=int, default=30,
                      help="切换间隔（秒，默认30）")
    p_ss.add_argument("--effect", "-e", choices=["fade", "cut"], default="fade",
                      help="切换效果（默认: fade）")

    # schedule
    p_sch = sub.add_parser("schedule", help="定时触发 wallpaper-lab 生成")
    p_sch.add_argument("--interval", "-i", type=int, default=30,
                       help="生成间隔（分钟，默认30）")
    p_sch.add_argument("--preset", "-p", choices=["sd", "abstract", "characters", "all"],
                       default="abstract")
    p_sch.add_argument("--orientation", "-o", choices=["landscape", "portrait"],
                       default="landscape")

    # list
    sub.add_parser("list", help="列出可用动态壁纸模板")

    args = parser.parse_args()

    if args.command == "watch":
        cmd_watch(args)
    elif args.command == "import":
        cmd_import(args)
    elif args.command == "slideshow":
        cmd_slideshow(args)
    elif args.command == "schedule":
        cmd_schedule(args)
    elif args.command == "list":
        cmd_list(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
