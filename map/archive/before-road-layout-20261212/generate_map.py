"""CROWD PILOT | 2026 NIBIRU 2D plan, in local simulation metres.

Run with hack26 Python.  No network, source image, or GIS software is needed.
    python generate_map.py
    python generate_map.py --out ./test-map --m-per-px 0.30

All coordinates in the compact drawing tables refer to a window of the official
3840 x 2016 illustration, cropped at (1480,335). This is a schematic trace.
The metric conversion, boundaries, corridor widths and paths are modelling
choices. Do not infer surveyed dimensions, crowd limits or evacuation guidance.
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
SOURCE = PAGE + "/harta-oficiala-2026-v2.webp"
SOURCE_HASH = "5f1f619de149cdba6c8ab66f31fe04abe3b1611696e8a0f34c6c469341ca9906"
X0, Y0, W, H = 1480, 335, 2050, 1570
DEFAULT_SCALE = 0.30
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
# The two access tents, western lawn and east shop define the footprint.
# Areas beyond the access tents are shown for orientation only.
SITE = [(211,116),(297,116),(465,66),(633,66),(954,212),
        (1456,213),(1730,166),(1952,241),(2030,450),(2030,561),
        (1876,687),(1816,987),(1830,1360),(1818,1556),
        (1648,1556),(1612,1480),(1193,1470),(898,1442),
        (691,1505),(259,1550),(121,1532),(56,1468),
        (22,1290),(22,739),(88,310),(115,275),(115,204),(211,204)]
# Main OD nodes 0..13. PedNStream treats every one as a source and a sink.
# Each venue has one short access branch, never any through traffic.
# Number, label, x, y, zone. Gate 1 is on the railway side, Gate 2 on Henri Coandă.
NODES = [
    ("Gate 1 · railway",300,207,1),
    ("Gate 2 · Henri Coandă",1680,1260,2),
    ("Nibiru Arena",1110,1100,3),
    ("Central Stage",1692,416,4),
    ("Berăria Nibiru",311,380,5),
    ("The Fool",1467,914,6),
    ("Piațeta Nibiru",1390,779,7),
    ("North food court",1127,313,8),
    ("Food & Fashion Street",1128,523,9),
    ("WC · Berăria",205,351,10),
    ("WC · Central Stage",1440,319,11),
    ("WC · Arena",1305,1100,12),
    ("Museum of the Planets",371,975,13),
    ("Hype Play",1535,1100,14),
    ("West check-in",403,207,1),                 # 14
    ("West promenade",437,350,15),
    ("Berăria turn",311,313,16),
    ("West circle",430,585,17),
    ("Amusement park",640,350,15),
    ("Sports crossing",1000,350,15),
    ("North arcade",1210,350,18),                # 20
    ("North-east arcade",1440,390,18),
    ("Central forecourt",1570,429,18),
    ("Supermarket",1668,570,19),
    ("East promenade",1685,817,19),
    ("East check-in",1678,1026,2),
    ("Padel bend",1000,495,20),
    ("Market west",968,595,20),
    ("Market north-west",1185,451,21),
    ("Market north-east",1388,449,21),
    ("Fashion Street",1404,595,22),              # 30
    ("Piațeta north",1484,701,22),
    ("Market centre",1128,595,30),
    ("Comedy turn",1527,929,22),
    ("Hype Play turn",1535,1026,23),
    ("South market",999,714,24),
    ("Garden north",1172,729,24),
    ("Theatre turn",1349,698,24),
    ("Arena east",1305,1026,23),
    ("Arena entrance",1110,1026,23),
    ("Arena west",1000,1026,23),                # 40
    ("West bar",863,1026,23),
    ("Bar promenade",1000,880,25),
    ("Garden circle",1100,880,26),
    ("Comedy west",1281,880,26),
    ("Planet circle",489,946,27),
    ("Planet walk",644,1082,27),
    ("VIP west",863,1157,27),
    ("Lawn bend",839,755,28),
    ("Bus turn",874,595,28),
]
# A zone owns each physical link once. Reverse travel is added by PedNStream.
# Widths are in drawing units like all other geometry and scale with the map.
ROUTES = [
    (1, 38, "0 14 15"), (2, 45, "1 25"),
    (15, 48, "15 18 19"), 
    (16, 29, "4 16 15"), (16, 27, "16 9"),
    (17, 32, "15 17 45"), (17, 27, "17 49"),
    (18, 46, "19 20 21 22 3"), (18, 26, "20 7"), (18, 27, "21 10"),
    (19, 42, "22 23 24 25"),
    (20, 33, "19 26 27"),
    (21, 27, "26 28 29 21"),
    (22, 38, "29 30 31 33 34"), (22, 22, "33 5"),
    (23, 36, "25 34 38 39 40 41"), (23, 30, "34 13"),
    (23, 36, "39 2"), (23, 24, "38 11"),
    (24, 28, "35 36 37 31"), (24, 28, "37 6"),
    (25, 28, "27 35 42 40"),
    (26, 22, "42 43 44 38"), (26, 22, "36 43"),
    (27, 30, "45 46 47 41"), (27, 26, "45 12"),
    (28, 29, "45 48 49 27"),
    (29, 24, "15 49"),
    (30, 24, "27 32 30"), (30, 20, "32 8"),
]

def rect(x1, y1, x2, y2):
    return [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]


def poly(*xy):
    assert len(xy) % 2 == 0
    return list(zip(xy[::2],xy[1::2]))


# Stable ID, name, class, zone served, optional public access node,
# footprint, short printed label, type size in trace units and rotation.
# Rows of small concessions are represented by their joint footprint.
B = []
def add(i, name, cls, z, n, p, label="", size=24, angle=0):
    B.append((f"B{i:02}", name, cls, z, n, p, label, size, angle))


add(1,"Nibiru Arena",1,3,2,poly(868,1340,979,1340,1010,1319,1194,1319,
    1224,1340,1338,1340,1338,1397,1230,1397,1211,1440,991,1440,970,1397,868,1397),
    "A   Nibiru Arena",42)
add(2,"Central Stage",1,4,3,poly(1726,207,1920,343,1868,419,1674,283),"B   Central Stage",26,35)
add(3,"Berăria Nibiru",1,5,4,rect(211,439,388,517),"C   Berăria",29)
add(4,"The Fool",1,6,5,rect(1352,942,1493,1000),"D   The Fool",22)
add(5,"Gate 1 · railway",1,1,0,rect(232,126,300,269),"Gate 1",30,-90)
add(6,"Gate 2 · Henri Coandă",1,2,1,rect(1619,1260,1755,1328),"Gate 2",31)
add(7,"Piațeta Nibiru",1,7,6,rect(1290,748,1356,851),"Piațeta",22,-90)
add(8,"The Bus",1,17,49,rect(561,622,689,681),"The Bus",25)
add(9,"Domeniile Mitroi",1,15,18,rect(717,254,829,305),"Mitroi",25)
add(10,"Pizza Mafia",1,20,27,rect(870,516,951,562),"Pizza|Mafia",18)
add(11,"Eclipse",1,30,32,rect(1148,485,1209,565),"Eclipse",20,-90)

add(12,"Hospital",2,17,None,rect(82,546,207,702),"Hospital",25)
add(13,"Police · railway",2,1,None,rect(305,246,381,287),"Police",21)
add(14,"Medical · Central Stage",2,4,None,rect(1590,238,1659,289),"Med",22)
add(15,"Medical · bar promenade",2,25,None,rect(906,953,972,1003),"Med",22)
add(16,"Medical · east promenade",2,2,None,rect(1721,1045,1794,1096),"Med",22)
add(17,"Medical · beach entrance",2,2,None,rect(1719,1192,1783,1240),"Med",22)
add(18,"Police · beach entrance",2,2,None,rect(1763,1271,1810,1330),"Police",17,-90)

add(19,"Food corner · north-west",3,8,7,rect(850,251,977,304),"Food",25)
add(20,"Food corner · north",3,8,7,rect(1037,248,1192,290),"Food",23)
add(21,"Food corner · north-east",3,8,7,rect(1203,248,1378,293),"Food",23)
add(22,"Food corner · park",3,15,18,rect(531,277,686,310),"Food",20)
add(23,"Sports bar",3,29,49,rect(771,398,870,449),"Bar",24)
add(24,"Courtside cafés",3,20,26,poly(1035,396,1154,396,1089,450,1035,450),"Café",21)
add(25,"Market · north food",3,9,8,rect(1218,480,1348,536),"Food",24)
add(26,"Market · cafés",3,9,8,rect(1218,543,1351,570),"Cafés",19)
add(27,"Market · south food",3,9,8,rect(1026,655,1145,692),"Food",22)
add(28,"Market · south bars",3,9,8,rect(1208,655,1338,683),"Bar",20)
add(29,"Market · east food",3,22,31,poly(1430,498,1464,468,1559,563,1523,597),"Food",23,45)
add(30,"East food court",3,22,31,rect(1515,620,1615,702),"Food",25)
add(31,"Piațeta bars",3,22,33,rect(1531,788,1633,834),"Bar",23)
add(32,"East terrace bar",3,19,24,rect(1744,731,1822,774),"Bar",22)
add(33,"Bar · The Bus",3,17,49,rect(737,613,808,670),"Bar",22)
add(34,"Lawn bar",3,25,42,rect(892,727,972,785),"Bar",24)
add(35,"Arena west bar",3,23,41,rect(897,1064,968,1133),"Bar",23)
add(36,"Arena west VIP bar",3,3,2,rect(892,1200,966,1281),"Bar",22)
add(37,"Arena east VIP bar",3,3,2,rect(1250,1193,1320,1278),"Bar",22)
add(38,"Bar · Berăria",3,5,4,rect(345,357,390,426),"Bar",20,-90)

add(39,"Supermarket",4,19,23,rect(1856,448,1998,561),"Supermarket",25)
add(40,"Fashion Street · west",4,30,32,rect(1027,615,1188,649),"Fashion St",22)
add(41,"Fashion Street · east",4,30,32,rect(1197,615,1356,649),"Shops",22)
add(42,"Fashion Street · arc",4,22,31,rect(1518,710,1623,765),"Shops",23)
add(43,"Retail · theatre",4,22,33,poly(1577,856,1648,901,1618,946,1547,901),"Shop",21,32)
add(44,"Market · sports shops",4,29,15,rect(639,393,752,439),"Shops",23)

add(45,"WC · west",5,10,9,rect(112,338,178,439),"WC",27)
add(46,"WC · north",5,11,10,rect(1396,249,1500,301),"WC",29)
add(47,"WC · Arena",5,12,11,rect(1263,1138,1342,1185),"WC",27)

add(48,"Amusement park",6,15,18,poly(469,110,636,110,693,167,693,266,523,266,469,220),
    "Amusement|park",29)
add(49,"Hype Play",6,14,13,poly(1371,1118,1469,1118,1469,1159,1572,1159,1572,1118,
    1598,1118,1598,1418,1371,1418),"Hype Play",38)
add(50,"Ferris wheel",6,13,12,rect(213,1276,391,1434),"Ferris|wheel",31)
add(51,"Roller rink",6,17,17,rect(234,613,357,712),"Roller|rink",25)
add(52,"Basketball",6,29,49,rect(776,459,872,511),"Basketball",21)
add(53,"Padel",6,20,26,rect(881,457,959,507),"Padel",21)
add(54,"Space Theatre",6,7,6,rect(1410,729,1465,773),"Space|Theatre",16)
add(55,"Reptile exhibit",6,13,12,rect(500,737,633,804),"Reptiles",25)
add(56,"Gaming café",6,29,15,rect(458,468,544,524),"Games",19)

add(57,"Gate 1 · top-up",7,1,14,rect(317,118,419,168),"Top-up",22)
add(58,"Gate 1 · lockers",7,1,0,rect(137,222,221,264),"Lockers",19)
add(59,"East help desk",7,19,23,rect(1774,628,1841,679),"Info",22)
add(60,"Gate 2 · top-up",7,2,25,rect(1721,1111,1789,1171),"Top-up",18)
add(61,"Gate 2 · lockers",7,2,1,rect(1648,1466,1752,1521),"Lockers",23)
add(62,"Gate 2 · ticketing",7,2,1,rect(1758,1441,1809,1544),"Tickets",21,-90)

# Walkable polygons are separate from physical buildings. A destination node
# lies on the threshold between the venue's stock and its last approach link.
# Adjacent corridors share boundaries, so an intersection is only counted once.
Z = {}
def zone(i, name, kind, points):
    Z[i] = (name,kind,points)


zone(1,"Gate 1 · railway","entrance",poly(
    300,184,421,184,454,325,437,350,421,325,411,313,387,229,300,229))
zone(2,"Gate 2 · Henri Coandă","entrance",poly(
    1655,1046,1678,1026,1701,1046,1703,1260,1657,1260))
zone(3,"Nibiru Arena","venue",poly(978,1100,1237,1100,1237,1314,978,1314))
zone(4,"Central Stage","venue",poly(1608,344,1663,287,1860,426,1774,527,1692,474,1692,416))
zone(5,"Berăria Nibiru","venue",rect(211,380,339,436))
zone(6,"The Fool","venue",rect(1352,879,1467,937))
zone(7,"Piațeta Nibiru","music_spot",poly(1363,779,1464,779,1464,855,1363,855))
zone(8,"North food court","food",rect(1037,294,1194,313))
zone(9,"Market food court","food",poly(1033,521,1144,488,1144,523,1033,523))
zone(10,"WC · west","toilets",rect(181,351,210,429))
zone(11,"WC · north","toilets",rect(1396,304,1500,319))
zone(12,"WC · Arena","toilets",rect(1263,1100,1342,1134))
zone(13,"Museum of the Planets","fun_sport",poly(
    92,785,314,785,371,900,371,1005,488,1005,698,1166,826,1196,
    817,1423,425,1480,425,1246,181,1246,181,1421,102,1421,70,1260,70,869))
zone(14,"Hype Play","fun_sport",rect(1473,1100,1569,1156))

def walk(i, name, *coords):
    zone(i,name,"walkway",poly(*coords))


walk(15,"West promenade",
    437,350,454,325,477,325,477,239,505,263,505,325,531,325,531,310,686,310,686,325,717,325,717,305,829,305,829,325,850,325,850,304,977,304,977,325,1000,325,1000,350,982,375,490,375,465,361)
walk(16,"Berăria approach",
    184,351,194,327,286,295,390,295,411,313,421,325,437,350,400,350,
    373,333,327,333,327,380,295,380,295,333,265,333,227,351)
walk(17,"West circle",
    414,350,437,350,454,374,451,544,463,564,758,572,829,585,874,595,853,610,808,608,808,613,737,613,737,607,689,606,689,622,561,622,561,604,463,605,448,619,
    478,765,506,926,489,946,470,946,437,772,411,625,395,605,357,605,357,613,234,613,234,605,207,605,207,572,395,572,395,566,410,546)
walk(18,"North promenade",
    1000,325,1099,325,1105,313,1148,313,1169,325,1220,325,1419,359,
    1419,319,1461,319,1461,367,1577,403,1650,380,1692,416,1692,440,
    1608,452,1570,429,1539,444,1440,413,1440,390,1405,406,
    1203,375,1018,375,1000,350)
walk(19,"East promenade",
    1570,429,1608,452,1673,538,1776,538,1856,511,1856,551,1774,574,1693,573,1697,632,1774,632,1774,661,1699,661,1705,740,1744,740,1744,768,1707,768,1708,816,1701,1046,1678,1026,1655,1008,1662,817,1645,579,1539,444)
walk(20,"Sports crossing",
    982,375,1000,350,1018,375,1018,472,1000,495,1008,525,987,580,968,595,949,579,982,491)
walk(21,"North market lane",
    1000,495,1018,472,1183,434,1380,432,1405,406,1440,390,
    1440,413,1408,453,1388,449,1370,468,1186,468,1008,525)
walk(22,"East market lane",
    1388,449,1408,453,1423,587,1502,692,1540,908,1550,1008,1535,1026,
    1516,1008,1509,948,1467,929,1467,900,1498,909,1471,725,
    1484,701,1460,685,1393,610,1404,595,1384,580,1370,468)
walk(23,"Arena approach",
    843,1008,986,1008,1000,1026,1014,1008,1290,1008,1305,1026,1314,1008,1516,1008,1535,1026,1550,1008,1655,1008,1678,1026,1655,1046,
    1550,1046,1550,1100,1520,1100,1520,1046,1318,1046,
    1318,1100,1292,1100,1292,1046,1132,1046,1132,1100,
    1088,1100,1088,1046,879,1046,863,1026,843,1046)
walk(24,"Theatre walk",
    999,714,1016,700,1172,714,1352,686,1460,685,1484,701,1471,725,
    1394,721,1408,779,1372,779,1347,718,1194,744,1172,729,1150,743,1014,732)
walk(25,"Bar promenade",
    949,612,968,595,991,610,1016,700,999,714,1014,732,1014,867,1000,880,1014,893,1014,1008,1000,1026,986,1008,982,714)
walk(26,"Garden paths",
    1000,880,1014,867,1092,867,1150,743,1172,729,1194,744,1123,867,1293,867,
    1314,1008,1305,1026,1290,1008,1270,893,1014,893)
walk(27,"Planet walk",
    371,962,470,946,489,946,509,946,655,1066,843,1136,843,1046,
    863,1026,879,1046,879,1179,851,1179,634,1097,479,964,
    371,990)
walk(28,"Lawn diagonal",
    489,946,506,926,825,744,853,610,874,595,895,579,949,579,968,595,949,612,
    890,612,852,767,509,946)
walk(29,"Sports lane",
    437,350,465,361,490,375,581,413,895,579,874,595,829,585,454,394,454,374)
walk(30,"Fashion Street",
    968,595,987,580,1115,580,1115,523,1141,523,1141,580,1384,580,1404,595,
    1393,610,991,610)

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
    for z, width, path in ROUTES:
        ids = list(map(int,path.split()))
        for i,j in zip(ids,ids[1:]):
            a,b = sorted((i,j))
            yield a,b,z,width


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
    previous = []
    for a,b,z,width in corridors():
        u,v = pos(a),pos(b)
        for tag,p in objects.items():
            if any(locate(x,p)>0 for x in samples(u,v,[p])):
                yield f"{a}-{b} crosses {tag}"
        for c,d in previous:
            if len({a,b,c,d})==4 and crossing(u,v,pos(c),pos(d)):
                yield f"{a}-{b} crosses {c}-{d}"
        previous.append((a,b))
        for pt in samples(u,v,[Z[z][2]]):
            if locate(pt,Z[z][2])<0:
                yield f"{a}-{b} off its assigned path Z{z:02} near {pt}"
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


def validate(scale):
    issues = list(geometry_issues())
    assert not issues,"\n".join(issues)
    assert 20<=len(Z)<=30 and len(B)==len({r[0] for r in B})
    assert {r[2] for r in B}==set(STYLES)
    assert 0<scale and math.isfinite(scale)
    for code,name,cls,z,n,p,*_ in B:
        assert z in Z and (n is None or 0 <= n < len(NODES)),code
        measures(p)
    g=graph()
    assert nx.is_connected(g) and 40<=g.number_of_edges()<=60
    assert all(g.degree(i)==1 for i in range(14))
    assert all(g.degree(i)>1 for i in range(14,len(NODES)))
    for a,b,z,width in corridors():
        assert math.dist(pos(a),pos(b))*scale>=12, f"Link {a}_{b} shorter than 12 m"
        assert z in Z and width>0
    assert all(0<=x<=W and 0<=y<=H for x,y in SITE)
    return g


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
        length=round(math.dist(pos(a),pos(b))*scale,6)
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
        self.box = (0,0,W,H) if clean else (-50,-43,2944,1656)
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
            '<desc id="description">AI-assisted schematic of the official venue illustration. '
            'Synthetic dimensions. Source https://nibiru.net/harta. '
            'Metres from the north-west corner of the clean image. East is right and south is down.</desc>',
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
            while f.getlength(title) > limit*self.q and size>12:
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
        self.svg.append(f'<text x="{fmt((at[0] if left else x)*self.s)}" y="{fmt(y*self.s)}" '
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
        "B01":((1103,1371),395),"B02":((1797,313),215),"B03":((299,478),159),
        "B24":((1075,419),75),"B48":((578,191),192),"B49":((1485,1275),205),
        "B54":((1438,753),41),
    }
    for code,name,cls,z,n,shape,short,size,angle in B:
        if not short:
            continue
        x1,y1,x2,y2=bounds(shape)
        centre=measures(shape)[1]
        (x,y),limit = adjusted.get(code,(centre, (y2-y1 if abs(angle)==90 else x2-x1)-12))
        lines=short.split("|")
        for j,line in enumerate(lines):
            at=(x,y+(j-(len(lines)-1)/2)*size*1.14)
            sheet.text(at,line,size,PAPER if cls in (1,2,4,7) else INK,700,angle,tag=code,limit=limit)
    sheet.text((230,1000),"Museum of",30,"#0E594E",600)
    sheet.text((230,1037),"the Planets",30,"#0E594E",600)
    sheet.text((1107,1192),"Arena",31,"#354D88",700)
    sheet.text((1107,1231),"Audience",26,"#526A9E",600)
    sheet.text((1742,411),"Audience",22,"#354D88",600,35)
    sheet.text((768,351),"North promenade",24,MUTED,600)
    sheet.text((1175,1027),"Arena approach",22,MUTED,600)
    sheet.text((140,166),"Railway",24,EDGE,600)
    sheet.text((1698,1372),"Henri Coandă",23,EDGE,600)
    sheet.text((1944,885),"Beach side",24,MUTED,600,90)


def key(sheet):
    x=2200
    sheet.shape(rect(2132,-43,2894,1613),"#F6F8FC")
    sheet.line((2132,-43),(2132,1613),"#D5DDEA",2)
    sheet.text((x,65),"CROWD PILOT",33,STYLES[1][1],700,left=True)
    sheet.text((x,176),"NIBIRU",107,INK,700,left=True)
    sheet.text((x,266),"Festival map   /   2026",42,MUTED,400,left=True)
    sheet.line((x,339),(2826,339),"#CAD4E4",2)
    sheet.text((x,407),"BUILDING CLASSES",27,MUTED,700,left=True)
    for i,(category,colour,label) in STYLES.items():
        y=493+(i-1)*87
        sheet.shape(rect(x,y-30,x+77,y+30),colour)
        sheet.text((x+38.5,y),str(i),34,PAPER if i in (1,2,4,7) else INK,700)
        sheet.text((x+107,y),label,39,INK,600,left=True)
    sheet.line((x,1093),(2826,1093),"#CAD4E4",2)
    for j,(label,colour,border) in enumerate([
        ("Pedestrian routes",PATH,"#C5D0DF"),("Audience areas",AUDIENCE,SEATING),
        ("Open attraction","#E3F8F3","#7DBFAF")]):
        y=1167+j*69
        sheet.shape(rect(x,y-19,x+77,y+19),colour,border,2)
        sheet.text((x+107,y),label,32,EDGE,600,left=True)
    sheet.line((x,1381),(2826,1381),"#CAD4E4",2)
    sheet.text((x,1440),"SIMULATED LAYOUT",29,STYLES[1][1],700,left=True)
    sheet.text((x,1496),"AI-assisted trace of nibiru.net/harta",26,MUTED,400,left=True)
    sheet.text((x,1540),"Approximate scale and walking routes",26,MUTED,400,left=True)


def draw_map(folder,scale,clean=False):
    sheet=Sheet(scale,clean)
    sheet.group("site-boundary")
    sheet.shape(SITE,PAPER,EDGE,3)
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
    sheet.group("buildings")
    for cls,(category,colour,_) in STYLES.items():
        sheet.group(f"class-{cls}")
        for code,name,c,z,n,shape,*_ in B:
            if c==cls:
                attrs=(f'id="{code}" data-class="{cls}" data-category="{category}" '
                       f'data-zone="Z{z:02}" aria-label="{escape(name)}"')
                sheet.shape(shape,colour,EDGE,1.6,attrs)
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
    local = folder/"source"/SOURCE.rsplit("/",1)[1]
    if local.is_file():
        return local
    external = Path(os.environ.get("HACK_DATA", Path.home()/"hack-data"))/"map"/"source"/local.name
    return external if external.is_file() else local


def inspector(folder,scale):
    """Local reference slider. The source WebP stays outside version control."""
    # The source shares the same crop and aspect ratio as the two map layers.
    parts=(folder/"map.svg").read_text(encoding="utf-8").split('<g id="site-boundary">',1)[1]
    shapes='<g id="site-boundary">'+parts.split('<g id="legend">',1)[0]
    net=[]
    for a,b,_,_ in corridors():
        x1,y1=metric(pos(a),scale)
        x2,y2=metric(pos(b),scale)
        net.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><title>{a} ↔ {b}</title></line>')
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
button:hover{background:#e8eefb}#stage{display:block;width:100%;height:auto;max-height:calc(100vh - 206px);min-height:290px;background:white;border:1px solid #cbd6e6}
footer{padding-top:10px;font-size:14px;color:#425675;justify-content:space-between}output{color:#2344a2;font-weight:600}
#buildings polygon:hover,#buildings polygon:focus{stroke:#101828;stroke-width:1.6;outline:none}
#labels{pointer-events:none}#reference{pointer-events:none}
</style>
<main>
<header><h1>NIBIRU 2026 &nbsp; / &nbsp; Map comparison</h1><strong>CROWD PILOT &nbsp; · &nbsp; SIMULATED</strong></header>
<section>
<button id="original">Official plan</button>
<label>Trace opacity <input type="range" min="0" max="100" value="65" id="amount"><output id="pct">65%</output></label>
<button id="model">2D map</button>
<label><input type="checkbox" id="showText" checked> Labels</label>
<label><input type="checkbox" id="showLinks"> Pedestrian network</label>
<label><input type="checkbox" id="showZones"> Zone outlines</label>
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
           f'x="{-X0*scale}" y="{-Y0*scale}" width="{3840*scale}" height="{2016*scale}"/>')
    html+=f'<g id="trace"><rect width="{w}" height="{h}" fill="#FFF"/>{shapes}</g>'
    html+=f'<g id="network" fill="none" stroke="#122744" stroke-width="{scale*3.4}">{"".join(net)}</g></g></svg>'
    html+="""
