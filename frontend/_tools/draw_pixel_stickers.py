# 🐰 像素海兔貼圖：用 32×32 格一格一格畫出來（不是把原本的貼圖打馬賽克），存成 SVG，放大縮小都清楚
#   輸出：images/stickers/px*.svg（跟原本的貼圖放在一起，貼圖代碼一樣是 [[sticker:id]]）
#   新增或修改貼圖：改下面的 STICKERS，然後在 frontend/ 執行 python _tools/draw_pixel_stickers.py
#   清單也要加到 index.js 和 slug_game.js 的 STICKERS（PIXEL_STICKERS）
import os

FE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(FE, 'images', 'stickers')
N = 32

# 顏色（跟遊戲裡預設的白色海兔一樣）
C = {
    'o': '#3f2a2a',   # 外框、耳朵、尾巴、斑點
    'w': '#ffffff',   # 身體
    's': '#e6ecf2',   # 身體下半的陰影
    'p': '#fca5a5',   # 腮紅
    'k': '#2b1d1d',   # 眼睛
    'h': '#ffffff',   # 眼睛亮點
    'r': '#e2504c',   # 紅（嘴、愛心、生氣）
    'R': '#ff8a8a',   # 淺紅
    'b': '#5ab4f0',   # 藍（眼淚、水）
    'B': '#2f7fc4',   # 深藍
    'y': '#ffd23f',   # 黃（星星、金幣）
    'Y': '#e0a01b',   # 深黃
    'g': '#58b368',   # 綠（海藻、勾勾）
    'G': '#2f7f45',   # 深綠
    'c': '#cfeaff',   # 淺藍（冰、玻璃）
    'v': '#9b7bd8',   # 紫（派對帽）
    'n': '#b9855a',   # 木塞
    'm': '#fff6d6',   # 紙條
    'q': '#ffe08a',   # 月亮
    'T': '#d9a46c',   # 奶茶
    'P': '#5a3620',   # 珍珠
    'L': '#dfe6ee',   # 雲、灰白
    'D': '#55606e',   # 深灰（雨雲、墨鏡）
}


class Pic:
    def __init__(self):
        self.g = [[None] * N for _ in range(N)]

    def put(self, x, y, c):
        if 0 <= x < N and 0 <= y < N and c:
            self.g[y][x] = c

    def get(self, x, y):
        return self.g[y][x] if 0 <= x < N and 0 <= y < N else None

    def sprite(self, x0, y0, rows, outline=True):
        """rows：字串陣列，'.' 是透明；outline=True 時外面描一圈深色外框"""
        cells = [(x0 + x, y0 + y, ch) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch != '.']
        if outline:
            mine = {(x, y) for x, y, _ in cells}
            for x, y, _ in cells:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    q = (x + dx, y + dy)
                    if q not in mine and self.get(*q) is None:
                        self.put(*q, 'o')
        for x, y, ch in cells:
            self.put(x, y, ch)

    def svg(self):
        rects = {}
        for y in range(N):
            x = 0
            while x < N:
                c = self.g[y][x]
                if not c:
                    x += 1
                    continue
                s = x
                while x < N and self.g[y][x] == c:
                    x += 1
                rects.setdefault(c, []).append(f'M{s} {y}h{x - s}v1h-{x - s}z')
        body = ''.join(f'<path fill="{C[c]}" d="{"".join(d)}"/>' for c, d in rects.items())
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {N} {N}" width="128" height="128" shape-rendering="crispEdges">{body}</svg>'


