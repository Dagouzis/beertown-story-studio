"""栗子、小蓝和邮差。头、肩、髋是分开的转轴，服装细节随整段肢体移动。"""
from math import cos, sin, pi, sqrt
from forms import ZERO, blend, clamp, circle, normalized, cross, rings_faces

DARK = "ink:241720"
LIP = "ink:451e27"
SKIN = "skin:FFCEA4"
MILK = "cloth:FFF2D8"
DENIM = "cloth:22304A"
BRASS = "metal:FEC769"
HAIR = "hair:291C2B"
BROWN = "hair:432738"
EDGE = "hair:533448"


def lathe(s, parent, c, profile, n=36, center=ZERO):
    # profile 从下往上，截面可以是椭圆
    x,y,z = center
    verts = [(x+r*u,y+t*v,z+height) for height,r,t in profile for u,v in circle(n)]
    s.mesh(parent, verts, rings_faces(n,len(profile)), c, True)
    end = len(verts)-n
    s.mesh(parent,verts, [tuple(reversed(range(n))),tuple(range(end,end+n))], c)


def lock(s, parent, path, width, c, ratio=.53, axis=(0,-1,0)):
    # 按三次贝塞尔切线扫过椭圆，发梢沿走势逐渐收尖。
    verts=[]
    a,b,d,e = path
    for i in range(10):
        t = i/9
        p,q,l = blend(a,b,t),blend(b,d,t),blend(d,e,t)
        m,n=blend(p,q,t),blend(q,l,t)
        ctr = blend(m,n,t)
        direction = normalized([y-x for x,y in zip(m,n)])
        u = normalized(cross(axis, direction))
        v = cross(direction,u)
        size = width*(.35+.87*sin((.115+.885*t)*pi)**.67)*(1-.996*t**2.35)
        for x,y in circle(10):
            verts.append(tuple(ctr[j]+size*(x*u[j]+ratio*y*v[j]) for j in range(3)))
    s.mesh(parent,verts,rings_faces(10,10),c,True)


def fringe(s, h, li):
    if li:
        s.ball(h,(0,.078,1.03),(1.56,1.52,.76),HAIR,segments=28)
        s.ball(h,(0,.39,.53),(1.58,1.08,1.58),HAIR,segments=24)
        # 一侧短发夹，另一侧长刘海。留出眉眼。
        for d in (-1,1):
            for j in range(5):
                x = d*(.42+.086*j)
                end = d*(.51+.13*j)
                z = -1.23+j*.13+.12*d
                lock(s,h,[(d*.24,.32,1.27),(x,.95-j*.1,.97),
                          (x*1.38,.65-j*.075,-.78),(end,.59-j*.08,z)],.245,[HAIR,BROWN,HAIR,BROWN,HAIR][j],.84)
            for j in range(3):
                lock(s,h,[(d*.22,0,1.29),(d*.95,.16-j*.24,1.28),
                          (d*.66,-.34-j*.14,.35),(d*(.75-.1*j),-.76+.04*j,-.52+.19*j)],
                     .157-j*.018, [HAIR,BROWN,HAIR][j],.77)
        for i in range(9):
            t=i/8
            x = -1+2*t
            # 一缕轻微偏分的弧形刘海
            xx = .68*x
            ztip=.718+.078*sin(i*2.65)-.19*abs(x)**3
            lock(s,h,[(.18*x,.03,1.38),(.56*x-.13,-.47,1.43),
                      (.69*x+.04,-.73+.10*abs(x),1.015), (xx-.064,-.706+.21*x*x,ztip)],
                 .153 if i%2 else .144, [BROWN,HAIR,BROWN][i%3],.52)
            if i in (1,4,5,7):
                lock(s,h,[(.25*x,-.185,1.36),(.54*x-.08,-.52,1.38),
                          (.67*x,-.706+.06*abs(x),1.125),(.664*x-.041,-.73+.09*abs(x),.95)],
                     .016,EDGE,.68)
        for i in range(2):
            lock(s,h,[(-.02,.0,1.14),(-.22,.06,1.63),(.23+i*.21,.07,1.84-i*.1),
                      (.41+i*.08,.08,1.50-i*.13)],.035 if not i else .022,BROWN)
        # 星形铜发夹
        for j in range(2):
            s.box(h,(.549,-.609,.87+j*.1),(.31,.065,.051),BRASS,.015,(0,.34,.46))
        for i in range(5):
            a=2*pi*i/5
            s.ball(h,(.586+.074*sin(a),-.653,.97+.074*cos(a)),(.103,.046,.117),"FFCF4B",segments=8)
        s.ball(h,(.586,-.672,.971),(.117,.048,.117),"E27533",segments=10)
    else:
        s.ball(h,(0,.35,.73),(1.4,.81,1.04),HAIR)
        for d in [-1,1]:
            lock(s,h,[(d*.35,-.12,1.18),(d*.75,-.20,.97),(d*.66,-.36,.76),(d*.605,-.28,.43)],.155,HAIR,.67)
        for j in range(7):
            v = (j-3)/3
            lock(s,h,[(.48*v-.1,-.34,1.08),(.50*v,-.54,1.06),(.57*v,-.68+.18*v*v,.91),
                      (.59*v+.12,-.65+.18*v*v,.80-.085*(j%3))],.128,BROWN if j%3==1 else HAIR,.68)


