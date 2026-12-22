"""Give the rock and pine triangles independent tangent frames for FBX."""
def prepare_surface(mesh,verts,name):
    xyz=np.asarray(verts,dtype=np.float32)
    mesh.calc_loop_triangles()
    idx=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices',idx)
    idx=idx.reshape(-1,3)
    points=xyz[idx].astype(np.float64)
    sides=np.roll(points,-1,axis=1)-points
    lengths=np.linalg.norm(sides,axis=2)
    area=np.linalg.norm(np.cross(sides[:,0],sides[:,1]),axis=1)
    # Work in metres. Thin, nearly collinear slivers can collapse after import.
    valid=(lengths.min(axis=1)>.0015)&(area>4.e-6)&(area>.002*lengths.max(axis=1)**2)
    idx=idx[valid]
    first=np.argmax(lengths[valid],axis=1)
    idx=np.take_along_axis(idx,(first[:,None]+np.arange(3))%3,axis=1)
    mesh.clear_geometry()
    mesh.from_pydata(verts,[],idx.tolist())
    mesh.update()
    # The materials are world-mapped. Assign an orthogonal chart per triangle,
    # orient U along its longest edge and separate charts at every hard edge.
    count=len(idx)
    ids=np.arange(count)
    corners=np.array([[0.,0.],[1.,0.],[0.,1.]],dtype='f')
    origin=np.stack([ids%32,ids//32%32],axis=1).astype('f')/32
    uv=origin[:,None,:]+corners[None,:,:]/64
    mesh.uv_layers.new(name='Surface').data.foreach_set('uv',uv.flatten())
    mesh.update()
    mesh.calc_tangents(uvmap='Surface')
    for axis in ['tangent','bitangent']:
        vectors=np.empty(len(mesh.loops)*3,dtype=np.float32)
        mesh.loops.foreach_get(axis,vectors)
        ll=np.linalg.norm(vectors.reshape(-1,3),axis=1)
        assert np.isfinite(ll).all() and ll.min()>.95,(name,axis,ll.min())
    mesh.free_tangents()
    print('Surface checked',name,count,'triangles, slivers removed',int((~valid).sum()),flush=True)
