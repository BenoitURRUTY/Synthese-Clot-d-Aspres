# -*- coding: utf-8 -*-
"""Range un projet Therion selon la structure CAVITE/CAVITE.thconfig, -tot.th, -maps.th, Data/, Outputs/, Archive/.
   python reorg.py <projet>            liste ce qui serait fait
   python reorg.py <projet> --faire    déplace, corrige les références, écrit le journal
   python reorg.py <projet> --annuler  remet tout en place d'après le journal"""
import csv,os,re,sys
R=os.path.abspath(sys.argv[1]);os.chdir(R);JR="Archive/Reorganisation_2026-12-25.csv"
B=os.path.basename;D=os.path.dirname;J=lambda *a:os.path.normpath(os.path.join(*a)).replace("\\","/")
def tous():
    return [J(d,f) for d,s,fs in os.walk(".") if ".git" not in d.replace("\\","/").split("/") for f in fs]
def lire(f):
    b=open(f,"rb").read()
    try:return b.decode("utf-8"),"utf-8"
    except UnicodeDecodeError:return b.decode("cp1252"),"cp1252"
SRC=(".th",".thconfig",".thc",".th2")
def source(f): return f.lower().endswith(SRC) and not f.startswith(("GIS/","Outputs/","Export_carto/")) and "/Outputs/" not in f and os.path.getsize(f)<3e6
def refs(f,t):
    """(début, fin, chemin écrit) de chaque chemin cité : input, source, images de fond"""
    for m in re.finditer(r'(?m)^[ \t]*(?:#+[ \t]*)?(?:input|source|load)[ \t]+(?:"([^"\r\n]+)"|([^\s"#]+))',t):
        g=1 if m[1] else 2;yield m.start(g),m.end(g),m[g]
    for m in re.finditer(r'(?m)^##XTHERION## xth_me_image_insert .*?(?:\{([^{}\r\n]*\.(?:png|jpe?g|xvi|gif|pnm|ppm))\}|([^\s{}]+\.(?:png|jpe?g|xvi|gif|pnm|ppm)))',t,re.I):
        g=1 if m[1] else 2;yield m.start(g),m.end(g),m[g]

