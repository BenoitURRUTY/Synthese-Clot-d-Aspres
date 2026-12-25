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
            o=re.search(r"-orient(?:ation)?\s+([\d.]+)",q[4]);k=re.search(r"-scale\s+(\w+)",q[4]);u=re.search(r"^[\w-]+:([\w-]+)$",q[3]) or re.search(r"-subtype\s+\"?([\w-]+)",q[4]);v=re.search(r"-value (\[[^\]]*\]|\S+)",q[4]);L[q[3].split(":")[0]].append((float(o[1]) if o else None,v and v[1].strip("[]"),float(q[1]),float(q[2]),k[1] if k else "m",u[1] if u else ""))
        O.setdefault(m[1],[]).append(L)
by=collections.defaultdict(lambda: collections.defaultdict(list))
for p in PT: by[p["sc"]][p["t"]].append(p)
# Therion exporte les points dans l'ordre INVERSE du fichier. On n'en dépend pas : pour chaque dessin, on essaie
# les deux ordres et on garde celui dont les positions du .th2 se superposent à celles de l'export (ajustement affine).
def ecart(G):
    X=np.array([[a[2],a[3],1.] for a,_ in G]);Y=np.array([p["p"][:2] for _,p in G],float)
    if len(G)<4 or np.linalg.matrix_rank(X-[X[0,0],X[0,1],0])<3: return None
    r=np.linalg.norm(X@np.linalg.lstsq(X,Y,rcond=None)[0]-Y,axis=1);return float(np.median(r))
SAIS={"summer":"summer","winter":"winter"}
bad=0;inv=0;direct=0;faux=0
for sc,ty in by.items():
    n=SC.get(sc,{}).get("n");best=None
    for L in O.get(n,[]):
        if not all(len(L[t])==len(ps) for t,ps in ty.items()): continue
        for sens in(-1,1):
            G=[(a,p) for t,ps in ty.items() for a,p in zip(L[t][::sens],ps)];e=ecart(G);k=(e if e is not None else (0 if sens==-1 else 1e9))
            if best is None or k<best[0]: best=(k,sens,G)
    if best is None: bad+=sum(map(len,ty.values()));print("  dessin sans correspondance :",n,{t:len(p) for t,p in ty.items()});continue
    if best[1]==-1: inv+=1
    else: direct+=1
    # rotation du dessin entre le .th2 et le plan (papier tourné, calage sur la polygonale)
    G=best[2];rot=0
    if ecart(G) is not None and len(G)>5:
        M=np.linalg.lstsq(np.array([[a[2],a[3],1.] for a,_ in G]),np.array([p["p"][:2] for _,p in G],float),rcond=None)[0][:2].T
        if np.linalg.det(M)>0: rot=math.degrees(math.atan2(M[1,0]-M[0,1],M[0,0]+M[1,1]))
    if abs(rot)>8: print("  dessin tourné de %.0f°"%-rot,n,len(G))
    for (o,v,_,_,k,st),p in best[2]:
        p["o"]=(o-rot)%360 if o is not None else None;p["v"]=v;p["ech"]=k
        if st and p["st"] and st!=p["st"]: faux+=1
print("points sans correspondance",bad,"sur",len(PT),"| dessins en ordre inverse",inv,"direct",direct,"| sous-types discordants",faux)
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
# écarts aux jonctions non raccordées
ST={}
for s in shapefile.Reader(os.path.join(TMP,"modele","stations3d"),encoding="utf8",encodingErrors="replace").shapeRecords():
    a=s.record;ST["%s@%s"%(a["_NAME"],(a["_SURVEY"] or "").split(".")[0])]=tuple(s.shape.points[0])[:2]
EC=[(ST[a],(ST[a][0]+d[0],ST[a][1]+d[1]),ST[b],t) for a,b,t,d in ECARTS if a in ST and b in ST]
print("écarts aux jonctions",[(t,round(math.dist(p,q))) for _,p,q,t in EC])
pickle.dump(EC,open(os.path.join(TMP,"ecarts.pkl"),"wb"))
pickle.dump((SC,LN,AR,PT,LEG,NUL),open(os.path.join(TMP,"carto.pkl"),"wb"))
