# 🎨 海兔遊戲的 Q 版像素背景（像素風格專用）
#   不是把原本的插畫縮小，而是一格一格重新畫：平塗色塊＋亮面／暗面、深色外框、圓滾滾的 Q 版造型，
#   每個場景都有自己的小動物和小細節
#   兩種版面：portrait（手機直式 144×308）、wide（電腦寬版 360×156，跟原本插畫一樣約 2.3:1），中間留給海兔
#   輸出：images/pixel/bg/<場景>_portrait.png、<場景>_wide.png（slug_game.js 的 PIXEL_BGS 在像素風格時換用）
#   用法：在 frontend/ 執行 python _tools/draw_pixel_scenes.py [場景名稱…]
import os, sys, math, random
from PIL import Image, ImageDraw, ImageChops

FE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(FE, 'images', 'pixel', 'bg')
SIZES = {'portrait': (144, 308), 'wide': (360, 156)}
INK = '#4a3640'   # Q 版外框色（深咖啡紫，比純黑柔和）
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def hexc(h, a=255):
    if isinstance(h, tuple):
        return h if len(h) == 4 else h + (a,)
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


class Scene:
    def __init__(self, W, H, mode, seed=1):
        self.W, self.H, self.mode = W, H, mode
        self.port = mode == 'portrait'
        self.u = H / (240 if self.port else 120)      # 大小比例：讓兩種版面的東西差不多大
        self.img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        self.rnd = random.Random(seed)

    def P(self, port, wide):
        fx, fy = port if self.port else wide
        return int(self.W * fx), int(self.H * fy)

    def n(self, v):
        return max(1, int(round(v * self.u)))

    def sky(self, colors, y0=0, y1=None):
        y1 = self.H if y1 is None else y1
        px = self.img.load()
        k = len(colors) - 1
        for y in range(max(0, y0), min(self.H, y1)):
            t = (y - y0) / max(1, y1 - y0 - 1) * k
            i = min(k - 1, int(t)); f = t - i
            for x in range(self.W):
                px[x, y] = hexc(colors[i + 1] if f > BAYER[y % 4][x % 4] / 16 + 0.03 else colors[i])

    def fill(self, box, color):
        ImageDraw.Draw(self.img).rectangle(box, fill=hexc(color))

    def obj(self, fn, ink=INK):
        """畫一個物件：先畫在自己的圖層，外面描一圈（十字形）外框，再疊到畫面上"""
        layer = Image.new('RGBA', (self.W, self.H), (0, 0, 0, 0))
        fn(ImageDraw.Draw(layer), layer)
        if ink:
            a = layer.getchannel('A').point(lambda v: 255 if v > 0 else 0)
            cross = ImageChops.lighter(
                ImageChops.lighter(ImageChops.offset(a, 1, 0), ImageChops.offset(a, -1, 0)),
                ImageChops.lighter(ImageChops.offset(a, 0, 1), ImageChops.offset(a, 0, -1)))
            ring = ImageChops.subtract(cross, a)
            ol = Image.new('RGBA', (self.W, self.H), hexc(ink)); ol.putalpha(ring)
            self.img.alpha_composite(ol)
        self.img.alpha_composite(layer)

    def glow(self, fn, color, alpha):
        """半透明的光（窗光、燈光、霧），一樣是硬邊"""
        layer = Image.new('L', (self.W, self.H), 0)
        fn(ImageDraw.Draw(layer))
        a = layer.point(lambda v: alpha if v else 0)
        g = Image.new('RGBA', (self.W, self.H), hexc(color)); g.putalpha(a)
        self.img.alpha_composite(g)

    def save(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.img.convert('RGB').save(path, optimize=True)


def ell(d, cx, cy, rx, ry, color):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=hexc(color))


def rect(d, x0, y0, x1, y1, color):
    d.rectangle([x0, y0, x1, y1], fill=hexc(color))


# ======================== 共用的小東西 ========================
def cloud(s, cx, cy, k=1.0, c='#ffffff', shade='#d8ecff'):
    r = s.n(5 * k)
    def f(d, _):
        for dx, dy, rr in [(-1.6, 0.6, 0.9), (-0.6, -0.4, 1.2), (0.7, -0.1, 1.0), (1.6, 0.6, 0.8)]:
            ell(d, cx + dx * r, cy + dy * r, rr * r, rr * r * 0.85, c)
        rect(d, cx - 2.2 * r, cy + 0.3 * r, cx + 2.2 * r, cy + 1.2 * r, c)
        rect(d, cx - 2.0 * r, cy + 0.85 * r, cx + 2.0 * r, cy + 1.2 * r, shade)
    s.obj(f)


