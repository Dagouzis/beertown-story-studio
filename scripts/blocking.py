"""《第二声再见》场面调度。镜头按词切换，动作按局部转轴演，网页与 Blender 共用。"""
from math import sin, cos, pi, sqrt
from forms import Stage, Pose, ZERO, ONE, clamp, ease, blend
from cast import actor, extra, DARK
from district import district
from mailbeast import mailbeast


def depot(s):
    # 站台电子牌和候车长凳，班车从左侧街口经过。
    group=s.empty('depot',p=(-8.6,9.8,0),r=(0,0,.34))
    blue='metal:233948'
    for x in (-3.95,3.95):
        s.box(group,(x,0,3.74),(.27,.29,7.48),blue,.023)
        s.box(group,(x,0,.15),(.56,.58,.3),blue,.03)
        s.box(group,(x,0,4),(.29,.32,.122),"FFCD52")
    s.box(group,(0,0,6.79),(8.56,.6,2.37),blue,.072)
    s.box(group,(0,-.31,6.79),(8.274,.042,2.12),"130F18")
    s.box(group,(0,-.33,5.79),(8.32,.046,.056),"AC342E")
    s.box(group,(0,-.33,7.79),(8.32,.046,.056),"AC342E")
    for x,n in ((-1.971,0),(-.926,8),(.92,0),(1.982,5)):
        for k,(a,b,w,h) in enumerate(((0,.67,.65,.11),(.363,.348,.106,.557),(.363,-.348,.106,.557),
                                      (0,-.67,.65,.11),(-.363,-.348,.106,.557),(-.363,.348,.106,.557),(0,0,.65,.11))):
            lit=k not in {0:[6],8:[],5:[1,4]}[n]
            s.box(group,(x+a,-.36,6.79+b),(w,.056,h),"glow:FF3931" if lit else "441822",.01)
    for h in (-.29,.29):
        s.box(group,(0,-.36,6.79+h),(.18,.045,.178),"glow:FF4935")
    # 一个简单的公交图形
    s.box(group,(-3.345,-.352,6.855),(.866,.05,1.15),"glow:F4E0B6",.012)
    s.box(group,(-3.345,-.395,6.97),(.684,.047,.491),blue)
    for k in (-1,1):
        s.box(group,(-3.345+k*.26,-.356,6.243),(.17,.049,.24),"F2D6A5")
    for j in range(3):
        s.box(group,(0,-.477-j*.395,1.188),(6.6,.373,.137),"stone:A85E38",.012)
        s.box(group,(0,-.365,1.596+j*.349),(6.6,.124,.315),"stone:925433",.01)
    for x in (-2.41,2.41):
        s.box(group,(x,-.803,.57),(.218,.89,1.144),blue,.014)
        s.box(group,(x,-.25,1.719),(.218,.121,1.312),blue)
    # 远处的行人作为比例尺，不和主角争夺前景。
    for j,(x,y,z,rot,coat,hat) in enumerate([
        (-10.8,5,0,-.91,"cloth:C98527","4F2D31"),(-7,6,0,-.43,"cloth:547071","D8C19B"),
        (9.7,8,0,.755,"cloth:5B4490","273642"),(6.52,11,0,.78,"cloth:B45539","864128"),
        (10.53,13,0,1.1,"cloth:2A546B","CB7143")]):
        extra(s,"extra%d"%j,(x,y,z),rot,coat,hat,.85+.02*j)


def parcel(s):
    g=s.empty("parcel")
    for d in (-1,1):
        s.box(g,(d*1.519,0,1.15),(.137,2.54,2.30),"stone:B97C46",.026)
        s.box(g,(0,d*1.222,1.15),(3.04,.148,2.3),"stone:CF9056",.023)
        for x in (-1.237,1.237):
            s.box(g,(x,d*1.304,1.15),(.175,.038,2.3),"9C3827",.006)
        s.box(g,(0,d*1.322,1.146),(.418,.041,2.296),"E8BD7A")
    s.box(g,(0,0,.082),(3.012,2.41,.164),"774628",.018)
    s.box(g,(0,-1.355,1.108),(1.693,.047,1.002),"F5EEDB",.018)
    s.box(g,(-.737,-1.389,1.115),(.115,.025,.88),"A03128")
    for i in range(17):
        s.box(g,(-.554+.072*i,-1.391,.983),(.023+.014*(i%3),.021,.422+.038*(i%2)),DARK)
    for i in range(2):
        s.box(g,(-.051-i*.15,-1.391,1.478-i*.131),(1.026-.31*i,.019,.049),DARK)
    lid=s.empty("lid",g,p=(0,1.26,2.291))
    s.box(lid,(0,-1.26,.151),(3.247,2.715,.295),"stone:E5A044",.029)
    s.box(lid,(0,-1.26,.308),(.435,2.727,.04),"F3D099")
    for d in (-1,1):
        s.box(lid,(d*1.237,-1.26,.15),(.176,2.733,.335),"9A3625",.013)
    lift=s.empty("lift",g)
    s.box(lift,ZERO,(1.48,1.44,1.057),"metal:694734",.021)
    s.box(lift,(0,0,.543),(1.72,1.6,.064),"stone:CC975F")
    for i in range(24):
        q=s.empty("dust"+str(i))
        s.box(q,ZERO,(.125+i%3*.045,.11,.182+i%2*.079),["F5D77E","C57D49","F1DDC6","A73528"][i%4],.013)
    return g


