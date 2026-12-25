# -*- coding: utf-8 -*-
"""Moteur de dessin commun au plan, à la coupe et à l'atlas : parois, symboles UIS, placement des étiquettes.
preparer() charge les données ; ensuite tout se dessine dans une vue V (coin, échelle, cadre sur la page)."""
import math,re,collections
import numpy as np
try: import cairo as C          # pycairo
except ImportError: import cairocffi as C
from shapely.geometry import box,Point,Polygon
from shapely.strtree import STRtree
SC={};LN=[];AR=[];PT=[];NUL=[];EC=[];LAB=[];ZS=[];FILL={};FONT="Arial"
LNs=ARs=PTs=TR=None
ZONES={"water":(.45,.70,.90,.9),"sump":(.10,.35,.68,.95),"ice":(.78,.92,.97,.9),"clay":(.80,.68,.52,.7),"sand":(.93,.86,.66,.7),"flowstone":(.93,.78,.55,.7)}
ZONE=(.80,.78,.72,.55)            # zones sans couleur propre (blocs, éboulis…)
NUL_PLEIN=False                    # coupe projetée : puits et visées hors des volumes en trait plein
PALE=[(1,.905,.74),(.80,.90,.80),(.99,.955,.70),(.90,.86,.93),(.80,.89,.96),(.97,.84,.82),(.86,.92,.72),(.90,.88,.84)]
MM=72/25.4
INK=(.13,.12,.12);BLUE=(.05,.33,.66);RED=(.62,.17,.10);HIV=(.05,.52,.85);ETE=(.88,.12,.08)
def clean(t):
    t=re.sub(r"<(center|bf|it|ss|rm|left|right|thsp)>","",t.replace("«","« ").replace("»"," »"));t=re.sub(r"\s*<br>\s*","\n",t);t=re.sub(r"(^|\s)'([^'\n]+)'(?=\s|$)",r"\1« \2 »",t).replace("'","’")
    return "\n".join(re.sub(r"\s+"," ",x).strip() for x in t.split("\n")).strip()
def kind(t,raw):
    if "<bf>" in raw: return "cave"
    s=t.replace("\n"," ")
    if re.fullmatch(r"[-~+ ]*\d{2,4}( ?m)?",s): return "cote"
    if re.match(r"^(PR|[PREC]) ?[\d>]",s) and len(s)<12: return "puits"
    if re.search(r"(?i)galerie|m[ée]andre|r[ée]seau|collecteur|rivi[èe]re|canyon|autoroute|affluent|branche|boyau|passage|transfauge|faille",s): return "gal"
    if re.search(r"(?i)imp\.?|[ée]tr\.|temp\.|étroit|^aval$|^amont$|tr[ée]mie|siphon|bassine|jonction|bouché|bouchon|obstru|désob|erreur|courant d",s) and not re.search("Lac|Siphon (Sud|de|des)",s): return "note"
    if re.match(r"^(PR|[PREC]) ?\d",s): return "puitsn"
    return "nom"
def lab():
    out=[]
    for p in PT:
        if p["t"]=="label" and clean(p["tx"]): 
            t=clean(p["tx"]);out.append(dict(x=p["p"][0],y=p["p"][1],t=t,k=kind(t,p["tx"]),a=0,sc=p["sc"]))
        elif p["t"]=="height" and p.get("v"): out.append(dict(x=p["p"][0],y=p["p"][1],t=p["v"].replace("-","P").replace("+","E").replace(" m","").replace(" ",""),k="puits",a=0,sc=p["sc"]))
    for l in LN:
        if l["t"]=="label" and clean(l["tx"]):
            P=l["p"];d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];m=[np.interp(d[-1]/2,d,P[:,i]) for i in(0,1)]
            v=P[-1]-P[0];a=math.atan2(v[1],v[0]);a=(a+math.pi/2)%math.pi-math.pi/2
            t=clean(l["tx"]);k=kind(t,l["tx"]);out.append(dict(x=m[0],y=m[1],t=t,k="gal" if k=="nom" else k,a=a,sc=l["sc"]))
    seen={};o=[]
    for l in out:
        if l["t"]=="?" : continue
        if l["t"]=="Mur" : continue
        key=(l["t"].lower(),round(l["x"]/14),round(l["y"]/14))
        if key in seen: continue
        seen[key]=1;o.append(l)
    return o
