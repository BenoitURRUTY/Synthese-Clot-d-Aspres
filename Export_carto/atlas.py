# -*- coding: utf-8 -*-
"""Étape 3 : atlas A4 ; choix des planches, index, renvois et liens."""
from plan import *
from shapely.ops import unary_union
DEN=ECHELLE_ATLAS;W,H=186,226;OX,OY=12,24;tw,th=W*DEN/1000,H*DEN/1000;ov=8
geo=[SC[i]["poly"] for i in SC if SC[i]["poly"] is not None and SC[i]["n"]!="SP-Jonction"]
from shapely.geometry import LineString
geo+=[LineString([a[:2],b[:2]]).buffer(.5) for a,b,_ in NUL]
U=unary_union(geo).simplify(.5);x0,y0,x1,y1=U.bounds
def _ctr(k):
    b=unary_union([s["poly"] for s in SC.values() if re.search(k,s["sv"]) and s["poly"] is not None]).bounds
    return (b[0]+b[2])/2,(b[1]+b[3])/2
# petites cavités à part, page 5 (centre calculé sur leur dessin)
PET=[(n,)+_ctr(k) for n,k in (("Grotte du Serpen-Terre (CAF-236)","Serpent-Terre"),("Perte de la Fauge et scialet de la Fauge n°1","PerteFauge|ScialetFauge1"),("Scialet Apocalypso","Apocalypso"),("FJS-P08","FJSP08"))]
Q=[]
def smp(co):
    if len(co)<2: return
    P=np.array(co)[:,:2]
    for p,q in zip(P,P[1:]):
        n=max(1,int(np.hypot(*(q-p))/3));Q.extend(p+(q-p)*np.arange(n)[:,None]/n)
for i in SC:
    if SC[i]["poly"] is not None and SC[i]["n"]!="SP-Jonction":
        for r in SC[i]["rings"]: smp(r)
