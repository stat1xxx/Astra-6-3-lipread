"""Render the ASTRA lip-reconstruction video.
usage: python3 render.py CLIP START_SEC OUT.mp4 [--swap] [--boxes JSON]
 - tracks the two largest faces (Haar + smoothing), left face = A (Obama) unless --swap
 - steps the page frame by frame and encodes 1920x1080 @30fps
"""
import sys, json, os, shutil, subprocess, asyncio, argparse
import cv2, numpy as np

# Haar cascades: bundled with opencv-python; override with ASTRA_CASCADES=/path/to/cascades/
CASC = os.environ.get("ASTRA_CASCADES") or getattr(getattr(cv2, "data", None), "haarcascades", "")

ap = argparse.ArgumentParser()
ap.add_argument("clip"); ap.add_argument("start", type=float); ap.add_argument("out")
ap.add_argument("--swap", action="store_true")
ap.add_argument("--boxes", default=None, help='fixed boxes JSON {"A":{x,y,w,h},"B":{...}} in stage px')
ap.add_argument("--trackfile", default=None)
ap.add_argument("--dry", action="store_true")
ap.add_argument("--total", type=float, default=17.5)
ap.add_argument("--page", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html"))
a = ap.parse_args()

FPS, TOTAL = 30, a.total
N = int(round(TOTAL * FPS))
W, H = 1150, 1080

cap = cv2.VideoCapture(a.clip)
vw, vh = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
sc = max(W / vw, H / vh); offX = (W - vw * sc) / 2; offY = (H - vh * sc) / 2
def to_stage(x, y, w, h):
    return dict(x=x * sc + offX, y=y * sc + offY, w=w * sc, h=h * sc)

track = []
if a.trackfile:
    track = json.load(open(a.trackfile))
elif a.boxes:
    fixed = json.loads(a.boxes)
    track = [dict(t=i / FPS, A=fixed["A"], B=fixed["B"]) for i in range(N)]
else:
    casc = cv2.CascadeClassifier(CASC + "haarcascade_frontalface_default.xml")
    prof = cv2.CascadeClassifier(CASC + "haarcascade_profileface.xml")
    last = None
    raw = []
    for i in range(N):
        cap.set(cv2.CAP_PROP_POS_MSEC, (a.start + i / FPS) * 1000)
        ok, fr = cap.read()
        faces = []
        if ok:
            g = cv2.equalizeHist(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
            mn = int(min(vw, vh) * 0.08)
            for c in (casc, prof):
                f = c.detectMultiScale(g, 1.1, 5, minSize=(mn, mn))
                faces += [tuple(map(int, b)) for b in f]
            gf = cv2.flip(g, 1)  # other profile direction
            for (x, y, w, h) in prof.detectMultiScale(gf, 1.1, 5, minSize=(mn, mn)):
                faces.append((int(vw - x - w), int(y), int(w), int(h)))
        # dedupe overlapping, keep 2 largest
        faces.sort(key=lambda b: -b[2] * b[3]); keep = []
        for b in faces:
            cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
            if all(abs(cx - (k[0] + k[2] / 2)) > k[2] * 0.5 for k in keep):
                keep.append(b)
            if len(keep) == 2: break
        raw.append(keep)
    # assign left/right with gating, fill gaps, smooth
    def expand(b):
        x, y, w, h = b; return (x - w * 0.08, y - h * 0.08, w * 1.16, h * 1.28)
    def ctr(b): return (b[0] + b[2] / 2, b[1] + b[3] / 2)
    raw = [[b for b in keep if ctr(b)[1] < vh * 0.6] for keep in raw]
    L, R = [], []
    lastL = lastR = None
    for keep in raw:
        if lastL is None:
            if len(keep) == 2:
                l, r = sorted(keep, key=lambda b: b[0]); lastL, lastR = expand(l), expand(r)
        else:
            for d in keep:
                e = expand(d); c = ctr(e)
                dl = np.hypot(c[0] - ctr(lastL)[0], c[1] - ctr(lastL)[1])
                dr = np.hypot(c[0] - ctr(lastR)[0], c[1] - ctr(lastR)[1])
                tgt = lastL if dl < dr else lastR
                dist = min(dl, dr); ar = (e[2] * e[3]) / (tgt[2] * tgt[3])
                if dist < tgt[2] * 0.35 and 0.6 < ar < 1.6:
                    if dl < dr: lastL = e
                    else: lastR = e
        L.append(lastL); R.append(lastR)
    first = next((i for i, v in enumerate(L) if v), None)
    if first is None:
        sys.exit("No two faces found — pass --boxes manually")
    for i in range(first): L[i], R[i] = L[first], R[first]
    def smooth(seq, k=0.18):
        out, s = [], np.array(seq[0], float)
        for v in seq: s = s + k * (np.array(v, float) - s); out.append(s.copy())
        return out
    L, R = smooth(L), smooth(R)
    for i in range(N):
        A, B = to_stage(*L[i]), to_stage(*R[i])
        if a.swap: A, B = B, A
        track.append(dict(t=i / FPS, A=A, B=B))
    print(f"tracked: faces found in {sum(1 for k in raw if len(k)==2)}/{N} frames")

if a.dry:
    json.dump(track, open("/tmp/track.json","w")); sys.exit("dry")
frames = os.path.join(os.path.dirname(os.path.abspath(a.out)) or ".", "_frames")
shutil.rmtree(frames, ignore_errors=True); os.makedirs(frames)

async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1920, "height": 1080})
        await pg.goto("file://" + a.page + "?render=1")
        await pg.evaluate("(src)=>new Promise(r=>{const v=document.getElementById('vid');v.onloadeddata=()=>{document.getElementById('noclip').style.display='none';r()};v.src=src;})", "file://" + os.path.abspath(a.clip))
        await pg.evaluate("([tr,s])=>{window.TRACK=tr;window.setClipStart(s);}", [track, a.start])
        for i in range(N):
            await pg.evaluate("t=>window.renderAt(t)", i / FPS)
            await pg.screenshot(path=f"{frames}/{i:05d}.jpg", type="jpeg", quality=92)
        await b.close()
asyncio.run(main())

subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", f"{frames}/%05d.jpg",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", a.out], check=True)
print("done", a.out)
