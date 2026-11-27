import asyncio, os, sys
from playwright.async_api import async_playwright
from PIL import Image
OUT = "/tmp/armado"; os.makedirs(OUT, exist_ok=True)
TAMS = {"pc": (1440, 900, 1), "cel": (390, 760, 2)}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome",
                                    args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        for nom, (w, h, dpr) in TAMS.items():
            if len(sys.argv) > 1 and nom not in sys.argv[1:]: continue
            pg = await b.new_page(viewport={"width": w, "height": h}, device_scale_factor=dpr)
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") else None)
            await pg.goto("file://" + os.path.abspath("index.html"), wait_until="load")
            await pg.wait_for_function("window.__listo === true", timeout=120000)
            await pg.click("#b-armar"); await pg.wait_for_timeout(400)
            n = await pg.evaluate("robot.pasos")
            for k in range(n):
                await pg.evaluate(f"robot.armar({k})"); await pg.wait_for_timeout(350)
                await pg.screenshot(path=f"{OUT}/{nom}_{k+1:02d}.png")
            # un cuadro a media animacion del paso 5 y del 7
            for k, t in ((4, 1.2), (6, 0.8)):
                await pg.evaluate(f"robot.armar({k}, {t})"); await pg.wait_for_timeout(300)
                await pg.screenshot(path=f"{OUT}/{nom}_{k+1:02d}_medio.png")
            # salir y volver a la vista normal
            await pg.click("#a-salir"); await pg.wait_for_timeout(1500)
            await pg.screenshot(path=f"{OUT}/{nom}_salir.png")
            print(nom, "pasos", n, "errores:", errs)
            await pg.close()
        await b.close()
    # hojas de contacto
    for nom in TAMS:
        fs = sorted(f for f in os.listdir(OUT) if f.startswith(nom + "_"))
        if not fs: continue
        ims = [Image.open(f"{OUT}/{f}").convert("RGB") for f in fs]
        tw = 480 if nom == "pc" else 240
        ims = [im.resize((tw, int(im.height * tw / im.width))) for im in ims]
        cols = 4 if nom == "pc" else 7
        th = max(im.height for im in ims); rows = (len(ims) + cols - 1) // cols
        hoja = Image.new("RGB", (cols * tw, rows * th), "white")
        for i, im in enumerate(ims): hoja.paste(im, ((i % cols) * tw, (i // cols) * th))
        hoja.save(f"/tmp/hoja_{nom}.jpg", quality=80); print("hoja", nom, fs)
asyncio.run(main())
