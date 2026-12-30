"""DESIGN TEST. Large-cell skin meshes: finds panels turned the wrong way and turns them. usage: quick.py sweep,AR,pivot,wing[,gap] ..."""
import sys, json, time, collections; sys.path.insert(0,"scripts")
import numpy as np, gmsh, shapes, make_mesh
occ=gmsh.model.occ
def tri(t): return gmsh.model.mesh.getElements(2,t)[2][0].reshape(-1,3).astype(int)
def bad_edges(skin):
    q=np.vstack([tri(t) for t in skin]); e=np.vstack([q[:,[0,1]],q[:,[1,2]],q[:,[2,0]]]); k=e[:,0].astype(np.int64)*10**9+e[:,1]; r=e[:,1].astype(np.int64)*10**9+e[:,0]
    u,c=np.unique(k,return_counts=True); return int((c!=1).sum()+(~np.isin(k,r)).sum())
def turned(skin):
    """panels to turn so that every shared edge runs opposite ways in its two panels, and the whole skin encloses the air's hole the usual way"""
    where=collections.defaultdict(list)
    for t in skin:
        q=tri(t); e=np.vstack([q[:,[0,1]],q[:,[1,2]],q[:,[2,0]]]); have=set(map(tuple,e.tolist()))
        for a,b in have:
            if (b,a) not in have: where[(min(a,b),max(a,b))].append((t,a<b))
    near=collections.defaultdict(collections.Counter)
    for v in where.values():
        if len(v)==2: (t,x),(u,y)=v; near[t][(u,x==y)]+=1; near[u][(t,x==y)]+=1
    flip={skin[0]:False}; todo=[skin[0]]; clash=0
    while todo:
        t=todo.pop()
        for (u,same),n in near[t].items():
            w=flip[t]^same
            if u not in flip: flip[u]=w; todo.append(u)
            elif flip[u]!=w: clash+=1
    out=[t for t in skin if flip.get(t)]
    return (out if len(out)<=len(skin)/2 else [t for t in skin if not flip.get(t)]),clash,len(flip)
for arg in sys.argv[1:]:
    p=arg.split(","); t0=time.time(); gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0); gmsh.option.setString("Geometry.OCCTargetUnit","M")
    b=shapes.c608_oblique(sweep=float(p[0]),aspect_ratio=float(p[1]),pivot_pct=float(p[2]),wing=p[3],open_gap=len(p)>4); occ.synchronize()
    fluid,_=occ.cut([(3,occ.addSphere(*b["centre"],b["far"]))],b["solid"]); occ.synchronize()
    skin=[abs(t) for _,t in gmsh.model.getBoundary(fluid,oriented=True) if gmsh.model.getBoundingBox(2,abs(t))[3]-gmsh.model.getBoundingBox(2,abs(t))[0]<b["far"]]
    for k,v in {"Mesh.MeshSizeMax":0.25,"Mesh.MeshSizeFromCurvature":10,"Mesh.MeshSizeMin":0.02,"Mesh.Algorithm":6}.items(): gmsh.option.setNumber(k,v)
    far=[x for x in gmsh.model.getEntities(2) if x[1] not in skin]; gmsh.model.setVisibility(gmsh.model.getEntities(),0); gmsh.model.setVisibility([(2,x) for x in skin],1,recursive=True); gmsh.option.setNumber("Mesh.MeshOnlyVisible",1)
    gmsh.model.mesh.setOutwardOrientation(fluid[0][1])
    try: gmsh.model.mesh.generate(2)
    except Exception as e: print(json.dumps(dict(case=arg,mesh_error=str(e),seconds=round(time.time()-t0))),flush=True); gmsh.finalize(); continue
    ids,xyz,_=gmsh.model.mesh.getNodes(); P=np.zeros((int(ids.max())+1,3)); P[ids.astype(int)]=xyz.reshape(-1,3)
    def imb():
        q=np.vstack([tri(t) for t in skin]); v=np.cross(P[q[:,1]]-P[q[:,0]],P[q[:,2]]-P[q[:,0]])/2; return [round(100*float(abs(v[:,i].sum())/abs(v[:,i]).sum()),4) for i in range(3)], round(abs(float(np.einsum("ij,ij->i",P[q[:,0]],np.cross(P[q[:,1]],P[q[:,2]])).sum()/6)),3)
    r=dict(case=arg,panels=len(skin),before_bad_edges=bad_edges(skin),before=imb())
    try: r["turned"]=len(make_mesh.turn_panels(skin,True))
    except AssertionError as e: r["STOP"]=str(e)
    r.update(after_bad_edges=bad_edges(skin),after=imb())
    r["seconds"]=round(time.time()-t0); print(json.dumps(r),flush=True); gmsh.finalize()