def cap(s,h,mini):
    hat=s.empty("post.cap" if mini else "denim.cap",h,p=(0,.01,.92),r=(.061,.047,-.10 if mini else .18))
    top="cloth:20665F" if mini else "cloth:234275"
    trim="cloth:FFBC47" if mini else "cloth:244066"
    lathe(s,hat,top,[(0,.72,.72),(.095,.75,.745),(.235,.71,.69),(.37,.57,.57),(.45,.40,.41),(.50,.198,.201),(.511,.043,.045)],34)
    lathe(s,hat,trim,[(-.037,.728,.725),(.047,.751,.751),(.078,.744,.744)],36)
    # 一片带走线的弧形帽檐
    s.ball(hat,(0,-.696,.018),(1.42,1,.107),trim,(.053,0,0),segments=28)
    for j in range(6):
        a=j*pi/3
        pts=[(ro*cos(a),ro*sin(a),z+.006) for z,ro in ((.06,.75),(.232,.714),(.371,.573),(.45,.409),(.50,.21),(.51,.05))]
        s.stroke(hat,pts,.009,"cloth:557887" if mini else "cloth:3E5C81")
    s.ball(hat,(0,0,.538),(.176,.176,.089),trim)
    s.box(hat,(0,-.728,.226),(.395,.061,.245),"cloth:F4E5B9",.02,(-.25,0,0))
    for d in (-1,1):
        s.box(hat,(d*.083,-.767,.218),(.217,.023,.058),"B34529",.005,(-.2,-d*.49,0))


def face(s,h,key,li):
    # 低圆角柱头。面部元素沿曲面排布，与嘴和眼各自的坐标系一起运动。
    skin = "skin:FFD6BB" if li else SKIN
    lathe(s,h,skin,[(.003,.472,.46),(.025,.535,.509),(.064,.599,.572),(.121,.643,.614),
                   (.188,.656,.626),(.963,.656,.626),(1.031,.641,.608),(1.084,.585,.557),
                   (1.107,.52,.50),(1.113,.44,.42)],44)
    for d in (-1,1):
        x=d*(.244 if li else .192)
        eye=s.empty(key+".eye"+str(d),h,p=(x,-.626*sqrt(1-(x/.656)**2),.521),r=(0,0,x/.68))
        if li:
            # 黑茶眼线、琥珀虹膜、小高光，面部留白。
            s.ball(eye,(0,-.009,.007),(.237,.044,.263),"FFF7EF",segments=20)
            s.ball(eye,(-d*.013,-.034,.013),(.172,.034,.253),"ink:382033",segments=22)
            s.ball(eye,(-d*.015,-.048,-.019),(.143,.017,.163),"ink:AA5038",segments=18)
            s.ball(eye,(-d*.014,-.062,.026),(.09,.016,.155),"ink:321728")
            s.ball(eye,(.002,-.059,-.074),(.081,.015,.049),"F6A457",segments=10)
            for x1,z1,size in ((-.039,.074,.066),(.037,-.023,.027)):
                s.ball(eye,(x1,-.074,z1),(size,.019,size),"ink:FFFFFF",segments=12)
            lash=[(-d*.116,-.029,.068),(-d*.061,-.039,.127),(.019*d,-.041,.159),
                  (d*.103,-.036,.131),(d*.147,-.022,.093)]
            s.stroke(eye,lash,.018,DARK)
            s.stroke(eye,[lash[-2],(.176*d,-.006,.155)],.014,DARK)
            s.ball(h,(.408*d,-.492,.335),(.142,.019,.052),"EC9E8E",(0,0,d*.68),segments=16)
        else:
            s.ball(eye,(0,-.012,.02),(.104,.043,.189),DARK,segments=16)
        brow=s.empty(key+".brow"+str(d),h,p=(d*.24,-.591,.716 if li else .733),r=(0,0,.35*d))
        s.stroke(brow,[(-d*.105,-.016,-.022),(0,-.021,.017),(d*.098,-.012,.014)],.019 if li else .022,HAIR)
    # 每种口型都是真几何，贴在柱头正面，只切换显隐。
    grin=s.empty(key+".grin",h,(0,-.628,.283))
    s.stroke(grin,[(x,-.008+x*x*.66,2.6*x*x) for x in [-.14,-.1,-.05,0,.05,.10,.14]], .014 if li else .018,LIP)
    worry=s.empty(key+".worry",h,(0,-.628,.30),sc=0)
    s.stroke(worry,[(i*.050,.001*i*i,.026*(-1)**i) for i in range(-3,4)],.015,LIP)
    mouth=s.empty(key+".mouth",h,(0,-.631,.286),sc=0)
    s.ball(mouth,(0,0,0),(.229,.048,.252),LIP,segments=22)
    s.ball(mouth,(0,-.019,.010),(.188,.029,.202),"ink:29162A",segments=20)
    s.ball(mouth,(0,-.03,-.068),(.151,.021,.076),"ink:EA776C",segments=16)
    s.ball(mouth,(0,-.032,.077),(.139,.015,.041),"ink:FFFBEF",segments=14)


