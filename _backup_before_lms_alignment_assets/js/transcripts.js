/* Transcript management (Super Admin): search, preview, scaling / line spacing, Original / Duplicate / Revised */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,DEMO='.';
function audit(a,ref){D.audit.unshift({when:'2026-11-26 17:10',user:'Controller Office',role:'Super Admin',college:'All',activity:a,module:'Transcripts',ref:ref,status:'Success'})}

P.transcripts=function(){
 var tab='all',T;
 function stu(r){return D.students[r.idx]}
 function html(r,o){return U.docs.transcript(stu(r),o)}
 function preview(r){
  var cur={label:r.issue,scale:100,ls:1.35,photo:''};
  var ctl='<div class="card"><div class="card-header">Formatting Controls</div><div class="card-body">'+
   '<label class="form-label small">Issue type</label><select id="tpType" class="form-select form-select-sm mb-3"><option>Original</option><option>Duplicate</option><option>Revised</option></select>'+
   '<label class="form-label small d-flex justify-content-between">Scaling <b id="tpScaleV">100%</b></label><input type="range" id="tpScale" class="form-range mb-2" min="70" max="130" step="5" value="100">'+
   '<label class="form-label small d-flex justify-content-between">Line spacing <b id="tpLsV">1.35</b></label><input type="range" id="tpLs" class="form-range mb-2" min="1" max="2" step="0.05" value="1.35">'+
   '<label class="form-label small mt-3">Student photograph (clear face, blue background)</label><input type="file" id="tpPhoto" class="form-control form-control-sm mb-2" accept="image/*">'+
   '<button class="btn btn-sm btn-light border w-100" id="tpReset"><i class="bi bi-arrow-counterclockwise me-1"></i>Reset</button>'+
   '<p class="small text-muted mt-3 mb-0">Adjustments change only this preview, print and PDF output. Photograph is placed in a 1 × 1 inch blue-background frame and does not overlap the title. Upload a clear, front-facing photo with a blue background.</p></div></div>';
  var m=U.modal({title:'Transcript Preview — '+esc(r.roll),size:'modal-xl',body:'<div class="row g-3"><div class="col-lg-3">'+ctl+'</div><div class="col-lg-9"><div class="doc-wrap" id="tpHost"></div></div></div>',
   buttons:[
    {t:'Save issue type',i:'check-lg',c:'success',fn:function(mm){U.act('transcript_issue',{pk:r.pk,issue:cur.label});return false}},
    {t:'Print / Save PDF',i:'printer',c:'secondary',fn:function(){U.print(html(r,{label:cur.label,scale:cur.scale/100,ls:cur.ls,photo:cur.photo}));U.pdfHint();return false}},
    {t:'Print',i:'printer',fn:function(){U.print(html(r,{label:cur.label,scale:cur.scale/100,ls:cur.ls,photo:cur.photo}));return false}}]});
  var b=m.body;U.$('#tpType',b).value=cur.label;
  function draw(){U.$('#tpHost',b).innerHTML=html(r,{label:cur.label,scale:cur.scale/100,ls:cur.ls,photo:cur.photo});U.$('#tpScaleV',b).textContent=cur.scale+'%';U.$('#tpLsV',b).textContent=Number(cur.ls).toFixed(2)}
  U.$('#tpType',b).onchange=function(e){cur.label=e.target.value;draw()};
  U.$('#tpScale',b).oninput=function(e){cur.scale=+e.target.value;draw()};
  U.$('#tpLs',b).oninput=function(e){cur.ls=+e.target.value;draw()};
  U.$('#tpPhoto',b).onchange=function(e){var f=e.target.files&&e.target.files[0];if(!f)return;if(!f.type.match(/^image\//)){U.toast('Please choose an image file.','warning');return}var rd=new FileReader();rd.onload=function(){cur.photo=String(rd.result||'');draw()};rd.readAsDataURL(f)};
  U.$('#tpReset',b).onclick=function(){cur.scale=100;cur.ls=1.35;cur.photo='';U.$('#tpScale',b).value=100;U.$('#tpLs',b).value=1.35;U.$('#tpPhoto',b).value='';draw()};
  draw()}
 T=U.table({el:'#T1',scope:'#F1',rows:D.transcripts,pageSize:10,skeys:['roll','reg','name','program','college','disc'],
  base:function(r){return tab==='all'||(tab==='mphil'&&r.ptype==='MPhil')||(tab==='duplicate'&&r.issue==='Duplicate')||(tab==='revised'&&r.issue==='Revised')},
  cols:[{sr:1,t:'Sr. No.'},{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},{t:'Program',k:'program'},{t:'Semester',k:'sem'},
    {t:'GPA',k:'gpa',f:function(r){return r.ptype==='MPhil'&&r.sem===3?'—':esc(r.gpa)}},
   {t:'CGPA',k:'cgpa',f:function(r){return r.ptype==='MPhil'&&r.sem===3?'—':esc(r.cgpa)}},
   {t:'Academic Standing',f:function(r){return r.ptype==='MPhil'&&r.sem===3?'<span class="text-success fw-semibold">Satisfactory</span>':'—'} },
   {t:'Status',k:'status',badge:1},{t:'Issue Type',k:'issue',badge:1},
   {t:'Action',acts:[{a:'prev',i:'eye',t:'Transcript preview'},{a:'pdf',i:'file-earmark-pdf',t:'Download PDF',c:'secondary'},{a:'pr',i:'printer',t:'Print transcript',c:'secondary'},{a:'re',i:'arrow-repeat',t:'Reissue (Duplicate / Revised)',c:'warning'}]}],
  on:{prev:preview,
   pdf:function(r){U.print(html(r,{label:r.issue,ls:1.35}));U.pdfHint()},
   pr:function(r){U.print(html(r,{label:r.issue,ls:1.35}))},
   re:function(r){U.formModal({title:'Reissue Transcript — '+esc(r.roll),fields:[{k:'issue',l:'Issue Type',type:'select',o:['Original','Duplicate','Revised'],w:12},{k:'reason',l:'Reason for reissue',type:'textarea',w:12,req:1}],vals:{issue:r.issue==='Original'?'Duplicate':r.issue},save:'Reissue',
     onSave:function(v){return U.act('transcript_issue',{pk:r.pk,issue:v.issue})}})}}});
 U.tabs('all',function(h){tab=h;T.draw()})};
})();
