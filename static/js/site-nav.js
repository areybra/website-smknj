document.addEventListener('DOMContentLoaded', function () {
    // Desktop Search Overlay Logic
    const searchToggle = document.getElementById('search-toggle');
    const searchOverlay = document.getElementById('desktop-search-overlay');
    const closeSearch = document.getElementById('close-search');
    const searchInput = document.getElementById('desktop-search-input');

    if (searchToggle && searchOverlay && closeSearch) {
        searchToggle.addEventListener('click', () => {
            searchOverlay.classList.remove('hidden');
            setTimeout(() => {
                searchInput.focus();
            }, 100);
        });

        closeSearch.addEventListener('click', () => {
            searchOverlay.classList.add('hidden');
            searchToggle.focus();
        });

        // Close with Escape key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && !searchOverlay.classList.contains('hidden')) {
                searchOverlay.classList.add('hidden');
                searchToggle.focus();
            }
        });
    }

    // Mobile Menu Logic
    const menuToggle = document.getElementById('mobile-menu-toggle');
    const mobileMenu = document.getElementById('mobile-menu');
    const menuIcon = document.getElementById('menu-icon');

    if (menuToggle && mobileMenu) {
        menuToggle.addEventListener('click', () => {
            const isHidden = mobileMenu.classList.contains('hidden');
            if (isHidden) {
                mobileMenu.classList.remove('hidden');
                menuIcon.textContent = 'close';
                menuToggle.setAttribute('aria-expanded', 'true');
                menuToggle.setAttribute('aria-label', 'Tutup menu navigasi');
                const firstLink = mobileMenu.querySelector('a, button');
                if (firstLink) firstLink.focus();
            } else {
                mobileMenu.classList.add('hidden');
                menuIcon.textContent = 'menu';
                menuToggle.setAttribute('aria-expanded', 'false');
                menuToggle.setAttribute('aria-label', 'Buka menu navigasi');
                menuToggle.focus();
            }
        });

        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && !mobileMenu.classList.contains('hidden')) {
                mobileMenu.classList.add('hidden');
                menuIcon.textContent = 'menu';
                menuToggle.setAttribute('aria-expanded', 'false');
                menuToggle.setAttribute('aria-label', 'Buka menu navigasi');
                menuToggle.focus();
            }
        });
    }

    // Desktop dropdowns: click toggle keeps aria-expanded in sync (hover/focus CSS unchanged)
    const desktopDropdowns = document.querySelectorAll('.desktop-dropdown-group');

    function closeDesktopDropdowns(except) {
        desktopDropdowns.forEach(function (group) {
            if (group === except) return;
            group.classList.remove('is-open');
            const btn = group.querySelector('.desktop-dropdown-toggle');
            if (btn) btn.setAttribute('aria-expanded', 'false');
        });
    }

    desktopDropdowns.forEach(function (group) {
        const toggle = group.querySelector('.desktop-dropdown-toggle');
        const menu = group.querySelector('.desktop-dropdown-menu');
        if (!toggle || !menu) return;

        toggle.addEventListener('click', function (e) {
            e.preventDefault();
            const willOpen = toggle.getAttribute('aria-expanded') !== 'true';
            closeDesktopDropdowns(group);
            group.classList.toggle('is-open', willOpen);
            toggle.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
        });

        group.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') {
                group.classList.remove('is-open');
                toggle.setAttribute('aria-expanded', 'false');
                toggle.focus();
            }
        });

        group.addEventListener('focusout', function (e) {
            if (!group.contains(e.relatedTarget)) {
                group.classList.remove('is-open');
                toggle.setAttribute('aria-expanded', 'false');
            }
        });
    });

    document.addEventListener('click', function (e) {
        if (!e.target.closest('.desktop-dropdown-group')) {
            closeDesktopDropdowns(null);
        }
    });

    // Generic mobile dropdown accordions (Tentang Kami, Program, Informasi)
    document.querySelectorAll('.mobile-dropdown-toggle').forEach(function (toggle) {
        toggle.addEventListener('click', function () {
            const menu = toggle.nextElementSibling;
            const icon = toggle.querySelector('.mobile-dropdown-icon');
            const isHidden = menu.classList.contains('hidden');

            // Close other open dropdowns
            document.querySelectorAll('.mobile-dropdown-menu').forEach(function (m) {
                if (m !== menu) {
                    m.classList.add('hidden');
                    if (m.previousElementSibling) {
                        m.previousElementSibling.setAttribute('aria-expanded', 'false');
                    }
                    const otherIcon = m.previousElementSibling &&
                        m.previousElementSibling.querySelector('.mobile-dropdown-icon');
                    if (otherIcon) otherIcon.style.transform = 'rotate(0deg)';
                }
            });

            if (isHidden) {
                menu.classList.remove('hidden');
                toggle.setAttribute('aria-expanded', 'true');
                if (icon) icon.style.transform = 'rotate(180deg)';
            } else {
                menu.classList.add('hidden');
                toggle.setAttribute('aria-expanded', 'false');
                if (icon) icon.style.transform = 'rotate(0deg)';
            }
        });
    });
});

// Handle floating pill on scroll with improved performance
const navbarPill = document.getElementById('navbar-pill');
const navContainer = document.getElementById('navbar-container');
let navbarScrolled = null;
let navbarTicking = false;

function applyNavbarState() {
    navbarTicking = false;
    if (!navbarPill || !navContainer) return;
    const isScrolled = window.scrollY > 20;
    if (isScrolled === navbarScrolled) return;
    navbarScrolled = isScrolled;

    if (isScrolled) {
        navbarPill.classList.add('shadow-xl', 'bg-surface');
        navbarPill.classList.remove('bg-surface/95');
        navContainer.classList.replace('h-16', 'h-14');
    } else {
        navbarPill.classList.remove('shadow-xl', 'bg-surface');
        navbarPill.classList.add('bg-surface/95');
        navContainer.classList.replace('h-14', 'h-16');
    }
}

function updateNavbar() {
    if (navbarTicking) return;
    navbarTicking = true;
    window.requestAnimationFrame(applyNavbarState);
}

// Initialize state on load
window.requestAnimationFrame(applyNavbarState);

window.addEventListener('scroll', updateNavbar, { passive: true });
