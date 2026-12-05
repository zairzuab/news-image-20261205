"""Deterministic, self-contained newspaper raster. Python standard library only."""
import os
import struct
import zlib
import math

W = H = 1024
PAPER = (247, 241, 225)
INK = (30, 39, 40)
RED = (163, 47, 39)
FAINT = (217, 207, 185)
LIGHT = (237, 230, 211)
pixels = bytearray(PAPER * (W * H))

# Original hand-defined 5 by 7 bitmap alphabet. No font or image files.
FONT = {
'A':'01110/10001/10001/11111/10001/10001/10001',
'B':'11110/10001/10001/11110/10001/10001/11110',
'C':'01111/10000/10000/10000/10000/10000/01111',
'D':'11110/10001/10001/10001/10001/10001/11110',
'E':'11111/10000/10000/11110/10000/10000/11111',
'F':'11111/10000/10000/11110/10000/10000/10000',
'G':'01111/10000/10000/10111/10001/10001/01111',
'H':'10001/10001/10001/11111/10001/10001/10001',
'I':'111/010/010/010/010/010/111',
'J':'00111/00010/00010/00010/10010/10010/01100',
'K':'10001/10010/10100/11000/10100/10010/10001',
'L':'10000/10000/10000/10000/10000/10000/11111',
'M':'10001/11011/10101/10101/10001/10001/10001',
'N':'10001/11001/11001/10101/10011/10011/10001',
'O':'01110/10001/10001/10001/10001/10001/01110',
'P':'11110/10001/10001/11110/10000/10000/10000',
'Q':'01110/10001/10001/10001/10101/10010/01101',
'R':'11110/10001/10001/11110/10100/10010/10001',
'S':'01111/10000/10000/01110/00001/00001/11110',
'T':'11111/00100/00100/00100/00100/00100/00100',
'U':'10001/10001/10001/10001/10001/10001/01110',
'V':'10001/10001/10001/10001/10001/01010/00100',
'W':'10001/10001/10001/10101/10101/11011/10001',
'X':'10001/10001/01010/00100/01010/10001/10001',
'Y':'10001/10001/01010/00100/00100/00100/00100',
'Z':'11111/00001/00010/00100/01000/10000/11111',
'0':'01110/10001/10011/10101/11001/10001/01110',
'1':'010/110/010/010/010/010/111',
'2':'01110/10001/00001/00010/00100/01000/11111',
'3':'11110/00001/00001/01110/00001/00001/11110',
'4':'00010/00110/01010/10010/11111/00010/00010',
'5':'11111/10000/10000/11110/00001/00001/11110',
'6':'01110/10000/10000/11110/10001/10001/01110',
'7':'11111/00001/00010/00100/01000/01000/01000',
'8':'01110/10001/10001/01110/10001/10001/01110',
'9':'01110/10001/10001/01111/00001/00001/01110',
' ':'000/000/000/000/000/000/000',
'.':'0/0/0/0/0/1/1', ',':'00/00/00/00/01/01/10',
':':'0/1/1/0/1/1/0', ';':'00/01/01/00/01/01/10', '-':'000/000/000/111/000/000/000',
'/':'00001/00010/00010/00100/01000/01000/10000',
'&':'01100/10010/10100/01000/10101/10010/01101',
"'":'1/1/0/0/0/0/0', '"':'101/101/000/000/000/000/000',
'(':'01/10/10/10/10/10/01', ')':'10/01/01/01/01/01/10',
'~':'00000/00000/01001/10110/00000/00000/00000',
'+':'000/010/010/111/010/010/000',
'·':'0/0/0/1/0/0/0',
'%':'11001/11010/00010/00100/01000/01011/10011',
}
FONT = {k: v.split('/') for k, v in FONT.items()}
text_boxes = []

def rect(x,y,w,h,c=INK):
    x,y,w,h = map(int,(x,y,w,h))
    assert 0 <= x <= x+w <= W and 0 <= y <= y+h <= H, (x,y,w,h)
    row = bytes(c)*w
    for yy in range(y,y+h):
        off=(yy*W+x)*3
        pixels[off:off+3*w]=row

def line(x1,y1,x2,y2,c=INK,t=1):
    steps=max(abs(int(x2-x1)),abs(int(y2-y1)),1)
    for i in range(steps+1):
        x=round(x1+(x2-x1)*i/steps); y=round(y1+(y2-y1)*i/steps)
        if 0<=x<W-t and 0<=y<H-t: rect(x,y,t,t,c)

