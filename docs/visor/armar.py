import base64, sys, subprocess
glb = sys.argv[1]; out = sys.argv[2]
subprocess.run(["npx", "esbuild", "main.js", "--bundle", "--minify", "--format=iife", "--outfile=bundle.js", "--log-level=warning"], check=True)
js = open("bundle.js").read().replace("</script", "<\\/script")
b64 = base64.b64encode(open(glb, "rb").read()).decode()
html = open("plantilla.html").read().replace("__GLB__", b64).replace("__JS__", js)
open(out, "w").write(html)
print(out, len(html) // 1024, "kB")
