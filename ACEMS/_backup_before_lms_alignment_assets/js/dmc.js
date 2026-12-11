/* Detailed Marks Certificate (DMC) management (Super Admin): generate, preview, PDF (print-to-PDF), print, duplicate / revised */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,DEMO='.';
var FLOW=['Generated','Ready for Printing','Printed','Issued'];
function audit(a,ref){D.audit.unshift({when:'2026-11-26 17:15',user:'Controller Office',role:'Super Admin',college:'All',activity:a,module:'DMC',ref:ref,status:'Success'})}

P.dmc=function(){
 var T;
 function stu(r){return D.students[r.idx]}
 function html(r){return U.docs.dmc(stu(r),{label:r.label,ls:1.3})}
 function recordHtml(s){var r=D.record(s),res=D.resultOf(s);
  return '<div class="row g-3"><div class="col-lg-4"><table class="table table-sm table-bordered mb-0"><tbody>'+
   [['Student Name',s.name],['Father Name',s.father],['Roll Number',s.roll],['Registration No.',s.reg],['College',s.college],['Program',s.program],['Discipline',s.disc],['Session',s.session],['Semester','Semester '+s.sem]].map(function(p){return '<tr><th class="bg-light" style="width:42%">'+p[0]+'</th><td>'+esc(p[1])+'</td></tr>'}).join('')+'</tbody></table></div>'+
   '<div class="col-lg-8"><div class="table-responsive"><table class="table table-sm table-bordered mb-2"><thead><tr><th>Course Code</th><th>Course Title</th><th>Credit Hrs</th><th>Total</th><th>Obtained</th><th>Grade</th></tr></thead><tbody>'+
   r.courses.map(function(c){return '<tr><td>'+c.code+'</td><td>'+esc(c.title)+'</td><td>'+c.cr+'</td><td>'+(c.total==null?'—':c.total)+'</td><td>'+(c.obt==null?'—':c.obt)+'</td><td>'+c.grade+'</td></tr>'}).join('')+'</tbody></table></div>'+
   '<p class="mb-0 small"><b>GPA:</b> '+(r.gpa==null?'Satisfactory':r.gpa)+' &nbsp; <b>CGPA:</b> '+(r.cgpa==null?'Satisfactory':r.cgpa)+' &nbsp; <b>Result:</b> '+B(res.dmc)+'</p></div></div>'}
 function preview(r){U.modal({title:'DMC Preview — '+esc(r.roll)+(r.label!=='Original'?' ('+r.label+')':''),size:'modal-xl',body:'<div class="doc-wrap">'+html(r)+'</div>',
  buttons:[{t:'Download PDF',i:'file-earmark-pdf',c:'secondary',fn:function(){pdf(r);return false}},{t:'Print DMC',i:'printer',fn:function(){print(r);return false}}]})}
 function pdf(r){U.openDoc('dmc_preview.html',{roll:r.roll,label:r.label,auto:1});U.pdfHint()}
 function print(r){if(r.status==='Ready for Printing'&&U.act('dmc_print',{pk:r.pk},'',true)){r.status='Printed';T.draw()}U.print(html(r))}
 function generate(r,label){U.act('dmc_generate',{pk:r.pk,label:label||'Original'})}
 T=U.table({el:'#T1',scope:'#F1',rows:D.dmc,pageSize:10,skeys:['roll','reg','name','college','program'],
  cols:[{sr:1,t:'Sr. No.'},{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},{t:'College',k:'college'},{t:'Program',k:'program'},{t:'Semester',k:'sem'},
   {t:'DMC Status',k:'status',f:function(r){return B(r.status)+((r.status==='Printed'||r.status==='Issued')?'':'')+(r.label!=='Original'?' <span class="badge text-bg-'+(r.label==='Duplicate'?'warning':'info')+'">'+r.label+'</span>':'')}},
   {t:'Action',acts:[{a:'gen',i:'file-earmark-plus',t:'Generate DMC',c:'primary'},{a:'prev',i:'eye',t:'DMC preview',c:'secondary'},{a:'pdf',i:'file-earmark-pdf',t:'Download PDF',c:'secondary'},{a:'pr',i:'printer',t:'Print DMC',c:'secondary'},{a:'re',i:'arrow-repeat',t:'Duplicate / Revised DMC',c:'warning'},
    {a:'adv',i:'arrow-right-circle',t:'Advance status',c:'success',dis:function(r){return r.status==='Issued'?'Already issued':false}}]}],
  on:{gen:function(r){var s=stu(r);U.modal({title:'Generate DMC — '+esc(r.roll),size:'modal-xl',body:'<h6>Academic Record Preview</h6>'+recordHtml(s)+'<div class="row mt-3"><div class="col-md-4"><label class="form-label">Document type</label><select class="form-select" id="gType"><option>Original</option><option>Duplicate</option><option>Revised</option></select></div></div>',
     buttons:[{t:'Generate DMC',i:'file-earmark-check',fn:function(m){generate(r,U.$('#gType',m.body).value)}}]})},
   prev:preview,pdf:pdf,pr:print,
   re:function(r){U.formModal({title:'Reissue DMC — '+esc(r.roll),fields:[{k:'label',l:'Reissue as',type:'select',o:['Duplicate','Revised'],w:12},{k:'reason',l:'Reason',type:'textarea',w:12,req:1}],save:'Reissue',onSave:function(v){generate(r,v.label)}})},
   adv:function(r){var n=FLOW[FLOW.indexOf(r.status)+1];U.confirm({title:'Advance DMC status',message:'Change status of <b>'+esc(r.roll)+'</b> from <b>'+r.status+'</b> to <b>'+n+'</b>'+((n==='Printed'||n==='Issued')?'':'')+'?',yes:'Advance',type:'success'},function(){U.act('dmc_advance',{pk:r.pk})})}}});
 /* student selection panel */
 var sel=U.$('#dmcStudent');sel.innerHTML=D.dmc.map(function(r){return '<option value="'+r.idx+'">'+esc(r.roll+' — '+r.name)+'</option>'}).join('');
 function cur(){return D.dmc.filter(function(r){return r.idx===+sel.value})[0]}
 U.$('#dmcRec').onclick=function(){U.$('#recOut').innerHTML='<div class="border rounded p-3 bg-light"><h6>Academic Record Preview</h6>'+recordHtml(stu(cur()))+'</div>'};
 U.$('#dmcGen').onclick=function(){generate(cur(),U.$('#dmcType').value)};
 U.$('#dmcRec').click()};
})();