def plan(F):
    M={};S=set(F)
    def mv(a,b):
        if a in S and a!=b and a not in M: M[a]=b
    def dossier(a,b):
        for f in F:
            if f.startswith(a+"/"): mv(f,b+f[len(a):])
    # --- racine
    mv("synthese.th","synthese-tot.th")
    for x in ("synthese_plan.xvi","synthese_coupe.xvi"): mv(x,"Data/"+x)
    mv("synthese.sql","Outputs/synthese.sql")
    for x in ("boucles.qml","outline2d.qml","fig5_segments.qml"): mv(x,"GIS/Styles/"+x)
    for x in ("boite_topo.toml","boite_planches.json"): mv(x,"Export_carto/"+x)
    dossier("Archive_amont","Archive")
    # --- secteurs
    mv("Data/Sup/Sup-map.th","Data/Sup/Sup-maps.th");mv("Data/Fauge/Fauges-map.th","Data/Fauge/Fauge-maps.th");mv("Data/Median/Median_maps.th","Data/Median/Median-maps.th")
    mv("Data/Inf/Inferieur-maps.th","Data/Inf/Inf-maps.th");mv("Data/Inf/Inferieur.thconfig","Data/Inf/Inf.thconfig")
    # --- anciens documents : un seul dossier Archive par cavité
    for d in sorted({D(f) for f in F if f.startswith("Data/")}|{D(D(f)) for f in F if f.startswith("Data/")}):
        b=B(d)
        if "/Outputs" in d or re.search(r"/Archive(/|$)",d): continue
        if b in ("Archives","Old","Source"): dossier(d,J(D(d),"Archive"))
        elif b in ("MapToCave","MapToDat"): dossier(d,J(D(d),"Archive/MapToDat"))
    dossier("Data/Median/Data/Brumes_matinales/Data/topo_papier","Data/Median/Data/Brumes_matinales/Archive/topo_papier")
    # --- cavités
    for c in sorted({D(f) for f in F if re.match(r"Data/.*/Data/[^/]+/[^/]+\.thconfig$",f)}):
        n=B(c);ici=[f for f in F if D(f)==c];th=[f for f in F if D(f)==c+"/Data"]
        if n=="Nuits_Blanches":
            for x in ("nuits_blanches_3D.th","nuits_blanches_3D.thconfig","nuits_blanches_coupe.th","nuits_blanches_coupe.thconfig","reseau_de_vlad.th","reseau_vlad.thconfig"): mv(c+"/"+x,c+"/Archive/"+x)
            mv(c+"/nuits_blanches_maps.th",c+"/nuits_blanches-maps.th")
        else:
            p=n
            for f in ici:                       # même nom à la casse près : on garde l'écriture existante (git sous Windows ne voit pas la différence)
                m=re.match(r"(.+)-tot\.th$",B(f))
                if m and m[1].lower()==n.lower(): p=m[1]
            for f in ici:
                b=B(f)
                if re.search(r"(?i)-xvi\.thconfig$",b): z=p+"-xvi.thconfig"
                elif b.endswith(".thconfig"): z=p+".thconfig"
                elif re.search(r"[-_]tot\.th$",b): z=p+"-tot.th"
                elif re.search(r"[-_]maps?\.th$",b): z=p+"-maps.th"
                else: continue
                if z.lower()!=b.lower(): mv(f,c+"/"+z)
        # dessins : N-plan.th2, N-coupe.th2 (le contenu décide) ; mesures : N.th quand le fichier porte un nom quelconque
        T={"Brise_de_Coeur":{"Brise_coeur_plan.th2":"@-plan.th2"},"Candy":{"plan.th2":"@-plan.th2","Scialet_Candy.th":"@.th"},"Castor":{"castor.th2":"castor-plan.th2"},
           "FJS-P08":{"fjs_p08.th":"@.th"},"Antre_glace":{"Antre.th":"@.th","Antre_detail.th":"@_detail.th"},"Jeunesse-Automne":{"Scialet_Jeunesse_Automne.th":"@.th"},
           "Scialet-de-la-Malleole":{"Scialet_de_la_Malleole.th":"@.th"},"Bagnards":{"test_bagnards.th":"@.th","test_bagnards_dessin.th":"@_dessin.th","test_bagnards_detail.th":"@_detail.th"},
           "Caverne_Clos":{"Caverne_des_Clos.th":"@.th","Caverne_des_Clos.th2":"@-plan.th2","Caverne_des_Clos_dessin.th":"@_dessin.th"},
           "Principal":{"Principal_plan.th2":"@-plan.th2","Blizzard_principal.th":"@.th","Blizzard_principal_dessin.th":"@_dessin.th","Blizzard_principal_detail.th":"@_detail.th"},
           "riviere_casse_pied":{"riviere_casse_pieds.th":"@.th","riviere_casse_pieds.th2":"@-plan.th2"},"Brumes_matinales":{"Brumes_matinales.th2":"@-plan.th2"},
           "Silence":{"Silence.th2":"@-plan.th2"},"Oreade":{"Oreade_plan.th2":"@-plan.th2"},"Nymphe_emue":{"Nymphe_plan-MTD.th2":"@-plan.th2","jonction_plan-MTD.th2":"jonction.th2"},
           "Collecteur-Bourrasque":{"collecteur_bourrasque.th2":"@-plan.th2"},"CAF-131":{"CAF-131.th2":"@-plan.th2"},"CAF-132":{"CAF-132.th2":"@-plan.th2"}}.get(n,{})
        if c.endswith("Data/Bourrasque/Data/Bourrasque"): T={"bourrasque_MTD.th2":"Bourrasque-plan.th2"}
        for a,b in T.items(): mv(c+"/Data/"+a,c+"/Data/"+b.replace("@",n))
        for f in th:
            b=B(f)
            if b.lower() in ("plan.th2","coupe.th2"): mv(f,c+"/Data/"+n+"-"+b.lower())
            m=re.match(r"Grotte_du_Clot_d_Aspres-(coupe-)?(\d\d)(\.th2?)$",b)
            if m: mv(f,"%s/Data/%s-%s%s%s"%(c,n,(m[1] or ("plan-" if m[3]==".th2" else "")),m[2],m[3]))
    # --- fichiers de Data qui ne servent à rien dans le projet : à l'archive
    cite=set()
    for f in F:
        if source(f):
            t,_=lire(f)
            for m in re.finditer(r'(?m)^[ \t]*(?:input|source|load)[ \t]+(?:"([^"\r\n]+)"|([^\s"#]+))',t):
                p=J(D(f),(m[1] or m[2]).replace("\\","/"));cite|={p.lower(),(p+".th").lower()}
            if f.endswith(".th2"):
                for *_x,x in refs(f,t): cite.add(J(D(f),x.replace("\\","/")).lower())
    # atteignables depuis un .thconfig qui reste en place
    low={f.lower():f for f in F};file=[f for f in F if f.endswith(".thconfig") and not f.startswith("Export_carto") and "/Archive/" not in M.get(f,f)];att=set(file)
    while file:
        f=file.pop()
        if not source(f): continue
        for m in re.finditer(r'(?m)^[ \t]*(?:input|source|load)[ \t]+(?:"([^"\r\n]+)"|([^\s"#]+))',lire(f)[0]):
            p=J(D(f),(m[1] or m[2]).replace("\\","/")).lower();q=low.get(p) or low.get(p+".th")
            if q and q not in att: att.add(q);file.append(q)
    # un fond d'image cité avec un mauvais chemin mais présent sous le même nom à côté : on le garde et on répare
    noms={B(x) for f in F if f.endswith(".th2") for *_y,x in refs(f,lire(f)[0])}
    garde={"mistral-coupe.th2","p200-1s.th2","grosse_galerie_coupe.th2","id-cuve-plan.th2"}
    for f in F:
        if not re.match(r"Data/.*/Data/[^/]+/Data/[^/]+$",f) and not re.match(r"Data/.*/Data/[^/]+/Test\.dat$",f): continue
        if (f in att if f.lower().endswith(('.th','.th2')) else f.lower() in cite or B(f) in noms) or B(f).lower() in garde or os.path.basename(f).startswith("."): continue
        if f.lower().endswith((".xvi",".th2.bak")): continue
        if f.lower().endswith(".th2") and os.path.getsize(f)==0: continue
        a=D(f) if B(f)=="Test.dat" and B(D(f))!="Data" else D(D(f));mv(f,a+"/Archive/"+B(f))
    return M

