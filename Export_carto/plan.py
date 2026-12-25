# -*- coding: utf-8 -*-
"""Étape 2 : plan d'ensemble A0 sur fond de relief."""
from rendu import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image
def lire_mnt():
    """grille du MNT au format « surface » de Therion"""
    t=open(MNT,encoding="utf8",errors="replace").read()
    m=re.search(r"^\s*grid ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)\s+(\d+)\s+(\d+)",t,re.M)
    x0,y0,dx,dy=map(float,m.groups()[:4]);nx,ny=int(m[5]),int(m[6])
    v=np.array(t[m.end():].replace("endsurface","").split()[:nx*ny],float)
    return v.reshape(ny,nx)[::-1],x0,y0,dx
Z,x0,y0,dx=lire_mnt()
Z=np.where(Z<=0,np.nan,Z)
MOIS="janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split();_j=datetime.date.today();DATE="%d %s %d"%(_j.day,MOIS[_j.month-1],_j.year)
def shade():
    gy,gx=np.gradient(np.nan_to_num(Z,nan=np.nanmin(Z)),dx);s=np.zeros_like(gx)
    for az,w in((315,.5),(270,.25),(0,.25)):
        a=math.radians(az);n=np.sqrt(1+gx**2+gy**2);h=(math.sin(math.radians(48))-(gx*math.sin(a)+gy*math.cos(a))*math.cos(math.radians(48)))/n;s+=w*h
    g=np.clip((s-.15)/.85,0,1);g=205+50*g**.8;g=np.where(np.isnan(Z),255,g).astype("uint8")[::-1]
    return Image.fromarray(g).resize((Z.shape[1]*3,Z.shape[0]*3),Image.BICUBIC)
IM=shade();W,H=IM.size;b=np.zeros((H,W,4),"uint8");q=np.asarray(IM);b[...,0]=np.minimum(255,q);b[...,1]=q;b[...,2]=np.maximum(0,q.astype(int)-3);b[...,3]=255
SURF=C.ImageSurface.create_for_data(bytearray(b.tobytes()),C.FORMAT_ARGB32,W,H)
X=x0+dx*(np.arange(Z.shape[1])+.0);Y=y0+dx*(np.arange(Z.shape[0]))
CS_=plt.contour(X,Y,Z,levels=np.arange(1000,2400,10));SEG=[(lv,s) for lv,ss in zip(CS_.levels,CS_.allsegs) for s in ss if len(s)>12]
def relief(v,num=True,pas=10):
    c=v.c;c.save();c.rectangle(v.ox*MM,v.oy*MM,v.w*MM,v.h*MM);c.clip();c.set_source_rgb(1,1,1);c.paint()
    X0,Y0=v.P(x0-dx/2,y0+dx*(Z.shape[0]-.5));k=v.k*MM*dx/3;c.save();c.translate(X0,Y0);c.scale(k,k);c.set_source_surface(SURF);c.get_source().set_filter(C.FILTER_GOOD);c.paint();c.restore()
    for lv,s in SEG:
        if s[:,0].max()<v.b[0] or s[:,0].min()>v.b[2] or s[:,1].max()<v.b[1] or s[:,1].min()>v.b[3]: continue
        if lv%pas: continue
        ma=lv%50==0;c.set_source_rgba(.62,.47,.32,.75 if ma else .38);c.set_line_width((.22 if ma else .10)*MM);path(v,s);c.stroke()
        if ma and num and lv%100==0 and len(s)*0+np.hypot(*np.diff(s,axis=0).T).sum()*v.k>120:
            for j in range(40,len(s)-5,220):
                p,u=s[j],s[j+3]-s[j-3]
                if not(v.b[0]+20<p[0]<v.b[2]-20 and v.b[1]+20<p[1]<v.b[3]-20): continue
                a=math.atan2(u[1],u[0]);a=(a+math.pi/2)%math.pi-math.pi/2;Xx,Yy=v.P(*p);text(c,"%d"%lv,Xx+math.sin(a)*2,Yy+math.cos(a)*2,6.2,(.50,.36,.22),ha="c",halo=.4,a=a)
    c.restore()
def table(c,X,Y,w,s=8.5):
    y=Y
    for nm,e,L,R in STAT:
        c.rectangle(X,y-s*.95,s*1.5,s*1.1);c.set_source_rgb(*FILL[e]);c.fill_preserve();c.set_source_rgb(*INK);c.set_line_width(.15*MM);c.stroke()
        text(c,nm,X+s*2,y,s*1.08,b=True);text(c,L,X+w,y,s*1.08,b=True,ha="r");y+=s*1.5
        for a,l,d in R: text(c,a,X+s*2,y,s*.95);text(c,l+" m",X+w*.80,y,s*.95,ha="r");text(c,"–"+d+" m",X+w,y,s*.95,(.4,.38,.36),ha="r");y+=s*1.32
        y+=s*.7
    return y
