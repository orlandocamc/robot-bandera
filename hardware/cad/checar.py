from piezas import *
co, an, ref, sv, el = corral(), anclaje(), robot_ref(), servo_ref(), electronica_ref()
ta = tapa()
def inter(a, b):
    return round((a ^ b).volume(), 2)
print("corral^robot", inter(co, ref), "| anclaje^robot", inter(an, ref), "| corral^anclaje", inter(co, an))
print("servo^corral", inter(sv, co), "| servo^robot", inter(sv, ref))
print("tapa^electronica", inter(ta, el), "| tapa^robot", inter(ta, ref), "| tapa^anclaje", inter(ta, an))
cubo = cubo_ref()
print("cubo^corral", inter(cubo, co), "| cubo^anclaje", inter(cubo, an), "| cubo bb", caja_bb(cubo))
peor = []
for th in range(0, 171, 5):
    g = compuerta(th)
    v = [inter(g, co), inter(g, an), inter(g, sv), inter(g, ref)]
    peor.append((th, v))
print("compuerta vs corral/anclaje/servo/robot por angulo (mm3):")
print([ (th, v) for th, v in peor if any(x > 0.5 for x in v)] or "sin choques de 0 a 170 grados")
for th in (-3, -6):
    print("theta", th, "compuerta^corral", inter(compuerta(th), co))
print("cubo^compuerta cerrada", inter(cubo, compuerta(0)))
cubo_lejos = cubo_ref(X_BOCA - 79.0)  # cubo asomado en la boca
print("compuerta cerrada con el cubo asomado 1 mm:", inter(cubo_lejos, compuerta(0)))
tot = co + an + ref + sv
for th in (0, 90, 150, 170):
    print("altura max con compuerta a", th, ":", round(compuerta(th).bounding_box()[5],1), " x max:", round(compuerta(th).bounding_box()[3],1))
bb = (co + an + compuerta(0) + sv + ref).bounding_box()
print("robot completo bbox:", [round(x,1) for x in bb])
