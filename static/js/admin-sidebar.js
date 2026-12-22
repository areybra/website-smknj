/**
 * Jazzmin Admin Scripting: Hash tabs fix + Sidebar grouping
 */

/* ===== Hash tabs ===== */
function activateTabFromHash() {
    var hash = window.location.hash;
    if (!hash) return;
    var $tabLink = $('.nav-tabs a[href="' + hash + '"]');
    if ($tabLink.length > 0) {
        $tabLink.tab('show');
    } else {
        var $tabById = $('.nav-tabs a[href="' + hash + '-tab"]');
        if ($tabById.length > 0) {
            $tabById.tab('show');
        }
    }
}

/* ===== Sidebar grouping (slug = URL admin model) ===== */
const SIDEBAR_GROUPS = [
    {
        label: 'Profil Sekolah',
        items: ['identitassekolah', 'visimisi', 'struktursekolah', 'kataalumni']
    },
    {
        label: 'Beranda',
        items: ['schoolstatistics', 'layanan', 'kontaksosial', 'galerifoto']
    },
    {
        label: 'Program & Akademik',
        items: ['jurusan', 'matapelajaran', 'mitraindustri', 'ektra', 'ektracategory']
    },
    {
        label: 'Berita & Pengumuman',
        items: ['news', 'newscategory', 'pengumuman', 'categorypengumuman']
    },
    {
        label: 'Guru & Kesiswaan',
        items: ['staffdanguru', 'siswa']
    },
    {
        label: 'Sarana & Fasilitas',
        items: ['fasilitaslab']
    }
];

function getModelSlug(href) {
    if (!href) return null;
    const parts = href.split('?')[0].split('/').filter(Boolean);
    const appIndex = parts.indexOf('otak_aplikasi');
    return appIndex !== -1 && parts[appIndex + 1] ? parts[appIndex + 1].toLowerCase() : null;
}

function applyGrouping() {
    const $sidebar = $('.main-sidebar .nav-sidebar');
    if (!$sidebar.length) return;

    $sidebar.find('.sidebar-group-header').remove();
    $sidebar.children('.nav-header').remove();

    const $items = $sidebar.children('li.nav-item').filter(function () {
        return getModelSlug($(this).children('a.nav-link').attr('href'));
    });

    const itemBySlug = new Map();
    $items.each(function () {
        const slug = getModelSlug($(this).children('a.nav-link').attr('href'));
        if (slug) itemBySlug.set(slug, $(this));
    });

    $items.detach();

    function appendGroup(label, $nodes) {
        if (!$nodes.length) return;
        const $header = $('<li class="nav-item sidebar-group-header"></li>');
        $header.html('<p class="nav-header text-xs text-muted font-weight-bold text-uppercase px-3 py-2 mb-0">' + label + '</p>');
        $sidebar.append($header);
        $nodes.forEach(function ($node) {
            $sidebar.append($node);
        });
    }

    const used = new Set();
    SIDEBAR_GROUPS.forEach(function (group) {
        const $nodes = [];
        group.items.forEach(function (slug) {
            if (itemBySlug.has(slug)) {
                $nodes.push(itemBySlug.get(slug));
                used.add(slug);
            }
        });
        appendGroup(group.label, $nodes);
    });

    const $remaining = [];
    itemBySlug.forEach(function ($node, slug) {
        if (!used.has(slug)) $remaining.push($node);
    });
    appendGroup('Lainnya', $remaining);
}

$(document).ready(function () {
    activateTabFromHash();
    $(window).on('hashchange', activateTabFromHash);
    applyGrouping();
});
