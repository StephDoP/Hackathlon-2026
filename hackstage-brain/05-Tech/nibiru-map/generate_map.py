"""CROWD PILOT | Render the NIBIRU road-first CSV map.

Run python generate_map.py --out ./rebuilt with the hack26 interpreter.
Input is the four editable CSVs plus map_meta.json in this directory.
No network or source picture is needed to draw or check the map.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
from collections import Counter
from functools import lru_cache
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

import networkx as nx
from PIL import Image, ImageDraw, ImageFont

PAGE = "https://nibiru.net/harta"
OFFICIAL = PAGE + "/harta-oficiala-2026-v2.webp"
OFFICIAL_HASH = "5f1f619de149cdba6c8ab66f31fe04abe3b1611696e8a0f34c6c469341ca9906"
SOURCE = "road-reference.png"
SOURCE_HASH = "0245af899c2fd77f89a15f4a962d8aea0cb3863da829565a091bed4798f04882"
X0, Y0, W, H = 0, 0, 1652, 1169
DEFAULT_SCALE = 0.375
PAPER = "#FFFFFF"
INK = "#101828"
EDGE = "#334155"
PATH = "#E2E8F0"
AUDIENCE = "#EDF2FF"
SEATING = "#9CB0D7"
MUTED = "#495D78"
STYLES = {
    1: ("stage_gate", "#2344A2", "Stages & gates"),
    2: ("safety", "#BF225D", "Safety & medical"),
    3: ("food", "#FFAC59", "Food & bars"),
    4: ("shop", "#8250BC", "Shops"),
    5: ("wc", "#65C9F0", "WC"),
    6: ("fun_sport", "#18B493", "Fun & sport"),
    7: ("other", "#606C80", "Other services"),
}

SITE, NODES, E, B, Z = [], [], [], [], {}


def load_plan(folder):
    """Read the three road tables first, then the building rows in ID order."""
    def rows(name):
        with (folder/name).open(encoding="utf-8-sig",newline="") as src:
            return list(csv.DictReader(src))
    meta=json.loads((folder/"map_meta.json").read_text(encoding="utf-8"))
    s=meta["metres_per_source_pixel"]
    assert s>0
    def point(p):
        return tuple(round(float(c)/s,6) for c in p)
    def polygon(data):
        return [point(p) for p in data]
    SITE[:] = polygon(meta["perimeter"])
    Z.clear()
    NODES.clear()
    E.clear()
    B.clear()
    for r in rows("zones.csv"):
        k=int(r["zone_id"][1:])
        assert k not in Z
        Z[k]=(r["name"],r["type"],polygon(json.loads(r["polygon"])))
    for r in sorted(rows("nodes.csv"), key=lambda v:int(v["node_id"])):
        assert int(r["node_id"])==len(NODES)
        NODES.append((r["name"],*point((r["x_m"],r["y_m"])),int(r["zone_id"][1:])))
    for r in rows("links.csv"):
        a,b=int(r["from_node"]),int(r["to_node"])
        assert a<b and r["link_id"]==f"{a}_{b}"
        path = polygon(meta["link_paths_m"].get(r["link_id"],[]))
        # Moving a node updates the endpoints of every attached path.
        path=[pos(a),*path[1:-1],pos(b)]
        E.append((a,b,int(r["zone_id"][1:]),float(r["width_m"])/s,path))
    for r in rows("buildings.csv"):
        key=r["building_id"]
        cls=int(r["move_class"])
        assert STYLES[cls][0]==r["category"],key
        shape=polygon(json.loads(r["polygon"]))
        n=int(r["node_id"]) if r["node_id"] else None
        label,size,angle=meta["label_styles"].get(key,[r["name"],14,0])
        B.append((key,r["name"],cls,int(r["zone_id"][1:]),n,shape,label,size,angle))
    return s


def validate(scale):
    issues=list(geometry_issues())
    assert not issues,"\n".join(issues)
    assert set(Z)==set(range(1,31)) and {r[2] for r in B}==set(STYLES)
    assert len(B)==len({r[0] for r in B}) and scale>0 and math.isfinite(scale)
    for code,_,cls,z,n,p,*_ in B:
        assert z in Z and (n is None or 0<=n<len(NODES)),code
        measures(p)
    g=graph()
    assert nx.is_connected(g)
    assert all(g.degree(i)==1 for i in range(14))
    assert all(g.degree(i)>=2 for i in range(14,len(NODES)))
    for a,b,z,width,path in E:
        assert distance(path)*scale>=12 and width>0,(a,b)
        assert all(locate(q,Z[z][2])>=0 for u,v in zip(path,path[1:]) for q in samples(u,v,[Z[z][2]])),(a,b,z)
    return g


def rect(x1, y1, x2, y2):
    return [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]


def measures(p):
    """Signed shoelace sum gives the true area and polygon centroid."""
    terms = [(x*v-y*u,x+u,y+v) for (x,y),(u,v) in sides(p)]
    a2 = sum(t[0] for t in terms)
    assert a2
    return abs(a2)/2, tuple(sum(t[0]*t[i] for t in terms)/(3*a2) for i in (1,2))


def sides(p):
    return zip(p,p[1:]+p[:1])


def sub(a,b):
    return a[0]-b[0], a[1]-b[1]


def cross(a,b):
    return a[0]*b[1] - a[1]*b[0]


def locate(q,p):
    """-1 outside, 0 boundary, +1 inside a simple polygon."""
    x,y = q
    v = -1
    for (a,b),(c,d) in sides(p):
        if (min(a,c)-1e-7 <= x <= max(a,c)+1e-7 and min(b,d)-1e-7 <= y <= max(b,d)+1e-7
                and abs((x-a)*(d-b)-(y-b)*(c-a)) < 1e-6):
            return 0
        if (b>y) != (d>y) and x < a+(c-a)*(y-b)/(d-b):
            v = -v
    return v


def crossing(a,b,c,d):
    """Parameters of the intersection of two finite line segments."""
    v,w = sub(b,a),sub(d,c)
    det = cross(v,w)
    if det:
        t,u = cross(sub(c,a),w)/det, cross(sub(c,a),v)/det
        if 0 <= t <= 1 and 0 <= u <= 1:
            return t,u
    return None


def samples(a,b,polys):
    """One exact test per interval between successive boundary intersections."""
    cuts = {0,1}
    for p in polys:
        for c,d in sides(p):
            if hit:=crossing(a,b,c,d):
                cuts.add(hit[0])
            elif cross(sub(c,a),sub(b,a)) == 0:
                k = int(b[0]==a[0])
                t = (c[k]-a[k])/(b[k]-a[k])
                if 0<t<1:
                    cuts.add(t)
    ts=sorted(cuts)
    for i,j in zip(ts,ts[1:]):
        if j-i > 1e-8:
            yield tuple(x + (y-x)*(i+j)/2 for x,y in zip(a,b))


def bounds(p):
    xs,ys=zip(*p)
    return min(xs),min(ys),max(xs),max(ys)


def overlap(p,q):
    a,b,c,d=bounds(p)
    e,f,g,h=bounds(q)
    if a>=g or c<=e or b>=h or d<=f:
        return None
    for first,second in ((p,q),(q,p)):
        for u,v in sides(first):
            for point in samples(u,v,[second]):
                if locate(point,second)>0:
                    return point
        centre=measures(first)[1]
        if locate(centre,first)>0 and locate(centre,second)>0:
            return centre
    return None



def corridors():
    for a,b,z,width,path in E:
        yield a,b,z,width

def polyline(a,b):
    return next(row[4] for row in E if row[:2]==(a,b))

def distance(path):
    return sum(math.dist(x,y) for x,y in zip(path,path[1:]))

def graph():
    g = nx.Graph()
    g.add_nodes_from(range(len(NODES)))
    for a,b,z,width in corridors():
        assert not g.has_edge(a,b), ("Repeated link",a,b)
        g.add_edge(a,b,zone=z,width=width)
    return g


def pos(i):
    return NODES[i][1:3]


def geometry_issues():
    objects = {row[0]:row[5] for row in B}
    areas = {f"Z{z:02}":v[2] for z,v in Z.items()}
    parts = list((objects|areas).items())
    for i,(tag,p) in enumerate(parts):
        if len(set(p)) != len(p):
            yield f"{tag} has repeated vertices"
        for a,b in sides(p):
            if any(locate(x,SITE)<0 for x in samples(a,b,[SITE])):
                yield f"{tag} outside perimeter on {a} to {b}"
            for u,v in sides(p):
                if a in (u,v) or b in (u,v):
                    continue
                if crossing(a,b,u,v):
                    yield f"{tag} crosses itself at {a} to {b} and {u} to {v}"
        for tag2,q in parts[:i]:
            if pt:=overlap(p,q):
                yield f"{tag} overlaps {tag2} near {pt}"
    for i,(name,x,y,z) in enumerate(NODES):
        if locate((x,y),Z[z][2])<0:
            yield f"node {i} {name} not in Z{z:02}"

    previous=[]
    shapes=list(areas.values())
    for a,b,z,width,pts in E:
        for u,v in zip(pts,pts[1:]):
            for tag,p in objects.items():
                if any(locate(x,p)>0 for x in samples(u,v,[p])):
                    yield f"{a}-{b} crosses {tag}"
            for c,d,s,t in previous:
                if (a,b)==(c,d):
                    continue
                hit=crossing(u,v,s,t)
                if hit and (0<hit[0]<1 or 0<hit[1]<1 or len({a,b,c,d})==4):
                    yield f"{a}-{b} crosses {c}-{d} near {u}"
            previous.append((a,b,u,v))
            for pt in samples(u,v,shapes):
                if all(locate(pt,p)<0 for p in shapes):
                    yield f"{a}-{b} off surface near {tuple(round(x) for x in pt)}"
                    break

def label_point(p):
    _,centre = measures(p)
    if locate(centre,p) == 1:
        return centre
    # Concave walkway. Put its label on a long interior cross-section.
    x0,y0,x1,y1=bounds(p)
    best = None
    for frac in [0.50,0.35,0.65,0.15,0.85]:
        for u,v in [((x0,y0+frac*(y1-y0)),(x1,y0+frac*(y1-y0))),
                    ((x0+frac*(x1-x0),y0),(x0+frac*(x1-x0),y1))]:
            for pt in samples(u,v,[p]):
                if locate(pt,p)==1:
                    candidate = (math.dist(pt,centre),pt)
                    if best is None or candidate < best:
                        best = candidate
    assert best
    return best[1]


def metric(p,scale):
    return [round(scale*x,6) for x in p]


def jsonpoly(p,scale):
    return json.dumps([metric(pt,scale) for pt in p],separators=(",",":"))


def contracts(scale):
    buildings, zones, nodes, links = [], [], [], []
    for code,name,cls,z,n,p,*_ in B:
        buildings.append([code,name,cls,STYLES[cls][0],f"Z{z:02}",
                          "" if n is None else n,*metric(measures(p)[1],scale),jsonpoly(p,scale)])
    for i,(name,x,y,z) in enumerate(NODES):
        kind = "gate" if i<2 else "venue" if i<14 else "junction"
        nodes.append([i,name,kind,*metric((x,y),scale),f"Z{z:02}"])
    for a,b,z,width in sorted(corridors()):
        length=round(distance(polyline(a,b))*scale,6)
        k = "gate" if a<2 else "walkway"
        links.append([f"{a}_{b}",a,b,length,round(width*scale,6),k,"",f"Z{z:02}"])
    for i,(name,kind,p) in Z.items():
        zid=f"Z{i:02}"
        a=round(measures(p)[0]*scale**2,6)
        ns=";".join(str(row[0]) for row in nodes if row[-1]==zid)
        ls=";".join(row[0] for row in links if row[-1]==zid)
        assert a>0 and (ns or ls)
        zones.append([zid,name,kind,a,round(4*a,6),round(5*a,6),
                      *metric(label_point(p),scale),jsonpoly(p,scale),ns,ls])
    return {
        "buildings.csv":("building_id,name,move_class,category,zone_id,node_id,x_m,y_m,polygon",buildings),
        "zones.csv":("zone_id,name,type,area_m2,amber_people,red_people,x_m,y_m,polygon,node_ids,link_ids",zones),
        "nodes.csv":("node_id,name,kind,x_m,y_m,zone_id",nodes),
        "links.csv":("link_id,from_node,to_node,length_m,width_m,kind,gate_width_m,zone_id",links),
    }


def write_tables(folder,scale):
    for file,(header,rows) in contracts(scale).items():
        with (folder/file).open("w",encoding="utf-8",newline="") as out:
            writer=csv.writer(out,lineterminator="\n")
            writer.writerow(header.split(","))
            writer.writerows(rows)


def fmt(number):
    return f"{number:.6f}".rstrip("0").rstrip(".") or "0"


def points(p,scale):
    return " ".join(",".join(fmt(x) for x in metric(pt,scale)) for pt in p)


@lru_cache(None)
def font(pixels,weight):
    windows = Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
    seg = {400:"segoeui.ttf",600:"seguisb.ttf",700:"segoeuib.ttf"}[weight]
    names = [str(windows/seg), "DejaVuSans-Bold.ttf" if weight>=600 else "DejaVuSans.ttf"]
    for path in names:
        try:
            return ImageFont.truetype(path,pixels)
        except OSError:
            pass
    from matplotlib.font_manager import findfont, FontProperties
    return ImageFont.truetype(findfont(FontProperties(family="DejaVu Sans",weight=weight)),pixels)


class Sheet:
    """One set of drawing instructions for a standalone SVG and its PNG preview."""
    def __init__(self,scale,clean,zoom=2):
        self.s = scale
        self.clean = clean
        self.box = (0,0,W,H) if clean else (-44,-64,2304,1296)
        x,y,w,h = self.box
        self.q = zoom
        self.image=Image.new("RGB",(w*zoom,h*zoom),PAPER)
        self.draw=ImageDraw.Draw(self.image)
        self.labels=[]
        self.svg=[
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w*zoom}" height="{h*zoom}" '
            f'viewBox="{" ".join(fmt(z*scale) for z in self.box)}" role="img" aria-labelledby="title description">',
            "<title id=\"title\">CROWD PILOT — SIMULATED FESTIVAL LAYOUT · NIBIRU 2026</title>",
            '<desc id="description">AI-assisted map using the supplied overhead reference and the official venue guide. '
            'Synthetic dimensions. Source https://nibiru.net/harta. '
            'Metres from the upper left of the clean image. X increases to the right and Y down.</desc>',
            f'<rect x="{fmt(x*scale)}" y="{fmt(y*scale)}" width="{fmt(w*scale)}" height="{fmt(h*scale)}" fill="#FFFFFF"/>',
        ]

    def xy(self,pt):
        return tuple(round((x-o)*self.q) for x,o in zip(pt,self.box))

    def group(self,name):
        self.svg.append(f'<g id="{name}">')

    def end(self):
        self.svg.append("</g>")

    def shape(self,pts,fill,stroke="none",width=0,attrs=""):
        self.svg.append(f'<polygon {attrs} points="{points(pts,self.s)}" fill="{fill}" '
                        f'stroke="{stroke}" stroke-width="{fmt(width*self.s)}" stroke-linejoin="round"/>')
        pixel=[self.xy(p) for p in pts]
        if fill!="none":
            self.draw.polygon(pixel,fill=fill)
        if width and stroke!="none":
            self.draw.line(pixel+[pixel[0]],stroke,max(1,round(width*self.q)),joint="curve")

    def line(self,a,b,colour,width=1):
        self.svg.append(f'<line x1="{fmt(a[0]*self.s)}" y1="{fmt(a[1]*self.s)}" '
                        f'x2="{fmt(b[0]*self.s)}" y2="{fmt(b[1]*self.s)}" '
                        f'stroke="{colour}" stroke-width="{fmt(width*self.s)}"/>')
        self.draw.line([self.xy(a),self.xy(b)],colour,max(1,round(width*self.q)))

    def text(self,at,title,size,colour=INK,weight=600,angle=0,left=False,tag="",limit=0):
        """Centred, unwrapped labels. The same font size and position are used in both outputs."""
        x,y=at
        f=font(round(size*self.q),weight)
        if limit:
            while f.getlength(title) > limit*self.q and size>9:
                size -= .5
                f=font(round(size*self.q),weight)
        w=f.getlength(title)/self.q
        if left:
            x+=w/2
        if angle:
            rotate=f' transform="rotate({angle} {fmt(x*self.s)} {fmt(y*self.s)})"'
        else:
            rotate=""
        anchor="start" if left else "middle"
        marker=f' data-owner="{escape(tag)}"' if tag else ""
        self.svg.append(f'<text{marker} x="{fmt((at[0] if left else x)*self.s)}" y="{fmt(y*self.s)}" '
                        f'font-family="Segoe UI, DejaVu Sans, sans-serif" font-weight="{weight}" '
                        f'font-size="{fmt(size*self.s)}" text-anchor="{anchor}" dominant-baseline="central" '
                        f'fill="{colour}"{rotate}>{escape(title)}</text>')
        # Draw on a local tile so a rotated word keeps a precise optical centre.
        a,b,c,d=f.getbbox(title)
        tile=Image.new("RGBA",(c-a+8,d-b+8))
        ImageDraw.Draw(tile).text((4-a,4-b),title,font=f,fill=colour)
        if angle:
            tile=tile.rotate(-angle,expand=True,resample=Image.Resampling.BICUBIC)
        dx,dy=self.xy((x,y))
        self.image.paste(tile,(dx-tile.width//2,dy-tile.height//2),tile)
        t=math.radians(angle)
        cc,ss=math.cos(t),math.sin(t)
        h=max((d-b)/self.q,size*.78)
        p=[(x+u*cc-v*ss,y+v*cc+u*ss) for u,v in rect(-w/2,-h/2,w/2,h/2)]
        self.labels.append((tag+" "+title,p))

    def save(self,folder,name):
        for i,(title,p) in enumerate(self.labels):
            for other,q in self.labels[:i]:
                assert overlap(p,q) is None,(title,other)
            x,y,w,h=self.box
            assert all(x<=a<=x+w and y<=b<=y+h for a,b in p),title
        content="\n".join(self.svg+["</svg>",""])
        ET.fromstring(content)
        (folder/f"{name}.svg").write_text(content,encoding="utf-8")
        self.image.save(folder/f"{name}.png",compress_level=7)


def label_buildings(sheet):
    adjusted = {
        "B02":((1471,181),134),"B05":((339,123),36),"B29":((1252,367),38),
        "B30":((1342,476),37),"B48":((464,79),119),"B54":((1174,533),34),
    }
    for code,name,cls,z,n,shape,short,size,angle in B:
        if not short or code=='B05':
            continue
        x1,y1,x2,y2=bounds(shape)
        centre=measures(shape)[1]
        (x,y),limit = adjusted.get(code,(centre,(y2-y1 if abs(angle)==90 else x2-x1)-6))
        lines=short.split("|")
        for j,line in enumerate(lines):
            at=(x,y+(j-(len(lines)-1)/2)*size*1.14)
            sheet.text(at,line,size,PAPER if cls in (1,2,4,7) else INK,700,angle,tag=code,limit=limit)
    arena_x,arena_y=label_point(Z[3][2])
    for id_,x,y,t,sz,colour in [
        ("B05",236,94,"Gate 1",25,STYLES[1][1]),
        ("B05",236,119,"Railway",17,MUTED),
        ("B06",1509,1084,"Henri Coandă",16,MUTED),
        ("B19",737,80,"Food court",20,INK),
        ("B20",1003,76,"Food court",20,INK),
        ("B40",997,495,"Fashion Street",15,INK),
        ("B44",538,289,"Shops",15,INK),
        ("B53",781,272,"Padel",15,INK),
        ("",203,762,"Museum of",24,"#0E594E"),
        ("",203,792,"the Planets",24,"#0E594E"),
        ("",arena_x,arena_y-15,"Arena",25,"#354D88"),
        ("",arena_x,arena_y+15,"Audience",19,"#526A9E"),
        ("",585,215,"North promenade",19,MUTED),
        ("",954,807,"Arena approach",19,MUTED),
    ]:
        sheet.text((x,y),t,sz,colour,600,tag=id_)
    sheet.text((1417,257),"Audience",16,"#354D88",600,32)
    sheet.text((1618,582),"Beach side",18,MUTED,600,90)


def key(sheet):
    x=1742
    sheet.shape(rect(1692,-64,2260,1232),"#F6F8FC")
    sheet.line((1692,-64),(1692,1232),"#D5DDEA",2)
    sheet.text((x,21),"CROWD PILOT",26,STYLES[1][1],700,left=True)
    sheet.text((x,108),"NIBIRU",84,INK,700,left=True)
    sheet.text((x,179),"Festival map   /   2026",33,MUTED,400,left=True)
    sheet.line((x,236),(2214,236),"#CAD4E4",2)
    sheet.text((x,285),"BUILDING CLASSES",21,MUTED,700,left=True)
    for i,(category,colour,label) in STYLES.items():
        y=350+(i-1)*68
        sheet.shape(rect(x,y-23,x+59,y+23),colour)
        sheet.text((x+29.5,y),str(i),26,PAPER if i in (1,2,4,7) else INK,700)
        sheet.text((x+82,y),label,30,INK,600,left=True)
    sheet.line((x,819),(2214,819),"#CAD4E4",2)
    for j,(label,colour,border) in enumerate([
        ("Pedestrian routes",PATH,"#C5D0DF"),("Audience areas",AUDIENCE,SEATING),
        ("Open attraction","#E3F8F3","#7DBFAF")]):
        y=876+j*54
        sheet.shape(rect(x,y-15,x+59,y+15),colour,border,1.5)
        sheet.text((x+82,y),label,25,EDGE,600,left=True)
    sheet.line((x,1044),(2214,1044),"#CAD4E4",2)
    sheet.text((x,1093),"SIMULATED LAYOUT",23,STYLES[1][1],700,left=True)
    sheet.text((x,1136),"AI-assisted trace  /  nibiru.net/harta",20,MUTED,400,left=True)
    sheet.text((x,1170),"Approximate scale and walking routes",20,MUTED,400,left=True)


def draw_map(folder,scale,clean=False,roads_only=False):
    sheet=Sheet(scale,clean)
    sheet.group("site-boundary")
    sheet.shape(SITE,PAPER,EDGE,2.4)
    sheet.end()
    for group,ids,fill,edge,weight in [
        ("walkways",[1,2,*range(15,31)],PATH,"none",0),
        ("audience-areas",range(3,8),AUDIENCE,SEATING,2),
        ("service-areas",[8,9,10,11,12,14],PATH,"none",0),
        ("open-attractions",[13],"#E3F8F3","#7DBFAF",2),
    ]:
        sheet.group(group)
        for z in ids:
            sheet.shape(Z[z][2],fill,edge,weight,f'id="Z{z:02}"')
        sheet.end()
    if roads_only:
        sheet.save(folder,"map_roads")
        return []
    sheet.group("buildings")
    for cls,(category,colour,_) in STYLES.items():
        sheet.group(f"class-{cls}")
        for code,name,c,z,n,shape,*_ in B:
            if c==cls:
                attrs=(f'id="{code}" data-class="{cls}" data-category="{category}" '
                       f'data-zone="Z{z:02}" aria-label="{escape(name)}"')
                sheet.shape(shape,colour,EDGE,1.3,attrs)
        sheet.end()
    sheet.end()
    if not clean:
        sheet.group("labels")
        label_buildings(sheet)
        sheet.end()
        sheet.group("legend")
        key(sheet)
        sheet.end()
    sheet.save(folder,"map_clean" if clean else "map")
    return sheet.labels

def reference(folder):
    local = folder/"source"/SOURCE
    if local.is_file():
        return local
    external = Path(os.environ.get("HACK_DATA", Path.home()/"hack-data"))/"map"/"source"/local.name
    return external if external.is_file() else local




def inspector(folder,scale):
    """Local reference slider and building inspector. The PNG stays outside git."""
    # The source shares the same crop and aspect ratio as the two map layers.
    parts=(folder/"map.svg").read_text(encoding="utf-8").split('<g id="site-boundary">',1)[1]
    shapes='<g id="site-boundary">'+parts.split('<g id="legend">',1)[0]
    net=[]
    for a,b,z,width,path in E:
        net.append(f'<polyline points="{points(path,scale)}"><title>{a} ↔ {b} · Z{z:02}</title></polyline>')
    for i,(name,x,y,z) in enumerate(NODES):
        x,y=metric((x,y),scale)
        net.append(f'<circle cx="{x}" cy="{y}" r="{(9 if i<14 else 6)*scale}" '
                   f'fill="{"#1E40AF" if i<14 else "#FFF"}"><title>{i} · {escape(name)}</title></circle>')
    html="""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NIBIRU · Map comparison</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#101828;background:#f3f6fb;font:15px "Segoe UI",sans-serif}
