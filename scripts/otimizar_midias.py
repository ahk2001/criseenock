"""
Otimizador automático de imagens (WebP + miniaturas) e vídeos (H.264 MP4 leve)
para o site de casamento Cris & Enock.

Uso:
  python scripts/otimizar_midias.py
"""
import os
import glob
import subprocess
from PIL import Image, ImageOps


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


def optimize_video(src_path, dst_path, crf=26, max_width=1280):
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    tmp_path = dst_path + ".tmp.mp4"
    scale_filter = f"scale='min({max_width},iw)':-2"
    cmd = [
        "ffmpeg", "-y", "-i", src_path,
        "-vf", scale_filter,
        "-c:v", "libx264",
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
    # 1. Fotos do pré-wedding: WebP principal (1080px) + miniatura (480px)
    prewedding_jpgs = sorted(glob.glob("assets/images/prewedding/*.jpg"))
    for jpg in prewedding_jpgs:
        stem = os.path.splitext(os.path.basename(jpg))[0]
        full_webp = os.path.join("assets/images/prewedding", f"{stem}.webp")
        thumb_webp = os.path.join("assets/images/prewedding/thumbs", f"{stem}.webp")
        optimize_image(jpg, full_webp, max_dim=1080, quality=78)
        optimize_image(jpg, thumb_webp, max_dim=480, quality=74)

    # 2. Imagens PNG pesadas da página principal
    static_targets = [
        ("assets/images/imgherofinal.png", "assets/images/imgherofinal.webp", 1920, 82),
        ("assets/images/botanical_reference.png", "assets/images/botanical_reference.webp", 1600, 80),
        ("assets/images/8kimgconvitefinal.png", "assets/images/convite_preview.webp", 1600, 84),
    ]
    for src, dst, max_dim, q in static_targets:
        if os.path.exists(src):
            optimize_image(src, dst, max_dim=max_dim, quality=q)

    # 3. Vídeos otimizados para web (H.264, sem áudio, faststart)
    hero_src = "assets/videos/Couple_embracing_on_sandy_beach_20261014135300.mp4"
    if os.path.exists(hero_src):
        optimize_video(hero_src, "assets/videos/hero_intro.mp4", crf=24, max_width=1280)

    rsvp_src = "fotos/Video.mp4" if os.path.exists("fotos/Video.mp4") else "assets/videos/prewedding_rsvp.mp4"
    if os.path.exists(rsvp_src):
        optimize_video(rsvp_src, "assets/videos/prewedding_rsvp.mp4", crf=26, max_width=854)

    print("\nOtimização concluída com sucesso!")


if __name__ == "__main__":
    main()
