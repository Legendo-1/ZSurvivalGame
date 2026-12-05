"""Metric terrain graph for the Highland Citadel. Requires NumPy."""
import numpy as np

from prepare_constraints import ROOT, constraints, write_png


SIZE = 2017
STEP = 2000 / (SIZE - 1)
OUTPUT = ROOT / "Terrain"


def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def mix(a, b, t):
    return a + (b-a)*t


def noise(x, y, scale, seed):
    """Smooth deterministic lattice noise. Period exceeds the full vista."""
    table = np.random.default_rng(seed).uniform(-1, 1, (521, 521))
    u, v = x/scale, y/scale
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = smooth(u-i), smooth(v-j)
    return mix(mix(table[j%521, i%521], table[j%521, (i+1)%521], a),
               mix(table[(j+1)%521, i%521], table[(j+1)%521, (i+1)%521], a), b)


# Ordered south to north. Gate and village channels skirt the flat foundations.
# The confined reach immediately north of the falls holds a 510 m rock lip.
MAIN = [(280,875,36),(380,881,43),(460,860,51),(630,934,99),
        (715,985,120),(740,990,125),(770,986,131),(865,1110,151),
        (1020,1110,180),(1174,1112,222),(1280,950,340),(1340,914,409),
        (1393,911,420),(1397,910,456),(1400,910,457),(1404,910,510),
        (1414,906,511),(1540,841,625),(1595,805,673),(1635,800,673)]
WEST = [(285,805,36),(340,760,42),(740,480,129),(1100,375,256),
        (1390,311,415),(1680,240,615)]


def carve(z, x, y, profile, width, bend, phase=0):
    yy, xx, zz = np.array(profile).T
    center = np.interp(y, yy, xx)
    k = np.clip(np.searchsorted(yy, y)-1, 0, len(yy)-2)
    frac = np.clip((y-yy[k])/(yy[k+1]-yy[k]), 0, 1)
    center += bend*np.sin(np.pi*frac)**2*np.sin(y/38+phase)
    d = abs(x-center)
    ends = smooth((y-yy[0]+35)/35)*smooth((yy[-1]+50-y)/50)
    strength = smooth((width*3-d)/(width*2))*ends
    bed = np.interp(y, yy, zz)
    # Grade the surrounding catchment down into the bed. A variable width
    # lets spur ridges reach the banks without forming parallel trench walls.
    reach = width*(11+3*noise(x,y,117,36))
    valley = smooth(1-d/reach)*ends
    side = bed + (d/width)**1.42*(1.4+0.5*noise(x,y,45,37))
    z = mix(z,np.minimum(z,side),valley)
    return mix(z,side,strength), smooth(1-d/width)*strength


def landforms(x, y):
    warp = 43*noise(x,y,185,70)
    coarse = noise(x+warp,y,205,1)
    ridge = 1-abs(noise(x+warp, y+30*coarse, 105, 5))
    fine = noise(x,y,23,3) + 0.32*noise(x,y,8,4)
    base = np.interp(y,[0,420,740,1020,1200,1340,1420,1620,1880,2000],
                     [47,72,150,212,280,443,536,715,820,766])
    west = smooth((750-x+warp)/320)*smooth((y-260)/460)
    east = smooth((x-1180+warp)/280)*smooth((y-370)/470)
    north = smooth((y-1220)/460)
    z = base + west*(115+65*coarse) + east*(83+48*coarse)
    z += (12+35*west+22*east+105*north)*coarse + (5+49*north+22*west)*ridge + (2+6*north)*fine
    # Reserve the uppermost elevation band for the landmark peaks. Compress
    # high shoulders continuously so unrelated summits keep their relief.
    z = np.minimum(z,850)+160*(1-np.exp(-np.maximum(0,z-850)/160))
    # Two neighboring basalt teeth, with a saddle between the pinnacles.
    for cx, cy, top, rx in [(980,1880,1080,69),(1036,1891,1100,59)]:
        radius = np.hypot((x-cx)/rx,(y-cy)/92)
        flank = radius*(1+0.19*np.sin(5*np.arctan2(y-cy,x-cx)+coarse))
        z = np.maximum(z, top-180*flank + 9*np.minimum(radius,1)*fine)
    # Crown's west/south cleft and Waycastle gorge walls.
    rim = np.maximum(abs(x-1060)-70, abs(y-1620)-45)
    z -= 85*np.exp(-((rim-40)/20)**2)*smooth((np.maximum(1060-x,1620-y))/25)
    z += 84*np.exp(-((abs(x-931)-56)/20)**2-((y-1340)/92)**4)
    ribs = y-1140-0.65*(x-1640)
    seams = ribs+4*noise(x,y,37,47)+0.025*(x-1640)*np.sin(x/47)
    z += 32*np.exp(-(ribs/40)**2-((x-1640)/190)**4)*(0.6+0.4*np.cos(seams/5))
    grove = np.hypot(x-320,y-1000)
    z = mix(z,240+3*coarse+0.04*(y-1000),smooth((102-grove)/44))
    # Feather foundations into broad natural shoulders before the precision
    # pins. The village uses a continuous three-step moraine under its cores.
    village = np.maximum(abs(x-920)-160, abs(y-1020)-150)
    benches = 185+25*smooth((y-960)/15)+25*smooth((y-1065)/15)
    z = mix(z,benches+0.075*village.clip(0)+1.7*fine,
            smooth(1-village/(60+14*coarse)))
    bluff = np.hypot((x-1140)/160,(y-520)/118)
    z = mix(z,95+6*fine+10*(bluff-1),smooth((1.7-bluff)/0.7))
    # Dry headland and flat cores are pinned after shaping the shore.
    fens = smooth((x-1515)/155)*smooth((480-y)/130)
    z = mix(z, np.maximum(0,(2000-x)*0.059+y*0.017+2*fine), fens)
    lake = np.hypot((x-1130)/450,(y-240)/200)
    z = mix(z,45+25*(lake**2-1)+1.6*fine*np.minimum(1,abs(lake-1)*6),
            smooth((1.28-lake)/0.25))
    stack = np.hypot((x-1240)/16,(y-260)/13)
    z = np.maximum(z,110-19*stack-32*smooth((stack-0.72)/0.55))
    tarn = np.hypot((x-800)/64,(y-1620)/38)
    z = mix(z,680+10*(tarn**2-1),smooth((1.4-tarn)/0.33))
    z, main = carve(z,x,y,MAIN,11,5)
    z, west_flow = carve(z,x,y,WEST,9,24)
    z, braid = carve(z,x,y,[(332,941,40),(460,900,51),(570,918,79),(644,941,103)],7,8)
    # Hand off both braids to the lake where the upstream beds go below water.
    river_y = 220-0.32*(x-1560)+6*np.sin((x-1560)/39)
    outlet = smooth((x-1510)/50)*smooth((48-abs(y-river_y))/38)
    z = mix(z,np.maximum(0,42-(x-1560)*0.104)+0.019*abs(y-river_y),outlet)
    wet = np.maximum.reduce([main,west_flow,braid,outlet, smooth((1-lake)/0.04),
                             smooth((1-tarn)/0.08)])
    return z, wet, fens


