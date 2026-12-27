// Landing GSAP animations
document.addEventListener('DOMContentLoaded', () => {
  if (typeof gsap === 'undefined') return;
  gsap.registerPlugin(ScrollTrigger);

  // Hero entrance
  const tl = gsap.timeline();
  tl.from('.hero h1', { y: 24, opacity: 0, duration: .6, ease: 'power3.out' })
    .from('.hero .lead', { y: 16, opacity: 0, duration: .45 }, '-=.25')
    .from('.hero .btn', { y: 12, opacity: 0, stagger: .08, duration: .4 }, '-=.2')
    .from('.hero-card', { y: 18, opacity: 0, duration: .6, ease: 'back.out(1.2)' }, '-=.3');

  // Typed effect
  const words = ['Book an Appointment', 'SOS in 1 Tap', 'Track an Ambulance', 'AI Hospital Assistant'];
  let wi = 0, ci = 0, del = false;
  const el = document.querySelector('.typed');
  function tick() {
    if (!el) return;
    const w = words[wi];
    if (!del) { ci++; el.textContent = w.slice(0, ci); if (ci === w.length) { setTimeout(() => del = true, 1200); } }
    else { ci--; el.textContent = w.slice(0, ci); if (ci === 0) { del = false; wi = (wi + 1) % words.length; } }
    setTimeout(tick, del ? 32 : 90);
  }
  tick();

  // Reveal on scroll
  gsap.utils.toArray('.reveal').forEach(el => {
    gsap.to(el, { opacity: 1, y: 0, duration: .6, ease: 'power2.out', scrollTrigger: { trigger: el, start: 'top 86%' } });
  });
  gsap.utils.toArray('.feature-card').forEach((c, i) => {
    gsap.from(c, { y: 18, opacity: 0, duration: .5, delay: i * 0.04, scrollTrigger: { trigger: c, start: 'top 90%' } });
  });
  gsap.utils.toArray('.how-step').forEach((el, i) => {
    gsap.from(el, { x: -14, opacity: 0, duration: .5, delay: i * 0.08, scrollTrigger: { trigger: el, start: 'top 92%' } });
  });
  gsap.utils.toArray('.how-pill').forEach((el, i) => {
    gsap.from(el, { y: 14, opacity: 0, duration: .45, delay: i * 0.06, scrollTrigger: { trigger: el, start: 'top 90%' } });
  });
  // stepper line draw
  const line = document.querySelector('.stepper-line');
  if (line) {
    gsap.from(line, { scaleY: 0, transformOrigin: 'top center', duration: 1, ease: 'power2.out', scrollTrigger: { trigger: '.how-stepper', start: 'top 80%' } });
  }

  // Counters
  document.querySelectorAll('[data-count]').forEach(el => {
    const target = +el.dataset.count;
    ScrollTrigger.create({
      trigger: el,
      start: 'top 85%',
      once: true,
      onEnter: () => {
        const obj = { v: 0 };
        gsap.to(obj, { v: target, duration: 1.2, ease: 'power2.out', onUpdate: () => { el.textContent = Math.floor(obj.v).toLocaleString('en-IN'); } });
      }
    });
  });

  // Floating blobs parallax
  gsap.to('.blob-a', { y: -18, duration: 3, yoyo: true, repeat: -1, ease: 'sine.inOut' });
  gsap.to('.blob-b', { y: 14, duration: 3.2, yoyo: true, repeat: -1, ease: 'sine.inOut' });
});