def face(d, cx, cy, k=1, ink=INK, blush='#ff9fb0'):
    rect(d, cx - 3 * k, cy - k, cx - 2 * k, cy, ink); rect(d, cx + 2 * k, cy - k, cx + 3 * k, cy, ink)
    d.point([(cx - 1, cy + 1 + k), (cx, cy + 2 + k), (cx + 1, cy + 1 + k)], fill=hexc(ink))
    rect(d, cx - 5 * k, cy + 1, cx - 4 * k, cy + 1 + k // 2, blush); rect(d, cx + 4 * k, cy + 1, cx + 5 * k, cy + 1 + k // 2, blush)


def sun(s, cx, cy, r=None):
    r = r or s.n(9)
    def rays(d, _):
        for i, a in enumerate(range(0, 360, 30)):
            L = r + (5 if i % 2 == 0 else 3)
            x = cx + math.cos(math.radians(a)) * L; y = cy + math.sin(math.radians(a)) * L
            rect(d, x - 1, y - 1, x + 1, y + 1, '#ffb347' if i % 2 == 0 else '#ffd27a')
    s.obj(rays)
    def body(d, _):
        ell(d, cx, cy, r, r, '#ffd93b')
        ell(d, cx + r * 0.25, cy + r * 0.3, r * 0.7, r * 0.6, '#ffc93b')
        ell(d, cx - r * 0.35, cy - r * 0.4, r * 0.28, r * 0.2, '#fff3a6')
        face(d, cx, cy + 1, 1)
    s.obj(body)


def moon(s, cx, cy, r=None):
    r = r or s.n(11)
    def body(d, layer):
        ell(d, cx, cy, r, r, '#ffe58a')
        ell(d, cx - r * 0.2, cy + r * 0.3, r * 0.2, r * 0.15, '#f5d36a')
        ell(d, cx - r * 0.5, cy - r * 0.2, r * 0.12, r * 0.1, '#f5d36a')
        cut = Image.new('L', layer.size, 0)
        ImageDraw.Draw(cut).ellipse([cx + r * 0.15, cy - r * 1.15, cx + r * 1.75, cy + r * 0.45], fill=255)
        layer.putalpha(ImageChops.subtract(layer.getchannel('A'), cut))
        dd = ImageDraw.Draw(layer)
        dd.line([(cx - r * 0.65, cy - 1), (cx - r * 0.45, cy - 1)], fill=hexc(INK))
        dd.point([(cx - r * 0.45, cy + 3), (cx - r * 0.35, cy + 4), (cx - r * 0.2, cy + 3)], fill=hexc(INK))
        rect(dd, cx - r * 0.75, cy + 1, cx - r * 0.65, cy + 2, '#ffb0a8')
    s.obj(body)


def star(s, x, y, big=False, c='#fff4a3'):
    def f(d, _):
        if big:
            rect(d, x - 1, y - 3, x + 1, y + 3, c); rect(d, x - 3, y - 1, x + 3, y + 1, c)
            d.point([(x, y)], fill=hexc('#ffffff'))
        else:
            d.point([(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], fill=hexc(c))
    s.obj(f, ink=None)


def sparkles(s, n, y0, y1, colors=('#ffffff',)):
    def f(d, _):
        for _ in range(n):
            x = s.rnd.randrange(s.W); y = s.rnd.randrange(y0, y1)
            d.point([(x, y)], fill=hexc(s.rnd.choice(colors)))
    s.obj(f, ink=None)


def bird(s, x, y, c=INK):
    def f(d, _):
        d.point([(x - 2, y - 1), (x - 1, y), (x, y + 1), (x + 1, y), (x + 2, y - 1)], fill=hexc(c))
    s.obj(f, ink=None)


def butterfly(s, x, y, c='#ff9fd0', c2='#ffd1ea'):
    def f(d, _):
        rect(d, x - 3, y - 2, x - 1, y, c); rect(d, x + 1, y - 2, x + 3, y, c)
        rect(d, x - 2, y + 1, x - 1, y + 2, c2); rect(d, x + 1, y + 1, x + 2, y + 2, c2)
        d.line([(x, y - 2), (x, y + 2)], fill=hexc(INK))
    s.obj(f)


def round_tree(s, x, base, k=1.0, leaf='#6cc46a', dark='#4fa14f', light='#a6e3a1', trunk='#a8744a', fruit=None, blossom=None):
    k = k * s.u
    def f(d, _):
        w = max(2, int(3 * k))
        rect(d, x - w, base - int(14 * k), x + w, base, trunk)
        rect(d, x + w - 1, base - int(14 * k), x + w, base, '#7a5234')
        rect(d, x - w - 2, base - 1, x + w + 2, base, trunk)
        r = int(11 * k); cy = base - int(18 * k)
        for dx, dy, rr in [(-0.85, 0.3, 0.72), (0.85, 0.3, 0.72), (0, -0.4, 0.92), (-0.3, 0.55, 0.6), (0.4, 0.55, 0.6)]:
            ell(d, x + dx * r, cy + dy * r, rr * r, rr * r, leaf)
        ell(d, x + 0.45 * r, cy + 0.55 * r, 0.6 * r, 0.32 * r, dark)
        ell(d, x - 0.75 * r, cy + 0.6 * r, 0.4 * r, 0.2 * r, dark)
        ell(d, x - 0.3 * r, cy - 0.65 * r, 0.32 * r, 0.22 * r, light)
        ell(d, x - 0.85 * r, cy + 0.05 * r, 0.18 * r, 0.14 * r, light)
        for dot, pts in [(fruit, [(-0.5, 0.1), (0.4, -0.3), (0.2, 0.5), (-0.1, -0.1), (0.75, 0.2)]),
                         (blossom, [(-0.6, -0.2), (0.3, -0.5), (0.6, 0.3), (-0.2, 0.4), (0, 0)])]:
            if dot:
                for fx, fy in pts:
                    rect(d, x + fx * r, cy + fy * r, x + fx * r + 1, cy + fy * r + 1, dot)
    s.obj(f)


def pine(s, x, base, h, c='#3f8f5a', dark='#2f6f46', light='#5fae74', trunk='#8a5a3a'):
    def f(d, _):
        rect(d, x - 1, base - s.n(4), x + 1, base, trunk)
        for i in range(3):
            top = base - s.n(4) - h + i * h // 3
            bot = base - s.n(4) - (2 - i) * h // 6 + i * 2
            wid = h // 4 + i * h // 7
            d.polygon([(x, top), (x - wid, bot), (x + wid, bot)], fill=hexc(c))
            d.polygon([(x, top + 2), (x + wid, bot), (x + 1, bot)], fill=hexc(dark))
            d.line([(x - 1, top + 3), (x - wid // 2, bot - 2)], fill=hexc(light))
    s.obj(f)


def flower(s, x, y, petal='#ff8fb1', center='#ffd93b'):
    def f(d, _):
        d.line([(x, y + 1), (x, y + 4)], fill=hexc('#4fa14f')); d.point([(x + 1, y + 3)], fill=hexc('#6cc46a'))
        d.point([(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], fill=hexc(petal))
        d.point([(x, y)], fill=hexc(center))
    s.obj(f, ink=None)


def flowers(s, n, y0, y1, colors=('#ff8fb1', '#ffffff', '#ffd93b', '#b69cff')):
    for _ in range(n):
        flower(s, s.rnd.randrange(3, s.W - 3), s.rnd.randrange(y0, y1), petal=s.rnd.choice(colors))


def grass(s, n, y0, y1, c='#4fa14f'):
    def f(d, _):
        for _ in range(n):
            x = s.rnd.randrange(s.W); y = s.rnd.randrange(y0, y1)
            d.point([(x, y), (x - 1, y - 1), (x + 1, y - 1)], fill=hexc(c))
    s.obj(f, ink=None)


def hills(s, top, colors, bumps=3, shift=0, light=None):
    W, H = s.W, s.H
    for i, c in enumerate(colors):
        def f(d, _, i=i, c=c):
            y = top + i * (H - top) // (len(colors) + 1)
            nb = bumps + i
            for k in range(nb + 1):
                cx = (k + 0.5 * ((i + shift) % 2)) * W / nb
                ry = max(8, W / nb * 0.28)
                ell(d, cx, y + 6, W / nb * 0.7, ry, c)
                if light:
                    ell(d, cx - W / nb * 0.25, y + 6 - ry * 0.6, W / nb * 0.18, 2, light[i])
            rect(d, 0, y + 6, W, H, c)
        s.obj(f)


def mountains(s, base, peaks, c='#a9c6e8', dark='#8fb0d8', snow='#ffffff'):
    def f(d, _):
        for px, h, w in peaks:
            x = s.W * px
            d.polygon([(x, base - h), (x - w, base), (x + w, base)], fill=hexc(c))
            d.polygon([(x, base - h), (x + w, base), (x + 2, base)], fill=hexc(dark))
            d.polygon([(x, base - h), (x - w * 0.3, base - h * 0.7), (x - w * 0.1, base - h * 0.62), (x + w * 0.1, base - h * 0.72), (x + w * 0.3, base - h * 0.7)], fill=hexc(snow))
    s.obj(f)


def fence(s, y, x0=0, x1=None, c='#e8c79a', dark='#c49a68'):
    x1 = s.W if x1 is None else x1
    def f(d, _):
        rect(d, x0, y - s.n(5), x1, y - s.n(4), c); rect(d, x0, y - s.n(2), x1, y - s.n(1), c)
        for x in range(x0 + 2, x1, s.n(7)):
            rect(d, x, y - s.n(8), x + 2, y, c); d.point([(x + 2, y - s.n(8) + 1)], fill=hexc(dark))
    s.obj(f)


def bench(s, x, base, w=None, c='#c98a4a'):
    w = w or s.n(22)
    def f(d, _):
        rect(d, x, base - s.n(10), x + w, base - s.n(9), c); rect(d, x, base - s.n(7), x + w, base - s.n(6), c)
        rect(d, x, base - s.n(5), x + w, base - s.n(4), '#a8744a')
        rect(d, x + 2, base - s.n(4), x + 3, base, '#6b4a33'); rect(d, x + w - 3, base - s.n(4), x + w - 2, base, '#6b4a33')
    s.obj(f)


def lamp_post(s, x, base, h=None, glow=True):
    h = h or s.n(34)
    def f(d, _):
        rect(d, x - 1, base - h, x + 1, base, '#5b6475'); rect(d, x - 3, base - 2, x + 3, base, '#5b6475')
        rect(d, x - 3, base - h - 6, x + 3, base - h, '#fff1b8'); rect(d, x - 4, base - h - 7, x + 4, base - h - 6, '#5b6475')
    s.obj(f)
    if glow:
        s.glow(lambda d: d.polygon([(x - 4, base - h), (x + 4, base - h), (x + 12, base), (x - 12, base)], fill=255), '#fff1b8', 50)


def cat(s, x, base, c='#ffb468', stripe='#e8873a'):
    """一隻趴著睡覺的 Q 版貓"""
    def f(d, _):
        ell(d, x, base - 4, 9, 4, c)
        ell(d, x - 7, base - 7, 5, 4, c)
        d.polygon([(x - 11, base - 9), (x - 10, base - 13), (x - 8, base - 10)], fill=hexc(c))
        d.polygon([(x - 6, base - 10), (x - 4, base - 13), (x - 3, base - 9)], fill=hexc(c))
        for k in (-2, 1, 4):
            rect(d, x + k, base - 8, x + k, base - 5, stripe)
        d.arc([x + 5, base - 9, x + 13, base - 1], 270, 90, fill=hexc(c), width=2)
        d.line([(x - 10, base - 7), (x - 9, base - 7)], fill=hexc(INK)); d.line([(x - 6, base - 7), (x - 5, base - 7)], fill=hexc(INK))
        rect(d, x - 11, base - 5, x - 10, base - 5, '#ff9fb0')
    s.obj(f)


def zzz(s, x, y):
    def f(d, _):
        for i, (dx, dy) in enumerate([(0, 0), (4, -5)]):
            k = 2 - i
            d.line([(x + dx, y + dy), (x + dx + k + 1, y + dy)], fill=hexc('#7f8fb3'))
            d.line([(x + dx + k + 1, y + dy), (x + dx, y + dy + k + 1)], fill=hexc('#7f8fb3'))
            d.line([(x + dx, y + dy + k + 1), (x + dx + k + 1, y + dy + k + 1)], fill=hexc('#7f8fb3'))
    s.obj(f, ink=None)


def window(s, x0, y0, w, h, sky=('#8fd8ff', '#c8eeff'), frame='#a8744a', curtain=None):
    def f(d, _):
        rect(d, x0, y0, x0 + w, y0 + h, frame)
        rect(d, x0 + 2, y0 + 2, x0 + w - 2, y0 + h - 2, sky[0])
        rect(d, x0 + 2, y0 + h // 2, x0 + w - 2, y0 + h - 2, sky[1])
        ell(d, x0 + w * 0.32, y0 + h * 0.3, 4, 2, '#ffffff'); ell(d, x0 + w * 0.4, y0 + h * 0.26, 3, 2, '#ffffff')
        d.line([(x0 + w * 0.7, y0 + 4), (x0 + w * 0.6, y0 + h * 0.4)], fill=hexc('#ffffff'))
        rect(d, x0 + w // 2 - 1, y0, x0 + w // 2, y0 + h, frame); rect(d, x0, y0 + h // 2 - 1, x0 + w, y0 + h // 2, frame)
        rect(d, x0 - 2, y0 + h, x0 + w + 2, y0 + h + 2, '#c49660')
        if curtain:
            rect(d, x0 - 6, y0 - 5, x0 + w + 6, y0 - 3, '#a8744a')
            d.polygon([(x0 - 5, y0 - 3), (x0 + 5, y0 - 3), (x0 + 2, y0 + h + 4), (x0 - 5, y0 + h + 4)], fill=hexc(curtain))
            d.polygon([(x0 + w - 5, y0 - 3), (x0 + w + 5, y0 - 3), (x0 + w + 5, y0 + h + 4), (x0 + w - 2, y0 + h + 4)], fill=hexc(curtain))
            d.line([(x0 - 2, y0), (x0 - 2, y0 + h)], fill=hexc('#ffffff')); d.line([(x0 + w + 2, y0), (x0 + w + 2, y0 + h)], fill=hexc('#ffffff'))
    s.obj(f)


def floor_boards(s, y0, c='#d9b07a', line='#c49660', light='#e6c08c'):
    s.fill([0, y0, s.W, s.H], c)
    d = ImageDraw.Draw(s.img)
    h = s.n(6)
    for i, y in enumerate(range(y0 + h, s.H + h, h)):
        d.line([(0, y), (s.W, y)], fill=hexc(line))
        off = (i % 2) * s.n(14)
        for x in range(off, s.W, s.n(28)):
            d.line([(x, y - h + 1), (x, y - 1)], fill=hexc(line))
            d.line([(x + 2, y - h + 2), (x + s.n(8), y - h + 2)], fill=hexc(light))
    d.line([(0, y0), (s.W, y0)], fill=hexc(INK))


# ======================== 場景 ========================
def scene_cozy_room(s):
    W, H = s.W, s.H
    floor_y = int(H * (0.66 if s.port else 0.68))
    s.fill([0, 0, W, floor_y], '#fff6dc')
    d = ImageDraw.Draw(s.img)
    for x in range(0, W, s.n(12)):    # 壁紙直條紋＋小愛心
        rect(d, x, 0, x + s.n(5), floor_y, '#fdeec8')
        for y in range(s.n(8), floor_y - 8, s.n(16)):
            d.point([(x + s.n(9), y), (x + s.n(9) + 2, y), (x + s.n(9) + 1, y + 1)], fill=hexc('#f6c9c4'))
    rect(d, 0, floor_y - s.n(6), W, floor_y, '#e8cfa0'); d.line([(0, floor_y - s.n(6)), (W, floor_y - s.n(6))], fill=hexc('#d9b98a'))
    floor_boards(s, floor_y)
    wx, wy = s.P((0.12, 0.17), (0.06, 0.1)); ww, wh = s.n(40), s.n(36)
    s.glow(lambda dd: dd.polygon([(wx, floor_y), (wx + ww, floor_y), (wx + ww + s.n(30), H), (wx + s.n(18), H)], fill=255), '#fff8d0', 70)
    window(s, wx, wy, ww, wh, curtain='#ff9fb0')
    sx, sy = s.P((0.6, 0.3), (0.38, 0.24)); sw = s.n(38)
    def shelf(dd, _):
        rect(dd, sx, sy, sx + sw, sy + 2, '#a8744a')
        for i, c in enumerate(['#e57373', '#64b5f6', '#ffd54f', '#81c784']):
            rect(dd, sx + 2 + i * 4, sy - s.n(9) + (i % 2), sx + 4 + i * 4, sy - 1, c)
        rect(dd, sx + sw - s.n(14), sy - s.n(10), sx + sw - s.n(5), sy - 1, '#ffffff'); rect(dd, sx + sw - s.n(13), sy - s.n(9), sx + sw - s.n(6), sy - 2, '#bfe6ff')
        ell(dd, sx + sw - s.n(9), sy - s.n(4), 2, 1, '#7cc96e')
    s.obj(shelf)
    cx, cy = s.P((0.8, 0.2), (0.62, 0.18))
    def clock(dd, _):
        ell(dd, cx, cy, s.n(6), s.n(6), '#ffffff'); dd.line([(cx, cy), (cx, cy - s.n(4))], fill=hexc(INK)); dd.line([(cx, cy), (cx + s.n(3), cy)], fill=hexc(INK))
        dd.point([(cx, cy - s.n(5)), (cx + s.n(5), cy), (cx, cy + s.n(5)), (cx - s.n(5), cy)], fill=hexc('#ff8fa3'))
    s.obj(clock)
    def lights(dd, _):
        y = s.n(6) + (s.n(26) if s.port else 0)
        for x in range(0, W, 3):
            yy = y + int(3 * math.sin(x / 9))
            dd.point([(x, yy)], fill=hexc('#8a6b5a'))
            if x % 12 == 0:
                rect(dd, x - 1, yy + 1, x + 1, yy + 3, ['#ff8fa3', '#ffd93b', '#8fd8ff', '#b69cff'][(x // 12) % 4])
    s.obj(lights, ink=None)
    lx, lb = s.P((0.1, 0.66), (0.04, 0.68))
    s.glow(lambda dd: dd.polygon([(lx - 6, lb - s.n(26)), (lx + 6, lb - s.n(26)), (lx + s.n(14), lb), (lx - s.n(14), lb)], fill=255), '#fff1b8', 55)
    def lamp(dd, _):
        rect(dd, lx - 1, lb - s.n(26), lx, lb, '#b88a4a'); rect(dd, lx - 4, lb - 1, lx + 3, lb, '#b88a4a')
        dd.polygon([(lx - 4, lb - s.n(34)), (lx + 3, lb - s.n(34)), (lx + 6, lb - s.n(26)), (lx - 7, lb - s.n(26))], fill=hexc('#fff1b8'))
        dd.line([(lx - 6, lb - s.n(27)), (lx + 5, lb - s.n(27))], fill=hexc('#f3d98a'))
    s.obj(lamp)
    fx, fy = s.P((0.26, 0.56), (0.6, 0.48)); fw = s.n(52)
    def sofa(dd, _):
        rect(dd, fx, fy, fx + fw, fy + s.n(9), '#8fb8e8'); rect(dd, fx, fy, fx + fw, fy + 1, '#b3d1f3')
        rect(dd, fx - 3, fy + s.n(6), fx + 2, fy + s.n(16), '#6f97c8'); rect(dd, fx + fw - 2, fy + s.n(6), fx + fw + 3, fy + s.n(16), '#6f97c8')
        rect(dd, fx + 2, fy + s.n(9), fx + fw - 2, fy + s.n(15), '#8fb8e8'); rect(dd, fx + 2, fy + s.n(14), fx + fw - 2, fy + s.n(15), '#6f97c8')
        dd.line([(fx + fw // 2, fy + s.n(9)), (fx + fw // 2, fy + s.n(14))], fill=hexc('#6f97c8'))
        for px, c in [(fx + 4, '#f3d9b1'), (fx + fw - s.n(12), '#ffc2d6')]:
            rect(dd, px, fy + 3, px + s.n(8), fy + s.n(8), c); dd.point([(px + s.n(4), fy + s.n(5))], fill=hexc('#ffffff'))
        rect(dd, fx, fy + s.n(16), fx + 1, fy + s.n(18), '#6b4a33'); rect(dd, fx + fw - 1, fy + s.n(16), fx + fw, fy + s.n(18), '#6b4a33')
    s.obj(sofa)
    px, pb = s.P((0.88, 0.68), (0.94, 0.7))
    def plant(dd, _):
        k = s.u
        dd.polygon([(px - 5 * k, pb - 8 * k), (px + 5 * k, pb - 8 * k), (px + 4 * k, pb), (px - 4 * k, pb)], fill=hexc('#d9774a'))
        rect(dd, px - 6 * k, pb - 10 * k, px + 6 * k, pb - 8 * k, '#c0643b')
        for dx, dy, r in [(-4, -15, 4), (4, -16, 4), (0, -21, 4), (-6, -11, 3), (6, -12, 3)]:
            ell(dd, px + dx * k, pb + dy * k, r * k, r * k * 0.8, '#5fb35e')
        ell(dd, px - 1 * k, pb - 22 * k, 1.5 * k, 1 * k, '#9fdc8a'); ell(dd, px + 3 * k, pb - 13 * k, 2 * k, 1 * k, '#4a9a4a')
    s.obj(plant)
    hx, hy = s.P((0.46, 0.12), (0.82, 0.04))
    def hang(dd, _):
        dd.line([(hx, 0), (hx, hy + s.n(10))], fill=hexc('#8a6b5a'))
        ell(dd, hx, hy + s.n(13), s.n(5), s.n(3), '#e8a37a')
        for k in (-4, -1, 2, 5):
            dd.line([(hx + k, hy + s.n(14)), (hx + k - 1, hy + s.n(22) + abs(k))], fill=hexc('#5fb35e'))
    s.obj(hang)
    rx, ry = s.P((0.5, 0.84), (0.48, 0.88)); rw = s.n(40 if s.port else 48)
    def rug(dd, _):
        ell(dd, rx, ry, rw, s.n(9), '#f6e2b3'); ell(dd, rx, ry, rw - 3, s.n(9) - 2, '#e4c48a'); ell(dd, rx, ry, rw - 5, s.n(9) - 3, '#f6e2b3')
        for a in range(0, 360, 30):
            dd.point([(rx + math.cos(math.radians(a)) * (rw - 8), ry + math.sin(math.radians(a)) * (s.n(9) - 5))], fill=hexc('#ff9fb0'))
    s.obj(rug)
    tx, ty = s.P((0.36, 0.8), (0.3, 0.8))
    def table(dd, _):
        ell(dd, tx, ty, s.n(14), s.n(3), '#a8744a'); ell(dd, tx, ty - 1, s.n(12), s.n(2), '#c08a5a')
        rect(dd, tx - 1, ty, tx, ty + s.n(7), '#7a5234'); rect(dd, tx - 4, ty + s.n(7), tx + 3, ty + s.n(8), '#7a5234')
        rect(dd, tx + 3, ty - 4, tx + 7, ty - 1, '#ffffff'); rect(dd, tx + 4, ty - 4, tx + 6, ty - 3, '#c98a4a')
        for i, c in enumerate(['#e57373', '#64b5f6']):
            rect(dd, tx - 8, ty - 2 - i * 2, tx - 1, ty - 1 - i * 2, c)
    s.obj(table)
    cx2, cb = s.P((0.68, 0.87), (0.66, 0.92))
    cat(s, cx2, cb); zzz(s, cx2 - 6, cb - 18)
    if not s.port:
        def frame(dd, _):
            x0, y0 = int(W * 0.47), int(H * 0.12)
            rect(dd, x0, y0, x0 + 22, y0 + 16, '#a8744a'); rect(dd, x0 + 2, y0 + 2, x0 + 20, y0 + 14, '#bfe6ff')
            ell(dd, x0 + 11, y0 + 12, 7, 3, '#7cc96e'); ell(dd, x0 + 15, y0 + 6, 2, 2, '#ffd93b')
        s.obj(frame)


def scene_sunshine_grassland(s):
    W, H = s.W, s.H
    s.sky(['#6fcbff', '#9fdcff', '#cdeeff', '#e8f8ff'])
    sun(s, *s.P((0.72, 0.2), (0.86, 0.2)))
    cloud(s, *s.P((0.25, 0.22), (0.2, 0.14)), 1.0); cloud(s, *s.P((0.55, 0.33), (0.5, 0.28)), 0.7)
    if not s.port:
        cloud(s, int(W * 0.68), int(H * 0.12), 0.8)
    for x, y in ([(0.4, 0.15), (0.45, 0.17), (0.6, 0.12)] if s.port else [(0.3, 0.2), (0.34, 0.24), (0.62, 0.16), (0.66, 0.18)]):
        bird(s, int(W * x), int(H * y))
    mountains(s, int(H * (0.56 if s.port else 0.55)), [(0.2, s.n(26), s.n(26)), (0.75, s.n(34), s.n(30))] + ([] if s.port else [(0.45, s.n(22), s.n(22))]), '#b9d7f0', '#9fc2e6')
    hills(s, int(H * (0.55 if s.port else 0.52)), ['#a8e08f', '#86cf74', '#66b95e'], bumps=2 if s.port else 4, light=['#c8eeb2', '#a8e08f', '#86cf74'])
    tx, tb = s.P((0.18, 0.8), (0.12, 0.84))
    round_tree(s, tx, tb, 1.3, fruit='#ff6b6b')
    def swing(dd, _):
        bx = tx + s.n(7)
        dd.line([(bx, tb - s.n(22)), (bx, tb - s.n(6))], fill=hexc('#8a6b5a')); dd.line([(bx + s.n(8), tb - s.n(22)), (bx + s.n(8), tb - s.n(6))], fill=hexc('#8a6b5a'))
        rect(dd, bx - 1, tb - s.n(6), bx + s.n(8) + 1, tb - s.n(5), '#c98a4a')
    s.obj(swing)
    fence(s, int(H * (0.92 if s.port else 0.95)), int(W * 0.6), W)
    flowers(s, 26 if s.port else 40, int(H * 0.68), H - 4)
    grass(s, 70 if s.port else 110, int(H * 0.62), H, '#4f9f45')
    for x, y in ([(0.5, 0.64), (0.82, 0.7)] if s.port else [(0.4, 0.62), (0.58, 0.7), (0.8, 0.6)]):
        butterfly(s, int(W * x), int(H * y))
    def bunny(dd, _):
        x, b = s.P((0.8, 0.82), (0.72, 0.86))
        ell(dd, x, b - 4, 6, 4, '#ffffff'); ell(dd, x - 4, b - 8, 4, 4, '#ffffff')
        rect(dd, x - 6, b - 15, x - 5, b - 10, '#ffffff'); rect(dd, x - 3, b - 15, x - 2, b - 10, '#ffffff')
        rect(dd, x - 6, b - 14, x - 6, b - 11, '#ffc2d6'); rect(dd, x - 3, b - 14, x - 3, b - 11, '#ffc2d6')
        dd.point([(x - 5, b - 9)], fill=hexc(INK)); dd.point([(x - 7, b - 7)], fill=hexc('#ff9fb0')); ell(dd, x + 6, b - 5, 1, 1, '#ffffff')
    s.obj(bunny)


def slide(s, x, base):
    def f(d, _):
        h = s.n(26)
        rect(d, x, base - h, x + 2, base, '#6f97c8'); rect(d, x + s.n(8), base - h, x + s.n(8) + 2, base, '#6f97c8')
        for y in range(base - h + 4, base, s.n(5)):
            d.line([(x, y), (x + s.n(10), y)], fill=hexc('#6f97c8'))
        rect(d, x - 1, base - h - 2, x + s.n(10) + 1, base - h, '#ffd54f')
        d.polygon([(x + s.n(10), base - h - 1), (x + s.n(13), base - h - 1), (x + s.n(30), base - 2), (x + s.n(30), base), (x + s.n(25), base)], fill=hexc('#ff8fa3'))
        d.line([(x + s.n(12), base - h), (x + s.n(28), base - 3)], fill=hexc('#ffc2cf'))
    s.obj(f)


def swing_set(s, x, base):
    def f(d, _):
        h = s.n(26); w = s.n(26)
        d.line([(x, base), (x + s.n(6), base - h)], fill=hexc('#e57373'), width=2)
        d.line([(x + w, base), (x + w - s.n(6), base - h)], fill=hexc('#e57373'), width=2)
        rect(d, x + s.n(5), base - h - 2, x + w - s.n(5), base - h, '#e57373')
        for sx, c in [(x + s.n(9), '#ffd54f'), (x + s.n(16), '#8fd8ff')]:
            d.line([(sx, base - h), (sx, base - s.n(9))], fill=hexc('#8d8d8d'))
            rect(d, sx - 2, base - s.n(9), sx + 3, base - s.n(8), c)
    s.obj(f)


def path_strip(s, y0, c='#f1d9a6', edge='#e2c286'):
    def f(d, _):
        d.polygon([(s.W * 0.42, y0), (s.W * 0.58, y0), (s.W * 0.85, s.H), (s.W * 0.15, s.H)], fill=hexc(c))
        for y in range(int(y0) + 4, s.H, s.n(6)):
            t = (y - y0) / (s.H - y0)
            for k in (-1, 1):
                d.point([(s.W * 0.5 + k * t * s.W * 0.18, y)], fill=hexc(edge))
    s.obj(f, ink=None)


def balloons(s, x, y):
    def f(d, _):
        for dx, dy, c in [(-4, 0, '#ff6b8a'), (3, -3, '#8fd8ff'), (0, -8, '#ffd93b')]:
            ell(d, x + dx, y + dy, 3, 4, c); d.point([(x + dx - 1, y + dy - 2)], fill=hexc('#ffffff'))
            d.line([(x + dx, y + dy + 4), (x, y + s.n(14))], fill=hexc('#8a8a8a'))
    s.obj(f)


def fountain(s, cx, base):
    def f(d, _):
        ell(d, cx, base - 2, s.n(16), s.n(4), '#c9d4e0'); ell(d, cx, base - 3, s.n(14), s.n(3), '#8fd8ff')
        rect(d, cx - 2, base - s.n(14), cx + 2, base - 3, '#c9d4e0')
        ell(d, cx, base - s.n(14), s.n(7), s.n(2), '#c9d4e0'); ell(d, cx, base - s.n(14) - 1, s.n(5), 1, '#8fd8ff')
        for k in (-5, 0, 5):
            d.arc([cx + k - 4, base - s.n(22), cx + k + 4, base - s.n(12)], 200, 340, fill=hexc('#bfeaff'))
    s.obj(f)


def scene_sunny_park(s):
    W, H = s.W, s.H
    g = int(H * (0.6 if s.port else 0.55))
    s.sky(['#6fcbff', '#a6e2ff', '#dff6ff'], 0, g)
    sun(s, *s.P((0.74, 0.2), (0.86, 0.18)))
    cloud(s, *s.P((0.25, 0.22), (0.2, 0.16)), 0.9); cloud(s, *s.P((0.55, 0.33), (0.55, 0.22)), 0.7)
    def kite(d, _):
        x, y = s.P((0.4, 0.4), (0.38, 0.12))
        d.polygon([(x, y - 5), (x + 4, y), (x, y + 6), (x - 4, y)], fill=hexc('#ff8fa3'))
        d.line([(x, y - 5), (x, y + 6)], fill=hexc('#ffd93b')); d.line([(x - 4, y), (x + 4, y)], fill=hexc('#ffd93b'))
        for k in range(1, 8):
            d.point([(x - k + (k % 2), y + 6 + k)], fill=hexc('#8a8a8a'))
    s.obj(kite)
    s.fill([0, g, W, H], '#8fd27c')
    ImageDraw.Draw(s.img).line([(0, g), (W, g)], fill=hexc(INK))
    def bushes(d, _):
        for x in range(0, W, s.n(18)):
            ell(d, x, g + 1, s.n(10), s.n(6), '#6cc46a'); ell(d, x - 2, g - 1, s.n(4), s.n(2), '#a6e3a1')
    s.obj(bushes)
    for tx in ([0.1, 0.9] if s.port else [0.05, 0.2, 0.8, 0.95]):
        round_tree(s, int(W * tx), g + 2, 1.0 if s.port else 0.9, fruit='#ff6b6b' if tx > 0.5 else None)
    path_strip(s, g)
    if s.port:
        swing_set(s, int(W * 0.04), int(H * 0.8)); slide(s, int(W * 0.62), int(H * 0.8))
        bench(s, int(W * 0.4), int(H * 0.97)); lamp_post(s, int(W * 0.3), int(H * 0.72), glow=False)
        fountain(s, int(W * 0.5), int(H * 0.7)); balloons(s, int(W * 0.84), int(H * 0.9))
    else:
        swing_set(s, int(W * 0.07), int(H * 0.88)); slide(s, int(W * 0.7), int(H * 0.88))
        bench(s, int(W * 0.34), int(H * 0.97)); lamp_post(s, int(W * 0.28), int(H * 0.8), glow=False); lamp_post(s, int(W * 0.66), int(H * 0.8), glow=False)
        fountain(s, int(W * 0.52), int(H * 0.7)); balloons(s, int(W * 0.92), int(H * 0.96))
    def blanket(d, _):
        x, y = s.P((0.14, 0.93), (0.18, 0.95))
        d.polygon([(x - 10, y), (x + 8, y - 4), (x + 14, y + 3), (x - 4, y + 7)], fill=hexc('#ff8fa3'))
        for k in range(-8, 12, 4):
            d.point([(x + k, y + 1)], fill=hexc('#ffffff'))
        rect(d, x - 2, y - 2, x + 3, y + 1, '#c98a4a')
    s.obj(blanket)
    grass(s, 60, g + 4, H, '#5fb35e')
    flowers(s, 16, g + 6, H - 4, ('#ff8fb1', '#ffffff', '#ffd93b'))
    for x, y in ([(0.35, 0.12), (0.4, 0.14)] if s.port else [(0.6, 0.1), (0.64, 0.12)]):
        bird(s, int(W * x), int(H * y))


def mushroom(s, x, base, cap='#ff6b6b'):
    def f(d, _):
        rect(d, x - 2, base - s.n(5), x + 2, base, '#fff3dc'); rect(d, x + 1, base - s.n(5), x + 2, base, '#ead7b8')
        ell(d, x, base - s.n(6), s.n(6), s.n(4), cap); rect(d, x - s.n(6), base - s.n(6), x + s.n(6), base - s.n(5), cap)
        d.point([(x - 3, base - s.n(8)), (x + 2, base - s.n(9)), (x + 4, base - s.n(7))], fill=hexc('#ffffff'))
    s.obj(f)


def fog(s, y, alpha=140, h=6):
    def f(d):
        for x in range(-10, s.W + 10, s.n(22)):
            d.ellipse([x + (y % 11) - s.n(16), y - h, x + (y % 11) + s.n(16), y + h], fill=255)
    s.glow(f, '#ffffff', alpha)


def scene_misty_forest(s):
    W, H = s.W, s.H
    s.sky(['#c6e6d6', '#dcf0e6', '#eef8f3'])
    s.glow(lambda d: [d.polygon([(W * x, 0), (W * x + s.n(10), 0), (W * x + s.n(40), H), (W * x + s.n(26), H)], fill=255) for x in (0.3, 0.55)], '#fffbe0', 55)
    xs = [0.06, 0.3, 0.7, 0.94] if s.port else [0.04, 0.16, 0.3, 0.7, 0.84, 0.96]
    for fx in xs:
        pine(s, int(W * fx), int(H * 0.62), int(H * (0.32 if s.port else 0.42)), '#a9d2b8', '#93c2a6', '#c2e2cf', '#9b8a7a')
    fog(s, int(H * 0.5), 150)
    g = int(H * 0.64)
    s.fill([0, g, W, H], '#7fb98c')
    ImageDraw.Draw(s.img).line([(0, g), (W, g)], fill=hexc(INK))
    def stream(d, _):
        pts = [(W * 0.5 + math.sin(t / 6) * s.n(8) + (t - g) * 0.15, t) for t in range(g, H)]
        for x, y in pts:
            d.line([(x - s.n(6), y), (x + s.n(6), y)], fill=hexc('#9fd3e8'))
        for x, y in pts[::5]:
            d.point([(x - 2, y)], fill=hexc('#e3f6ff'))
    s.obj(stream)
    for fx in ([0.1, 0.9] if s.port else [0.07, 0.21, 0.79, 0.93]):
        pine(s, int(W * fx), int(H * 0.92), int(H * (0.42 if s.port else 0.56)))
    def log(d, _):
        x, y = s.P((0.3, 0.86), (0.33, 0.9))
        rect(d, x - s.n(12), y - s.n(4), x + s.n(12), y, '#a8744a'); ell(d, x + s.n(12), y - s.n(2), 2, s.n(2), '#e0b98a')
        d.line([(x - s.n(10), y - 2), (x + s.n(8), y - 2)], fill=hexc('#8a5a3a')); ell(d, x - s.n(6), y - s.n(5), 3, 1, '#6fb35e')
    s.obj(log)
    for fx, c in [(0.24, '#ff6b6b'), (0.7, '#ffb347'), (0.62, '#ff6b6b'), (0.78, '#ff6b6b')]:
        mushroom(s, int(W * fx), int(H * 0.96), c)
    def owl(d, _):
        x, y = s.P((0.86, 0.6), (0.9, 0.42))
        ell(d, x, y, 4, 5, '#a8744a'); ell(d, x, y + 2, 3, 3, '#e0c29a')
        rect(d, x - 3, y - 3, x - 1, y - 1, '#ffffff'); rect(d, x + 1, y - 3, x + 3, y - 1, '#ffffff')
        d.point([(x - 2, y - 2), (x + 2, y - 2)], fill=hexc(INK)); d.point([(x, y)], fill=hexc('#ffb347'))
        d.polygon([(x - 4, y - 5), (x - 3, y - 7), (x - 2, y - 5)], fill=hexc('#a8744a')); d.polygon([(x + 2, y - 5), (x + 3, y - 7), (x + 4, y - 5)], fill=hexc('#a8744a'))
    s.obj(owl)
    fog(s, int(H * 0.76), 110, 4)
    grass(s, 50, g + 3, H, '#5f9a6c')
    sparkles(s, 18, int(H * 0.4), H, ('#fff7a8', '#e8ffb0'))   # 螢火蟲


def scene_breeze_morning(s):
    W, H = s.W, s.H
    g = int(H * 0.6)
    s.sky(['#b8ecdc', '#d8f5ea', '#f0fbf6'], 0, g)
    mountains(s, g, [(0.5, s.n(28), s.n(36))], '#c6e6d6', '#b0d9c4', '#f0fbf6')
    s.fill([0, g, W, H], '#cfe8c4')
    d = ImageDraw.Draw(s.img)
    for i, y in enumerate(range(g + 4, H, s.n(8))):
        for x in range((i % 2) * s.n(8), W, s.n(16)):
            rect(d, x, y, x + s.n(12), y + s.n(5), '#e6efe0'); d.line([(x, y + s.n(5)), (x + s.n(12), y + s.n(5))], fill=hexc('#c4d8bc'))
    d.line([(0, g), (W, g)], fill=hexc(INK))
    def pavilion(dd, x0, x1):
        top = s.n(14) + (s.n(30) if s.port else 0)
        dd.polygon([(x0 - 6, top), (x1 + 6, top), (x1 - 2, top - s.n(10)), (x0 + 2, top - s.n(10))], fill=hexc('#5f8f7a'))
        dd.line([(x0 - 6, top), (x1 + 6, top)], fill=hexc('#7fb39a'))
        for x in (x0, x1 - 3):
            rect(dd, x, top, x + 3, g, '#c98a5a')
        for i in range(4):
            a = x0 + 3 + (x1 - x0 - 6) * i / 4; b = x0 + 3 + (x1 - x0 - 6) * (i + 1) / 4
            dd.polygon([(a, top + 1), (b, top + 1), (b - 1, int(H * 0.5)), (a + 1, int(H * 0.5))], fill=hexc('#7fd1a8' if i % 2 else '#9fe0bf'))
        for x in (x0 + 6, x1 - 8):   # 燈籠
            dd.line([(x, top), (x, top + 4)], fill=hexc(INK)); ell(dd, x, top + 8, 3, 4, '#ff7b6b'); rect(dd, x - 1, top + 6, x, top + 10, '#ffb0a0')
    s.obj(lambda dd, l: pavilion(dd, -6, int(W * (0.3 if s.port else 0.2))))
    s.obj(lambda dd, l: pavilion(dd, int(W * (0.7 if s.port else 0.8)), W + 6))
    for fx in ([0.5] if s.port else [0.38, 0.62]):
        round_tree(s, int(W * fx), g, 0.75, '#8fd8a8', '#6cc48c', '#c2f0d4')
    px, py = s.P((0.5, 0.86), (0.5, 0.86)); prx = s.n(26 if s.port else 34)
    def pond(dd, _):
        ell(dd, px, py, prx, s.n(9), '#7fd3ff'); ell(dd, px - prx * 0.3, py - 2, prx * 0.35, s.n(2), '#c8eeff')
        for dx, dy in [(0.5, 0.2), (-0.6, 0.3), (0.2, -0.4)]:
            ell(dd, px + dx * prx, py + dy * s.n(9), 3, 2, '#6cc46a'); dd.point([(px + dx * prx + 1, py + dy * s.n(9) - 1)], fill=hexc('#ff9fb0'))
        for dx, c in [(-0.2, '#ff8a4a'), (0.15, '#ffffff')]:
            ell(dd, px + dx * prx, py + 2, 3, 1, c); dd.point([(px + dx * prx + 3, py + 2)], fill=hexc(c))
    s.obj(pond)
    def chime(dd, _):
        x, y = s.P((0.5, 0.2), (0.5, 0.1))
        dd.line([(x, 0), (x, y)], fill=hexc('#8a6b5a')); ell(dd, x, y + 3, 3, 3, '#bfeaff'); dd.line([(x, y + 6), (x, y + 12)], fill=hexc('#8a6b5a')); rect(dd, x - 2, y + 12, x + 2, y + 16, '#fff3c4')
    s.obj(chime)
    for x, y in [(0.62, 0.66), (0.3, 0.74)]:
        butterfly(s, int(W * x), int(H * y), '#ffe066', '#fff3b0')
    flowers(s, 10, g + 4, H - 4, ('#ffffff', '#ffb3cc'))


def scene_afternoon_tea(s):
    W, H = s.W, s.H
    floor_y = int(H * (0.62 if s.port else 0.6))
    s.fill([0, 0, W, floor_y], '#ffe8cc')
    d = ImageDraw.Draw(s.img)
    for x in range(0, W, s.n(10)):
        d.line([(x, 0), (x, floor_y)], fill=hexc('#fbdcb6'))
        for y in range(s.n(10), floor_y, s.n(20)):
            d.point([(x + s.n(5), y)], fill=hexc('#f6c49a'))
    rect(d, 0, floor_y - s.n(10), W, floor_y, '#f3cfa0'); d.line([(0, floor_y - s.n(10)), (W, floor_y - s.n(10))], fill=hexc('#d9a970'))
    floor_boards(s, floor_y, '#c98a5a', '#b17748', '#d59a6a')
    wx, wy = s.P((0.5, 0.17), (0.62, 0.08)); ww, wh = s.n(40), s.n(36)
    s.glow(lambda dd: dd.polygon([(wx, wy + wh), (wx + ww, wy + wh), (wx + ww - s.n(10), floor_y + s.n(30)), (wx - s.n(20), floor_y + s.n(30))], fill=255), '#ffd9a0', 60)
    window(s, wx, wy, ww, wh, sky=('#ffb07a', '#ffd9a6'), curtain='#ffffff')
    def sunset(dd, _):
        ell(dd, wx + ww * 0.7, wy + wh * 0.6, s.n(5), s.n(5), '#ff8a4a')
    s.obj(sunset, ink=None)
    lx = int(W * (0.24 if s.port else 0.42))
    ly = s.n(26) if s.port else 0
    def lamp(dd, _):
        dd.line([(lx, 0), (lx, ly + s.n(16))], fill=hexc('#8a6b5a'))
        dd.pieslice([lx - s.n(8), ly + s.n(14), lx + s.n(8), ly + s.n(26)], 180, 360, fill=hexc('#7fc8a8')); rect(dd, lx - 1, ly + s.n(20), lx + 1, ly + s.n(22), '#fff1b8')
    s.obj(lamp)
    s.glow(lambda dd: dd.polygon([(lx - s.n(7), ly + s.n(21)), (lx + s.n(7), ly + s.n(21)), (lx + s.n(20), ly + s.n(60)), (lx - s.n(20), ly + s.n(60))], fill=255), '#fff1b8', 45)
    sx, sy = s.P((0.08, 0.42), (0.06, 0.34))
    def jars(dd, _):
        rect(dd, sx, sy, sx + s.n(30), sy + 2, '#a8744a')
        for i, c in enumerate(['#ffb3cc', '#ffe08a', '#a8e6cf']):
            x = sx + 2 + i * s.n(10)
            rect(dd, x, sy - s.n(9), x + s.n(7), sy - 1, '#e8f4fb'); rect(dd, x + 1, sy - s.n(6), x + s.n(7) - 1, sy - 2, c); rect(dd, x, sy - s.n(10), x + s.n(7), sy - s.n(9), '#c98a5a')
    s.obj(jars)
    tx, ty = s.P((0.5, 0.8), (0.5, 0.74)); tw = s.n(56 if s.port else 80)
    def tbl(dd, _):
        rect(dd, tx - tw // 2, ty, tx + tw // 2, ty + s.n(6), '#ffffff')
        for i in range(tx - tw // 2, tx + tw // 2, 4):
            rect(dd, i, ty, i + 1, ty + s.n(6), '#ffd0da')
        for y in range(ty + 1, ty + s.n(6), 3):
            dd.line([(tx - tw // 2, y), (tx + tw // 2, y)], fill=hexc('#ffd0da'))
        for k in range(tx - tw // 2, tx + tw // 2, 3):
            dd.point([(k, ty + s.n(6) + 1)], fill=hexc('#ff9fb0'))
        rect(dd, tx - tw // 2 + 4, ty + s.n(7), tx - tw // 2 + 6, ty + s.n(24), '#a8744a'); rect(dd, tx + tw // 2 - 6, ty + s.n(7), tx + tw // 2 - 4, ty + s.n(24), '#a8744a')
    s.obj(tbl)
    def teapot(dd, _):
        x = tx - tw // 4; b = ty
        ell(dd, x, b - s.n(6), s.n(8), s.n(6), '#ffffff'); ell(dd, x + 2, b - s.n(4), s.n(6), s.n(3), '#e8f0f8')
        rect(dd, x - 2, b - s.n(14), x + 2, b - s.n(12), '#ffffff'); ell(dd, x, b - s.n(15), 1, 1, '#ff9fb0')
        dd.polygon([(x + s.n(7), b - s.n(7)), (x + s.n(13), b - s.n(12)), (x + s.n(12), b - s.n(9)), (x + s.n(8), b - s.n(4))], fill=hexc('#ffffff'))
        dd.arc([x - s.n(14), b - s.n(12), x - s.n(4), b - 2], 90, 270, fill=hexc('#ffffff'), width=2)
        rect(dd, x - s.n(6), b - s.n(7), x + s.n(6), b - s.n(6), '#ff9fb0'); dd.point([(x - 2, b - s.n(9)), (x + 3, b - s.n(9))], fill=hexc('#ff9fb0'))
    s.obj(teapot)
    def stand(dd, _):
        x = tx + tw // 4; b = ty
        dd.line([(x, b - s.n(26)), (x, b)], fill=hexc('#c9a24f'))
        for i, (w, y) in enumerate([(s.n(10), b - 1), (s.n(8), b - s.n(10)), (s.n(6), b - s.n(19))]):
            ell(dd, x, y, w, 1, '#ffffff')
            for k in range(-w + 2, w - 1, 4):
                ell(dd, x + k + 1, y - 2, 2, 1, ['#ffb3cc', '#a8e6cf', '#ffe08a', '#c6b5ff'][(k + i) % 4])
        ell(dd, x, b - s.n(27), 1, 1, '#e53950')
    s.obj(stand)
    def cups(dd, _):
        for x in ((tx - 2, tx + 6) if s.port else (tx - 6, tx + 4)):
            b = ty
            rect(dd, x - 3, b - s.n(5), x + 3, b, '#ffffff'); rect(dd, x - 2, b - s.n(4), x + 2, b - s.n(3), '#c98a4a'); rect(dd, x + 4, b - s.n(4), x + 5, b - 2, '#ffffff')
            rect(dd, x - 5, b, x + 5, b + 1, '#ffffff')
    s.obj(cups)
    s.glow(lambda dd: [dd.line([(tx - 1 + k, ty - s.n(8) - k * 2), (tx + 1 + k, ty - s.n(12) - k * 2)], fill=255) for k in range(2)], '#ffffff', 160)
    vx = tx - tw // 2 + s.n(6)
    def vase(dd, _):
        ell(dd, vx, ty - s.n(4), s.n(3), s.n(4), '#8fd8ff'); dd.line([(vx, ty - s.n(8)), (vx - 2, ty - s.n(14))], fill=hexc('#5fb35e')); dd.line([(vx, ty - s.n(8)), (vx + 3, ty - s.n(13))], fill=hexc('#5fb35e'))
        ell(dd, vx - 2, ty - s.n(15), 2, 2, '#ff8fb1'); ell(dd, vx + 3, ty - s.n(14), 2, 2, '#ffd93b')
    s.obj(vase)
    cat(s, *s.P((0.2, 0.96), (0.16, 0.96)), c='#e8e8f0', stripe='#b8b8c8')


def scene_cherry_park(s):
    W, H = s.W, s.H
    g = int(H * 0.6)
    s.sky(['#c6e6ff', '#ffe2ee', '#fff1f6'], 0, g)
    mountains(s, g, [(0.5, s.n(36), s.n(44))], '#b7c8e8', '#a2b6dc')
    cloud(s, *s.P((0.3, 0.21), (0.22, 0.14)), 0.8, '#ffffff', '#ffe0ec')
    s.fill([0, g, W, H], '#a7dc8f')
    ImageDraw.Draw(s.img).line([(0, g), (W, g)], fill=hexc(INK))
    ry = int(H * (0.74 if s.port else 0.72))
    def river(dd, _):
        rect(dd, 0, ry, W, ry + s.n(10), '#8fd0f2')
        for x in range(0, W, s.n(9)):
            dd.line([(x, ry + 3), (x + 3, ry + 3)], fill=hexc('#d6f1ff'))
    s.obj(river)
    bx = int(W * 0.5)
    def bridge(dd, _):
        dd.pieslice([bx - s.n(20), ry - s.n(8), bx + s.n(20), ry + s.n(14)], 180, 360, fill=hexc('#e8735a'))
        dd.pieslice([bx - s.n(14), ry - s.n(2), bx + s.n(14), ry + s.n(14)], 180, 360, fill=hexc('#8fd0f2'))
        for k in range(-s.n(18), s.n(19), s.n(6)):
            top = ry - s.n(8) + abs(k) // 3
            rect(dd, bx + k, top - s.n(4), bx + k + 1, top, '#e8735a')
    s.obj(bridge)
    for fx in ([0.1, 0.9] if s.port else [0.06, 0.22, 0.78, 0.94]):
        round_tree(s, int(W * fx), g + s.n(6), 1.15 if s.port else 1.0, '#ffc2d6', '#ff9fbf', '#ffe3ee', '#8a5a4a', blossom='#ffffff')
    for fx in ([0.3, 0.7] if s.port else [0.34, 0.66]):
        def lantern(dd, _, fx=fx):
            x = int(W * fx); b = g + s.n(10)
            rect(dd, x - 1, b - s.n(14), x + 1, b, '#b8b8c0'); rect(dd, x - 3, b - s.n(18), x + 3, b - s.n(14), '#d8d8e0'); rect(dd, x - 2, b - s.n(17), x + 2, b - s.n(15), '#fff1b8')
            dd.polygon([(x - 5, b - s.n(18)), (x, b - s.n(22)), (x + 5, b - s.n(18))], fill=hexc('#b8b8c0'))
        s.obj(lantern)
    bench(s, *s.P((0.62, 0.96), (0.6, 0.97)))
    def swirl(dd, _):
        for _ in range(70 if s.port else 110):
            x = s.rnd.randrange(W); y = s.rnd.randrange(H)
            dd.point([(x, y), (x + 1, y)], fill=hexc(s.rnd.choice(['#ffb3cc', '#ffd1e0', '#ffffff'])))
    s.obj(swirl, ink=None)
    for x, y in ([(0.42, 0.14), (0.47, 0.16)] if s.port else [(0.42, 0.18), (0.46, 0.21)]):
        bird(s, int(W * x), int(H * y))


def bamboo(s, x, top, base, w, c='#7cc96e', dark='#5fb35e', light='#a8e08f', leaves=True):
    def f(d, _):
        rect(d, x, top, x + w, base, c); rect(d, x + w - 1, top, x + w, base, dark); rect(d, x + 1, top, x + 1, base, light)
        for i, y in enumerate(range(top + s.n(10), base, s.n(14))):
            rect(d, x - 1, y, x + w + 1, y + 1, dark)
            if leaves:
                side = 1 if i % 2 else -1
                bx = x + w if side > 0 else x
                d.polygon([(bx, y - 2), (bx + side * s.n(10), y - s.n(6)), (bx + side * s.n(5), y - 1)], fill=hexc('#8fd27c'))
                d.polygon([(bx, y), (bx + side * s.n(8), y + s.n(3)), (bx + side * s.n(3), y + 1)], fill=hexc('#6cc46a'))
    s.obj(f)


def panda(s, x, base):
    def f(d, _):
        ell(d, x, base - 6, 9, 6, '#ffffff'); ell(d, x, base - 3, 9, 3, '#3a3a44')
        ell(d, x - 5, base - 13, 6, 5, '#ffffff')
        ell(d, x - 9, base - 17, 2, 2, '#3a3a44'); ell(d, x - 1, base - 17, 2, 2, '#3a3a44')
        ell(d, x - 7, base - 13, 2, 1, '#3a3a44'); ell(d, x - 3, base - 13, 2, 1, '#3a3a44')
        d.point([(x - 7, base - 13), (x - 3, base - 13)], fill=hexc('#ffffff')); d.point([(x - 5, base - 11)], fill=hexc(INK))
        rect(d, x + 4, base - 13, x + 5, base - 6, '#7cc96e'); ell(d, x + 7, base - 14, 3, 1, '#8fd27c')
        rect(d, x - 10, base - 11, x - 9, base - 11, '#ff9fb0')
    s.obj(f)


def scene_bamboo_grove(s):
    W, H = s.W, s.H
    s.sky(['#d4f0c4', '#eaf8e0', '#f7fdf0'])
    xs_back = [0.12, 0.28, 0.72, 0.86] if s.port else [0.08, 0.18, 0.28, 0.72, 0.82, 0.92]
    for fx in xs_back:
        bamboo(s, int(W * fx), -2, H, s.n(3), '#b6e2a4', '#a0d48e', '#d0f0c0', leaves=False)
    s.glow(lambda d: [d.polygon([(W * x0, 0), (W * x0 + s.n(12), 0), (W * x0 + s.n(44), H), (W * x0 + s.n(26), H)], fill=255) for x0 in (0.3, 0.58)], '#fffbe0', 70)
    xs = [0.03, 0.16, 0.8, 0.92] if s.port else [0.02, 0.09, 0.17, 0.78, 0.86, 0.94]
    for fx in xs:
        bamboo(s, int(W * fx), -2, H, s.n(4))
    g = int(H * 0.8)
    s.fill([0, g, W, H], '#9cc98a')
    ImageDraw.Draw(s.img).line([(0, g), (W, g)], fill=hexc(INK))
    def path(dd, _):
        for i, x in enumerate(range(int(W * 0.3), int(W * 0.72), s.n(10))):
            ell(dd, x, g + s.n(6) + (i % 2) * 3, s.n(4), s.n(2), '#d8ddd0')
    s.obj(path)
    def stone_lantern(dd, _):
        x, b = s.P((0.3, 0.86), (0.3, 0.88))
        rect(dd, x - 2, b - s.n(10), x + 2, b, '#b8c0b0'); rect(dd, x - 5, b - s.n(16), x + 5, b - s.n(10), '#c8d0c0'); rect(dd, x - 2, b - s.n(15), x + 2, b - s.n(12), '#fff1b8')
        dd.polygon([(x - 7, b - s.n(16)), (x, b - s.n(21)), (x + 7, b - s.n(16))], fill=hexc('#b8c0b0')); rect(dd, x - 4, b, x + 4, b + 1, '#a0a898')
    s.obj(stone_lantern)
    panda(s, *s.P((0.7, 0.93), (0.66, 0.92)))
    grass(s, 40, g + 2, H, '#6fa65f')
    def leaves_fall(dd, _):
        for _ in range(24):
            x = s.rnd.randrange(W); y = s.rnd.randrange(int(H * 0.8))
            dd.line([(x, y), (x + 2, y + 1)], fill=hexc('#8fd27c'))
    s.obj(leaves_fall, ink=None)


def building(s, x, base, w, h, c, roof, awning=None, sign=None):
    def f(d, _):
        rect(d, x, base - h, x + w, base, c); rect(d, x + w - 2, base - h, x + w, base, roof)
        rect(d, x - 1, base - h - 3, x + w + 1, base - h, roof)
        for wy in range(base - h + 5, base - s.n(18), s.n(9)):
            for wx in range(x + 3, x + w - 5, s.n(7)):
                lit = s.rnd.random() > 0.3
                rect(d, wx, wy, wx + s.n(3), wy + s.n(4), '#ffe08a' if lit else '#7f8fa8')
                if lit:
                    d.point([(wx, wy)], fill=hexc('#fff6c8'))
        if awning:
            ay = base - s.n(14)
            for k in range(x - 1, x + w + 1, 3):
                rect(d, k, ay, k + 1, ay + 3, awning if (k // 3) % 2 else '#ffffff')
            rect(d, x + 3, ay + 4, x + w - 3, base, '#ffe8b0'); rect(d, x + w // 2 - 2, ay + 6, x + w // 2 + 2, base, '#a8744a')
        if sign:
            rect(d, x + 2, base - s.n(19), x + w - 2, base - s.n(16), sign)
    s.obj(f)


def scene_rainy_street(s):
    W, H = s.W, s.H
    g = int(H * 0.7)
    s.sky(['#8695ad', '#a3b1c6', '#c0cbd9'], 0, g)
    cloud(s, *s.P((0.3, 0.19), (0.25, 0.1)), 1.0, '#d5dde8', '#b8c4d4'); cloud(s, *s.P((0.72, 0.27), (0.7, 0.14)), 0.9, '#d5dde8', '#b8c4d4')
    if s.port:
        blds = [(0.0, 34, 74, '#d9a7a0', '#a8615a', '#ff8a8a', '#ffd166'), (0.72, 36, 90, '#a7bfd9', '#5f7fa8', '#8fd8ff', None)]
    else:
        blds = [(0.0, 40, 74, '#d9a7a0', '#a8615a', '#ff8a8a', '#ffd166'), (0.13, 34, 56, '#e8d3a7', '#b08a4a', None, '#9be0c0'),
                (0.68, 42, 68, '#a7bfd9', '#5f7fa8', '#8fd8ff', None), (0.84, 40, 88, '#c7b3db', '#7f5fa8', '#ffb3cc', '#fff3a6')]
    for fx, w, h, c, r, aw, sg in blds:
        building(s, int(W * fx), g, s.n(w), s.n(h), c, r, aw, sg)
    s.fill([0, g, W, H], '#7f8a99')
    d = ImageDraw.Draw(s.img)
    rect(d, 0, g, W, g + s.n(6), '#a6aebb'); d.line([(0, g), (W, g)], fill=hexc(INK)); d.line([(0, g + s.n(6)), (W, g + s.n(6))], fill=hexc('#5f6878'))
    for x in range(4, W, s.n(20)):
        rect(d, x, int(H * 0.86), x + s.n(10), int(H * 0.87), '#c9d1dc')
    for lx in ([0.3, 0.68] if s.port else [0.3, 0.6]):
        lamp_post(s, int(W * lx), g + s.n(4))
    def puddles(dd, _):
        for fx, c in [(0.3, '#fff1b8'), (0.7, '#a9c6e8'), (0.52, '#a9c6e8')]:
            ell(dd, W * fx, H * 0.94, s.n(12), 2, '#a9c6e8'); rect(dd, W * fx - 2, H * 0.94 - 1, W * fx + 2, H * 0.94, c)
    s.obj(puddles, ink=None)
    def umbrella(dd, _):
        x, y = s.P((0.84, 0.76), (0.48, 0.74))
        dd.pieslice([x - s.n(10), y - s.n(8), x + s.n(10), y + s.n(8)], 180, 360, fill=hexc('#ff6b8a'))
        dd.line([(x, y), (x, y + s.n(12))], fill=hexc('#6b4a33')); dd.arc([x - 3, y + s.n(9), x + 1, y + s.n(14)], 0, 180, fill=hexc('#6b4a33'))
        for k in (-6, 0, 6):
            dd.line([(x + k, y - s.n(6)), (x + k, y)], fill=hexc('#ffffff'))
    s.obj(umbrella)
    def frog(dd, _):
        x, b = s.P((0.18, 0.96), (0.22, 0.96))
        ell(dd, x, b - 4, 6, 4, '#7cc96e'); ell(dd, x - 3, b - 8, 2, 2, '#7cc96e'); ell(dd, x + 3, b - 8, 2, 2, '#7cc96e')
        dd.point([(x - 3, b - 8), (x + 3, b - 8)], fill=hexc(INK)); dd.line([(x - 2, b - 4), (x + 2, b - 4)], fill=hexc(INK))
        rect(dd, x - 5, b - 5, x - 5, b - 5, '#ff9fb0')
        dd.line([(x + 6, b - 4), (x + 6, b - 16)], fill=hexc('#5fb35e')); dd.pieslice([x - 2, b - 22, x + 14, b - 10], 180, 360, fill=hexc('#6cc46a'))
    s.obj(frog)
    rain = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(rain)
    for _ in range(170 if s.port else 230):
        x = s.rnd.randrange(W); y = s.rnd.randrange(H)
        dd.line([(x, y), (x - 1, y + 3)], fill=(185, 210, 240, 210))
    s.img.alpha_composite(rain)


def scene_autumn_leaves(s):
    W, H = s.W, s.H
    s.sky(['#ffcf96', '#ffe0b8', '#fff1df'], 0, int(H * 0.62))
    sun(s, *s.P((0.25, 0.2), (0.12, 0.2)), s.n(8))
    mountains(s, int(H * 0.56), [(0.7, s.n(30), s.n(34))] + ([] if s.port else [(0.42, s.n(22), s.n(26))]), '#e8b58a', '#d89c70', '#fff1df')
    hills(s, int(H * 0.55), ['#f4c37a', '#e9a55a', '#d88b45'], bumps=2 if s.port else 4, shift=1, light=['#f8d79a', '#f4c37a', '#e9a55a'])
    for fx in ([0.1, 0.9] if s.port else [0.05, 0.2, 0.8, 0.95]):
        round_tree(s, int(W * fx), int(H * 0.86), 1.1 if s.port else 1.0, '#ff9a4a', '#e8673a', '#ffc27a', '#8a5a3a', fruit='#ffcf4a')
    fence(s, int(H * (0.8 if s.port else 0.82)), int(W * 0.3), int(W * 0.7), '#c49a68', '#a87a4a')
    def harvest(dd, _):
        for fx in ((0.3, 0.6) if s.port else (0.32, 0.56)):
            x, b = int(W * fx), int(H * 0.97)
            ell(dd, x, b - 4, 6, 4, '#ff9a3a'); dd.line([(x - 2, b - 7), (x - 2, b - 1)], fill=hexc('#e8782a')); dd.line([(x + 2, b - 7), (x + 2, b - 1)], fill=hexc('#e8782a'))
            rect(dd, x, b - 10, x + 1, b - 8, '#5fb35e')
        x, b = s.P((0.82, 0.97), (0.68, 0.97))
        ell(dd, x, b - 6, s.n(10), s.n(6), '#f3d27a')
        for k in range(0, s.n(16), 3):
            dd.line([(x - s.n(8) + k, b - s.n(10)), (x - s.n(8) + k, b - 2)], fill=hexc('#e0b85a'))
    s.obj(harvest)
    def squirrel(dd, _):
        x, b = s.P((0.62, 0.88), (0.76, 0.88))
        ell(dd, x, b - 4, 4, 4, '#c8794a'); ell(dd, x - 3, b - 8, 3, 3, '#c8794a'); ell(dd, x + 5, b - 9, 4, 6, '#d98a5a')
        dd.point([(x - 4, b - 9)], fill=hexc(INK)); rect(dd, x - 4, b - 12, x - 3, b - 11, '#c8794a'); ell(dd, x - 1, b - 3, 2, 2, '#8a5a3a')
    s.obj(squirrel)
    def falling(dd, _):
        for _ in range(55 if s.port else 80):
            x = s.rnd.randrange(W); y = s.rnd.randrange(H)
            dd.point([(x, y), (x + 1, y), (x, y + 1)], fill=hexc(s.rnd.choice(['#ff9a4a', '#e8673a', '#ffcf4a', '#d8502a'])))
    s.obj(falling, ink=None)
    for x, y in [(0.48, 0.14), (0.52, 0.16), (0.57, 0.13)]:
        bird(s, int(W * x), int(H * y))


def scene_starry_night(s):
    W, H = s.W, s.H
    s.sky(['#151b48', '#222a66', '#36408a', '#5a62aa'])
    def milky(d):   # 銀河：斜斜一條比較亮的帶
        for x in range(W):
            yc = H * (0.32 if s.port else 0.15) + x * (0.35 if s.port else 0.15)
            for y in range(int(yc - s.n(10)), int(yc + s.n(10))):
                if (x + y) % 3 == 0 and s.rnd.random() > 0.35:
                    d.point([(x, y)], fill=255)
    s.glow(milky, '#8a8fd8', 120)
    sparkles(s, 140 if s.port else 220, 0, int(H * 0.7), ('#ffffff', '#fff4a3', '#c8d4ff'))
    for _ in range(7 if s.port else 10):
        star(s, s.rnd.randrange(6, W - 6), s.rnd.randrange(6, int(H * 0.55)), big=True)
    def shooting(d, _):
        x, y = s.P((0.18, 0.2), (0.4, 0.1))
        for k in range(s.n(16)):
            d.point([(x + k, y + k // 2)], fill=hexc('#ffffff' if k < 3 else '#bcc8ff'))
        rect(d, x - 1, y - 1, x + 1, y + 1, '#ffffff')
    s.obj(shooting, ink=None)
    moon(s, *s.P((0.7, 0.2), (0.82, 0.22)))
    def constel(d, _):
        pts = [(0.15, 0.4), (0.22, 0.36), (0.3, 0.42), (0.36, 0.38)] if s.port else [(0.6, 0.12), (0.64, 0.2), (0.7, 0.16), (0.74, 0.24)]
        pp = [(W * x, H * y) for x, y in pts]
        for a, b in zip(pp, pp[1:]):
            d.line([a, b], fill=hexc('#7f88d0'))
        for x, y in pp:
            rect(d, x - 1, y - 1, x + 1, y + 1, '#fff4a3')
    s.obj(constel, ink=None)
    sea_y = int(H * 0.7)
    def sea(d, _):
        rect(d, 0, sea_y, W, H, '#283872')
        for y in range(sea_y + 2, H, s.n(4)):
            for x in range((y // 4) % 2 * 5, W, s.n(10)):
                d.line([(x, y), (x + 3, y)], fill=hexc('#3c4f96'))
        mx = int(W * (0.7 if s.port else 0.82))
        for k, y in enumerate(range(sea_y + 2, H, s.n(5))):
            d.line([(mx - 4 + k % 2, y), (mx + 4 - k % 2, y)], fill=hexc('#ffe58a'))
    s.obj(sea, ink=None)
    def island(d, _):
        x1 = int(W * (0.42 if s.port else 0.32))
        d.polygon([(-4, H), (0, sea_y - s.n(10)), (x1 * 0.6, sea_y - s.n(16)), (x1, sea_y), (x1 + 6, H)], fill=hexc('#2a2f4f'))
        for fx in ((0.08, 0.2) if s.port else (0.06, 0.14, 0.22)):
            x = int(W * fx); b = sea_y - s.n(6)
            rect(d, x - 5, b - 7, x + 5, b, '#3a3f66'); d.polygon([(x - 7, b - 7), (x, b - 13), (x + 7, b - 7)], fill=hexc('#4a3f76'))
            rect(d, x - 2, b - 5, x + 1, b - 2, '#ffe08a')
    s.obj(island)
    lx = int(W * (0.92 if s.port else 0.94)); lb = sea_y + s.n(2)
    s.glow(lambda d: d.polygon([(lx, lb - s.n(30)), (lx - s.n(50), lb - s.n(40)), (lx - s.n(50), lb - s.n(22))], fill=255), '#fff1b8', 50)
    def lighthouse(d, _):
        d.polygon([(lx - 4, lb), (lx + 4, lb), (lx + 2, lb - s.n(26)), (lx - 2, lb - s.n(26))], fill=hexc('#ffffff'))
        for k in (6, 16):
            rect(d, lx - 3, lb - s.n(k) - 2, lx + 3, lb - s.n(k), '#ff6b6b')
        rect(d, lx - 3, lb - s.n(31), lx + 3, lb - s.n(26), '#fff1b8'); d.polygon([(lx - 4, lb - s.n(31)), (lx, lb - s.n(35)), (lx + 4, lb - s.n(31))], fill=hexc('#ff6b6b'))
    s.obj(lighthouse)
    sparkles(s, 16, int(H * 0.72), H, ('#e8ffb0',))


def candy_cane(s, x, base, h):
    def f(d, _):
        w = s.n(3)
        rect(d, x, base - h, x + w, base, '#ffffff')
        d.arc([x, base - h - s.n(6), x + s.n(10), base - h + s.n(6)], 180, 360, fill=hexc('#ffffff'), width=w + 1)
        for y in range(base - h, base, s.n(5)):
            d.line([(x, y + 2), (x + w, y)], fill=hexc('#ff6b8a'), width=2)
    s.obj(f)


def lollipop(s, x, base, r=None, c1='#ff8fb1', c2='#ffffff'):
    r = r or s.n(7)
    def f(d, _):
        rect(d, x - 1, base - s.n(18), x, base, '#ffffff')
        ell(d, x, base - s.n(18) - r, r, r, c1); ell(d, x, base - s.n(18) - r, r * 0.65, r * 0.65, c2)
        ell(d, x, base - s.n(18) - r, r * 0.35, r * 0.35, c1); d.point([(x - r // 2, base - s.n(18) - r - r // 2)], fill=hexc('#ffffff'))
    s.obj(f)


def cupcake(s, x, base):
    def f(d, _):
        d.polygon([(x - s.n(7), base - s.n(8)), (x + s.n(7), base - s.n(8)), (x + s.n(5), base), (x - s.n(5), base)], fill=hexc('#ffb3cc'))
        for i in range(-s.n(5), s.n(6), 3):
            d.line([(x + i, base - s.n(8)), (x + i * 0.7, base)], fill=hexc('#ff8fb1'))
        ell(d, x, base - s.n(10), s.n(8), s.n(4), '#ffffff'); ell(d, x, base - s.n(13), s.n(5), s.n(3), '#fff6fa')
        ell(d, x, base - s.n(17), 2, 2, '#e53950'); d.point([(x - 3, base - s.n(11)), (x + 4, base - s.n(12))], fill=hexc('#6ab7ff'))
    s.obj(f)


def scene_candy_land(s):
    W, H = s.W, s.H
    s.sky(['#ffc0de', '#ffd8ea', '#fff0f7'], 0, int(H * 0.62))
    def rainbow(d, _):
        cx, cy = s.P((0.5, 0.5), (0.5, 0.62)); r0 = s.n(46 if s.port else 70)
        for i, c in enumerate(['#ff8a8a', '#ffc46b', '#fff07a', '#9be59b', '#8fd0ff', '#c6a8ff']):
            d.arc([cx - r0 + i * 3, cy - r0 + i * 3, cx + r0 - i * 3, cy + r0 - i * 3], 180, 360, fill=hexc(c), width=3)
    s.obj(rainbow, ink=None)
    cloud(s, *s.P((0.25, 0.21), (0.2, 0.14)), 0.9, '#ffffff', '#ffd6ea'); cloud(s, *s.P((0.72, 0.3), (0.78, 0.2)), 0.8, '#ffffff', '#ffd6ea')
    def castle(d, _):
        x, b = s.P((0.5, 0.6), (0.5, 0.56)); w = s.n(26)
        rect(d, x - w // 2, b - s.n(22), x + w // 2, b, '#ffe0ef')
        for k in range(x - w // 2, x + w // 2, 4):
            rect(d, k, b - s.n(24), k + 1, b - s.n(22), '#ffe0ef')
        for tx in (x - w // 2 - 2, x + w // 2 - 4):
            rect(d, tx, b - s.n(30), tx + s.n(6), b, '#ffc6e0'); d.polygon([(tx - 1, b - s.n(30)), (tx + s.n(3), b - s.n(38)), (tx + s.n(6) + 1, b - s.n(30))], fill=hexc('#b69cff'))
        rect(d, x - 3, b - s.n(10), x + 3, b, '#c98a5a'); ell(d, x, b - s.n(10), 3, 2, '#c98a5a')
        rect(d, x - s.n(8), b - s.n(18), x - s.n(5), b - s.n(15), '#8fd8ff'); rect(d, x + s.n(5), b - s.n(18), x + s.n(8), b - s.n(15), '#8fd8ff')
        d.line([(x, b - s.n(38)), (x, b - s.n(26))], fill=hexc(INK)); d.polygon([(x, b - s.n(38)), (x + s.n(6), b - s.n(35)), (x, b - s.n(32))], fill=hexc('#ff6b8a'))
    s.obj(castle)
    hills(s, int(H * 0.6), ['#c9f0e0', '#a8e6cf', '#ffd3b6'], bumps=2 if s.port else 4, light=['#e2fbf0', '#c9f0e0', '#ffe6d6'])
    def choco(d, _):
        y = int(H * (0.78 if s.port else 0.8))
        pts = [(x, y + int(math.sin(x / 10) * 2)) for x in range(W)]
        for x, yy in pts:
            d.line([(x, yy), (x, yy + s.n(6))], fill=hexc('#8a5a3a'))
        for x, yy in pts[::7]:
            d.point([(x, yy + 2)], fill=hexc('#b07a52'))
    s.obj(choco)
    def sprinkles(d, _):
        for _ in range(70):
            x = s.rnd.randrange(W); y = s.rnd.randrange(int(H * 0.86), H)
            d.point([(x, y), (x + 1, y)], fill=hexc(s.rnd.choice(['#ff6b8a', '#6ab7ff', '#ffd93b', '#9b7bd8', '#7ee0a0'])))
    s.obj(sprinkles, ink=None)
    def donut(d, _):
        x, b = s.P((0.86, 0.97), (0.46, 0.97))
        ell(d, x, b - 4, s.n(7), s.n(4), '#e0a868'); ell(d, x, b - 5, s.n(6), s.n(3), '#ff8fb1'); ell(d, x, b - 5, 2, 1, '#e0a868')
        d.point([(x - 3, b - 6), (x + 2, b - 7), (x + 4, b - 5)], fill=hexc('#ffffff'))
    s.obj(donut)
    if s.port:
        candy_cane(s, int(W * 0.06), int(H * 0.84), s.n(34)); lollipop(s, int(W * 0.9), int(H * 0.82))
        cupcake(s, int(W * 0.28), int(H * 0.97)); cupcake(s, int(W * 0.64), int(H * 0.98))
    else:
        candy_cane(s, int(W * 0.04), int(H * 0.88), s.n(36)); lollipop(s, int(W * 0.18), int(H * 0.86), s.n(8), '#8fd8ff')
        lollipop(s, int(W * 0.82), int(H * 0.86)); candy_cane(s, int(W * 0.94), int(H * 0.88), s.n(30))
        cupcake(s, int(W * 0.3), int(H * 0.97)); cupcake(s, int(W * 0.64), int(H * 0.97))
    sparkles(s, 20, 0, int(H * 0.5), ('#ffffff', '#fff4a3'))


SCENES = {
    'cozy_room': scene_cozy_room,
    'sunshine_grassland': scene_sunshine_grassland,
    'sunny_park': scene_sunny_park,
    'misty_forest': scene_misty_forest,
    'breeze_morning': scene_breeze_morning,
    'afternoon_tea': scene_afternoon_tea,
    'cherry_park': scene_cherry_park,
    'bamboo_grove': scene_bamboo_grove,
    'rainy_street': scene_rainy_street,
    'autumn_leaves': scene_autumn_leaves,
    'starry_night': scene_starry_night,
    'candy_land': scene_candy_land,
}

if __name__ == '__main__':
    names = sys.argv[1:] or list(SCENES)
    for name in names:
        for mode, (W, H) in SIZES.items():
            s = Scene(W, H, mode, seed=100 + list(SCENES).index(name))
            SCENES[name](s)
            s.save(os.path.join(OUT, f'{name}_{mode}.png'))
    print('wrote', len(names) * 2, 'images to', OUT)
