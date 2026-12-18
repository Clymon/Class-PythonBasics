'use strict';
const slides = [...document.querySelectorAll('.slide')];
const deck = document.querySelector('.deck');
const counter = document.querySelector('#counter');
const prev = document.querySelector('#prev');
const next = document.querySelector('#next');
let current = 0;
function show(index) {
  current = Math.max(0, Math.min(slides.length - 1, index));
  slides.forEach((slide, i) => {
    slide.classList.toggle('active', i === current);
    slide.setAttribute('aria-hidden', String(i !== current));
  });
  counter.textContent = `${current + 1} / ${slides.length}`;
  prev.disabled = current === 0;
  next.disabled = current === slides.length - 1;
  const url = new URL(location.href);
  url.searchParams.set('slide', String(current + 1));
  history.replaceState(null, '', url);
}
function resize() {
  const scale = Math.min(innerWidth / 1280, Math.max(1, innerHeight - 56) / 720);
  deck.style.transform = `scale(${scale})`;
}
prev.addEventListener('click', () => show(current - 1));
next.addEventListener('click', () => show(current + 1));
document.addEventListener('keydown', event => {
  if (event.target.closest('input, textarea, select, [contenteditable]')) return;
  if (event.target.closest('button') && [' ', 'Enter'].includes(event.key)) return;
  if (['ArrowRight', 'PageDown', ' ', 'ArrowLeft', 'PageUp', 'Home', 'End'].includes(event.key)) {
    event.preventDefault();
    if (['ArrowRight', 'PageDown', ' '].includes(event.key)) show(current + 1);
    if (['ArrowLeft', 'PageUp'].includes(event.key)) show(current - 1);
    if (event.key === 'Home') show(0);
    if (event.key === 'End') show(slides.length - 1);
  }
});
window.addEventListener('resize', resize);
const requested = Number(new URL(location.href).searchParams.get('slide'));
show(Number.isInteger(requested) && requested > 0 ? requested - 1 : 0);
resize();
// 步进仅展示源稿中声明的执行快照；切页后保留本页演示进度。
document.querySelectorAll('.stepper').forEach(stepper => {
  const frames = [...stepper.querySelectorAll('.step-frame')];
  const previous = stepper.querySelector('[data-step-prev]');
  const following = stepper.querySelector('[data-step-next]');
  function step(delta) {
    const index = Math.max(0, Math.min(frames.length - 1, Number(stepper.dataset.stepIndex) + delta));
    stepper.dataset.stepIndex = String(index);
    frames.forEach((frame, i) => { frame.hidden = i !== index; });
    stepper.querySelector('.step-count').textContent = `${index + 1} / ${frames.length}`;
    previous.disabled = index === 0;
    following.disabled = index === frames.length - 1;
  }
  previous.addEventListener('click', () => step(-1));
  following.addEventListener('click', () => step(1));
  step(0);
});
document.querySelectorAll('.programming').forEach(panel => {
  function highlight(line) {
    panel.querySelectorAll('[data-code-line]').forEach(row => row.classList.toggle('linked', row.dataset.codeLine === line));
    panel.querySelectorAll('[data-output-line]').forEach(row => row.classList.toggle('linked', row.dataset.outputLine === line));
  }
  panel.addEventListener('pointerover', event => {
    const row = event.target.closest('[data-code-line], [data-output-line]');
    if (row) highlight(row.dataset.codeLine || row.dataset.outputLine);
  });
  panel.addEventListener('pointerleave', () => highlight(''));
  panel.addEventListener('focusin', event => {
    const row = event.target.closest('[data-code-line]');
    if (row) highlight(row.dataset.codeLine);
  });
  panel.addEventListener('focusout', () => highlight(''));
});
// 操作图按步骤切换；显示的是标明来源的官方截图，不模拟软件操作。
document.querySelectorAll('.operation-gallery').forEach(gallery => {
  const buttons=[...gallery.querySelectorAll('[data-shot-select]')];
  const frames=[...gallery.querySelectorAll('[data-shot-frame]')];
  buttons.forEach(button=>button.addEventListener('click',()=>{
    const index=button.dataset.shotSelect;
    buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
    frames.forEach(frame=>{frame.hidden=frame.dataset.shotFrame!==index;});
  }));
});