def sea_hare(p, dy=0, body='w', shade='s'):
    """基本的海兔：大大的橢圓身體、兩根分開的圓頭耳朵、右邊荷葉邊尾巴、斑點；dy 可以整隻上下移"""
    cx, cy, rx, ry = 14.0, 21.0 + dy, 12.6, 7.6
    shape = set()
    for y in range(N):
        for x in range(N):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                shape.add((x, y))
    top = int(cy - ry)
    # 耳朵：左右各一根，3 格寬、上面圓圓的，兩根中間空 3 格
    ears = set()
    for ex in (7, 14):
        for y in range(top - 6, top + 2):
            for x in (ex, ex + 1, ex + 2):
                if y == top - 6 and x != ex + 1:
                    continue
                ears.add((x, y))
    # 尾巴：三片荷葉邊
    tail = set()
    for bx, by, r in [(25, top + 2, 2.3), (27, top + 6, 2.3), (25.5, top + 10, 2.0)]:
        for y in range(N):
            for x in range(N):
                if (x + 0.5 - bx) ** 2 + (y + 0.5 - by) ** 2 <= r * r:
                    tail.add((x, y))
    tail -= shape
    allc = shape | ears | tail
    for x, y in allc:  # 外框
        for d1, d2 in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + d1, y + d2)
            if q not in allc:
                p.put(*q, 'o')
    for x, y in ears | tail:
        p.put(x, y, 'o')
    for x, y in shape:
        p.put(x, y, shade if y > cy + 3 else body)
    # 耳朵中間一點亮色，看得出是兩根
    for ex in (7, 14):
        p.put(ex + 1, top - 4, 'R')
    for x, y in [(5, 21), (8, 26), (13, 27), (19, 26), (23, 22), (22, 17), (5, 24)]:
        p.put(x, y + dy, 'o')
    return int(cy)


def eyes(p, y, kind='normal'):
    for ex in (9, 17):
        if kind == 'normal':
            p.sprite(ex, y - 1, ['kk', 'kk', 'kk'], outline=False)
            p.put(ex, y - 1, 'h')
        elif kind == 'happy':      # ^ ^
            p.sprite(ex - 1, y, ['.k.', 'k.k', 'k.k'][:2] if False else ['.kk.', 'k..k'], outline=False)
        elif kind == 'closed':     # 彎彎的閉眼
            p.sprite(ex - 1, y, ['k..k', '.kk.'], outline=False)
        elif kind == 'big':        # 嚇到的大眼
            p.sprite(ex - 1, y - 2, ['.kk.', 'khkk', 'kkkk', '.kk.'], outline=False)
        elif kind == 'heart':
            p.sprite(ex - 1, y - 1, ['rr.rr'[:4] if False else 'r.r', 'rrr', '.r.'], outline=False)
        elif kind == 'angry':      # 斜斜的眉毛＋眼睛
            brow = ['kk..', '..kk'] if ex == 9 else ['..kk', 'kk..']
            p.sprite(ex - 1, y - 3, brow, outline=False)
            p.sprite(ex, y, ['kk', 'kk'], outline=False)
        elif kind == 'sad':
            brow = ['..kk', 'kk..'] if ex == 9 else ['kk..', '..kk']
            p.sprite(ex - 1, y - 3, brow, outline=False)
            p.sprite(ex, y - 1, ['kk', 'kk', 'kk'], outline=False)
            p.put(ex, y - 1, 'h')


def blush(p, y, big=False):
    for bx in (5, 20):
        p.sprite(bx, y, ['ppp', 'ppp'] if big else ['ppp'], outline=False)


def mouth(p, y, kind='smile'):
    m = {
        'smile': ['k...k', '.kkk.'],
        'open': ['.kkk.', 'krrrk', '.kkk.'],
        'o': ['.kk.', 'k..k', '.kk.'],
        'flat': ['kkkk'],
        'frown': ['.kkk.', 'k...k'],
        'wavy': ['k.k.k', '.k.k.'],
    }[kind]
    w = len(m[0])
    p.sprite(13 - w // 2 + (1 if w % 2 == 0 else 0), y, m, outline=False)


def face(p, cy, e='normal', mo='smile', bl=True, big_blush=False):
    eyes(p, cy - 2, e)
    if bl:
        blush(p, cy, big_blush)
    mouth(p, cy, mo)


HEART = ['.r.r.', 'rrrrr', 'rrrrr', '.rrr.', '..r..']
STAR = ['..y..', '.yyy.', 'yyyyy', '.yyy.', '.y.y.']
SPARK = ['.y.', 'yyy', '.y.']
DROP = ['.b.', 'bbb', 'bbb', '.b.']


def st_happy():
    p = Pic(); cy = sea_hare(p, -1); face(p, cy, 'happy', 'open')
    p.sprite(2, 4, SPARK); p.sprite(26, 3, SPARK); p.sprite(20, 6, ['y'])
    return p


def st_love():
    p = Pic(); cy = sea_hare(p); face(p, cy, 'heart', 'smile', big_blush=True)
    p.sprite(22, 2, HEART); p.sprite(17, 5, ['r.r', 'rrr', '.r.'])
    return p


def st_cry():
    p = Pic(); cy = sea_hare(p); face(p, cy, 'closed', 'wavy', bl=False)
    for tx in (8, 19):  # 兩條眼淚往下流
        for k in range(5):
            p.put(tx, cy - 1 + k, 'b')
    p.sprite(2, 10, DROP); p.sprite(28, 9, ['.b.', 'bbb', '.b.'])
    return p


def st_angry():
    p = Pic(); cy = sea_hare(p, body='w'); face(p, cy, 'angry', 'frown', bl=False)
    p.sprite(1, 2, ['r.r.', '.rr.', '.rr.', 'r..r'])  # 生氣記號
    p.sprite(22, 2, ['.c..c', 'c..c.', '.c..c'], outline=False)  # 頭上冒煙
    for x, y in [(5, cy), (6, cy), (21, cy), (22, cy)]:
        p.put(x, y, 'R')
    return p


def st_shock():
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'big', 'o', bl=False)
    p.sprite(25, 1, ['yy', 'yy', 'yy', 'yy', '..', 'yy'])  # 驚嘆號
    p.sprite(2, 6, ['.b.', 'bbb'], outline=False)
    return p


