import hashlib
import json
import logging
import os
from types import SimpleNamespace
from urllib.parse import urlencode
from django.shortcuts import render, get_object_or_404, redirect
from django.core.mail import send_mail, EmailMessage
from django.contrib import messages
from django.conf import settings
from django.core.paginator import Paginator
from django.http import Http404, FileResponse, JsonResponse
from django.core.cache import cache
from django.views.generic import ListView, DetailView
from django.db.models import Q, Sum, F, Count, Prefetch
from django.db import models
from django.utils import timezone

from .dashboard import build_admin_dashboard_data
from . import radja
from .models import (
    AnggotaTimRedaksi, Jurusan, Kelas, JadwalPelajaran, Pengumuman, StaffDanGuru, news, SchoolStatistics,
    FilePengumuman, newsCategory, ektra, ektraCategory, MitraIndustri,
    categoryPengumuman, FasilitasLab, PeralatanLab, GaleriFoto, KontakSosial,
    StrukturSekolah, Layanan, KataAlumni,
    IdentitasSekolah, TrainerMikroTik
)

logger = logging.getLogger(__name__)

HARI_INDONESIA = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Ahad']
HARI_PELAJARAN = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Sabtu', 'Ahad']


def get_hari_ini():
    return HARI_INDONESIA[timezone.localtime().weekday()]


def select_kelas(kelas_list, kelas_id):
    for kelas in kelas_list:
        if str(kelas.pk) == str(kelas_id):
            return kelas
    return kelas_list[0] if kelas_list else None


def cache_key_for(prefix, *parts):
    """Hash user-controlled values so cache keys stay bounded and opaque."""
    raw = '|'.join(str(part) for part in parts)
    return f'{prefix}_{hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]}'