def build():
    s=Stage()
    district(s)
    depot(s)
    mailbeast(s)
    parcel(s)
    for who in ("li","lan","mini"):
        actor(s,who)
    return s


def perform(pose, key, t, p, sc=1, turn=0, tilt=0, roll=0, wave=0, point=0, jump=0,
            startle=0, worry=0, pitch=0, gaze=0, speak=0, sideways=0, flat=0):
    """局部姿态也可用于无声的造型试验。朝 −Y，局部 X 负角仰头。"""
    d = -1 if key=='li' else 1
    mini = key=="mini"
    v=pose.move
    v(key,p,(0,roll,turn),sc)
    # 脚跟稳定，向上发力后身体在最高点收腿。
    breath=.5+.5*sin(4.13*t+d)
    v(key+".core",(0,0,2+.016*breath),(pitch,.13*jump*d,0),(1,1,1+.008*breath))
    v(key+".head",r=(tilt-.064*jump+.033*sin(t*4.35+d),.094*wave*d+.077*worry*sin(t*5.81),gaze))
    blink=clamp((.056-abs((t+.29*d)%2.864-.168))/.041)
    for side in (-1,1):
        arm = key+".arm"+str(side)
        waving=wave if side==(d if not mini else -1) else 0
        pressing=point if side==1 else 0
        # 以肩为轴，手从身侧绕到上方。举起时略向镜头，避免和头发相交。
        px= .054*sin(t*3.1+side)-.42*waving-.83*jump-1.38*pressing-.42*startle
        py=-side*(.047+(.07+.19*sideways)*breath+2.48*waving+.61*jump+.44*startle+.11*worry)
        pz=-side*(.14*waving+.92*pressing+.14*jump)
        inset=.16*abs(sin(py))+.01
        v(arm,p=(side*(1.498-inset),0,1.714),r=(px,py,pz))
        v(key+".leg"+str(side),r=(side*.52*jump,-side*(.16*jump),side*.025))
        v(key+".eye"+str(side),sc=(1+startle*.11,1,(1-blink*.96)*(1+.14*startle)))
        high=startle*.053-.026*worry
        v(key+".brow"+str(side),p=(side*.24,-.604,.722+high),
          r=(0,side*(.36*worry+.45*startle),side*.35))
    wide=clamp(max(startle, speak))
    v(key+".grin",sc=1 if wide<.12 and worry<.27 else 0)
    v(key+".worry",sc=1 if wide<.12 and worry>=.27 else 0)
    v(key+".mouth",sc=(1+.23*wide,1,.39+.90*wide) if wide>=.12 else 0)


def monster(pose,t,visible,anger=0,x=0,y=6.6,z=6.7,turn=.0,size=1):
    if not visible:
        pose.move("beast",sc=0)
        return
    pose.move("beast",(x,y,z+.345*sin(3.47*t)),(-.125-.077*anger,.031*sin(2.47*t),turn),size)
    pose.move("jaw",r=(.088+.058*sin(4*t)+.219*anger,0,0))
    for name,d in (("clawL",-1),("clawR",1)):
        pose.move(name,r=(-.159-.19*anger+.113*sin(3*t+d),-d*(.109+.06*sin(4.1*t)),.08*d*anger))


def effects(pose, t, hit):
    # 撞击前不露粒子，落点起沿底边外圈迸出。
    for i in range(24):
        a=2*pi*i/24
        duration=.365+.18*(i%3)
        u=clamp(hit/duration)
        if hit<0 or u>=1:
            pose.move("dust"+str(i),sc=0)
            continue
        r=1.922+u*(1.555+.244*(i%5))
        pose.move("dust"+str(i),(r*cos(a),-.44+r*sin(a),.137+u*(1-u)*(2.34+(i%4)*.864)),
                  (hit*11,i-hit*10,a+hit*8),1-u**2)