def st_sleep():
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'closed', 'flat')
    p.sprite(20, 2, ['BBBB', '..B.', '.B..', 'BBBB'], outline=False)
    p.sprite(26, 0, ['BBB', '.B.', 'BBB'], outline=False)
    p.sprite(16, 7, ['BB', 'BB'], outline=False)
    return p


def st_think():
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'normal', 'flat')
    p.sprite(21, 1, ['.mmmmm.', 'mmBBBmm', 'mmmmBmm', 'mmmBBmm', 'mmmBmmm', 'mmmmmmm', 'mmmBmmm', '.mmmmm.'])
    p.sprite(19, 10, ['m'], outline=True)
    return p


def st_ok():
    p = Pic(); cy = sea_hare(p); face(p, cy, 'happy', 'smile')
    p.sprite(21, 1, ['......g', '.....gg', 'g...gg.', 'gg.gg..', '.ggg...', '..g....'])
    return p


def st_shy():
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'happy', 'wavy', big_blush=True)
    p.sprite(3, 3, ['r.r', 'rrr', '.r.']); p.sprite(23, 5, ['R.R', 'RRR', '.R.'])
    p.sprite(24, 13, ['b', 'b'], outline=False)
    return p


def st_eat():
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'happy', 'open', bl=True)
    # 嘴裡叼著一根海藻
    p.sprite(12, cy - 5, ['.g.', 'gG.', '.gg', '.Gg', 'gg.'])
    return p


def st_rich():
    p = Pic(); cy = sea_hare(p, -1); face(p, cy, 'happy', 'open')
    for x0 in (1, 23):
        p.sprite(x0, 26, ['.yyyy.', 'yYYYYy', '.yyyy.'])
    p.sprite(3, 3, ['.yyy.', 'yyYyy', 'yYyYy', 'yyYyy', '.yyy.'])
    p.sprite(24, 4, SPARK)
    return p


def st_hot():
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'closed', 'open', big_blush=True)
    p.sprite(1, 1, ['y.y.y', '.yyy.', 'yyyyy', '.yyy.', 'y.y.y'])
    p.sprite(24, 9, DROP)
    return p


def st_cold():
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'sad', 'wavy', bl=False)
    # 藍色圍巾
    for x in range(4, 25):
        if p.get(x, cy + 2) in ('w', 's'):
            p.put(x, cy + 2, 'B' if x % 2 else 'b')
    p.sprite(19, cy + 3, ['bB', 'Bb'], outline=False)
    p.sprite(2, 3, ['c.c.c', '.ccc.', 'ccccc', '.ccc.', 'c.c.c'])
    p.sprite(25, 6, ['.c.', 'ccc', '.c.'])
    return p


def st_party():
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'happy', 'open')
    p.sprite(8, 0, ['...y...', '...v...', '..vyv..', '..yvy..', '.vyvyv.'])  # 派對帽
    for x, y, c in [(2, 4, 'r'), (5, 9, 'y'), (25, 2, 'b'), (28, 8, 'g'), (22, 6, 'r'), (3, 14, 'v')]:
        p.sprite(x, y, [c + c], outline=False)
    return p


