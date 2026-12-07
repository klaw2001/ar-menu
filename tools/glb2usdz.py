"""GLB -> compact USDZ for iPhone AR Quick Look (binary geometry, JPEG texture).
Usage: python3 glb2usdz.py in.glb out.usdz [maxTexture]"""
import sys, os, tempfile, numpy as np, trimesh
from pxr import Usd, UsdGeom, UsdShade, UsdUtils, Sdf, Gf, Vt

src, dst = sys.argv[1], sys.argv[2]
max_tex = int(sys.argv[3]) if len(sys.argv) > 3 else 2048
scene = trimesh.load(src, force="scene", process=False)
meshes = scene.dump(concatenate=False)  # node transforms baked in

work = tempfile.mkdtemp()
cwd = os.getcwd(); os.chdir(work)
stage = Usd.Stage.CreateNew("dish.usdc")
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
UsdGeom.SetStageMetersPerUnit(stage, 1.0)
root = UsdGeom.Xform.Define(stage, "/Dish")
stage.SetDefaultPrim(root.GetPrim())

for k, m in enumerate(meshes):
    path = f"/Dish/Mesh{k}"
    mesh = UsdGeom.Mesh.Define(stage, path)
    v = np.asarray(m.vertices, dtype=np.float32)
    f = np.asarray(m.faces, dtype=np.int32)
    n = np.asarray(m.vertex_normals, dtype=np.float32)
    mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(v))
    mesh.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(f), 3, np.int32)))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(f.reshape(-1)))
    mesh.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(n)); mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
    mesh.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
    mesh.CreateExtentAttr([Gf.Vec3f(*v.min(0).tolist()), Gf.Vec3f(*v.max(0).tolist())])

    mat = UsdShade.Material.Define(stage, f"/Dish/Mat{k}")
    pbr = UsdShade.Shader.Define(stage, f"/Dish/Mat{k}/PBR")
    pbr.CreateIdAttr("UsdPreviewSurface")
    pm = m.visual.material
    rough = float(getattr(pm, "roughnessFactor", None) or 0.8)
    metal = float(getattr(pm, "metallicFactor", None) or 0.0)
    pbr.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(rough)
    pbr.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metal)
    img = getattr(pm, "baseColorTexture", None) if pm is not None else None
    uv = getattr(m.visual, "uv", None)
    if img is not None and uv is not None:
        st = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("st", Sdf.ValueTypeNames.TexCoord2fArray, UsdGeom.Tokens.vertex)
        st.Set(Vt.Vec2fArray.FromNumpy(np.asarray(uv, dtype=np.float32)))  # trimesh uv is already bottom-left origin
        img = img.convert("RGB"); img.thumbnail((max_tex, max_tex))
        tex_name = f"tex{k}.jpg"; img.save(tex_name, quality=86, optimize=True)
        reader = UsdShade.Shader.Define(stage, f"/Dish/Mat{k}/stReader")
        reader.CreateIdAttr("UsdPrimvarReader_float2")
        reader.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("st")
        tex = UsdShade.Shader.Define(stage, f"/Dish/Mat{k}/diffuseTex")
        tex.CreateIdAttr("UsdUVTexture")
        tex.CreateInput("file", Sdf.ValueTypeNames.Asset).Set(tex_name)
        tex.CreateInput("sourceColorSpace", Sdf.ValueTypeNames.Token).Set("sRGB")
        tex.CreateInput("wrapS", Sdf.ValueTypeNames.Token).Set("repeat")
        tex.CreateInput("wrapT", Sdf.ValueTypeNames.Token).Set("repeat")
        tex.CreateInput("st", Sdf.ValueTypeNames.Float2).ConnectToSource(reader.ConnectableAPI(), "result")
        tex.CreateOutput("rgb", Sdf.ValueTypeNames.Float3)
        pbr.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).ConnectToSource(tex.ConnectableAPI(), "rgb")
    else:
        c = (pm.baseColorFactor[:3] / 255.0) if pm is not None and getattr(pm, "baseColorFactor", None) is not None else (0.8, 0.8, 0.8)
        pbr.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*[float(x) for x in c]))
    mat.CreateSurfaceOutput().ConnectToSource(pbr.ConnectableAPI(), "surface")
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat)

stage.GetRootLayer().Save()
os.chdir(cwd)
ok = UsdUtils.CreateNewARKitUsdzPackage(os.path.join(work, "dish.usdc"), dst)
print("packaged", ok, dst, os.path.getsize(dst) // 1024, "KB",
      "| tris", sum(len(m.faces) for m in meshes),
      "| size cm", ((np.vstack([m.bounds for m in meshes]).max(0) - np.vstack([m.bounds for m in meshes]).min(0)) * 100).round(1))
