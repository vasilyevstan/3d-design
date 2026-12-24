import bpy, numpy as np, sys
out=sys.argv[sys.argv.index("--")+1]; S=1.25; d={}
for sc in bpy.data.scenes:
    for o in sc.objects:
        if o.type!="MESH" or o.name in d or o.name=="Table": continue
        me=o.data; me.calc_loop_triangles()
        v=np.array([(o.matrix_world@x.co)[:] for x in me.vertices]); t=np.array([lt.vertices[:] for lt in me.loop_triangles])
        d[o.name.replace(".001","")]=(v*S)[t].astype(np.float64)
np.savez_compressed(out,**{k.replace(" ","_"):v for k,v in d.items()}); print("EXPORTED",len(d),sorted(d))
