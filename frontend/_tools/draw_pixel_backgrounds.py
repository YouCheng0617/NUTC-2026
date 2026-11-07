# 像素風格的背景圖：用程式一格一格「畫」出來（不是把照片打馬賽克），放大時每格都是清楚的方塊
#   images/pixel/background.webp       海底：由淺到深的海水、斜斜的光束、泡泡、沙地、海草
#   images/pixel/watermarked_img_….webp 首頁左下的圓形魚缸
#   Tarot_Bottle_Project/images/pixel/001.webp 塔羅頁：星空、月亮、星座線
# 用法：在 frontend/ 執行 python _tools/draw_pixel_backgrounds.py（需要 pillow）
import os, math, random
from PIL import Image, ImageDraw

FE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rnd = random.Random(20261108)


def hexc(h, a=255):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def bands(img, colors, y0, y1):
    """由上到下分段的顏色，交界處用棋盤格混色（像素畫常見的 dithering）"""
    px = img.load()
    W = img.width
    n = len(colors)
    for y in range(y0, y1):
        t = (y - y0) / max(1, (y1 - y0)) * (n - 1)
        i = min(n - 2, int(t))
        f = t - i
        for x in range(W):
            # 4x4 Bayer 矩陣決定這格用上面還是下面的顏色
            bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]][y % 4][x % 4] / 16
            px[x, y] = colors[i + 1] if f > bayer + 0.03 else colors[i]


