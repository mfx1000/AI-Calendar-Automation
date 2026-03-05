// Main JavaScript for Image2Calendar Landing Page

document.addEventListener('DOMContentLoaded', function() {
// Initialize all functionality
initFAQ();
initMobileMenu();
initScrollEffects();
initSmoothScrolling();
initZigzagAnimation();
});

// FAQ Accordion Functionality
function initFAQ() {
    const faqQuestions = document.querySelectorAll('.faq-question');

    faqQuestions.forEach(question => {
        question.addEventListener('click', function() {
            const faqItem = this.parentElement;
            const isActive = faqItem.classList.contains('active');

            // Close all FAQ items
            document.querySelectorAll('.faq-item').forEach(item => {
                item.classList.remove('active');
            });

            // Open clicked item if it wasn't active
            if (!isActive) {
                faqItem.classList.add('active');
            }
        });
    });
}

// Mobile Menu Toggle
function initMobileMenu() {
    const mobileToggle = document.querySelector('.mobile-menu-toggle');
    const navMenu = document.querySelector('.nav-menu');

    if (mobileToggle && navMenu) {
        mobileToggle.addEventListener('click', function() {
            navMenu.classList.toggle('active');
            this.classList.toggle('active');

            // Animate hamburger menu
            const spans = this.querySelectorAll('span');
            if (this.classList.contains('active')) {
                spans[0].style.transform = 'rotate(45deg) translate(5px, 5px)';
                spans[1].style.opacity = '0';
                spans[2].style.transform = 'rotate(-45deg) translate(7px, -6px)';
            } else {
                spans[0].style.transform = 'none';
                spans[1].style.opacity = '1';
                spans[2].style.transform = 'none';
            }
        });
    }
}

// Enhanced Video Lazy Loading with Progressive Loading
function initVideoLazyLoading() {
    const videoObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const video = entry.target;
                const src = video.dataset.src;

                if (src && !video.src && !video.getAttribute('data-loaded')) {
                    console.log('🎥 Loading video...');

                    // Set loading flag to prevent multiple loads
                    video.setAttribute('data-loaded', 'true');

                    // Remove poster after a short delay to show video loading
                    setTimeout(() => {
                        if (!video.paused || video.duration > 0) {
                            // Video is playing, remove poster
                            video.poster = '';
                        }
                    }, 100);

                    // Load the video
                    video.src = src;
                    video.load();

                    console.log('✅ Video loading initiated');
                }
            }
        });
    }, {
        threshold: 0.5, // Load when 50% of video is visible
        rootMargin: '50px' // Start loading 50px before video enters viewport
    });

    // Find and observe video element
    const videos = document.querySelectorAll('video[data-src]');
    videos.forEach(video => {
        videoObserver.observe(video);
        console.log('👀 Video observer activated');
    });
}

// Add CSS for video loading states
const videoLoadingStyles = `
.demo-video[data-loaded] {
    transition: opacity 0.3s ease;
}

.demo-video[poster]:not([data-loaded]):after {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: linear-gradient(45deg,
        rgba(255,255,255,0.8) 25%,
        transparent 25%,
        transparent 50%,
        rgba(255,255,255,0.8) 50%,
        rgba(255,255,255,0.8) 75%,
        transparent 75%);
    background-size: 20px 20px;
    animation: loading-stripe 1.5s infinite linear;
    pointer-events: none;
}

@keyframes loading-stripe {
    0% { background-position: 0 0; }
    100% { background-position: 40px 0; }
}

.demo-video[data-loaded]:not([poster]) {
    /* Remove loading animation when poster is gone */
}

.demo-video[data-loaded]:not([poster]):after {
    display: none;
}
`;

// Inject video loading styles
const videoStyleSheet = document.createElement('style');
videoStyleSheet.textContent = videoLoadingStyles;
document.head.appendChild(videoStyleSheet);

// Initialize video lazy loading after DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    initVideoLazyLoading();
});

