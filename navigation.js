(function () {
  'use strict';

  var MOBILE_NAV_MAX_WIDTH = 1023;

  function initialiseContactTracking() {
    if (document.documentElement.dataset.contactTrackingReady === 'true') return;
    document.documentElement.dataset.contactTrackingReady = 'true';

    document.addEventListener('click', function (event) {
      var link = event.target.closest('a[href]');
      if (!link) return;

      var destination;
      try { destination = new URL(link.href, window.location.href); }
      catch (_) { return; }
      if (destination.hostname !== 'wa.me' && destination.hostname !== 'api.whatsapp.com') return;

      // A click shows contact intent. It is not a confirmed conversation or a qualified lead.
      var location = link.id === 'floatingWhatsapp' ? 'floating_button'
        : link.closest('footer') ? 'footer'
        : link.id === 'contactWhatsapp' ? 'contact_section'
        : 'page_content';
      try {
        if (typeof window.gtag === 'function') {
          window.gtag('event', 'whatsapp_click', {
            contact_channel: 'whatsapp',
            link_location: location
          });
        }
      } catch (_) { /* Never prevent the contact link from opening. */ }
    });
  }

  function initialiseNavigation() {
    var nav = document.getElementById('mainNav');
    var hamburger = document.getElementById('hamburgerBtn');
    var links = document.getElementById('navLinks');

    if (!nav || !hamburger || !links || nav.dataset.navigationReady === 'true') {
      return;
    }

    nav.dataset.navigationReady = 'true';
    hamburger.type = 'button';
    hamburger.setAttribute('aria-controls', 'navLinks');
    hamburger.setAttribute('aria-expanded', 'false');

    var dropdowns = Array.from(links.querySelectorAll('details')).map(function (dropdown) {
      var trigger = dropdown.querySelector('summary');
      var hoverOpened = false;
      var hoverCloseTimer;

      function close(returnFocus) {
        window.clearTimeout(hoverCloseTimer);
        hoverOpened = false;
        if (!dropdown.open) return;
        dropdown.open = false;
        if (returnFocus) trigger.focus();
      }

      dropdown.addEventListener('pointerenter', function (event) {
        if (event.pointerType !== 'mouse' || window.innerWidth <= MOBILE_NAV_MAX_WIDTH) return;
        window.clearTimeout(hoverCloseTimer);
        if (dropdown.open) return;
        closeOtherDropdowns(dropdown);
        hoverOpened = true;
        dropdown.open = true;
      });

      dropdown.addEventListener('pointerleave', function (event) {
        if (event.pointerType !== 'mouse' || !hoverOpened) return;
        hoverCloseTimer = window.setTimeout(function () {
          if (dropdown.contains(document.activeElement) && document.activeElement !== trigger) return;
          close(false);
        }, 220);
      });

      dropdown.addEventListener('focusout', function (event) {
        if (hoverOpened && !dropdown.contains(event.relatedTarget) && !dropdown.matches(':hover')) {
          close(false);
        }
      });

      trigger.addEventListener('click', function (event) {
        if (!dropdown.open) closeOtherDropdowns(dropdown);
        if (!hoverOpened || !dropdown.open) return;
        window.clearTimeout(hoverCloseTimer);
        hoverOpened = false;
        if (event.detail > 0) event.preventDefault();
      });

      return { element: dropdown, close: close };
    });

    function closeOtherDropdowns(current) {
      dropdowns.forEach(function (dropdown) {
        if (dropdown.element !== current) dropdown.close(false);
      });
    }

    function setMenuOpen(isOpen, returnFocus) {
      if (!isOpen) closeOtherDropdowns();
      links.classList.toggle('active', isOpen);
      hamburger.classList.toggle('active', isOpen);
      nav.classList.toggle('menu-open', isOpen);
      hamburger.setAttribute('aria-expanded', String(isOpen));

      if (returnFocus) {
        hamburger.focus();
      }
    }

    function menuIsOpen() {
      return links.classList.contains('active');
    }

    /*
     * Capture the click so this controller safely supersedes older inline
     * hamburger handlers that still exist on some legacy static pages.
     */
    hamburger.addEventListener('click', function (event) {
      event.preventDefault();
      event.stopImmediatePropagation();
      setMenuOpen(!menuIsOpen(), false);
    }, true);

    links.addEventListener('click', function (event) {
      if (event.target.closest('a')) {
        setMenuOpen(false, false);
      }
    });

    document.addEventListener('click', function (event) {
      dropdowns.forEach(function (dropdown) {
        if (!dropdown.element.contains(event.target)) dropdown.close(false);
      });
      if (menuIsOpen() && !nav.contains(event.target)) {
        setMenuOpen(false, false);
      }
    });

    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') {
        var openDropdown = dropdowns.find(function (dropdown) { return dropdown.element.open; });
        if (openDropdown) {
          openDropdown.close(true);
          event.preventDefault();
        } else if (menuIsOpen()) {
          setMenuOpen(false, true);
          event.preventDefault();
        }
      }
    });

    var wasMobile = window.innerWidth <= MOBILE_NAV_MAX_WIDTH;
    window.addEventListener('resize', function () {
      var isMobile = window.innerWidth <= MOBILE_NAV_MAX_WIDTH;
      if (isMobile !== wasMobile) closeOtherDropdowns();
      wasMobile = isMobile;
      if (!isMobile && menuIsOpen()) {
        setMenuOpen(false, false);
      }
    });

    function updateScrolledState() {
      nav.classList.toggle('scrolled', window.scrollY > 50);
    }

    window.addEventListener('scroll', updateScrolledState, { passive: true });
    updateScrolledState();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      initialiseNavigation();
      initialiseContactTracking();
    }, { once: true });
  } else {
    initialiseNavigation();
    initialiseContactTracking();
  }
})();
