/* ===========================================================
   app.js — Dashboard Application Logic
   =========================================================== */

// ---- DOM Helpers ----
const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);

// ---- Fetch Helper ----
async function fetchJSON(url) {
  const response = await fetch(url);
  return response.json();
}

/* ===========================================================
   Theme Toggle
   =========================================================== */
function initThemeToggle() {
  const themeBtn = $('#themeToggle');

  themeBtn.addEventListener('click', () => {
    document.body.classList.toggle('light-mode');
    const isLight = document.body.classList.contains('light-mode');
    themeBtn.textContent = isLight ? '☀️' : '🌙';

    // Update existing Chart.js instances for new theme colours
    Object.values(Chart.instances).forEach((chart) => {
      const gridColor = isLight ? 'rgba(0,0,0,.07)' : 'rgba(255,255,255,.06)';
      const tickColor = isLight ? '#475569' : '#94a3b8';

      if (chart.options.scales.x) {
        chart.options.scales.x.grid.color = gridColor;
        chart.options.scales.x.ticks.color = tickColor;
      }
      if (chart.options.scales.y) {
        chart.options.scales.y.grid.color = gridColor;
        chart.options.scales.y.ticks.color = tickColor;
      }
      chart.update('none');
    });
  });
}

/* ===========================================================
   Live Clock
   =========================================================== */
function initClock() {
  function update() {
    const now = new Date();
    $('#current-date').textContent = now.toLocaleDateString('en-US', {
      weekday: 'long', year: 'numeric', month: 'long', day: 'numeric',
    });
    $('#live-clock').textContent = now.toLocaleTimeString('en-US', {
      hour: '2-digit', minute: '2-digit', second: '2-digit',
    });
  }

  update();
  setInterval(update, 1000);
}

/* ===========================================================
   Particle Canvas Animation
   =========================================================== */