// Scroll Effects and Animations
function initScrollEffects() {
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('fade-in-up');
            }
        });
    }, observerOptions);

    // Observe all sections for scroll animations
    const sections = document.querySelectorAll('section');
    sections.forEach(section => {
        observer.observe(section);
    });

    // Navbar background change on scroll
    const navbar = document.querySelector('.navbar');
    window.addEventListener('scroll', function() {
        if (window.scrollY > 100) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
    });
}

// Smooth Scrolling for Navigation Links
function initSmoothScrolling() {
    const navLinks = document.querySelectorAll('a[href^="#"]');

    navLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();

            const targetId = this.getAttribute('href').substring(1);
            const targetElement = document.getElementById(targetId);

            if (targetElement) {
                const offsetTop = targetElement.offsetTop - 80; // Account for fixed navbar

                window.scrollTo({
                    top: offsetTop,
                    behavior: 'smooth'
                });

                // Close mobile menu if open
                const navMenu = document.querySelector('.nav-menu');
                const mobileToggle = document.querySelector('.mobile-menu-toggle');

                if (navMenu && navMenu.classList.contains('active')) {
                    navMenu.classList.remove('active');
                    mobileToggle.classList.remove('active');

                    const spans = mobileToggle.querySelectorAll('span');
                    spans[0].style.transform = 'none';
                    spans[1].style.opacity = '1';
                    spans[2].style.transform = 'none';
                }
            }
        });
    });
}

// Add CSS for mobile menu animation
const mobileMenuStyles = `
.nav-menu.active {
    display: flex !important;
    position: absolute;
    top: 100%;
    left: 0;
    right: 0;
    background: white;
    flex-direction: column;
    padding: 2rem;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
    border-top: 1px solid #e9ecef;
}

.nav-menu.active .nav-link {
    margin-bottom: 1rem;
    padding: 0.5rem 0;
    border-bottom: 1px solid #f8f9fa;
}

.nav-menu.active .cta-button {
    margin-top: 1rem;
    justify-content: center;
}

.navbar.scrolled {
    background: rgba(255, 255, 255, 0.98) !important;
    box-shadow: 0 2px 20px rgba(0, 0, 0, 0.1);
}
`;

// Inject mobile menu styles
const styleSheet = document.createElement('style');
styleSheet.textContent = mobileMenuStyles;
document.head.appendChild(styleSheet);

// Performance optimization - lazy load images if needed
function lazyLoadImages() {
    const images = document.querySelectorAll('img[data-src]');

    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.dataset.src;
                    img.classList.remove('lazy');
                    imageObserver.unobserve(img);
                }
            });
        });

        images.forEach(img => imageObserver.observe(img));
    } else {
        // Fallback for browsers without IntersectionObserver
        images.forEach(img => {
            img.src = img.dataset.src;
        });
    }
}

// Initialize lazy loading
lazyLoadImages();

// Add loading animation for buttons
function addButtonLoading(button) {
    const originalText = button.innerHTML;
    button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Loading...';
    button.disabled = true;

    setTimeout(() => {
        button.innerHTML = originalText;
        button.disabled = false;
    }, 2000);
}

// Add loading effect to CTA buttons
const ctaButtons = document.querySelectorAll('.cta-button');
ctaButtons.forEach(button => {
    button.addEventListener('click', function(e) {
        if (this.href && this.href.startsWith('http')) {
            addButtonLoading(this);
        }
    });
});

// Analytics tracking (if needed)
function trackEvent(eventName, parameters = {}) {
    // Google Analytics 4 tracking
    if (typeof gtag !== 'undefined') {
        gtag('event', eventName, parameters);
    }

    // Cloudflare Analytics (if configured)
    // Additional tracking can be added here
}

// Track CTA clicks
document.addEventListener('click', function(e) {
    if (e.target.closest('.cta-button')) {
        trackEvent('cta_click', {
            button_text: e.target.closest('.cta-button').textContent.trim(),
            location: window.location.pathname
        });
    }
});

// Error handling
window.addEventListener('error', function(e) {
    console.error('JavaScript error:', e.error);
    // Could send error to analytics service
});

