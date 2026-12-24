"""车站前的市街。共享静态布景，中央留给表演，正后方略偏右是一条通向远楼的街。"""
from math import pi


def district(s):
    frame, iron = "263747", "metal:354652"
    bone, lintel = "F5E9CC", "CCB795"
    blue = ("glass:294666", "glass:577F9D", "glass:75B4CE", "glass:99D3E2")
    tiles = ("stone:E2D9BE", "stone:DED5BF", "stone:E5DCC6", "stone:D5CCB7")
    lamp = "glow:FFDB87"

    def box(p, size, color, bevel=0, r=(0,0,0)):
        s.box(None, p, size, color, bevel, r)

    # 中心广场。错开半块，外缘裁齐，砖缝露出同色系暗底。
    box((0,0,-.68), (280,280,.72), "536173")
    box((0,-1.2,-.22), (28.8,34.4,.39), "stone:988E7F")
    for row in range(28):
        for col in range(12 + row%2):
            x = -13.8 + (col-.5*(row%2))*2.30
            l, r = max(-13.8,x), min(13.8,x+2.30)
            shade = tiles[(col*7 + row*11 + row*col*5)%13 % 4]
            box(((l+r)/2, -17.4+1.20*row, -.055), (r-l-.024,1.177,.11), shade)
    for d in (-1,1):
        box((d*14.10,-1.20,-.123), (.58,34.38,.242), lintel)
        box((0,-1.20+d*16.99,-.123), (27.6,.38,.242), lintel)
        # 斑马线、侧街及对面的路缘。
        for j in range(9):
            box((d*(14.96+.561*j),-.65,-.312), (.315,3.65,.013), bone)
        for j in range(-5,5):
            if j != 0:
                box((d*17.38, j*4.25,-.313), (.093,2.02,.012), lintel)
        box((d*27,-.75,-.153),(14,44.5,.305),"stone:B5AF99")
        box((d*20.02,-.75,-.13), (.28,44.5,.28), lintel)
    for j in range(9):
        box((8.92,16.55+j*.57,-.312),(3.35,.31,.013),bone)
    for j in range(-4,5):
        if j != 2:
            box((j*4.2,19,-.312),(2.2,.09,.012),lintel)
    for x,w in [(-9,30),(20,15)]:
        box((x,36,-.159),(w,29,.316),"stone:B5AF99")
        box((x,21.52,-.13),(w,.27,.28),lintel)
    for i in range(7):
        box((9.25,24+4.1*i,-.312), (.10,2.02,.013),lintel)

    # 配色依次为墙面、檐下遮棚。正街有陶土、油绿和旧赭石色，侧巷回到蓝灰。
    shop = [
        ("C48251","cloth:2B848A"), ("458686","cloth:DA963E"),
        ("C75E48","cloth:B84642"), ("D5A456","cloth:327E98"),
        ("A54D40","cloth:287872"), ("557B89","cloth:C4513E"),
    ]

    def facade(x, y, width, floors, variant, side=0):
        """局部横向 u、朝店内 v。侧街只转坐标，让重复材质仍可合并。"""
        def wall(u,v,z,w,d,h,c,slant=0):
            pos = (x+v*side,y-u*side,z) if side else (x+u,y+v,z)
            box(pos,(w,d,h),c,r=(slant,0,-side*pi/2))

        paint, canvas = shop[variant]
        height = 4.58 + (floors-1)*3.71
        depth = 9.6
        # 不对齐的女儿墙和天台设备打破天际线。
        wall(0,depth/2,height/2,width,depth,height,paint)
        wall(0,depth/2,height+.13,width+.20,depth+.40,.33,lintel)
        wall(0,depth/2,height+.34,width+.31,depth+.54,.14,bone)
        wall(0,depth/2,height+.54,width-.24,depth-.22,.30,paint)
        wall(0,depth/2,height+.71,width-.52,depth-.52,.075,frame)
        wall(width*.23,depth*.64,height+1.24,2.40,2.15,1.04,iron)
        wall(width*.23,depth*.64,height+1.80,2.61,2.38,.16,frame)
        if variant in (1,2,5):
            wall(-width*.29,3.2,height+1.9,.065,.065,2.41,iron)
        wall(0,-.11,4.45,width,.32,.25,lintel)
        wall(0,-.16,4.60,width,.40,.095,bone)
        # 蓝玻璃与深窗洞分开，窗台向外伸出，在侧拍时能看见厚度。
        n = 4 if width>10.4 else 3
        pitch = (width-.56)/n
        ww = min(2.10, pitch*.68)
        for row in range(floors-1):
            z = 6.35 + 3.71*row
            for col in range(n):
                u = (col-(n-1)/2)*pitch
                tone = (row*5 + col*9 + variant*7 + col*row)%11
                glass = blue[(0,1,2,3,1,0,2,2,0,1,3)[tone]]
                wall(u,-.053,z,ww+.17,.152,2.98,frame)
                wall(u,-.133,z,ww,.041,2.76,glass)
                bar = lintel if variant in (1,2,3) else frame
                wall(u,-.164,z,.066,.055,2.8,bar)
                wall(u,-.166,z+.19,ww,.057,.08,bar)
                wall(u,-.159,z-1.46,ww+.31,.43,.144,lintel if variant%2 else frame)
        # 整排落地橱窗。中间一格为玻璃门。
        wall(0,-.045,1.96,width-.50,.15,3.94,frame)
        step = (width-.8)/5
        for j in range(-2,3):
            wall(j*step,-.14,1.94,step-.13,.066,3.42,blue[(j+variant)%3])
        wall(0,-.207,2.83,width-.50,.086,.11,iron)
        wall(step*.33,-.236,1.51,.082,.11,.76,lintel)
        for d in (-1,1):
            wall(d*(width/2-.19),-.11,2.2,.35,.49,4.30,paint)
        # 窗帘折边要和斜板末端接上，条纹密度与楼体大小挂钩。
        count = 13 if variant%2 == 0 else 11
        stripe = (width-.69)/count
        for j in range(count):
            u = (j-(count-1)/2)*stripe
            c = canvas if j%2==0 else bone
            wall(u,-.87,3.84,stripe,1.83,.090,c,.34)
            wall(u,-1.709,3.414,stripe,.096,.28,c)

    for args in [
        (-17.9,24.60,10.2,4,0), (-8.42,24.38,8.74,5,1),
        (.77,24.13,9.56,5,2), (17.90,24.80,10.1,4,3),
    ]:
        facade(*args)
    # 转角两面店铺。远处的纵街可从两侧立面的错位看出宽度。
    for sign, x, y, count in [(1,5.55,24.13,4),(-1,12.85,24.80,3)]:
        for j in range(count):
            for i in range(3):
                yy, z = y+1.84+2.9*i, 6.35 + 3.71*j
                box((x+sign*.075,yy,z),(.16,2.07,2.98),frame)
                box((x+sign*.160,yy,z),(.038,1.92,2.76),blue[(i+j)%3])
                box((x+sign*.194,yy,z),(.054,.061,2.82),frame)
                box((x+sign*.198,yy,z+.19),(.064,1.96,.07),frame)
    for d in (-1,1):
        for j in range(4):
            facade(d*(22.83+.17*(j%2)),16.30-10.7*j,10.63,4+(j+int(d>0))%3,
                   (j*2+(3 if d==1 else 4))%6,d)

    # 远楼用色块和窗带。窗格合为一批，避免把每扇远窗都建成六面体。
    skyline = ["83A8B1","A7C3BF","6A96A4","B0B8AA"]
    glints = ["70919D","A9CBCB","577989"]
    panes = {c:([],[]) for c in glints}
    for d in (0,-1,1):
        for i in range(-4,5):
            seed = (i+5)*17 + 7*d
            x, y = i*12, 45 + seed%7
            h = 18 + seed*7%15
            center = (d*y, x, h/2) if d else (x,y,h/2)
            box(center, (11.78,11.78,h), skyline[seed%4])
            if i%2:
                box((center[0],center[1],h+.7),(5,5,1.44),skyline[seed%4])
            for j in range(1, int((h-1.4)/3.5)+1):
                for k in range(4):
                    u, z = x+(k-1.5)*2.74, 3.5*j-.45
                    vs, fs = panes[glints[(seed+j*j+3*k+j*k)%7%3]]
                    first = len(vs)
                    for a,b in ((-.79,-1.02),(.79,-1.02),(.79,1.02),(-.79,1.02)):
                        v = y-5.925
                        vs.append((d*v,u-d*a,z+b) if d else (u+a,v,z+b))
                    fs.append(tuple(range(first,first+4)))
    for c,(vs,fs) in panes.items():
        s.mesh(None,vs,fs,c)

    # 修剪成几何形的街树。两侧花池留出中央通道和左侧站台位置。
    for d in (-1,1):
        for j,(x,y) in enumerate([(14.54,11.1),(14.54,-6.8),(16.05,21.06),(4.68,21.06)]):
            if j==3 and d<0:
                x += 2.17
            x *= d
            if j<2:
                box((x,y,-.17),(2.06,2.46,.326),lintel)
            else:
                box((x,y,-.17),(2.06,2.14,.326),lintel)
            box((x,y,.35),(1.74,1.68,.69),frame)
            box((x,y,.68),(1.82,1.78,.14),lintel)
            box((x,y,1.98),(.60,.59,2.93),"785440")
            box((x,y,4.16),(2.53,2.37,2.51),"62A543",.085)
            box((x+d*.67,y-.18,5.31),(1.79,1.75,1.96),"8AC54E",.081)
            box((x-d*.61,y-.31,3.96),(1.63,2.12,1.83),"76B448",.076)
    for x in (-13.69,13.69):
        for y in (-13.7,4.85,14.5):
            box((x,y,.30),(.64,.64,.59),iron)
            box((x,y,.68),(.417,.417,.48),frame)
            box((x,y,3.23),(.183,.183,5.07),iron)
            box((x,y,5.64),(.80,.80,.14),iron)
            box((x,y,6.24),(.666,.666,1.128),lamp)
            for a,b in [(-1,-1),(1,-1),(-1,1),(1,1)]:
                box((x+a*.32,y+b*.32,6.25),(.067,.067,1.14),iron)
            box((x,y,6.86),(.92,.92,.15),iron)
            box((x,y,7.01),(.61,.61,.24),frame)
        box((x,14.5,9.14),(.112,.112,4.19),iron)
        s.ball(None,(x,14.5,11.31),(.22,.22,.22),lamp,segments=8)

    # 细线垂下的三角旗和侧街灯串。横线避开人物头顶的低机位。
    flags = ["cloth:B84642","cloth:2B848A","cloth:DA963E","cloth:327E98",bone]
    def line(t):
        return (13.69*t,14.50-.69*(1-t*t),9.80+1.40*t*t)
    for j in range(34):
        t = (j-16.5)/17
        a, b = line(t-.5/17), line(t+.5/17)
        s.tube(None,a,b,.024,iron,segments=6)
        x,y,z = line(t)
        verts = [line(t-.34/17), (x+.068,y-.083,z-.53), line(t+.34/17)]
        s.mesh(None,verts,[(0,1,2)],flags[(j*3+j//7)%5])
    for d in (-1,1):
        def side(t):
            return (13.69*d,4.85+9.65*t,6.82-2.78*t*(1-t))
        for j in range(12):
            a,b = side(j/12),side((j+1)/12)
            s.tube(None,a,b,.024,iron,segments=6)
            if j:
                s.ball(None,(a[0],a[1],a[2]-.11),(.166,.166,.224),lamp,segments=8)

    # 几朵扁平云只占高角度天空的一小块，给低机位留出层次。
    for x,y,z,k in [(-19,37,25,.81),(14,39,23,.92),(40,11,26,.84),(-39,5,24,.79)]:
        rot = (0,0,-pi/2 if abs(x)>30 else 0)
        for w,d,h,base in [(17.3,5.3,1.86,0),(10.6,4.7,3.6,1.51),(4.68,4.16,4.67,3.23)]:
            box((x,y,z+k*(h+base)*.5),(k*w,k*d,k*(h-base)),"F6FAF9",.12,rot)