def camera(eye, target, width, roll=0, focus=None):
    # width 表示对焦平面上水平可见宽度。两个引擎均以水平 36 mm 画幅定焦距。
    distance = sqrt(sum((x-y)**2 for x,y in zip(eye,target)))
    return (*eye,*target,36*distance/width,roll,distance if focus is None else focus)


def lookup(tl):
    actions = {}
    for e in tl["events"]:
        actions.setdefault((e["actor"],e["action"]), []).append(e)
    return actions


def rig_camera(name, u, t, hit):
    # 每个机位有独立的推移或俯仰。动作前后可在同一拍内切机。
    k=ease(u)
    shots={
        "omen": ((-3.3+3*k,-15-8*k,1.1+.75*k),(0,1,9.38-2.09*k),12.9+8.1*k,-.063*(1-k)),
        "street": ((9-4*k,-15+4*k,15-9*k),(.3,1,2.32),17.33-3.1*k,-.027),
        "wide": ((.5-1.37*k,-16.65+2.36*k,2.14),(0,1,5.51),15.87-.73*k,0),
        "duo": ((-1.05+1.69*k,-15+.8*k,3.22),(0,.44,2.57),14.17+.54*k,-.017),
        "close": ((-.21-1.78*k,-6.06+.48*k,4.03),(-3.1,.04,3.69),4.25-.69*k,.024),
        "li_face": ((-4.63+1.07*k,-4.48+.46*k,4.77),(-3.1,-.14,4.27),2.73-.52*k,-.034),
        "lan_face": ((.26+1.30*k,-5.38+.82*k,4.48),(3.10,-.08,4.050),3.507-.49*k,-.041),
        "lan_wave": ((.725+1.208*k,-7.98+.56*k,3.30),(3.77,.05,3.135),6.53-.39*k,.028),
        "hand": ((7.52-.96*k,-5.56+.39*k,4.49),(4.49+.46*k,-.03,3.76+.64*k),5.71-.52*k,.048),
        "station": ((-5.67-1.8*k,1.76+1.8*k,5.56),(-8.53,9.48,6.51),11.2-1.78*k,.024),
        "box": ((-3.54+1.56*k,-10.9+.97*k,3.69),(-2.56+.37*k,.02,2.56),11.36-.66*k,.02),
        "label": ((1.335-1.29*k,-5.63+.68*k,1.83),(0,-1.8,1.26),3.465-.76*k,-.054),
        "overhead": ((1.84-3.34*k,-7.5,16.63-1.45*k),(0,.16,2.75),15.14-.5*k,-.034),
        "reveal": ((1.48-1.85*k,-6.77+.68*k,3.15),(0,-.56,3.35),3.59-.97*k,.017),
        "mini_face": ((-.86+.61*k,-4.04+.18*k,4.41),(0,-.66,3.957),1.97-.29*k,-.017),
        "teeth": ((-2.8+3.76*k,-11.62+2.94*k,8.57),(0,1.61,13.46),14.4-4.6*k,.06),
        "ending": ((7-5.74*k,-17.86-5.64*k,1.56+.58*k),(0,.84,6.62),15.8+4.266*k,-.04*(1-k))
    }
    start,aim,w,roll=shots[name]
    if name=="close" and hit<0:
        aim=(-3.78,.04,3.47)
        w=6.83-.44*k
    if 0<=hit<.35:
        shock=(1-hit/.35)**2
        aim=(aim[0]+shock*.235*sin(72*hit),aim[1],aim[2]+.28*shock*cos(57*hit))
        roll+=shock*.065*cos(55*hit)
        w*=1-.043*shock
    return camera(start,aim,w,roll)


