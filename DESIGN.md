---
name: SMK Nurul Jadid
description: Portal vokasi pesantren — kertas hangat, biru institusional, teal, dan benang hijau kepesantrenan.
colors:
  primary: "#0047AB"
  primary-dark: "#003380"
  accent: "#00697A"
  accent-bright: "#00B4D8"
  pesantren-green: "#14532D"
  page: "#F6F1E9"
  surface: "#FFFDF8"
  sand: "#EDE6D8"
  line: "#DED5C6"
  ink: "#0A192F"
  muted: "#475569"
  highlight: "#F2B84B"
typography:
  display:
    fontFamily: "Inter, sans-serif"
    fontSize: "clamp(2.25rem, 6vw, 3.75rem)"
    fontWeight: 900
    lineHeight: 1.1
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Inter, sans-serif"
    fontSize: "2rem"
    fontWeight: 900
    lineHeight: 1.15
    letterSpacing: "-0.01em"
  title:
    fontFamily: "Inter, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 700
    lineHeight: 1.3
  body:
    fontFamily: "Inter, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.7
  label:
    fontFamily: "Inter, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 700
    letterSpacing: "0.08em"
  micro:
    fontFamily: "Inter, sans-serif"
    fontSize: "0.625rem"
    fontWeight: 700
    letterSpacing: "0.06em"
  tiny:
    fontFamily: "Inter, sans-serif"
    fontSize: "0.6875rem"
    fontWeight: 600
  nano:
    fontFamily: "Inter, sans-serif"
    fontSize: "0.5625rem"
    fontWeight: 600
  mini:
    fontFamily: "Inter, sans-serif"
    fontSize: "0.5rem"
    fontWeight: 700
  caption:
    fontFamily: "Inter, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 500
    lineHeight: 1.5
  subtitle:
    fontFamily: "Inter, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 700
    lineHeight: 1.4
  hero:
    fontFamily: "Inter, sans-serif"
    fontSize: "1.875rem"
    fontWeight: 900
    lineHeight: 1.2
  icon:
    fontFamily: "Material Symbols Outlined"
    fontSize: "1.5rem"
    fontWeight: 400
rounded:
  xs: "0.25rem"
  sm: "0.375rem"
  base: "0.5rem"
  lg: "0.75rem"
  xl: "1rem"
  2xl: "1.25rem"
  3xl: "1.5rem"
  full: "9999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
  xl: "32px"
  2xl: "48px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.surface}"
    rounded: "{rounded.full}"
    padding: "0 32px"
    height: "48px"
  button-primary-hover:
    backgroundColor: "{colors.primary-dark}"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.primary}"
    rounded: "{rounded.full}"
    padding: "0 24px"
    height: "48px"
  chip:
    backgroundColor: "{colors.sand}"
    textColor: "{colors.primary}"
    rounded: "{rounded.full}"
    padding: "4px 12px"
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.2xl}"
    padding: "32px"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.xl}"
    padding: "12px 16px"
---

# Design System: SMK Nurul Jadid

## Overview

**Creative North Star: "The Modern Santri"**

Sistem ini menjembatani kehangatan pesantren dengan ketepatan vokasi. Kanvasnya kertas hangat, bukan putih korporat: `page` krem (`#F6F1E9`) dan `surface` gading (`#FFFDF8`) memberi kesan dokumen pesantren, sementara `ink` navy (`#0A192F`) dan biru institusional (`#0047AB`) memberi wibawa akademik. Teal (`#00697A`) dan cyan (`#00B4D8`) menjadi aksen teknis yang menautkan sekolah ke industri.

Identitas kepesantrenan diikat oleh satu benang: `pesantren-green` (`#14532D`). Hijau ini **tidak** dipakai untuk tombol aksi atau status generik — ia hanya muncul pada penanda jati diri (motto, afiliasi pesantren, nilai karakter, lokasi Paiton). Keterbatasan itulah yang membuatnya bermakna.

Bentuknya bulat dan ramah (kartu 20px, tombol pill), elevasi datar dengan bayangan lembut hanya pada keadaan interaktif, dan tipografi Inter yang tegas. Tidak ada abu-abu dingin, tidak ada glow berwarna, tidak ada kartu di dalam kartu.

**Key Characteristics:**
- Kanvas hangat (krem/gading) yang mendominasi; biru hanya ≤10% layar.
- Satu benang hijau kepesantrenan untuk jati diri, bukan untuk aksi.
- Inter neo-grotesque, judul hitam (900) di atas body regular (400).
- Sudut membulat konsisten; elevasi datar dengan bayangan netral.
- Hierarki heading ketat h1→h2→h3→h4, tanpa lompatan.

## Colors

Palet hangat-institusional: kertas pesantren sebagai dasar, biru kerajaan sebagai suara utama, teal sebagai aksen teknis, dan hijau pesantren sebagai benang jati diri.

