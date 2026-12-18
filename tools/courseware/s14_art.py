"""Original pixel illustrations for the S14 classroom deck, rendered offline."""
from collections import defaultdict
from random import Random

# Pixel icons share one palette with the isometric landscape.
COLORS = dict(zip('kindswyeoruvabtlgqhpmfc', (
    '15302e','24434b','394b6d','728580','bcdbda','fffef2','ffde54','ffab2e',
    'e57034','cd4434','823731','45d0ce','98eddb','2780a9','4b8899','bedf47',
    '69bd45','32855a','135b49','b67140','895032','6b402a','f99a84')))
ICONS = {
 'grass': """
....llllllll....
..llggggggggll..
.lgggllgggqlggl.
klgggggggggggqhk
kqgglgggggqqqhhk
kmgqqggqgqqhphhk
kmmppmggqqppphfk
kmmpmpmqphpppffk
kpommppmppfpfpfk
kpmmpmmpfppppffk
kmmmpmppppfpfffk
.kpmmpmppfffffk.
..kkppmppfffkk..
....kkppffkk....
......kkkk......
""",
 'flag': """
..kk............
.kwwk...........
..kkrrrrrk......
..kkyyorrrkkk...
..kkyroorrrrrk..
..kkroorrrruuk..
..kkrrrruuuk....
..kkkkkuuuuk....
..kk...kkkk.....
..kk............
..kk............
..kk............
.kmmk...........
kmmmmk..........
kkkkkkk.........
""",
 'gem': """
....kkkkkkkk....
...kwwwwwvaak...
..kwvaaaavaabk..
.kwaakvvvkaabbk.
kvvvkaaaavkaabbk
kkkkkkkkkkkkkkkk
.kbvkavvvvkvabk.
..kbvkavvkvabk..
...kbvkavkabk...
....kbkavkbk....
.....kbvvbk.....
......kbbk......
.......kk.......
""",
 'sprout': """
...........kkkk.
.........kkllgk.
........klgggqk.
.kkkk..klggqqk..
.kllgkkkggqhk...
.kggggkkqhk.....
..kqqqqkk.......
...kkhhkk.......
......kkk.......
......kkk.......
....kkllgkk.....
..kkllllgggkk...
.kggggggqqqqhk..
.kmggqggqmpppk..
..kkkkkkkkkkk...
""",
 'box': """
.......kk.......
.....kkwwkk.....
...kkwwaavvkk...
.kkwaavvvvvaakk.
kkaaavvvvaaabbkk
kvkkavvaaabbkkbk
kvvvkkvaabkkbbbk
kvvavvkkkkbbbbtk
kvvvvvvkkbbbbtbk
kvavvvvkkbtbbttk
.kvavvvkkbbtttk.
..kkvvvkkbttkk..
....kkvkkbkk....
......kkkk......
""",
 'robot': """
......kkk.......
......kyk.......
...kkkkkkkkkk...
..kwwwwwwwwwsk..
.kwwkkkkkkkksk..
.kwkinnnnnnikk..
kkwkiaaniiaaikkk
kvwkiaaniaaaikvk
kvwkinniinnnikvk
kkwkkkkkkkkkkokk
.kwwwwwwwwwwsk..
..ksssssssskk...
...kkkkkkkkk....
....knk..knk....
""",
 'game': """
...kkkkkkkkkkkkk...
..klllllllllllgqk..
.kllggggggggggggqk.
.klggkkgggggggkoqk.
klgggkkgggggyggggqk
klgkkkkkkggggggrgqk
klgggkkggggggggggqk
kggggkkgqkkkqgggqqk
kgggggqqk...kggqqqk
kgggqqqk.....kqqqqk
kggqqqk.......kqqqk
.kkkkk.........kkk.
""",
 'calendar': """
....kk......kk....
...kssk....kssk...
.kkksskikkkksskkk.
koorrrorrrroorrrrk
koorrrrrrrrrrrrruk
kwwwwwwwwwwwwwwwsk
kwsswwsswwsswwwqsk
kwwwwwwwwwwwwwqgsk
kwsswwsswwwwwqggsk
kwwwwwwwwqwwqggwsk
kwsswwsswqkqggwwsk
kwwwwwwwwggggwwwsk
kwsswwsswwggwwwssk
kwwwwwwwwwwwwwwssk
kssssssssssssssssk
.kkkkkkkkkkkkkkkk.
""",
 'star': """
......kk......
.....kyyk.....
.....kyyk.....
....kywwyk....
kkkkkywwykkkkk
kyyyyyyyyyyyek
.kyyyyyyyyyeek
..kyyyyyyeekk.
...kyyyyyeek..
..kyyyeeyeek..
..kyyekkyeek..
..kyek..kekk..
..kk......kk..
""",
 'chest': """
..kkkkkkkkkkkkkk..
.koyyyyyyyyyyyyok.
koemmmmmmmmpmomopk
kemopmmmpmmmmomppk
kemmpmmmmmpmmomppk
kkkkkkkssskkkkkkkk
kyyyyekswskyyyyyek
kmmpmmkskskmppompk
kmmpmmkssskmpmopfk
kempmmkkkkkmmpopfk
kemmpmmmmmpmmpopfk
kmppppppppppppppfk
.kkkkkkkkkkkkkkkk.
""",
 'heart': """
..kkk....kkk..
.krrrk..krrrk.
krwccrkkrrrrrk
krwcrrrrrrrrrk
krrrrrrrrrrrrk
krrrrrrrrrrruk
.krrrrrrrrruk.
..krrrrrrruk..
...krrrrruk...
....krrruk....
.....kruk.....
......kk......
""",
}