def st_bottle():
    p = Pic(); cy = sea_hare(p, 2); face(p, cy, 'normal', 'smile')
    # 抱著一個漂流瓶（瓶身、木塞、裡面的紙條）
    p.sprite(20, 1, ['..nn..', '..nn..', '.cccc.', 'cccccc', 'cmmmcc', 'cmmmmc', 'ccmmmc', 'cccccc', '.cccc.'])
    return p


def st_night():
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'closed', 'smile')
    p.sprite(22, 1, ['..qqq', '.qq..', 'qq...', 'qq...', '.qq..', '..qqq'])
    p.sprite(3, 2, ['.y.', 'yyy', '.y.']); p.sprite(16, 5, ['y'])
    return p


# ---------- 第二批 ----------
def eye_at(p, ex, y, rows):
    p.sprite(ex, y, rows, outline=False)


def st_lol():      # 笑到流淚
    p = Pic(); cy = sea_hare(p, -1)
    eyes(p, cy - 2, 'closed'); blush(p, cy); mouth(p, cy, 'open')
    for tx in (6, 22):
        p.sprite(tx, cy - 2, ['b.', 'bb', '.b'], outline=False)
    p.sprite(1, 6, ['.b.', 'bbb', '.b.']); p.sprite(27, 5, ['.b.', 'bbb', '.b.'])
    return p


def st_wink():     # 眨眼
    p = Pic(); cy = sea_hare(p)
    eye_at(p, 9, cy - 3, ['kk', 'kk', 'kk']); p.put(9, cy - 3, 'h')
    eye_at(p, 16, cy - 2, ['.kk.', 'k..k'])
    blush(p, cy); mouth(p, cy, 'smile')
    p.sprite(24, 3, STAR)
    return p


def st_kiss():     # 親親
    p = Pic(); cy = sea_hare(p)
    eyes(p, cy - 2, 'closed'); blush(p, cy, big=True)
    p.sprite(13, cy, ['rr', 'r.', 'rr'], outline=False)
    p.sprite(19, 3, HEART); p.sprite(25, 9, ['r.r', 'rrr', '.r.'])
    return p


def st_please():   # 拜託（水汪汪大眼）
    p = Pic(); cy = sea_hare(p, 1)
    for ex in (8, 16):
        eye_at(p, ex, cy - 4, ['.kkk.', 'khkkk', 'kkkhk', '.kkk.'])
    blush(p, cy); mouth(p, cy + 1, 'frown')
    p.sprite(2, 4, SPARK); p.sprite(25, 3, SPARK)
    return p


def st_hmph():     # 哼（嘟嘴、鼻子噴氣）
    p = Pic(); cy = sea_hare(p)
    for ex in (9, 17):
        eye_at(p, ex - 1, cy - 2, ['kkk'])
    blush(p, cy)
    p.sprite(13, cy, ['.k', 'k.', '.k'], outline=False)
    p.sprite(1, 7, ['.LL', 'LLL', 'LL.'])
    p.sprite(4, 4, ['L'], outline=False)
    return p


def st_dizzy():    # 頭暈（漩渦眼）
    p = Pic(); cy = sea_hare(p, 1)
    for ex in (8, 16):
        eye_at(p, ex - 1, cy - 4, ['kkkkk', 'k...k', 'k.k.k', 'k.kkk', 'k....'])
    mouth(p, cy + 1, 'wavy')
    p.sprite(3, 3, ['y.y', '.y.', 'y.y'], outline=False); p.sprite(24, 2, SPARK)
    p.sprite(13, 3, ['y'], outline=False)
    return p


def st_sick():     # 生病（口罩＋溫度計）
    p = Pic(); cy = sea_hare(p, 1)
    eyes(p, cy - 2, 'sad')
    for y in range(cy - 1, cy + 3):
        for x in range(8, 20):
            p.put(x, y, 'c')
    p.put(7, cy, 'o'); p.put(20, cy, 'o')
    p.sprite(23, 1, ['.L.', '.L.', '.L.', '.r.', 'rrr', '.r.'])
    return p


def st_ghost():    # 靈魂出竅
    p = Pic(); cy = sea_hare(p, 3)
    eye_at(p, 8, cy - 3, ['k.k', '.k.', 'k.k']); eye_at(p, 16, cy - 3, ['k.k', '.k.', 'k.k'])
    mouth(p, cy, 'o')
    p.sprite(18, 1, ['.LLLL.', 'LLLLLL', 'LkLLkL', 'LLLLLL', 'LLLLLL', 'L.LL.L'])
    return p