### Primary
- **Royal Institutional Blue** (`#0047AB`): Aksi utama, tautan aktif, ikon penekanan, judul yang disorot. Warna paling berwibawa di sistem.
- **Deep Institutional Blue** (`#003380`): Hover/pressed untuk biru utama; gradien header admin.

### Secondary
- **Deep Teal** (`#00697A`): Aksen sekunder — label kategori, garis bawah dekoratif, penanda "program".
- **Cyan Signal** (`#00B4D8`): Aksen terang untuk data/statistik dan ikon di atas latar gelap.

### Tertiary
- **Pesantren Green** (`#14532D`): Benang jati diri kepesantrenan. Hanya untuk motto, afiliasi pesantren, nilai karakter, dan penanda lokasi Paiton — sebagai aksen ikon/teks, bukan latar blok.
- **Amber Highlight** (`#F2B84B`): Sorotan angka pertumbuhan dan lencana kecil; dipakai sangat hemat.

### Neutral
- **Warm Parchment** (`#F6F1E9`): Latar halaman utama.
- **Ivory Surface** (`#FFFDF8`): Permukaan kartu, panel, input.
- **Desert Sand** (`#EDE6D8`): Latar section alternatif, chip, header tabel admin.
- **Warm Divider** (`#DED5C6`): Garis, border, pemisah.
- **Midnight Ink** (`#0A192F`): Teks utama dan latar gelap (footer, sidebar admin).
- **Slate Text** (`#475569`): Teks sekunder/body pendukung.

### Named Rules
**The 90/10 Rule.** Biru institusional menempati ≤10% dari layar mana pun. Kehangatan kertas adalah latar, bukan biru. Kelangkaan biru itulah yang memberi bobot.

**The Green Thread Rule.** `pesantren-green` hanya untuk penanda jati diri kepesantrenan. Jangan pakai untuk tombol, status, harga, atau aksi umum. Satu benang, bukan tema kedua.

**The No-Cool-Grey Rule.** Jangan pernah memasukkan latar atau border abu-abu dingin (`#F0F4F8`, `#E5E7EB`). Semua netral harus hangat.

## Typography

**Display Font:** Inter (dengan sans-serif)
**Body Font:** Inter (dengan sans-serif)
**Label/Mono Font:** Inter (uppercase tracking untuk label)
**Icon Font:** Material Symbols Outlined (ikon antarmuka)

**Character:** Neo-grotesque yang bersih dan institusional-modern; tegas di judul, tenang di body. Satu keluarga font menahan sistem tetap koheren di seluruh halaman publik dan admin. Ikon memakai Material Symbols Outlined, bukan gambar.

### Hierarchy
- **Display** (900, `clamp(2.25rem, 6vw, 3.75rem)`, 1.1): Hero h1 di beranda dan header halaman.
- **Headline** (900, `2rem`, 1.15): Judul section (h2).
- **Title** (700, `1.5rem`, 1.3): Judul kartu dan sub-bagian (h3).
- **Subtitle** (700, `1.125rem`, 1.4): Sub-judul kecil di dalam kartu.
- **Body** (400, `1rem`, 1.7): Paragraf; panjang baris maksimal ~65–75 karakter.
- **Caption** (500, `0.875rem`, 1.5): Metadata dan teks pendukung.
- **Label** (700, `0.75rem`, tracking `0.08em`, uppercase): Chip, eyebrow, label form.
- **Micro** (700, `0.625rem`, tracking `0.06em`, uppercase): Lencana dan metadata sangat kecil; ukuran 8–11px hanya untuk lencana mikro, jangan untuk teks yang harus dibaca.
- **Icon** (Material Symbols Outlined, `1.5rem`): Ikon antarmuka; selalu `aria-hidden` bila dekoratif.

### Named Rules
**The Weight Jump Rule.** Pasangkan judul 900 dengan body 400. Hindari 500–600 sebagai judul; lompatan berat membuat hierarki terbaca tanpa mengandalkan ukuran saja.

**The No-Flat-Hierarchy Rule.** Setiap langkah heading harus berbeda minimal 1.25× dari peran di bawahnya. Jika h3 dan body hampir sama, perbesar h3 atau kecilkan body.

## Layout

Kontainer `max-w-[1280px]` dengan padding horizontal 16px (mobile) hingga 32px (desktop). Grid 12 kolom pada `lg` (1024px+); di bawahnya bertumpuk satu kolom. Ritme vertikal section `py-24` (96px) di desktop, `py-16` di mobile. Kartu memakai grid 1/2/3/4 kolom dengan gap 16–24px. Breakpoint: `sm` 640px, `md` 768px, `lg` 1024px, `xl` 1280px.

Halaman detail memakai pola dua kolom: konten utama 8/12 dan sidebar 4/12 pada `lg`. Sidebar turun ke bawah konten pada mobile.

## Elevation & Depth

Sistem ini **datar secara default** dan memakai pelapisan tonal, bukan bayangan dekoratif. Kedalaman dibangun dengan tiga permukaan: `page` (paling dalam) → `sand` (section alternatif) → `surface` (kartu/panel). Bayangan hanya muncul sebagai respons keadaan (hover, mengambang, fokus) dan selalu netral (alpha dari `ink`), bukan glow berwarna.