def portrait(person):
    """A tiny original face for each member of the sample team."""
    key = ('小林', '小安', '小周', '小陈').index(person)
    hair, skin, shirt = (
        ('273440','ffca88','2e9780'), ('914831','ffe1b9','db6838'),
        ('482f30','d89569','4489c1'), ('242236','fbbe8f','9277c8'))[key]
    shapes = (
        ('..hhhhhh..','.hhhhhhhh.','.hhhhshhh.','.hhssssh..'),
        ('..hhhhhh..','.hhhhhhhh.','hhshhshhhh','hhsssssshh'),
        ('..hhhhhh..','.hhhhhhhh.','.hshssssh.','.hssssssh.'),
        ('....hh....','..hhhhhh..','.hhhhhhhh.','.hhshsshh.'),
    )[key] + ('.hskssksh.', '.hskssksh.', '..ssssss..',
              '...srrs...', '..ttsstt..', '.tttttttt.')
    palette = dict(h=hair, s=skin, t=shirt, k='172f34', r='ab573f')
    pixels = ''.join(f'<path fill="#{palette[c]}" d="M{x} {y}h1v1h-1z"/>'
                     for y,row in enumerate(shapes) for x,c in enumerate(row) if c!='.')
    return f'<svg class="px portrait" aria-hidden="true" viewBox="0 0 10 10" shape-rendering="crispEdges">{pixels}</svg>'


def icon_defs():
    symbols = []
    for name, data in ICONS.items():
        rows = data.strip().splitlines()
        groups = defaultdict(str)
        for y, row in enumerate(rows):
            for x, color in enumerate(row):
                if color != '.':
                    groups[color] += f'M{x} {y}h1v1h-1z'
        paths = ''.join(f'<path fill="#{COLORS[c]}" d="{d}"/>' for c, d in groups.items())
        symbols.append(f'<symbol id="px-{name}" viewBox="0 0 {max(map(len, rows))} {len(rows)}">{paths}</symbol>')
    return '<svg aria-hidden="true" style="position:absolute;width:0;height:0"><defs>' + ''.join(symbols) + '</defs></svg>'


def icon(name):
    return f'<svg class="px px-{name}" aria-hidden="true" shape-rendering="crispEdges"><use href="#px-{name}"/></svg>'


