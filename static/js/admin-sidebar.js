/**
 * Jazzmin Admin Scripting: Hash tabs fix + Sidebar & menu pengelolaan grouping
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

/* ===== Kategori menu pengelolaan admin (slug = URL admin model) ===== */
const ADMIN_MENU_GROUPS = [
    {
        label: 'Profil Sekolah',
        items: ['identitassekolah', 'kataalumni']
    },
    {
        label: 'Beranda',
        items: ['schoolstatistics', 'layanan', 'kontaksosial', 'fotokegiatan', 'fototalent']
    },
    {
        label: 'Program & Akademik',
        items: ['jurusan', 'matapelajaran', 'kelas', 'mitraindustri', 'ektra', 'ektracategory']
    },
    {
        label: 'Berita',
        items: ['news', 'newscategory', 'timredaksi', 'anggotatimredaksi']
    },
    {
        label: 'Pengumuman',
        items: ['pengumuman', 'categorypengumuman']
    },
    {
        label: 'Guru & Staff',
        items: ['staffdanguru']
    },
    {
        label: 'Sarana & Fasilitas',
        items: ['fasilitaslab', 'peralatanlab']
    },
    {
        label: 'Chatbot Radja',
        items: ['radjafaq', 'radjachatlog']
    }
];

function getModelSlug(href) {
    if (!href) return null;
    const parts = href.split('?')[0].split('/').filter(Boolean);
    const appIndex = parts.indexOf('otak_aplikasi');
    return appIndex !== -1 && parts[appIndex + 1] ? parts[appIndex + 1].toLowerCase() : null;
}

function collectMenuGroups(itemBySlug) {
    const groups = [];
    const used = new Set();

    ADMIN_MENU_GROUPS.forEach(function (group) {
        const items = [];
        group.items.forEach(function (slug) {
            if (itemBySlug.has(slug)) {
                items.push(itemBySlug.get(slug));
                used.add(slug);
            }
        });
        if (items.length) {
            groups.push({ label: group.label, items: items });
        }
    });

    const remaining = [];
    itemBySlug.forEach(function (item, slug) {
        if (!used.has(slug)) remaining.push(item);
    });
    if (remaining.length) {
        groups.push({ label: 'Lainnya', items: remaining });
    }

    return groups;
}

function applySidebarGrouping() {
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
        if (slug) {
            $(this).removeAttr('data-sidebar-group').removeClass('d-none');
            itemBySlug.set(slug, $(this));
        }
    });

    const groups = collectMenuGroups(itemBySlug);
    $items.detach();

    groups.forEach(function (group, groupIndex) {
        const $header = $('<li class="nav-item sidebar-group-header"></li>');
        const $toggle = $('<button type="button" class="sidebar-group-toggle"></button>')
            .attr('aria-expanded', 'true')
            .attr('aria-controls', 'sidebar-group-' + groupIndex);

        $toggle.append(
            $('<span class="sidebar-group-label"></span>').text(group.label)
        );
        $toggle.append(
            $('<i class="fas fa-chevron-down sidebar-group-caret" aria-hidden="true"></i>')
        );
        $header.append($toggle);
        $sidebar.append($header);

        group.items.forEach(function ($node) {
            $node.attr('data-sidebar-group', groupIndex);
            $sidebar.append($node);
        });

        $toggle.on('click', function () {
            const isExpanded = $(this).attr('aria-expanded') === 'true';
            $(this).attr('aria-expanded', isExpanded ? 'false' : 'true');
            $sidebar
                .children('li.nav-item[data-sidebar-group="' + groupIndex + '"]')
                .toggleClass('d-none', isExpanded);
        });
    });
}

function applyTopMenuGrouping() {
    const $sidebar = $('.main-sidebar .nav-sidebar');

    $('.main-header .dropdown-menu').each(function () {
        const $menu = $(this);
        if ($menu.data('adminGrouped')) return;

        const $links = $menu.children('a.dropdown-item').filter(function () {
            return getModelSlug($(this).attr('href'));
        });
        if (!$links.length) return;

        const linkBySlug = new Map();
        $links.each(function () {
            const href = $(this).attr('href');
            const slug = getModelSlug(href);
            if (slug) {
                const $icon = $sidebar
                    .find('a.nav-link')
                    .filter(function () { return $(this).attr('href') === href; })
                    .find('i.nav-icon')
                    .first();
                if ($icon.length && !$(this).find('i').length) {
                    $(this).prepend($icon.clone().addClass('mr-2'));
                }
                linkBySlug.set(slug, $(this).detach());
            }
        });

        const groups = collectMenuGroups(linkBySlug);
        $menu.addClass('admin-menu-grouped');
        groups.forEach(function (group, groupIndex) {
            if (groupIndex > 0) {
                $menu.append('<div class="dropdown-divider"></div>');
            }
            $menu.append(
                $('<h6 class="dropdown-header admin-menu-group-label"></h6>').text(group.label)
            );
            group.items.forEach(function ($link) {
                $menu.append($link);
            });
        });
        $menu.data('adminGrouped', true);
    });
}

$(document).ready(function () {
    activateTabFromHash();
    $(window).on('hashchange', activateTabFromHash);
    applySidebarGrouping();
    applyTopMenuGrouping();
});