def accroche():
    """nom posé là où deux galeries se superposent : l'accrocher à la bonne, là où elle est seule"""
    from shapely.ops import unary_union,nearest_points
    n=0;P={i:s["poly"] for i,s in SC.items() if s["poly"] is not None };K=list(P);T=STRtree([P[i] for i in K])
    for l in LAB:
        if l["k"] not in("gal","nom") or l["sc"] not in P: continue
        q=Point(l["x"],l["y"]);S=P[l["sc"]]
        if S.distance(q)>12: continue
        z=q.buffer(14);A=unary_union([P[K[j]] for j in T.query(z) if K[j]!=l["sc"]]).intersection(z) if len(T.query(z)) else None
        if A is None or A.is_empty: continue
        c=S.intersection(z);w=nearest_points(S,q)[0]
        if A.distance(q)>3 and A.distance(w)>1.5 : continue
        V_=S.intersection(q.buffer(45)).difference(A.buffer(.6)).buffer(-.5)
        if V_.is_empty or V_.area<2: continue
        w=nearest_points(V_.buffer(-.4) if not V_.buffer(-.4).is_empty else V_,q)[0];l["ax"]=(w.x,w.y);n+=1
def preparer(D,police,groupes):
    """D : sortie de carto_lecture.lire ; groupes : liste ordonnée des groupes (une couleur chacun)"""
    global SC,LN,AR,PT,NUL,EC,LAB,ZS,FILL,FONT,LNs,ARs,PTs,TR
    SC,LN,AR,PT,NUL,EC=D;FONT=police
    # les longues flèches de jonction dessinées dans Therion sont remplacées par le trait d'écart
    if EC: LN=[l for l in LN if not (l["t"]=="arrow" and math.dist(l["p"][0],l["p"][-1])>60)]
    FILL={g:PALE[i%len(PALE)] for i,g in enumerate(groupes)}
    LAB=lab();accroche()
    ZS=sorted(SC,key=lambda i:SC[i]["z"])
    LNs=collections.defaultdict(list);ARs=collections.defaultdict(list);PTs=collections.defaultdict(list)
    for l in LN: LNs[l["sc"]].append(l)
    for a in AR: ARs[a["sc"]].append(a)
    for p in PT: PTs[p["sc"]].append(p)
    TR=STRtree([s["poly"] for s in SC.values() if s["poly"] is not None])
def cov(v,r):
    b=box(v.x0+(r[0]/MM-v.ox)/v.k,v.y0+(v.oy+v.h-r[3]/MM)/v.k,v.x0+(r[2]/MM-v.ox)/v.k,v.y0+(v.oy+v.h-r[1]/MM)/v.k);A=b.area
    return sum(b.intersection(TR.geometries[j]).area for j in TR.query(b))/A
class V:
    def __init__(s,c,x0,y0,den,ox,oy,w,h):   # coin bas-gauche terrain ; ox,oy,w,h en mm sur la page (haut-gauche)
        s.c=c;s.x0=x0;s.y0=y0;s.k=1000/den;s.den=den;s.ox=ox;s.oy=oy;s.w=w;s.h=h
        s.b=(x0,y0,x0+w/s.k,y0+h/s.k)
    def P(s,x,y): return (s.ox+(x-s.x0)*s.k)*MM,(s.oy+s.h-(y-s.y0)*s.k)*MM
def path(v,pts,close=False,q=.06):
    c=v.c;c.new_sub_path() if not close else None
    e0=q/v.k;b0=v.b;px=py=1e18;n=len(pts)-1
    for i,(x,y) in enumerate(pts):
        e=e0 if b0[0]-3<x<b0[2]+3 and b0[1]-3<y<b0[3]+3 else 12*e0
        if i and i<n and abs(x-px)<e and abs(y-py)<e: continue
        px,py=x,y;X,Y=v.P(x,y)
        (c.move_to if i==0 else c.line_to)(X,Y)
    if close: c.close_path()
