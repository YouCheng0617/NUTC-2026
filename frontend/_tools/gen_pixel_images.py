# 產生像素風格版本的圖片：縮小取平均色 → 減少顏色 → 透明度只留全透明／不透明 → 用最近鄰放大回原尺寸
# 用法：pip install pillow playwright 後在 frontend/ 執行 python _tools/gen_pixel_images.py
# 跑完把 _tools/_pixel_tmp/manifest.json 的內容貼到 pixel.js 的 PIXEL_IMAGES（_pixel_tmp 不用 commit）
# 背景（海底、魚缸、塔羅星空）不在這裡，那些是 draw_pixel_backgrounds.py 一格一格畫的
# 輸出跟原圖同尺寸，版面不會變；檔名一律 .webp，放在各自 images/pixel/ 底下
import os, sys, glob, json, asyncio
from PIL import Image

FE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # frontend/
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_pixel_tmp')
SVG_PNG = os.path.join(HERE, 'svg_png'); os.makedirs(SVG_PNG, exist_ok=True)

# (來源, 輸出資料夾, 長邊要幾格, 顏色數)
JOBS = []
MAIN = os.path.join(FE, 'images')
for name, grid, colors in [
    ('bottle.webp', 44, 24), ('bottle2.webp', 64, 32),
    ('fish.webp', 150, 24), ('fish_logo.webp', 40, 16), ('bubble.webp', 120, 16),
]:
    JOBS.append((os.path.join(MAIN, name), os.path.join(MAIN, 'pixel'), grid, colors))
# 貼圖不轉：原本的貼圖維持原樣，像素海兔另外用 draw_pixel_stickers.py 畫
TAROT = os.path.join(FE, 'Tarot_Bottle_Project', 'images')
for f in glob.glob(os.path.join(TAROT, '*.webp')):
    if os.path.basename(f).startswith('001'):
        continue  # 背景圖改用 draw_pixel_backgrounds.py 畫
    grid = 90 if 'card-back' in f else 72
    JOBS.append((f, os.path.join(TAROT, 'pixel'), grid, 40))


def pixelate(im, grid, colors):
    im = im.convert('RGBA')
    W, H = im.size
    block = max(1, round(max(W, H) / grid))
    sw, sh = -(-W // block), -(-H // block)
    small = im.resize((sw, sh), Image.BOX)
    a = small.getchannel('A').point(lambda v: 255 if v >= 110 else 0)
    rgb = small.convert('RGB').quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB')
    small = rgb.convert('RGBA'); small.putalpha(a)
    big = small.resize((sw * block, sh * block), Image.NEAREST).crop((0, 0, W, H))
    return big, block


async def render_svgs():
    from playwright.async_api import async_playwright
    svgs = sorted(glob.glob(os.path.join(MAIN, 'stickers', '*.svg')))
    async with async_playwright() as p:
        b = await p.chromium.launch(channel='chrome')
        pg = await b.new_page(device_scale_factor=1)
        for f in svgs:
            await pg.goto('file:///' + f.replace('\\', '/'))
            el = await pg.query_selector('svg')
            box = await el.bounding_box()
            await pg.set_viewport_size({'width': int(box['width']) + 1, 'height': int(box['height']) + 1})
            out = os.path.join(SVG_PNG, os.path.basename(f)[:-4] + '.png')
            await el.screenshot(path=out, omit_background=True)
        await b.close()
    return svgs



done = {'main': [], 'stickers': [], 'tarot': []}
for src, outdir, grid, colors in JOBS:
    os.makedirs(outdir, exist_ok=True)
    big, block = pixelate(Image.open(src), grid, colors)
    base = os.path.splitext(os.path.basename(src))[0]
    big.save(os.path.join(outdir, base + '.webp'), lossless=True, quality=100, method=6)
    key = 'stickers' if outdir.endswith('stickers') else ('tarot' if 'Tarot' in outdir else 'main')
    done[key].append(base)
for k in done: done[k] = sorted(set(done[k]))
json.dump(done, open(os.path.join(HERE, 'manifest.json'), 'w'), ensure_ascii=False)
print({k: len(v) for k, v in done.items()})