for a_,b_,_ in NUL: smp([a_,b_])
Q=np.array(Q);Q=Q[~np.any([np.hypot(Q[:,0]-x,Q[:,1]-y)<60 for _,x,y in PET],axis=0)];Q=np.unique(np.round(Q/3),axis=0)*3
MG=3;iw,ih=tw-2*MG,th-2*MG
def ins(t,Q=Q): return (Q[:,0]>=t[0]+MG-.1)&(Q[:,0]<=t[0]+tw-MG+.1)&(Q[:,1]>=t[1]+MG-.1)&(Q[:,1]<=t[1]+th-MG+.1)
import os,json
PL=os.path.join(ICI,"planches.json")
if os.path.exists(PL) and not RECALCULER_PLANCHES: T=json.load(open(PL))
else:
    from scipy.optimize import milp,LinearConstraint,Bounds
    from scipy.sparse import csr_matrix
    q8=np.unique(np.round(Q/9),axis=0)*9
    X=np.arange(Q[:,0].min()-tw+20,Q[:,0].max(),13);Y=np.arange(Q[:,1].min()-th+20,Q[:,1].max(),13);C_=[];rows=[];cols=[]
    for x in X:
        for y in Y:
            k=np.nonzero((q8[:,0]>=x+9)&(q8[:,0]<=x+tw-9)&(q8[:,1]>=y+9)&(q8[:,1]<=y+th-9))[0]
            if len(k)>6: rows+=list(k);cols+=[len(C_)]*len(k);C_.append((x,y,len(k)))
    print("candidats",len(C_),"points",len(q8));A=csr_matrix((np.ones(len(rows)),(rows,cols)),shape=(len(q8),len(C_)))
    c1=1-1e-4*np.array([z[2] for z in C_])/50
    r=milp(c1,constraints=LinearConstraint(A,1,np.inf),integrality=np.ones(len(C_)),bounds=Bounds(0,1),options=dict(time_limit=TEMPS_MAX_PLANCHES,mip_rel_gap=.02));print(r.message)
    T=[[C_[k][0],C_[k][1]] for k in np.nonzero(r.x>.5)[0]]
    # recentrage sans perdre de point
    cnt=sum(ins(t).astype(int) for t in T)
    for t in T:
        own=Q[ins(t)&(cnt==1)]
        if len(own): 
            al=Q[ins(t)];nx=(al[:,0].min()+al[:,0].max()-tw)/2;ny=(al[:,1].min()+al[:,1].max()-th)/2;u=[nx,ny]
            if (ins(u)|~(ins(t)&(cnt==1))).all(): cnt+=ins(u).astype(int)-ins(t).astype(int);t[0],t[1]=u
    # planches devenues inutiles : retirées tant que tout reste couvert, puis nouveau recentrage
    def commun(a,b,Ia,Ib): return (Ia&Ib).sum()/max(1,min(Ia.sum(),Ib.sum()))
    while True:
        I=[ins(t) for t in T];cnt=np.sum(I,axis=0)
        k=[(i.sum(),n) for n,i in enumerate(I) if not (i&(cnt==1)).any()]
        if not k: break
        T.pop(min(k)[1])
    # deux planches voisines dont le contenu propre tient dans une seule : une seule suffit
    encore=True
    while encore:
        encore=False;I=[ins(t) for t in T];cnt=np.sum(I,axis=0)
        for a in sorted(range(len(T)),key=lambda n:(I[n]&(cnt==1)).sum()):
            for b in range(len(T)):
                if a==b or abs(T[a][0]-T[b][0])>tw or abs(T[a][1]-T[b][1])>th: continue
                p=Q[(I[a]|I[b])&(cnt-I[a].astype(int)-I[b].astype(int)==0)];lo,hi=p.min(0),p.max(0)
                if hi[0]-lo[0]<=iw and hi[1]-lo[1]<=ih:
                    T=[t for n,t in enumerate(T) if n not in(a,b)]+[[(lo[0]+hi[0]-tw)/2,(lo[1]+hi[1]-th)/2]];encore=True;break
            if encore: break
    # deux planches presque semblables : on cherche une seule position qui les remplace, sinon on les écarte l'une de l'autre
    refus=set()
    while True:
        I=[ins(t) for t in T];cnt=np.sum(I,axis=0);k=sorted(((commun(T[a],T[b],I[a],I[b]),a,b) for a in range(len(T)) for b in range(a) if (round(T[a][0]),round(T[a][1]),round(T[b][0]),round(T[b][1])) not in refus),reverse=True)
        if not k or k[0][0]<.45: break
        _,a,b=k[0];reste=~np.any([I[n] for n in range(len(T)) if n not in(a,b)],axis=0);bes=Q[(I[a]|I[b])&reste];lo,hi=bes.min(0),bes.max(0)
        if hi[0]-lo[0]<=iw and hi[1]-lo[1]<=ih:
            u=[(lo[0]+hi[0]-tw)/2,(lo[1]+hi[1]-th)/2];T=[t for n,t in enumerate(T) if n not in(a,b)]+[u];continue
        # b garde sa place ; a est recentrée sur ce qu'elle est seule à montrer, en s'éloignant de b
        refus.add((round(T[a][0]),round(T[a][1]),round(T[b][0]),round(T[b][1])))
        for a,b in((a,b),(b,a)):
            seul=Q[I[a]&(cnt==1)];lo,hi=seul.min(0),seul.max(0);best=None
            for x in np.linspace(hi[0]-tw+MG,lo[0]-MG,15):
                for y in np.linspace(hi[1]-th+MG,lo[1]-MG,15):
                    J=ins([x,y]);m=max(commun(None,None,J,I[n]) for n in range(len(T)) if n!=a)-.0002*J.sum()/10
                    if (best is None or m<best[0]) and J[I[a]&(cnt==1)].all(): best=(m,[x,y])
            if best and best[0]<_-.08: T[a]=best[1];break
    I=[ins(t) for t in T]
    print("doublons restants",[(a,b) for a in range(len(T)) for b in range(a) if commun(None,None,I[a],I[b])>.6])
    json.dump([[float(x) for x in t] for t in T],open(PL,"w"))
