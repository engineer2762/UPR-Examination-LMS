/* Reusable UI components: tables, modals, forms, cards, tabs, print. Depends on main.js (UPR) + Bootstrap. */
(function(){
var U=window.UPR;U.pages={};U.root=document.body.dataset.root||'./';
var esc=U.esc=function(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};
U.$=function(s,r){return (r||document).querySelector(s)};
U.$$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
U.uniq=function(rows,k){var o={};rows.forEach(function(r){var v=typeof k==='function'?k(r):r[k];if(v!==''&&v!=null)o[v]=1});
 return Object.keys(o).sort(function(a,b){return (!isNaN(a)&&!isNaN(b))?a-b:(a<b?-1:a>b?1:0)})};
U.toast=function(msg,type){var c=document.getElementById('toastBox');if(!c){document.body.insertAdjacentHTML('beforeend','<div id="toastBox" class="toast-container position-fixed bottom-0 end-0 p-3" style="z-index:2000"></div>');c=document.getElementById('toastBox')}
 var el=document.createElement('div');el.className='toast align-items-center text-bg-'+(type||'success')+' border-0';el.innerHTML='<div class="d-flex"><div class="toast-body">'+msg+'</div><button class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div>';
 c.appendChild(el);var t=new bootstrap.Toast(el,{delay:4500});el.addEventListener('hidden.bs.toast',function(){el.remove()});t.show()};

U.table=function(o){
 var host=typeof o.el==='string'?document.querySelector(o.el):o.el;
 var scope=o.scope?(typeof o.scope==='string'?document.querySelector(o.scope):o.scope):null;
 var T={rows:o.rows||[],page:1,size:o.pageSize||10,sk:null,sd:1,cols:o.cols,o:o};
 host.innerHTML='<div class="table-responsive"><table class="table table-bordered table-hover align-middle mb-2 upr-table"><thead><tr></tr></thead><tbody></tbody></table></div><div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-2"><small class="text-muted t-info"></small><ul class="pagination pagination-sm mb-0"></ul></div>';
 var thr=host.querySelector('thead tr'),tb=host.querySelector('tbody'),info=host.querySelector('.t-info'),pg=host.querySelector('.pagination');
 thr.innerHTML=(o.select?'<th style="width:36px"><input type="checkbox" class="form-check-input t-all"></th>':'')+T.cols.map(function(c,i){var s=c.k&&!c.nosort;return '<th'+(s?' class="sortable" data-ci="'+i+'" style="cursor:pointer"':'')+'>'+c.t+(s?' <i class="bi bi-arrow-down-up small text-muted"></i>':'')+'</th>'}).join('');
 if(scope){U.$$('select[data-filter]',scope).forEach(function(s){if(s.options.length<=1){var k=s.dataset.filter;U.uniq(T.rows,function(r){return o.fv&&o.fv[k]?o.fv[k](r):r[k]}).forEach(function(v){s.add(new Option(v,v))})}})}
 function cell(c,r,i,ri){
  if(c.sr)return i+1;
  if(c.acts)return c.acts.map(function(a){var d=a.dis?a.dis(r):false;var b='<button type="button" class="btn btn-sm btn-outline-'+(a.c||'primary')+'" data-act="'+a.a+'" data-ri="'+ri+'"'+(d?' disabled':'')+'><i class="bi bi-'+a.i+'"></i>'+(a.l?' '+a.l:'')+'</button>';
   return '<span class="d-inline-block me-1 mb-1" title="'+esc(typeof d==='string'?d:a.t)+'">'+b+'</span>'}).join('');
  if(c.f)return c.f(r,i);
  var v=r[c.k];return c.badge?U.badge(v):esc(v)}
 T.filtered=function(){var rows=T.rows.slice();
  if(o.base)rows=rows.filter(o.base);
  if(scope){var se=U.$('[data-search]',scope),q=(se&&se.value||'').toLowerCase().trim();
   if(q)rows=rows.filter(function(r){return (o.skeys||Object.keys(r)).map(function(k){return r[k]}).join(' ').toLowerCase().indexOf(q)>-1});
   U.$$('select[data-filter]',scope).forEach(function(s){var v=s.value;if(!v)return;var k=s.dataset.filter;rows=rows.filter(function(r){return o.fx&&o.fx[k]?o.fx[k](r,v):String(r[k])===v})});
   U.$$('input[data-filter]',scope).forEach(function(s){var v=s.value.toLowerCase().trim();if(!v)return;var k=s.dataset.filter;rows=rows.filter(function(r){return String(r[k]).toLowerCase().indexOf(v)>-1})})}
  if(T.sk!==null){var c=T.cols[T.sk],g=c.sv||function(r){return r[c.k]};rows.sort(function(a,b){var x=g(a),y=g(b);return (x>y?1:x<y?-1:0)*T.sd})}
  else if(o.sort)rows.sort(o.sort);
  return rows};
 T.selected=function(){return T.rows.filter(function(r){return r.__sel})};
 T.draw=function(){var rows=T.filtered(),n=rows.length,pages=Math.max(1,Math.ceil(n/T.size));if(T.page>pages)T.page=pages;var st=(T.page-1)*T.size,part=rows.slice(st,st+T.size);
  tb.innerHTML=part.length?part.map(function(r,j){var ri=T.rows.indexOf(r);return '<tr class="'+(o.rowCls&&o.rowCls(r)||'')+'" data-ri="'+ri+'">'+(o.select?'<td><input type="checkbox" class="form-check-input t-sel"'+(r.__sel?' checked':'')+'></td>':'')+T.cols.map(function(c){return '<td'+(c.cls?' class="'+c.cls+'"':'')+'>'+cell(c,r,st+j,ri)+'</td>'}).join('')+'</tr>'}).join(''):'<tr><td colspan="'+(T.cols.length+(o.select?1:0))+'" class="text-center text-muted py-4">No records found.</td></tr>';
  info.textContent=n?('Showing '+(st+1)+' to '+(st+part.length)+' of '+n+' records'):'0 records';
  var h='<li class="page-item'+(T.page===1?' disabled':'')+'"><a class="page-link" href="#" data-pg="'+(T.page-1)+'">Prev</a></li>',last=0;
  for(var p=1;p<=pages;p++){if(pages>7&&p!==1&&p!==pages&&Math.abs(p-T.page)>1)continue;if(last&&p-last>1)h+='<li class="page-item disabled"><span class="page-link">…</span></li>';
   h+='<li class="page-item'+(p===T.page?' active':'')+'"><a class="page-link" href="#" data-pg="'+p+'">'+p+'</a></li>';last=p}
  h+='<li class="page-item'+(T.page===pages?' disabled':'')+'"><a class="page-link" href="#" data-pg="'+(T.page+1)+'">Next</a></li>';pg.innerHTML=pages>1?h:'';
  var all=host.querySelector('.t-all');if(all)all.checked=n>0&&rows.every(function(r){return r.__sel});
  o.onDraw&&o.onDraw(rows,T)};
 T.refresh=T.draw;T.setRows=function(r){T.rows=r;T.page=1;T.draw()};
 host.addEventListener('click',function(e){
  var b=e.target.closest('[data-act]');if(b){if(!b.disabled)o.on&&o.on[b.dataset.act]&&o.on[b.dataset.act](T.rows[+b.dataset.ri],T,b);return}
  var th=e.target.closest('th.sortable');if(th){var ci=+th.dataset.ci;if(T.sk===ci)T.sd*=-1;else{T.sk=ci;T.sd=1}T.draw();return}
  var pb=e.target.closest('[data-pg]');if(pb){e.preventDefault();T.page=+pb.dataset.pg;T.draw()}});
 host.addEventListener('change',function(e){var t=e.target;
  if(t.classList.contains('t-sel')){T.rows[+t.closest('tr').dataset.ri].__sel=t.checked;T.draw();o.onSelect&&o.onSelect(T.selected())}
  else if(t.classList.contains('t-all')){T.filtered().forEach(function(r){r.__sel=t.checked});T.draw();o.onSelect&&o.onSelect(T.selected())}});
 if(scope){scope.addEventListener('submit',function(e){e.preventDefault()});
  var rd=function(){T.page=1;T.draw()};scope.addEventListener('input',rd);scope.addEventListener('change',rd);
  U.$$('[data-reset]',scope).forEach(function(b){b.addEventListener('click',function(e){e.preventDefault();U.$$('input[data-search],input[data-filter],select[data-filter]',scope).forEach(function(i){if(!i.hasAttribute('data-keep'))i.value=''});T.page=1;T.sk=null;T.draw();o.onReset&&o.onReset()})})}
 T.draw();return T};

U.modal=function(o){var id='uprM'+(U._mid=(U._mid||0)+1);
 document.body.insertAdjacentHTML('beforeend','<div class="modal fade" id="'+id+'" tabindex="-1"><div class="modal-dialog '+(o.size||'')+' modal-dialog-scrollable"><div class="modal-content"><div class="modal-header"><h5 class="modal-title">'+o.title+'</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div><div class="modal-body">'+o.body+'</div><div class="modal-footer"></div></div></div></div>');
 var el=document.getElementById(id),inst=new bootstrap.Modal(el),m={el:el,body:el.querySelector('.modal-body'),hide:function(){inst.hide()}},ft=el.querySelector('.modal-footer');
 (o.buttons||[]).forEach(function(b){var x=document.createElement('button');x.type='button';x.className='btn btn-'+(b.c||'primary');x.innerHTML=(b.i?'<i class="bi bi-'+b.i+' me-1"></i>':'')+b.t;
  x.onclick=function(){var r=b.fn&&b.fn(m,x);if(r!==false)inst.hide()};ft.appendChild(x)});
 if(o.close!==false){var c=document.createElement('button');c.type='button';c.className='btn btn-light border';c.setAttribute('data-bs-dismiss','modal');c.textContent='Close';ft.appendChild(c)}
 el.addEventListener('hidden.bs.modal',function(){el.remove()});inst.show();o.onShown&&o.onShown(m);return m};
U.detail=function(title,pairs,extra){return U.modal({title:title,body:'<table class="table table-sm table-bordered mb-0"><tbody>'+pairs.map(function(p){return '<tr><th style="width:38%" class="bg-light">'+p[0]+'</th><td>'+p[1]+'</td></tr>'}).join('')+'</tbody></table>'+(extra||'')})};
U.fields=function(fs,vals){return '<div class="row g-3">'+fs.map(function(f){var v=vals&&vals[f.k]!=null?vals[f.k]:(f.v!=null?f.v:''),inp;
 if(f.type==='select')inp='<select class="form-select" name="'+f.k+'">'+f.o.map(function(x){return '<option'+(String(x)===String(v)?' selected':'')+'>'+esc(x)+'</option>'}).join('')+'</select>';
 else if(f.type==='textarea')inp='<textarea class="form-control" rows="3" name="'+f.k+'">'+esc(v)+'</textarea>';
 else inp='<input class="form-control" type="'+(f.type||'text')+'" name="'+f.k+'" value="'+esc(v)+'"'+(f.ro?' readonly':'')+'>';
 return '<div class="col-md-'+(f.w||6)+'"><label class="form-label">'+f.l+(f.req?' <span class="text-danger">*</span>':'')+'</label>'+inp+'</div>'}).join('')+'</div>'};
U.formModal=function(o){return U.modal({title:o.title,size:'modal-lg',body:'<form novalidate>'+U.fields(o.fields,o.vals)+'</form><div class="form-err text-danger small mt-2"></div>',
 buttons:[{t:o.save||'Save',i:'check-lg',fn:function(m){var f=m.body.querySelector('form'),v={},bad=null;o.fields.forEach(function(x){var e=f.elements[x.k];v[x.k]=e.value.trim();if(x.req&&!v[x.k]&&!bad)bad=x.l});
  if(bad){m.body.querySelector('.form-err').textContent=bad+' is required.';return false}return o.onSave(v)}}]})};
U.cards=function(list){return '<div class="row g-3 mb-3">'+list.map(function(c){var inner='<div class="card stat-card h-100"><div class="card-body d-flex align-items-center"><div class="stat-ico c-'+(c.c||'primary')+'"><i class="bi bi-'+c.i+'"></i></div><div class="ms-3"><div class="stat-val">'+c.v+'</div><div class="stat-lbl">'+c.t+'</div></div></div></div>';
 return '<div class="col-6 col-lg-4 col-xl-3">'+(c.h?'<a href="'+c.h+'" class="text-decoration-none text-reset">'+inner+'</a>':inner)+'</div>'}).join('')+'</div>'};
U.quick=function(list){return '<div class="row g-2">'+list.map(function(q){return '<div class="col-6 col-md-4 col-xl-3"><a class="quick-tile" href="'+q[2]+'"><i class="bi bi-'+q[1]+'"></i><span>'+q[0]+'</span></a></div>'}).join('')+'</div>'};
U.tabs=function(def,cb){function go(){var h=(location.hash||'#'+def).slice(1);if(!U.$('.tab-x[data-tab="'+h+'"]'))h=def;
 U.$$('.tab-x').forEach(function(p){p.classList.toggle('d-none',p.dataset.tab!==h)});U.$$('#pageTabs .nav-link').forEach(function(a){a.classList.toggle('active',a.dataset.tab===h)});cb&&cb(h)}
 window.addEventListener('hashchange',go);go()};
U.print=function(html){var d=document.createElement('div');d.id='printArea';d.innerHTML=html;document.body.appendChild(d);document.body.classList.add('printing');
 var done=function(){document.body.classList.remove('printing');d.remove();window.removeEventListener('afterprint',done)};window.addEventListener('afterprint',done);setTimeout(function(){window.print()},150)};
U.openDoc=function(file,params){window.open(U.root+'templates/documents/'+file+'?'+new URLSearchParams(params).toString(),'_blank')};
U.pdfHint=function(){U.toast('In the print dialog choose "Save as PDF" as the destination (A4).','info')};
U.html=function(sel,h){var e=U.$(sel);if(e)e.innerHTML=h};
U.fill=function(sel,opts,all){var s=typeof sel==='string'?U.$(sel):sel;s.innerHTML=(all?'<option value="">'+all+'</option>':'')+opts.map(function(x){return '<option>'+esc(x)+'</option>'}).join('')};
})();