def pose_at(scene, tl, f, actions=None):
    pose=Pose(scene)
    actions=actions or lookup(tl)
    fps=tl["fps"]
    t=f/fps
    beat=next(b for b in tl["beats"] if b["start_frame"]<=f<b["end_frame"])
    shot=next(b for b in tl.get("shots",tl["beats"]) if b["start_frame"]<=f<b["end_frame"])
    cam=shot["camera"]
    u=(f-shot["start_frame"])/max(1,shot["end_frame"]-shot["start_frame"]-1)
    def pulse(who,action,duration):
        peaks=[]
        rows=actions.get((who,action),[])
        for j,e in enumerate(rows):
            span=duration*fps
            if j+1<len(rows):
                span=min(span,rows[j+1]['hit_frame']-e['hit_frame'])
            phase=clamp((f-e["hit_frame"])/max(1,span))
            peaks.append(max(0,sin(pi*phase)))
        return max(peaks,default=0)
    drop,=actions["lan","drop"]
    opening,=actions["parcel","open"]
    last,=actions["li","look_up"]
    hit=(f-drop["hit_frame"])/fps
    opened=(f-opening["hit_frame"])/fps
    final=(f-last["hit_frame"])/fps
    alarm=ease((hit+.26)/.22)*(1-ease((hit-.45)/.46))
    big=beat["id"]=='b7'
    show=cam in ('omen','teeth') or big
    monster(pose,t,show,alarm+(.6+.37*sin(2.68*t) if big or cam=='omen' else .15),
            z=6.82+9.2*(1-ease((final+.13)/.67)) if big else 6.82)
    for key,d in (("li",-1),("lan",1)):
        leap=pulse(key,"jump",.584)
        wave=pulse(key,"wave",.556)
        hand=pulse(key,"point_self",1.33)
        cue,=actions[key,"look_up"]
        up=ease((f-cue["hit_frame"])/(.24*fps))
        anxious = beat["id"] in ("b4","b5","b6")
        watch = (1-ease((hit-.18)/.35))*ease((hit+.42)/.25)
        pitch=-.66*max(up,watch)+.23*(1 if anxious else 0)
        yaw=-d*(.271+.23*ease((hit-.5)/.48))
        if cam in ("lan_face","li_face","close","lan_wave","hand"):
            yaw=-d*.14
        if key=="li" and cam=="li_face":
            yaw=-.22
        if key=="lan" and cam=="hand":
            yaw=.26
        height=max(.912*leap**1.5,.48*leap)+(.132-.016*alarm)*alarm
        avoid=ease((hit+.44)/.26)*(1-ease((hit-.03)/.6))
        space=ease((hit+.46)/.29)
        xpos=3.10+.95*space+.41*avoid+.36*leap+.54*up
        if cam in ("lan_face","li_face","close","hand") and key==("li" if cam in ("li_face","close") else "lan"):
            xpos=3.10 if not space else 4.15
        # 栗子负责讲故事。两声“快跑”只有当事人开口，路人不跟读。
        narrator=key=="li" and cam in ("li_face","close","box")
        calls=actions.get((key,"jump"),[])
        calling=any(e["hit_frame"]<=f<e["hit_frame"]+.34*fps for e in calls)
        energy=tl.get("mouth_envelope")
        voice=energy[f] if energy and (narrator or calling) else 0
        perform(pose,key,t,(d*xpos,.134+.54*space,height),
                turn=yaw, tilt=pitch, roll=d*(.082*alarm+.06*leap),wave=wave,point=hand,
                jump=leap, startle=max(alarm,leap*.87,up),worry=.88 if anxious else .0,
                pitch=-.095*alarm,gaze=.063*sin(5.7*t+d),speak=voice)
    fall=clamp((f-drop["start_frame"])/max(1,drop["hit_frame"]-drop["start_frame"]))
    rise=ease((opened-.17)/.43)
    tilt=.178*sin(29.3*t)*pulse("parcel","shake",.665)
    z=9.5*(1-fall**2)+.135*sin(pi*clamp(hit/.224))
    pose.move("parcel",(0,-.78,z+1.59*abs(sin(tilt))),(0,tilt,-.034),0 if f<drop["start_frame"] else 1)
    pose.move("lid",r=(-2.27*ease(opened/.395),0,0))
    lift=.05+.95*rise
    base=.193+1.407*rise
    pose.move("lift",p=(0,0,base),sc=(1,1,lift))
    perform(pose,"mini",t,(0,-.66,base+.575*lift),sc=.399 if opened>.10 else 0,
            turn=.12*sin(4.28*t),wave=pulse("mini","wave",.57))
    effects(pose,t,hit)
    view=rig_camera(cam,u,t,hit)
    if cam in ("lan_face","li_face","close") and hit>0:
        dx=1.05 if cam=="lan_face" else -1.05
        view=(view[0]+dx,view[1]+.54,view[2],view[3]+dx,view[4]+.54,*view[5:])
    return pose.out(view)


def web_data(tl):
    scene=build()
    actions=lookup(tl)
    return scene.bundle([pose_at(scene,tl,f,actions) for f in range(tl["total_frames"])])


if __name__=="__main__":
    # 从本集目录加载本集的角色与布景，避免误用安装包里的初始模型。
    import json
    from pathlib import Path
    root=Path(__file__).resolve().parent
    timeline=json.loads((root/"timeline.json").read_text(encoding="utf-8-sig"))
    with (root/"web/scene.json").open("w",encoding="utf-8") as stream:
        json.dump(web_data(timeline),stream,ensure_ascii=False,separators=(",",":"),allow_nan=False)
