"""Data laboratorium default untuk setiap program keahlian (1 lab per jurusan)."""

LAB_PER_JURUSAN = {
    "rekayasa-perangkat-lunak": {
        "nama_lab": "Lab Rekayasa Perangkat Lunak",
        "deskripsi": (
            "Laboratorium pemrograman dan pengembangan perangkat lunak dengan "
            "workstation untuk praktik web, mobile, basis data, dan pengujian aplikasi."
        ),
        "icon": "code",
        "warna_tema": "blue",
        "peralatan": [
            ("Workstation", "Komputer Workstation Pengembangan"),
            ("Perangkat Lunak", "Editor Kode dan IDE"),
            ("Perangkat Lunak", "Basis Data MySQL"),
            ("Peralatan Utama", "Server Praktik Lokal"),
            ("Fitur Tambahan", "Proyektor Interaktif"),
        ],
    },
    "teknik-komputer-jaringan": {
        "nama_lab": "Lab Teknik Komputer Jaringan",
        "deskripsi": (
            "Laboratorium jaringan untuk praktik instalasi kabel, konfigurasi router "
            "dan switch, administrasi server, serta keamanan jaringan."
        ),
        "icon": "router",
        "warna_tema": "teal",
        "peralatan": [
            ("Peralatan Utama", "Router MikroTik"),
            ("Peralatan Utama", "Switch Managed"),
            ("Peralatan Utama", "Access Point"),
            ("Peralatan Utama", "Patch Panel dan Kabel UTP"),
            ("Peralatan Produksi", "Fiber Optic Fusion Splicer"),
            ("Peralatan Utama", "Server Praktik Jaringan"),
        ],
    },
    "desain-komunikasi-visual": {
        "nama_lab": "Studio Desain Komunikasi Visual",
        "deskripsi": (
            "Studio kreatif untuk praktik desain grafis, fotografi, videografi, "
            "animasi, dan produksi konten digital."
        ),
        "icon": "palette",
        "warna_tema": "purple",
        "peralatan": [
            ("Workstation", "Komputer Grafis"),
            ("Perangkat Lunak", "Adobe Creative Cloud"),
            ("Peralatan Produksi", "Kamera DSLR/Mirrorless"),
            ("Peralatan Produksi", "Lighting Studio"),
            ("Peralatan Produksi", "Green Screen"),
            ("Fitur Tambahan", "Printer Foto"),
        ],
    },
    "teknik-pembangkit-tenaga-listrik": {
        "nama_lab": "Lab Teknik Pembangkit Tenaga Listrik",
        "deskripsi": (
            "Laboratorium pembangkitan dan instalasi listrik untuk praktik pengoperasian "
            "panel, pengukuran, proteksi, dan pemeliharaan mesin listrik."
        ),
        "icon": "bolt",
        "warna_tema": "amber",
        "peralatan": [
            ("Peralatan Utama", "Panel Simulasi Pembangkit"),
            ("Peralatan Utama", "Generator Set"),
            ("Peralatan Utama", "Motor Listrik AC/DC"),
            ("Peralatan Utama", "Multimeter dan Tang Ampere"),
            ("Peralatan Utama", "Alat Ukur Tahanan Isolasi"),
            ("Peralatan Utama", "Trainer Instalasi Listrik"),
        ],
    },
    "desain-produksi-busana": {
        "nama_lab": "Lab Desain Produksi Busana",
        "deskripsi": (
            "Laboratorium busana untuk praktik membuat pola, memotong, menjahit, "
            "dan menyelesaikan produk busana siap pakai."
        ),
        "icon": "checkroom",
        "warna_tema": "pink",
        "peralatan": [
            ("Peralatan Utama", "Mesin Jahit Industri"),
            ("Peralatan Utama", "Mesin Obras"),
            ("Peralatan Utama", "Meja Potong dan Pemotong Kain"),
            ("Peralatan Produksi", "Manekin/Dress Form"),
            ("Peralatan Utama", "Setrika Uap"),
            ("Fitur Tambahan", "Rak Penyimpanan Kain dan Pola"),
        ],
    },
    "agribisnis-pengolahan-hasil-perikanan": {
        "nama_lab": "Lab Agribisnis Pengolahan Hasil Perikanan",
        "deskripsi": (
            "Laboratorium pengolahan hasil perikanan untuk praktik pengujian mutu, "
            "pengolahan produk, pengemasan, dan penerapan sanitasi pangan."
        ),
        "icon": "science",
        "warna_tema": "green",
        "peralatan": [
            ("Peralatan Utama", "Meja Kerja Pengolahan Ikan"),
            ("Peralatan Produksi", "Penggiling dan Pencampur Daging Ikan"),
            ("Peralatan Produksi", "Vacuum Sealer"),
            ("Peralatan Utama", "Timbangan Digital"),
            ("Peralatan Utama", "Lemari Pendingin/Freezer"),
            ("Peralatan Utama", "Alat Uji Mutu Sederhana"),
        ],
    },
}