def ticks(v,P,step,ln,side=1):
    c=v.c;d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
    if d[-1]<=0: return
    n=max(1,int(d[-1]*v.k/step))
    for i in range(n):
        s=(i+.5)/n*d[-1];j=min(np.searchsorted(d,s,"right")-1,len(P)-2)
        while j>0 and d[j+1]==d[j]: j-=1
        q=d[j+1]-d[j]
        if q<=0: continue
        u=(P[j+1]-P[j])/q;p=P[j]+u*(s-d[j]);nrm=np.array([-u[1],u[0]])*side*ln/v.k
        c.move_to(*v.P(*p));c.line_to(*v.P(*(p+nrm)))
    c.stroke()
def arrow(v,x,y,o,L,col,dash=False,lw=.22):
    c=v.c;X,Y=v.P(x,y);a=math.radians((o or 0)-90);dx,dy=math.cos(a),math.sin(a);L*=MM
    c.save();c.translate(X,Y);c.rotate(a);c.set_source_rgb(*col);c.set_line_width(lw*MM)
    c.move_to(-L/2,0);c.line_to(L/3,0)
    c.stroke();c.move_to(L/2,0);c.line_to(L/2-1.1*MM,-.42*MM);c.line_to(L/2-1.1*MM,.42*MM);c.close_path();c.fill();c.restore()
# Symboles UIS de Therion : tracés repris de ses définitions MetaPost (p_airdraught_*_UIS, p_waterflow_permanent_UIS,
# l_waterflow_permanent_UIS). UU est l'unité « u » de Therion ; traits PenC = u/20 et PenD = 0,035 u.
UU=2.6
TAILLE={"xs":.5,"s":.7071,"m":1.,"l":1.4142,"xl":2.}
EAU=[(0.0, -0.5), (0.0, -0.41719), (-0.13979, -0.38869), (-0.12, -0.3), (-0.09431, -0.18492), (0.14664, -0.29211), (0.15, -0.15), (0.15363, 0.00424), (-0.09842, -0.11125), (-0.13, 0.0), (-0.16545, 0.12485), (0.03241, 0.11508), (0.08, 0.2), (0.13795, 0.30342), (0.0, 0.39355), (0.0, 0.5)]
def _bez(c,P):
    c.move_to(*P[0])
    for i in range(1,len(P)-2,3): c.curve_to(*P[i],*P[i+1],*P[i+2])
def air(v,x,y,o,saison,taille,col):
    """courant d'air ; le nombre de barbules donne l'intensité : xs 1, s 2, m 3, l 4, xl 5"""
    c=v.c;X,Y=v.P(x,y);c.save();c.translate(X,Y);c.rotate(math.radians(o or 0));c.scale(UU*MM,-UU*MM)
    def tr():
        c.set_dash([]);c.set_line_cap(C.LINE_CAP_ROUND);c.move_to(0,1);c.line_to(0,-.8)
        for m in(1,-1): _bez(c,[(m*a,b) for a,b in [(-0.2, 0.65), (-0.06287, 0.6999), (0.0, 0.84993), (0.0, 1.0)]])
        for i in range(1,round(3+2*math.log2(TAILLE.get(taille,1)))+1): c.move_to(0,-(1-.2*i));c.line_to(.2,-(1-.2*(i-1)))
    tr();c.set_source_rgba(1,1,1,.85);c.set_line_width(.17);c.stroke();tr();c.set_source_rgb(*col);c.set_line_width(.055);c.stroke()
    if saison:
        c.new_sub_path();c.arc(0,.05,.3,0,7);c.set_source_rgb(1,1,1);c.fill();c.set_source_rgb(*col)
        for a,b in(((-.1732,-.05),(.1732,.15)),((.1732,-.05),(-.1732,.15)),((0,-.15),(0,.25))): c.move_to(*a);c.line_to(*b)
        c.stroke()
        if saison=="summer":
            c.new_sub_path();c.arc(0,.05,.15,0,7);c.set_source_rgb(1,1,1);c.fill();c.new_sub_path();c.arc(0,.05,.1,0,7);c.set_source_rgb(*col);c.stroke()
    c.restore()
