"""
CloudSegNet — Segmentación de nubes en imágenes fisheye
========================================================
Uso:
    python3 cloud_segmentation_final.py <carpeta_de_imagenes> [carpeta_de_salida]

Ejemplos:
    python3 cloud_segmentation_final.py /ruta/imagenes
    python3 cloud_segmentation_final.py /ruta/imagenes /ruta/resultados

Salidas:
    - tabla_cobertura.csv          : tabla ordenada por fecha/hora con cobertura en octas
    - tabla_cobertura.png          : tabla visual ordenada por fecha/hora
    - segmentacion_grid_NNN.png    : grids de hasta 16 imágenes (orig + máscara)
    - cobertura_temporal_NNN.png   : barras de cobertura (octas) de hasta 16 imágenes

Requisitos:
    pip install numpy pillow matplotlib scikit-image
"""

import sys
import os
import re
import math
import csv
import warnings
from datetime import datetime

import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from skimage import morphology, filters

warnings.filterwarnings('ignore')


# ══════════════════════════════════════════════════════════════════════════════
# CONFIGURACIÓN
# ══════════════════════════════════════════════════════════════════════════════
IMG_SIZE      = (300, 300)   # tamaño interno de procesamiento (igual que CloudSegNet)
BATCH_SIZE    = 16           # imágenes por figura de grid y barra
EXTENSIONS    = ('.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif')

# Colores de la UI (tema oscuro)
BG_DARK   = '#0d1117'
BG_MID    = '#161b22'
BG_BORDER = '#30363d'
FG_TEXT   = '#c9d1d9'
FG_DIM    = '#8b949e'

SKY_COLOR   = [20,  60, 160]   # azul para región de cielo
CLOUD_COLOR = [240, 248, 255]  # blanco-azulado para nubes

# Escala de octas (meteorología): 0 = cielo despejado, 8 = cielo totalmente cubierto
OCTAS_INFO = {
    0: ('☀️', 'Cielo despejado'),
    1: ('🌤', 'Poco nuboso / Casi despejado'),
    2: ('🌤', 'Poco nuboso'),
    3: ('⛅', 'Nubes dispersas'),
    4: ('⛅', 'Medio nublado / Nubes y claros'),
    5: ('🌥', 'Bastante nublado'),
    6: ('🌥', 'Muy nublado'),
    7: ('☁️', 'Casi cubierto'),
    8: ('☁️', 'Totalmente cubierto / Cielo cerrado'),
}

OCTAS_COLORS = {
    0: '#ffd700',
    1: '#ffe066',
    2: '#87ceeb',
    3: '#6fb8dc',
    4: '#4a9eed',
    5: '#6a7fa8',
    6: '#5c6e94',
    7: '#4a5570',
    8: '#2f3648',
}


def pct_to_octas(pct: float) -> int:
    """
    Convierte un porcentaje de cobertura de nubes (0-100) a la escala de octas (0-8),
    según la fórmula estándar: octas = round(porcentaje / 12.5), acotado entre 0 y 8.
    """
    octas = round(pct / 12.5)
    return max(0, min(8, octas))


# ══════════════════════════════════════════════════════════════════════════════
# FUNCIONES AUXILIARES
# ══════════════════════════════════════════════════════════════════════════════

def parse_datetime_from_filename(fname: str):
    """
    Extrae fecha y hora del nombre de archivo.
    Soporta formatos:
      foto_DD-MM-YYYY_time_HH-MM-SS[_TAG].jpg
      YYYY-MM-DD_HH-MM-SS.jpg
      img_DD_MM_YYYY_HH_MM.jpg
      y cualquier combinación con dígitos DD-MM-YYYY o YYYY-MM-DD.
    Devuelve (datetime_obj, label_str) o (None, fname) si no se puede parsear.
    """
    base = os.path.splitext(fname)[0]

    # Patrón principal: DD-MM-YYYY_time_HH-MM-SS  (formato del ejemplo)
    m = re.search(r'(\d{2})[_\-](\d{2})[_\-](\d{4})[_\-](?:time[_\-])?(\d{2})[_\-](\d{2})(?:[_\-](\d{2}))?', base, re.IGNORECASE)
    if m:
        d, mo, y, h, mi = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
        s = m.group(6) or '00'
        try:
            dt = datetime(int(y), int(mo), int(d), int(h), int(mi), int(s))
            label = dt.strftime('%d/%m/%Y  %H:%M')
            return dt, label
        except ValueError:
            pass

    # Patrón alternativo: YYYY-MM-DD_HH-MM-SS
    m = re.search(r'(\d{4})[_\-](\d{2})[_\-](\d{2})[_\-](\d{2})[_\-](\d{2})(?:[_\-](\d{2}))?', base)
    if m:
        y, mo, d, h, mi = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
        s = m.group(6) or '00'
        try:
            dt = datetime(int(y), int(mo), int(d), int(h), int(mi), int(s))
            label = dt.strftime('%d/%m/%Y  %H:%M')
            return dt, label
        except ValueError:
            pass

    # Sin fecha reconocible: ordenar alfabéticamente
    return None, base