function initParticles() {
  const canvas = $('#particle-canvas');
  const ctx = canvas.getContext('2d');
  let W, H;

  function resize() {
    W = canvas.width = canvas.parentElement.offsetWidth;
    H = canvas.height = canvas.parentElement.offsetHeight;
  }

  resize();
  window.addEventListener('resize', resize);

  const dots = Array.from({ length: 60 }, () => ({
    x: Math.random() * 2000,
    y: Math.random() * 800,
    r: Math.random() * 2 + 0.5,
    dx: (Math.random() - 0.5) * 0.3,
    dy: (Math.random() - 0.5) * 0.3,
    a: Math.random() * 0.35 + 0.1,
  }));

  function draw() {
    ctx.clearRect(0, 0, W, H);
    dots.forEach((d) => {
      d.x += d.dx;
      d.y += d.dy;
      if (d.x < 0 || d.x > W) d.dx *= -1;
      if (d.y < 0 || d.y > H) d.dy *= -1;
      ctx.beginPath();
      ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(79,138,255,${d.a})`;
      ctx.fill();
    });
    requestAnimationFrame(draw);
  }

  draw();
}

/* ===========================================================
   KPI Counter Animation
   =========================================================== */
function animateCounter(el, target, prefix = '', suffix = '', duration = 1600) {
  const start = performance.now();
  const isFloat = target % 1 !== 0;

  function step(now) {
    const progress = Math.min((now - start) / duration, 1);
    const ease = 1 - Math.pow(1 - progress, 3);   // ease-out cubic
    const value = ease * target;
    el.textContent = prefix + (isFloat ? value.toFixed(2) : Math.round(value)).toLocaleString() + suffix;
    if (progress < 1) requestAnimationFrame(step);
  }

  requestAnimationFrame(step);
}

/* ===========================================================
   Chart.js — Global Defaults & Helpers
   =========================================================== */
const GRID_COLOR = 'rgba(255,255,255,.06)';

function setupChartDefaults() {
  Chart.defaults.color = '#94a3b8';
  Chart.defaults.font.family = "'Inter',system-ui,sans-serif";
  Chart.defaults.plugins.tooltip.backgroundColor = 'rgba(10,10,15,.92)';
  Chart.defaults.plugins.tooltip.titleColor = '#e2e8f0';
  Chart.defaults.plugins.tooltip.bodyColor = '#cbd5e1';
  Chart.defaults.plugins.tooltip.borderWidth = 1;
  Chart.defaults.plugins.tooltip.cornerRadius = 10;
  Chart.defaults.plugins.tooltip.padding = 12;
  Chart.defaults.plugins.legend.display = false;
}

function defaultScales(xTitle, yTitle) {
  return {
    x: {
      grid: { color: GRID_COLOR },
      ticks: { color: '#94a3b8', maxRotation: 45, font: { size: 11 } },
      title: { display: !!xTitle, text: xTitle || '', color: '#64748b' },
    },
    y: {
      grid: { color: GRID_COLOR },
      ticks: { color: '#94a3b8', font: { size: 11 } },
      title: { display: !!yTitle, text: yTitle || '', color: '#64748b' },
      beginAtZero: true,
    },
  };
}

function horizontalScales() {
  return {
    x: { grid: { color: GRID_COLOR }, ticks: { color: '#94a3b8', font: { size: 11 } }, beginAtZero: true },
    y: { grid: { color: 'transparent' }, ticks: { color: '#94a3b8', font: { size: 11 } } },
  };
}

function makeGradient(ctx, c1, c2, vertical = true) {
  const gradient = vertical
    ? ctx.createLinearGradient(0, 0, 0, ctx.canvas.height)
    : ctx.createLinearGradient(0, 0, ctx.canvas.width, 0);
  gradient.addColorStop(0, c1);
  gradient.addColorStop(1, c2);
  return gradient;
}

/* ===========================================================
   IntersectionObserver — Scroll-reveal for Chart Cards
   =========================================================== */
function initScrollReveal() {
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.15 }
  );

  $$('.chart-card[data-observe]').forEach((card) => observer.observe(card));
}

/* ===========================================================
   Active Sidebar Link on Scroll
   =========================================================== */
function initSidebarScroll() {
  const sections = [
    'hero', 'kpis', 'revenue-trend', 'products',
    'geography', 'time-analysis', 'customers', 'orders',
  ];

  window.addEventListener('scroll', () => {
    let current = sections[0];
    sections.forEach((id) => {
      const el = document.getElementById(id);
      if (el && window.scrollY >= el.offsetTop - 200) current = id;
    });
    $$('.sidebar a').forEach((a) => {
      a.classList.toggle('active', a.dataset.section === current);
    });
  }, { passive: true });
}

/* ===========================================================
   Loading Screen Progress
   =========================================================== */
const TOTAL_API_CALLS = 9;
let loadedCount = 0;

function tickLoader() {
  loadedCount++;
  $('#loader-bar').style.width = (loadedCount / TOTAL_API_CALLS * 100) + '%';
  if (loadedCount >= TOTAL_API_CALLS) {
    setTimeout(() => $('#loader').classList.add('hide'), 400);
  }
}

/* ===========================================================
   Chart Rendering Functions
   =========================================================== */

function renderMonthlyRevenue(data) {
  const ctx = $('#chartMonthlyRevenue').getContext('2d');
  const grad = makeGradient(ctx, 'rgba(79,138,255,.45)', 'rgba(79,138,255,.02)');

  new Chart(ctx, {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [{
        data: data.data, fill: true, backgroundColor: grad,
        borderColor: '#4f8aff', borderWidth: 2.5, tension: 0.4,
        pointRadius: 3, pointBackgroundColor: '#4f8aff', pointHoverRadius: 6,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      animation: { duration: 1400, easing: 'easeOutQuart' },
      plugins: { tooltip: { borderColor: '#4f8aff' } },
      scales: defaultScales('Month', 'Revenue (£)'),
    },
  });
}

function renderTopProducts(data) {
  const ctx = $('#chartTopProducts').getContext('2d');
  const grad = makeGradient(ctx, '#a855f7', '#ec4899', false);

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.labels,
      datasets: [{ data: data.data, backgroundColor: grad, borderRadius: 6, barThickness: 18 }],
    },
    options: {
      responsive: true, maintainAspectRatio: false, indexAxis: 'y',
      animation: { duration: 1200 },
      plugins: { tooltip: { borderColor: '#a855f7' } },
      scales: horizontalScales(),
    },
  });
}

function renderTopProductsRevenue(data) {
  const ctx = $('#chartTopProductsRev').getContext('2d');
  const grad = makeGradient(ctx, '#f97316', '#facc15', false);

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.labels,
      datasets: [{ data: data.data, backgroundColor: grad, borderRadius: 6, barThickness: 18 }],
    },
    options: {
      responsive: true, maintainAspectRatio: false, indexAxis: 'y',
      animation: { duration: 1200 },
      plugins: { tooltip: { borderColor: '#f97316' } },
      scales: horizontalScales(),
    },
  });
}

function renderCountry(data) {
  const ctx = $('#chartCountry').getContext('2d');

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.labels,
      datasets: [{
        data: data.data, backgroundColor: 'rgba(45,212,191,.7)',
        borderColor: '#2dd4bf', borderWidth: 1, borderRadius: 8, barThickness: 32,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      animation: { duration: 1200 },
      plugins: { tooltip: { borderColor: '#2dd4bf' } },
      scales: defaultScales('Country', 'Revenue (£)'),
    },
  });
}

function renderWeekday(data) {
  const colors = ['#4f8aff', '#6366f1', '#a855f7', '#d946ef', '#ec4899', '#f43f5e', '#f97316'];
  const ctx = $('#chartWeekday').getContext('2d');

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.labels,
      datasets: [{
        data: data.data,
        backgroundColor: colors.slice(0, data.labels.length),
        borderRadius: 8, barThickness: 36,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      animation: { duration: 1200 },
      plugins: { tooltip: { borderColor: '#a855f7' } },
      scales: defaultScales('Day', 'Revenue (£)'),
    },
  });
}

function renderHour(data) {
  const ctx = $('#chartHour').getContext('2d');
  const grad = makeGradient(ctx, 'rgba(250,204,21,.35)', 'rgba(250,204,21,.02)');

  new Chart(ctx, {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [{
        data: data.data, fill: true, backgroundColor: grad,
        borderColor: '#facc15', borderWidth: 2.5, tension: 0.4,
        pointRadius: 3, pointBackgroundColor: '#facc15', pointHoverRadius: 6,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      animation: { duration: 1400, easing: 'easeOutQuart' },
      plugins: { tooltip: { borderColor: '#facc15' } },
      scales: defaultScales('Hour', 'Revenue (£)'),
    },
  });
}

function renderCustomers(data) {
  const ctx = $('#chartCustomers').getContext('2d');
  const grad = makeGradient(ctx, '#ec4899', '#a855f7', false);

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.labels,
      datasets: [{ data: data.data, backgroundColor: grad, borderRadius: 6, barThickness: 22 }],
    },
    options: {
      responsive: true, maintainAspectRatio: false, indexAxis: 'y',
      animation: { duration: 1200 },
      plugins: { tooltip: { borderColor: '#ec4899' } },
      scales: horizontalScales(),
    },
  });
}

function renderMonthlyOrders(data) {
  const ctx = $('#chartMonthlyOrders').getContext('2d');

  new Chart(ctx, {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [{
        data: data.data, borderColor: '#6366f1', borderWidth: 2.5,
        borderDash: [6, 4], tension: 0.3, pointRadius: 5,
        pointBackgroundColor: '#6366f1', pointBorderColor: '#1e1b4b',
        pointBorderWidth: 2, pointHoverRadius: 8, fill: false,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      animation: { duration: 1400, easing: 'easeOutQuart' },
      plugins: { tooltip: { borderColor: '#6366f1' } },
      scales: defaultScales('Month', 'Orders'),
    },
  });
}

/* ===========================================================
   Main Initialisation — Fetch Data & Render
   =========================================================== */
async function initDashboard() {
  // KPIs
  fetchJSON('/api/kpis').then((d) => {
    animateCounter($('#kpi-revenue'),   d.total_revenue,   '£');
    animateCounter($('#kpi-orders'),    d.total_orders);
    animateCounter($('#kpi-customers'), d.total_customers);
    animateCounter($('#kpi-aov'),       d.avg_order_value, '£');
    tickLoader();
  });

  // Charts — fire all requests concurrently
  fetchJSON('/api/monthly-revenue')    .then((d) => { renderMonthlyRevenue(d);    tickLoader(); });
  fetchJSON('/api/top-products')       .then((d) => { renderTopProducts(d);       tickLoader(); });
  fetchJSON('/api/top-products-revenue').then((d) => { renderTopProductsRevenue(d);tickLoader(); });
  fetchJSON('/api/revenue-by-country') .then((d) => { renderCountry(d);           tickLoader(); });
  fetchJSON('/api/sales-by-weekday')   .then((d) => { renderWeekday(d);           tickLoader(); });
  fetchJSON('/api/sales-by-hour')      .then((d) => { renderHour(d);              tickLoader(); });
  fetchJSON('/api/top-customers')      .then((d) => { renderCustomers(d);         tickLoader(); });
  fetchJSON('/api/monthly-orders')     .then((d) => { renderMonthlyOrders(d);     tickLoader(); });
}

/* ===========================================================
   Boot
   =========================================================== */
setupChartDefaults();
initThemeToggle();
initClock();
initParticles();
initScrollReveal();
initSidebarScroll();
initDashboard();