def nouvelles(F,M):
    """textes à récrire : {ancien fichier: nouveau contenu}"""
    low={f.lower():f for f in F};E={};rep=[]
    base={B(a):B(b) for a,b in M.items() if a.endswith((".th",".th2")) and B(a)!=B(b)}
    for f in F:
        if not source(f): continue
        t,enc=lire(f);o=t;ch=[]
        for a,z,x in refs(f,t):
            y=x.replace("\\","/");p=J(D(f),y);q=low.get(p.lower()) or low.get((p+".th").lower())
            if not q and re.search(r"\.(png|jpe?g|gif)$",y,re.I):         # fond d'image déplacé autrefois : même nom dans la cavité
                c=f.rsplit("/Data/",1)[0];k=[g for g in F if B(g)==B(y) and g.startswith(c+"/") or B(g)==B(y) and g.startswith(D(c)+"/") and "MapToCave" in g]
                if k: q=sorted(k,key=len)[0];rep.append((f,x,q))
            if not q: continue
            n=os.path.relpath(M.get(q,q),D(M.get(f,f)) or ".").replace("\\","/")
            if n!=y and not (n[:-3]==y and n.endswith(".th")): ch.append((a,z,n))
        for a,z,n in sorted(ch,reverse=True):
            if " " in n and t[a-1] not in '"{': n='"%s"'%n if f.endswith((".th",".thconfig")) else "{%s}"%n
            t=t[:a]+n+t[z:]
        if f in ("synthese_vertical.thconfig",): t=re.sub(r"(-o )(synthese_(?:plan|coupe)\.xvi)",r"\1Data/\2",t);t=t.replace("-o synthese_plan_vertical.pdf","-o Outputs/synthese_plan_vertical.pdf")
        if f=="synthese.thconfig": t=t.replace("-o synthese.sql","-o Outputs/synthese.sql").replace("../Output/cave-list.csv","Outputs/cave-list.csv")
        if f=="fiabilite.thconfig" or f=="synthese_mise_en_page.thconfig" or f.endswith(".th") or f.endswith(".thconfig"):
            # noms de fichiers cités dans les commentaires
            def com(m):
                s=m[0]
                for a,b in base.items():
                    if list(base).count(a)==1 and len(a)>9: s=re.sub(r"(?<![\w/-])"+re.escape(a)+r"(?!\w)",b,s)
                return s
            t=re.sub(r"(?m)#[^\r\n]*",com,t)
        if t!=o: E[f]=(t,enc)
    return E,rep

