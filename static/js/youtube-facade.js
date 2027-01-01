(function () {
    'use strict';

    var facades = document.querySelectorAll('[data-video-facade]');
    facades.forEach(function (facade) {
        var button = facade.querySelector('[data-video-play]');
        if (!button) return;

        button.addEventListener('click', function () {
            var videoId = facade.getAttribute('data-video-id') || '';
            if (!videoId) return;

            var iframe = document.createElement('iframe');
            iframe.className = 'absolute inset-0 h-full w-full';
            iframe.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(videoId) + '?rel=0&autoplay=1&modestbranding=1';
            iframe.title = button.getAttribute('aria-label') || 'Video profil sekolah';
            iframe.setAttribute('frameborder', '0');
            iframe.setAttribute('allow', 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share');
            iframe.setAttribute('referrerpolicy', 'strict-origin-when-cross-origin');
            iframe.setAttribute('allowfullscreen', '');
            facade.replaceChildren(iframe);
        });
    });
})();
