# -*- coding: utf-8 -*-
"""Étape 1 : lit l'export SIG de Therion (scraps, lignes, zones, points, visées)
et retrouve dans les .th2 l'orientation et la valeur des symboles, que l'export ne donne pas."""
import sys,re,glob,math,collections,pickle,os
import numpy as np,shapefile
from shapely.geometry import Polygon,LineString,Point,box,MultiPolygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
from parametres import *
D=os.path.join(TMP,"plan");R=os.path.join(RACINE,"Data")+os.sep
def rs(n): return shapefile.Reader(D+"/"+n,encoding="utf8",encodingErrors="replace").shapeRecords()
def rings(s):
    p=list(s.parts)+[len(s.points)];return [s.points[a:b] for a,b in zip(p,p[1:])]
def et(sv): return "sup" if "superieur" in sv else "med" if "median" in sv else "inf" if "inferieur" in sv else "fau"
SC={}
for s in rs("outline2d"):
    a=s.record;rg=rings(s.shape)
    SC[a["_ID"]]=dict(n=a["_NAME"],sv=a["_SURVEY"] or "",z=a["_Z"] or 0,et=et(a["_SURVEY"] or ""),rings=rg,poly=unary_union([Polygon(r).buffer(0) for r in rg if len(r)>3]) if rg else None)
LN=[dict(sc=s.record["_SCRAP_ID"],t=s.record["_TYPE"],st=s.record["_SUBTYPE"] or "",tx=s.record["_TEXT"] or "",p=np.array(s.shape.points)) for s in rs("lines2d") if len(s.shape.points)>1 and s.record["_TYPE"]!="centerline"]
AR=[dict(sc=s.record["_SCRAP_ID"],t=s.record["_TYPE"],r=rings(s.shape)) for s in rs("areas2d") if s.shape.points]
PT=[dict(sc=s.record["_SCRAP_ID"],t=s.record["_TYPE"],st=s.record["_SUBTYPE"] or "",tx=s.record["_TEXT"] or "",p=s.shape.points[0],o=None) for s in rs("points2d") if s.record["_TYPE"]!="station"]
# orientations relues dans les .th2, dans l'ordre des points
O={}
for f in glob.glob(R+"**/*.th2",recursive=True)+[R+"Plan_jonction_synthese.th2"]:
    if "Archive" in f: continue
    for m in re.finditer(r"^scrap (\S+)(.*?)^endscrap",open(f,encoding="utf8",errors="replace").read(),re.M|re.S):
        L=collections.defaultdict(list)
        for q in re.finditer(r"^\s*point (\S+) (\S+) ([\w:-]+)(.*)$",m[2],re.M):
            o=re.search(r"-orient(?:ation)?\s+([\d.]+)",q[4]);v=re.search(r"-value (\[[^\]]*\]|\S+)",q[4]);L[q[3].split(":")[0]].append((float(o[1]) if o else None,v and v[1].strip("[]"),float(q[1]),float(q[2])))
        O.setdefault(m[1],[]).append(L)
by=collections.defaultdict(list)
for p in PT: by[(p["sc"],p["t"])].append(p)
bad=0
for (sc,t),ps in by.items():
    n=SC.get(sc,{}).get("n")
    for L in O.get(n,[]):
        if len(L[t])==len(ps):
            for p,(o,v,_,_) in zip(ps,L[t]): p["o"]=o;p["v"]=v
            break
    else: bad+=len(ps)
print("points sans correspondance",bad,"sur",len(PT))
# cheminement sans habillage
LEG=[]
for s in shapefile.Reader(os.path.join(TMP,"modele","shots3d"),encoding="utf8",encodingErrors="replace").shapeRecords():
    a=s.record
    if a["_SPLAY"] or a["_SURFACE"] or a["_DUPLICATE"]: continue
    q=[tuple(p)+(z,) for p,z in zip(s.shape.points,s.shape.z)]
    LEG.append((q[0],q[-1],".".join(reversed(a["_SURVEY"].split(".")))+".x"))
U=unary_union([s["poly"] for s in SC.values() if s["poly"] is not None]).buffer(4)
NUL=[(a,b,n) for a,b,n in LEG if not U.contains(Point((a[0]+b[0])/2,(a[1]+b[1])/2)) and math.hypot(a[0]-b[0],a[1]-b[1])>.3]
print("visées",len(LEG),"non dessinées",len(NUL),round(sum(math.dist(a,b) for a,b,_ in NUL)),"m",collections.Counter(n.split(".")[2] if n.count(".")>2 else n for a,b,n in NUL).most_common(12))
pickle.dump((SC,LN,AR,PT,LEG,NUL),open(os.path.join(TMP,"carto.pkl"),"wb"))