def _pointe(c,x,y,a,l):
    """pointe de flèche MetaPost : longueur l, ouverture 45°"""
    c.move_to(x,y)
    for s in(1,-1): c.line_to(x-l*math.cos(a+s*math.pi/8),y-l*math.sin(a+s*math.pi/8))
    c.close_path();c.fill()
def eau(v,x,y,o,taille):
    c=v.c;X,Y=v.P(x,y);k=UU*TAILLE.get(taille,1)*MM;c.save();c.translate(X,Y);c.rotate(math.radians(o or 0));c.scale(k,-k)
    c.set_dash([]);c.set_line_cap(C.LINE_CAP_ROUND);_bez(c,EAU);c.set_source_rgba(1,1,1,.85);c.set_line_width(.17);c.stroke()
    _bez(c,EAU);c.set_source_rgb(*BLUE);c.set_line_width(.055);c.stroke();_pointe(c,0,.5,math.pi/2,.32);c.restore()
def riviere(v,P,st="permanent",u=UU,lw=.045):
    """ligne d'écoulement : ondulation d'un pas de u/2 le long du tracé, pointe au bout"""
    c=v.c;Q=np.array([v.P(*p) for p in P]);d=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))];L=d[-1]
    if L<=0: return
    pas=.5*u*MM;n=max(1,round(L/pas));t=np.linspace(0,L,n+1);X=np.c_[np.interp(t,d,Q[:,0]),np.interp(t,d,Q[:,1])]
    e=min(L/50,.2*pas);t0,t1=np.clip(t-e,0,L),np.clip(t+e,0,L);D=np.c_[np.interp(t1,d,Q[:,0])-np.interp(t0,d,Q[:,0]),np.interp(t1,d,Q[:,1])-np.interp(t0,d,Q[:,1])];A=np.arctan2(D[:,1],D[:,0])
    g=np.random.RandomState(int(abs(P[0][0]*10+P[0][1]*7))%99991);z=np.radians(50+15*np.clip(g.normal(size=n+1),-1.5,1.5));z[-1]=0;s=1
    c.set_line_width(lw*u*MM);c.set_dash({"conjectural":[.02*u*MM,.2*u*MM],"intermittent":[.3*u*MM,.2*u*MM]}.get(st,[]));c.move_to(*X[0]);h=lambda a:2/(3*(1+math.cos(min(abs(a),1.5))))*1.05
    for i in range(n):
        a,b=A[i]+s*z[i],A[i+1]-s*z[i+1];l=math.dist(X[i],X[i+1]);w=math.atan2(*(X[i+1]-X[i])[::-1]);f,j=h(a-w)*l,h(b-w)*l
        c.curve_to(X[i][0]+f*math.cos(a),X[i][1]+f*math.sin(a),X[i+1][0]-j*math.cos(b),X[i+1][1]-j*math.sin(b),*X[i+1]);s=-s
    c.stroke();c.set_dash([]);_pointe(c,*X[-1],A[-1],.42*u*MM)
def text(c,t,X,Y,size,col=INK,it=False,b=False,ha="l",halo=0,a=0,lead=1.12):
    c.select_font_face(FONT,C.FONT_SLANT_ITALIC if it else C.FONT_SLANT_NORMAL,C.FONT_WEIGHT_BOLD if b else C.FONT_WEIGHT_NORMAL);c.set_font_size(size)
    L=t.split("\n");c.save();c.translate(X,Y);c.rotate(-a)
    for i,s in enumerate(L):
        w=c.text_extents(s)[4];x={"l":0,"c":-w/2,"r":-w}[ha];y=i*size*lead
        if halo:
            c.move_to(x,y);c.text_path(s);c.set_source_rgba(1,1,1,.88);c.set_line_width(halo*MM);c.set_line_join(C.LINE_JOIN_ROUND);c.stroke()
        c.set_source_rgb(*col);c.move_to(x,y);c.show_text(s)
    c.restore()
def size(c,t,sz,it,b):
    c.select_font_face(FONT,C.FONT_SLANT_ITALIC if it else C.FONT_SLANT_NORMAL,C.FONT_WEIGHT_BOLD if b else C.FONT_WEIGHT_NORMAL);c.set_font_size(sz)
    L=t.split("\n");return max(c.text_extents(s)[4] for s in L),sz*(.74+1.12*(len(L)-1))
