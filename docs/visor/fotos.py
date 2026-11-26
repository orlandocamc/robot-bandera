import asyncio, sys, os
from playwright.async_api import async_playwright
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
TOMAS = [  # nombre, vista, compuerta, tapa transparente, ancho, alto
    ("robot_tres_cuartos", "tres_cuartos", 0, False, 1600, 1000),
    ("robot_compuerta_abierta", "tres_cuartos", 150, False, 1600, 1000),
    ("robot_lateral", "lateral", 0, False, 1600, 900),
    ("robot_arriba", "arriba", 0, False, 1400, 1100),
    ("robot_electronica", "tres_cuartos", 0, True, 1600, 1000),
    ("robot_atras", "atras", 0, False, 1600, 1000),
    ("robot_detalle_corral", "detalle", 0, False, 1600, 1000),
]
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome",
                                    args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = await b.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)
        pg.on("console", lambda m: print("console:", m.text) if m.type in ("error", "warning") else None)
        await pg.goto("file://" + os.path.abspath("visor.html") + "?render", wait_until="load")
        await pg.wait_for_function("window.__listo === true", timeout=120000)
        for nombre, vista, comp, transp, w, h in TOMAS:
            if len(sys.argv) > 2 and nombre not in sys.argv[2:]: continue
            await pg.set_viewport_size({"width": w, "height": h})
            await pg.evaluate(f"robot.tam({w},{h}); robot.vista('{vista}'); robot.compuerta({comp}); robot.tapa({'true' if transp else 'false'}); robot.render()")
            await pg.wait_for_timeout(300)
            await pg.screenshot(path=f"{OUT}/{nombre}.png")
            print("ok", nombre)
        await b.close()
asyncio.run(main())
