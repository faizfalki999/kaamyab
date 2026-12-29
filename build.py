"""Makes the one-file installer: python build.py. Needs parts/python.zip, parts/llama.zip and parts/pypdf*.whl."""
import hashlib, shutil, subprocess, sys, zipfile
from pathlib import Path
R = Path(__file__).resolve().parent; A, P, B, O = R / "app", R / "parts", R / "build", R / "Kaamyab Setup.exe"
CSC = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
def csc(*a):
    r = subprocess.run([CSC, "/nologo", "/platform:x64", "/optimize+", "/target:winexe", *map(str, a)], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout)
if B.exists(): shutil.rmtree(B)
D = B / "app"; (D / "window").mkdir(parents=True)
for f in "main.py brain.py cv.py market.py person.py profiles.py reply.py style.py tips.py trades.py index.html app.js font.woff2 icon.ico logo.svg".split(): shutil.copy(A / f, D)
shutil.copytree(A / "skills", D / "skills")
for f in (A / "window").iterdir(): shutil.copy(f, D / "window")
with zipfile.ZipFile(P / "python.zip") as z: z.extractall(D / "python")
(D / "python" / "python312._pth").write_text("python312.zip\n.\n..\n..\\lib\n")
with zipfile.ZipFile(next(P.glob("pypdf*.whl"))) as z: z.extractall(D / "lib")
with zipfile.ZipFile(P / "llama.zip") as z:
    for n in z.namelist():
        # the server, the libraries it loads, and the licences. The other tools stay out.
        if n.endswith(".dll") and not any(t in n for t in ("rpc", "bench", "cli-impl", "completion", "quantize", "perplexity", "fit-params", "tts")) or n == "llama-server.exe" or "LICENSE" in n: z.extract(n, D / "engine")
# Microsoft's runtime files must sit beside the engine, because a new Windows may not have them.
for f in ("vcruntime140.dll", "vcruntime140_1.dll"): shutil.copy(D / "python" / f, D / "engine")
shutil.copy(r"C:\Windows\System32\msvcp140.dll", D / "engine")
shutil.copy(R / "LICENSES.txt", D); (D / "kaamyab.id").write_text("Kaamyab 1.0")
W = A / "window"
csc(f"/win32icon:{A/'icon.ico'}", f"/r:{W/'Microsoft.Web.WebView2.Core.dll'}", f"/r:{W/'Microsoft.Web.WebView2.WinForms.dll'}", "/r:System.Web.Extensions.dll", f"/out:{D/'Kaamyab.exe'}", A / "Kaamyab.cs")
with zipfile.ZipFile(B / "app.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in sorted(D.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts: z.write(f, f.relative_to(D))
csc(f"/win32icon:{A/'icon.ico'}", f"/resource:{B/'app.zip'},app.zip", "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll", "/r:Microsoft.CSharp.dll", f"/out:{O}", R / "Setup.cs")
print(O.name, round(O.stat().st_size / 1e6, 1), "MB", hashlib.sha256(O.read_bytes()).hexdigest())
