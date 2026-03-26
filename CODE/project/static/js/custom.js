(function ($) {
  "use strict";

  // PRE LOADER
  $(window).on('load', function() {
    $('.preloader').fadeOut(1000); // Fade out preloader after page load
  });

  // MENU
  $('.navbar-collapse a').on('click', function() {
    $(".navbar-collapse").collapse('hide'); // Hide navbar on mobile after click
  });

  $(window).scroll(function() {
    if ($(".navbar").offset().top > 50) {
      $(".navbar-fixed-top").addClass("top-nav-collapse");
    } else {
      $(".navbar-fixed-top").removeClass("top-nav-collapse");
    }
  });

  // HOME SLIDER & COURSES & CLIENTS
  $('.home-slider').owlCarousel({
    animateOut: 'fadeOut',
    items: 1,
    loop: true,
    dots: false,
    autoplayHoverPause: false,
    autoplay: true,
    smartSpeed: 1000,
  });

  $('.owl-courses').owlCarousel({
    animateOut: 'fadeOut',
    loop: true,
    autoplayHoverPause: false,
    autoplay: true,
    smartSpeed: 1000,
    dots: false,
    nav: true,
    navText: [
      '<i class="fa fa-angle-left"></i>',
      '<i class="fa fa-angle-right"></i>'
    ],
    responsiveClass: true,
    responsive: {
      0: {
        items: 1,
      },
      1000: {
        items: 3,
      }
    }
  });

  $('.owl-client').owlCarousel({
    animateOut: 'fadeOut',
    loop: true,
    autoplayHoverPause: false,
    autoplay: true,
    smartSpeed: 1000,
    responsiveClass: true,
    responsive: {
      0: {
        items: 1,
      },
      1000: {
        items: 3,
      }
    }
  });

  // SMOOTH SCROLL FOR SAME-PAGE LINKS
  $(function() {
    $('.custom-navbar a, #home a').on('click', function(event) {
      var $anchor = $(this);
      var href = $anchor.attr('href');

      // Check if the link is a same-page anchor (starts with #)
      if (href.startsWith('#') && href !== '#') {
        event.preventDefault(); // Prevent default only for anchor links
        var target = $(href);
        if (target.length) { // Ensure the target exists
          $('html, body').stop().animate({
            scrollTop: target.offset().top - 49
          }, 1000);
        }
      }
      // Links like /register, /login, /admin-login will follow default browser navigation
    });
  });

})(jQuery);