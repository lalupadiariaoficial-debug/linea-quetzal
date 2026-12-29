# Modelo del autobús de Línea Quetzal, generado con Blender (bpy) sin interfaz.
# Uso: python blender/bus.py [salida.glb] [carpeta_previews]
# Ejes de Blender: X = ancho (derecha = lado de la puerta), Y = frente, Z = arriba.
# Al exportar a glTF: Y de Blender -> -Z del juego (el frente del juego mira a -Z).
import bpy, bmesh, sys, math
from mathutils import Vector

OUT = sys.argv[1] if len(sys.argv) > 1 else 'docs/models/bus.glb'
PREV = sys.argv[2] if len(sys.argv) > 2 else None
LENS = [12, 12.5, 13, 14]
W, H, F = 2.55, 3.55, 1.15

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

MATS = {}
COLS = {'body': (0.9, 0.9, 0.88), 'stripe': (0.02, 0.35, 0.33), 'band': (0.02, 0.3, 0.3), 'roof': (0.95, 0.95, 0.95),
        'dark': (0.03, 0.03, 0.035), 'glass': (0.05, 0.12, 0.15), 'chrome': (0.7, 0.72, 0.74), 'trim': (0.15, 0.15, 0.16),
        'inner': (0.8, 0.78, 0.74)}
for n, c in COLS.items():
    m = bpy.data.materials.new(n)
    m.diffuse_color = (*c, 1)
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*c, 1)
    MATS[n] = m
ORDER = ['body', 'stripe', 'band', 'roof', 'dark', 'glass', 'chrome', 'trim', 'inner']  # inner al final (solidify)
IDX = {n: i for i, n in enumerate(ORDER)}


def new_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    for n in ORDER:
        me.materials.append(MATS[n])
    return ob


def apply_mods(ob):
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    for md in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=md.name)


def boxbm(bm, cx, cy, cz, sx, sy, sz, mat):
    r = bmesh.ops.create_cube(bm, size=1)
    for v in r['verts']:
        v.co = Vector((cx + v.co.x * sx, cy + v.co.y * sy, cz + v.co.z * sz))
    faces = {f for v in r['verts'] for f in v.link_faces}
    for f in faces:
        f.material_index = IDX[mat]
    return r['verts']


def cutter(name, parts):
    """parts: lista de (cx,cy,cz,sx,sy,sz) o ('cyl',cy,cz,r,sx)"""
    bm = bmesh.new()
    for p in parts:
        if p[0] == 'cyl':
            _, cy, cz, r, sx = p
            res = bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r, radius2=r, depth=sx)
            bmesh.ops.rotate(bm, verts=res['verts'], cent=(0, 0, 0), matrix=__import__('mathutils').Matrix.Rotation(math.pi / 2, 3, 'Y'))
            bmesh.ops.translate(bm, verts=res['verts'], vec=(0, cy, cz))
        else:
            boxbm(bm, *p, 'dark')
    for f in bm.faces:
        f.material_index = IDX['dark']
    ob = new_obj(name, bm)
    ob.hide_render = True
    return ob


