float3 p=P*.01;
struct MineralNoise {
 float hash(float2 c) {
   float3 h=frac(c.xyx*float3(.1031,.11369,.13787));
   h+=dot(h,h.yzx+19.19);
   return frac((h.x+h.y)*h.z);
 }
 float sampleAt(float2 q) {
   float2 c=floor(q), f=frac(q);
   f=f*f*(3.-2.*f);
   return 2.*lerp(lerp(hash(c),hash(c+float2(1,0)),f.x),
                 lerp(hash(c+float2(0,1)),hash(c+1.),f.x),f.y)-1.;
 }
};
MineralNoise field;
float2 st=p.xy+float2(.47,.84)*p.z;
float weather=field.sampleAt(st*.046)+.62*field.sampleAt(st*.19)+.32*field.sampleAt(st*.61);
float grain=field.sampleAt(st*1.98)+.53*field.sampleAt(st*7.23);
float strata=field.sampleAt(float2(st.x*.09+st.y*.15,p.z*.55+weather*.91+grain*.08));
float nz=abs(normalize(N).z);
float snow=smoothstep(68,181,p.z+weather*31+grain*14)*smoothstep(.48,.82,nz+grain*.08);
float3 earth=lerp(float3(.118,.092,.055),float3(.25,.158,.066),saturate(weather*.45+.5));
float3 stone=float3(.077,.086,.105)*(1.+.18*strata+.14*weather);
float3 soil=lerp(stone,earth,smoothstep(.65,.93,nz));
float3 trail=lerp(float3(.106,.085,.071),float3(.196,.192,.181),smoothstep(96,150,p.z));
soil=lerp(soil,trail,PathMask);
float south=smoothstep(420.,550.,p.y);
float moss=field.sampleAt(st*.79)+.53*field.sampleAt(st*4.68);
float3 turf=lerp(float3(.074,.065,.049),float3(.214,.155,.102),saturate(.54+weather*.32+moss*.32));
turf=lerp(turf,float3(.092,.061,.05),smoothstep(.47,.64,weather+grain*.32));
turf=lerp(turf,float3(.054,.061,.067),smoothstep(.48,.83,1.-nz+.21*grain));
turf=lerp(turf,float3(.03,.035,.041)*(.92+.23*grain),1.-smoothstep(60.,63.,p.z));
float grit=field.sampleAt(st*10.5)+.72*field.sampleAt(st*26.1)+.49*field.sampleAt(st*44.);
grit*=1.-smoothstep(9.,42.,distance(Eye*.01,p));
turf*=1.+.37*grit;
float heather=field.sampleAt(st*.53)+.39*field.sampleAt(st*3.51)+.23*grit;
turf=lerp(turf,float3(.115,.054,.054)*(.88+.43*grit+.36*grain),smoothstep(.42,.89,heather)*smoothstep(65.,84.,p.z));
// Paintings 02 and 03: a track of dark peat mud. Water stands in the two ruts and in
// hollows as separate puddles that mirror the overcast; flat stones show between them.
float rut=abs(PathMask-.6+.1*grain+.05*grit);
float hollow=field.sampleAt(st*.71)+.55*field.sampleAt(st*2.37)+.3*field.sampleAt(st*6.1);
float pond=smoothstep(.12,.3,hollow+.25*moss);
float puddle=(1.-smoothstep(.045,.12,rut))*pond;
puddle=max(puddle,smoothstep(.53,.64,hollow+.18*moss)*smoothstep(.5,.85,PathMask));
float rim=saturate(smoothstep(.02,.16,hollow+.25*moss)-pond)*smoothstep(.35,.7,PathMask);
float3 mud=lerp(float3(.036,.029,.023),float3(.082,.064,.047),saturate(.5+.45*grain+.3*weather))*(1.+.38*grit);
float flags=smoothstep(.66,.84,grain*.62+grit*.5)*(1.-pond);
mud=lerp(mud,float3(.15,.146,.138)*(.82+.32*grit),flags*.85);
mud*=1.-.42*rim;
float3 sheen=float3(.142,.152,.168)*(.93+.09*weather);
float3 track=lerp(mud,sheen,puddle);
turf=lerp(turf,track,smoothstep(.16,.52,PathMask+.085*moss+.06*grit));
soil=lerp(soil,turf,south);
snow*=lerp(1.,smoothstep(139.,208.,p.z+weather*11.),south);
float stack=1.-smoothstep(18.,34.,length(p.xy-float2(-424,677)));
soil=lerp(soil,float3(.04,.043,.046),stack);
// Far moor ground (south of y +40, 294-745 m away) goes cold: rock and snow by height. By place and
// distance only (realism Step 1); it was a moor-camera window.
float distant=smoothstep(-40.,80.,p.y)*smoothstep(294.,745.,distance(Eye*.01,p));
float cold=smoothstep(133.,204.,p.z+weather*25.+grain*7.);
snow*=lerp(1.,cold,distant);
soil=lerp(soil,float3(.08,.097,.116)*(.91+strata*.23+weather*.18),distant*.69);
// Fine snow follows the fold lines of the west ridge above the tree line.
float west=smoothstep(484.,710.,-p.x)*smoothstep(315.,452.,p.y)*(1.-smoothstep(629.,746.,p.y));
float shelf=smoothstep(114.,160.,p.z+weather*18.+grain*6.+strata*9.);
snow=max(snow,west*shelf*smoothstep(.51,.83,nz+grain*.13)*(.71+strata*.23));
float bank=smoothstep(53.,122.,distance(Eye*.01,p))*south*smoothstep(.14,.41,1.-nz);
soil=lerp(soil,stone*(.82+.44*strata+.16*grain),bank*.74);
float3 baseColor=lerp(soil,float3(.63,.69,.74),snow*(1.-.75*PathMask))*(1.+.19*grain+.12*weather);
float valley=smoothstep(23.,54.,p.y)*(1.-smoothstep(390.,414.,p.y))*(1.-smoothstep(178.,256.,abs(p.x)));
if(valley>.001){
    float frost=1.-smoothstep(102.,334.,p.y);
    float fleck=field.sampleAt(p.xy*3.4+p.z*.54)+.58*grain+.44*grit;
    float3 granite=lerp(float3(.048,.062,.078),float3(.17,.18,.185),saturate(.41+weather*.26+strata*.36+.059*fleck));
    float2 cliffUV=float2(p.x*.8+p.y*.71,p.z+.31*p.y+.26*p.x);
    cliffUV+=float2(.25*weather,.36*weather+.12*moss);
    float cleft=field.sampleAt(cliffUV*float2(1.65,.39))+.44*field.sampleAt(cliffUV*float2(4.7,1.7));
    float frostEdge=field.sampleAt(cliffUV*float2(.54,1.46))+.44*field.sampleAt(cliffUV*3.65);
    float snowBands=smoothstep(.76,1.14,frostEdge+.36*cleft+.12*fleck+.4*nz);
    float seam=abs(field.sampleAt(cliffUV*float2(1.21,.34))+.21*frostEdge+.13*fleck);
    granite=granite*clamp(.81+.39*cleft+.24*frostEdge+.21*fleck,.24,1.38);
    granite*=.64+.36*smoothstep(.013,.082,seam);
    granite+=float3(.144,.175,.192)*snowBands;
    float3 bracken=lerp(float3(.092,.056,.038),float3(.245,.172,.086),saturate(.57+.32*moss+.21*heather))*(1.+.22*fleck);
    float3 ground=lerp(granite,bracken,smoothstep(.67,.96,nz));
    // The valley walls (04 to 06) carry less snow than the moor; by place now, not by camera.
    float fromValley=1.;
    float snowline=148.-frost*42.+40.*smoothstep(170.,290.,p.y)*fromValley;
    float fall=smoothstep(snowline-32.,snowline+35.,p.z+weather*25.+moss*9.+fleck*4.);
    fall*=smoothstep(lerp(.36,.5,fromValley),lerp(.78,.86,fromValley),nz+.12*strata+.085*fleck);
    // Painting 04: dark rock walls over the highland, snow on the ledges and in patches.
    fall*=lerp(1.,smoothstep(.05,.6,weather*.5+.6*grain+.4*strata+.3*cleft)*smoothstep(.55,.85,nz+.2*grain),smoothstep(150.,300.,p.y)*fromValley);
    // The rims of the gorge (seen from 04): dark rock shows through, snow holds on the ledges.
    float rim=smoothstep(148.,168.,p.z)*(1.-smoothstep(330.,380.,p.y))*fromValley;
    fall*=lerp(1.,smoothstep(-.05,.55,weather*.5+.6*grain+.4*strata+.3*cleft)*smoothstep(.6,.9,nz+.15*grain),rim);
    float3 powder=float3(.68,.739,.77)*(.94+.05*weather+.062*grain);
    fall*=lerp(.84,1.,smoothstep(125.,174.,p.z));
    ground=lerp(ground,powder,fall);
    float heaths=smoothstep(214.,302.,p.y)*(1.-smoothstep(395.,415.,p.y))*smoothstep(.68,.95,nz);
    float3 turfColor=lerp(float3(.124,.062,.047),float3(.25,.187,.106),saturate(.51+.44*moss+.33*weather));
    turfColor*=.78+.24*heather+.29*grain+.26*grit;
    ground=lerp(ground,turfColor,heaths*(1.-smoothstep(99.,134.,p.z+13.*grain+4.*moss)));
    float highland=smoothstep(262.,300.,p.y);
    float drifts=smoothstep(.62,.9,weather*.42+grain*.45+grit*.25+.2*strata)*heaths*highland;
    ground=lerp(ground,powder*(.9+.08*grit),drifts*.8);
    // The track over the highland: dark peat mud, puddles that mirror the overcast, slush
    // along its lips (the moor's track, see above).
    float3 peat=lerp(track,float3(.25,.27,.295)*(.9+.12*weather),puddle*.85);
    float lip=smoothstep(.12,.4,PathMask)*(1.-smoothstep(.5,.78,PathMask));
    float slush=smoothstep(.5,.85,grain*.55+weather*.35+grit*.3+lip*.45)*(1.-puddle);
    peat=lerp(peat,powder*(.86+.1*grit),slush*.9);
    float cuts=1.-smoothstep(.045,.23,abs(PathMask-.73+.122*grain+.044*grit));
    float damp=smoothstep(-.3,.56,moss+.38*weather+.14*grit);
    float3 mud=lerp(float3(.069,.055,.047)*(.94+fleck*.25),float3(.33,.395,.424),cuts*damp);
    mud=lerp(mud,float3(.36,.405,.45),smoothstep(.32,.77,weather+.49*grain+.34*moss)*.72);
    mud=lerp(mud,powder,.34*fall*smoothstep(.29,.74,grain));
    mud=lerp(mud,peat,highland);
    ground=lerp(ground,mud,smoothstep(.13,.57,PathMask+.11*fleck+.065*moss));
    float lane=smoothstep(33.,48.,p.y)*(1.-smoothstep(147.,169.,p.y));
    if(lane>.001 && PathMask>.008){
        float d=(1.-PathMask)*3.55;
        float drift=.065*sin(p.y*1.08)+.045*field.sampleAt(p.xy*1.7);
        float trackD=abs(d-1.07+drift+.046*grit);
        float rutLine=1.-smoothstep(.075,.24,trackD);
        float rutEdge=1.-smoothstep(.014,.059,abs(trackD-.205));
        float slopeGrain=field.sampleAt(p.xy*float2(7.8,.93))+.54*field.sampleAt(p.xy*float2(28.,2.2));
        float mixIn=smoothstep(-.1,.58,grain+.31*grit+.43*slopeGrain);
        float3 earthTone=float3(.074,.059,.052)*(.97+.25*slopeGrain+.17*grit);
        float3 ice=float3(.42,.495,.564)*(.91+.19*grain);
        float midSnow=(1.-smoothstep(.37,.98,d))*smoothstep(-.86,.25,grain+.51*weather+.48*slopeGrain);
        float3 wetDirt=lerp(earthTone,ice,.25*mixIn+.62*midSnow);
        wetDirt=lerp(wetDirt,float3(.029,.026,.025)+ice*smoothstep(.32,.85,moss+.41*slopeGrain)*.59,rutLine);
        wetDirt*=1.-.55*rutEdge;
        float edgeDrift=smoothstep(1.74,2.94,d+weather*.38+grain*.28+.13*fleck);
        ground=lerp(ground,lerp(wetDirt,powder*(.69+.17*fleck),edgeDrift),lane*(1.-smoothstep(2.7,3.49,d)));
    }
    ground*=1.-lane*.34;
    ground*=1.-.31*smoothstep(59.,79.,p.y)*(1.-smoothstep(92.,114.,p.y))*smoothstep(1.,7.,p.x);
    baseColor=lerp(baseColor,ground,valley);
}
float village=smoothstep(-282.,-272.,p.y)*(1.-smoothstep(42.,48.,p.y))*(1.-smoothstep(17.,27.,abs(p.x)));
village*=smoothstep(.57,.92,nz)*smoothstep(116.,135.,p.z);
if(village>.001){
    float2 street=p.xy+float2(.018*field.sampleAt(p.xy*5.31),.015*field.sampleAt(p.xy*3.95));
    float2 grid=street*float2(2.84,4.62);
    grid.x+=field.hash(floor(grid.yy))*3.81;
    float2 cell=abs(frac(grid)-.5);
    float joint=max(cell.x,cell.y)+.046*(cell.x+cell.y);
    float f=field.sampleAt(p.xy*7.1)+.56*field.sampleAt(p.xy*32.5);
    float block=field.hash(floor(grid));
    float3 sett=lerp(float3(.036,.038,.047),float3(.143,.149,.16),block)*(.91+.13*f);
    float face=1.-smoothstep(.398,.52,joint);
    sett*=.43+.57*face+.47*smoothstep(.34,.424,joint)*face;
    float d=6.*(1.-PathMask);
    d=lerp(abs(p.x-1.15),d,smoothstep(-78.,-66.,p.y)*(1.-smoothstep(32.,39.,p.y)));
    float rut=1.-smoothstep(.11,.48,abs(d-1.08+.092*grain));
    float snowLine=.57*grain+.39*f+.31*field.sampleAt(st*1.51)+.64*smoothstep(1.33,3.36,d)-rut*.45;
    float ice=smoothstep(.27,.87,snowLine+.13*(1.-face)+.07*grain);
    float pool=smoothstep(.32,.88,field.sampleAt(p.xy*1.17)+.18*f+.24*rut);
    sett=lerp(sett,float3(.19,.23,.27)*(.82+.23*grain),pool*face);
    float3 paving=lerp(sett*float3(1.24,1.14,1.03),float3(.47,.55,.62)*(.84+.14*f),ice);
    float2 hearth=p.xy-float2(8.82,-37.95);
    float2 local=float2(.32557*hearth.x+.94552*hearth.y,.94552*hearth.x-.32557*hearth.y);
    float shelter=(1.-smoothstep(1.42,2.49,abs(local.x-1.38)))*smoothstep(-6.7,-1.4,local.y);
    paving=lerp(paving,sett,shelter);
    baseColor=lerp(baseColor,paving,village);
}
float chasm=smoothstep(205.,230.,-p.y)*(1.-smoothstep(494.,554.,-p.y))*smoothstep(6.,27.,p.x);
if(chasm>.001){
    float2 ledgeUV=float2(p.x*.7+.94*p.y+.15*p.z,p.z+.19*p.x);
    float bands=field.sampleAt(ledgeUV*float2(.14,.67)+weather*.24)+.4*grain;
    float gash=field.sampleAt(ledgeUV*float2(.59,.17)+weather*.33)+.26*bands;
    float flakes=smoothstep(.58,.86,nz+.12*gash+.084*moss);
    float powder=smoothstep(182.,273.,p.z+26.*weather+22.*bands)*flakes;
    powder=max(powder,smoothstep(416.,455.,-p.y)*smoothstep(.4,.76,nz+.09*moss+.12*gash)*.83);
    float3 shale=float3(.073,.081,.088)*clamp(.99+.28*gash+.31*bands+.16*grain,.23,1.68);
    shale*=.66+.34*smoothstep(.04,.14,abs(gash+.16*weather));
    float3 ledge=lerp(shale,float3(.125,.09,.061)*(.87+.21*heather+.27*grain),flakes);
    ledge=lerp(ledge,float3(.47,.53,.59)*(.87+.15*grain),powder);
    baseColor=lerp(baseColor,ledge,chasm*(1.-smoothstep(.01,.5,PathMask)));
}
// Loose snow stays on the ledges. Use the geometric slope at abrupt
// changes of grade so the road mask never streaks down a vertical face.
float cleft=smoothstep(275.,305.,-p.y)*(1.-smoothstep(555.,579.,-p.y));
cleft*=smoothstep(-34.,-8.,p.x)*(1.-smoothstep(228.,258.,p.x));
float3 cr=cross(ddx(p),ddy(p));
float faceZ=abs(cr.z)/max(.00000001,length(cr));
float2 cragUV=float2(p.x+.63*p.y+.14*p.z,p.z+.16*p.y);
float strataCut=field.sampleAt(cragUV*float2(.24,1.1)+.17*weather);
float fissure=field.sampleAt(cragUV*float2(1.21,.32)+.3*strataCut);
float3 schist=float3(.07,.079,.088)*clamp(.99+.27*fissure+.23*strataCut+.15*grain+.12*weather,.24,1.7);
schist*=.66+.34*smoothstep(.04,.12,abs(strataCut+.32*fissure));
float cover=smoothstep(.34,.81,faceZ+.094*grain+.12*weather+.099*strataCut)*smoothstep(424.,451.,-p.y);
float shoulder=smoothstep(104.,113.,p.x)*(1.-smoothstep(184.,224.,p.x))*smoothstep(449.,466.,-p.y);
cover=max(cover,shoulder*smoothstep(.16,.52,faceZ+.089*weather+.093*grain));
schist=lerp(schist,schist*float3(1.08,1.12,1.18)+float3(.016,.019,.022),shoulder);
schist=lerp(schist,float3(.51,.59,.67)*(.86+.15*grain),cover);
baseColor=lerp(baseColor,schist,cleft*saturate(1.-smoothstep(.47,.88,faceZ)+.92*smoothstep(428.,451.,-p.y)));
// The eastern valley below the overlook (view 19): dark gneiss walls, snow on ledges and
// high shelves only, and a dark forest floor.
float eastV=smoothstep(262.,330.,p.x)*smoothstep(430.,520.,-p.y);
if(eastV>.001){
    float3 gneiss=float3(.042,.046,.053)*clamp(.92+.38*fissure+.27*strataCut+.16*grain+.1*weather,.3,1.9);
    gneiss*=.62+.38*smoothstep(.03,.11,abs(strataCut+.3*fissure));
    // Below the tree line the ground is forest floor: trodden snow and needles under the firs.
    float forestZone=1.-smoothstep(390.,480.,p.z+weather*45.);
    float flat=smoothstep(.78,.93,faceZ);
    float3 floorDark=lerp(float3(.03,.035,.036),float3(.11,.12,.13),saturate(.35+.45*grain+.3*weather));
    float3 under=lerp(gneiss,floorDark,flat*forestZone);
    float breakup=smoothstep(.3,.7,.5+.45*grain+.35*fissure+.2*weather);
    float ledge=smoothstep(.64,.86,faceZ+.13*grain+.11*strataCut)*(1.-flat*forestZone)*breakup;
    // Painting 19: dark rock peaks, snow only in streaks on ledges and in gullies.
    float high=smoothstep(700.,1100.,p.z+weather*90.)*smoothstep(.76,.93,faceZ+.12*grain)*breakup*.45;
    float gully=smoothstep(.85,1.12,fissure+.4*grain)*smoothstep(500.,800.,p.z)*smoothstep(.35,.6,faceZ)*.55;
    float s2=saturate(max(max(ledge*.75*smoothstep(260.,420.,p.z+weather*40.),high),gully*.65));
    float3 eastCol=lerp(under,float3(.5,.55,.61)*(.84+.18*grain),s2);
    baseColor=lerp(baseColor,eastCol,eastV);
}
// Paintings 00b and 07 to 18: the walls round the village, the gorge and the citadel are dark
// rock, with snow on the ledges, in the gullies and on the flat tops, not a white sheet. The
// valley (04 to 06), the snowy ascent (15) and the streets keep their own finish.
float walls=smoothstep(-25.,0.,-p.y)*(1.-eastV)*(1.-village)*(1.-smoothstep(.02,.3,PathMask));
walls*=(1.-cleft*smoothstep(410.,440.,-p.y))*(1.-smoothstep(.84,.94,faceZ));
if(walls>.001){
    float3 rock=float3(.052,.057,.065)*clamp(.9+.4*fissure+.28*strataCut+.16*grain+.1*weather,.3,1.9);
    rock*=.6+.4*smoothstep(.03,.11,abs(strataCut+.3*fissure));
    float breakup=smoothstep(.25,.7,.5+.45*grain+.35*fissure+.2*weather);
    float ledge=smoothstep(.6,.84,faceZ+.13*grain+.11*strataCut)*breakup;
    float gully=smoothstep(.85,1.15,fissure+.4*grain)*smoothstep(.3,.55,faceZ)*.55;
    float s3=saturate(max(ledge,gully)*smoothstep(150.,210.,p.z+weather*40.));
    baseColor=lerp(baseColor,lerp(rock,float3(.5,.55,.61)*(.84+.18*grain),s3),walls);
}
// Painting 18: the citadel court is laid with large flagstones under patchy snow.
float court=smoothstep(181.,185.,p.x)*(1.-smoothstep(214.,218.,p.x))*smoothstep(634.,637.,-p.y)*(1.-smoothstep(666.,670.,-p.y));
court*=smoothstep(.9,.97,nz)*smoothstep(336.,337.5,p.z)*(1.-smoothstep(343.,345.,p.z));
if(court>.001){
    float2 g=float2(p.x,-p.y)*float2(.86,1.18);
    g.x+=field.hash(floor(g.yy))*.5;
    float2 cell=abs(frac(g)-.5);
    float joint=max(cell.x,cell.y)+.03*(cell.x+cell.y);
    float blk=field.hash(floor(g));
    float f=field.sampleAt(p.xy*6.3)+.5*field.sampleAt(p.xy*27.);
    float face=1.-smoothstep(.43,.5,joint);
    float3 flag=lerp(float3(.06,.064,.072),float3(.16,.165,.18),blk)*(.9+.14*f)*(.45+.55*face);
    float snowy=smoothstep(.2,.8,.5*grain+.45*f+.35*weather+.3*(1.-face));
    baseColor=lerp(baseColor,lerp(flag,float3(.5,.56,.63)*(.85+.12*f),snowy),court);
}
return baseColor;
