"""两条路线共用的造型工具。Z 朝上，人物看向 −Y，局部欧拉角按 X、Y、Z 顺序旋转。"""
from math import cos, sin, sqrt, pi
from functools import lru_cache

ZERO = (0, 0, 0)
ONE = (1, 1, 1)


def clamp(x):
    return min(1.0, max(0.0, x))


def ease(x):
    x = clamp(x)
    return x*x*(3-2*x)


def blend(a, b, t):
    return tuple(x+(y-x)*t for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def normalized(v):
    size = sqrt(sum(x*x for x in v)) or 1
    return tuple(x/size for x in v)


def trs(p, r, scale=1.0):
    a, b, c = p
    sx, sy, sz = [sin(t) for t in r]
    cx, cy, cz = [cos(t) for t in r]

    def project(v):
        x, y, z = v
        y, z = cx*y-sx*z, sx*y+cx*z
        x, z = cy*x+sy*z, -sy*x+cy*z
        return a+scale*(cz*x-sz*y), b+scale*(sz*x+cz*y), c+scale*z

    return project


@lru_cache(maxsize=128)
def circle(n):
    return tuple((cos(2*pi*i/n), sin(2*pi*i/n)) for i in range(n))


def rings_faces(n, count):
    return [(i*n+j, i*n+(j+1)%n, (i+1)*n+(j+1)%n, (i+1)*n+j)
            for i in range(count-1) for j in range(n)]


def xyz(v):
    return (v, v, v) if isinstance(v, (int, float)) else tuple(v)


def rounded(v):
    return [round(k, 6) for k in v]


class Stage:
    """每个可动部件是一组。同组同材质的碎件合并绘制。"""
    def __init__(self):
        self.nodes, self.ids, self.geo = [], {}, {}
        self.empty("world")

    def empty(self, name, parent=None, p=ZERO, r=ZERO, sc=1):
        if name in self.ids:
            raise ValueError("重复部件 " + name)
        i = len(self.nodes)
        self.ids[name] = i
        self.nodes.append(dict(name=name, parent=(0 if i else -1) if parent is None else parent,
                               p=tuple(p), r=tuple(r), sc=xyz(sc)))
        return i

    def mesh(self, parent, verts, faces, c, smooth=False):
        key = (parent or 0, c, bool(smooth))
        if key not in self.geo:
            self.geo[key] = dict(node=key[0], mat=c, smooth=bool(smooth), vertices=[], triangles=[])
        g = self.geo[key]
        vs, ts = g["vertices"], g["triangles"]
        base = len(vs)//3
        for v in verts:
            vs.extend(rounded(v))
        for face in faces:
            a = face[0]+base
            for i in range(1, len(face)-1):
                ts.extend((a, base+face[i], base+face[i+1]))

    def box(self, parent, p, size, c, bevel=0, r=ZERO):
        h = [v/2 for v in xyz(size)]
        move = trs(p, r)
        d = min(max(0, bevel), min(h)*.96)
        if d < .003:
            verts = [move((u*h[0], v*h[1], w*h[2])) for w in (-1,1)
                     for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
            faces = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(4,7,3,0),(1,2,6,5),(2,3,7,6)]
            self.mesh(parent, verts, faces, c)
            return
        # 六片表面向内偏移，窄边形成很薄的高光，不把积木磨成圆球。
        inner = [half-d for half in h]
        verts, faces, ids = [], [], {}
        def corner(v):
            key = tuple(v)
            if key not in ids:
                q = [max(-m, min(m, t)) for m,t in zip(inner,v)]
                normal = normalized([v[i]-q[i] for i in range(3)])
                ids[key] = len(verts)
                verts.append(move([q[i]+d*normal[i] for i in range(3)]))
            return ids[key]
        for axis in range(3):
            u,v = (axis+1)%3,(axis+2)%3
            for side in (-1,1):
                grid = []
                for y in (-h[v], -inner[v], inner[v], h[v]):
                    for x in (-h[u], -inner[u], inner[u], h[u]):
                        co = [0]*3
                        co[axis], co[u], co[v] = side*h[axis], x*side, y
                        grid.append(corner(co))
                for j in (0,4,8):
                    for i in range(j,j+3):
                        faces.append((grid[i],grid[i+1],grid[i+5],grid[i+4]))
        self.mesh(parent, verts, faces, c)

    def tube(self, parent, a, b, rad, c, segments=12, top=None):
        w = normalized([y-x for x,y in zip(a,b)])
        u = normalized(cross((0,1,0) if abs(w[1]) < .96 else (1,0,0),w))
        v = cross(w,u)
        top = rad if top is None else max(.0001, top)
        verts = [tuple(p[i]+r*(u[i]*cx+v[i]*sy) for i in range(3))
                 for p, r in ((a,rad),(b,top)) for cx,sy in circle(segments)]
        self.mesh(parent,verts,rings_faces(segments,2),c, True)
        self.mesh(parent,verts, [tuple(range(segments-1,-1,-1)),tuple(range(segments,2*segments))],c)

    def ball(self, parent, p, size, c, r=ZERO, segments=16):
        h = [k*.5 for k in xyz(size)]
        move = trs(p,r)
        stacks = max(4, segments//2)
        verts = []
        for i in range(stacks+1):
            lat = pi*(i/stacks-.5)
            xy = max(.0001, cos(lat))
            verts.extend(move((a*h[0]*xy,b*h[1]*xy,h[2]*sin(lat))) for a,b in circle(segments))
        self.mesh(parent, verts,rings_faces(segments,stacks+1),c,True)

    def stroke(self, parent, pts, rad, c, segments=8):
        for a,b in zip(pts,pts[1:]):
            self.tube(parent,a,b,rad,c,segments)
        for pt in pts:
            self.ball(parent,pt,rad*2,c,segments=segments)

    def bundle(self, frames):
        return {"nodes":self.nodes, "geometry":list(self.geo.values()),"frames":frames}


class Pose:
    def __init__(self, s):
        self.stage = s
        self.updates = {}

    def move(self, name, p=None, r=None, sc=None):
        i = self.stage.ids[name]
        defaults = self.stage.nodes[i]
        pv, rv, sv = self.updates.get(i, (defaults['p'], defaults['r'], defaults['sc']))
        self.updates[i] = (p if p is not None else pv, r if r is not None else rv,
                           xyz(sc) if sc is not None else sv)

    def out(self, cam):
        return {"cam":rounded(cam),
                "moves":[[i, *rounded(p), *rounded(r), *rounded(sc)]
                         for i,(p,r,sc) in self.updates.items()]}