// Service Worker registration (for PWA if needed in future)
if ('serviceWorker' in navigator) {
    window.addEventListener('load', function() {
        // navigator.serviceWorker.register('/sw.js')
        //     .then(registration => console.log('SW registered'))
        //     .catch(error => console.log('SW registration failed'));
    });
}

// Accessibility improvements
function initAccessibility() {
    // Add keyboard navigation for FAQ
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' || e.key === ' ') {
            if (e.target.classList.contains('faq-question')) {
                e.preventDefault();
                e.target.click();
            }
        }
    });

    // Add focus indicators
    const focusableElements = document.querySelectorAll('a, button, .faq-question');
    focusableElements.forEach(element => {
        element.addEventListener('focus', function() {
            this.style.outline = '2px solid #007bff';
        });

        element.addEventListener('blur', function() {
            this.style.outline = 'none';
        });
    });
}

initAccessibility();

// Zigzag Animation for How It Works Section
function initZigzagAnimation() {
    const zigzagSteps = document.querySelectorAll('.zigzag-step');
    const zigzagArrows = document.querySelectorAll('.step-arrow-left, .step-arrow-right');

    if (zigzagSteps.length === 0) return;

    // Configure intersection observer for steps
    const stepObserverOptions = {
        threshold: 0.2,
        rootMargin: '0px 0px -100px 0px'
    };

    const stepObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry, index) => {
            if (entry.isIntersecting && !entry.target.classList.contains('animated')) {
                // Add delay for staggered animation (0.2s between each step)
                setTimeout(() => {
                    entry.target.classList.add('animated', 'visible');

                    // Add slide animation based on position
                    if (entry.target.classList.contains('step-left')) {
                        entry.target.style.transform = 'translateX(-30px)';
                        setTimeout(() => {
                            entry.target.style.transform = 'translateY(0)';
                        }, 200);
                    } else if (entry.target.classList.contains('step-right')) {
                        entry.target.style.transform = 'translateX(30px)';
                        setTimeout(() => {
                            entry.target.style.transform = 'translateY(0)';
                        }, 200);
                    }
                }, index * 200); // 200ms delay between steps
            }
        });
    }, stepObserverOptions);

    // Observe each zigzag step
    zigzagSteps.forEach(step => {
        stepObserver.observe(step);
    });

    // Separate observer for arrows with longer delay
    const arrowObserverOptions = {
        threshold: 0.15,
        rootMargin: '0px 0px -150px 0px'
    };

    const arrowObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry, index) => {
            if (entry.isIntersecting && !entry.target.classList.contains('arrow-animated')) {
                // Add delay after the respective step animation
                setTimeout(() => {
                    entry.target.classList.add('arrow-animated');
                }, (index + 1) * 200 + 400); // Delay after step animation
            }
        });
    }, arrowObserverOptions);

    // Observe each arrow
    zigzagArrows.forEach(arrow => {
        arrowObserver.observe(arrow);
    });

    // Add CSS for arrow animation states
    const zigzagAnimationStyles = `
    .zigzag-step.animated {
        transform: translateY(0) !important;
    }

    .step-arrow-left.arrow-animated,
    .step-arrow-right.arrow-animated {
        opacity: 1;
        animation-play-state: running !important;
    }

    /* Enhance hover animations */
    .zigzag-step:hover .step-number {
        transform: scale(1.05);
    }

    .zigzag-step:hover .step-icon {
        filter: drop-shadow(0 0 15px rgba(0, 123, 255, 0.8));
    }
    `;

    // Inject the additional styles
    const zigzagStyleSheet = document.createElement('style');
    zigzagStyleSheet.textContent = zigzagAnimationStyles;
    document.head.appendChild(zigzagStyleSheet);

    // Performance optimization - reduce animations on low-end devices
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    if (prefersReducedMotion.matches) {
        // Disable animations for users who prefer reduced motion
        zigzagSteps.forEach(step => {
            step.style.transition = 'none';
            step.classList.add('visible');
        });

        zigzagArrows.forEach(arrow => {
            arrow.style.animation = 'none';
            arrow.classList.add('arrow-animated');
        });
    }
}