def build_mitra_marquee(mitra_list):
    """Siapkan data slider DUDI yang sama untuk Beranda dan halaman Program Studi."""
    mitra_industri_list = []
    seen_mitra = set()
    for mitra in mitra_list:
        key = mitra.nama.strip().lower()
        if key in seen_mitra:
            continue
        seen_mitra.add(key)
        mitra_industri_list.append(mitra)

    mitra_marquee_items = []
    mitra_duration = 0
    if mitra_industri_list:
        copies = max(1, -(-12 // len(mitra_industri_list)))
        mitra_marquee_items = mitra_industri_list * copies
        mitra_duration = max(30, len(mitra_marquee_items) * 3)

    return {
        'mitra_industri_list': mitra_industri_list,
        'mitra_marquee_items': mitra_marquee_items,
        'mitra_original_count': len(mitra_industri_list),
        'mitra_duration': mitra_duration,
    }


def ckeditor_image_upload(request):
    """Reject decompression bombs before the CKEditor 5 upload view reads the file."""
    from PIL import Image
    from django_ckeditor_5.views import upload_file as ckeditor_upload

    upload = request.FILES.get('upload')
    if upload:
        try:
            Image.open(upload).verify()
        except Image.DecompressionBombError:
            return JsonResponse({'error': 'Gambar terlalu besar untuk diproses.'}, status=400)
        except Exception:
            pass
        finally:
            try:
                upload.seek(0)
            except Exception:
                pass
    return ckeditor_upload(request)



def beranda(request):
    """View untuk halaman beranda dengan caching"""
    cache_key = 'beranda_data'
    cached_data = cache.get(cache_key)
    
    if cached_data:
        context = cached_data
    else:
        pengumuman_list = list(
            Pengumuman.objects.select_related('category').all().order_by('-created_at')[:5]
        )
        pengumuman_penting = next(
            (item for item in pengumuman_list if item.penting),
            None,
        )
        if pengumuman_penting is None:
            pengumuman_penting = Pengumuman.objects.filter(penting=True).select_related('category').first()
        pengumuman_preview = [
            item for item in pengumuman_list
            if not pengumuman_penting or item.pk != pengumuman_penting.pk
        ][:3]
        jurusan_list = Jurusan.objects.all()
        berita_list = news.objects.select_related('category').all().order_by('-created_at')[:3]
        berita_total = news.objects.count()
        school_stats = SchoolStatistics.objects.filter(is_active=True).first()
        kepala_sekolah = StaffDanGuru.objects.filter(jabatan__icontains='Kepala Sekolah').first()
        foto_beranda = {
            'hero': list(GaleriFoto.objects.filter(halaman='beranda', section='hero')[:1]),
            'cta': list(
                GaleriFoto.objects.filter(halaman='beranda', section='cta')[:2]
            ),
        }
        identitas_sekolah = IdentitasSekolah.objects.first()
        kontak_sosial = list(KontakSosial.objects.filter(aktif=True).order_by('id'))
        kontak_lingkaran = [
            SimpleNamespace(
                nama=item.nama,
                url=item.url,
                ikon=item.ikon,
                posisi_class=KontakSosial.POSISI_CLASS.get(
                    item.posisi, KontakSosial.POSISI_CLASS['atas']
                ),
            )
            for item in kontak_sosial
        ]
        if identitas_sekolah is not None:
            if identitas_sekolah.telepon_href:
                kontak_lingkaran.append(
                    SimpleNamespace(
                        nama='Telepon',
                        url=identitas_sekolah.telepon_href,
                        ikon='call',
                        posisi_class=KontakSosial.POSISI_CLASS['kiri_atas'],
                    )
                )
            if identitas_sekolah.email_href:
                kontak_lingkaran.append(
                    SimpleNamespace(
                        nama='Email',
                        url=identitas_sekolah.email_href,
                        ikon='mail',
                        posisi_class=KontakSosial.POSISI_CLASS['kiri_bawah'],
                    )
                )
        layanan_list = list(Layanan.objects.all())
        kata_alumni_list = list(KataAlumni.objects.all())
        fasilitas_lab_list = list(
            FasilitasLab.objects.select_related('jurusan')
            .prefetch_related('peralatan')
            .order_by('nama_lab', 'id')[:4]
        )
        fasilitas_lab_total = FasilitasLab.objects.count()
        ektra_preview = list(
            ektra.objects.select_related('category').order_by('-created_at', '-id')[:4]
        )
        ektra_stats = ektra.objects.aggregate(
            total=Count('id'),
            wajib=Count('id', filter=Q(type_ektra='Wajib')),
            pilihan=Count('id', filter=Q(type_ektra='Pilihan')),
        )
        guru_total = StaffDanGuru.objects.count()
        struktur_total = StrukturSekolah.objects.filter(aktif=True).count()
        prefetch_jadwal = Prefetch(
            'jadwal',
            queryset=JadwalPelajaran.objects.select_related('mata_pelajaran', 'guru').order_by('jam_mulai', 'id'),
            to_attr='semua_jadwal',
        )
        kelas_jadwal_list = list(
            Kelas.objects.filter(aktif=True)
            .select_related('jurusan')
            .prefetch_related(prefetch_jadwal)
            .order_by('tingkat', 'nama', 'id')
        )

        # Satu perusahaan bisa terdaftar di beberapa jurusan; slider DUDI
        # menampilkan tiap mitra sekali saja, urut nama, dan mengulang item
        # agar satu putaran marquee selalu selebar layar.
        mitra_context = build_mitra_marquee(
            MitraIndustri.objects.select_related('jurusan').order_by('nama', 'id')
        )
        
        context = {
            'jurusan_list': jurusan_list,
            'berita_list': berita_list,
            'berita_total': berita_total,
            'pengumuman_list': pengumuman_list,
            'pengumuman_penting': pengumuman_penting,
            'pengumuman_preview': pengumuman_preview,
            'school_stats': school_stats,
            'kepala_sekolah': kepala_sekolah,
            'foto_beranda': foto_beranda,
            'kontak_sosial': kontak_sosial,
            'kontak_lingkaran': kontak_lingkaran,
            'layanan_list': layanan_list,
            'kata_alumni_list': kata_alumni_list,
            'identitas_sekolah': identitas_sekolah,
            'fasilitas_lab_list': fasilitas_lab_list,
            'fasilitas_lab_total': fasilitas_lab_total,
            'ektra_preview': ektra_preview,
            'ektra_total': ektra_stats['total'],
            'ektra_wajib_total': ektra_stats['wajib'],
            'ektra_pilihan_total': ektra_stats['pilihan'],
            'guru_total': guru_total,
            'struktur_total': struktur_total,
            'kelas_jadwal_list': kelas_jadwal_list,
            **mitra_context,
        }
        
        # Cache selama 1 jam, akan di-reset otomatis via signals jika ada perubahan data
        cache.set(cache_key, context, 3600)

    context = dict(context)
    kelas_jadwal_list = context.get('kelas_jadwal_list', [])
    jadwal_kelas_terpilih = select_kelas(kelas_jadwal_list, request.GET.get('kelas'))
    jadwal_hari_ini_nama = get_hari_ini()
    jadwal_hari_ini = []
    if jadwal_kelas_terpilih:
        jadwal_hari_ini = [
            jadwal
            for jadwal in jadwal_kelas_terpilih.semua_jadwal
            if jadwal.hari == jadwal_hari_ini_nama
        ]
    context.update({
        'kelas_jadwal_list': kelas_jadwal_list,
        'jadwal_kelas_terpilih': jadwal_kelas_terpilih,
        'jadwal_hari_ini': jadwal_hari_ini,
        'jadwal_hari_ini_nama': jadwal_hari_ini_nama,
    })

    jurusan_page_obj = Paginator(list(context['jurusan_list']), 4).get_page(
        request.GET.get('jurusan_page', 1)
    )
    context['jurusan_page_obj'] = jurusan_page_obj

    is_partial = request.headers.get('X-Requested-With') == 'fetch'
    template_name = 'partials/_jurusan_pagination.html' if is_partial else 'index.html'
    response = render(request, template_name, context)
    response['Vary'] = 'X-Requested-With'
    return response



def profil(request):
    """View untuk halaman profil sekolah"""
    return render(request, 'profil/profil_sekolah.html', {
        'identitas_sekolah': IdentitasSekolah.objects.first(),
    })


def struktur_sekolah(request):
    """View untuk halaman bagan struktur organisasi sekolah"""
    from .struktur import sort_struktur_nodes, sync_struktur_sekolah_if_needed

    sync_struktur_sekolah_if_needed()
    nodes = sort_struktur_nodes(
        list(
            StrukturSekolah.objects.filter(aktif=True)
            .select_related('guru', 'induk')
            .prefetch_related('guru__mata_pelajaran', 'guru__jurusan')
            .order_by('id')
        )
    )
    active_by_guru = {node.guru_id: node for node in nodes}
    by_id = {node.id: node for node in nodes}
    for node in nodes:
        node.children = []

    roots = []
    for node in nodes:
        parent = by_id.get(node.induk_id)
        if parent is not None and parent is not node:
            parent.children.append(node)
        else:
            roots.append(node)

    def count_jabatan(prefix):
        return sum(1 for node in nodes if node.jabatan_tampil.lower().startswith(prefix))

    stats = {
        'total': len(nodes),
        'wakil': count_jabatan('wakil kepala sekolah'),
        'program': 0,
    }

    jurusans_with_kaprodi = list(
        Jurusan.objects.filter(kaprodi__isnull=False)
        .select_related('kaprodi')
        .order_by('id')
    )
    kaprodi = []
    for jurusan in jurusans_with_kaprodi:
        node = active_by_guru.get(jurusan.kaprodi_id)
        if node is None:
            node = StrukturSekolah(guru=jurusan.kaprodi)
        kaprodi.append(node)

    all_teachers = list(
        StaffDanGuru.objects.prefetch_related('mata_pelajaran', 'jurusan')
        .order_by('nama', 'id')
    )
    structural_guru_ids = set(
        StrukturSekolah.objects.filter(guru_id__isnull=False)
        .values_list('guru_id', flat=True)
    )
    teachers = [
        guru for guru in all_teachers
        if guru.id not in structural_guru_ids
    ]
    all_jurusan = list(Jurusan.objects.all().order_by('nama', 'id'))

    def build_unit(node, jurusan):
        mapel_map = {}
        if jurusan is not None:
            for guru in teachers:
                guru_jurusan = list(guru.jurusan.all())
                if jurusan not in guru_jurusan:
                    continue
                mapel_list = list(guru.mata_pelajaran.all())
                nama_mapel = [mapel.nama for mapel in mapel_list] or ['Mata Pelajaran Umum']
                for nama in nama_mapel:
                    mapel_map.setdefault(nama, []).append(guru)
        groups = [
            {'nama': nama, 'guru': mapel_map[nama]}
            for nama in sorted(mapel_map)
        ]
        return {'kaprodi': node, 'jurusan': jurusan, 'mapel_groups': groups}

    jurusan_units = [
        build_unit(node, jurusan)
        for node, jurusan in zip(kaprodi, jurusans_with_kaprodi)
    ]
    stats['program'] = len(jurusan_units)

    pimpinan_root = roots[0] if roots else None
    waka_nodes = []
    tata_usaha = None
    tata_usaha_staff = []
    if pimpinan_root is not None:
        for child in pimpinan_root.children:
            jabatan = child.jabatan_tampil.lower()
            if jabatan.startswith('wakil kepala sekolah'):
                waka_nodes.append(child)
            elif 'tata usaha' in jabatan and tata_usaha is None:
                tata_usaha = child
        if tata_usaha is not None:
            tata_usaha_staff = list(tata_usaha.children)

    teacher_cards = []
    mapel_options = set()
    for guru in teachers:
        nama_mapel = sorted(
            {mapel.nama for mapel in guru.mata_pelajaran.all()}
        )
        nama_jurusan = sorted(
            {jurusan.nama for jurusan in guru.jurusan.all()}
        )
        mapel_options.update(nama_mapel)
        teacher_cards.append({
            'guru': guru,
            'mapel': ', '.join(nama_mapel) or 'Mata Pelajaran Umum',
            'jurusan': ', '.join(nama_jurusan),
            'mapel_names': nama_mapel,
            'jurusan_ids': [jurusan.id for jurusan in guru.jurusan.all()],
        })
    teacher_cards.sort(
        key=lambda item: (item['mapel'].lower(), item['guru'].nama.lower())
    )

    mapel_options = sorted(mapel_options)
    jurusan_options = all_jurusan
    valid_jurusan = {str(jurusan.id) for jurusan in jurusan_options}
    guru_q = request.GET.get('guru_q', '').strip()[:100]
    guru_jurusan = request.GET.get('guru_jurusan', '').strip()
    if guru_jurusan not in valid_jurusan:
        guru_jurusan = ''
    guru_mapel = request.GET.get('guru_mapel', '').strip()
    if guru_mapel not in mapel_options:
        guru_mapel = ''
    guru_jenis = request.GET.get('guru_jenis', '').strip()
    if guru_jenis not in ('produktif', 'umum'):
        guru_jenis = ''

    filtered_teacher_cards = []
    for item in teacher_cards:
        if guru_q and guru_q.lower() not in item['guru'].nama.lower():
            continue
        if guru_jurusan and int(guru_jurusan) not in item['jurusan_ids']:
            continue
        if guru_mapel and guru_mapel not in item['mapel_names']:
            continue
        if guru_jenis == 'produktif' and not item['guru'].is_produktif:
            continue
        if guru_jenis == 'umum' and item['guru'].is_produktif:
            continue
        filtered_teacher_cards.append(item)

    guru_paginator = Paginator(filtered_teacher_cards, 12)
    guru_page_obj = guru_paginator.get_page(request.GET.get('guru_page', 1))
    page_links = []
    for number in guru_paginator.get_elided_page_range(
        guru_page_obj.number, on_each_side=1, on_ends=1
    ):
        if number == guru_paginator.ELLIPSIS:
            page_links.append({'ellipsis': True})
        else:
            page_links.append({'ellipsis': False, 'number': number})

    guru_query_params = {
        'guru_q': guru_q,
        'guru_jurusan': guru_jurusan,
        'guru_mapel': guru_mapel,
        'guru_jenis': guru_jenis,
    }
    guru_query = urlencode({
        key: value for key, value in guru_query_params.items() if value
    })
    has_guru_filter = any(guru_query_params.values())
    active_guru_filter_count = sum(
        1 for value in guru_query_params.values() if value
    )

    return render(request, 'profil/struktur_sekolah.html', {
        'roots': roots,
        'stats': stats,
        'kaprodi': kaprodi,
        'pimpinan_root': pimpinan_root,
        'waka_nodes': waka_nodes,
        'jurusan_units': jurusan_units,
        'teacher_cards': list(guru_page_obj.object_list),
        'guru_total': guru_paginator.count,
        'guru_all_count': len(teacher_cards),
        'guru_filters': {
            'q': guru_q,
            'jurusan': guru_jurusan,
            'mapel': guru_mapel,
            'jenis': guru_jenis,
        },
        'guru_jurusan_options': jurusan_options,
        'guru_mapel_options': mapel_options,
        'guru_query': guru_query,
        'has_guru_filter': has_guru_filter,
        'active_guru_filter_count': active_guru_filter_count,
        'guru_page_obj': guru_page_obj,
        'guru_page_links': page_links,
        'tata_usaha': tata_usaha,
        'tata_usaha_staff': tata_usaha_staff,
    })


def fasilitas(request):
    """View untuk halaman fasilitas laboratorium"""
    page_number = request.GET.get('page', '1')
    cache_key = cache_key_for('fasilitas', page_number)
    cached_data = cache.get(cache_key)
    
    if cached_data:
        context = cached_data
    else:
        laboratorium_list = FasilitasLab.objects.select_related('jurusan').prefetch_related('peralatan').all().order_by('nama_lab', 'id')
        paginator = Paginator(laboratorium_list, 6)
        page_obj = paginator.get_page(page_number)
        context = {'page_obj': page_obj}
        cache.set(cache_key, context, 3600)
    return render(request, 'profil/fasilitas.html', context)

def berita(request):
    """View untuk halaman daftar berita dengan filter, pencarian, dan paginasi server-side"""
    search_query = request.GET.get('search', '')
    kategori_filter = request.GET.get('kategori', '')
    page_number = request.GET.get('page', '1')

    cache_key = cache_key_for('berita', search_query, kategori_filter, page_number)
    cached_data = cache.get(cache_key)
    
    if cached_data and 'page_obj' in cached_data:
        context = cached_data
    else:
        berita_list = news.objects.select_related('category').all().order_by('-created_at')
        kategori_list = newsCategory.objects.all()
        
        if kategori_filter:
            berita_list = berita_list.filter(category__slug=kategori_filter)
        
        if search_query:
            berita_list = berita_list.filter(
                Q(title__icontains=search_query) | 
                Q(content__icontains=search_query) |
                Q(category__name__icontains=search_query)
            ).distinct()
        
        paginator = Paginator(berita_list, 7)
        page_obj = paginator.get_page(page_number)
        page_items = list(page_obj.object_list)
        
        context = {
            'page_obj': page_obj,
            'berita_utama': page_items[0] if page_items else None,
            'berita_lainnya': page_items[1:],
            'kategori_list': kategori_list,
        }
        
        cache.set(cache_key, context, 3600)

    is_partial = request.headers.get('X-Requested-With') == 'fetch'
    template_name = 'berita/_berita_results.html' if is_partial else 'berita/berita.html'
    response = render(request, template_name, context)
    response['Vary'] = 'X-Requested-With'
    return response

def detail_berita(request, slug):
    """View untuk detail berita dengan increment view count"""
    berita_detail = get_object_or_404(
        news.objects.select_related('category', 'tim_redaksi'),
        slug=slug,
    )
    if berita_detail.tim_redaksi_id:
        berita_detail.anggota_aktif = list(
            berita_detail.tim_redaksi.anggota.filter(aktif=True).order_by(
                'urutan', 'id'
            )
        )
    else:
        berita_detail.anggota_aktif = []
    
    news.objects.filter(slug=slug).update(view_count=F('view_count') + 1)
    
    berita_terkait = news.objects.filter(category=berita_detail.category).exclude(slug=slug).order_by('-created_at')[:3]
    berita_terbaru = news.objects.exclude(slug=slug).order_by('-created_at')[:3]
    berita_trending = news.objects.exclude(slug=slug).order_by('-view_count')[:5]
    berita_sebelumnya = news.objects.filter(created_at__lt=berita_detail.created_at).order_by('-created_at').first()
    berita_selanjutnya = news.objects.filter(created_at__gt=berita_detail.created_at).order_by('created_at').first()
    
    context = {
        'berita': berita_detail,
        'berita_terkait': berita_terkait,
        'berita_terbaru': berita_terbaru,
        'berita_trending': berita_trending,
        'berita_sebelumnya': berita_sebelumnya,
        'berita_selanjutnya': berita_selanjutnya,
    }
    return render(request, 'berita/detail_berita.html', context)


def download_pengumuman_file(request, file_id):
    file_obj = get_object_or_404(FilePengumuman, download_token=file_id)
    
    try:
        file_path = os.path.realpath(file_obj.file.path)
        media_root = os.path.realpath(settings.MEDIA_ROOT)
        
        if not (file_path == media_root or file_path.startswith(media_root + os.sep)):
            raise Http404("File tidak ditemukan.")
        
        # Buka file untuk di-download
        response = FileResponse(file_obj.file.open('rb'))
        
        # Update counter download tanpa save() agar sinyal post_save tidak
        # mengosongkan seluruh cache halaman.
        update_fields = {
            'download_count': F('download_count') + 1,
            'last_downloaded': timezone.now(),
        }
        if request.user.is_authenticated:
            update_fields['last_downloaded_by'] = request.user
        FilePengumuman.objects.filter(pk=file_obj.pk).update(**update_fields)
        
        # Set header untuk download
        filename = os.path.basename(file_obj.file_name()) or 'lampiran'
        filename = filename.replace('\r', '').replace('\n', '').replace('"', '')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        return response
        
    except Http404:
        raise
    except Exception:
        messages.error(request, 'Terjadi kesalahan saat mengunduh file.')
        raise Http404("File tidak ditemukan.")

def pengumuman_view(request):
    """View untuk halaman pengumuman dengan filter, pencarian, dan statistik download"""
    search_query = request.GET.get('search', '')
    category_name = request.GET.get('category', '')
    page_number = request.GET.get('page', '1')

    cache_key = cache_key_for('pengumuman', search_query, category_name, page_number)
    cached_data = cache.get(cache_key)
    
    if cached_data:
        context = cached_data
    else:
        pengumuman_list = (
            Pengumuman.objects.select_related('category')
            .prefetch_related('files')
            .all()
            .order_by('-created_at')
        )
        pengumuman_penting = (
            Pengumuman.objects.filter(penting=True)
            .select_related('category')
            .prefetch_related('files')
            .order_by('-created_at')[:5]
        )
        
        if search_query:
            pengumuman_list = pengumuman_list.filter(
                Q(judul__icontains=search_query) | 
                Q(deskripsi__icontains=search_query) |
                Q(category__nama__icontains=search_query)
            )
        
        pengumuman_category = categoryPengumuman.objects.all().order_by('nama')
        
        if category_name:
            pengumuman_list = pengumuman_list.filter(category__nama__iexact=category_name)
        
        pengumuman_file = pengumuman_list.filter(files__isnull=False).distinct().order_by('-created_at')

        file_stats = FilePengumuman.objects.filter(pengumuman__in=pengumuman_list).aggregate(
            total_files=models.Count('id'),
            total_downloads=Sum('download_count')
        )
        
        most_downloaded_file = FilePengumuman.objects.filter(
            pengumuman__in=pengumuman_list
        ).order_by('-download_count').first()

        paginator = Paginator(pengumuman_list, 6)
        page_obj = paginator.get_page(page_number)

        context = {
            'pengumuman_list': page_obj,
            'search_query': search_query,
            'pengumuman_penting': pengumuman_penting,
            'pengumuman_category': pengumuman_category,
            'pengumuman_file': pengumuman_file,
            'total_files': file_stats['total_files'] or 0,
            'total_downloads': file_stats['total_downloads'] or 0,
            'most_downloaded_file': most_downloaded_file,
        }
        
        cache.set(cache_key, context, 3600)
    return render(request, 'pengumuman/pengumuman.html', context)

def detail_pengumuman(request, slug):
    """View untuk detail pengumuman dengan increment view count"""
    pengumuman_detail = get_object_or_404(Pengumuman, slug=slug)
    
    Pengumuman.objects.filter(slug=slug).update(view_count=F('view_count') + 1)
    
    pengumuman_terkait = Pengumuman.objects.filter(category=pengumuman_detail.category).exclude(slug=slug).order_by('-created_at')[:3]
    pengumuman_sebelumnya = Pengumuman.objects.filter(created_at__lt=pengumuman_detail.created_at).order_by('-created_at').first()
    pengumuman_selanjutnya = Pengumuman.objects.filter(created_at__gt=pengumuman_detail.created_at).order_by('created_at').first()
    
    context = {
        'pengumuman': pengumuman_detail,
        'pengumuman_terkait': pengumuman_terkait,
        'pengumuman_sebelumnya': pengumuman_sebelumnya,
        'pengumuman_selanjutnya': pengumuman_selanjutnya,
    }
    return render(request, 'pengumuman/detail_pengumuman.html', context)


def ektrakurikuler(request):
    """View untuk halaman ekstrakurikuler dengan filter, pencarian, dan paginasi"""
    kategori_filter = request.GET.get('kategori')
    search_query = request.GET.get('search')
    page_number = request.GET.get('page', '1')
    
    cache_key = cache_key_for('ektrakurikuler', kategori_filter, search_query, page_number)
    cached_data = cache.get(cache_key)
    
    if cached_data:
        context = cached_data
    else:
        ektra_list = ektra.objects.select_related('category').all().order_by('-created_at')
        ektra_utama = ektra_list.first() if ektra_list.exists() else None
        kategori_list = ektraCategory.objects.all()
        
        if kategori_filter:
            ektra_list = ektra_list.filter(category__slug=kategori_filter)
        
        if search_query:
            ektra_list = ektra_list.filter(title__icontains=search_query)
        
        paginator = Paginator(ektra_list.filter(type_ektra='Pilihan'), 8)
        page_obj = paginator.get_page(page_number)
        
        params = request.GET.copy()
        params.pop('page', None)
        querystring = f'{params.urlencode()}&' if params else ''
        
        context = {
            'ektra_list': ektra_list,
            'ektra_pilihan_list': page_obj,
            'ektra_wajib_list': ektra_list.filter(type_ektra='Wajib'),
            'ektra_utama': ektra_utama,
            'kategori_list': kategori_list,
            'count_ektra': ektra.objects.count(),
            'days': ['Semua', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Sabtu', 'Ahad'],
            'querystring': querystring,
        }
        
        cache.set(cache_key, context, 3600)
    return render(request, 'program/ektrakurikuler/ektrakurikuler.html', context)

def detail_ektrakurikuler(request, slug):
    """View untuk detail ekstrakurikuler dengan increment view count"""
    ektra_detail = get_object_or_404(
        ektra.objects.select_related('category'), slug=slug
    )
    
    ektra.objects.filter(slug=slug).update(view_count=F('view_count') + 1)
    
    ektra_terkait = (
        ektra.objects.select_related('category')
        .filter(category=ektra_detail.category)
        .exclude(slug=slug)
        .order_by('-created_at')[:3]
    )
    ektra_sebelumnya = (
        ektra.objects.select_related('category')
        .filter(created_at__lt=ektra_detail.created_at)
        .order_by('-created_at')
        .first()
    )
    ektra_selanjutnya = (
        ektra.objects.select_related('category')
        .filter(created_at__gt=ektra_detail.created_at)
        .order_by('created_at')
        .first()
    )
    
    context = {
        'ektra': ektra_detail,
        'ektra_terkait': ektra_terkait,
        'ektra_sebelumnya': ektra_sebelumnya,
        'ektra_selanjutnya': ektra_selanjutnya,
    }
    return render(request, 'program/ektrakurikuler/detail_ektrakurikuler.html', context)


def jadwal_kelas(request):
    kelas_list = list(
        Kelas.objects.filter(aktif=True)
        .select_related('jurusan')
        .order_by('tingkat', 'nama', 'id')
    )
    selected_kelas = select_kelas(kelas_list, request.GET.get('kelas'))
    hari_ini = get_hari_ini()
    hari_terpilih = request.GET.get('hari')
    if hari_terpilih not in HARI_PELAJARAN:
        hari_terpilih = hari_ini if hari_ini in HARI_PELAJARAN else 'Senin'

    jadwal_list = []
    if selected_kelas:
        jadwal_list = list(
            selected_kelas.jadwal.filter(hari=hari_terpilih)
            .select_related('mata_pelajaran', 'guru')
            .order_by('jam_mulai', 'id')
        )

    context = {
        'kelas_list': kelas_list,
        'selected_kelas': selected_kelas,
        'hari_list': HARI_PELAJARAN,
        'hari_terpilih': hari_terpilih,
        'hari_ini': hari_ini,
        'jadwal_list': jadwal_list,
    }
    return render(request, 'jadwal_kelas/jadwal_kelas.html', context)


def program_studi(request):
    """View untuk halaman program studi/jurusan"""
    cache_key = 'program_studi_data'
    cached_data = cache.get(cache_key)
    
    if cached_data:
        context = cached_data
    else:
        foto_kegiatan = Prefetch(
            'galeri',
            queryset=GaleriFoto.objects.filter(
                jenis=GaleriFoto.Jenis.KEGIATAN,
                halaman=GaleriFoto.Halaman.JURUSAN,
                section=GaleriFoto.Section.GALERI,
            ),
            to_attr='foto_kegiatan_list',
        )
        jurusan_list = (
            Jurusan.objects.prefetch_related(
                'testimoni_alumni', 'kompetensi', 'prospek_karir', 'mitra_industri',
                foto_kegiatan,
            )
            .annotate(guru_total=Count('guru', distinct=True), lab_total=Count('laboratorium', distinct=True))
            .all()
        )
        jurusan_utama = Jurusan.objects.all()[:4]
        mitra_context = build_mitra_marquee(
            MitraIndustri.objects.select_related('jurusan').order_by('nama', 'id')
        )
        
        context = {
            'jurusan_list': jurusan_list, 
            'jurusan_utama': jurusan_utama,
            **mitra_context,
        }
        cache.set(cache_key, context, 3600)
    
    return render(request, 'program/jurusan/jurusan.html', context)


def mikrotik_academy(request):
    """View untuk halaman MikroTik Academy"""
    trainers = list(TrainerMikroTik.objects.filter(aktif=True).order_by('urutan', 'id'))
    hero_trainer = next((trainer for trainer in trainers if trainer.image), None)
    return render(
        request,
        'program/mikrotik_academy.html',
        {'trainers': trainers, 'hero_trainer': hero_trainer},
    )


def program_studi_detail(request, slug):
    """View untuk detail program studi/jurusan"""
    jurusan_detail = get_object_or_404(
        Jurusan.objects.prefetch_related(
            'testimoni_alumni', 'kompetensi', 'fasilitas', 'prospek_karir', 'sertifikasi', 'mitra_industri'
        ).annotate(
            guru_total=Count('guru', distinct=True),
            lab_total=Count('laboratorium', distinct=True),
        ),
        slug=slug,
    )
    jurusan_lainnya = Jurusan.objects.exclude(id=jurusan_detail.id)[:3]
    foto_kegiatan = GaleriFoto.objects.filter(
        jenis=GaleriFoto.Jenis.KEGIATAN,
        halaman=GaleriFoto.Halaman.JURUSAN,
        section=GaleriFoto.Section.GALERI,
        jurusan=jurusan_detail,
    )
    foto_jurusan = {
        'hero': jurusan_detail.galeri.filter(
            halaman=GaleriFoto.Halaman.JURUSAN,
            section=GaleriFoto.Section.HERO,
        )[:2],
        'galeri': foto_kegiatan[:6],
    }
    guru_produktif = jurusan_detail.guru.filter(is_produktif=True).prefetch_related('mata_pelajaran').order_by('nama')
    context = {
        'jurusan': jurusan_detail,
        'jurusan_lainnya': jurusan_lainnya,
        'foto_jurusan': foto_jurusan,
        'guru_produktif': guru_produktif,
    }
    return render(request, 'program/jurusan/detail_jurusan.html', context)

def _tautan_lokasi_dari_kontak(kontak_sosial_aktif):
    for item in kontak_sosial_aktif:
        url = (item.url or '').strip()
        if item.nama == 'Lokasi' or 'google.com/maps' in url.lower() or 'maps.google' in url.lower():
            return url
    return None


def _kontak_context():
    identitas_sekolah = IdentitasSekolah.objects.first()
    kontak_sosial_aktif = list(KontakSosial.objects.filter(aktif=True).order_by('id'))
    return {
        'identitas_sekolah': identitas_sekolah,
        'kontak_sosial_aktif': kontak_sosial_aktif,
        'tautan_lokasi': _tautan_lokasi_dari_kontak(kontak_sosial_aktif),
    }


def kontak(request):
    """View untuk halaman kontak dengan form email"""
    if request.method == 'POST':
        nama = (request.POST.get('nama') or '').replace('\r', '').replace('\n', '')
        email = (request.POST.get('email') or '').replace('\r', '').replace('\n', '')
        telepon = (request.POST.get('telepon') or '').replace('\r', '').replace('\n', '')
        subjek = (request.POST.get('subjek') or '').replace('\r', '').replace('\n', '')
        pesan_user = request.POST.get('pesan')

        if not nama or not email or not pesan_user:
            messages.error(request, 'Mohon lengkapi data yang wajib diisi.')
            return render(request, 'kontak/kontak.html', _kontak_context())

        subject_email = f"[Website Contact] {subjek} - {nama}"
        message_body = f"""
Anda menerima pesan baru dari formulir kontak website.

Detail Pengirim:
Nama    : {nama}
Email   : {email}
Telepon : {telepon}
Subjek  : {subjek}

Pesan:
{pesan_user}
-------------------------------------------------------
"""

        try:
            from_email = getattr(settings, 'EMAIL_HOST_USER', 'noreply@smknuruljadid.sch.id')
            identitas_sekolah = IdentitasSekolah.objects.first()
            recruit_email = (getattr(settings, 'RECIPIENT_ADDRESS', '') or '').strip()
            if not recruit_email and identitas_sekolah is not None:
                recruit_email = (identitas_sekolah.email or '').strip()
            if not recruit_email:
                raise ValueError('Tujuan email formulir kontak belum dikonfigurasi.')

            email_msg = EmailMessage(
                subject=subject_email,
                body=message_body,
                from_email=from_email,
                to=[recruit_email],
                reply_to=[email],
            )
            email_msg.send(fail_silently=False)
            messages.success(request, 'Pesan Anda berhasil dikirim! Terima kasih telah menghubungi kami.')
        except Exception:
            # Konteks sengaja minimal: isi pesan, nama, email, dan telepon pengirim adalah data pribadi.
            logger.exception('Gagal mengirim email formulir kontak')
            messages.error(request, 'Maaf, terjadi kesalahan saat mengirim pesan. Silakan coba lagi nanti.')

    return render(request, 'kontak/kontak.html', _kontak_context())

def global_search(request):
    """View untuk pencarian global di seluruh konten website"""
    query = request.GET.get('q', '')
    results = []
    
    if query:
        news_results = news.objects.filter(
            Q(title__icontains=query) | Q(content__icontains=query)
        ).distinct()
        for item in news_results:
            results.append({
                'title': item.title,
                'url': f'/berita/{item.slug}/',
                'category': 'Berita',
                'description': item.content or '',
                'date': item.created_at,
                'image': item.image.url if item.image else None
            })
            
        announcement_results = Pengumuman.objects.filter(
            Q(judul__icontains=query) | Q(deskripsi__icontains=query)
        ).distinct()
        for item in announcement_results:
            results.append({
                'title': item.judul,
                'url': f'/pengumuman/{item.slug}/',
                'category': 'Pengumuman',
                'description': item.deskripsi or '',
                'date': item.created_at,
                'image': None
            })

        jurusan_results = Jurusan.objects.filter(
            Q(nama__icontains=query) | Q(deskripsi_lengkap__icontains=query)
        ).distinct()
        for item in jurusan_results:
            results.append({
                'title': item.nama,
                'url': f'/program-studi/{item.slug}/',
                'category': 'Jurusan',
                'description': item.deskripsi_lengkap or '',
                'date': item.created_at,
                'image': item.gambar_utama.url if item.gambar_utama else None,
                'logo': item.logo.url if item.logo else None,
            })

        ektra_results = ektra.objects.filter(
            Q(title__icontains=query) | Q(content__icontains=query)
        ).distinct()
        for item in ektra_results:
            results.append({
                'title': item.title,
                'url': f'/ektrakurikuler/{item.slug}/',
                'category': 'Ekstrakurikuler',
                'description': item.content or '',
                'date': item.created_at,
                'image': item.image.url if item.image else None
            })

    context = {
        'query': query,
        'results': results,
        'total_results': len(results),
    }
    
    page_number = request.GET.get('page', '1')
    paginator = Paginator(results, 9)
    context['page_obj'] = paginator.get_page(page_number)
    
    params = request.GET.copy()
    params.pop('page', None)
    context['querystring'] = f'{params.urlencode()}&' if params else ''
    
    return render(request, 'search_results.html', context)


def radja_chat(request):
    """Proxy publik ke Gemini; API key tetap di server dan konteks dari database."""
    if request.method != "POST":
        response = JsonResponse({"error": "Metode tidak diizinkan."}, status=405)
        response["Allow"] = "POST"
        return response

    try:
        body = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"error": "Format permintaan tidak valid."}, status=400)
    if not isinstance(body, dict):
        return JsonResponse({"error": "Format permintaan tidak valid."}, status=400)

    message = body.get("message")
    if not isinstance(message, str):
        return JsonResponse({"error": "Pesan wajib berupa teks."}, status=400)
    message = message.strip()
    if not message:
        return JsonResponse({"error": "Pesan tidak boleh kosong."}, status=400)
    if len(message) > radja.MAX_MESSAGE_LENGTH:
        return JsonResponse(
            {
                "error": (
                    f"Pesan maksimal {radja.MAX_MESSAGE_LENGTH} karakter."
                )
            },
            status=400,
        )

    history = body.get("history", [])
    if history is None:
        history = []
    if not isinstance(history, list):
        return JsonResponse({"error": "Riwayat percakapan tidak valid."}, status=400)
    if len(history) > radja.MAX_HISTORY_MESSAGES:
        history = history[-radja.MAX_HISTORY_MESSAGES:]

    consent = body.get("consent") is True

    try:
        reply = radja.answer_radja(message, history)
    except radja.RadjaConfigError:
        logger.warning("Chatbot Radja dipanggil tanpa GEMINI_API_KEY.")
        return JsonResponse(
            {
                "error": (
                    "Radja belum dikonfigurasi. Silakan hubungi sekolah melalui "
                    "halaman Kontak."
                )
            },
            status=503,
        )
    except radja.RadjaServiceError:
        return JsonResponse(
            {
                "error": (
                    "Maaf, Radja sedang tidak dapat menjawab. Silakan coba lagi "
                    "nanti atau hubungi sekolah melalui halaman Kontak."
                )
            },
            status=503,
        )
    if consent:
        try:
            radja.record_radja_chat_log(message, reply)
        except Exception:
            logger.exception("Gagal menyimpan log riset Radja.")
    return JsonResponse({"reply": reply})


def admin_dashboard_api(request):
    if request.method != "GET":
        return JsonResponse({"detail": "Metode tidak diizinkan."}, status=405)
    if (
        not request.user.is_authenticated
        or not request.user.is_active
        or not request.user.is_staff
    ):
        return JsonResponse({"detail": "Akses admin diperlukan."}, status=403)
    response = JsonResponse(build_admin_dashboard_data())
    response["Cache-Control"] = "no-store"
    return response


def error_400(request, exception=None):
    """Halaman kesalahan 400: Permintaan tidak dapat diproses."""
    return render(request, "errors/400.html", status=400)


def error_403(request, exception=None):
    """Halaman kesalahan 403: Akses ditolak."""
    return render(request, "errors/403.html", status=403)


def error_404(request, exception=None):
    """Halaman kesalahan 404: Halaman tidak ditemukan."""
    return render(request, "errors/404.html", status=404)


def error_500(request):
    """Halaman kesalahan 500: Kesalahan server internal."""
    return render(request, "errors/500.html", status=500)