def fisheye_mask(h: int, w: int) -> np.ndarray:
    """Máscara booleana circular para lente fisheye (ojo de pez)."""
    cx, cy = w // 2, h // 2
    r = min(cx, cy) - 8
    Y, X = np.ogrid[:h, :w]
    return (X - cx) ** 2 + (Y - cy) ** 2 <= r ** 2


def segment_image(fpath: str) -> dict:
    """
    Segmenta nubes en una imagen fisheye usando el método R/(R+B) de SWIMSEG/CloudSegNet.

    Pipeline:
      1. Redimensionar a IMG_SIZE
      2. Generar máscara circular fisheye
      3. Calcular ratio R/(R+B) píxel a píxel
      4. Umbral de Otsu adaptativo dentro del círculo fisheye
      5. Limpieza morfológica (remove small objects + binary closing)
      6. Calcular % de cobertura dentro del círculo

    Returns dict con imagen, máscara, porcentaje y metadatos.
    """
    fname = os.path.basename(fpath)
    img_pil = Image.open(fpath).convert('RGB').resize(IMG_SIZE, Image.LANCZOS)
    img = np.array(img_pil)

    mask_fe = fisheye_mask(IMG_SIZE[0], IMG_SIZE[1])

    R = img[:, :, 0].astype(np.float32)
    B = img[:, :, 2].astype(np.float32)

    # Ratio rojo-azul: nubes blancas tienen R≈B (ratio≈0.5), cielo azul tiene ratio bajo
    rb = R / (R + B + 1e-6)

    # Umbral de Otsu adaptativo solo en la región circular
    thresh = filters.threshold_otsu(rb[mask_fe])
    cloud_mask = (rb > thresh) & mask_fe

    # Limpieza: eliminar objetos pequeños y cerrar huecos
    cloud_mask = morphology.remove_small_objects(cloud_mask, min_size=150)
    cloud_mask = morphology.binary_closing(cloud_mask, morphology.disk(3))

    pct   = 100.0 * cloud_mask.sum() / mask_fe.sum() if mask_fe.sum() > 0 else 0.0
    octas = pct_to_octas(pct)

    # Clasificación cualitativa según octas
    sky_icon, sky_type = OCTAS_INFO[octas]

    dt, label = parse_datetime_from_filename(fname)

    return {
        'fpath':      fpath,
        'fname':      fname,
        'img':        img,
        'cloud_mask': cloud_mask,
        'fisheye':    mask_fe,
        'rb':         rb,
        'pct':        pct,
        'octas':      octas,
        'sky_type':   sky_type,
        'sky_icon':   sky_icon,
        'datetime':   dt,
        'label':      label,
    }


def build_overlay(r: dict) -> np.ndarray:
    """Imagen original con nubes en blanco y cielo en azul."""
    ov = r['img'].copy()
    ov[~r['fisheye']] = [0, 0, 0]
    sky_px = r['fisheye'] & ~r['cloud_mask']
    cloud_px = r['cloud_mask']
    ov[sky_px]   = (0.3 * ov[sky_px]   + 0.7 * np.array(SKY_COLOR)).astype(np.uint8)
    ov[cloud_px] = (0.25 * ov[cloud_px] + 0.75 * np.array(CLOUD_COLOR)).astype(np.uint8)
    return ov


