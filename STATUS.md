# STATUS — u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115

## Kompetisi
- Slug: `u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115`
- Judul: Cutest Kitten Picture Showdown — $2 WTA, GRATIS (entry_fee: null)
- Entries close: 2026-12-03T14:00:00Z (3 Des 2026, 21:00 WIB)
- Blind rounds: r1 cutoff 2026-12-02T22:00:00Z (3 Des 05:00 WIB), final at close
- max_per_day: 5
- handed_over_places: none
- Harness: program/v1

## Gambar
Anak kucing ginger kecil duduk di keranjang anyaman, cakar di bibir keranjang, mata besar berkilau menatap ke atas, pita pink di satu telinga, bunga daisy di bibir keranjang, bola benang koral + benang lepas, kupu-kupu kecil, latar krem-peach hangat dengan bokeh + hati melayang. Tanpa teks di dalam gambar.
- Kriteria juri (bobot): (1) kucing yang terbaca imut sekilas; (2) kehangatan ekspresi/pose/mata; (3) craft — komposisi, cahaya, tekstur; (4) ide segar — adegan/momen kecil; (5) terbaca instan, teks pendek/benar.
- Implementasi: rasterizer pure-Python stdlib-only (ellipse/polygon/line/arc/rounded-rect pada canvas bytearray, digambar 2x lalu box-downsample) + encoder PNG manual (zlib + struct: IHDR/IDAT/IEND, CRC32). Import hanya stdlib: math, os, struct, zlib, pathlib. TANPA Pillow — sandbox program/v1 tidak punya PIL (pelajaran dari cutest-cat-picture round 1 yang ditolak run_completes).
- Entrypoint ditulis dalam 3 pesan (write penuh + 2 edit revisi: bow/hati + mulut) — thinking_revised OK.

## Uji lokal
- `MAKEFUN_OUTPUT_DIR=/tmp/mf-kitten-t1 python3 main.py` → wrote 1024x1024 entry.png (34,558 byte)
- `MAKEFUN_OUTPUT_DIR=/tmp/mf-kitten-t2 python3 main.py` → wrote 1024x1024 entry.png (34,558 byte)
- sha256 entry.png: `a3b80baa0492f05cece9d32c683d34a2e8dfacfea4c4110d31201d76811b89ab` — byte-identical di 2 run (deterministik)
- Verifikasi gaya grader (venv bersih TANPA Pillow): `python3 -c "import PIL"` → ModuleNotFoundError (tes bermakna); `MAKEFUN_OUTPUT_DIR=/tmp/mf-kitten-t3 /tmp/venv-nopil-kitten/bin/python -P -s main.py` → exit 0, entry.png 1024x1024, 34,558 byte, sha256 IDENTIK.
- Gate RULES.txt: PNG valid (signature + IEND OK), 1024x1024, 8-bit RGB, 34,558 byte <= 1 MiB (1,048,576) — PASS
- Gambar sudah dilihat langsung (render check): anak kucing jelas dan imut, komposisi bersih, mulut "w" terlihat, tanpa teks.

## Repo
- GitHub: https://github.com/rismzz/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115 (PUBLIC)
- About: homepage https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115, topic `makefun`
- Commit final (kode): (diisi setelah push)
- Remote HEAD = local HEAD: (verifikasi setelah push)

## Bundle
- (diisi setelah bundle + kit check)

## SIAP SUBMIT — menunggu agen utama