def covered(T): return np.any([ins(t) for t in T],axis=0)
T.sort(key=lambda t:(-round((t[1])/(th*.55)),t[0]))
print('points hors planches',(~covered(T)).sum(),len(Q))
print("planches",len(T))
NMS={"2-Soeurs":"2 Soeurs","Bagnards":"Bagnards","Bourrasque":"Bourrasque","bourrasque":"Bourrasque","collecteur_bourrasque":"Bourrasque","Caverne_des_clos":"Caverne des Clos","Nymphe":"Nymphe Émue","Oreade":"Oréade","P200":"P200","Mistral":"Mistral","pre_achard-tot":"Pré-Achard","Silence":"Silence","Blizzard":"Blizzard","riviere_casse_pieds":"Blizzard","brumes-tot":"Brumes Matinales","Amadjide":"Amadjide","Apocalypso":"Apocalypso","Brise_de_Coeur":"Brise de Cœur","CAF-132":"Chambre Froide","CAF-131":"CAF-131","Scialet_Candy":"Candy","Femmes-Fortes":"Femmes Fortes","Grotte_du_Clot_Aspres":"Grotte du Clot d’Aspres","Scialet_Jeunesse_Automne":"Jeunesse d’Automne","reseau_classique":"Nuits Blanches","jonction_nuits_blanches-brumes_matinales":"Nuits Blanches","grosse_galerie":"Nuits Blanches","patayoyo":"Nuits Blanches","vlad":"Nuits Blanches","Scialet_de_la_Malleole":"Malléole","Soleil-Trompeur":"Soleil Trompeur","TQF":"TQF","Castor":"Grand Castor","nuits_blanches":"Nuits Blanches","FJSP08":"FJS-P08","Antre":"Antre des Glaces","Grotte_du_Serpent-Terre":"Serpen-Terre","PerteFauge":"Perte de la Fauge","ScialetFauge1":"Scialet de la Fauge n°1"}
def cav(sv): return NMS.get(sv.split(".")[0],sv.split(".")[0])
ETN={"sup":"réseau supérieur","med":"réseau médian","inf":"réseau inférieur","fau":"vallon de la Fauge"}
P0=6
IDX=collections.defaultdict(set);names=[]
def core(t): return box(t[0]+4,t[1]+4,t[0]+tw-4,t[1]+th-4)
for n,t in enumerate(T):
    A=collections.Counter();E=collections.Counter();b=box(t[0],t[1],t[0]+tw,t[1]+th)
    for i in SC:
        s=SC[i]
        if s["poly"] is not None and s["poly"].intersects(b) and s["n"]!="SP-Jonction": a=s["poly"].intersection(b).area; A[cav(s["sv"])]+=a;E[s["et"]]+=a
    for a_,b_,q in NUL:
        if b.contains(Point(a_[:2])): A[cav(".".join(reversed(q.split(".")[2:3])))]+=1
    names.append(([k for k,_ in A.most_common(4)],E.most_common(1)[0][0] if E else "inf"))
LK=[]
def loc(c,X,Y,w,h,cur=None,num=False,yb=0,den=1000):
    v=V(c,902475,yb,den,X,Y,w,h);c.save();c.rectangle(X*MM,Y*MM,w*MM,h*MM);c.clip_preserve();c.set_source_rgb(.975,.975,.97);c.fill()
    for i in ZS:
        s=SC[i]
        if s["poly"] is None: continue
        c.set_source_rgb(*[q*.55 for q in FILL[s["et"]]])
        for r in s["rings"]: path(v,r,True,.1)
        c.fill_preserve();c.set_line_width(.08*MM);c.stroke()
    for n,t in enumerate(T):
        a,b=v.P(t[0],t[1]+th);A,B=v.P(t[0]+tw,t[1])
        if num:
            c.set_source_rgba(*RED,.55);c.set_line_width(.15*MM);c.rectangle(a,b,A-a,B-b);c.stroke()
            out_x=A+1.2*MM if (t[0]+tw/2)>902990 else a-1.2*MM
            nn=str(n+P0);LK.append((2,(a+A)/2-6,(b+B)/2-5,(a+A)/2+6,(b+B)/2+5,n+P0))
            text(c,nn,(a+A)/2,(b+B)/2+2.6,7.6,RED,b=True,ha="c",halo=.55)
        elif n==cur: c.set_source_rgba(*RED,.25);c.rectangle(a,b,A-a,B-b);c.fill_preserve();c.set_source_rgb(*RED);c.set_line_width(.3*MM);c.stroke()
    if num:
        for q,x,y in PET[2:]: X_,Y_=v.P(x,y);c.new_path();c.set_source_rgb(*RED);c.arc(X_,Y_,1*MM,0,7);c.fill();text(c,'5',X_+2*MM,Y_+2.6,7.6,RED,b=True,halo=.5)
    c.restore();return v