def blob(c,X,Y,r,n,seed):
    rg=np.random.RandomState(seed)
    for _ in range(n):
        x,y=X+rg.uniform(-1.6,1.6)*r,Y+rg.uniform(-1.3,1.3)*r;q=rg.uniform(.45,.9)*r;m=rg.randint(4,6);a0=rg.uniform(0,6)
        for i in range(m):
            a=a0+i*2*math.pi/m;(c.move_to if i==0 else c.line_to)(x+q*math.cos(a),y+q*math.sin(a)*.8)
        c.close_path();c.stroke()
def cave(v,full=True):
    """dessin des cavités ; full=False : plan d'ensemble simplifié"""
    c=v.c;B=box(*v.b);w0=.30 if full else .17
    c.save();c.rectangle(v.ox*MM,v.oy*MM,v.w*MM,v.h*MM);c.clip();c.set_line_join(C.LINE_JOIN_ROUND);c.set_line_cap(C.LINE_CAP_ROUND)
    c.set_source_rgb(.45,.45,.45);c.set_line_width(.2*MM);c.set_dash([] if NUL_PLEIN else [1.2*MM,.8*MM])
    for a,b,_ in NUL: c.move_to(*v.P(*a[:2]));c.line_to(*v.P(*b[:2]))
    c.stroke();c.set_dash([])
    n=0
    for i in ZS:
        s=SC[i]
        if s["poly"] is None or not s["poly"].intersects(B): 
            if not(s["poly"] is None and any(B.intersects(Point(l["p"][0])) for l in LNs[i])): continue
        n+=1
        c.set_fill_rule(C.FILL_RULE_EVEN_ODD);c.new_path()
        for r in s["rings"]: path(v,r,True)
        c.set_source_rgba(*FILL.get(s["et"],PALE[0]),.90 if full else 1);c.fill_preserve();c.save();c.clip()
        for a in ARs[i]:
            c.new_path()
            for r in a["r"]: path(v,r,True)
            col=ZONES.get(a["t"],ZONE)
            c.set_source_rgba(*col);c.fill()
        c.restore();c.set_fill_rule(C.FILL_RULE_WINDING);c.new_path()
        for l in LNs[i]:
            t,st,P=l["t"],l["st"],l["p"];c.set_dash([]);c.set_source_rgb(*INK)
            if st=="invisible" or t in("label","u"): continue
            if P[:,0].max()<v.b[0] or P[:,0].min()>v.b[2] or P[:,1].max()<v.b[1] or P[:,1].min()>v.b[3]: continue
            if t=="wall":
                c.set_line_width(w0*MM)
                if st in("unsurveyed","presumed"): c.set_dash([.9*MM,.7*MM])
                if st=="underlying": c.set_dash([.4*MM,.6*MM])
                path(v,P);c.stroke();c.set_dash([])
                if st=="pit" and full: c.set_line_width(.15*MM);ticks(v,P,.9,.8)
            elif t=="water-flow":
                c.set_source_rgb(*BLUE)
                riviere(v,P,st) if full else riviere(v,P,st,1.7,.07)
            elif not full: continue
            elif t in("pit","pit-chimney","floor-step","overhang"):
                c.set_line_width(.17*MM);path(v,P);c.stroke();ticks(v,P,.75 if t!="floor-step" else 1.1,.62)
            elif t=="chimney": c.set_line_width(.18*MM);c.set_dash([.7*MM,.5*MM]);path(v,P);c.stroke();c.set_dash([]);c.set_line_width(.12*MM);ticks(v,P,1.4,.5)
            elif t=="slope": c.set_line_width(.11*MM);c.set_source_rgb(.38,.36,.34);ticks(v,P,.8,2.1)
            elif t in("contour","gradient"): 
                c.set_source_rgb(.42,.40,.38);c.set_line_width(.12*MM);path(v,P);c.stroke()
                if t=="gradient" and len(P)>1:
                    d=P[-1]-P[max(0,len(P)-4)]; arrow(v,*P[-1],math.degrees(math.atan2(d[0],d[1])),1.4,(.42,.40,.38),lw=.12)
            elif t=="arrow":
                c.set_source_rgb(.35,.35,.35);c.set_line_width(.12*MM);path(v,P);c.stroke();d=P[-1]-P[max(0,len(P)-4)]
                if np.hypot(*d)>0: arrow(v,*P[-1],math.degrees(math.atan2(d[0],d[1])),1.4,(.35,.35,.35),lw=.12)
            elif t=="fault": c.set_source_rgb(*RED);c.set_line_width(.3*MM);c.set_dash([2*MM,.8*MM]);path(v,P);c.stroke();c.set_dash([])
            else:
                c.set_line_width(.14*MM);c.set_dash([.5*MM,.45*MM] if t in("floor-meander","border") else []);path(v,P);c.stroke();c.set_dash([])
        if full:
            for l in LNs[i]:
                if l["t"] in("chimney","pit") and 7<=len(l["p"])<=40:
                    P=l["p"];w=np.ptp(P,axis=0).max()
                    if w<2.9 and np.hypot(*(P[0]-P[-1]))<.05: signe(v,P.mean(0),l["t"]=="chimney")
            for q in PTs[i]: sym(v,q)
    c.restore();return n
