# Converise EN»ID

Terjemahan novel Inggris ke Indonesia dengan AI (Gemini dan Gemma), dengan antarmuka lokal yang bisa dibuka dari HP. Berjalan di Termux.

## Alur

EPUB/DOCX -> parser -> pemisah chapter (TOC/heading, AI untuk bagian ambigu) -> glosarium -> chunking -> terjemahan (JSON per paragraf) -> refinement jika QA gagal -> QA aturan -> retry -> progres per chunk -> ekspor per chapter

Riset entitas (Tavily) hanya dipakai di mode Radar.

## Cara menjalankan

    pip install -r requirements.txt
    export GEMINI_API_KEY="..."
    export TAVILY_API_KEY="..."   # opsional; tanpa ini matikan riset dengan WN_RESEARCH_ENABLED=0
    python ui/server.py

Buka http://127.0.0.1:8765 di browser. Jalankan server di sesi tmux supaya tidak mati saat Termux berpindah layar.

Notifikasi memakai termux-notification (perlu aplikasi Termux:API). Tanpa itu, job tetap berjalan.

## Mode di UI

- **Forge**: menerjemahkan chapter yang dicentang dan menyimpan hasilnya sebagai ekspor per chapter. File hasil penuh tidak dibuat di sini.
- **Radar**: mencari nama dan istilah untuk glosarium. Hanya memproses chapter yang dipilih. Tidak menerjemahkan.
- **Press**: mengekspor bagian yang dipilih (termasuk halaman gambar) sebagai EPUB atau DOCX. Bab yang sudah diterjemahkan memakai terjemahannya, bagian lain memakai teks asli.

Nama file hasil mengikuti format `(ID in Converïse) <judul>_<tanggal>`.

## Fitur di UI

- **Dapur**: pengaturan job (novel, mode, glosarium, paralel, terjemahkan ulang) dan tombol Mulai/Berhenti. Tombol Hapus novel menghapus file asli, progres, dan cache novel itu, dan meminta konfirmasi.
- **Pustaka**: file hasil yang bisa diunduh.
- **Jelajah**: cari novel di folder Download.
- **Perlu diulang**: chapter yang gagal, dengan jumlah chunk selesai, jumlah peringatan, dan alasan terakhir.
- **Log terbaru**: log per job.
- **Editor glosarium**: cari, filter, dan urutkan entri.
- Tombol yang sedang diproses langsung nonaktif, dan halaman memuat ulang sendiri setelah server di-restart.

## CLI

    python main.py input/novel.epub -o temp/novel.epub --project-dir temp/novel_project --chapter 2-5
    python main.py input/novel.epub --status --project-dir temp/novel_project
    python main.py input/novel.epub -o temp/novel.epub --export-chapters --chapters-only --workers 2
    python main.py input/novel.epub --scan-glossary glossary/novel.txt --chapter 3,5

Flag utama: `--chapter` (N, START-END, atau daftar dengan koma), `--workers` (default 1), `--glossary`, `--export-chapters`, `--chapters-only`, `--chapter-output-dir`, `--status`, `--scan-glossary`.

## Glosarium

- Format: `Asal = Indonesia`. Baris yang diawali `#` dinonaktifkan dan diabaikan.
- Alias dengan awalan `~`, misalnya `~Rudy = Rudeus Greyrat`.
- Pencocokan peka huruf besar-kecil dan memakai batas kata.
- Gelar dan panggilan (Lady, Lord, Sir, Mr., Mrs., Miss, Master) diterjemahkan lewat entri sendiri.
- Entri yang tidak muncul di teks sumber selama 20 chapter dihapus dari file, tanpa konfirmasi. Baris yang diawali `#` tidak disentuh.

## Aturan terjemahan dan QA

- Separator yang hanya berisi simbol dan baris yang hanya berisi URL dibiarkan seperti aslinya.
- Judul berkutip pendek tanpa tanda baca tidak dianggap bahasa Inggris yang tertinggal.
- Retry menghormati jeda yang diminta server (429/503).
- Format inline (italic, tebal) dan gambar sebaris dikembalikan ke posisi asli lewat penanda format. Fitur ini aktif dengan `WN_FORMAT_MARKERS=1`.

## Struktur

- `main.py`: pipeline CLI untuk terjemahan, status, dan scan glosarium
- `press.py`: mode Press (ekspor bagian yang dipilih)
- `ui/`: antarmuka lokal, editor glosarium, notifikasi (`job_notify.py`)
- `parsers/`: parser EPUB/DOCX dan perbaikan EPUB sumber
- `research/`: deteksi dan riset entitas (dipakai Radar)
- `translation/`: chunking, terjemahan, refinement, penerjemah judul, glosarium, penanda format, aturan jangan-diterjemahkan
- `qa/`: pemeriksaan aturan dan kontrol retry
- `storage/`: progres, cache, log, statistik
- `reconstruction/`: rakit ulang EPUB/DOCX, injeksi XHTML, validasi
- `config/`, `models/`: pengaturan dan model data
- `tests/`: tes otomatis, dijalankan dengan `python -m pytest -q`
- `docs/shortcuts.md`: catatan keputusan sementara di kode

## Data lokal (tidak di Git)

- `input/`: novel asli
- `glossary/`: glosarium per novel, `glossary/.entities/` untuk hasil riset, `glossary/.usage/` untuk penghitungan pemakaian
- `temp/`: progres, cache, log, statistik, daftar chapter, dan hasil (termasuk `temp/cli_project` untuk CLI)

## Keamanan

API key diambil dari environment variable dan tidak boleh di-commit. Jangan menulis kunci di log atau chat.