def st_idea():     # 想到了（燈泡）
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'big', 'open', bl=True)
    p.sprite(21, 1, ['.yyy.', 'yyyyy', 'yyhyy', 'yyyyy', '.yyy.', '.LLL.', '.LLL.'])
    p.sprite(18, 2, ['y'], outline=False); p.sprite(28, 2, ['y'], outline=False)
    return p


def st_no():       # 不要（大叉叉）
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'angry', 'flat', bl=False)
    p.sprite(21, 1, ['rr...rr', '.rr.rr.', '..rrr..', '.rr.rr.', 'rr...rr'])
    return p


def st_sing():     # 唱歌（音符）
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'closed', 'o')
    p.sprite(20, 1, ['..vv', '..vv', '..v.', '..v.', 'vvv.', 'vvv.'])
    p.sprite(26, 5, ['.B', '.B', 'BB', 'BB'])
    p.sprite(2, 5, ['.v', 'vv'])
    return p


def st_gift():     # 送你（禮物盒）
    p = Pic(); cy = sea_hare(p, 2); face(p, cy, 'happy', 'smile')
    p.sprite(20, 1, ['.y..y.', '..yy..', 'rryyrr', 'rryyrr', 'yyyyyy', 'rryyrr', 'rryyrr'])
    p.sprite(3, 3, SPARK)
    return p


def st_boba():     # 珍奶
    p = Pic(); cy = sea_hare(p, 2); face(p, cy, 'happy', 'smile')
    p.sprite(22, 1, ['..k.', '..k.', 'cccc', 'TTTT', 'TTTT', 'TPTP', 'PTPT', 'TTTT'])
    return p


def st_cool():     # 戴墨鏡
    p = Pic(); cy = sea_hare(p)
    p.sprite(6, cy - 4, ['kkkkkk.kkkkkk', 'kDDDDkkkDDDDk', 'kDhDDk.kDhDDk', '.kkkk...kkkk.'], outline=False)
    blush(p, cy); mouth(p, cy + 1, 'smile')
    p.sprite(24, 3, SPARK)
    return p


def st_sweat():    # 尷尬（冒汗）
    p = Pic(); cy = sea_hare(p, 1); face(p, cy, 'normal', 'wavy', bl=False)
    p.sprite(23, 6, ['.b.', 'bbb', 'bbb', '.b.'])
    p.sprite(3, 9, ['.b', 'bb'])
    for x in (6, 8, 18, 20):   # 額頭上的斜線
        p.put(x, cy - 5, 'B')
    return p


def st_rain():     # 下雨天（頭上一朵烏雲）
    p = Pic(); cy = sea_hare(p, 3); face(p, cy, 'sad', 'frown', bl=False)
    p.sprite(6, 1, ['...DDD....', '.DDDDDDD..', 'DDDDDDDDDD', '.DDDDDDDD.'])
    for x, y in [(7, 7), (10, 8), (13, 7), (16, 8)]:
        p.sprite(x, y, ['b', 'b'], outline=False)
    return p


STICKERS = {
    'pxhappy': st_happy, 'pxlove': st_love, 'pxcry': st_cry, 'pxangry': st_angry,
    'pxshock': st_shock, 'pxsleep': st_sleep, 'pxthink': st_think, 'pxok': st_ok,
    'pxshy': st_shy, 'pxeat': st_eat, 'pxrich': st_rich, 'pxhot': st_hot,
    'pxcold': st_cold, 'pxparty': st_party, 'pxbottle': st_bottle, 'pxnight': st_night,
    'pxlol': st_lol, 'pxwink': st_wink, 'pxkiss': st_kiss, 'pxplease': st_please,
    'pxhmph': st_hmph, 'pxdizzy': st_dizzy, 'pxsick': st_sick, 'pxghost': st_ghost,
    'pxidea': st_idea, 'pxno': st_no, 'pxsing': st_sing, 'pxgift': st_gift,
    'pxboba': st_boba, 'pxcool': st_cool, 'pxsweat': st_sweat, 'pxrain': st_rain,
}

if __name__ == '__main__':
    for name, fn in STICKERS.items():
        path = os.path.join(OUT, name + '.svg')
        with open(path, 'w', encoding='utf8') as f:
            f.write(fn().svg())
    print('wrote', len(STICKERS), 'stickers to', OUT)
