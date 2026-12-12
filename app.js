(function(){
  // active section in menu
  var links=[].slice.call(document.querySelectorAll('.toc a'));
  var secs=links.map(function(a){return document.querySelector(a.getAttribute('href'));}).filter(Boolean);
  if('IntersectionObserver' in window){
    var spy=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){links.forEach(function(a){a.classList.toggle('on',a.getAttribute('href')==='#'+e.target.id);});}});},{rootMargin:'-40% 0px -55% 0px'});
    secs.forEach(function(s){spy.observe(s);});
    // reveal on scroll
    var els=document.querySelectorAll('main h2, main h3, main figure, main .three>div, main .map article, main .reflect article, main .try, main .steps li');
    var rv=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');rv.unobserve(e.target);}});},{rootMargin:'0px 0px -8% 0px'});
    [].forEach.call(els,function(el){el.classList.add('reveal');rv.observe(el);});
  }
  // lightbox
  var lb=document.getElementById('lb'),lbImg=lb.querySelector('img'),lbCap=lb.querySelector('p');
  function close(){lb.hidden=true;document.body.style.overflow='';}
  document.querySelectorAll('main figure img').forEach(function(img){
    img.addEventListener('click',function(){
      var cap=img.closest('figure').querySelector('figcaption');
      lbImg.src=img.src;lbImg.alt=img.alt;lbCap.textContent=cap?cap.textContent:'';
      lb.hidden=false;document.body.style.overflow='hidden';
    });
  });
  lb.addEventListener('click',close);
  document.addEventListener('keydown',function(e){if(e.key==='Escape')close();});
  // try-it activities
  var tabs=document.querySelectorAll('.tab');
  tabs.forEach(function(t){t.addEventListener('click',function(){
    tabs.forEach(function(x){var on=x===t;x.classList.toggle('on',on);x.setAttribute('aria-selected',on);document.getElementById('p-'+x.dataset.p).hidden=!on;});
  });});
  document.querySelectorAll('.swatches').forEach(function(g){g.querySelectorAll('.sw').forEach(function(b){b.style.background=b.dataset.c;b.addEventListener('click',function(){g.querySelectorAll('.sw').forEach(function(x){x.classList.remove('on');});b.classList.add('on');});});});
  function load(k){try{return JSON.parse(localStorage.getItem('choices-'+k))||[];}catch(e){return [];}}
  function save(k,l){try{localStorage.setItem('choices-'+k,JSON.stringify(l));}catch(e){}}
  function rnd(a,b){return a+Math.random()*(b-a);}
  var PRESET={1:'Hope',4:'Curiosity',6:'Generosity',11:'Discovery'};
  var ICONS=['🌷','🐝','☀️','🐦','🌼','🍎','🦋','🌱','🌻','🐞','🌳','🌸'];
  var kinds={
    bed:{stage:document.querySelector('.bed'),
      make:function(t,c){return {t:t,c:c,x:rnd(8,92),h:Math.round(rnd(70,190))};},
      draw:function(l){var f=document.createElement('div');f.className='flower';f.style.left=l.x+'%';f.style.zIndex=300-l.h;
        var petals='';for(var i=0;i<6;i++){var a=i*60*Math.PI/180;petals+='<ellipse cx="'+(32+Math.cos(a)*17).toFixed(1)+'" cy="'+(32+Math.sin(a)*17).toFixed(1)+'" rx="15" ry="11" transform="rotate('+(i*60)+' '+(32+Math.cos(a)*17).toFixed(1)+' '+(32+Math.sin(a)*17).toFixed(1)+')" fill="'+l.c+'"/>';}
        f.innerHTML='<div class="head"><svg viewBox="0 0 64 64">'+petals+'<circle cx="32" cy="32" r="17" fill="#FFF6E5"/></svg><span></span></div><div class="stem" style="height:'+l.h+'px"></div>';
        f.querySelector('span').textContent=l.t;this.stage.appendChild(f);},
      reset:function(){this.stage.innerHTML='';}},
    tree:{stage:document.querySelector('.tree-stage'),
      make:function(t,c){var a=Math.random()*Math.PI*2,r=Math.sqrt(Math.random());return {t:t,c:c,x:50+Math.cos(a)*r*38,y:32+Math.sin(a)*r*24,rot:Math.round(rnd(-12,12))};},
      draw:function(l){var el=document.createElement('span');el.className='leaf';el.textContent=l.t;el.style.background=l.c;el.style.left=l.x+'%';el.style.top=l.y+'%';el.style.setProperty('--r',l.rot+'deg');this.stage.appendChild(el);},
      reset:function(){this.stage.querySelectorAll('.leaf').forEach(function(x){x.remove();});}},
    puz:{stage:document.querySelector('.puz'),
      init:function(){var h='';for(var i=0;i<12;i++){h+='<div class="pc'+(PRESET[i]?'':' blank')+'" data-i="'+i+'">'+(PRESET[i]?'<i>'+ICONS[i]+'</i><b>'+PRESET[i]+'</b>':'<b>your value</b>')+'</div>';}this.stage.innerHTML=h;},
      make:function(t){var b=this.stage.querySelector('.pc.blank');return b?{t:t,i:+b.dataset.i}:null;},
      draw:function(l,isNew){var pc=this.stage.querySelector('[data-i="'+l.i+'"]');if(!pc)return;pc.className='pc'+(isNew?' new':'');pc.innerHTML='<i>'+ICONS[l.i]+'</i><b></b>';pc.querySelector('b').textContent=l.t;},
      after:function(panel){var full=!this.stage.querySelector('.pc.blank');panel.querySelector('.done-msg').hidden=!full;panel.querySelector('form button[type=submit]').disabled=full;},
      reset:function(){this.init();}}
  };
  Object.keys(kinds).forEach(function(k){
    var K=kinds[k];if(!K.stage)return;var panel=document.getElementById('p-'+k),form=panel.querySelector('form'),input=form.querySelector('input'),clr=panel.querySelector('.clear');
    if(K.init)K.init();var list=load(k);list.forEach(function(l){K.draw(l,false);});clr.hidden=!list.length;if(K.after)K.after(panel);
    form.addEventListener('submit',function(e){e.preventDefault();var t=input.value.trim();if(!t)return;
      var sw=form.querySelector('.sw.on');var l=K.make(t,sw?sw.dataset.c:null);if(!l)return;list.push(l);save(k,list);K.draw(l,true);input.value='';clr.hidden=false;if(K.after)K.after(panel);});
    clr.addEventListener('click',function(){list=[];save(k,list);K.reset();clr.hidden=true;if(K.after)K.after(panel);});
  });
})();
// flip cards
(function(){
  var cards=document.querySelectorAll('main .three>div, main .map article, main .reflect article');
  [].forEach.call(cards,function(card){
    var front=document.createElement('div');front.className='face front';
    var back=document.createElement('div');back.className='face back';
    [].slice.call(card.childNodes).forEach(function(n){
      if(n.nodeType===1&&(n.tagName==='H3'||n.classList.contains('src')))front.appendChild(n);
      else back.appendChild(n);
    });
    var t=front.querySelector('h3');
    if(t){var bt=document.createElement('p');bt.className='back-title';bt.textContent=t.textContent;back.insertBefore(bt,back.firstChild);}
    var hint=document.createElement('span');hint.className='hint';hint.textContent='Tap to read';front.appendChild(hint);
    var inner=document.createElement('div');inner.className='flip-inner';inner.appendChild(front);inner.appendChild(back);
    card.appendChild(inner);card.classList.add('flip');
    card.setAttribute('role','button');card.setAttribute('tabindex','0');card.setAttribute('aria-pressed','false');
    function toggle(){var on=card.classList.toggle('flipped');card.setAttribute('aria-pressed',on?'true':'false');}
    card.addEventListener('click',toggle);
    card.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();toggle();}});
  });
})();
// navigation helpers
(function(){
  var bar=document.querySelector('.progress'),top=document.querySelector('.totop');
  function onScroll(){var h=document.documentElement,max=h.scrollHeight-h.clientHeight;if(bar)bar.style.width=(max>0?h.scrollTop/max*100:0)+'%';if(top)top.hidden=h.scrollTop<600;}
  window.addEventListener('scroll',onScroll,{passive:true});onScroll();
  // next-section links
  var links=[].slice.call(document.querySelectorAll('.toc a'));
  links.forEach(function(a,i){var sec=document.querySelector(a.getAttribute('href'));if(!sec)return;var n=links[i+1];
    var d=document.createElement('div');d.className='next';
    d.innerHTML=n?'<a href="'+n.getAttribute('href')+'"></a>':'<a href="#top">Back to the top ↑</a>';
    if(n)d.firstChild.textContent='Next: '+n.textContent+' →';sec.appendChild(d);});
  // keep active menu item visible on mobile
  var toc=document.querySelector('.toc');
  if(toc&&'MutationObserver' in window){new MutationObserver(function(){var on=toc.querySelector('a.on');if(on&&toc.scrollWidth>toc.clientWidth){toc.scrollTo({left:on.offsetLeft-20,behavior:'smooth'});}}).observe(toc,{subtree:true,attributes:true,attributeFilter:['class']});}
})();
