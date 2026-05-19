/**
 * InternTrack — App JS
 */
document.addEventListener('DOMContentLoaded', function () {

  // ── Flash message dismiss ─────────────────────────────────────────────────
  document.querySelectorAll('.alert-close').forEach(btn => {
    btn.addEventListener('click', function () {
      const alert = this.closest('.alert');
      if (alert) {
        alert.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
        alert.style.opacity = '0';
        alert.style.transform = 'translateY(-4px)';
        setTimeout(() => alert.remove(), 300);
      }
    });
  });

  // Auto-dismiss all alerts after 4s
  document.querySelectorAll('.alert').forEach(alert => {
    setTimeout(() => {
      if (alert.parentNode) {
        alert.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
        alert.style.opacity = '0';
        alert.style.transform = 'translateY(-4px)';
        setTimeout(() => alert.remove(), 400);
      }
    }, 4000);
  });

  // ── Mobile sidebar toggle ─────────────────────────────────────────────────
  const sidebar  = document.getElementById('sidebar');
  const overlay  = document.getElementById('sidebar-overlay');
  const menuBtn  = document.getElementById('menu-toggle');

  function openSidebar() {
    sidebar?.classList.add('open');
    overlay?.classList.add('visible');
    document.body.style.overflow = 'hidden';
  }

  function closeSidebar() {
    sidebar?.classList.remove('open');
    overlay?.classList.remove('visible');
    document.body.style.overflow = '';
  }

  menuBtn?.addEventListener('click', openSidebar);
  overlay?.addEventListener('click', closeSidebar);

  // ── Active nav link ───────────────────────────────────────────────────────
  const path = window.location.pathname;
  document.querySelectorAll('.nav-item').forEach(link => {
    const href = link.getAttribute('href');
    if (href && href !== '/' && path.startsWith(href)) {
      link.classList.add('active');
    }
  });

  // ── Confirm dialogs ───────────────────────────────────────────────────────
  document.querySelectorAll('[data-confirm]').forEach(el => {
    el.addEventListener('click', function (e) {
      const msg = this.dataset.confirm || 'Are you sure?';
      if (!confirm(msg)) e.preventDefault();
    });
  });

  // ── Grade colour helper ───────────────────────────────────────────────────
  document.querySelectorAll('.grade-circle[data-grade]').forEach(el => {
    const g = parseInt(el.dataset.grade, 10);
    el.classList.remove('grade-high', 'grade-mid', 'grade-low');
    if (g >= 7)      el.classList.add('grade-high');
    else if (g >= 4) el.classList.add('grade-mid');
    else             el.classList.add('grade-low');
  });

  // ── Log entry character count ─────────────────────────────────────────────
  const logTextarea = document.querySelector('textarea[name="content"]');
  if (logTextarea) {
    const counter = document.createElement('div');
    counter.style.cssText = 'text-align:right;font-size:0.75rem;color:var(--text-muted);margin-top:4px;';
    logTextarea.parentNode.appendChild(counter);
    function updateCount() {
      const len = logTextarea.value.length;
      const min = 20, max = 3000;
      counter.textContent = `${len} / ${max} characters`;
      counter.style.color = len < min ? 'var(--danger)' : len > max * 0.9 ? 'var(--warning, #f59e0b)' : 'var(--text-muted)';
    }
    logTextarea.addEventListener('input', updateCount);
    updateCount();
  }

  // ── Back to top button ────────────────────────────────────────────────────
  const backToTop = document.getElementById('back-to-top');
  if (backToTop) {
    const scrollEl = document.querySelector('.main-content') || window;
    function onScroll() {
      const scrollY = scrollEl === window ? window.scrollY : scrollEl.scrollTop;
      backToTop.style.opacity = scrollY > 300 ? '1' : '0';
      backToTop.style.pointerEvents = scrollY > 300 ? 'auto' : 'none';
    }
    scrollEl.addEventListener('scroll', onScroll);
    backToTop.addEventListener('click', () => {
      scrollEl.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

});
