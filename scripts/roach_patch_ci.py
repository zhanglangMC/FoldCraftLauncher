#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PCL 蟑螂之家（手机版）构建期改造脚本。

在 FCL 上游源码检出后执行：改应用名/包名/版本、清掉残留品牌字样、换深色配色、
把卡片背景与启动图转深、默认夜间模式、替换图标。
幂等：重复执行结果一致。
"""
import io
import pathlib
import re
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAIN = ROOT / "FCL/src/main"
ICON_URL = "https://aka.doubaocdn.com/s/RgyiMvh0BS"

APP_NAME = "PCL 蟑螂之家"
BRAND = "蟑螂之家"
APP_ID = "com.roach.pclmobile"
VERSION_CODE = 100
VERSION_NAME = "0.1.0"
CREDIT = (
    "\\n\\nPCL 蟑螂之家 手机版由 蟑螂（zhanglangMC）基于 Fold Craft Launcher "
    "二次开发，遵循 GPL-v3 协议，源码公开。"
)


def edit(path: pathlib.Path, pairs, tag=""):
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    new = text
    for a, b in pairs:
        new = new.replace(a, b)
    if new != text:
        path.write_text(new, encoding="utf-8")
        print(f"[ok] {path.relative_to(ROOT)} {tag}")


def main():
    # 1) 包名与版本
    g = ROOT / "FCL/build.gradle.kts"
    t = g.read_text(encoding="utf-8")
    t = re.sub(r'applicationId\s*=\s*"[^"]+"', f'applicationId = "{APP_ID}"', t, count=1)
    t = re.sub(r"versionCode\s*=\s*\d+", f"versionCode = {VERSION_CODE}", t, count=1)
    t = re.sub(r'versionName\s*=\s*"[^"]+"', f'versionName = "{VERSION_NAME}"', t, count=1)
    g.write_text(t, encoding="utf-8")
    print("[ok] build.gradle.kts 包名/版本")

    # 2) 应用名（容忍 translatable 属性写法差异）+ 清除残留品牌字样
    for xml in (MAIN / "res").glob("values*/strings.xml"):
        s = xml.read_text(encoding="utf-8")
        s2 = re.sub(
            r'(<string name="app_name"[^>]*>)[^<]*(</string>)',
            lambda m: m.group(1) + APP_NAME + m.group(2),
            s,
        )
        # 界面里剩下的 Fold Craft Launcher / FCL 品牌字样统一换成蟑螂之家
        s2 = s2.replace("Fold Craft Launcher", BRAND)
        s2 = s2.replace("FoldCraftLauncher", BRAND)
        if s2 != s:
            xml.write_text(s2, encoding="utf-8")
            print(f"[ok] {xml.relative_to(ROOT)} 应用名/品牌字样")

    # 3) 关于页署名
    for name in ("values/strings.xml", "values-zh/strings.xml"):
        p = MAIN / "res" / name
        if not p.exists():
            continue
        s = p.read_text(encoding="utf-8")
        m = re.search(r'(<string name="about_desc">)(.*?)(</string>)', s, re.S)
        if m and "蟑螂" not in m.group(2):
            s = s[: m.end(2)] + CREDIT + s[m.end(2):]
            p.write_text(s, encoding="utf-8")
            print(f"[ok] {name} 署名")
    edit(MAIN / "res/values/strings.xml", [
        ('<string name="about_developer" translatable="false">FCL-Team</string>',
         '<string name="about_developer" translatable="false">蟑螂 / FCL-Team</string>'),
    ], "开发者名")

    # 4) 配色
    edit(MAIN / "res/values/colors.xml", [
        ('default_theme_color">#7797CF', 'default_theme_color">#4981E8'),
        ('default_theme_color_dark">#4E77C1', 'default_theme_color_dark">#3A6BC4'),
        ('ui_bg_color">#40F4F4F4', 'ui_bg_color">#F20B0F17'),
        ('right_menu_color">#80F4F4F4', 'right_menu_color">#F2151B26'),
        ('icon_background_color">#FFFFFF', 'icon_background_color">#0B0F17'),
        ('primary_text">#0E0E0E', 'primary_text">#E5E9F0'),
        ('dialog_background">#F4F4F4', 'dialog_background">#151B26'),
    ], "深色配色")
    c = (MAIN / "res/values/colors.xml").read_text(encoding="utf-8")
    if "roach_surface" not in c:
        c = c.replace(
            "</resources>",
            "    <!-- PCL 蟑螂之家：深色皮肤 -->\n"
            '    <color name="roach_surface">#151B26</color>\n'
            '    <color name="roach_surface_alt">#1B2330</color>\n'
            '    <color name="roach_ripple">#3A4981E8</color>\n'
            '    <color name="roach_bg">#0B0F17</color>\n'
            "</resources>",
        )
        (MAIN / "res/values/colors.xml").write_text(c, encoding="utf-8")
        print("[ok] colors.xml 新增色值")

    # 5) 背景 drawable：白 -> 深
    n = 0
    for p in (MAIN / "res/drawable").glob("*.xml"):
        if p.name.startswith("ic_"):
            continue
        s = p.read_text(encoding="utf-8")
        if "@android:color/white" not in s:
            continue
        p.write_text(s.replace('android:color="@android:color/white"',
                               'android:color="@color/roach_surface"'), encoding="utf-8")
        n += 1
    print(f"[ok] drawable 背景转深 {n} 个")

    # 6) 布局白底
    n = 0
    for p in (MAIN / "res/layout").glob("*.xml"):
        s = p.read_text(encoding="utf-8")
        if 'background="@color/white"' in s:
            p.write_text(s.replace('background="@color/white"',
                                   'background="@color/roach_surface"'), encoding="utf-8")
            n += 1
    print(f"[ok] layout 白底 {n} 个")

    # 7) 夜间色 / 主题
    edit(MAIN / "res/values-night/colors.xml", [
        ('<color name="dialog_background">#232323</color>',
         '<color name="dialog_background">#151B26</color>'),
    ], "夜间对话框")
    edit(MAIN / "res/values/themes.xml", [
        ('<item name="windowSplashScreenBackground">@color/white</item>',
         '<item name="windowSplashScreenBackground">@color/roach_bg</item>'),
        ('<item name="android:background">@android:color/white</item>',
         '<item name="android:background">@color/roach_surface</item>'),
    ], "启动图/崩溃页")

    # 8) 默认夜间模式
    for f in (ROOT / "FCL/src/main/java").rglob("FCLActivity.java"):
        s = f.read_text(encoding="utf-8")
        if 'getInt("themeMode", 0)' in s:
            f.write_text(s.replace('getInt("themeMode", 0)', 'getInt("themeMode", 2)'),
                         encoding="utf-8")
            print("[ok] FCLActivity 默认夜间模式")

    # 9) 图标
    try:
        from PIL import Image, ImageDraw

        raw = urllib.request.urlopen(ICON_URL, timeout=60).read()
        src = Image.open(io.BytesIO(raw)).convert("RGB")
        res = MAIN / "res"
        for d, s in {"mdpi": 108, "hdpi": 162, "xhdpi": 216,
                     "xxhdpi": 324, "xxxhdpi": 432}.items():
            src.resize((s, s), Image.LANCZOS).save(
                res / f"mipmap-{d}/ic_launcher_foreground.webp",
                "WEBP", quality=95, method=6)
        for d, s in {"mdpi": 48, "hdpi": 72, "xhdpi": 96,
                     "xxhdpi": 144, "xxxhdpi": 192}.items():
            im = src.resize((s, s), Image.LANCZOS).convert("RGBA")
            mask = Image.new("L", (s * 4, s * 4), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, s * 4 - 1, s * 4 - 1), fill=255)
            im.putalpha(mask.resize((s, s), Image.LANCZOS))
            im.save(res / f"mipmap-{d}/ic_launcher_round.png")
        im = src.resize((192, 192), Image.LANCZOS).convert("RGBA")
        mask = Image.new("L", (192 * 4, 192 * 4), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, 192 * 4 - 1, 192 * 4 - 1), radius=169, fill=255)
        im.putalpha(mask.resize((192, 192), Image.LANCZOS))
        im.save(res / "mipmap/ic_launcher.webp", "WEBP", quality=95, method=6)
        print("[ok] 图标 11 个")
    except Exception as e:  # 图标失败不阻断编译
        print(f"[warn] 图标跳过: {e}")


if __name__ == "__main__":
    main()