def erode(height):
    """Accumulate runoff along D8 receivers on a 4 m grid, then move sediment."""
    grid = height[::4,::4].copy()
    width = grid.shape[1]
    neighbors = np.pad(grid,1,constant_values=np.inf)
    drop = np.zeros_like(grid)
    offset = np.zeros(grid.shape, dtype=int)
    for dy, dx in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
        other = neighbors[1+dy:1+dy+width,1+dx:1+dx+width]
        slope = (grid-other)/(4*STEP*np.hypot(dx,dy))
        chosen = slope > drop
        offset[chosen] = dy*width+dx
        drop[chosen] = slope[chosen]
    offset, drop = offset.ravel(), drop.ravel()
    area = np.ones(grid.size)
    load, cut, deposit = (np.zeros(grid.size) for _ in range(3))
    for i in np.argsort(grid,axis=None)[::-1]:
        cut[i] = min(6,0.9*np.log1p(area[i])*drop[i])
        sediment = load[i]+cut[i]
        deposit[i] = min(2.2,sediment/(5+40*drop[i]))
        if offset[i]:
            downstream = i+offset[i]
            area[downstream] += area[i]
            load[downstream] += sediment-deposit[i]
    def expand(field):
        small = field.reshape(grid.shape)
        a = np.arange(SIZE)/4
        xp = np.arange(width)
        rows = np.array([np.interp(a,xp,row) for row in small])
        return np.array([np.interp(a,xp,col) for col in rows.T]).T
    return expand(cut), expand(deposit), expand(np.log1p(area)/8)


def run():
    coords = np.linspace(0,2000,SIZE)
    height, wet, fens = (np.empty((SIZE,SIZE)) for _ in range(3))
    for row in range(0,SIZE,64):
        sl = slice(row,row+64)
        height[sl],wet[sl],fens[sl] = landforms(coords[None,:],coords[::-1][sl,None])
    pad, target = constraints(SIZE)
    height = mix(height,target,pad)
    cut, deposit, drainage = erode(height)
    mobile = (1-pad)*(1-wet)
    # Relax slopes above the angle of repose and record talus deposition.
    talus = np.zeros_like(height)
    for _ in range(4):
        delta = np.zeros_like(height)
        for axis in (0,1):
            a, b = (slice(None,-1),slice(None)), (slice(1,None),slice(None))
            if axis == 1:
                a,b = a[::-1],b[::-1]
            step = height[a]-height[b]
            transfer = 0.10*np.sign(step)*np.maximum(abs(step)-0.72*STEP,0)*np.minimum(mobile[a],mobile[b])
            delta[a] -= transfer
            delta[b] += transfer
            talus[a] += np.maximum(-transfer,0)
            talus[b] += np.maximum(transfer,0)
        height += delta
    height = np.clip(height+mobile*(deposit-cut),0,1100)
    # Set the sampled summits to their design elevations within quantization.
    for x,y,z in [(980,1880,1080),(1036,1891,1100),(1240,260,110)]:
        height[round((2000-y)/STEP),round(x/STEP)] = z
    encoded = np.rint(height/1100*65536).clip(0,65535)
    write_png(OUTPUT/"T_HC_Heightmap.png",encoded,16)
    dy,dx = np.gradient(encoded*(1100/65536),STEP)
    steep = np.hypot(dx,dy)
    normal_z = 1/np.sqrt(1+steep**2)
    def mask(name, values):
        write_png(OUTPUT/f"M_HC_{name}.png",np.rint(255*np.clip(values,0,1)),8)
    flow = np.maximum(wet,np.minimum(drainage,1)*0.82)*(1-pad)
    mask("Slope",np.arctan(steep)/(np.pi/2))
    mask("Flow_Wetness",flow)
    mask("Deposits",mobile*deposit/2.2)
    mask("Wear_Scree",mobile*(0.55*cut/4+0.75*talus+0.25*deposit/2.2))
    lee = smooth((0.12-dx)/0.5)
    snow = smooth((height-450)/140)+0.23*lee*smooth((height-190)/70)
    mask("Snow", snow*smooth((normal_z-0.65)/0.23)*(1-wet)*(1-pad))
    mask("SoilMoisture",0.12+0.74*fens+0.57*flow+0.23*(1-smooth((coords-900)/500))*normal_z)


if __name__ == "__main__":
    run()
