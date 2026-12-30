(function(){
  var $ = function(s, r){ return (r || document).querySelector(s); }, $$ = function(s, r){ return [].slice.call((r || document).querySelectorAll(s)); };
  var root = document.documentElement, panel = root.classList.contains('panel');

  /* [?]로 여는 좁은 창: 실제 화면을 옆에 두고 보므로 순서·해결법을 먼저 둔다 */
  if(panel){
    var doc = $('.doc'), foot = $('.foot'), jump = $('.jump');
    if($('#steps')) ['parts','form'].forEach(function(id){ var s = document.getElementById(id); if(s) doc.insertBefore(s, foot); });
    if($('#steps') && $('#trouble')) $('#steps').after($('#trouble'));
    $$('.doc > section').forEach(function(s){
      var a = document.createElement('a'); a.href = '#' + s.id;
      a.textContent = s.id === 'steps' ? '순서' : $('h2', s).textContent; jump.appendChild(a);
    });
    $$('.doc a[href]').forEach(function(a){ var h = a.getAttribute('href'); if(/^\w+\.html/.test(h)) a.href = h.replace('.html', '.html?view=panel'); });
    $('.full').addEventListener('click', function(){ this.href = document.body.dataset.page + '.html' + location.hash; });
    var tabs = $$('a', jump), last;
    var mark = function(){
      var cur = tabs[0];
      tabs.forEach(function(a){ if($(a.getAttribute('href')).getBoundingClientRect().top < 130) cur = a; });
      if(scrollY > 0 && innerHeight + scrollY >= root.scrollHeight - 4) cur = tabs[tabs.length - 1];
      if(cur === last) return; last = cur;
      tabs.forEach(function(a){ a.classList.toggle('cur', a === cur); });
      jump.scrollLeft = cur.offsetLeft - (jump.clientWidth - cur.offsetWidth) / 2;
    };
    if(tabs.length < 2){ jump.style.display = 'none'; root.style.setProperty('--top', '48px'); }
    else { addEventListener('scroll', mark, {passive:true}); mark(); }
    if(location.hash){ var t = document.getElementById(location.hash.slice(1)); if(t) t.scrollIntoView(); }
  }

  /* 예전 가이드의 주소(#/i2 등)로 들어오면 같은 내용의 장으로 보낸다 */
  var old = { a1:'auto#form', a2:'auto#steps', a3:'auto#check', u1:'usim#form', u2:'usim#steps', u3:'usim#check', s0:'manual#map', s1:'manual#customer', s2:'manual#delivery', s3:'manual#payment',
    s4:'manual#gift', s5:'manual#product', s6:'manual#mnp', s7:'manual#steps', s8:'manual#attach', i1:'history#steps', i2:'history#which', i3:'history#voc', i4:'pay', fq:'messages' }[location.hash.replace(/^#\/?/, '')];
  if(old && document.body.dataset.page === 'index'){ old = old.split('#'); location.replace(old[0] + '.html' + (old[1] ? '#' + old[1] : '')); }

  /* 그림 크게 보기 + 표에 올리면 같은 번호가 커짐 */
  var dlg = $('#zoom');
  $$('.shot').forEach(function(shot){
    $('.open', shot).addEventListener('click', function(){
      var c = shot.cloneNode(true); $('.open', c).remove(); c.style.margin = '0 auto';
      var old = $('.shot', dlg); if(old) old.remove();
      dlg.appendChild(c); $('span', dlg).textContent = $('h1').textContent; dlg.showModal();
    });
    $$('tr[data-n]', shot.closest('section')).forEach(function(tr){
      var pin = $('.pin[data-n="' + tr.dataset.n + '"]', shot); if(!pin) return;
      tr.addEventListener('mouseenter', function(){ pin.classList.add('on'); });
      tr.addEventListener('mouseleave', function(){ pin.classList.remove('on'); });
    });
  });
  $('button', dlg).addEventListener('click', function(){ dlg.close(); });
  dlg.addEventListener('click', function(e){ if(e.target === dlg) dlg.close(); });

  /* 양식 복사 */
  var toast = $('.toast'), tm;
  function say(m){ toast.textContent = m; toast.classList.add('on'); clearTimeout(tm); tm = setTimeout(function(){ toast.classList.remove('on'); }, 1800); }
  function legacy(ta){ ta.hidden = false; ta.select(); var ok = document.execCommand('copy'); ta.hidden = true; return ok; }
  $$('.copy').forEach(function(b){
    b.addEventListener('click', function(){
      var ta = b.nextElementSibling, done = function(ok){ say(ok ? '복사했습니다' : '복사하지 못했습니다. 양식을 직접 선택해 복사해 주세요'); b.focus(); };
      if(navigator.clipboard && isSecureContext) navigator.clipboard.writeText(ta.value).then(function(){ done(true); }, function(){ done(legacy(ta)); });
      else done(legacy(ta));
    });
  });

  /* 휴대폰 목차 */
  var menu = $('.menu'), toc = $('#toc');
  function setMenu(o){
    root.style.setProperty('--tocTop', $('.top').getBoundingClientRect().bottom + 'px');
    toc.classList.toggle('open', o); menu.setAttribute('aria-expanded', o); menu.textContent = o ? '닫기' : '목차'; document.body.style.overflow = o ? 'hidden' : '';
  }
  menu.addEventListener('click', function(){ setMenu(!toc.classList.contains('open')); });
  toc.addEventListener('click', function(e){ if(e.target.closest('a')) setMenu(false); });

  /* 검색 */
  var q = $('#q'), res = $('#res'), on = -1;
  function norm(s){ return s.toLowerCase().replace(/[\s·()■◈◇□]/g, ''); }
  var data = (window.WG_INDEX || []).map(function(x){ return { u:x[0], t:x[1], p:x[2], s:x[3], nt:norm(x[1]), np:norm(x[2]), ns:norm(x[3]) }; });
  function hide(){ res.hidden = true; on = -1; q.setAttribute('aria-expanded', 'false'); q.removeAttribute('aria-activedescendant'); }
  function add(el, tag, text){ var n = document.createElement(tag); n.textContent = text; el.appendChild(n); return n; }
  function find(){
    var words = q.value.trim().split(/\s+/).map(norm).filter(Boolean);
    if(!words.length){ hide(); return; }
    var hits = [];
    data.forEach(function(d, i){
      var sc = 0;
      for(var k = 0; k < words.length; k++){
        var w = words[k], v = d.nt === w ? 30 : d.nt.indexOf(w) === 0 ? 14 : d.nt.indexOf(w) > -1 ? 10 : d.np.indexOf(w) > -1 ? 5 : d.ns.indexOf(w) > -1 ? 3 : 0;
        if(!v) return; sc += v;
      }
      hits.push([sc, i, d]);
    });
    hits.sort(function(a, b){ return b[0] - a[0] || a[1] - b[1]; });
    res.textContent = ''; on = -1;
    if(!hits.length) add(res, 'li', '찾는 내용이 없습니다. 더 짧은 낱말로 찾아보세요.').className = 'none';
    hits.slice(0, 12).forEach(function(h, i){
      var li = add(res, 'li', ''), a = add(li, 'a', ''); li.setAttribute('role', 'presentation');
      a.href = h[2].u; a.id = 'r' + i; a.tabIndex = -1; a.setAttribute('role', 'option');
      add(a, 'b', h[2].t); add(a, 'small', h[2].p + (h[2].s ? ' · ' + h[2].s.slice(0, 60) + (h[2].s.length > 60 ? '…' : '') : ''));
    });
    root.style.setProperty('--tocTop', $('.top').getBoundingClientRect().bottom + 'px');
    res.hidden = false; res.scrollTop = 0; q.setAttribute('aria-expanded', 'true');
  }
  $$('.try button').forEach(function(b){ b.addEventListener('click', function(e){ e.stopPropagation(); q.value = b.textContent; q.focus(); find(); }); });
  q.addEventListener('input', find); q.addEventListener('focus', find);
  q.addEventListener('keydown', function(e){
    var as = $$('a', res);
    if(e.key === 'Escape'){ hide(); return; }
    if(e.isComposing || res.hidden || !as.length) return;
    if(e.key === 'ArrowDown' || e.key === 'ArrowUp'){
      e.preventDefault(); on = (on + (e.key === 'ArrowDown' ? 1 : -1) + as.length) % as.length;
      as.forEach(function(a, i){ a.classList.toggle('on', i === on); }); as[on].scrollIntoView({block:'nearest'}); q.setAttribute('aria-activedescendant', as[on].id);
    } else if(e.key === 'Enter'){ e.preventDefault(); as[Math.max(on, 0)].click(); }
  });
  res.addEventListener('click', function(e){ if(e.target.closest('a')) hide(); });
  document.addEventListener('click', function(e){ if(!e.target.closest('.find')) hide(); });
})();