def stitch(s, who, a, b, count, color, width=.008):
    for i in range(count):
        s.tube(who,blend(a,b,(i+.16)/count),blend(a,b,(i+.66)/count),width,color,5)


def actor(s, key):
    li, mini = key == "li", key == "mini"
    root = s.empty(key)
    body = s.empty(key+".core",root,p=(0,0,2))
    h = s.empty(key+".head",body,p=(0,0,1.983))
    face(s,h,key,li)
    fringe(s,h,li)
    if not li:
        cap(s,h,mini)
    coat = "cloth:AF3B33" if li else ("cloth:23605C" if mini else "cloth:284F94")
    trim = "cloth:75272B" if li else ("cloth:173B3C" if mini else "cloth:1C3367")
    sleeve = "cloth:CE5140" if li else ("cloth:307973" if mini else "cloth:F2DFC3")
    s.box(body,(0,0,1.00),(1.974,.990,1.983),coat,.037)
    # 领口与内搭，下摆两道罗纹
    s.box(body,(0,-.492,1.37),(.54,.038,1.181),MILK,.009)
    s.box(body,(0,-.510,1.26),(.566,.018,.37),trim,.004)
    for d in (-1,1):
        s.box(body,(d*.237,-.521,1.616),(.24,.047,.79),trim,.013,(0,d*.493,0))
        s.box(body,(d*.45,-.512,1.73),(.257,.037,.53),coat,.016,(0,d*.59,0))
        s.box(body,(d*.55,-.505,.59),(.407,.033,.083),trim,.012,(0,-d*.525,0))
        stitch(s,body,(d*.36,-.523,.518),(d*.74,-.523,.74),8,"cloth:D5ACA3")
        s.box(body,(d*.86,-.503,1),(.021,.017,1.93),trim,.004)
    s.box(body,(0,-.529,.683),(.069,.041,1.23),trim,.013)
    if li:
        s.box(body,(0,-.553,.689),(.019,.021,1.23),BRASS)
        s.box(body,(0,-.565,1.265),(.104,.034,.187),BRASS,.01)
        # 斜背邮包带，铜扣和胸前服务牌。
        s.box(body,(-.087,-.577,1.005),(.196,.042,2.39),"cloth:512E29",.013,(0,.66,0))
        s.box(body,(-.29,-.607,.73),(.242,.034,.19),BRASS,.014,(0,.66,0))
        s.box(body,(-.29,-.628,.73),(.166,.019,.107),"cloth:46201A",.007,(0,.66,0))
        s.box(body,(-.647,-.574,1.355),(.467,.046,.332),"cloth:FFE7B4",.022)
        s.box(body,(-.647,-.603,1.425),(.406,.017,.079),"9F2D2B")
        for i in range(3):
            s.box(body,(-.719+i*.08,-.604,1.314),(.041,.015,.047),"3F3442")
    else:
        for i in range(5):
            s.ball(body,(0,-.567,.305+.24*i),(.066,.025,.066),BRASS,segments=8)
        s.box(body,(.52,-.535,1.283),(.336,.038,.35),MILK,.016,(0,.785,0))
        s.box(body,(.52,-.562,1.283),(.23,.023,.23),trim,.01,(0,.785,0))
        if mini:
            s.box(body,(0,-.548,1.59),(.165,.046,.694),"C63E33",.012)
    for z,w,c in ((.144,.206,trim),(.157,.037,MILK),(.081,.022,MILK)):
        s.box(body,(0,0,z),(1.996,1.033,w),c,.009)
    for d in (-1,1):
        arm=s.empty(key+".arm"+str(d),body,p=(d*1.498,0,1.714))
        s.box(arm,(0,0,-.545),(.98,.987,1.644),sleeve,.031)
        s.box(arm,(0,0,-1.51),(.96,.963,.38),SKIN,.039)
        s.box(arm,(0,0,-1.267),(.990,1,.23),trim,.025)
        for z in (-1.32,-1.22):
            s.box(arm,(0,0,z),(.996,1.003,.043),MILK,.009)
        s.box(arm,(0,0,.115),(.987,.998,.047),coat,.012)
        if not li:
            for z in (-.23,-.365):
                s.box(arm,(0,0,z),(.991,1.001,.069),coat,.008)
        else:
            s.box(arm,(d*.498,0,-.414),(.027,.504,.505),trim,.013,(.785,0,0))
            s.box(arm,(d*.517,0,-.414),(.02,.363,.363),MILK,.009,(.785,0,0))
        stitch(s,arm,(-.42,-.503,.037),(.42,-.503,.037),12,"cloth:997162")
        leg=s.empty(key+".leg"+str(d),body,p=(d*.50,0,0))
        s.box(leg,(0,0,-.89),(.978,.97,1.783),DENIM,.025)
        s.box(leg,(d*.297,-.492,-.17),(.373,.027,.03),"cloth:435574",.005,(0,-.59*d,0))
        s.box(leg,(d*.479,0,-.93),(.027,.674,.672),"cloth:233754",.01)
        s.box(leg,(d*.498,.0,-.68),(.014,.716,.16),"cloth:324462",.006)
        stitch(s,leg,(d*.452,-.493,-.088),(d*.452,-.493,-1.63),18,"cloth:8C7D6A")
        s.box(leg,(0,-.034,-1.825),(.98,1.073,.319),"cloth:192238",.031)
        s.box(leg,(0,-.037,-1.945),(.984,1.08,.11),MILK,.027)
        s.box(leg,(0,-.582,-1.835),(.89,.018,.056),coat,.006)
    return root