main{width:min(97vw,1580px);margin:0 auto;padding:16px 0}
header,section,footer{display:flex;align-items:center;gap:12px 19px;flex-wrap:wrap}
header{justify-content:space-between}h1{font-size:clamp(20px,2.1vw,30px);margin:.1em 0}
strong,a{color:#2344a2}a{text-underline-offset:3px}section{margin:12px 0}
label{display:inline-flex;align-items:center;gap:6px;cursor:pointer}
input{accent-color:#2344a2}input[type=range]{width:clamp(90px,18vw,340px)}
button{border:1px solid #bac9df;background:white;color:#2344a2;border-radius:6px;font:inherit;font-weight:600;padding:7px 13px;cursor:pointer}
button:hover:enabled{background:#e8eefb}button:disabled{opacity:.42;cursor:default}
button:focus-visible,input:focus-visible{outline:2px solid #2344a2;outline-offset:3px}
#progress{min-width:6em;font-variant-numeric:tabular-nums}
#buildingControls{padding:9px 0;border-top:1px solid #cbd6e6;gap:8px 12px}
#next{color:white;background:#2344a2;border-color:#2344a2}#next:hover:enabled{background:#193483}
#stage #buildings polygon.current{stroke:#101828;stroke-width:1.55}
#stage{display:block;width:100%;height:auto;max-height:calc(100vh - 244px);min-height:290px;background:white;border:1px solid #cbd6e6}
footer{padding-top:10px;font-size:14px;color:#425675;justify-content:space-between}output{color:#2344a2;font-weight:600}
#buildings polygon:hover,#buildings polygon:focus{stroke:#101828;stroke-width:1.6;outline:none}
#labels,#reference{pointer-events:none}
#network{stroke-linejoin:round;stroke-linecap:round}#network polyline{pointer-events:stroke}
@media(max-width:850px){section,header{gap:7px 12px}#stage{min-height:0;max-height:none}button{padding:6px 9px}body{font-size:14px}}
</style>
<main>
<header><h1>NIBIRU 2026 &nbsp; / &nbsp; Map comparison</h1><strong>CROWD PILOT &nbsp; · &nbsp; AI-ASSISTED SIMULATION</strong></header>
<section>
<button id="original">Road reference</button>
<label>Map opacity <input type="range" min="0" max="100" value="100" id="amount"><output id="pct">100%</output></label>
<button id="model">2D map</button>
<label><input type="checkbox" id="showText" checked> Labels</label>
<label><input type="checkbox" id="showLinks"> Pedestrian network</label>
<label><input type="checkbox" id="showZones"> Zone outlines</label>
</section>
<section id="buildingControls" aria-label="Building order">
<button id="roads">Roads only</button>
<button id="prev" aria-label="Remove the last building">− Back</button>
<button id="next" aria-label="Add the next building">+ Add block</button>
<label>Blocks <input id="count" type="range" min="0" value="0" step="1"><output id="progress"></output></label>
<button id="all">Show all</button>
</section>
"""
    w,h=metric((W,H),scale)
    html+=f'<svg id="stage" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
    html+=f'<defs><clipPath id="frame"><rect width="{w}" height="{h}"/></clipPath></defs>'
    html+='<g clip-path="url(#frame)">'
    try:
        ref = Path(os.path.relpath(reference(folder),folder)).as_posix()
    except ValueError:
        ref = reference(folder).as_uri()
    html+=(f'<image id="reference" href="{escape(ref)}" '
           f'x="0" y="0" width="{w}" height="{h}"/>')
    html+=f'<g id="trace"><rect width="{w}" height="{h}" fill="#FFF"/>{shapes}</g>'
    html+=f'<g id="network" style="display:none" fill="none" stroke="#122744" stroke-width="{scale*3.4}">{"".join(net)}</g></g></svg>'
    html+="""
<footer><output id="details" aria-live="polite">Roads and activity areas</output>
<span>Team reference · <a href="https://nibiru.net/harta">NIBIRU venue guide</a> · Approximate dimensions</span></footer>
</main>
<script>
const byId=id=>document.getElementById(id);
const blocks=Array.from(document.querySelectorAll('#buildings polygon')).sort((a,b)=>a.id.localeCompare(b.id,'en',{numeric:true}));
const labels=document.querySelectorAll('#labels text');
const count=byId('count');
count.max=blocks.length;
function describe(p){
  byId('details').value=p.id+'   ·   '+p.getAttribute('aria-label')+'   ·   Class '+p.dataset.class+'   ·   '+p.dataset.zone;
}
function update(){
  const opacity=Number(byId('amount').value);
  byId('trace').style.opacity=opacity/100;
  byId('trace').style.pointerEvents=opacity?'':'none';
  byId('pct').value=opacity+'%';
  byId('labels').style.display=byId('showText').checked&&Number(count.value)>0?'':'none';
  byId('network').style.display=byId('showLinks').checked?'':'none';
  document.querySelectorAll('polygon[id^="Z"]').forEach(p=>{
    p.style.stroke=byId('showZones').checked?'#526D96':'';
    p.style.strokeWidth=byId('showZones').checked?'0.65':'';
  });
}
function step(n){
  n=Math.max(0,Math.min(n,blocks.length));
  count.value=n;
  const visible=new Set(blocks.slice(0,n).map(p=>p.id));
  blocks.forEach((p,i)=>{
    p.style.display=i<n?'':'none';
    p.classList.toggle('current',i===n-1&&n<blocks.length);
  });
  labels.forEach(t=>{t.style.display=!t.dataset.owner||visible.has(t.dataset.owner)?'':'none'});
  byId('prev').disabled=n===0;
  byId('next').disabled=n===blocks.length;
  byId('progress').value=n+' / '+blocks.length;
  if(n>0&&n<blocks.length)describe(blocks[n-1]);
  else byId('details').value=n?'Select a block for its name, class and zone.':'Roads and activity areas · Add the first block to begin.';
  update();
}
function moveTo(n){
  if(Number(byId('amount').value)===0)byId('amount').value=100;
  step(n);
}
document.querySelectorAll('input').forEach(el=>el.addEventListener('input',el===count?()=>moveTo(Number(count.value)):update));
byId('original').onclick=()=>{byId('amount').value=0;update()};
byId('model').onclick=()=>{byId('amount').value=100;update()};
byId('roads').onclick=()=>moveTo(0);
byId('all').onclick=()=>moveTo(blocks.length);
byId('prev').onclick=()=>moveTo(Number(count.value)-1);
byId('next').onclick=()=>moveTo(Number(count.value)+1);
blocks.forEach(p=>{
  p.setAttribute('tabindex','0');
  ['focus','click','pointerenter'].forEach(evt=>p.addEventListener(evt,()=>describe(p)));
});
byId('reference').addEventListener('error',()=>{
  byId('original').disabled=byId('amount').disabled=true;
  byId('original').textContent='Reference PNG unavailable';
  byId('amount').value=100;
  update();
});
step(0);
</script></html>"""
    (folder/"compare.html").write_text(html,encoding="utf-8")


def verify_files(folder,scale):
    """Round-trip the actual exports. All three SVG files must match the CSV geometry."""
    for fname,(header,expected) in contracts(scale).items():
        with (folder/fname).open(encoding="utf-8",newline="") as src:
            reader=csv.reader(src)
            assert next(reader)==header.split(",")
            assert list(reader)==[[str(v) for v in row] for row in expected],fname
    for name in ("map","map_clean","map_roads"):
        root=ET.parse(folder/f"{name}.svg").getroot()
        ids=[e.attrib["id"] for e in root.iter() if "id" in e.attrib]
        assert len(set(ids))==len(ids)
        lookup={e.attrib["id"]:e for e in root.iter() if "id" in e.attrib}
        if name=="map_roads":
            assert "buildings" not in lookup and not any(code in lookup for code,*_ in B)
        for code,_,cls,_,_,p,*_ in (B if name!="map_roads" else []):
            elem=lookup[code]
            assert elem.attrib["points"]==points(p,scale)
            assert elem.attrib["fill"]==STYLES[cls][1]
        for z,(_,_,p) in Z.items():
            assert lookup[f"Z{z:02}"].attrib["points"]==points(p,scale)
        if name!="map":
            assert not list(root.iter("{http://www.w3.org/2000/svg}text"))
        with Image.open(folder/f"{name}.png") as image:
            assert image.size==(int(root.get("width")),int(root.get("height")))
            image.verify()


def generate(folder,scale=DEFAULT_SCALE):
    g=validate(scale)
    folder=Path(folder).resolve()
    folder.mkdir(parents=True,exist_ok=True)
    draw_map(folder,scale,clean=True,roads_only=True)
    draw_map(folder,scale,clean=True)
    labels=draw_map(folder,scale)
    inspector(folder,scale)
    write_tables(folder,scale)
    verify_files(folder,scale)
    histogram=Counter(row[2] for row in B)
    meta={
        "title":"CROWD PILOT — SIMULATED FESTIVAL LAYOUT",
        "file":"map_clean.png", "vector":"map_clean.svg", "road_map":"map_roads.svg",
        "width_m":metric((W,H),scale)[0],"height_m":metric((W,H),scale)[1],
        "image_size_px":[2*W,2*H],
        "origin":"top left of map_clean, x right, y down",
        "metres_per_source_pixel":scale,"metres_per_clean_png_pixel":scale/2,
        "official_page":PAGE,"official_illustration":OFFICIAL,"official_sha256":OFFICIAL_HASH,
        "source_file":SOURCE,"source_sha256":SOURCE_HASH,
        "source_size_px":[W,H],"source_crop_xywh_px":[X0,Y0,W,H],
        "source_to_map":"x_m = u_px * metres_per_source_pixel, y_m = v_px * metres_per_source_pixel",
        "provenance":"AI-assisted trace of the supplied top-down road view. The official venue guide informed the activity classes. The reference has no scale bar. The metric scale, simplified footprint edges, zone boundaries, access points and link widths are synthetic estimates.",
        "aggregation":"A block is a simplified footprint, sometimes serving several adjacent vendors. Smaller facilities can share an access point. Only gate and venue nodes are active origins and destinations.",
        "simulation_only":True,"perimeter":[metric(pt,scale) for pt in SITE],
        "link_paths_m":{f"{a}_{b}":[metric(p,scale) for p in path] for a,b,z,w,path in E},
        "label_styles":{key:[label,size,angle] for key,*_,label,size,angle in B},
        "classes":{i:dict(category=c,hex=col,description=lbl,count=histogram[i]) for i,(c,col,lbl) in STYLES.items()},
        "layout_rules":{"fixed":[1],"restricted":[2],"movable":[3,4,5,6,7]},
        "gate_nodes":[0,1],"venue_nodes":list(range(2,14)),
        "geometry_validation":{"buildings":len(B),"zones":len(Z),"nodes":len(g),
            "links":g.number_of_edges(),"connected":nx.is_connected(g),
            "min_length_m":min(r[3] for r in contracts(scale)["links.csv"][1]),
            "overlaps":0,"off_zone_links":0,"labels_checked":len(labels)},
    }
    (folder/"map_meta.json").write_text(json.dumps(meta,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("CROWD PILOT | SIMULATED | NIBIRU 2026")
    print("Map folder:",folder)
    print("Roads:",folder/"map_roads.svg")
    print("Presentation:",folder/"map.png")
    print("Overlay:",folder/"map_clean.svg")
    print("CSV files:",", ".join(contracts(scale)))
    print("Geometry verified:",meta["geometry_validation"])
    source=reference(folder)
    if source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest()==SOURCE_HASH:
        print("Road reference verified. Comparison:",folder/"compare.html")
    else:
        print("Optional comparison needs source/road-reference.png. The map and CSV files are standalone.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path(__file__).parent,help="Local map output directory")
    parser.add_argument("--m-per-px",type=float,default=None,help="Assumed metres per pixel in the 1652 × 1169 reference")
    args=parser.parse_args()
    source_scale=load_plan(Path(__file__).resolve().parent)
    generate(args.out,source_scale if args.m_per_px is None else args.m_per_px)