def signe(v,p,plus):
    """+ : départ à escalader ; - : départ à descendre"""
    c=v.c;X,Y=v.P(*p);r=1.25*MM;c.set_dash([]);c.new_sub_path();c.arc(X,Y,r,0,7);c.set_source_rgb(1,1,1);c.fill_preserve();c.set_source_rgb(*INK);c.set_line_width(.2*MM);c.stroke()
    c.set_line_width(.26*MM);c.move_to(X-.7*MM,Y);c.line_to(X+.7*MM,Y)
    if plus: c.move_to(X,Y-.7*MM);c.line_to(X,Y+.7*MM)
    c.stroke()
def sym(v,q,force=False):
    c=v.c;t=q["t"];x,y=q["p"];X,Y=v.P(x,y)
    if not force and not(v.b[0]<=x<=v.b[2] and v.b[1]<=y<=v.b[3]): return
    c.set_dash([]);c.set_source_rgb(*INK);c.set_line_width(.16*MM);sd=int(abs(x*10+y*7))%99991;o=q["o"]
    if t=="entrance":
        c.save();c.translate(X,Y);c.rotate(math.radians(o or 0));c.move_to(0,-1.6*MM);c.line_to(1.15*MM,1.2*MM);c.line_to(-1.15*MM,1.2*MM);c.close_path();c.set_source_rgb(*RED);c.fill_preserve();c.set_source_rgb(1,1,1);c.set_line_width(.2*MM);c.stroke();c.restore()
    elif t=="air-draught": air(v,x,y,o,q["st"] if q["st"] in("winter","summer") else "",q.get("ech","m"),HIV if q["st"]=="winter" else ETE if q["st"]=="summer" else INK)
    elif t=="water-flow": eau(v,x,y,o,q.get("ech","m"))
    elif t=="gradient": arrow(v,x,y,o,2.6,(.42,.40,.38),lw=.14)
    elif t=="continuation": text(c,"?",X,Y+1*MM,8.5,RED,b=True,ha="c",halo=.5)
    elif t in("blocks","debris"): blob(c,X,Y,(.95 if t=="blocks" else .55)*MM,4,sd)
    elif t in("pebbles","sand"):
        rg=np.random.RandomState(sd)
        for _ in range(7): c.new_sub_path();c.arc(X+rg.uniform(-1.3,1.3)*MM,Y+rg.uniform(-1,1)*MM,(.22 if t=="pebbles" else .08)*MM,0,7);(c.stroke if t=="pebbles" else c.fill)()
    elif t in("narrow-end","low-end"):
        c.save();c.translate(X,Y);c.rotate(math.radians(o or 0));c.set_line_width(.24*MM)
        for a in(-.45,.45): c.move_to(a*MM,-1*MM);c.line_to(a*MM,1*MM)
        c.stroke();c.restore()
    elif t in("breakdown-choke","clay-choke"): c.set_source_rgb(*RED);blob(c,X,Y,.9*MM,6,sd)
    elif t=="dig": c.set_source_rgb(*RED);c.set_line_width(.24*MM);c.move_to(X-.9*MM,Y+.9*MM);c.line_to(X+.7*MM,Y-.7*MM);c.stroke();c.arc(X+.35*MM,Y-.35*MM,.9*MM,-2.6,1.0);c.stroke()
    elif t=="camp": c.move_to(X,Y-1.2*MM);c.line_to(X+1.3*MM,Y+.9*MM);c.line_to(X-1.3*MM,Y+.9*MM);c.close_path();c.stroke()