def legend(c,X,Y,cw,cols=3,rh=6.4,s=8):
    I=[("wall","paroi topographiée"),("wd","paroi présumée ou non levée"),("nul","cheminement sans parois dessinées"),("pit","ressaut, puits"),("chimney","cheminée"),("slope","pente"),("contour","ligne de forme"),("wf","rivière"),("water","eau libre"),("sump","siphon"),("entrance","entrée"),("continuation","suite possible"),("air-hiv","courant d’air en hiver"),("air-ete","courant d’air en été"),("air-inc","courant d’air, saison non notée"),("air-int","intensité : plus il y a de barbules (1 à 5), plus il est fort"),("plus","départ à escalader"),("moins","départ à descendre"),("water-flow","écoulement"),("narrow-end","étroiture"),("breakdown-choke","trémie, bouchon"),("dig","désobstruction"),("blocks","blocs"),("pebbles","cailloutis"),("cote","cote depuis l’entrée"),("pp","P20, R5, E8 : puits, ressaut, escalade")]
    n=math.ceil(len(I)/cols)
    for i,(t,tx) in enumerate(I):
        x=X+(i//n)*cw*MM;y=Y+(i%n)*rh*MM;c.set_dash([]);c.set_source_rgb(*INK);v=V(c,0,0,1000,x/MM,y/MM-5,10,10);P=np.array([[0.,5.],[10.,5.]])
        if t in("wall","wd"): c.set_line_width(.3*MM);c.set_dash([.9*MM,.7*MM] if t=="wd" else []);path(v,P);c.stroke();c.set_dash([])
        elif t=="nul": c.set_source_rgb(.45,.45,.45);c.set_line_width(.2*MM);c.set_dash([1.2*MM,.8*MM]);path(v,P);c.stroke();c.set_dash([])
        elif t=="pit": c.set_line_width(.17*MM);path(v,P);c.stroke();ticks(v,P,.75,.62)
        elif t=="chimney": c.set_line_width(.18*MM);c.set_dash([.7*MM,.5*MM]);path(v,P);c.stroke();c.set_dash([]);ticks(v,P,1.4,.5)
        elif t=="slope": c.set_line_width(.11*MM);ticks(v,P-[0,1],.8,2.1)
        elif t=="contour": c.set_source_rgb(.42,.40,.38);c.set_line_width(.12*MM);path(v,P);c.stroke()
        elif t=="wf": c.set_source_rgb(*BLUE);riviere(v,P)
        elif t in("water","sump"): c.rectangle(x+1*MM,y-1.6*MM,8*MM,3.2*MM);c.set_source_rgb(*((.45,.70,.90) if t=="water" else (.10,.35,.68)));c.fill()
        elif t in("plus","moins"): signe(v,(5,5),t=="plus")
        elif t in("air-hiv","air-ete","air-inc"): sym(v,dict(t="air-draught",st={"air-hiv":"winter","air-ete":"summer"}.get(t,""),p=(5,5),o=90),True)
        elif t=="air-int":
            for q,k in((1.6,"xs"),(5,"m"),(8.4,"xl")): sym(v,dict(t="air-draught",st="",p=(q,5),o=0,ech=k),True)
        elif t=="cote": text(c,"-442",x+5*MM,y+.9*MM,s,RED,ha="c")
        elif t=="pp": text(c,"P20",x+5*MM,y+.9*MM,s,(.25,.25,.27),ha="c")
        else: sym(v,dict(t=t,st="",p=(5,5),o=90 if t!="entrance" else 0),True)
        text(c,tx,x+12.5*MM,y+s*.34,s)
def para(c,t,X,Y,w,s,col=(.3,.29,.28)):
    y=Y
    for p in t.split("\n"):
        c.select_font_face(FONT,C.FONT_SLANT_NORMAL,C.FONT_WEIGHT_NORMAL);c.set_font_size(s);l=""
        for q in p.split(" "):
            if c.text_extents(l+" "+q)[4]>w: text(c,l,X,y,s,col);y+=s*1.35;l=q
            else: l=(l+" "+q).strip()
        text(c,l,X,y,s,col);y+=s*1.75
    return y
def big(l):
    if l["k"] in("cave","nom","gal"): return l["t"].lower() not in("puits","salle","trou","boyau","méandre","fossiles","serpent","coeur","brisé","col","puits remontant","passage bas","faille","amont","galerie fossile","méandre actif") and not l["t"].startswith(("Lucarne","Pot d"))
    m=re.match(r"[PE] ?(\d+)",l["t"]);
    if l["k"] in("puits","puitsn") and m: return int(m[1])>=40
    return l["k"]=="note" and "jonction" in l["t"].lower()
if __name__=="__main__":
    den=ECHELLE_PLAN;pw,ph=841,1189;s=C.PDFSurface(os.path.join(SORTIE,"Clot_d_Aspres_plan_A0.pdf"),pw*MM,ph*MM);c=C.Context(s)
    s.set_metadata(C.PDF_METADATA_TITLE,"Réseau du Clot d'Aspres – plan d'ensemble") if hasattr(s,"set_metadata") else None
    c.set_source_rgb(1,1,1);c.paint();M=22
    text(c,"Réseau du Clot d’Aspres",M*MM,44*MM,66,b=True);text(c,"Villard-de-Lans, Vercors (Isère)  ·  plan d’ensemble au 1/%d"%den,M*MM,57*MM,24,(.36,.34,.32))
    text(c,LONGUEUR+" topographiés",(pw-M)*MM,40*MM,34,b=True,ha="r");text(c,NOTE_APPROX,(pw-M)*MM,49*MM,18,(.36,.34,.32),ha="r");text(c,"dénivelé total "+DENIVELE+", "+ALTITUDES,(pw-M)*MM,58*MM,18,(.36,.34,.32),ha="r")
    c.set_source_rgb(*INK);c.set_line_width(.5*MM);c.move_to(M*MM,65*MM);c.line_to((pw-M)*MM,65*MM);c.stroke()
    top=74;hh=925;ww=390;gap=pw-2*M-2*ww
    den=ECHELLE_PLAN;R=[]
    # bande nord à gauche, bande sud à droite
    va=V(c,*COIN_NORD,den,M,top,ww,hh);vb=V(c,*COIN_SUD,den,M+ww+gap,top,ww,hh)
    tl=[]
    for v,name in((va,"Moitié nord : réseaux inférieur et médian"),(vb,"Moitié sud : réseaux médian et supérieur")):
        relief(v);grid(v,250);cave(v,False)
        for p in PT:
            if p["t"]=="entrance": sym(v,p)
        p,l=labels(v,LAB,1.32,24,[(v.P(*q['p'])[0]-3,v.P(*q['p'])[1]-3,v.P(*q['p'])[0]+3,v.P(*q['p'])[1]+3) for q in PT if q['t']=='entrance'],big,.7,2.2,.022);tl+=[x["t"] for x in l];print(name,len(p),[x["t"].replace("\n"," ") for x in l][:40])
        ecarts(v,1.15,(.5,))
        c.set_source_rgb(*INK);c.set_line_width(.35*MM);c.rectangle(v.ox*MM,v.oy*MM,v.w*MM,v.h*MM);c.stroke()
        w,_=size(c,name,15,False,True);c.rectangle(v.ox*MM,v.oy*MM,w+10*MM,11*MM);c.set_source_rgb(1,1,1);c.fill_preserve();c.set_source_rgb(*INK);c.stroke();text(c,name,(v.ox+5)*MM,(v.oy+7.4)*MM,15,b=True)
    for v,o,t in((va,vb,"raccord avec la moitié sud"),(vb,va,"raccord avec la moitié nord")):
        yl=vb.b[3] if v is va else va.b[1]
        Xa,Ya=v.P(v.b[0],yl);c.set_source_rgb(*RED);c.set_line_width(.3*MM);c.set_dash([4*MM,2*MM]);c.move_to(Xa,Ya);c.line_to(Xa+v.w*MM,Ya);c.stroke();c.set_dash([]);text(c,t,Xa+(v.w-4)*MM,Ya-1.5*MM,10,RED,it=True,ha="r",halo=.6)
    y=top+hh+14
    text(c,"Développement et profondeur",M*MM,y*MM,17,b=True);table(c,M*MM,(y+9)*MM,205*MM,12.6)
    text(c,"Légende",(M+235)*MM,y*MM,17,b=True);legend(c,(M+235)*MM,(y+9)*MM,102,3,9.2,13)
    north(c,(M+252)*MM,(y+98)*MM,1.7);bar(c,(M+280)*MM,(y+91)*MM,den,400,4,11);text(c,"1/%d, Lambert-93. Quadrillage de 250 m. Relief : MNT au pas de 4 m, courbes tous les 10 m."%den,(M+280)*MM,(y+106)*MM,10.5,(.36,.34,.32))
    text(c,"Auteurs",(M+560)*MM,y*MM,17,b=True);yy=para(c,AUT,(M+560)*MM,(y+9)*MM,237*MM,11)
    para(c,"Trois petites cavités de la Fauge, à plus de 400 m au nord du réseau, figurent dans l’atlas. Les jonctions des Nuits Blanches avec les Brumes Matinales et avec Jeunesse d’Automne sont franchies, mais présentent un écart topographique de 85 m : elles ne sont pas raccordées ici, et la descente des Nuits Blanches est à relever.\nHabillage et cheminement : Therion, export du "+DATE+".",(M+560)*MM,yy+6,237*MM,11)
    s.finish()