def extra(s, key, pos, yaw, hue, cap_color, scale=1):
    """远处演员保留相同身材，只减少衣服小件。"""
    g=s.empty(key,p=pos,r=(0,0,yaw),sc=scale)
    s.box(g,(0,0,3),(1.97,1,2),hue,.028)
    for i in range(3):
        s.box(g,(0,-.514,2.69+i*.40),(1.977,.042,.081),MILK)
    for d in (-1,1):
        s.box(g,(1.5*d,0,3.10),(.968,.976,1.74),hue,.023)
        s.box(g,(1.5*d,0,2.14),(.967,.971,.33),SKIN,.022)
        s.box(g,(.5*d,0,1),(.969,.98,1.99),DENIM,.02)
        s.box(g,(.5*d,-.047,.081),(.979,1.08,.154),MILK)
    lathe(s,g,SKIN,[(4,.55,.53),(4.08,.65,.63),(5.01,.65,.63),(5.1,.53,.52)],20)
    lathe(s,g,cap_color,[(4.93,.686,.7),(5.08,.69,.71),(5.28,.5,.49),(5.338,.197,.19)],16)
    s.ball(g,(0,-.543,4.967),(1.28,.82,.122),cap_color)
    for d in (-1,1):
        s.ball(g,(d*.17,-.61,4.547),(.08,.061,.16),DARK,segments=8)
    s.ball(g,(0,-.629,4.26),(.168,.036,.213),DARK,segments=10)
