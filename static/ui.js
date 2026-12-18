const slides = document.querySelectorAll('.slide');
if (slides.length) {
  const [prev, pause, next] = document.querySelectorAll('.tools button');
  let current = 0, timer;
  function show(step) {
    slides[current].hidden = true;
    current = (current + step + slides.length) % slides.length;
    slides[current].hidden = false;
  }
  function play(on) {
    clearInterval(timer);
    timer = on ? setInterval(() => show(1), 3000) : null;
    pause.textContent = on ? 'Ⅱ' : '▶';
    pause.setAttribute('aria-label', on ? 'Пауза' : 'Продолжить');
  }
  prev.onclick = () => {play(false); show(-1)};
  next.onclick = () => {play(false); show(1)};
  pause.onclick = () => play(!timer);
  play(true);
}
const art = document.querySelector('#art');
if (art) {
  art.onchange = () => document.querySelector('#preview').src = '/static/' + art.selectedOptions[0].dataset.img;
  art.onchange();
}
const toast = document.querySelector('.message');
if (toast) setTimeout(() => toast.remove(), 3500);