<footer><output id="details">Select a building to see its class and zone.</output>
<span>Illustration © <a href="https://nibiru.net/harta">NIBIRU</a> · AI-assisted trace · Dimensions and routes are approximate.</span></footer>
</main>
<script>
const byId=id=>document.getElementById(id);
function update(){
  byId('trace').style.opacity=byId('amount').value/100;
  byId('pct').value=byId('amount').value+'%';
  byId('labels').style.display=byId('showText').checked?'':'none';
  byId('network').style.display=byId('showLinks').checked?'':'none';
  document.querySelectorAll('polygon[id^="Z"]').forEach(p=>{
    p.style.stroke=byId('showZones').checked?'#526D96':'';
    p.style.strokeWidth=byId('showZones').checked?'0.65':'';
  });
}
document.querySelectorAll('input').forEach(el=>el.addEventListener('input',update));
byId('original').onclick=()=>{byId('amount').value=0;update()};
byId('model').onclick=()=>{byId('amount').value=100;update()};
document.querySelectorAll('#buildings polygon').forEach(p=>{
  p.setAttribute('tabindex','0');
  const label=()=>{byId('details').value=p.getAttribute('aria-label')+'   ·   '+p.id+'   ·   Class '+p.dataset.class+'   ·   '+p.dataset.zone};
  ['focus','click','pointerenter'].forEach(evt=>p.addEventListener(evt,label));
});
update();
</script></html>"""
    (folder/"compare.html").write_text(html,encoding="utf-8")


def verify_files(folder,scale):
    """Round-trip the actual exports. The two SVG files must match the CSV geometry."""
    for fname,(header,expected) in contracts(scale).items():
        with (folder/fname).open(encoding="utf-8",newline="") as src:
            reader=csv.reader(src)
            assert next(reader)==header.split(",")
            assert list(reader)==[[str(v) for v in row] for row in expected],fname
    for name in ("map","map_clean"):
        root=ET.parse(folder/f"{name}.svg").getroot()
        ids=[e.attrib["id"] for e in root.iter() if "id" in e.attrib]
        assert len(set(ids))==len(ids)
        lookup={e.attrib["id"]:e for e in root.iter() if "id" in e.attrib}
        for code,_,cls,_,_,p,*_ in B:
            elem=lookup[code]
            assert elem.attrib["points"]==points(p,scale)
            assert elem.attrib["fill"]==STYLES[cls][1]
        for z,(_,_,p) in Z.items():
            assert lookup[f"Z{z:02}"].attrib["points"]==points(p,scale)
        if name=="map_clean":
            assert not list(root.iter("{http://www.w3.org/2000/svg}text"))
        with Image.open(folder/f"{name}.png") as image:
            assert image.size==(int(root.get("width")),int(root.get("height")))
            image.verify()


def generate(folder,scale=DEFAULT_SCALE):
    g=validate(scale)
    folder=Path(folder).resolve()
    folder.mkdir(parents=True,exist_ok=True)
    write_tables(folder,scale)
    labels=draw_map(folder,scale)
    draw_map(folder,scale,clean=True)
    inspector(folder,scale)
    verify_files(folder,scale)
    histogram=Counter(row[2] for row in B)
    meta={
        "title":"CROWD PILOT — SIMULATED FESTIVAL LAYOUT",
        "file":"map_clean.png", "vector":"map_clean.svg",
        "width_m":metric((W,H),scale)[0],"height_m":metric((W,H),scale)[1],
        "image_size_px":[2*W,2*H],
        "origin":"top left of map_clean, x right, y down",
        "metres_per_source_pixel":scale,"metres_per_clean_png_pixel":scale/2,
        "official_page":PAGE,"official_illustration":SOURCE,"source_sha256":SOURCE_HASH,
        "source_size_px":[3840,2016],"source_crop_xywh_px":[X0,Y0,W,H],
        "source_to_map":"x_m = (u_px - 1480) * metres_per_source_pixel, y_m = (v_px - 335) * metres_per_source_pixel",
        "provenance":"AI-assisted manual trace. The source illustration has no scale bar. The metric scale, simplified footprint edges, zone boundaries, access points and link widths are synthetic estimates.",
        "aggregation":"Adjacent vendors share blocks. Smaller facilities reference an access point. Only gate and venue nodes are active origins and destinations.",
        "simulation_only":True,"perimeter":[metric(pt,scale) for pt in SITE],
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
    print("Presentation:",folder/"map.png")
    print("Overlay:",folder/"map_clean.svg")
    print("CSV files:",", ".join(contracts(scale)))
    print("Geometry verified:",meta["geometry_validation"])
    source=reference(folder)
    if source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest()==SOURCE_HASH:
        print("Official source verified. Comparison:",folder/"compare.html")
    else:
        print("Optional comparison needs the 2026 reference WebP in source/. The map and CSV files are standalone.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path(__file__).parent,help="Local map output directory")
    parser.add_argument("--m-per-px",type=float,default=DEFAULT_SCALE,help="Assumed metres per pixel in the 3840 × 2016 source")
    args=parser.parse_args()
    generate(args.out,args.m_per_px)
