(() => {
  const hint = document.querySelector('.date-hint');
  const messages = {
    en: 'Choose “Specific date preferred” to add a date.',
    es: 'Elige la opción de fecha específica para añadir una fecha.',
    bn: 'তারিখ যোগ করতে নির্দিষ্ট তারিখের বিকল্পটি বেছে নিন।',
    'zh-CN': '如需填写日期，请选择指定日期选项。'
  };
  function translateHint() {
    hint.textContent = messages[document.documentElement.lang] || messages.en;
  }
  translateHint();
  document.addEventListener('site-language-change', translateHint);

  // Content stays visible without scripting. Reveal each section only once.
  if (!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      observer.unobserve(entry.target);
      if (entry.boundingClientRect.top < 0 || entry.target.contains(document.activeElement)) continue;
      entry.target.classList.add('arriving');
      const last = entry.target.querySelector('img') || entry.target;
      last.addEventListener('animationend', () => entry.target.classList.remove('arriving'), {once:true});
    }
  }, {rootMargin:'0px 0px -24px 0px'});
  document.querySelectorAll('.section-head, #spaces .card, .occasion, #planning h2, .progress li, #connect h2')
    .forEach(element => observer.observe(element));
})();
