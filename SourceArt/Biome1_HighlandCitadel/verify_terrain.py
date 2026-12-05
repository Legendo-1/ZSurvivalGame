"""Check exported pixels independently of the terrain functions."""
import struct
import zlib

import numpy as np

from prepare_constraints import PADS, ROOT, write_png


TERRAIN = ROOT / "Terrain"
SPACING = 2000 / 2016


def read_png(file, bits):
    """Read and checksum the single-channel, filter-zero PNGs from this pipeline."""
    data = file.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, compressed = 8, bytearray()
    while pos < len(data):
        length, kind = struct.unpack_from(">I4s",data,pos)
        payload = data[pos+8:pos+8+length]
        assert zlib.crc32(kind+payload) == struct.unpack_from(">I",data,pos+8+length)[0]
        if kind == b"IHDR":
            assert struct.unpack(">IIBBBBB",payload) == (2017,2017,bits,0,0,0,0)
        if kind == b"IDAT":
            compressed.extend(payload)
        pos += length+12
    assert kind == b"IEND" and pos == len(data)
    rows = np.frombuffer(zlib.decompress(compressed),np.uint8).reshape(2017,-1)
    assert not rows[:,0].any()
    return rows[:,1:].copy().view(">u2" if bits == 16 else "u1").reshape(2017,2017)


def run():
    heights = read_png(TERRAIN/"T_HC_Heightmap.png",16).astype(float)*1100/65536
    assert heights.min() == 0 and heights.max() > 1099.98
    axis = np.linspace(0,2000,2017)
    x,y = axis[None,:],axis[::-1,None]
    reserved = np.zeros(heights.shape,bool)
    for name,cx,cy,width,depth,z,_ in PADS:
        core = (abs(x-cx)<=width/2) & (abs(y-cy)<=depth/2)
        assert np.ptp(heights[core]) == 0 and abs(heights[core][0]-z)<0.01,name
        reserved |= core
    assert np.array_equal(read_png(TERRAIN/"M_HC_BuildPads.png",8),reserved*255)
    layers = list(TERRAIN.glob("M_HC_Biome_*.png"))
    assert len(layers)==6
    assert np.all(sum(read_png(f,8).astype(int) for f in layers)==255)
    for name in ("Slope","Flow_Wetness","Wear_Scree","SoilMoisture","Snow","Deposits"):
        values = read_png(TERRAIN/f"M_HC_{name}.png",8)
        assert np.ptp(values)>100,name
    def sample(x,y):
        return heights[round((2000-y)/SPACING),round(x/SPACING)]
    for x,y,z,tol in [(980,1880,1080,1),(1036,1891,1100,1),(1240,260,110,1),
                      (910,1405,510,2),(911,1393,420,2),(990,740,125,1),
                      (1110,1020,180,1),(480,740,129,1),(320,1000,240,6)]:
        assert abs(sample(x,y)-z)<tol,(x,y,sample(x,y))
    assert sample(1008,1884) < 1050
    assert sample(800,1620)<680 and sample(1130,240)<45
    preview = heights[::4,::4]
    dy,dx = np.gradient(preview,4*SPACING)
    light = (0.64-0.58*dy-0.51*dx)/np.sqrt(1+dx**2+dy**2)
    shade = np.clip(0.21+0.61*light+0.18*preview/1100,0,1)
    write_png(ROOT/"TerrainRelief.png",np.rint(255*shade),8)
    print(f"Verified heights {heights.min():.2f} to {heights.max():.2f} m,"
          f" {reserved.sum()} flat reserved vertices, six normalized biome layers,"
          " six terrain masks, paired peaks, waterfall, channels and basins.")


if __name__ == "__main__":
    run()
