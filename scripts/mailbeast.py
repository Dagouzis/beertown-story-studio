"""《第二声再见》的吞件箱。纸箱面向 −Y，铰链、抓臂和齿列均为实物几何。"""
from math import cos, pi, sin


def mailbeast(s):
    """可动组 beast、jaw、clawL、clawR。下颚绕局部 X 正转张开。"""
    root = s.empty("beast")
    pivot = (0, 1.25, 1.45)
    jaw = s.empty("jaw", parent=root, p=pivot)
    carton, kraft, edge = "stone:C37C45", "stone:DC9A56", "stone:8D4E2A"
    scarlet, ox, copper = "metal:A13222", "metal:60221C", "metal:DA6032"
    coal, steel, bright = "metal:292634", "metal:52474A", "metal:C29A73"
    socket, inner, fire = "170F1B", "491521", "glow:EC4728"
    tape, label, yellow = "DCA14E", "F4E9CE", "F9B734"

    def local(parent, p):
        return tuple(a - b for a, b in zip(p, pivot)) if parent == jaw else p

    def panel(parent, pts, y, depth, c, side=1):
        """正面轮廓沿 Y 挤出。输入凸多边形，镜像后仍保持外法线。"""
        v = [(x * side, z) for x, z in pts]
        n = len(v)
        if sum(v[i-1][0]*z - v[i-1][1]*x for i, (x, z) in enumerate(v)) < 0:
            v.reverse()
        verts = [local(parent, (x, u, z)) for u in (y, y+depth) for x, z in v]
        faces = [(0, j-1, j) for j in range(2, n)]
        faces += [(n, n+j, n+j-1) for j in range(2, n)]
        faces += [(j, j+n, (j+1) % n+n, (j+1) % n) for j in range(n)]
        s.mesh(parent, verts, faces, c)

    def bolt(parent, x, y, z, radius=.108):
        s.tube(parent, (x, y, z), (x, y-.082, z), radius, bright, 6)

    # 两片箱盖、压边、侧壁和深色吞件通道，中间真正留空。
    s.box(root, (0, 0, 9.05), (15.82, 8.94, 5.32), carton, .22)
    s.box(root, (0, 2.65, 3.37), (15.64, 3.56, 6.50), edge, .19)
    s.box(root, (0, -.15, 4.0), (13.68, 2.55, 5.7), socket, .40)
    s.box(root, (0, -1.52, 3.26), (12.3, .22, 1.57), inner, .10)
    for k in range(-5, 6):
        h = .39 + .23*cos(1.9*k)
        s.box(root, (1.014*k, -1.65, 3.25), (.78, .11, h), fire, .04)
    for d in (-1, 1):
        s.box(root, (d*3.96, 0, 11.82), (7.85, 8.99, .37), kraft, .085)
        s.box(root, (d*7.28, -.7, 3.84), (1.20, 6.94, 5.72), edge, .18)
        s.box(root, (d*7.26, -4.00, 4.26), (1.34, .90, 4.8), ox, .17)
        s.box(root, (d*7.53, -4.34, 8.95), (.88, .65, 5.88), scarlet, .12)
        s.box(root, (d*7.56, -3.03, 11.89), (1.07, 3.19, .43), ox, .09)
        s.box(root, (d*7.92, -.38, 10.7), (.18, 8.02, .63), scarlet, .042)
        s.box(root, (d*7.92, -.03, 8.87), (.24, 1.28, 6.1), tape, .045)
        s.box(root, (d*6.94, -4.57, 11.47), (2.05, .41, .83), ox, .07)
        for x, z in ((7.54, 11.44), (6.36, 11.44), (7.59, 9.76), (7.59, 6.45)):
            bolt(root, d*x, -4.79 if z > 11 else -4.65, z)
        # 两侧面有一整圈打包带。封条断齿垂到眉间。
        s.box(root, (d*4.97, 0, 12.045), (1.06, 9.0, .125), tape)
    s.box(root, (0, 0, 12.07), (2.36, 9.17, .169), tape, .027)
    s.box(root, (0, -4.52, 10.05), (2.36, .147, 4.12), tape, .035)
    for k in range(7):
        x = (k-3)*.335
        panel(root, [(x-.166,8.02), (x,7.73+.056*cos(k)), (x+.166,8.02)], -4.59, .08, tape)

    # 条码、短地址栏、向上箭头。用几何标识，不需要字体或外部贴图。
    s.box(root, (-3.55,-4.51,10.77), (4.13,.09,1.46), label, .036)
    s.box(root, (-5.29,-4.575,10.78), (.34,.044,1.13), scarlet)
    for k in range(3):
        s.box(root, (-4.46,-4.58,11.16-.218*k), (.84-.096*k,.038,.084), steel)
    for k in range(17):
        w = (.04,.095,.043,.07,.054,.091,.045)[k % 7]
        s.box(root, (-3.70+.118*k,-4.58,10.81), (w,.051,.86+.12*(k % 3 == 0)), socket)
    for x in (2.59, 3.95):
        s.box(root, (x,-4.52,10.71), (.30,.135,.83), coal, .014)
        panel(root, [(x-.53,11.06), (x+.53,11.06), (x,11.67)], -4.598,.157,coal)
    s.box(root, (3.26,-4.52,10.25), (2.55,.135,.16), coal)

    # 眼窝向内下压。上缘遮住一部分金色虹膜，保留低机位看得见的竖瞳。
    for d in (-1, 1):
        outline = [(.67,7.74), (2.18,6.76), (4.93,6.75), (6.63,7.40),
                   (6.72,9.65), (4.64,9.38)]
        panel(root, outline, -4.89,.665,ox,d)
        panel(root, [(x*.93+.25, (z-8)*.88+8) for x,z in outline], -5.05,.245,socket,d)
        x = d * 3.53
        s.ball(root, (x,-5.02,7.92), (2.22,1.06,2.06), "glass:AC3812", segments=20)
        s.ball(root, (x,-5.24,7.92), (1.83,.98,1.77), "glow:FF950C", segments=20)
        s.ball(root, (d*3.47,-5.38,7.92), (1.27,.82,1.49), "glow:FFCD38", segments=20)
        s.ball(root, (d*3.39,-5.788,7.89), (.322,.162,1.384), socket)
        s.ball(root, (d*3.39-.24,-5.823,8.09), (.205,.099,.213), "glow:FFFACC")
        # 沉重的折线眉骨是箱盖变形后的挡板，不使用环绕镜框。
        brow = [(.20,7.49), (1.23,7.48), (6.91,9.51), (6.66,10.15),
                (5.57,10.04), (.64,8.53)]
        panel(root, brow, -5.84,1.51,ox,d)
        panel(root, [(.29,7.66), (1.21,7.62), (6.81,9.57), (6.62,10.06),
                     (5.62,9.96), (.65,8.47)], -5.94,.21,scarlet,d)
        s.box(root, (3.72*d,-5.963,9.376), (5.57,.081,.09), copper, .019, (0,-d*.304,0))
        bolt(root, d*1.12,-5.94,8.08,.16)
        bolt(root, d*6.19,-5.94,9.63,.15)
        panel(root, [(5.39,6.15),(7.18,5.05),(7.57,5.89),(7.24,7.70),(6.57,7.18)], -5.11,1.12,scarlet,d)
        for k in range(2):
            s.box(root, (d*(6.28+.46*k), -5.144,6.37-.283*k), (.211,.08,.81), coal,.02,(0,d*.48,0))

    # 上下齿列沿抛物线排列，齿根和尖端在深度上错开。
    def lip(x, upper):
        q = (x/6.83)**2
        return (-5.55+.92*q, 5.95-1.22*q) if upper else (-5.25+.73*q, 1.60+.77*q)

    def rail(upper, bottom, height, front, depth, color):
        parent = root if upper else jaw
        verts, faces = [], []
        for i in range(25):
            x = (i-12)*.579
            y, z = lip(x,upper)
            for a,b in [(0,0), (depth,0), (depth,height), (0,height)]:
                verts.append(local(parent,(x, y+front+a, z+bottom+b)))
            if i:
                o = (i-1)*4
                for j in range(4):
                    k = (j+1)%4
                    faces.append((o+j,o+k,o+k+4,o+j+4))
        faces.extend([(3,2,1,0),(96,97,98,99)])
        s.mesh(parent, verts, faces, color)

    rail(True,  .04,1.74,.36,2.5,edge)
    rail(True,  .03, .81,.04,1.1,scarlet)
    rail(True, -.16, .31,.10,.96,ox)
    rail(True,  .68, .13,-.01,.56,copper)
    rail(False,-1.43,1.47,.07,1.50,scarlet)
    rail(False, -.19, .33,.03,1.16,ox)
    rail(False,-1.42, .24,-.04,1.52,coal)
    rail(False, -.54, .16,-.04,.36,copper)
    s.box(jaw, local(jaw,(0,-1.52,.95)), (14.27,5.80,1.55), ox,.17)
    s.box(jaw, local(jaw,(0,-2.28,1.74)), (12.1,3.70,.35),inner,.14)
    for j in (-1,0,1):
        s.box(jaw, local(jaw,(0,-1.8+j*.74,1.924)), (9.68,.097,.041),fire,.014)
    for d in (-1,1):
        s.tube(jaw, local(jaw,(d*6.53,1.25,1.45)),local(jaw,(d*8.03,1.25,1.45)),1.19,coal,16)
        s.tube(jaw, local(jaw,(d*7.92,1.25,1.45)),local(jaw,(d*8.16,1.25,1.45)),.77,scarlet,12)
        s.box(jaw, local(jaw,(d*6.90,-1.27,1.23)), (1.05,6.47,1.92),edge,.22)

    def tooth(x, upper, i):
        parent = root if upper else jaw
        y, z = lip(x, upper)
        sign = -1 if upper else 1
        rare = 4.0 < abs(x) < 4.75
        length = (1.62 if upper else 1.21)+.23*sin(i*1.81)-.54*(x/6.75)**2
        if rare:
            length += .65 if upper else .16
        radius = .362 + .03*cos(4.4*i)
        v, faces = [], []
        for t, scale in ((0,.93),(.24,1),(.62,.64),(.92,.18),(1,.038)):
            for k in range(8):
                a = sign*k*pi/4
                p = (x*(1-.031*t*t)+radius*scale*cos(a),
                     y+.46+.33*t*t-.16*t+radius*scale*sin(a),
                     z+sign*t*length)
                v.append(local(parent,p))
            if t:
                o = len(v)-16
                for k in range(8):
                    a, b = o+k, o+(k+1)%8
                    faces.append((a,b,b+8,a+8))
        faces += [(32,j,j+1) for j in range(33,39)]
        s.mesh(parent,v,faces,("DFCAA2","EBDAB2","E8C79D")[i%3],True)

    for upper, n in ((True,18),(False,17)):
        for i in range(n):
            tooth((i-(n-1)/2)*.766,upper,i)

    # 两台悬挂的分拣机械手。局部 X 负转会向镜头伸出，Y 可左右摆臂。
    for d, name in ((-1,"clawL"),(1,"clawR")):
        arm = s.empty(name, parent=root, p=(8*d,-.85,7.30))
        elbow = (d*2.4,-.60,-2.77)
        wrist = (2.56*d,-3.46,-5.88)
        s.tube(arm, (-.38*d,0,0), (1.20*d,0,0),1.53,coal,16)
        s.tube(arm, (.56*d,0,0), (1.36*d,0,0),1.61,scarlet,16)
        s.tube(arm, (.43*d,0,-.39),elbow,1.10,steel,10)
        s.tube(arm, (d*2.4,-.61,-2.77), (d*2.4,-2.30,-2.77),1.34,coal,16)
        s.tube(arm, (d*2.4,-2.19,-2.77), (d*2.4,-2.44,-2.77),.94,scarlet,16)
        s.tube(arm, (d*2.4,-2.43,-2.77), (d*2.4,-2.52,-2.77),.49,bright,8)
        s.tube(arm, elbow, wrist,1.13,steel,12)
        for fraction, color in ((.23,ox),(.41,scarlet),(.57,yellow),(.68,coal),(.79,yellow)):
            a,b = [tuple(q+(r-q)*t for q,r in zip(elbow,wrist)) for t in (fraction,fraction+.115)]
            s.tube(arm, a, b, 1.32,color,12)
        s.box(arm, wrist, (3.20,2.70,2.12),scarlet,.35,(0,d*.14,0))
        s.box(arm, (d*2.53,-4.87,-5.89), (2.24,.33,1.12),ox,.15)
        s.box(arm, (d*2.53,-5.06,-5.87), (1.75,.19,.24),fire,.064)
        for k in (-1,0,1):
            bolt(arm, d*(2.49+k*.71),-5.036,-6.25)
            base = (d*(2.50+k*1.04),-3.89,-6.49)
            mid = (d*(2.47+k*1.22),-4.80,-8.06+abs(k)*.26)
            hook = (d*(1.93+k*1.20),-4.72,-9.12+abs(k)*.32)
            tip = (d*(1.26+k*1.15),-3.98,-9.60+abs(k)*.38)
            s.tube(arm, base,mid,.51,steel,8,top=.45)
            s.ball(arm, mid,(.94,.97,.95),coal,segments=10)
            s.tube(arm, mid,hook,.46,coal,8,top=.32)
            s.tube(arm, hook,tip,.323,bright,8,top=.036)