def save(img, path, scale, size=None):
    big = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    if size:
        big = big.crop((0, 0, size[0], size[1])) if big.width >= size[0] and big.height >= size[1] else big
    os.makedirs(os.path.dirname(path), exist_ok=True)
    big.save(path, lossless=True, quality=100, method=4)
    print('wrote', path, big.size, os.path.getsize(path) // 1024, 'KB')


def pixel_circle(d, cx, cy, r, outline, fill=None, hi=None):
    for y in range(-r, r + 1):
        for x in range(-r, r + 1):
            dd = x * x + y * y
            if dd <= r * r + r:
                edge = dd > (r - 1) * (r - 1) + (r - 1)
                c = outline if edge else fill
                if c:
                    d.point((cx + x, cy + y), fill=c)
    if hi and r >= 2:
        d.point((cx - r // 2, cy - r // 2), fill=hi)


# ---------- 海底背景 ----------
def ocean():
    W, H = 384, 202
    img = Image.new('RGBA', (W, H))
    water = [hexc(c) for c in ('#3fa7d6', '#2e8fc4', '#2378ad', '#1b6396', '#154f7d', '#103f66', '#0c3254')]
    bands(img, water, 0, H)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # 光束：從上面斜斜照下來，越下面越淡
    for x0, w in [(40, 26), (120, 16), (200, 30), (300, 20), (350, 12)]:
        for y in range(0, int(H * 0.75)):
            a = int(34 * (1 - y / (H * 0.75)))
            if a <= 6:
                continue
            xs = x0 + y * 0.35
            if (y // 2) % 2 == 0 or a > 16:
                d.line([(int(xs), y), (int(xs + w + y * 0.12), y)], fill=(200, 240, 255, a))
    img = Image.alpha_composite(img, ov)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # 沙地
    sand_top = int(H * 0.82)
    for x in range(W):
        top = sand_top + int(2 * math.sin(x / 13) + 1.5 * math.sin(x / 5.3))
        for y in range(top, H):
            k = (y - top) / max(1, H - top)
            c = hexc('#2f6f8f') if k < 0.25 else (hexc('#245c7a') if k < 0.6 else hexc('#1b4a65'))
            if (x * 7 + y * 3) % 11 == 0:
                c = hexc('#3d84a6')
            img.putpixel((x, y), c)
    # 海草
    for sx in [18, 26, 92, 240, 250, 330, 342, 370]:
        h = rnd.randint(18, 38)
        base = sand_top + 2
        for i in range(h):
            x = sx + int(2 * math.sin(i / 3.5 + sx))
            c = hexc('#2f9e7a') if i % 6 < 4 else hexc('#227a5f')
            d.point((x, base - i), fill=c)
            d.point((x + 1, base - i), fill=hexc('#227a5f'))
    # 石頭
    for sx, r in [(60, 5), (180, 4), (290, 6), (300, 3)]:
        pixel_circle(d, sx, sand_top + 4, r, hexc('#16405a'), hexc('#1f5573'), hexc('#3b7da0'))
    # 泡泡：一串一串往上
    d = ImageDraw.Draw(ov)
    for bx in [30, 70, 150, 222, 268, 318]:
        y = rnd.randint(20, 120)
        for k in range(rnd.randint(3, 6)):
            r = rnd.choice([1, 2, 2, 3])
            pixel_circle(d, bx + rnd.randint(-3, 3), y - k * 9, r, (210, 245, 255, 200), (120, 200, 235, 70), (255, 255, 255, 255))
    # 水裡的小光點
    for _ in range(90):
        x, y = rnd.randrange(W), rnd.randrange(int(H * 0.8))
        d.point((x, y), fill=(190, 235, 255, rnd.choice([60, 90, 120])))
    img = Image.alpha_composite(img, ov)
    save(img, os.path.join(FE, 'images', 'pixel', 'background.webp'), 7, (2621, 1376))


# ---------- 圓形魚缸 ----------
def fishbowl():
    S = 72
    img = Image.new('RGBA', (S, int(S * 822 / 873) + 1), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, 'RGBA')
    cx, cy, r = S // 2, img.height // 2, S // 2 - 2
    water = Image.new('RGBA', img.size)
    bands(water, [hexc(c) for c in ('#2d6fa6', '#1f5a8c', '#174a75', '#103a5e')], 0, img.height)
    mask = Image.new('L', img.size, 0)
    md = ImageDraw.Draw(mask)
    for y in range(img.height):
        for x in range(S):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                md.point((x, y), 255)
    img.paste(water, (0, 0), mask)
    # 珊瑚：白色的枝狀
    for bx, h in [(18, 30), (52, 26)]:
        for i in range(h):
            y = cy + r - 6 - i
            w = 3 if i < h * 0.6 else 2
            for k in range(w):
                d.point((bx + k + (1 if i % 7 > 3 else 0), y), fill=hexc('#cfe3f2'))
            if i % 8 == 4:
                for k in range(1, 5):
                    d.point((bx - k, y - k // 2), fill=hexc('#b9d3e8'))
                    d.point((bx + w + k, y - k // 2), fill=hexc('#b9d3e8'))
    # 底部的石頭和花
    for i in range(14):
        pixel_circle(d, rnd.randint(cx - r // 2, cx + r // 2), cy + r - rnd.randint(5, 8), rnd.choice([2, 3]), hexc('#24476b'), hexc('#5a6fa8'), hexc('#c7b8f0'))
    # 一隻小魚（黃黑條紋）
    fx, fy = cx + 4, cy + 4
    for x, y, c in [(0, 0, '#f5d142'), (1, 0, '#1b1b1b'), (2, 0, '#f5d142'), (3, 0, '#ffffff'), (0, 1, '#f5d142'), (1, 1, '#1b1b1b'), (2, 1, '#f5d142'), (3, 1, '#f5d142'),
                    (-1, 0, '#f5d142'), (-2, -1, '#f5d142'), (-2, 2, '#f5d142'), (4, 0, '#1b1b1b')]:
        d.point((fx + x, fy + y), fill=hexc(c))
    # 泡泡和玻璃反光
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(5):
        pixel_circle(d, cx - 6 + i * 3, cy - 8 - i * 6, 1, (220, 245, 255, 220))
    # 玻璃反光：左上角一小段弧形亮點（不要畫成長直線，看起來會像切線）
    for k in range(6):
        a = math.radians(205 + k * 6)
        d.point((cx + round((r - 5) * math.cos(a)), cy + round((r - 5) * math.sin(a))), fill=(255, 255, 255, 200))
    img = Image.alpha_composite(img, ov)
    # 玻璃邊框：兩圈像素圓
    for y in range(img.height):
        for x in range(S):
            dd = (x - cx) ** 2 + (y - cy) ** 2
            if r * r - 2 * r < dd <= r * r + r:
                img.putpixel((x, y), hexc('#9fd3f2'))
            elif (r - 2) ** 2 - 2 * r < dd <= r * r - 2 * r:
                img.putpixel((x, y), hexc('#5ba3d0'))
    save(img, os.path.join(FE, 'images', 'pixel', 'watermarked_img_11133072913409157599.webp'), 12, (873, 822))


# ---------- 塔羅星空 ----------
def tarot():
    W, H = 344, 192
    img = Image.new('RGBA', (W, H))
    bands(img, [hexc(c) for c in ('#1d1640', '#241a52', '#1c1f5c', '#151a46', '#0e1233')], 0, H)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # 星雲：幾團紫色、藍色的方塊雲
    for cx, cy, rr, col in [(90, 60, 30, (120, 70, 170, 70)), (250, 130, 36, (70, 90, 190, 70)), (180, 80, 26, (150, 80, 160, 60))]:
        for y in range(-rr, rr):
            for x in range(-rr * 2, rr * 2):
                v = (x / 2) ** 2 + y * y
                if v < rr * rr and (x + y + rnd.randint(0, 3)) % 3:
                    if v < rr * rr * 0.45 or (x + y) % 2 == 0:
                        d.point((cx + x, cy + y), fill=col)
    # 星星
    for _ in range(140):
        x, y = rnd.randrange(W), rnd.randrange(H)
        d.point((x, y), fill=rnd.choice([(255, 244, 200, 255), (200, 210, 255, 200), (255, 255, 255, 160)]))
    for _ in range(14):
        x, y = rnd.randrange(8, W - 8), rnd.randrange(8, H - 8)
        c = hexc('#f6d27a')
        for k in range(-2, 3):
            d.point((x + k, y), fill=c)
            d.point((x, y + k), fill=c)
    # 中間的月亮與兩圈星座環
    cx, cy = W // 2, H // 2
    for rr, c in [(58, hexc('#c9a24f', 160)), (44, hexc('#c9a24f', 120))]:
        for a in range(0, 360, 2):
            x = cx + round(rr * math.cos(math.radians(a)))
            y = cy + round(rr * math.sin(math.radians(a)) * 0.95)
            d.point((x, y), fill=c)
    for y in range(-20, 21):
        for x in range(-20, 21):
            if x * x + y * y <= 400 and (x - 8) ** 2 + (y - 4) ** 2 > 260:
                edge = x * x + y * y > 340
                d.point((cx + x, cy + y), fill=hexc('#f3d68a') if not edge else hexc('#c99a3e'))
    img = Image.alpha_composite(img, ov)
    d = ImageDraw.Draw(img)
    # 金色外框
    for i in (3, 5):
        d.rectangle([i, i, W - 1 - i, H - 1 - i], outline=hexc('#c9a24f') if i == 3 else hexc('#7d6635'))
    save(img, os.path.join(FE, 'Tarot_Bottle_Project', 'images', 'pixel', '001.webp'), 8, (2752, 1536))


ocean()
fishbowl()
tarot()