def circle(x,y,r,c=INK):
    for dy in range(-r,r+1):
        dx=math.isqrt(r*r-dy*dy)
        rect(x-dx,y+dy,2*dx+1,1,c)

def poly(points,c=INK):
    for y in range(min(p[1] for p in points),max(p[1] for p in points)+1):
        hits=[]
        for a,b in zip(points,points[1:]+points[:1]):
            if min(a[1],b[1])<=y<max(a[1],b[1]):
                hits.append(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]))
        hits.sort()
        for i in range(0,len(hits)-1,2):
            lo=math.ceil(hits[i]); hi=math.floor(hits[i+1])
            if hi>=lo: rect(lo,y,hi-lo+1,1,c)

def width(s,scale=1):
    return sum((len(FONT[c][0])+1)*scale for c in s.upper())-scale

def text(x,y,s,scale=1,c=INK,maxw=None):
    s=s.upper(); w=width(s,scale)
    assert maxw is None or w<=maxw,(s,w,maxw)
    assert x+w<=W and y+7*scale<=H,(s,x,y,w)
    text_boxes.append((x,y,x+w,y+7*scale,s))
    for ch in s:
        glyph=FONT[ch]
        for yy,row in enumerate(glyph):
            for xx,bit in enumerate(row):
                if bit=='1':rect(x+xx*scale,y+yy*scale,scale,scale,c)
        x+=(len(glyph[0])+1)*scale