STY={"cave":(9.2,INK,False,True),"gal":(7.1,(.10,.16,.36),True,False),"nom":(6.8,(.10,.16,.36),False,False),"puitsn":(6.3,(.10,.16,.36),False,False),"puits":(5.6,(.25,.25,.27),False,False),"cote":(5.6,RED,False,False),"note":(5.4,(.36,.34,.32),True,False)}
PR=["cave","nom","gal","puitsn","cote","note","puits"]
def labels(v,L,f=1.0,maxmove=14,obst=None,keep=None,halo=.62,soft=0,pen=.05):
    c=v.c;put=[];lost=[];R=[]
    def hit(r): return any(r[0]<q[2] and r[2]>q[0] and r[1]<q[3] and r[3]>q[1] for q in R)
    if obst: R+=obst
    L=[l for l in L if v.b[0]<=l["x"]<=v.b[2] and v.b[1]<=l["y"]<=v.b[3] and(keep is None or keep(l))]
    L.sort(key=lambda l:(PR.index(l["k"]),-len(l["t"])))
    F=[v.ox*MM,v.oy*MM,(v.ox+v.w)*MM,(v.oy+v.h)*MM]
    for l in L:
        sz,col,it,b=STY[l["k"]];sz*=f;w,h=size(c,l["t"],sz,it,b);X,Y=v.P(l["x"],l["y"]);best=None
        if l["a"] and abs(l["a"])>.12 and not(l.get("ax") and maxmove<30 and f<1.2):
            ca,sa=abs(math.cos(l["a"])),abs(math.sin(l["a"]));W,H=w*ca+h*sa,w*sa+h*ca;r=[X-W/2,Y-H/2,X+W/2,Y+H/2]
            # boîtes le long du texte
            n=max(1,int(w/h/1.3));bx=[]
            for i in range(n):
                s=(i+.5)/n*w-w/2;bx.append((X+s*math.cos(l["a"])-h*.55,Y-s*math.sin(l["a"])-h*.55,X+s*math.cos(l["a"])+h*.55,Y-s*math.sin(l["a"])+h*.55))
            if not any(hit(q) for q in bx) and r[0]>F[0] and r[1]>F[1] and r[2]<F[2] and r[3]<F[3]: 
                R+=bx;put.append((l,X,Y,sz,l["a"],None));continue
        if l.get("ax") and maxmove<30 and f<1.2:
            X,Y=v.P(*l["ax"]);R.append((X-2,Y-2,X+2,Y+2))
        bc=1e9
        for d in [0]+[x*.9*MM for x in range(1,int(maxmove)+1)]:
            if d*pen>bc: break
            for a in ([0] if d==0 else [0,180,90,270,45,135,225,315]):
                ex=(w/2 if d and a in(0,45,315) else -w/2 if d and a in(180,135,225) else 0) if soft else 0
                x=X+ex+d*math.cos(math.radians(a));y=Y-d*math.sin(math.radians(a))
                r=(x-w/2-.8,y-h/2-.8,x+w/2+.8,y+h/2+.8)
                if r[0]<F[0] or r[1]<F[1] or r[2]>F[2] or r[3]>F[3] or hit(r): continue
                k=d*pen+abs(ex)*pen*.35
                if soft: k+=min(1,cov(v,r))*soft
                if k<bc: bc=k;best=(x,y,r,max(0,math.hypot(x-X,y-Y)-w/2))
        if best is None: lost.append(l);continue
        R.append(best[2]);put.append((l,best[0],best[1],sz,0,(X,Y) if best[3]>3.2*MM or (l.get("ax") and maxmove<30 and f<1.2) else None))
    c.save();c.set_line_width(.1*MM);c.set_source_rgb(.45,.45,.45)
    for l,x,y,sz,a,ld in put:
        if ld: c.move_to(*ld);c.line_to(x,y)
    c.stroke();c.set_source_rgb(.10,.16,.36)
    for l,x,y,sz,a,ld in put:
        if ld and l.get("ax"): c.new_sub_path();c.arc(*ld,.42*MM,0,7);c.fill()
    c.restore()
    for l,x,y,sz,a,ld in put:
        _,col,it,b=STY[l["k"]];w,h=size(c,l["t"],sz,it,b);n=l["t"].count("\n")
        if a: text(c,l["t"],x+math.sin(a)*(sz*.36-(n*sz*1.12)/2),y+math.cos(a)*(sz*.36-(n*sz*1.12)/2),sz,col,it,b,"c",halo,a)
        else: text(c,l["t"],x,y-h/2+sz*.74,sz,col,it,b,"c",halo)
    return put,lost
