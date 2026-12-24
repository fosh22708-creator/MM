# -*- coding: utf-8 -*-
# MM: GLB inspector — stats + extract embedded textures + shaded preview renders
import struct, json, os, sys

GLB = 'neymar_model.glb'
OUT = 'neymar_inspect'
os.makedirs(OUT, exist_ok=True)

data = open(GLB, 'rb').read()
off = 12
clen, ctype = struct.unpack('<I4s', data[off:off+8])
js = json.loads(data[off+8:off+8+clen])
bin_off = off + 8 + clen
blen, btype = struct.unpack('<I4s', data[bin_off:bin_off+8])
BIN = data[bin_off+8:bin_off+8+blen]
print('BIN chunk bytes:', len(BIN))

def bv_bytes(bvi):
    bv = js['bufferViews'][bvi]
    o = bv.get('byteOffset', 0)
    return BIN[o:o+bv['byteLength']]

# ---- 1) stats from accessors ----
total_v = total_f = 0
for mi, m in enumerate(js.get('meshes', [])):
    for pi, p in enumerate(m.get('primitives', [])):
        attrs = p.get('attributes', {})
        pos = js['accessors'][attrs['POSITION']]
        v = pos['count']
        f = 0
        if 'indices' in p:
            f = js['accessors'][p['indices']]['count'] // 3
        total_v += v; total_f += f
        mat = js['materials'][p.get('material', 0)].get('name', '?') if 'material' in p else '?'
        print(f'MESH[{mi}].prim[{pi}]: verts={v} faces={f} mat={mat}')
print(f'TOTAL: verts={total_v} faces={total_f}')
print('materials:', [m.get('name', '?') for m in js.get('materials', [])])

# ---- 2) extract embedded textures ----
for i, im in enumerate(js.get('images', [])):
    raw = bv_bytes(im['bufferView'])
    ext = '.png' if im.get('mimeType', '').endswith('png') else '.jpg'
    path = os.path.join(OUT, f'tex_{i}{ext}')
    open(path, 'wb').write(raw)
    print(f'TEXTURE[{i}]: {im.get("name","?")} -> {path} ({len(raw)} bytes)')

# ---- 3) shaded preview renders (matplotlib) ----
try:
    import numpy as np
    import trimesh
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    scene = trimesh.load(GLB, force='scene')
    meshes = []
    for name, geom in scene.geometry.items():
        g = geom.copy()
        T = np.eye(4)
        for node in scene.graph.nodes_geometry:
            tf, gname = scene.graph[node]
            if gname == name:
                T = tf
                break
        g.apply_transform(T)
        meshes.append(g)
    mesh = trimesh.util.concatenate(meshes) if len(meshes) > 1 else meshes[0]
    # glTF = Y-up → نرفعه واقفاً (Z-up) للعرض
    mesh.apply_transform(trimesh.transformations.rotation_matrix(3.14159265/2, [1, 0, 0]))
    print('trimesh:', mesh.vertices.shape[0], 'verts,', mesh.faces.shape[0], 'faces')

    v = mesh.vertices - mesh.vertices.mean(axis=0)
    fcs = mesh.faces
    tris = v[fcs]
    # shade by face normal
    n = mesh.face_normals
    light = np.array([0.35, -0.6, 0.72]); light = light / np.linalg.norm(light)
    shade = np.clip(n @ light, 0.08, 1.0) * 0.85 + 0.15
    cols = np.stack([shade*0.85, shade*0.62, shade*0.52, np.ones_like(shade)], axis=1)

    span = (v.max(axis=0) - v.min(axis=0)).max()
    elev_azim = {'front': (8, -90), 'three_quarter': (10, -50), 'side': (8, 0)}
    for view, (el, az) in elev_azim.items():
        fig = plt.figure(figsize=(7, 7), dpi=110)
        ax = fig.add_subplot(111, projection='3d')
        pc = Poly3DCollection(tris, facecolors=cols, edgecolors='none')
        ax.add_collection3d(pc)
        ax.set_xlim(-span/2, span/2); ax.set_ylim(-span/2, span/2); ax.set_zlim(-span/2, span/2)
        ax.view_init(elev=el, azim=az)
        ax.set_axis_off()
        plt.tight_layout()
        p = os.path.join(OUT, f'render_{view}.png')
        plt.savefig(p, bbox_inches='tight', facecolor='#2b2d31')
        plt.close()
        print('RENDER:', p)
except Exception as e:
    print('preview skipped:', e)
print('DONE')