if __name__=="__main__":
    OUT=os.path.join(SORTIE,"Clot_d_Aspres_atlas_A4.pdf")
    PW,PH=210,297;s=C.PDFSurface(OUT,PW*MM,PH*MM);c=C.Context(s)
    GR=(.36,.34,.32);lost=[]
    # planches d'abord calculées pour l'index : pages 5 et suivantes
    N=len(T)+4
    # 1 couverture
    v=V(c,902015,6436985,14100,0,0,210,297);relief(v,False,50);cave(v,False)
    c.rectangle(0,0,PW*MM,62*MM);c.set_source_rgba(1,1,1,.93);c.fill()
    text(c,"Réseau du Clot d’Aspres",14*MM,30*MM,36,b=True);text(c,"Atlas topographique au 1/%d"%DEN,14*MM,42*MM,17,GR);text(c,"Villard-de-Lans, Vercors (Isère)  ·  "+DATE.split(" ",1)[1],14*MM,51*MM,11,GR)
    c.rectangle(0,277*MM,PW*MM,20*MM);c.set_source_rgba(1,1,1,.93);c.fill();text(c,"%s topographiés  ·  dénivelé total %s  ·  %d planches"%(LONGUEUR,DENIVELE,len(T)+1),14*MM,289*MM,11,b=True)
    c.show_page()
    # 2 tableau d'assemblage
    text(c,"Tableau d’assemblage",12*MM,20*MM,20,b=True);text(c,"Les numéros sont ceux des pages.",12*MM,27*MM,9,GR)
    loc(c,66,36,64,162,None,True,6439030,13800);loc(c,134,36,64,162,None,True,6436940,13800);text(c,'moitié nord',66*MM,34*MM,9,b=True);text(c,'moitié sud',134*MM,34*MM,9,b=True);text(c,'Au nord du cadre : Serpen-Terre, Perte de la Fauge, scialet de la Fauge n°1 (p. 5).',66*MM,203*MM,7.5,GR);y=42*MM
    for e in("inf","med","sup","fau"):
        c.rectangle(12*MM,y-7,10,9);c.set_source_rgb(*FILL[e]);c.fill_preserve();c.set_source_rgb(*INK);c.set_line_width(.15*MM);c.stroke();text(c,ETN[e][0].upper()+ETN[e][1:],17*MM,y,8.6,b=True);y+=4.8*MM
        cs=collections.defaultdict(set)
        for n,(a,_) in enumerate(names):
            for q in a: cs[q].add(n+P0)
        for q in("Serpen-Terre","Perte de la Fauge","Scialet de la Fauge n°1","Apocalypso","FJS-P08"): cs[q].add(5)
        for q in sorted({cav(SC[i]["sv"]) for i in SC if SC[i]["et"]==e and SC[i]["n"]!="SP-Jonction"}):
            pg=sorted(cs[q]);
            if not pg: continue
            txt="%s, p. %s"%(q,", ".join(map(str,pg)));y=para(c,txt,17*MM,y,50*MM,8,INK)-1.5
        y+=3.5*MM
    c.show_page()
    # 3 légende et auteurs
    text(c,"Légende",12*MM,20*MM,20,b=True);legend(c,14*MM,30*MM,92,2,6.7,9.5)
    text(c,"Développement et profondeur",12*MM,120*MM,14,b=True);table(c,12*MM,129*MM,120*MM,9)
    para(c,"Échelle des planches : 1/"+str(DEN)+". Quadrillage de 50 m, nord Lambert-93 en haut. Deux planches voisines se recouvrent de quelques mètres ; les flèches en marge renvoient à la page suivante. Les coordonnées ne sont pas imprimées.",140*MM,129*MM,58*MM,8.5)
    text(c,"Auteurs",12*MM,232*MM,14,b=True);para(c,AUT,12*MM,240*MM,186*MM,7.6);c.show_page()
    IP=[]
    pages=[]
    # 4 : index écrit après calcul ; on calcule les labels de chaque planche sur une surface muette
    for n,t in enumerate(T):
        cb=box(t[0],t[1],t[0]+tw,t[1]+th)
        for l in LAB:
            if l["k"] in("cave","nom","gal","puitsn") and cb.contains(Point(l["x"],l["y"])) and big(l): IDX[re.sub(r"\s+"," ",l["t"].replace("\n"," "))].add(n+P0)
    text(c,"Index des lieux",12*MM,18*MM,20,b=True);ks=sorted(IDX,key=lambda k:"".join(x for x in unicodedata.normalize("NFD",k.lower()) if x.isalnum()))
    cols=4;rows=math.ceil(len(ks)/cols);rh=min(9.4,(262*MM)/rows)
    for i,k in enumerate(ks):
        x=(12+(i//rows)*47)*MM;y=27*MM+(i%rows)*rh;pg=", ".join(map(str,sorted(IDX[k])));k2=k
        while size(c,k2,6.2,False,False)[0]>45*MM-size(c,pg,6.2,False,True)[0]-6: k2=k2[:-2].rstrip()+"…" if not k2.endswith("…") else k2[:-3].rstrip()+"…"
        text(c,k2,x,y,6.2);text(c,pg,x+44.5*MM,y,6.2,RED,b=True,ha="r")
    print("index",len(ks),"interligne",rh);c.show_page()
    text(c,"Petites cavités isolées",12*MM,18*MM,20,b=True);text(c,"Situation : voir le tableau d’assemblage, points rouges pour Apocalypso et FJS-P08 ; les autres sont au nord du cadre.",12*MM,25*MM,9,GR);text(c,"5",(PW-12)*MM,18*MM,22,RED,b=True,ha="r")
    for i,(q,x,y) in enumerate(PET):
        X,Y=12+(i%2)*95,36+(i//2)*120;text(c,q,X*MM,(Y-2)*MM,10,b=True);v=V(c,x-91*.375,y-104*.375,DEN,X,Y,91,104);grid(v,50);cave(v);labels(v,LAB,1,20,None,None,.6,.9,.035);c.set_source_rgb(*INK);c.set_line_width(.3*MM);c.rectangle(X*MM,Y*MM,91*MM,104*MM);c.stroke()
    bar(c,14*MM,266*MM,DEN,50,5,7);text(c,"1/%d"%DEN,84*MM,267.4*MM,9,b=True);north(c,110*MM,273*MM);c.show_page()
    for n,t in enumerate(T):
        nm,e=names[n];c.set_source_rgb(1,1,1);c.paint()
        text(c,"  ·  ".join(nm) if nm else "",OX*MM,15*MM,13 if len(nm)<4 else 11,b=True);text(c,ETN[e],OX*MM,20.5*MM,8.5,GR);text(c,str(n+P0),(PW-12)*MM,18*MM,22,RED,b=True,ha="r")
        v=V(c,t[0],t[1],DEN,OX,OY,W,H);grid(v,50);cave(v)
        B=box(*v.b);ob=[]
        for p in PT:
            if p["t"] in("continuation","entrance","air-draught","water-flow","narrow-end","dig","breakdown-choke") and B.contains(Point(p["p"])): X,Y=v.P(*p["p"]);ob.append((X-4,Y-4,X+4,Y+4))
        p,l=labels(v,LAB,1.0,20,ob,None,.6,.9,.035);lost+=[(n+P0,x["t"].replace("\n"," ")) for x in l]
        ecarts(v)
        c.set_source_rgb(*INK);c.set_line_width(.3*MM);c.rectangle(OX*MM,OY*MM,W*MM,H*MM);c.stroke()
        # renvois
        cx,cy=t[0]+tw/2,t[1]+th/2;PRIS=collections.defaultdict(list)
        def libre(cote,x,pas,lo,hi):
            for k in range(40):
                for z in (x+k*3,x-k*3):
                    if lo<=z<=hi and all(abs(z-q_)>=pas for q_ in PRIS[cote]): PRIS[cote].append(z);return z
            return x
        for m_,u in enumerate(T):
            if m_==n: continue
            du=u[0]-t[0];dv=u[1]-t[1];I=B.intersection(box(u[0],u[1],u[0]+tw,u[1]+th)).intersection(U)
            if I.is_empty: continue
            q=I.centroid
            if abs(dv)>abs(du)*.6 and abs(dv)>20: X=min(max(v.P(q.x,0)[0],(OX+6)*MM),(OX+W-6)*MM);X=libre('h' if dv>0 else 'b',X,34,(OX+6)*MM,(OX+W-6)*MM);Y=(OY-1.6)*MM if dv>0 else (OY+H+4)*MM;tx=("▲ " if dv>0 else "▼ ")+"p. %d"%(m_+P0);text(c,tx,X,Y,7.5,RED,b=True,ha="c");LK.append((n+P0,X-14,Y-8,X+14,Y+3,m_+P0))
            elif abs(du)>20: Y=min(max(v.P(0,q.y)[1],(OY+6)*MM),(OY+H-6)*MM);Y=libre('d' if du>0 else 'g',Y,26,(OY+6)*MM,(OY+H-6)*MM);X=(OX+W+4.2)*MM if du>0 else (OX-2)*MM;text(c,"p. %d"%(m_+P0),X,Y,7.5,RED,b=True,ha="c",a=math.pi/2);LK.append((n+P0,X-8,Y-14,X+3,Y+14,m_+P0))
        bar(c,(OX+2)*MM,(PH-32)*MM,DEN,50,5,7);text(c,"1/%d"%DEN,(OX+72)*MM,(PH-30.6)*MM,9,b=True);north(c,(OX+98)*MM,(PH-25)*MM,1.0)
        text(c,"Réseau du Clot d’Aspres – atlas 2026 – GUCEM, Styx4D",(OX+2)*MM,(PH-14)*MM,7,GR)
        # situation : bandeau vertical réduit
        lw=(x1-x0+60);lh=1150.;yb=min(max(cy-lh/2,y0-30),y1+30-lh);vv=V(c,x0-30,yb,lh/40*1000*1.0/1000*1000/1.0,PW-12-lw*40/lh,PH-45+2.5,lw*40/lh,40)
        c.save();c.rectangle(vv.ox*MM,vv.oy*MM,vv.w*MM,vv.h*MM);c.clip_preserve();c.set_source_rgb(.965,.965,.96);c.fill()
        for i in ZS:
            z=SC[i]
            if z["poly"] is None: continue
            for r in z["rings"]: path(vv,r,True,.13)
            c.set_source_rgb(*[q_*.6 for q_ in FILL[z["et"]]]);c.fill()
        a,b=vv.P(t[0],t[1]+th);A_,B_=vv.P(t[0]+tw,t[1]);c.set_source_rgba(*RED,.18);c.rectangle(a,b,A_-a,B_-b);c.fill_preserve();c.set_source_rgb(*RED);c.set_line_width(.3*MM);c.stroke();c.restore()
        c.show_page()
    s.finish()
    from pypdf import PdfReader,PdfWriter
    from pypdf.annotations import Link
    w=PdfWriter(clone_from=OUT);HH=PH*MM
    for p_,a,b,A_,B_,t_ in LK: w.add_annotation(p_-1,Link(rect=(a,HH-B_,A_,HH-b),target_page_index=t_-1,border=[0,0,0]))
    w.add_metadata({"/Title":"Réseau du Clot d'Aspres - atlas"})
    for pg in w.pages: pg.compress_content_streams(9)
    w.write(OUT);print('étiquettes non placées',len(lost),lost[:60])