def boolean(target, cut):
    md = target.modifiers.new('b', 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.object = cut
    md.solver = 'EXACT'
    md.material_mode = 'TRANSFER'
    md.use_self = True
    md.use_hole_tolerant = True
    apply_mods(target)
    bpy.data.objects.remove(cut)


def front_y(hz, z):
    """y de la cara frontal inclinada (parabrisas) a la altura z"""
    z0, y0, z1, y1 = F + .25, hz - .02, H - .3, hz - .32
    t = (z - z0) / (z1 - z0)
    return y0 + (y1 - y0) * t


SIGN = {}


def build(L):
    hz = L / 2
    name = 'bus_%g' % L
    # ---------- casco: perfil lateral extruido a lo ancho ----------
    P = [(-hz, .36), (-hz, H - .3), (-hz + .3, H), (hz - .75, H), (hz - .32, H - .3), (hz - .02, F + .25), (hz + .01, .78), (hz - .05, .36)]
    bm = bmesh.new()
    L_ = [bm.verts.new((-W / 2, y, z)) for y, z in P]
    R_ = [bm.verts.new((W / 2, y, z)) for y, z in P]
    bm.faces.new(L_[::-1])
    bm.faces.new(R_)
    n = len(P)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((L_[i], L_[j], R_[j], R_[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    shell = new_obj(name, bm)
    bv = shell.modifiers.new('bev', 'BEVEL')
    bv.limit_method = 'ANGLE'
    bv.angle_limit = math.radians(25)
    bv.width = .16
    bv.segments = 4
    apply_mods(shell)
    # cortes horizontales para las franjas de color
    bm = bmesh.new()
    bm.from_mesh(shell.data)
    for z in (F + .16, F + .4, F + .78, H - .56):
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, z), plane_no=(0, 0, 1))
    for f in bm.faces:
        c = f.calc_center_median()
        nn = f.normal
        side = abs(nn.x) > .6
        if nn.z > .6 and c.z > H - .3:
            f.material_index = IDX['roof']
        elif side and F + .16 < c.z < F + .4:
            f.material_index = IDX['stripe']
        elif c.z > H - .56 and nn.z < .6:
            f.material_index = IDX['band']
        elif c.z < .36 + .02:
            f.material_index = IDX['trim']
        else:
            f.material_index = IDX['body']
    bm.to_mesh(shell.data)
    bm.free()
    sd = shell.modifiers.new('sol', 'SOLIDIFY')
    sd.thickness = .05
    sd.offset = -1
    sd.material_offset = 50  # cara interior -> último material (inner)
    sd.material_offset_rim = 50
    apply_mods(shell)

    # ---------- aberturas ----------
    zf, zr1, zr2 = hz - 2.3, -(hz - 3.1), -(hz - 1.85)  # centros de ruedas (Y de Blender)
    wl = [(-W / 2, -hz + 1.0, hz - .4), (W / 2, -hz + 1.0, hz - 1.55)]  # ventanas laterales
    zw0, zw1 = F + .85, H - .56
    parts = []
    for x, a, b in wl:
        parts.append((x, (a + b) / 2, (zw0 + zw1) / 2, .4, b - a, zw1 - zw0))
    # puerta (lado derecho, al frente)
    d0, d1 = hz - 1.36, hz - .3
    parts.append((W / 2, (d0 + d1) / 2, (.36 + H - .32) / 2 + .02, .4, d1 - d0, H - .32 - .36))
    # parabrisas
    ws0, ws1 = F + .36, H - .66
    parts.append((0, hz + .2, (ws0 + ws1) / 2, W - .24, 1.3, ws1 - ws0))
    # letrero de ruta (arriba del parabrisas)
    sg0, sg1 = H - .6, H - .38
    parts.append((0, hz + .2, (sg0 + sg1) / 2, 1.95, 1.3, sg1 - sg0))
    # medallón trasero
    parts.append((0, -hz, H - .9, 1.8, .6, .55))
    boolean(shell, cutter('cut1', parts))
    # pasos de rueda
    boolean(shell, cutter('cut2', [('cyl', zf, .52, .66, W + 1), ('cyl', zr1, .52, .66, W + 1), ('cyl', zr2, .52, .66, W + 1),
                                   (0, (zr1 + zr2) / 2, .52 + .33, W + 1, abs(zr2 - zr1), .66)]))
    ym = (front_y(hz, sg0) + front_y(hz, sg1)) / 2
    SIGN['k'] = ((sg0 + sg1) / 2, ym - hz, math.atan2(front_y(hz, sg0) - front_y(hz, sg1), sg1 - sg0))

    # ---------- piezas extra (una sola malla) ----------
    bm = bmesh.new()

    def quad(pts, mat):
        vs = [bm.verts.new(p) for p in pts]
        f = bm.faces.new(vs)
        f.material_index = IDX[mat]
        return f
    # vidrios (un poco hacia dentro)
    for x, a, b in wl:
        s = 1 if x > 0 else -1
        xx = s * (W / 2 - .03)
        pts = [(xx, a, zw0), (xx, b, zw0), (xx, b, zw1), (xx, a, zw1)]
        quad(pts if s > 0 else pts[::-1], 'glass')
        # parteluces
        k = max(3, round((b - a) / 1.95))
        for i in range(1, k):
            y = a + (b - a) * i / k
            boxbm(bm, s * (W / 2 - .02), y, (zw0 + zw1) / 2, .05, .09, zw1 - zw0, 'dark')
        # marco negro brillante alrededor de la banda de ventanas
        boxbm(bm, s * (W / 2 - .005), (a + b) / 2, zw0 - .03, .02, b - a + .06, .06, 'dark')
        boxbm(bm, s * (W / 2 - .005), (a + b) / 2, zw1 + .03, .02, b - a + .06, .06, 'dark')
    # parabrisas inclinado
    xi = W / 2 - .14
    y0, y1 = front_y(hz, ws0) - .04, front_y(hz, ws1) - .04
    quad([(-xi, y0, ws0), (xi, y0, ws0), (xi, y1, ws1), (-xi, y1, ws1)], 'glass')
    # fondo del letrero
    y0, y1 = front_y(hz, sg0) - .06, front_y(hz, sg1) - .06
    quad([(-.97, y0, sg0), (.97, y0, sg0), (.97, y1, sg1), (-.97, y1, sg1)], 'dark')
    # medallón
    quad([(.88, -hz + .03, H - 1.16), (-.88, -hz + .03, H - 1.16), (-.88, -hz + .03, H - .64), (.88, -hz + .03, H - .64)], 'glass')
    # frente: parrilla, cuartos y defensa
    yf = hz + .005
    boxbm(bm, 0, yf, .98, 1.0, .03, .32, 'dark')
    for i in range(4):
        boxbm(bm, 0, yf + .02, .88 + i * .07, .92, .02, .02, 'chrome')
    for s in (-1, 1):
        boxbm(bm, s * .86, yf, .76, .62, .04, .3, 'dark')  # alojamiento de faros
        boxbm(bm, s * .86, yf + .01, .6, .58, .03, .03, 'chrome')
    boxbm(bm, 0, hz - .02, .48, W - .06, .16, .26, 'trim')  # defensa
    boxbm(bm, 0, hz + .07, .5, 1.2, .02, .05, 'chrome')
    # logotipo frontal (rombo)
    lv = [bm.verts.new(p) for p in [(0, yf + .03, 1.24), (.16, yf + .03, 1.32), (0, yf + .03, 1.4), (-.16, yf + .03, 1.32)]]
    bm.faces.new(lv).material_index = IDX['chrome']
    # atrás: rejilla del motor, calaveras y defensa
    yb = -hz - .005
    boxbm(bm, 0, yb, .95, 1.7, .03, .75, 'dark')
    for i in range(7):
        boxbm(bm, 0, yb - .02, .66 + i * .1, 1.6, .02, .035, 'trim')
    for s in (-1, 1):
        boxbm(bm, s * 1.0, yb, 1.4, .42, .04, 1.25, 'dark')
    boxbm(bm, 0, -hz + .02, .48, W - .06, .16, .26, 'trim')
    # rejillas laterales del motor
    for s in (-1, 1):
        for i in range(6):
            boxbm(bm, s * (W / 2 + .005), -hz + .7, .62 + i * .09, .02, .9, .035, 'dark')
    # faldón inferior
    for s in (-1, 1):
        boxbm(bm, s * (W / 2 - .01), 0, .42, .04, L - .3, .1, 'trim')
    # clima en el techo
    boxbm(bm, 0, -hz + 3.4, H + .13, 1.7, 3.4, .26, 'roof')
    for i in range(3):
        boxbm(bm, 0, -hz + 2.3 + i * 1.1, H + .27, 1.1, .7, .02, 'trim')
    # salpicaderas (interiores oscuros de los pasos de rueda)
    for y in (zf, zr1, zr2):
        res = bmesh.ops.create_circle(bm, segments=14, radius=.64)
        for v in res['verts']:
            v.co = Vector((0, y + v.co.x, .52 + v.co.y))
        top = [v for v in res['verts'] if v.co.z >= .5]
        top.sort(key=lambda v: v.co.y)
        for a_, b_ in zip(top, top[1:]):
            f = bm.faces.new([bm.verts.new((-W / 2 + .06, a_.co.y, a_.co.z)), bm.verts.new((-W / 2 + .06, b_.co.y, b_.co.z)),
                              bm.verts.new((W / 2 - .06, b_.co.y, b_.co.z)), bm.verts.new((W / 2 - .06, a_.co.y, a_.co.z))])
            f.material_index = IDX['dark']
        bmesh.ops.delete(bm, geom=res['verts'], context='VERTS')
    # espejos tipo "orejas"
    for s in (-1, 1):
        pts = [Vector((s * (W / 2 - .2), hz - .62, H - .12)), Vector((s * (W / 2 + .05), hz - .1, H - .22)),
               Vector((s * (W / 2 + .2), hz + .32, H - .55)), Vector((s * (W / 2 + .24), hz + .52, F + 1.55))]
        for a_, b_ in zip(pts, pts[1:]):
            d = b_ - a_
            vs = boxbm(bm, *((a_ + b_) / 2), .07, .07, 1, 'trim')
            # orientar la barra a lo largo del segmento
            rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
            c = (a_ + b_) / 2
            for v in vs:
                p = v.co - c
                p.z *= d.length
                v.co = c + rot @ p
        e = pts[-1]
        boxbm(bm, e.x, e.y + .02, e.z - .32, .16, .1, .62, 'band')
        boxbm(bm, e.x - s * .0, e.y - .04, e.z - .32, .13, .02, .55, 'glass')
    # franja decorativa en diagonal hacia atrás (lado del color de banda)
    for s_ in (-1, 1):
        xx = s_ * (W / 2 + .004)
        y0 = -hz + 4.6
        pts = [(xx, y0, F + .16), (xx, -hz + .25, F + .6), (xx, -hz + .25, F + .84), (xx, y0, F + .4)]
        if s_ > 0:
            pts = pts[::-1]
        vs = [bm.verts.new(p) for p in pts]
        bm.faces.new(vs).material_index = IDX['stripe']
        pts = [(xx, -hz + 3.4, F + .44), (xx, -hz + .25, F + .7), (xx, -hz + .25, F + .64), (xx, -hz + 2.9, F + .44)]
        if s_ < 0:
            pts = pts[::-1]
        bm.faces.new([bm.verts.new(p) for p in pts]).material_index = IDX['band']
    # manijas de la bodega lado izquierdo (decorativo)
    for y in (hz - 4.2, 0, -hz + 4.3):
        boxbm(bm, -W / 2 - .005, y, F - .2, .02, .5, .04, 'chrome')
    extra = new_obj(name + '_x', bm)
    # unir piezas en un objeto
    bpy.context.view_layer.objects.active = shell
    for o in bpy.context.selected_objects:
        o.select_set(False)
    shell.select_set(True)
    extra.select_set(True)
    bpy.ops.object.join()
    shell.data.set_sharp_from_angle(angle=math.radians(35))
    for p in shell.data.polygons:
        p.use_smooth = True
    # borrar materiales sin uso para no exportarlos
    return shell


objs = [build(L) for L in LENS]
for i, o in enumerate(objs):
    o.location.x = i * 4  # separados sólo para las previews
tris = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)
print('triángulos totales', tris, 'por autobús ~', tris // len(objs))
print('SIGN', SIGN['k'])

if PREV:
    import os
    os.makedirs(PREV, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 24
    sc.cycles.use_denoising = False
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    sc.collection.objects.link(sun)
    gp = bpy.data.objects.new('suelo', bpy.data.meshes.new('suelo'))
    gb = bmesh.new(); bmesh.ops.create_grid(gb, x_segments=1, y_segments=1, size=60); gb.to_mesh(gp.data); gb.free()
    gp.data.materials.append(MATS['trim']); sc.collection.objects.link(gp)
    sc.render.resolution_x, sc.render.resolution_y = 1000, 600
    sc.render.film_transparent = False
    w = bpy.data.worlds.new('w') if not sc.world else sc.world
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .7, .9, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .8
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 40
    o = objs[0]
    for o2 in objs[1:]:
        o2.hide_render = True
    o.location.x = 0
    for tag, pos in [('frente', (9, 13, 3.2)), ('atras', (-7, -13, 3.5)), ('lado', (-15, 1, 2.2)), ('puerta', (11, 6, 2))]:
        cam.location = pos
        d = Vector((0, 0, 1.6)) - Vector(pos)
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(PREV, 'bus_' + tag + '.png')
        bpy.ops.render.render(write_still=True)
    for i, o2 in enumerate(objs):
        o2.hide_render = False
        o2.location.x = i * 4

for o in objs:
    o.location.x = 0
bpy.ops.object.select_all(action='DESELECT')
for o in objs:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_texcoords=False,
                          export_apply=True, export_yup=True, export_materials='EXPORT')
print('exportado', OUT)
