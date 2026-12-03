"""Utilidades compartidas de replicar-estilo: sonda, lectura de cuadros, audio, Whisper, modelos y colores."""
import json, os, subprocess, sys
import numpy as np

CACHE = os.environ.get("REPLICA_CACHE", os.path.expanduser("~/.cache/replica"))
SEG_MODEL = os.path.join(CACHE, "u2net_human_seg.onnx")
SEG_URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx"
SEG_MD5 = "c09ddc2e0104f800e3e1bb4652583d1f"


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def probe(path):
    j = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]).stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    num, den = (v["r_frame_rate"].split("/") if v else ("30", "1"))
    fps = float(num) / float(den)
    rot = 0
    for sd in (v or {}).get("side_data_list", []) or []:
        if "rotation" in sd: rot = int(sd["rotation"])
    w, h = (int(v["width"]), int(v["height"])) if v else (0, 0)
    if abs(rot) in (90, 270): w, h = h, w
    return {"width": w, "height": h, "fps": round(fps, 3), "duration": float(j["format"]["duration"]),
            "frames": int(round(float(j["format"]["duration"]) * fps)),
            "color_transfer": (v or {}).get("color_transfer", ""), "color_primaries": (v or {}).get("color_primaries", ""),
            "pix_fmt": (v or {}).get("pix_fmt", ""), "has_audio": a is not None,
            "audio_channels": int(a["channels"]) if a else 0}


def hdr_filter(meta, lut=None):
    """Prefijo ffmpeg HLG/PQ -> SDR. Con LUT (p. ej. iPhone ajustada) si se da; si no, zscale+mobius conservador."""
    if meta["color_transfer"] not in ("arib-std-b67", "smpte2084"): return ""
    if lut and os.path.exists(lut):
        return (f"scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=gbrp16le,lut3d={lut},"
                "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,")
    return ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=mobius:desat=0,"
            "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")


