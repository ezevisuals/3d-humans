"""Piezas chicas que usa todo el motor: matemática, colores y materiales de Blender."""
import math

import bpy
import numpy as np
from mathutils import Quaternion, Vector

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
FPS = 30


# ------------------------------------------------------------------ matemática
def paso(a, b, t):
    """0 antes de a, 1 después de b y una transición suave en el medio (números)."""
    x = min(1., max(0., (t - a) / max(1e-6, b - a)))
    return x * x * (3 - 2 * x)


def pasos_np(a, b, x):
    """Lo mismo que paso(), para arreglos."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def suave(v, s):
    """Filtro gaussiano de una serie (s = cuadros)."""
    r = int(s * 3) + 1
    k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
    return np.convolve(np.pad(np.asarray(v, float), r, "edge"), k / k.sum(), "valid")


def giro(eje, grados):
    return Quaternion(eje, math.radians(grados))


def vago(t, i):
    """Vaivén lento e irregular (-1 a 1): evita que dos momentos salgan calcados."""
    return .5 * math.sin(t * 1.13 + i * 2.1) + .3 * math.sin(t * 2.47 + i * 4.3) + .2 * math.sin(t * 3.91 + i)


# ------------------------------------------------------------------ color
def rgb(h):
    """'#rrggbb' -> (r, g, b) de 0 a 1, sin convertir."""
    return tuple(int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lin(h):
    """'#rrggbb' -> color lineal con alfa, como lo pide Blender."""
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb(h)) + (1.,)


# ------------------------------------------------------------------ materiales
def material(nombre, color, rugoso=.7, metal=0., brillo=.3, grano=0., escala=220., relieve=0.):
    """Material común. grano = variación de color; relieve = rugosidad chiquita de la superficie."""
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Roughness"].default_value = rugoso
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = brillo
    if not (grano or relieve):
        return m
    co = t.nodes.new("ShaderNodeTexCoord")
    ru = t.nodes.new("ShaderNodeTexNoise")
    ru.inputs["Scale"].default_value, ru.inputs["Detail"].default_value = escala, 3.
    t.links.new(co.outputs["Object"], ru.inputs["Vector"])
    if grano:
        ra = t.nodes.new("ShaderNodeMapRange")
        for i, v in enumerate((.3, .7, 1 - grano, 1 + grano)):
            ra.inputs[i + 1].default_value = v
        t.links.new(ru.outputs[0], ra.inputs[0])
        x = t.nodes.new("ShaderNodeVectorMath")
        x.operation = "SCALE"
        x.inputs[0].default_value = lin(color)[:3]
        t.links.new(ra.outputs[0], x.inputs["Scale"])
        t.links.new(x.outputs[0], b.inputs["Base Color"])
    if relieve:
        bu = t.nodes.new("ShaderNodeBump")
        bu.inputs["Strength"].default_value, bu.inputs["Distance"].default_value = relieve, .002
        t.links.new(ru.outputs[0], bu.inputs["Height"])
        t.links.new(bu.outputs[0], b.inputs["Normal"])
    return m


def luminoso(nombre, color, fuerza=1.):
    """Se ve igual con cualquier luz (lámparas, ventanas encendidas, edificios de fondo)."""
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    e = t.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value, e.inputs[1].default_value = lin(color), fuerza
    t.links.new(e.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return m


def velo(nombre, color, opaco, fuerza=1.):
    """Capa transparente de color (vidrios, reflejos)."""
    m = luminoso(nombre, color, fuerza)
    t = m.node_tree
    e = next(n for n in t.nodes if n.bl_idname == "ShaderNodeEmission")
    s = next(n for n in t.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    tr = t.nodes.new("ShaderNodeBsdfTransparent")
    x = t.nodes.new("ShaderNodeMixShader")
    x.inputs[0].default_value = opaco
    t.links.new(tr.outputs[0], x.inputs[1])
    t.links.new(e.outputs[0], x.inputs[2])
    t.links.new(x.outputs[0], s.inputs[0])
    m.surface_render_method = "BLENDED"
    return m


def con_imagen(nombre, ruta, fuerza=0., rugoso=.6):
    """Material con una imagen. fuerza > 0 = pantalla encendida."""
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    t = m.node_tree
    im = t.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(str(ruta), check_existing=True)
    if fuerza:
        t.nodes.remove(t.nodes["Principled BSDF"])
        e = t.nodes.new("ShaderNodeEmission")
        e.inputs[1].default_value = fuerza
        t.links.new(im.outputs[0], e.inputs[0])
        t.links.new(e.outputs[0], next(n for n in t.nodes if n.bl_idname == "ShaderNodeOutputMaterial").inputs[0])
    else:
        b = t.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = rugoso
        t.links.new(im.outputs[0], b.inputs["Base Color"])
    return m


def malla(nombre, V, F, mat=None, suaviza=True, col=None):
    """Objeto a partir de vértices y caras."""
    m = bpy.data.meshes.new(nombre)
    m.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in F])
    m.validate()
    m.polygons.foreach_set("use_smooth", [suaviza] * len(m.polygons))
    o = bpy.data.objects.new(nombre, m)
    (col or bpy.context.scene.collection).objects.link(o)
    if mat:
        m.materials.append(mat)
    return o
