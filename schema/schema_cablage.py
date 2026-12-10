W,H=1400,960
o=[]
a=o.append
def t(x,y,s,sz=14,c="#222",anc="start",b=False):
    a(f'<text x="{x}" y="{y}" font-family="DejaVu Sans" font-size="{sz}" fill="{c}" text-anchor="{anc}"{" font-weight=\"bold\"" if b else ""}>{s}</text>')
def box(x,y,w,h,fill,titre,sous="",tc="#fff"):
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="#222" stroke-width="1.5"/>')
    t(x+w/2,y+22,titre,15,tc,"middle",True)
    if sous: t(x+w/2,y+40,sous,11,tc,"middle")
def pin(x,y,lab,side,c="#fff"):
    a(f'<circle cx="{x}" cy="{y}" r="4" fill="#ddd" stroke="#222"/>')
    if side=="d": t(x-8,y+5,lab,12,c,"end")
    else: t(x+8,y+5,lab,12,c,"start")
def fil(pts,c,w=3.5):
    d="M"+" L".join(f"{x},{y}" for x,y in pts)
    a(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round"/>')
    for x,y in (pts[0],pts[-1]): a(f'<circle cx="{x}" cy="{y}" r="4.5" fill="{c}"/>')
def tag(x,y,lab,side="g"):
    col={"5V":"#d62728","GND":"#111","3V3":"#ff8c00"}[lab]
    x2 = x-46 if side=="g" else x+46
    a(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y}" stroke="{col}" stroke-width="3.5"/>')
    rx = x2-36 if side=="g" else x2
    a(f'<rect x="{rx}" y="{y-10}" width="36" height="20" rx="4" fill="{col}"/>')
    t(rx+18,y+5,lab,11,"#fff","middle",True)

a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#fbfaf7"/>')
t(W/2,34,"Plateau tournant – câblage",24,"#222","middle",True)
t(W/2,56,"Les étiquettes 5V, GND et 3V3 de même couleur sont reliées entre elles (masse commune pour tout le montage).",13,"#555","middle")

# ESP32-C3
ex0,ex1=560,740
box(ex0,250,ex1-ex0,370,"#1f3b5c","ESP32-C3","SuperMini (vue de dessus)")
L=["5V","GND","3V3","GPIO4","GPIO3","GPIO2","GPIO1","GPIO0"]
Rr=["GPIO5","GPIO6","GPIO7","GPIO8","GPIO9","GPIO10","GPIO20","GPIO21"]
PL={};PR={}
for i,l in enumerate(L): y=320+i*36; PL[l]=y; pin(ex0,y,l,"g")
for i,l in enumerate(Rr): y=320+i*36; PR[l]=y; pin(ex1,y,l,"d")
a(f'<rect x="{(ex0+ex1)/2-16}" y="604" width="32" height="18" rx="3" fill="#999"/>'); t((ex0+ex1)/2,642,"USB-C (premier flash)",11,"#555","middle")
tag(ex0,PL["5V"],"5V"); tag(ex0,PL["GND"],"GND"); tag(ex0,PL["3V3"],"3V3")

# Écran
sx=1000; box(sx,80,220,300,"#2a6fb5","Écran TFT 1,8\"","ST7735 128x160")
SP=["GND","VCC","SCL","SDA","RES","DC","CS","BL"];SY={}
for i,l in enumerate(SP): y=128+i*26; SY[l]=y; pin(sx,y,l,"g")
tag(sx,SY["GND"],"GND"); tag(sx,SY["VCC"],"3V3"); tag(sx,SY["BL"],"3V3")
fil([(ex1,PR["GPIO6"]),(800,PR["GPIO6"]),(800,SY["SDA"]),(sx,SY["SDA"])],"#9467bd")
fil([(ex1,PR["GPIO7"]),(820,PR["GPIO7"]),(820,SY["CS"]),(sx,SY["CS"])],"#17becf")
fil([(ex1,PR["GPIO8"]),(840,PR["GPIO8"]),(840,SY["DC"]),(sx,SY["DC"])],"#bcbd22")
fil([(ex0,PL["GPIO4"]),(530,PL["GPIO4"]),(530,215),(880,215),(880,SY["SCL"]),(sx,SY["SCL"])],"#8c564b")
fil([(ex0,PL["GPIO2"]),(515,PL["GPIO2"]),(515,200),(900,200),(900,SY["RES"]),(sx,SY["RES"])],"#e377c2")

# ULN2003 + moteur
ux=1000; box(ux,470,220,250,"#2c8a4b","ULN2003","carte verte à LED")
UP=["IN1","IN2","IN3","IN4"];UY={}
for i,l in enumerate(UP): y=530+i*30; UY[l]=y; pin(ux,y,l,"g")
pin(ux,670,"+  (5-12V)","g"); pin(ux,700,"-","g")
tag(ux,670,"5V"); tag(ux,700,"GND")
for (g,inn,c,lx) in [("GPIO5","IN1","#1f77b4",860),("GPIO10","IN2","#2ca02c",880),("GPIO20","IN3","#ff7f0e",900),("GPIO21","IN4","#d62728",920)]:
    fil([(ex1,PR[g]),(lx,PR[g]),(lx,UY[inn]),(ux,UY[inn])],c)
a(f'<rect x="1240" y="540" width="120" height="110" rx="55" fill="#c9a227" stroke="#222"/>'); t(1300,592,"28BYJ-48",13,"#222","middle",True); t(1300,610,"(prise 5 fils)",11,"#222","middle")
a('<line x1="1220" y1="595" x2="1240" y2="595" stroke="#222" stroke-width="6"/>')
t(PR["GPIO9"] and ex1+10, PR["GPIO9"]+5, "libre", 11, "#aaa")

# Potentiomètre
px=150; box(px,90,200,130,"#555","Potentiomètre","B10K (réglage)")
pin(px+200,150,"extrémité","d"); pin(px+200,175,"curseur","d"); pin(px+200,200,"extrémité","d")
a(f'<line x1="{px+200}" y1="150" x2="{px+246}" y2="150" stroke="#ff8c00" stroke-width="3.5"/><rect x="{px+246}" y="140" width="36" height="20" rx="4" fill="#ff8c00"/>'); t(px+264,155,"3V3",11,"#fff","middle",True)
a(f'<line x1="{px+200}" y1="200" x2="{px+246}" y2="200" stroke="#111" stroke-width="3.5"/><rect x="{px+246}" y="190" width="36" height="20" rx="4" fill="#111"/>'); t(px+264,205,"GND",11,"#fff","middle",True)
fil([(ex0,PL["GPIO0"]),(470,PL["GPIO0"]),(470,175),(px+200,175)],"#7f7f7f")

# TTP223
tx=150; box(tx,250,200,110,"#7a3d9a","Touche TTP223","départ / arrêt")
pin(tx+200,300,"VCC","d"); pin(tx+200,325,"I/O","d"); pin(tx+200,350,"GND","d")
a(f'<line x1="{tx+200}" y1="300" x2="{tx+230}" y2="300" stroke="#ff8c00" stroke-width="3.5"/><rect x="{tx+230}" y="290" width="36" height="20" rx="4" fill="#ff8c00"/>'); t(tx+248,305,"3V3",11,"#fff","middle",True)
a(f'<line x1="{tx+200}" y1="350" x2="{tx+230}" y2="350" stroke="#111" stroke-width="3.5"/><rect x="{tx+230}" y="340" width="36" height="20" rx="4" fill="#111"/>'); t(tx+248,355,"GND",11,"#fff","middle",True)
fil([(ex0,PL["GPIO3"]),(450,PL["GPIO3"]),(450,325),(tx+200,325)],"#e377c2")

# Alimentation
t(60,700,"Alimentation",17,"#222","start",True)
box(40,720,150,80,"#3a7d44","Accu 18650","glissé dans la trappe")
box(250,710,170,150,"#14365e","TP4056","charge USB-C")
for (lab,y) in [("B+",760),("B-",790)]: pin(250,y,lab,"g")
for (lab,y) in [("OUT+",760),("OUT-",790)]: pin(420,y,lab,"d")
fil([(190,745),(220,745),(220,760),(250,760)],"#d62728"); t(200,738,"+",14,"#d62728","middle",True)
fil([(190,780),(220,780),(220,790),(250,790)],"#111"); t(200,800,"-",14,"#111","middle",True)
# interrupteur
a('<rect x="470" y="740" width="70" height="40" rx="6" fill="#333"/>'); t(505,765,"MARCHE",11,"#fff","middle",True)
fil([(420,760),(470,760)],"#d62728")
box(640,720,180,130,"#5c2a1f","MT3608","réglé sur 5,0 V !")
pin(640,770,"VIN+","g"); pin(640,800,"VIN-","g"); pin(820,770,"VOUT+","d"); pin(820,800,"VOUT-","d")
fil([(540,760),(590,760),(590,770),(640,770)],"#d62728")
fil([(420,790),(470,790),(470,800),(640,800)],"#111")
tag(820,770,"5V","d"); tag(820,800,"GND","d")
# pont diviseur
a('<rect x="585" y="672" width="12" height="40" fill="#e8d9a8" stroke="#222"/>'); t(575,696,"100k",11,"#222","end")
fil([(591,760),(591,712)],"#d62728",2.5); fil([(591,672),(591,660),(500,660),(500,PL["GPIO1"]),(ex0,PL["GPIO1"])],"#17becf")
a('<rect x="485" y="680" width="0" height="0"/>')
a('<rect x="452" y="620" width="12" height="40" fill="#e8d9a8" stroke="#222"/>'); t(444,644,"100k",11,"#222","end")
fil([(500,660),(458,660)],"#17becf",2.5); fil([(458,620),(458,600)],"#111",2.5)
a('<rect x="440" y="590" width="36" height="20" rx="4" fill="#111"/>'); t(458,605,"GND",11,"#fff","middle",True)
t(60,900,"⚠ Régler le MT3608 sur 5,0 V au multimètre AVANT de brancher l'ESP32 et le moteur.",14,"#b00","start",True)
t(60,925,"La charge marche aussi interrupteur coupé. Le pont 100k/100k sur GPIO1 sert à afficher le niveau de l'accu (facultatif).",13,"#555")
a('</svg>')
open("cablage.svg","w").write("\n".join(o))