def ecarts(v,s=1.,ou=(.3,.7)):
    """trait rouge entre les deux stations d'une jonction non raccordée"""
    c=v.c;c.save();c.rectangle(v.ox*MM,v.oy*MM,v.w*MM,v.h*MM);c.clip()
    for a,p,q,t in EC:
        (x0,y0),(x,y),(X,Y)=v.P(*a),v.P(*p),v.P(*q);c.set_source_rgb(*RED)
        if math.dist(a,p)>1: c.set_line_width(.25*s*MM);c.set_dash([.4*s*MM,.9*s*MM]);c.move_to(x0,y0);c.line_to(x,y);c.stroke()
        c.set_line_width(.45*s*MM);c.set_dash([2.4*s*MM,1.5*s*MM]);c.move_to(x,y);c.line_to(X,Y);c.stroke();c.set_dash([])
        for a_,b_ in((x,y),(X,Y)): c.arc(a_,b_,.9*s*MM,0,7);c.set_source_rgb(1,1,1);c.fill_preserve();c.set_source_rgb(*RED);c.set_line_width(.35*s*MM);c.stroke()
        w=math.atan2(Y-y,X-x);w=w-math.pi if w>math.pi/2 else w+math.pi if w<-math.pi/2 else w
        # au tiers du trait, pour rester lisible sur deux planches
        for f in ou: text(c,t,x+(X-x)*f+math.sin(w)*1.2*s*MM,y+(Y-y)*f-math.cos(w)*1.2*s*MM,8.5*s,RED,b=True,ha="c",halo=.7,a=-w)
    c.restore()
def north(c,X,Y,s=1):
    c.set_source_rgb(*INK);c.move_to(X,Y-9*MM*s);c.line_to(X+2.4*MM*s,Y);c.line_to(X,Y-1.8*MM*s);c.close_path();c.fill();c.move_to(X,Y-9*MM*s);c.line_to(X-2.4*MM*s,Y);c.line_to(X,Y-1.8*MM*s);c.close_path();c.set_line_width(.2*MM);c.stroke();text(c,"N",X,Y+4*MM*s,10*s,b=True,ha="c")
def bar(c,X,Y,den,m,n=4,s=7):
    k=1000/den*MM;H=1.3*MM;c.set_line_width(.2*MM)
    for i in range(n):
        c.rectangle(X+i*m/n*k,Y,m/n*k,H);c.set_source_rgb(*((.13,.12,.12) if i%2==0 else (1,1,1)));c.fill_preserve();c.set_source_rgb(*INK);c.stroke()
    for i in range(0,n+1): text(c,("%g"%(i*m/n))+(" m" if i==n else ""),X+i*m/n*k,Y+H+s*1.05,s,ha="c")
def grid(v,step):
    c=v.c;c.save();c.set_source_rgba(.4,.4,.4,.55);c.set_line_width(.12*MM)
    for x in np.arange(math.ceil(v.b[0]/step)*step,v.b[2],step):
        for y in np.arange(math.ceil(v.b[1]/step)*step,v.b[3],step):
            X,Y=v.P(x,y);c.move_to(X-1.3*MM,Y);c.line_to(X+1.3*MM,Y);c.move_to(X,Y-1.3*MM);c.line_to(X,Y+1.3*MM)
    c.stroke();c.restore()
