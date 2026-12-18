const reader=document.querySelector('#reader');
const article=reader.querySelector('article');
function display(title,content,zoom=false){
  reader.classList.toggle('zoom',zoom);
  reader.querySelector('h2').textContent=title;
  article.replaceChildren(content);
  hydrate(article);
  if(!reader.open) reader.showModal();
  reader.scrollTop=0;
}
function hydrate(root){
  for(const image of root.querySelectorAll('[data-picture]')){
    image.src=pictures[image.dataset.picture];
  }
}
hydrate(deck);
reader.onkeydown=event=>event.stopPropagation();
document.querySelector('#toc').onclick=()=>{
  const items=document.createDocumentFragment();
  slides.forEach((s,i)=>{
    const b=document.createElement('button');
    b.className='jump';
    const num=document.createElement('b');
    num.textContent=String(i+1).padStart(2,'0');
    b.append(num,s.querySelector('h1').textContent);
    if(i===current)b.setAttribute('aria-current','page');
    b.onclick=()=>{reader.close();show(i)};
    items.append(b);
  });
  display('本讲目录',items);
  article.querySelector('[aria-current]').scrollIntoView({block:'center'});
};
document.querySelector('#notes').onclick=()=>{
  const s=slides[current];
  display(s.querySelector('h1').textContent,s.querySelector('.notes').content.cloneNode(true));
};
document.addEventListener('click',event=>{
  const target=event.target, b=target.closest('button');
  if(target.matches('img')){
    if(reader.classList.contains('zoom'))reader.close();
    else display('原图',target.cloneNode(),true);
  }
  if(target.closest('.line'))target.closest('.line').classList.toggle('pinned');
  if(!b)return;
  if(b.hasAttribute('data-open'))display(b.textContent,b.nextElementSibling.content.cloneNode(true));
  if(b.hasAttribute('data-tab')){
    const group=b.closest('.tabs');
    for(const pane of group.querySelectorAll(':scope > [data-pane]'))pane.hidden=pane.dataset.pane!==b.dataset.tab;
    for(const btn of b.parentNode.children)btn.setAttribute('aria-pressed',String(btn===b));
  }
  if(b.hasAttribute('data-fill-toggle')&&b.closest('.stage')){
    const s=b.closest('.slide'),fill=s.querySelector('[data-fill]');
    fill.hidden=!fill.hidden;
    s.querySelector('[data-task]').hidden=!fill.hidden;
    b.textContent=fill.hidden?'关键行填空':'返回题目';
    b.setAttribute('aria-expanded',String(!fill.hidden));
  }
});