def frames(path, width, fps=None, gray=False, meta=None, start=None, dur=None):
    """Generador de cuadros (numpy) escalados a `width` (alto proporcional, par)."""
    meta = meta or probe(path)
    h = int(round(meta["height"] * width / meta["width"] / 2) * 2)
    vf = hdr_filter(meta) + f"scale={width}:{h}:flags=area"
    if fps: vf += f",fps={fps}"
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None: cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", path]
    if dur is not None: cmd += ["-t", f"{dur:.3f}"]
    pf, ch = ("gray", 1) if gray else ("rgb24", 3)
    cmd += ["-vf", vf, "-f", "rawvideo", "-pix_fmt", pf, "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n = width * h * ch
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n: break
            f = np.frombuffer(b, np.uint8).reshape(h, width, ch)
            yield f[..., 0] if gray else f
    finally:  # al cerrar el generador antes de tiempo (frame_at), matar ffmpeg: si no, quedan procesos vivos
        if p.poll() is None: p.kill()
        p.stdout.close(); p.wait()


def frame_at(path, t, width=None, meta=None):
    meta = meta or probe(path)
    width = width or meta["width"]
    g = frames(path, width, meta=meta, start=max(0, t), dur=0.2)
    try: return next(g, None)
    finally: g.close()


def audio(path, sr=48000, mono=True):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1" if mono else "2", "-ar", str(sr), "-f", "f32le", "-"]
    b = subprocess.run(cmd, capture_output=True).stdout
    x = np.frombuffer(b, np.float32)
    return x if mono else x.reshape(-1, 2)


def loudness(path):
    e = run(["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    out = {}
    try:
        s = e[e.rindex("Summary"):]
        for line in s.splitlines():
            line = line.strip()
            if line.startswith("I:"): out["lufs"] = float(line.split()[1])
            if line.startswith("LRA:"): out["lra"] = float(line.split()[1])
            if line.startswith("Peak:"): out["true_peak"] = float(line.split()[1])
    except ValueError:
        pass
    return out


def whisper_model_path():
    for c in [os.environ.get("REPLICA_WHISPER", ""), os.path.join(CACHE, "whisper")]:
        if c and os.path.exists(os.path.join(c, "model.bin")): return c
    return None


def transcribe(path, lang="es", prompt=None):
    """Palabras [[t0, t1, texto, prob]] con faster-whisper (modelo small CTranslate2; ver CLAUDE.md)."""
    mp = whisper_model_path()
    if not mp:
        print("aviso: sin modelo Whisper (REPLICA_WHISPER o ~/.cache/replica/whisper); sigo sin transcripción", file=sys.stderr)
        return []
    from faster_whisper import WhisperModel
    from scipy.signal import resample_poly
    x = audio(path, 48000)
    x16 = resample_poly(x, 1, 3).astype(np.float32)
    seg, _ = WhisperModel(mp, compute_type="int8").transcribe(x16, language=lang, word_timestamps=True,
                                                               initial_prompt=prompt, vad_filter=False)
    return [[round(w.start, 3), round(w.end, 3), w.word.strip(), round(w.probability, 3)] for s in seg for w in s.words]


def seg_model():
    if not os.path.exists(SEG_MODEL):
        os.makedirs(CACHE, exist_ok=True)
        r = run(["curl", "-sSL", "-o", SEG_MODEL, SEG_URL])
        if r.returncode: raise SystemExit("no pude descargar el modelo de segmentación: " + r.stderr[-300:])
    md5 = run(["md5sum", SEG_MODEL]).stdout.split()[0]
    if md5 != SEG_MD5: raise SystemExit(f"modelo de segmentación corrupto ({md5}); bórralo y reintenta")
    import onnxruntime as ort
    s = ort.InferenceSession(SEG_MODEL, providers=["CPUExecutionProvider"])
    return s, s.get_inputs()[0].name


def person_mask(sess_inp, rgb):
    """Máscara 0..1 de persona (u2net_human_seg) al tamaño de `rgb`."""
    import cv2
    sess, inp = sess_inp
    x = cv2.resize(rgb.astype(np.float32), (320, 320), interpolation=cv2.INTER_AREA) / 255.0
    x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    o = sess.run(None, {inp: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
    o = (o - o.min()) / (o.max() - o.min() + 1e-8)
    return cv2.resize(o, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_LINEAR)


def hexc(rgb):
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, round(v)))) for v in rgb)


def kmeans(px, k=4, iters=12, seed=0):
    """k-medias simple sobre píxeles RGB (N,3) -> (centros, proporciones), ordenados por proporción."""
    px = px.reshape(-1, 3).astype(np.float32)
    if len(px) > 20000: px = px[np.random.default_rng(seed).choice(len(px), 20000, replace=False)]
    k = min(k, len(px))
    c = px[np.random.default_rng(seed).choice(len(px), k, replace=False)]
    for _ in range(iters):
        lab = np.argmin(((px[:, None] - c[None]) ** 2).sum(-1), 1)
        c = np.array([px[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(k)])
    lab = np.argmin(((px[:, None] - c[None]) ** 2).sum(-1), 1)
    p = np.bincount(lab, minlength=k) / len(lab)
    o = np.argsort(-p)
    return c[o], p[o]


def save_json(obj, path):
    with open(path, "w") as f: json.dump(obj, f, ensure_ascii=False, indent=1, default=float)


def sheet(images, cols, out, cell_w=240, labels=None):
    """Hoja de contacto con etiquetas para revisión visual (Claude la lee con Read)."""
    from PIL import Image, ImageDraw
    if not images: return None
    ims = []
    for k, im in enumerate(images):
        im = Image.fromarray(im) if isinstance(im, np.ndarray) else im
        r = cell_w / im.width
        im = im.convert("RGB").resize((cell_w, max(1, int(im.height * r))))
        if labels:
            d = ImageDraw.Draw(im); d.rectangle([0, 0, cell_w, 18], fill=(0, 0, 0)); d.text((3, 3), str(labels[k])[:40], fill=(255, 230, 0))
        ims.append(im)
    ch = max(i.height for i in ims); rows = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (cols * cell_w, rows * ch), (40, 40, 40))
    for k, im in enumerate(ims): S.paste(im, ((k % cols) * cell_w, (k // cols) * ch))
    S.save(out, quality=88)
    return out


SEP_MODEL = os.path.join(CACHE, "Kim_Vocal_2.onnx")
SEP_URL = "https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/Kim_Vocal_2.onnx"
SEP_MD5 = "fa29b9d118ba4ad14a000254a60114b8"


def separar_voz(path, cache=True):
    """Separa voz / resto (efectos + música) con MDX-Net Kim_Vocal_2 (ONNX, CPU). Devuelve (voz, resto) estéreo 44.1 kHz.
    El resultado se guarda en ~/.cache/replica/sep/ para no repetir (tarda ~1x tiempo real)."""
    import hashlib, librosa
    st = os.stat(path)
    key = hashlib.md5(f"{os.path.abspath(path)}{st.st_size}{st.st_mtime}".encode()).hexdigest()[:16]
    cp = os.path.join(CACHE, "sep", key + ".npz")
    if cache and os.path.exists(cp):
        z = np.load(cp); return z["voz"], z["resto"]
    if not os.path.exists(SEP_MODEL):
        os.makedirs(CACHE, exist_ok=True)
        r = run(["curl", "-sSL", "-o", SEP_MODEL, SEP_URL])
        if r.returncode: raise SystemExit("no pude descargar el separador de voz: " + r.stderr[-300:])
    if run(["md5sum", SEP_MODEL]).stdout.split()[0] != SEP_MD5: raise SystemExit("separador de voz corrupto; bórralo y reintenta")
    import onnxruntime as ort
    sess = ort.InferenceSession(SEP_MODEL, providers=["CPUExecutionProvider"])
    SRs, NFFT, HOPs, DF, DT = 44100, 7680, 1024, 3072, 256
    x = audio(path, SRs, mono=False).T.copy()  # (2, n)
    n = x.shape[1]
    chunk = HOPs * (DT - 1); trim = NFFT // 2; gen = chunk - 2 * trim
    pad = gen - n % gen
    xp = np.concatenate([np.zeros((2, trim)), x, np.zeros((2, pad + trim))], 1).astype(np.float32)
    out = np.zeros_like(xp)
    for i in range(0, xp.shape[1] - chunk + 1, gen):
        seg = xp[:, i:i + chunk]
        S = librosa.stft(seg, n_fft=NFFT, hop_length=HOPs, window="hann", center=True, pad_mode="reflect")  # (2, 3841, 256)
        inp = np.stack([S[0].real, S[0].imag, S[1].real, S[1].imag])[:, :DF][None].astype(np.float32)
        o = sess.run(None, {"input": inp})[0][0]
        Z = np.zeros((2, NFFT // 2 + 1, S.shape[2]), np.complex64)
        Z[0, :DF] = o[0] + 1j * o[1]; Z[1, :DF] = o[2] + 1j * o[3]
        y = librosa.istft(Z, n_fft=NFFT, hop_length=HOPs, window="hann", center=True, length=chunk)
        out[:, i + trim:i + chunk - trim] = y[:, trim:chunk - trim]
    voz = out[:, trim:trim + n] * 1.009  # compensación del modelo (UVR)
    resto = x - voz
    if cache:
        os.makedirs(os.path.dirname(cp), exist_ok=True); np.savez_compressed(cp, voz=voz.astype(np.float32), resto=resto.astype(np.float32))
    return voz, resto