def centered(y,s,scale=1,c=INK):
    text((W-width(s,scale))//2,y,s,scale,c)

# Masthead: the day is unambiguously the largest typography.
rect(16,12,992,3)
centered(23,'THE WORLD IN ONE DAY',3)
centered(53,'SATURDAY',3)
centered(84,'5 DECEMBER 2026',11)
centered(171,'38 DATED STORIES · 7 REGIONS',2)
rect(16,195,992,2)
strip=[('64','PAPUA RIOTS DEAD'),('26','CHINA TUNNEL DEAD'),('23','OFF TUNISIA DEAD'),('1.15M','GAMBIA VOTERS'),('1,773','GAMBIA STATIONS'),('70','FORT HOOD WITNESSES')]
for i,(num,label) in enumerate(strip):
    x=16+i*166
    if i:rect(x-3,203,1,48,FAINT)
    text(x+(160-width(num,4))//2,204,num,4)
    text(x+(160-width(label))//2,239,label)
rect(16,256,992,1)
text(20,266,'UTC',2,RED)
text(78,268,'~00:00 RIYADH MISSILE INTERCEPTED',1)
text(420,268,'08:00 GAMBIA POLLS OPEN',1)
text(700,268,'19:00 FORT HOOD SCHEDULED',1,RED)
rect(16,285,992,2)

# Individually drawn pictograms, not downloaded imagery.
def icon(n,x,y):
    def L(a,b,c,d,t=2):line(x+a,y+b,x+c,y+d,INK,t)
    def R(a,b,w,h,c=INK):rect(x+a,y+b,w,h,c)
    def C(a,b,r,c=INK):circle(x+a,y+b,r,c)
    if n==1:
        poly([(x+4,y+18),(x+21,y+15),(x+32,y+3),(x+36,y+3),(x+30,y+16),(x+45,y+19),(x+29,y+23),(x+22,y+32),(x+19,y+32),(x+20,y+23)],INK)
        L(5,43,44,43); L(10,38,38,38);L(14,38,20,43);L(33,38,28,43)
    elif n==2:
        L(3,40,44,40); R(7,29,6,11);R(18,21,7,19);R(31,27,8,13)
        L(7,4,33,22);L(7,4,10,14);L(7,4,17,4);L(26,5,17,20);C(21,14,3,RED)
    elif n==3:
        for a in (3,18,33):
            R(a,22,12,23);L(a,22,a+11,22);R(a+4,25,4,2,PAPER)
        C(24,7,4);L(24,13,24,18)
    elif n==4:
        L(4,16,24,4);L(24,4,44,16);R(8,17,33,3)
        for a in (10,22,34):R(a,23,4,17)
        R(5,43,40,3); C(38,9,7,RED);L(38,5,38,9);L(38,9,41,11)
    elif n==5:
        R(8,5,29,39);R(11,8,23,33,PAPER)
        for b in (14,20,26):L(15,b,30,b,1)
        L(28,31,42,39,4);L(32,29,27,37,5)
    elif n==6:
        for a,b in ((8,28),(20,20),(33,30)):
            R(a,b,9,15);poly([(x+a,y+b),(x+a+2,y+b-10),(x+a+6,y+b-5),(x+a+8,y+b-15),(x+a+10,y+b)],RED)
        L(4,46,45,46)
    elif n==7:
        R(5,22,17,23);R(28,13,15,32)
        for a,b in ((9,26),(15,34),(31,18),(37,29)):R(a,b,3,4,PAPER)
        L(18,1,31,10);L(31,1,18,10);C(25,6,3,RED)
    elif n==8:
        L(4,40,45,40);R(30,9,11,29);R(32,12,7,26,PAPER)
        C(16,14,5);L(16,20,16,31,3);L(16,25,8,30);L(16,25,26,21);L(16,31,9,41);L(16,31,25,41)
    elif n==9:
        L(8,12,41,28,5);L(17,6,9,22,6);L(36,19,28,35,6);R(11,41,30,4)
    elif n==10:
        poly([(x+3,y+40),(x+16,y+17),(x+27,y+40)],INK)
        poly([(x+21,y+40),(x+35,y+9),(x+47,y+40)],INK)
        R(27,29,12,11,PAPER);L(5,44,45,44);L(17,7,29,17);L(22,4,12,16)
    elif n==11:
        R(4,8,31,26);R(7,11,25,20,PAPER);poly([(x+12,y+33),(x+12,y+42),(x+23,y+33)],INK)
        L(13,15,27,27,3);L(27,15,13,27,3)
    elif n==12:
        poly([(x+4,y+25),(x+45,y+25),(x+36,y+35),(x+14,y+35)],INK)
        L(24,10,24,25);L(24,10,37,22);L(24,22,37,22)
        for b in (40,45):L(3,b,14,b);L(19,b,30,b);L(35,b,46,b)
    elif n==13:
        C(25,27,20);R(4,27,42,20);C(25,29,13,PAPER);R(12,29,27,18,PAPER)
        poly([(x+18,y+43),(x+15,y+31),(x+23,y+35),(x+28,y+22),(x+36,y+43)],RED)
    elif n==14:
        R(2,30,46,6);L(5,36,5,45);L(44,36,44,45);L(13,43,22,43);L(28,43,37,43)
        L(16,18,34,18);L(18,18,18,28);L(30,18,30,28);C(35,14,4);L(31,18,35,14);L(35,10,36,5);L(36,7,41,5)

scenes=[
(['F-16 DOWN','NEAR HORMUZ'],'REPORTED',['Pilot rescued by drone boat.','Cause under investigation.']),
(['RIYADH MISSILE','INTERCEPTED'],'CONFIRMED',['Houthi missile and drone downed;','third consecutive night.']),
(['GAMBIA VOTES','WITH MARBLES'],'CONFIRMED',['Barrow seeks a third term.','Results expected Sunday.']),
(['FORT HOOD','SQUAD SCHEDULED'],'CONFIRMED',['Nidal Hasan: set for today.','Not yet carried out.']),
(['BOLTON GETS','6 MONTHS'],'CONFIRMED',['Sentenced Friday for retaining','classified information.']),
(['PAPUA TOLL','UPDATED TO 64'],'REPORTED',['Independence-linked riots;','thousands displaced.']),
(['KYIV HOMES HIT','2 DEAD, 17 HURT'],'REPORTED',['Russian ballistic missiles hit','the Dniprovskyi district.']),
(['GONZALEZ','BACK FROM EXILE'],'CONFIRMED',['Venezuela opposition leader','returns from Spain.']),
(['HONG KONG','3 CHOI VERDICTS'],'CONFIRMED',['Three men guilty of murdering','influencer Abby Choi.']),
(['BALOCHISTAN','CAMP ATTACKED'],'REPORTED',['Barrick mining camp: hostages','include foreign nationals.']),
(['UK & FRANCE:','TRANSCRIPT FAKE'],'CONFIRMED',['Both reject purported','Macron-Burnham conversation.']),
(['OFF TUNISIA','23 MIGRANTS DIE'],'REPORTED',['Boat sinks near the coast;','four children among the dead.']),
(['CHINA TUNNEL','FIRE KILLS 26'],'REPORTED',['Highway tunnel fire','in eastern China.']),
(['WILDLIFE','CROSSING OPENS'],'CONFIRMED',['Wallis Annenberg, California:','safe passage over US 101.']),
]
for i,(heads,status,details) in enumerate(scenes):
    col=i%2; row=i//2; x=16+col*280; y=296+row*64
    rect(x,y,272,60,LIGHT if row%2==0 else PAPER)
    text(x+3,y+3,str(i+1),1,RED)
    icon(i+1,x+4,y+12)
    for j,h in enumerate(heads):text(x+59,y+1+j*16,h,2,maxw=213)
    text(x+59,y+34,status,1,RED)
    for j,d in enumerate(details):text(x+59,y+44+j*9,d,1,maxw=213)
    rect(x,y+62,272,1,FAINT)

# Map panel occupies eighteen percent of the canvas.
MX,MY,MW,MH=584,296,424,444
rect(MX,MY,MW,MH,LIGHT)
text(596,305,'WHERE IT HAPPENED',2)
text(596,326,'SCENE PINS + REGIONAL CONTEXT')
def xy(lon,lat):return (round(593+(lon+180)/360*402),round(348+(85-lat)/150*258))
for lon in range(-120,181,60):
    a=xy(lon,80); b=xy(lon,-58);line(*a,*b,FAINT)
for lat in (-30,0,30,60):line(*xy(-180,lat),*xy(180,lat),FAINT)
continents=[
[(-168,70),(-145,72),(-126,62),(-112,70),(-80,72),(-57,51),(-66,45),(-82,25),(-99,18),(-115,30),(-125,48),(-150,58)],
[(-74,59),(-48,59),(-24,75),(-42,82),(-63,78)],
[(-81,12),(-65,10),(-48,-1),(-35,-7),(-43,-23),(-55,-53),(-70,-55),(-74,-32),(-80,-7)],
[(-17,35),(10,37),(34,30),(43,12),(51,10),(42,-15),(32,-34),(17,-35),(7,-10),(-10,5)],
[(-10,36),(-10,58),(6,71),(28,70),(40,55),(61,68),(98,77),(145,70),(179,60),(159,47),(141,42),(128,25),(105,7),(98,20),(80,9),(67,25),(46,31),(36,43),(21,40)],
[(112,-12),(132,-10),(151,-23),(153,-38),(130,-35),(114,-27)],
[(47,-13),(51,-17),(48,-26),(44,-23)],
[(130,-3),(150,-5),(149,-11),(132,-9)],
[(95,5),(107,-5),(120,-8),(129,-5),(120,1),(109,2)],
[(130,32),(140,42),(145,44),(142,34)],
]
for pts in continents:poly([xy(*p) for p in pts],(179,178,155))
pins=[('HORMUZ',56,26),('RIYADH',47,25),('BANJUL',-17,13),('FORT HOOD',-98,31),('PAPUA',139,-5),('KYIV',31,50),('HONG KONG',114,22),('CARACAS',-67,10),('TUNIS',10,37),('E. CHINA',119,31),('BALOCHISTAN',66,29),('LONDON',0,52),('PARIS',2,49),('GAZA',34,31),('BAHRAIN',51,26),('CALIFORNIA',-119,34),('PORT-AU-PRINCE',-72,19),('CANBERRA',149,-35)]
for name,lon,lat in pins:
    px,py=xy(lon,lat);circle(px,py,3,RED);circle(px,py,1,PAPER)
# Location key avoids unreadable overlapping labels over Europe and the Gulf.
for i,(name,_,__) in enumerate(pins):
    xx=596+(i%3)*135; yy=617+(i//3)*13
    circle(xx+2,yy+3,2,RED);text(xx+9,yy,name,maxw=125)
rect(596,701,400,1,FAINT)
text(596,710,'NORTH AMERICA / LATIN AMERICA / EUROPE')
text(596,721,'AFRICA / MIDDLE EAST / ASIA / OCEANIA')

# All twenty-four ledger briefs, each a single region-labelled sentence.
rect(16,748,992,2)
text(16,757,'WORLD BRIEFS',2)
text(248,761,'HOW SURE',1,RED)
text(310,761,'CONFIRMED: VERIFIED  /  REPORTED: OUTLET REPORT  /  CLAIM: UNVERIFIED SIDE',1)
briefs=[
'MIDDLE EAST / US: Trump warns of further US military action against Iran.',
'MIDDLE EAST: Vance meets Gulf officials; Pezeshkian is open to talks.',
'US: Judge rules Friday Kennedy Center can close for two-year renovations.',
'US / BUSINESS: Panel votes to subpoena Lutnick; Nvidia delays report.',
'US / CYBER: Iran-linked Handala steals jail data, sends prison bomb threats.',
'MIDDLE EAST: Gaza rains kill a boy, 5; relocation areas declared crisis areas.',
'EUROPE / MIDDLE EAST: EU urges Israel to release Palestinian funds now.',
'EUROPE: Rubio tells NATO Russia is not serious about Ukraine peace.',
'EUROPE / BUSINESS: Lagarde chosen as incoming World Economic Forum chair.',
'LATIN AMERICA: El Salvador troops set up base near Port-au-Prince.',
'TECH: Firms agree 10 accountable AI principles after King Charles talks.',
'EUROPE: Hungary plans to stop Russian gas imports before November 2027.',
'EUROPE: German far-right AfD politician to chair intelligence oversight.',
'EUROPE: Croatia EPPO takes urgent evidence actions on medical procurement.',
'OCEANIA: Australia announces dietary guidelines update, first in a decade-plus.',
'EUROPE: Spain hands NATO air defence mission in Romania to Turkiye.',
'TECH: Report says China used Artex AI in a hack on government agencies.',
'EUROPE: Poland signs air defence missile deals with Lithuania and Netherlands.',
'EUROPE: Ukraine chief discloses Operation Whale, freeing 37 settlements.',
'MIDDLE EAST: Six suspects killed in Syria after firing at an Israeli drone.',
'MIDDLE EAST: Taybeh lights tree days after settlers burn church, add graffiti.',
'MIDDLE EAST / REPORTED: NYT says Iran destroyed a Patriot radar in Bahrain.',
'MIDDLE EAST / CLAIM: Houthis say they hit Saudi airport, oil line and bases.',
'US: Chef Jie Cai Liang dies Friday after 25 November Brooklyn subway beating.',
]
for i,b in enumerate(briefs):
    x=16+(i//12)*503; y=782+(i%12)*12
    text(x,y,b,1,maxw=489)

# Quarantined exclusions supplied in the brief, never counted as today's news.
rect(16,934,992,74,RED)
text(25,943,'DATE CHECK',2,PAPER)
text(180,947,'EXCLUDED: NOT 5 DECEMBER NEWS',1,PAPER)
excluded=[
('SAROV NUCLEAR BLAST','3 DEC; REPORTED 4 DEC'),
('WOOLWORTHS 14M BREACH','4 DEC'),
('INDIA RATE CUT TO 6%','4 DEC'),
('MERCOSUR: MONTEVIDEO DEAL','4 DEC'),
('KIM KEON HEE RETURNS HOME','4 DEC'),
('EPSTEIN VOTE','1 DEC'),
]
for i,(a,b) in enumerate(excluded):
    x=25+(i%3)*328; y=965+(i//3)*20
    text(x,y,a,1,PAPER,maxw=318)
    text(x,y+9,b,1,PAPER,maxw=318)

# Fail closed on every pair of text rectangles, including small labels.
for i,a in enumerate(text_boxes):
    for b in text_boxes[i+1:]:
        assert not (a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]), ('Text overlap',a,b)
assert len(scenes)==14 and len(briefs)==24 and len(pins)==18

def chunk(kind,data):
    return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
raw=b''.join(b'\x00'+pixels[y*W*3:(y+1)*W*3] for y in range(H))
image=(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W,H,8,2,0,0,0))
       +chunk(b'IDAT',zlib.compress(raw,9))+chunk(b'IEND',b''))
assert len(image)<=1048576
out=os.environ.get('MAKEFUN_OUTPUT_DIR','.')
os.makedirs(out,exist_ok=True)
with open(os.path.join(out,'entry.png'),'wb') as f:f.write(image)
print('Wrote',os.path.join(out,'entry.png'),len(image),'bytes; 1024 x 1024')
