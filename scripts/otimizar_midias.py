"""
Otimizador automático de imagens (WebP + miniaturas), frames do envelope
e vídeos (H.264 Main Profile leve) para o site de casamento Cris & Enock.

Uso:
  python scripts/otimizar_midias.py
"""
import os
import glob
import subprocess
from PIL import Image, ImageOps, ImageChops


def optimize_image(src_path, dst_path, max_dim=1200, quality=78):
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with Image.open(src_path) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "P"):
            has_alpha = im.mode == "RGBA" or "transparency" in im.info
            im = im.convert("RGBA" if has_alpha else "RGB")
        elif im.mode != "RGB":
            im = im.convert("RGB")
        im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        im.save(dst_path, "WEBP", quality=quality, method=6)
    orig_kb = os.path.getsize(src_path) / 1024
    new_kb = os.path.getsize(dst_path) / 1024
    reduction = (1 - new_kb / orig_kb) * 100 if orig_kb > 0 else 0
    print(f"[IMG] {os.path.basename(src_path)} ({orig_kb:.0f} KB) -> {os.path.relpath(dst_path)} ({new_kb:.0f} KB, -{reduction:.1f}%)")


def optimize_botanical_preblended(src_path, dst_path, max_dim=1280, quality=78):
    """Pré-aplica multiply sobre #FAF6EE com opacidade 0.82 para eliminar mix-blend-mode na GPU."""
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    with Image.open(src_path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        bg = Image.new("RGB", im.size, (250, 246, 238))  # #FAF6EE
        multiplied = ImageChops.multiply(im, bg)
        blended = Image.blend(bg, multiplied, 0.82)
        blended.save(dst_path, "WEBP", quality=quality, method=6)
    orig_kb = os.path.getsize(src_path) / 1024
    new_kb = os.path.getsize(dst_path) / 1024
    print(f"[BOT] {os.path.basename(src_path)} ({orig_kb:.0f} KB) -> {os.path.relpath(dst_path)} ({new_kb:.0f} KB, pré-mesclado sem mix-blend-mode)")


def optimize_envelope_frames(src_dir="assets/envelope-frames", dst_dir="assets/envelope-frames-webp", step=3, max_w=960, quality=76):
    os.makedirs(dst_dir, exist_ok=True)
    indices = list(range(1, 201, step))
    if 200 not in indices:
        indices.append(200)
    total_src = 0
    total_dst = 0
    for idx in indices:
        src = os.path.join(src_dir, f"ezgif-frame-{idx:03d}.jpg")
        dst = os.path.join(dst_dir, f"frame-{idx:03d}.webp")
        if not os.path.exists(src):
            continue
        total_src += os.path.getsize(src)
        with Image.open(src) as im:
            im = im.convert("RGB")
            w, h = im.size
            if w > max_w:
                new_h = round(h * (max_w / w))
                im = im.resize((max_w, new_h), Image.Resampling.LANCZOS)
            im.save(dst, "WEBP", quality=quality, method=5)
        total_dst += os.path.getsize(dst)
    full_200_mb = sum(os.path.getsize(p) for p in glob.glob(os.path.join(src_dir, "*.jpg"))) / (1024 * 1024)
    print(f"[ENV] 200 frames JPG ({full_200_mb:.2f} MB) -> {len(indices)} frames WebP 960px ({total_dst/(1024*1024):.2f} MB, -{(1 - total_dst/(full_200_mb*1024*1024))*100:.1f}%)")


def optimize_video(src_path, dst_path, crf=27, max_width=720):
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    tmp_path = dst_path + ".tmp.mp4"
    scale_filter = f"scale='min({max_width},iw)':-2"
    cmd = [
        "ffmpeg", "-y", "-i", src_path,
        "-vf", scale_filter,
        "-c:v", "libx264",
        "-profile:v", "main",
        "-level:v", "3.1",
        "-preset", "slow",
        "-crf", str(crf),
        "-pix_fmt", "yuv420p",
        "-an",
        "-movflags", "+faststart",
        tmp_path
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise RuntimeError(f"ffmpeg falhou para {src_path}: {res.stderr.decode(errors='ignore')[-400:]}")
    os.replace(tmp_path, dst_path)
    orig_mb = os.path.getsize(src_path) / (1024 * 1024)
    new_mb = os.path.getsize(dst_path) / (1024 * 1024)
    reduction = (1 - new_mb / orig_mb) * 100 if orig_mb > 0 else 0
    print(f"[VID] {os.path.basename(src_path)} ({orig_mb:.2f} MB) -> {os.path.relpath(dst_path)} ({new_mb:.2f} MB, -{reduction:.1f}%)")


def main():
    # 1. Fotos do pré-wedding (se houver .jpg novos)
    prewedding_jpgs = sorted(glob.glob("assets/images/prewedding/*.jpg"))
    for jpg in prewedding_jpgs:
        stem = os.path.splitext(os.path.basename(jpg))[0]
        optimize_image(jpg, os.path.join("assets/images/prewedding", f"{stem}.webp"), max_dim=1080, quality=78)
        optimize_image(jpg, os.path.join("assets/images/prewedding/thumbs", f"{stem}.webp"), max_dim=480, quality=74)

    # 2. Imagens estáticas da página principal
    if os.path.exists("assets/images/imgherofinal.png"):
        optimize_image("assets/images/imgherofinal.png", "assets/images/imgherofinal.webp", max_dim=1600, quality=80)
    if os.path.exists("assets/images/botanical_reference.png"):
        optimize_botanical_preblended("assets/images/botanical_reference.png", "assets/images/botanical_reference.webp", max_dim=1280, quality=78)
    if os.path.exists("assets/images/8kimgconvitefinal.png"):
        optimize_image("assets/images/8kimgconvitefinal.png", "assets/images/convite_preview.webp", max_dim=1400, quality=82)

    # 3. Frames leves do envelope (68 frames WebP 960px em vez de 200 JPG 1080p)
    if os.path.exists("assets/envelope-frames"):
        optimize_envelope_frames()

    # 4. Vídeos H.264 Main Profile 3.1 (decodificação por hardware universal e ultra-leve)
    hero_src = "assets/videos/Couple_embracing_on_sandy_beach_20261014135300.mp4"
    if os.path.exists(hero_src):
        optimize_video(hero_src, "assets/videos/hero_intro.mp4", crf=25, max_width=1280)

    rsvp_src = "fotos/Video.mp4" if os.path.exists("fotos/Video.mp4") else "assets/videos/prewedding_rsvp.mp4"
    if os.path.exists(rsvp_src):
        optimize_video(rsvp_src, "assets/videos/prewedding_rsvp.mp4", crf=28, max_width=720)

    print("\nOtimização completa concluída com sucesso!")


if __name__ == "__main__":
    main()