def landscape(scene):
    """A small voxel landscape. Each block is painted from back to front."""
    rng = Random(14)
    body = []
    add = body.append

    def rect(x, y, w, h, color, extra=''):
        add(f'<path fill="#{color}" d="M{x} {y}h{w}v{h}h-{w}z" {extra}/>')

    def poly(points, color):
        add(f'<polygon fill="#{color}" points="' + ' '.join(f'{x},{y}' for x, y in points) + '"/>')

    def glint(x, y, s, col='fffef2'):
        rect(x, y - s, s, 3*s, col)
        rect(x - s, y, 3*s, s, col)

    def cloud(x, y, s):
        for a,b,w,h in [(0,3,16,2),(3,1,10,3),(6,0,4,1),(16,4,3,1)]:
            rect(x + a*s, y+b*s, w*s, h*s,'ffffff','opacity=".74"')

    def cube(x, y, w, h, colors, grain=False):
        top, left, right = colors
        d = w//2
        poly([(x-w,y),(x,y-d),(x+w,y),(x,y+d)], top)
        poly([(x-w,y),(x,y+d),(x,y+d+h),(x-w,y+h)], left)
        poly([(x+w,y),(x,y+d),(x,y+d+h),(x+w,y+h)], right)
        if grain:
            n = max(2,w//5)
            for _ in range(n):
                a,b=rng.randrange(1,8),rng.randrange(1,8)
                dx,dy=x+(a-b)*w//9, y-d+(a+b)*d//9
                rect(dx-2,dy-1,4,3,rng.choice([left,top,'c5ed74']))

    grass=('95da55','54aa42','348745')
    earth=('b97946','9d5b39','693b33')
    stone=('dbe1ce','899b8e','526770')
    wood=('ffce79','bd713d','874537')
    leaves=('81d451','48b856','168456')
    deep=('4fba62','228855','175f49')
    water=('5ddeea','28addc','2484c3')
    def tile(x,y,w=24,h=43,wet=False):
        cube(x,y+11,w,h,earth)
        for side in (-1,1):
            for j in range(5):
                a = rng.randint(1,w//5-1)*4
                b = rng.randrange(14,h,4)
                rect(x+side*a-2,y+w//2-a//2+b,5,4,rng.choice(['814734','af693d'] if side<0 else ['89503e','542f32']))
        cube(x,y,w,13,water if wet else grass,not wet)
        if not wet:
            for z in (-1,1):
                a=rng.randrange(4,w-4,4)
                rect(x+z*a,y+w//2-a//2+11,5,6,grass[1 if z<0 else 2])

    def flag(x,y,s=1):
        rect(x-3*s,y-98*s,6*s,99*s,'623932')
        rect(x-5*s,y-102*s,10*s,10*s,'ffe260')
        for dx,dy,w,h,c in [(3,90,39,29,'ff6942'),(33,84,31,26,'e23c2c'),(33,64,11,8,'b63626'),(3,90,8,29,'ff9c51')]:
            rect(x+dx*s,y-dy*s,w*s,h*s,c)
        glint(x+21*s,y-79*s,5*s)

    def tree(x,y,w):
        cube(x,y-70,12,71,wood)
        cube(x,y-86,w,33,deep,True)
        cube(x-4,y-114,w-6,29,leaves,True)
        cube(x+5,y-130,w//2,20,('afe151','7bc538','38a649'),True)
        cube(x-w+10,y-92,18,21,leaves,True)
        cube(x+17,y-74,16,18,deep,True)

    def flower(x,y,c):
        rect(x-1,y-10,3,11,'358737')
        rect(x-5,y-6,6,3,'52a133')
        rect(x-4,y-14,9,7,c)
        rect(x-1,y-14,3,4,'f9ea67')

    def console(x,y):
        # A small white computer with a luminous pixel cursor.
        rect(x-22,y-4,50,8,'33745a')
        rect(x-20,y-15,36,12,'415c60')
        rect(x-34,y-66,67,54,'284848')
        rect(x-31,y-63,60,47,'a0d3c5')
        rect(x-34,y-66,59,43,'fffdee')
        rect(x-28,y-60,48,31,'162d37')
        for a,b in [(0,1),(1,2),(0,3),(3,3),(4,3),(5,3)]:
            rect(x-23+5*a,y-58+5*b,5,5,'71f8a8')
        rect(x-28,y-23,12,5,'ffac48')
        rect(x-34,y-8,55,9,'dcf3ea')
        for a in range(6):
            rect(x-30+8*a,y-7,6,4,'4a696b')

    if scene == 'home':
        cloud(39,113,7)
        cloud(375,43,6)
        cloud(454,165,8)
        rect(481,78,80,80,'ffefad')
        rect(490,87,62,62,'ffdc5e')
        # Two small satellites and a suspended staircase frame the main island.
        for x,y in [(98,238),(528,360)]:
            for a,b in [(0,0),(1,0),(0,1),(1,1)]:
                tile(x+(a-b)*18,y+(a+b)*9,18,20)
            flower(x,y+13,'ff7245')
            flower(x+15,y+5,'ffffff')
        for i in range(3):
            cube(104+i*43,255+i*13,19,9,stone)
        for i in range(3):
            cube(451+i*26,308+i*15,17,11,wood)
        for d in range(15):
            for i in range(8):
                j=d-i
                if not 0 <= j < 8 or (i,j) in {(0,0),(0,7),(7,0),(7,7)}:
                    continue
                x,y=314+(i-j)*26,176+d*13
                h=rng.randrange(44,100,12)
                tile(x,y,26,h,i==5 and j>=3)
                if d<4:
                    cube(x,y-26,26,27,grass,True)
        for x,y in [(180,313),(228,358),(391,346),(440,313),(292,405),(337,402)]:
            cube(x,y,17,45,earth if y<350 else stone)
        # Cascade over the near edge.
        for i in range(10):
            x=236+5*i
            y=332+13+(i*5)//2
            rect(x,y,6,132+rng.randrange(-8,16),rng.choice(['2cb7da','6be0ea','26a6da','4fd4ed']))
            rect(x,y+rng.randrange(14,103),4,14,'b3fbfe')
        for i in range(24):
            rect(228+rng.randrange(62),477+rng.randrange(24),rng.randrange(4,12),rng.randrange(3,8),'d4ffff')
        for x,y in [(316,252),(288,266),(262,279),(235,292)]:
            cube(x,y,22,4,wood)
        tree(262,205,51)
        tree(331,173,41)
        cube(400,204,31,28,stone)
        flag(402,203)
        console(308,303)
        for x,y,c in [(169,257,'ffffff'),(197,276,'ffe361'),(237,228,'f05740'),(348,230,'f25332'),(421,294,'ffffff'),(455,277,'ffdf45'),(324,345,'ff6347'),(299,348,'fff8ea'),(367,318,'ffce38')]:
            flower(x,y,c)
        for x,y in [(478,214),(129,325),(210,129),(488,405),(172,175),(388,52),(561,273),(365,460)]:
            glint(x,y,6)
        cloud(62,419,6)
        cloud(402,445,7)
        dims='0 0 620 530'
    elif scene=='bridge':
        for x,y in [(195,65),(575,65),(955,65)]:
            for a,b in [(0,0),(0,1),(1,0),(1,1)]:
                tile(x+(a-b)*40,y+(a+b)*20,40,25)
        for start in (246,626):
            for i in range(10):
                x=start+31*i
                y=88+int((4.5-abs(4.5-i))*3)
                cube(x,y,25,13,wood)
                rect(x-3,y-17,5,18,'7b4735')
                rect(x-5,y-20,9,5,'fff1b2')
        console(195,90)
        cube(552,62,22,24,wood)
        cube(593,68,22,24,wood)
        cube(574,33,22,24,stone)
        flag(949,90,.82)
        for x,y in [(140,73),(224,106),(612,99),(918,101),(991,80)]:
            flower(x,y,'fc612a')
        dims='0 0 1152 175'
    return (f'<svg class="world world-{scene}" viewBox="{dims}" aria-hidden="true" '
            'shape-rendering="crispEdges">' + ''.join(body) + '</svg>')