def octas_color(octas: int) -> str:
    """Color de la barra según cobertura en octas (0-8)."""
    return OCTAS_COLORS.get(int(round(octas)), '#556070')


# ══════════════════════════════════════════════════════════════════════════════
# GENERACIÓN DE FIGURAS
# ══════════════════════════════════════════════════════════════════════════════

def save_segmentation_grid(batch: list, batch_idx: int, out_dir: str):
    """
    Grid de hasta 16 imágenes: fila superior = original, fila inferior = segmentación.
    """
    n    = len(batch)
    cols = min(n, 8)
    rows = 2 * math.ceil(n / cols)  # 2 filas por cada fila de imágenes

    fig, axes = plt.subplots(rows, cols, figsize=(cols * 3.0, rows * 2.8))
    fig.patch.set_facecolor(BG_DARK)

    # Asegurar que axes sea siempre 2D
    if rows == 1 and cols == 1:
        axes = np.array([[axes, axes]])
    elif rows == 1:
        axes = np.array([axes, axes])
    elif cols == 1:
        axes = axes.reshape(-1, 1)

    # Apagar todos los ejes primero
    for ax in axes.flat:
        ax.set_facecolor(BG_DARK)
        ax.axis('off')

    for idx, r in enumerate(batch):
        img_row = (idx // cols) * 2
        col     = idx % cols

        # Original
        axes[img_row, col].imshow(r['img'])
        axes[img_row, col].set_title(
            r['label'],
            color=FG_DIM, fontsize=6.5, pad=3, fontfamily='monospace'
        )
        axes[img_row, col].axis('off')

        # Segmentación
        axes[img_row + 1, col].imshow(build_overlay(r))
        axes[img_row + 1, col].set_title(
            f"{r['octas']}/8 octas  {r['sky_icon']} {r['sky_type']}",
            color=octas_color(r['octas']), fontsize=6.5, pad=3
        )
        axes[img_row + 1, col].axis('off')

    suffix = f"_{batch_idx:02d}" if batch_idx > 1 else ""
    title  = f"CloudSegNet — Segmentación de nubes (grupo {batch_idx})"
    fig.suptitle(title, color='white', fontsize=11, fontweight='bold', y=1.01)
    plt.tight_layout(pad=0.4, h_pad=0.3, w_pad=0.3)

    out_path = os.path.join(out_dir, f"segmentacion_grid{suffix}.png")
    plt.savefig(out_path, dpi=130, bbox_inches='tight', facecolor=BG_DARK)
    plt.close()
    print(f"  → {os.path.basename(out_path)}")


def save_temporal_chart(batch: list, batch_idx: int, out_dir: str):
    """
    Gráfico de barras de cobertura de nubes para hasta 16 imágenes.
    """
    labels = [r['label'] for r in batch]
    octas  = [r['octas'] for r in batch]
    colors = [octas_color(o) for o in octas]
    n      = len(batch)

    fig, ax = plt.subplots(figsize=(max(10, n * 1.1), 5))
    fig.patch.set_facecolor(BG_DARK)
    ax.set_facecolor(BG_MID)

    bars = ax.bar(range(n), octas, color=colors, edgecolor=BG_BORDER,
                  linewidth=0.8, zorder=3, width=0.65)
    ax.grid(axis='y', color=BG_BORDER, linewidth=0.5, zorder=0)

    # Líneas de referencia en cada valor de octa (0 a 8)
    for octa_val in range(9):
        ax.axhline(octa_val, color=BG_BORDER, ls='--', lw=0.6, alpha=0.4, zorder=2)

    # Etiquetas encima de cada barra
    for bar, o in zip(bars, octas):
        ax.text(bar.get_x() + bar.get_width() / 2, o + 0.15,
                f'{o}/8', ha='center', va='bottom',
                fontsize=7, color='white', fontweight='bold')

    ax.set_xticks(range(n))
    ax.set_xticklabels(labels, fontsize=7, color=FG_DIM, rotation=40, ha='right')
    ax.set_ylabel("Cobertura de nubes (octas)", color=FG_TEXT, fontsize=10)
    ax.set_yticks(range(0, 9))
    ax.set_ylim(0, 9)
    ax.set_title(
        f"Cobertura de nubes — grupo {batch_idx}  "
        f"(promedio: {np.mean(octas):.1f}/8 octas)",
        color='white', fontsize=11, pad=8
    )
    for spine in ax.spines.values():
        spine.set_color(BG_BORDER)
    ax.tick_params(colors=FG_DIM)

    suffix   = f"_{batch_idx:02d}" if batch_idx > 1 else ""
    out_path = os.path.join(out_dir, f"cobertura_temporal{suffix}.png")
    plt.tight_layout()
    plt.savefig(out_path, dpi=130, bbox_inches='tight', facecolor=BG_DARK)
    plt.close()
    print(f"  → {os.path.basename(out_path)}")


def save_csv_table(results: list, out_dir: str):
    """Tabla CSV ordenada por fecha/hora."""
    out_path = os.path.join(out_dir, "tabla_cobertura.csv")
    with open(out_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Fecha', 'Hora', 'Archivo', 'Cobertura (octas)', 'Cobertura (%)', 'Clasificación'])
        for r in results:
            if r['datetime']:
                fecha = r['datetime'].strftime('%d/%m/%Y')
                hora  = r['datetime'].strftime('%H:%M:%S')
            else:
                fecha = '—'
                hora  = '—'
            w.writerow([fecha, hora, r['fname'], r['octas'], f"{r['pct']:.2f}", r['sky_type']])
    print(f"  → {os.path.basename(out_path)}")
    return out_path


def save_png_table(results: list, out_dir: str):
    """Tabla visual PNG ordenada por fecha/hora."""
    n      = len(results)
    fig_h  = max(3.5, 0.38 * n + 1.5)
    fig, ax = plt.subplots(figsize=(11, fig_h))
    fig.patch.set_facecolor(BG_DARK)
    ax.set_facecolor(BG_DARK)
    ax.axis('off')

    col_labels = ['#', 'Fecha', 'Hora', 'Archivo', 'Octas', 'Clasificación']
    col_w      = [0.04, 0.11, 0.08, 0.38, 0.10, 0.20]
    header_y   = 0.97
    row_h      = (header_y - 0.04) / (n + 1)

    # Encabezado
    x = 0.01
    for lbl, w in zip(col_labels, col_w):
        ax.text(x, header_y, lbl, transform=ax.transAxes,
                color='white', fontsize=8.5, fontweight='bold', va='top')
        x += w

    # Línea bajo encabezado
    line_y = header_y - row_h * 0.6
    ax.plot([0, 1], [line_y, line_y], color='#58a6ff',
            linewidth=1.2, transform=ax.transAxes, clip_on=False)

    # Filas
    for i, r in enumerate(results):
        y = header_y - row_h * (i + 1.2)
        bg_col = BG_MID if i % 2 == 0 else BG_DARK

        # Fondo alternado
        rect = plt.Rectangle((0, y - row_h * 0.35), 1, row_h * 0.95,
                              transform=ax.transAxes, color=bg_col, zorder=0)
        ax.add_patch(rect)

        if r['datetime']:
            fecha = r['datetime'].strftime('%d/%m/%Y')
            hora  = r['datetime'].strftime('%H:%M:%S')
        else:
            fecha = '—'
            hora  = '—'

        bar_color = octas_color(r['octas'])
        row_data = [
            (f"{i+1:02d}",            'white'),
            (fecha,                    FG_TEXT),
            (hora,                     FG_TEXT),
            (r['fname'][:40],          FG_DIM),
            (f"{r['octas']}/8",       bar_color),
            (f"{r['sky_icon']} {r['sky_type']}", bar_color),
        ]

        x = 0.01
        for (txt, col), w in zip(row_data, col_w):
            ax.text(x, y, txt, transform=ax.transAxes,
                    color=col, fontsize=7.5, va='center', fontfamily='monospace')
            x += w

    avg = np.mean([r['octas'] for r in results])
    ax.text(0.5, 0.01,
            f"Total: {n} imágenes  |  Cobertura promedio: {avg:.1f}/8 octas  |  CloudSegNet (ratio R/B + Otsu)",
            transform=ax.transAxes, color=FG_DIM, fontsize=7.5, ha='center', va='bottom')

    ax.set_title("Tabla de cobertura de nubes — ordenada por fecha y hora",
                 color='white', fontsize=11, fontweight='bold', pad=10)

    out_path = os.path.join(out_dir, "tabla_cobertura.png")
    plt.tight_layout(pad=0.5)
    plt.savefig(out_path, dpi=130, bbox_inches='tight', facecolor=BG_DARK)
    plt.close()
    print(f"  → {os.path.basename(out_path)}")


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

def main():
    # ── Argumentos ────────────────────────────────────────────────────────────
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    input_dir  = os.path.abspath(sys.argv[1])
    output_dir = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 \
                 else os.path.join(input_dir, 'resultados_nubes')

    if not os.path.isdir(input_dir):
        print(f"ERROR: La carpeta '{input_dir}' no existe.")
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)

    # ── Buscar imágenes ───────────────────────────────────────────────────────
    all_files = [
        f for f in os.listdir(input_dir)
        if os.path.isfile(os.path.join(input_dir, f))
        and f.lower().endswith(EXTENSIONS)
    ]

    if not all_files:
        print(f"No se encontraron imágenes en '{input_dir}'.")
        sys.exit(0)

    print(f"\n{'='*60}")
    print(f"  CloudSegNet — Segmentación de nubes")
    print(f"{'='*60}")
    print(f"  Carpeta entrada : {input_dir}")
    print(f"  Carpeta salida  : {output_dir}")
    print(f"  Imágenes encontradas: {len(all_files)}")
    print(f"{'='*60}\n")

    # ── Procesar ──────────────────────────────────────────────────────────────
    results = []
    for i, fname in enumerate(sorted(all_files), 1):
        fpath = os.path.join(input_dir, fname)
        try:
            r = segment_image(fpath)
            results.append(r)
            print(f"  [{i:03d}/{len(all_files)}] {fname[:45]:<45} "
                  f"{r['octas']}/8 octas  {r['sky_icon']} {r['sky_type']}")
        except Exception as e:
            print(f"  [{i:03d}/{len(all_files)}] ERROR: {fname} — {e}")

    if not results:
        print("No se pudo procesar ninguna imagen.")
        sys.exit(1)

    # ── Ordenar por fecha/hora ─────────────────────────────────────────────
    # Imágenes con fecha van primero, ordenadas cronológicamente
    with_dt    = sorted([r for r in results if r['datetime']],
                        key=lambda x: x['datetime'])
    without_dt = sorted([r for r in results if not r['datetime']],
                        key=lambda x: x['fname'])
    results_sorted = with_dt + without_dt

    print(f"\n  Total procesadas: {len(results_sorted)}  |  "
          f"Promedio: {np.mean([r['octas'] for r in results_sorted]):.1f}/8 octas\n")

    # ── Guardar tabla CSV y PNG ───────────────────────────────────────────────
    print("Generando tabla...")
    save_csv_table(results_sorted, output_dir)
    save_png_table(results_sorted, output_dir)

    # ── Generar figuras en lotes de BATCH_SIZE ────────────────────────────────
    n_batches = math.ceil(len(results_sorted) / BATCH_SIZE)
    print(f"\nGenerando figuras ({n_batches} grupo(s) de hasta {BATCH_SIZE} imágenes)...")

    for b in range(n_batches):
        batch     = results_sorted[b * BATCH_SIZE : (b + 1) * BATCH_SIZE]
        batch_idx = b + 1
        save_segmentation_grid(batch, batch_idx, output_dir)
        save_temporal_chart(batch, batch_idx, output_dir)

    # ── Resumen final en consola ──────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  RESUMEN FINAL (ordenado por fecha/hora)")
    print(f"{'='*60}")
    print(f"  {'#':>3}  {'Fecha/Hora':<20}  {'Octas':>9}  Clasificación")
    print(f"  {'-'*3}  {'-'*20}  {'-'*9}  {'-'*22}")
    for i, r in enumerate(results_sorted, 1):
        print(f"  {i:>3}  {r['label']:<20}  {r['octas']:>6}/8  "
              f"{r['sky_icon']} {r['sky_type']}")
    print(f"{'='*60}")
    print(f"  Archivos guardados en: {output_dir}")
    print(f"{'='*60}\n")


if __name__ == '__main__':
    main()
