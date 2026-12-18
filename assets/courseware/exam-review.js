const drawer = document.querySelector('#drawer');
function openDrawer(menu) {
  const slide = document.querySelector('.active.slide');
  drawer.querySelector('h2').textContent = menu ? '题型目录' : slide.querySelector('h1').textContent;
  const source = menu ? document.querySelector('#menu') : slide.querySelector('template');
  drawer.querySelector('.index').replaceChildren(source.content.cloneNode(true));
  drawer.showModal();
}
document.querySelector('#toc').onclick = () => openDrawer(true);
document.querySelector('#notes').onclick = () => openDrawer(false);
document.querySelectorAll('dialog').forEach(d => d.onkeydown = event => event.stopPropagation());
document.querySelectorAll('tbody').forEach(body => {
  body.lastElementChild.classList.add('selected');
  body.querySelectorAll('tr').forEach(row => {
    row.onclick = () => {
      body.querySelector('.selected').classList.remove('selected');
      row.classList.add('selected');
      body.closest('table').nextElementSibling.textContent = row.querySelector('button').dataset.trace;
    };
  });
});
document.addEventListener('click', async event => {
  const b = event.target.closest('button');
  if (!b) return;
  const slide = b.closest('.slide');
  if (b.hasAttribute('data-jump')) {
    drawer.close();
    show(Number(b.dataset.jump));
  }
  if (b.hasAttribute('data-answer')) slide.querySelector('dialog').showModal();
  if (b.hasAttribute('data-fill-toggle')) {
    const open = slide.querySelector('[data-fill]').hidden;
    slide.querySelector('[data-normal]').hidden = open;
    slide.querySelector('[data-fill]').hidden = !open;
    b.setAttribute('aria-expanded',String(open));
    b.textContent = open ? '收起填空' : '关键行填空';
  }
  if (b.hasAttribute('data-copy')) {
    const label = b.textContent;
    let ok = true;
    try {
      await navigator.clipboard.writeText(b.dataset.copy);
    } catch {
      const field = document.createElement('textarea');
      field.value = b.dataset.copy;
      field.style.position = 'fixed';
      (b.closest('dialog') || document.body).append(field);
      field.select();
      ok = document.execCommand('copy');
      field.remove();
      b.focus();
    }
    b.textContent = ok ? '已复制' : '请手动复制';
    setTimeout(() => { b.textContent = label; }, 1400);
  }
});