### Shadow Vocabulary
- **card-sm** (`box-shadow: 0 1px 2px rgba(10,25,47,0.05)`): Kartu diam.
- **hover-md** (`box-shadow: 0 10px 25px -5px rgba(10,25,47,0.18)`): Hover kartu/tombol yang dapat diklik.
- **floating-lg** (`box-shadow: 0 20px 40px -12px rgba(10,25,47,0.25)`): Elemen mengambang (CTA lengket, hero card).

### Named Rules
**The Flat-At-Rest Rule.** Permukaan datar saat diam. Bayangan hanya untuk keadaan. Jangan pakai `box-shadow` berwarna sebagai hiasan.

## Shapes

Bahasa bentuk membulat dan ramah. Tombol dan chip memakai pill penuh (`9999px`). Kartu memakai `2xl` (20px), input `xl` (16px), elemen kecil `lg` (12px). Border selalu 1px `line` hangat. Tidak ada sudut tajam, tidak ada border aksen satu sisi (side-tab).

### Named Rules
**The No-Side-Tab Rule.** Jangan pakai border kiri tebal berwarna sebagai aksen. Gunakan latar tonal, jarak, atau pemisah atas.

**The One-Radius-Family Rule.** Radius berasal dari satu skala: 6 / 8 / 12 / 16 / 20 / 24 / pill. Jangan mengarang nilai di luar skala.

## Components

### Buttons
- **Shape:** Pill penuh (`9999px`), tinggi 48px, padding horizontal 24–32px.
- **Primary:** Latar `primary`, teks `surface`, berat 700. Hover `primary-dark` + angkat 2px + `hover-md`.
- **Ghost / Secondary:** Transparan, border 1px `line`, teks `primary`. Hover latar `sand`.
- **Focus:** Ring 2px `primary` dengan offset 2px.

### Chips
- **Style:** Latar `sand`, teks `primary`, pill, label uppercase 12px berat 700, tracking `0.08em`.
- **State:** Statis untuk kategori; hindari animasi pulse dekoratif.

### Cards / Containers
- **Corner Style:** `2xl` (20px).
- **Background:** `surface` gading.
- **Shadow Strategy:** `card-sm` saat diam; `hover-md` hanya bila kartu dapat diklik.
- **Border:** 1px `line`.
- **Internal Padding:** 24–32px.
- **No nesting:** jangan menaruh kartu ber-border di dalam kartu ber-border. Ratakan dengan pemisah atau jarak.

### Inputs / Fields
- **Style:** Latar `surface`, border 1px `line`, radius `xl` (16px), padding 12×16px.
- **Focus:** Border `primary` + ring 3px `rgba(0,71,171,0.12)`.
- **Error:** Border `danger` dan teks bantuan; jangan hanya mengandalkan warna.

### Navigation
- **Style:** Pill aktif; tautan teks `muted`, hover latar `sand`, aktif latar `primary` teks `surface`. Navbar lengket di atas.
- **Mobile:** Hamburger dengan akordeon; item aktif ditandai berdasarkan URL.

### Identity Band (signature)
Strip jati diri selebar kontainer dengan latar `surface`, border `line`, teks `ink`/`muted`, ikon aksi `primary`, dan satu chip ikon `pesantren-green` lembut (`bg-pesantren/10`). Memuat motto "SMK Bisa & SMK Hebat", afiliasi "Pesantren Nurul Jadid · Paiton, Probolinggo", dan bukti "Akreditasi Unggul". Hijau tetap benang tipis, bukan latar blok, agar menyatu dengan palet utama.

## Do's and Don'ts

### Do:
- **Do** jaga latar hangat (`page`/`surface`/`sand`) sebagai dominan; biru ≤10%.
- **Do** gunakan `pesantren-green` hanya untuk penanda jati diri kepesantrenan.
- **Do** pertahankan hierarki heading h1→h2→h3→h4 tanpa lompatan.
- **Do** tautkan setiap kartu yang tampak dapat diklik ke tujuan nyata.
- **Do** beri state aktif pada navigasi berdasarkan URL dan breadcrumb di halaman dalam.
- **Do** gunakan bayangan netral hanya pada keadaan interaktif.

### Don't:
- **Don't** memakai abu-abu dingin (`#F0F4F8`, `#E5E7EB`) untuk latar atau border.
- **Don't** menaruh kartu di dalam kartu; ratakan dengan pemisah/jarak.
- **Don't** memakai border kiri tebal berwarna (side-tab) sebagai aksen.
- **Don't** memakai `box-shadow` berwarna atau glow sebagai hiasan.
- **Don't** memakai animasi pulse pada titik status dekoratif.
- **Don't** meninggalkan tautan `href="#"` pada item penting (PPDB, sosial, kebijakan).
- **Don't** mencampur palet admin dingin dengan palet publik hangat; admin mengikuti token yang sama.