def bouge(M):
    # noms provisoires d'abord, pour les échanges ; tout est remis en place si un fichier est verrouillé
    fait=[]
    try:
        for a,b in M.items(): os.makedirs(D(b) or ".",exist_ok=True);os.rename(a,b+".~tmp");fait.append((a,b+".~tmp"))
        for a,b in M.items(): os.rename(b+".~tmp",b);fait.append((b+".~tmp",b))
    except OSError as e:
        for a,b in reversed(fait): os.rename(b,a)
        raise SystemExit("arrêt, rien n'a bougé : %s"%e)
def vides():
    n=0
    for d,s,fs in sorted(os.walk("."),reverse=True):
        d=d.replace("\\","/")
        if "/.git" in d or d==".": continue
        if re.search(r"/(Archives|Old|Source|MapToCave|MapToDat|topo_papier|Archive_amont)(/|$)",d) and not os.listdir(d): os.rmdir(d);n+=1
    return n

if __name__=="__main__":
    F=tous();o=sys.argv[2:] 
    if "--annuler" in o:
        L=list(csv.reader(open(JR,encoding="utf-8-sig"),delimiter=";"))[1:];M={b:a for a,b,*_ in L}
        import shutil,zipfile
        z=zipfile.ZipFile("Archive/Reorganisation_2026-12-25_textes.zip");T={n:z.read(n) for n in z.namelist()};z.close()
        bouge(M)
        for n,c in T.items(): open(n,"wb").write(c)
        print("remis en place :",len(M),"fichiers,",len(T),"textes");sys.exit()
    M=plan(F);S={f.lower() for f in F}
    c={}
    for a,b in M.items(): c.setdefault(b.lower(),[]).append(a)
    pb=[(b,a) for b,a in c.items() if len(a)>1 or (b in S and b not in {x.lower() for x in M})]
    E,rep=nouvelles(F,M)
    if "--faire" not in o:
        for a,b in M.items(): print(a," -> ",b)
        print("\nTEXTES",len(E));[print("  ",f) for f in E];print("\nREPARES");[print("  ",r) for r in rep]
    print("COLLISIONS",pb);print(len(M),"déplacements,",len(E),"textes corrigés,",len(rep),"fonds d'image réparés")
    if "--faire" in o:
        if pb: sys.exit("arrêt : collisions")
        import zipfile
        os.makedirs("Archive",exist_ok=True)
        with zipfile.ZipFile("Archive/Reorganisation_2026-12-25_textes.zip","w",zipfile.ZIP_DEFLATED) as z: [z.write(f,f) for f in E]
        bouge(M)
        for f,(t,enc) in E.items(): open(M.get(f,f),"wb").write(t.encode(enc))
        with open(JR,"w",newline="",encoding="utf-8-sig") as h: w=csv.writer(h,delimiter=";");w.writerow(("ancien","nouveau"));w.writerows(M.items())
        print("dossiers vides retirés :",vides())
