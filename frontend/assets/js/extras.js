/* Admissions documents & credentials, notice attachments/receipts, ID cards, Excel import,
   department courses, attendance shortage & corrections. */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME,ROLE=document.body.getAttribute('data-role');
function xhrForm(url,fd){var x=new XMLHttpRequest();x.open('POST',url,false);x.setRequestHeader('X-CSRFToken',U.csrf());x.setRequestHeader('X-Requested-With','XMLHttpRequest');
 try{x.send(fd)}catch(e){return {status:0,data:{error:'Network error.'}}}var d;try{d=JSON.parse(x.responseText)}catch(e){d={error:'Unexpected server response.'}}return {status:x.status,data:d}}
function size(n){return n>1048576?(n/1048576).toFixed(1)+' MB':Math.max(1,Math.round(n/1024))+' KB'}
function copy(t){try{navigator.clipboard.writeText(t)}catch(e){}}
function reloadSoon(){setTimeout(function(){location.reload()},650)}
function csvDownload(name,rows){var t=rows.map(function(r){return r.map(function(c){c=String(c==null?'':c);if(/^[=+\-@\t\r]/.test(c))c="'"+c;return '"'+c.replace(/"/g,'""')+'"'}).join(',')}).join('\r\n');
 var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t],{type:'text/csv'}));a.download=name;document.body.appendChild(a);a.click();a.remove()}
U.upload=xhrForm;

/* ---------- credentials dialog (shown after Admit; never lost in a toast) ---------- */
U.showCreds=function(res){
 var m=U.modal({title:'Student admitted',body:'<p class="mb-2"><b>'+esc(res.name)+'</b> is now a student. '+(res.emailed?'<span class="text-success">The login details were emailed.</span>':'<span class="text-warning">No email was sent &mdash; give these details to the student.</span>')+'</p>'+
  '<table class="table table-sm table-bordered"><tr><th class="bg-light" style="width:38%">Login (email)</th><td><code>'+esc(res.email||res.roll)+'</code></td></tr><tr><th class="bg-light">Roll number</th><td><code>'+esc(res.roll)+'</code></td></tr><tr><th class="bg-light">Temporary password</th><td><code>'+esc(res.password)+'</code></td></tr></table>'+
  '<div class="small text-muted">This password is shown only once. The student should change it after the first login.</div>',
  buttons:[{t:'Copy details',i:'clipboard',c:'secondary',fn:function(){copy('Login (email): '+(res.email||res.roll)+'\nRoll number: '+res.roll+'\nPassword: '+res.password);U.toast('Copied.');return false}},{t:'Print slip',i:'printer',c:'primary',fn:function(){U.print('<div style="font-family:Arial;padding:30px"><h3>'+esc(ME.collegeName||'Affiliated College')+'</h3><p>Student: <b>'+esc(res.name)+'</b></p><p>Login (email): <b>'+esc(res.email||res.roll)+'</b><br>Roll number: <b>'+esc(res.roll)+'</b><br>Temporary password: <b>'+esc(res.password)+'</b></p><p>Please change your password after the first login.</p></div>');return false}}]});
 m.el.addEventListener('hidden.bs.modal',function(){location.reload()})};

/* ---------- application documents ---------- */
U.admDocs=function(a,canEdit){
 var kinds=['CNIC / B-Form','Matric certificate','Intermediate certificate','Photograph','Other'],codes={'CNIC / B-Form':'CNIC','Matric certificate':'MATRIC','Intermediate certificate':'INTER','Photograph':'PHOTO','Other':'OTHER'};
 var list=a.docs.length?'<ul class="list-group mb-3">'+a.docs.map(function(d){return '<li class="list-group-item d-flex justify-content-between align-items-center"><span><i class="bi bi-file-earmark me-1"></i><a href="/api/admissions/document/'+d.id+'/">'+esc(d.name)+'</a> <span class="badge text-bg-light border">'+esc(d.kind)+'</span> <small class="text-muted">'+size(d.size)+'</small></span>'+(canEdit&&a.status!=='Admitted'?'<button class="btn btn-sm btn-outline-danger" data-del="'+d.id+'"><i class="bi bi-trash"></i></button>':'')+'</li>'}).join('')+'</ul>':'<p class="text-muted">No documents attached.</p>';
 var form=canEdit&&a.status!=='Admitted'?'<div class="border rounded p-2"><div class="row g-2 align-items-end"><div class="col-md-4"><label class="form-label small mb-0">Type</label><select class="form-select form-select-sm" id="dk">'+kinds.map(function(k){return '<option>'+k+'</option>'}).join('')+'</select></div><div class="col-md-5"><label class="form-label small mb-0">File (PDF/JPG/PNG, max 3 MB)</label><input type="file" class="form-control form-control-sm" id="df" accept=".pdf,.jpg,.jpeg,.png"></div><div class="col-md-3"><button class="btn btn-sm btn-success w-100" id="dup"><i class="bi bi-upload me-1"></i>Upload</button></div></div></div>':'';
 U.modal({title:'Documents — '+esc(a.name),size:'modal-lg',body:list+form,onShown:function(m){
  m.body.querySelectorAll('[data-del]').forEach(function(b){b.onclick=function(){m.hide();U.act('admission_doc_delete',{id:+b.dataset.del})}});
  var up=m.body.querySelector('#dup');if(up)up.onclick=function(){var f=m.body.querySelector('#df').files[0];if(!f)return U.toast('Choose a file first.','warning');
   var fd=new FormData();fd.append('kind',codes[m.body.querySelector('#dk').value]);fd.append('file',f);var r=xhrForm('/api/admissions/'+a.id+'/documents/',fd);
   if(r.data.ok){U.toast(r.data.message);m.hide();reloadSoon()}else U.toast(r.data.error||'Upload failed.','danger')}}})};

/* ---------- admissions: fee challan, credentials ---------- */
U.printChallan=function(a){U.print('<div style="font-family:Arial;padding:24px;max-width:640px;margin:auto;border:2px solid #333"><h3 style="text-align:center;margin:0">'+esc(a.college)+'</h3><div style="text-align:center">Admission Application Fee Challan</div><hr>'+
 '<table style="width:100%;font-size:15px"><tr><td><b>Challan No.</b></td><td>'+esc(a.challan||'—')+'</td></tr><tr><td><b>Tracking code</b></td><td>'+esc(a.tracking)+'</td></tr><tr><td><b>Applicant</b></td><td>'+esc(a.name)+'</td></tr><tr><td><b>Father</b></td><td>'+esc(a.father||'—')+'</td></tr><tr><td><b>CNIC</b></td><td>'+esc(a.cnic||'—')+'</td></tr><tr><td><b>Program</b></td><td>'+esc(a.program)+' ('+esc(a.session)+')</td></tr><tr><td><b>Amount</b></td><td>PKR '+esc(a.fee)+'</td></tr><tr><td><b>Status</b></td><td>'+esc(a.feeStatus)+'</td></tr></table><hr><div style="display:flex;justify-content:space-between;margin-top:40px;font-size:13px"><span>Depositor</span><span>Cashier / Accounts Officer</span></div></div>')};

/* ---------- Notice Board with attachments and read receipts ---------- */
P.noticeBoard=function(){
 var uni=ROLE==='super_admin'||ROLE==='assistant_controller',manage=uni||ROLE==='college_admin',sa=uni,camp=U.getCampus(),
 fields=[{k:'title',l:'Title',req:1,w:12},{k:'body',l:'Notice',type:'textarea',req:1,w:12},{k:'audience',l:'Audience',type:'select',o:['Everyone','College admins & teachers','Students']},{k:'expires',l:'Expires On (optional)',type:'date'}]
  .concat(sa?[{k:'college',l:'College (blank = all)',type:'select',o:[''].concat(D.colleges.map(function(c){return c.code}))}]:[]);
 var host=U.$('#T1');
 function canEdit(n){return sa?(!camp||n.collegeId===camp.id):n.collegeId===ME.college}
 function draw(){host.innerHTML=D.notices.length?D.notices.map(function(n){
  var att=n.attach.length?'<div class="mt-2">'+n.attach.map(function(a){return '<span class="d-inline-block me-2"><a href="/api/notices/attachment/'+a.id+'/"><i class="bi bi-paperclip"></i>'+esc(a.name)+'</a> <small class="text-muted">'+size(a.size)+'</small>'+(manage&&canEdit(n)?' <a href="#" class="text-danger" data-rm="'+a.id+'" title="Remove">&times;</a>':'')+'</span>'}).join('')+'</div>':'';
  return '<div class="card mb-2"><div class="card-body"><div class="d-flex justify-content-between flex-wrap gap-2"><h6 class="mb-1">'+esc(n.title)+(manage||n.read?'':' <span class="badge text-bg-primary">New</span>')+(n.published?'':' <span class="badge text-bg-secondary">Unpublished</span>')+(n.expires?' <span class="badge text-bg-light border">Expires '+esc(n.expires)+'</span>':'')+'</h6><span class="small text-muted">'+esc(n.date)+' · '+esc(n.college)+' · '+esc(n.audience)+'</span></div><div style="white-space:pre-wrap">'+esc(n.body)+'</div>'+att+
  (manage&&canEdit(n)?'<div class="mt-2 d-flex flex-wrap gap-1 align-items-center"><button class="btn btn-sm btn-outline-secondary" data-e="'+n.id+'"><i class="bi bi-pencil"></i> Edit</button><button class="btn btn-sm btn-outline-warning" data-t="'+n.id+'"><i class="bi bi-power"></i> '+(n.published?'Unpublish':'Publish')+'</button><label class="btn btn-sm btn-outline-primary mb-0"><i class="bi bi-paperclip"></i> Attach file<input type="file" hidden data-a="'+n.id+'" accept=".pdf,.jpg,.jpeg,.png"></label></div>':'')+
  '<div class="small text-muted mt-1">Posted by '+esc(n.by||'—')+(manage?' · <i class="bi bi-eye"></i> Read by '+n.readCount:'')+'</div></div></div>'}).join(''):'<div class="text-muted">No notices have been published.</div>';
  host.querySelectorAll('[data-e]').forEach(function(b){b.onclick=function(){var n=D.notices.filter(function(x){return String(x.id)===b.dataset.e})[0];U.formModal({title:'Edit Notice',fields:fields,vals:Object.assign({},n,{college:n.collegeId}),onSave:function(v){return U.act('notice_save',Object.assign({id:n.id},v))}})}});
  host.querySelectorAll('[data-t]').forEach(function(b){b.onclick=function(){U.act('notice_toggle',{id:+b.dataset.t})}});
  host.querySelectorAll('[data-rm]').forEach(function(a){a.onclick=function(e){e.preventDefault();U.act('notice_attach_delete',{id:+a.dataset.rm})}});
  host.querySelectorAll('[data-a]').forEach(function(i){i.onchange=function(){if(!i.files[0])return;var fd=new FormData();fd.append('file',i.files[0]);var r=xhrForm('/api/notices/'+i.dataset.a+'/attachments/',fd);if(r.data.ok){U.toast(r.data.message);reloadSoon()}else{U.toast(r.data.error||'Upload failed.','danger');i.value=''}}})}
 draw();
 if(!manage){var unread=D.notices.filter(function(n){return !n.read}).map(function(n){return n.id});if(unread.length)U.act('notice_read',{ids:unread},null,true)}
 var add=U.$('#addBtn');if(add){if(!manage)add.remove();else add.onclick=function(){U.formModal({title:'New Notice',fields:fields,onSave:function(v){return U.act('notice_save',v)}})}}};

/* ---------- Student tools: Excel import + CSV export (students page) ---------- */
P.studentTools=function(){
 var ca=ROLE==='college_admin',box=document.createElement('div');box.className='mb-2 d-flex flex-wrap gap-2';
 box.innerHTML='<a class="btn btn-sm btn-outline-success" href="/api/export/students.csv"><i class="bi bi-filetype-csv me-1"></i>Export CSV</a>'+(ca?'<a class="btn btn-sm btn-outline-secondary" href="/api/students/import-template.xlsx"><i class="bi bi-download me-1"></i>Import template</a><button class="btn btn-sm btn-primary" id="impBtn"><i class="bi bi-file-earmark-excel me-1"></i>Import students (Excel)</button>':'')+'<a class="btn btn-sm btn-outline-dark" href="student_cards.html"><i class="bi bi-person-badge me-1"></i>ID cards &amp; photos</a>';
 var anchor=U.$('#T1').closest('.card')||U.$('#T1');anchor.parentNode.insertBefore(box,anchor);
 var ib=box.querySelector('#impBtn');if(ib)ib.onclick=function(){
  var m=U.modal({title:'Import students from Excel',body:'<p class="small text-muted">Use the template (columns: Name, Father Name, Email, Program Code, Session, Semester, Roll Number). Up to 500 rows, 2 MB. Passwords are generated; you can download them once after the import.</p><input type="file" class="form-control" id="xf" accept=".xlsx"><div id="xr" class="mt-3"></div>',
   buttons:[{t:'Import',i:'upload',fn:function(mm){var f=mm.body.querySelector('#xf').files[0];if(!f){U.toast('Choose an .xlsx file.','warning');return false}
    var fd=new FormData();fd.append('file',f);var r=xhrForm('/api/students/import/',fd),out=mm.body.querySelector('#xr');
    if(!r.data.ok){out.innerHTML='<div class="alert alert-danger">'+esc(r.data.error||'Import failed.')+'</div>';return false}
    var d=r.data;out.innerHTML='<div class="alert alert-'+(d.errors.length?'warning':'success')+'">'+esc(d.message)+'</div>'+
     (d.errors.length?'<div class="small"><b>Rows not imported</b><ul>'+d.errors.map(function(e){return '<li>Row '+e.row+': '+esc(e.error)+'</li>'}).join('')+'</ul></div>':'')+
     (d.created.length?'<button class="btn btn-sm btn-success" id="dlc"><i class="bi bi-download me-1"></i>Download login details (CSV)</button><div class="small text-muted mt-1">Shown only now. Keep the file safe.</div>':'');
    var dl=out.querySelector('#dlc');if(dl)dl.onclick=function(){csvDownload('student_logins.csv',[['Row','Name','Roll Number (login)','Temporary Password','Program']].concat(d.created.map(function(c){return [c.row,c.name,c.roll,c.password,c.program]})))};
    mm.el.addEventListener('hidden.bs.modal',function(){location.reload()},{once:true});return false}}]})}};

/* ---------- Student ID cards & photos ---------- */
P.studentCards=function(){
 var rows=D.students,progs=[];rows.forEach(function(s){if(progs.indexOf(s.program)<0)progs.push(s.program)});
 var sel=U.$('#progSel');if(sel){sel.innerHTML='<option value="">All programs</option>'+progs.map(function(p){return '<option>'+esc(p)+'</option>'}).join('')}
 function card(s){return '<div style="width:86mm;height:54mm;border:1.5px solid #14213d;border-radius:8px;padding:6px 8px;margin:3mm;display:inline-block;vertical-align:top;font-family:Arial,sans-serif;font-size:11px;page-break-inside:avoid;overflow:hidden"><div style="background:#14213d;color:#fff;text-align:center;padding:3px;border-radius:4px"><b>University of Poonch Rawalakot</b><div style="font-size:9px">'+esc(s.college)+'</div></div><div style="display:flex;gap:8px;margin-top:6px"><div style="width:24mm;height:28mm;border:1px solid #999;background:#f2f2f2;text-align:center;line-height:28mm;font-size:9px;color:#999">'+(s.photo?'<img src="'+esc(s.photo)+'" style="width:100%;height:100%;object-fit:cover">':'PHOTO')+'</div><div><div style="font-size:13px"><b>'+esc(s.name)+'</b></div><div>S/O '+esc(s.father||'—')+'</div><div><b>Roll:</b> '+esc(s.roll)+'</div><div><b>Reg:</b> '+esc(s.reg||'—')+'</div><div>'+esc(s.program)+'</div><div>Session '+esc(s.session||'')+'</div></div></div><div style="position:absolute"></div></div>'}
 var T=U.table({el:'#T1',scope:'#F1',rows:rows,pageSize:15,skeys:['roll','name','program','college'],cols:[{sr:1,t:'#'},{t:'Photo',f:function(r){return U.avatar(r.photo,r.name,40)}},{t:'Roll No.',k:'roll'},{t:'Student',k:'name'},{t:'College',k:'college'},{t:'Program',k:'program'},
  {t:'Action',acts:[{a:'photo',i:'camera',t:'Upload / replace photo',c:'secondary'},{a:'print',i:'printer',t:'Print ID card',c:'primary'},{a:'rm',i:'trash',t:'Remove photo',c:'danger'}]}],
  on:{photo:function(s){var inp=document.createElement('input');inp.type='file';inp.accept='.jpg,.jpeg,.png,.webp';inp.onchange=function(){if(!inp.files[0])return;var fd=new FormData();fd.append('photo',inp.files[0]);var r=xhrForm('/api/students/'+s.pk+'/photo/',fd);if(r.data.ok){U.toast(r.data.message);reloadSoon()}else U.toast(r.data.error||'Upload failed.','danger')};inp.click()},
   rm:function(s){if(!s.photo)return U.toast('This student has no photo.','info');U.confirm({title:'Remove photo',message:'Remove the photo of <b>'+esc(s.name)+'</b>?',type:'danger',yes:'Remove'},function(){var fd=new FormData();fd.append('remove','1');var r=xhrForm('/api/students/'+s.pk+'/photo/',fd);if(r.data.ok){U.toast(r.data.message);reloadSoon()}else U.toast(r.data.error||'Failed.','danger')})},
   print:function(s){U.print('<div style="padding:10mm">'+card(s)+'</div>')}}});
 var pa=U.$('#printAll');if(pa)pa.onclick=function(){var p=sel?sel.value:'',list=rows.filter(function(s){return !p||s.program===p});if(!list.length)return U.toast('No students to print.','warning');
  U.print('<div style="padding:6mm">'+list.map(card).join('')+'</div>')}};

/* ---------- Department courses (Faculty -> Department -> Program -> Courses) ---------- */
P.deptCourses=function(){
 var sel=U.$('#deptSel');sel.innerHTML=D.departments.map(function(d){return '<option value="'+esc(d.code)+'">'+esc(d.name)+' ('+esc(d.facultyName)+')</option>'}).join('')+'<option value="">Unassigned programs</option>';
 function draw(){var code=sel.value,dep=D.departments.filter(function(d){return d.code===code})[0],rows=D.catalog.filter(function(c){return c.dept===code});
  U.$('#deptInfo').innerHTML=dep?'<b>'+esc(dep.name)+'</b> &middot; Faculty: '+esc(dep.facultyName)+' &middot; Head of department: <b>'+esc(dep.head||'not set')+'</b>'+(dep.headDesig?' ('+esc(dep.headDesig)+')':'')+' &middot; '+dep.programs+' program(s)':'Programs not yet linked to a department.';
  U.table({el:'#T1',rows:rows,pageSize:20,skeys:['code','title','program'],cols:[{t:'Program',k:'program'},{t:'Semester',k:'sem'},{t:'Course Code',k:'code'},{t:'Title',k:'title'},{t:'Credit Hours',k:'cr'}]})}
 sel.onchange=draw;draw()};

/* ---------- Attendance shortage report ---------- */
P.attShortage=function(){
 U.$('#minNote').textContent='Students whose attendance is below '+D.attMin+'% (Present lectures / lectures held).';
 U.table({el:'#T1',scope:'#F1',rows:D.attShort,pageSize:15,skeys:['roll','name','code','title'],cols:[{sr:1,t:'#'},{t:'Roll No.',k:'roll'},{t:'Student',k:'name'},{t:'Course',f:function(r){return esc(r.code+' — '+r.title)}},{t:'Lectures Held',k:'held'},{t:'Present',k:'present'},{t:'Attendance %',f:function(r){return '<span class="badge text-bg-danger">'+r.pct+'%</span>'}}]})};

/* ---------- Attendance corrections (teacher requests; college admin decides) ---------- */
P.attCorrections=function(){
 var ca=ROLE==='college_admin';
 U.table({el:'#T1',scope:'#F1',rows:D.attCorr,pageSize:15,skeys:['roll','name','code','reason'],cols:[{t:'Date',k:'date'},{t:'Course',k:'code'},{t:'Lecture',k:'lecture'},{t:'Student',f:function(r){return esc(r.roll+' — '+r.name)}},{t:'Change',f:function(r){return esc(r.old)+' &rarr; <b>'+esc(r.new)+'</b>'}},{t:'Reason',k:'reason'},{t:'Requested by',k:'by'},{t:'Status',k:'status',badge:1}]
  .concat(ca?[{t:'Action',acts:[{a:'ok',i:'check2-circle',t:'Approve',c:'success'},{a:'no',i:'x-circle',t:'Reject',c:'danger'}]}]:[]),
  on:ca?{ok:function(r){if(r.status!=='Pending')return U.toast('Already decided.','info');U.act('attendance_correct_decide',{id:r.id,decision:'Approved'})},
   no:function(r){if(r.status!=='Pending')return U.toast('Already decided.','info');U.formModal({title:'Reject correction',fields:[{k:'note',l:'Reason (optional)',w:12}],save:'Reject',onSave:function(v){return U.act('attendance_correct_decide',{id:r.id,decision:'Rejected',note:v.note})}})}}:{}})};

/* teacher: lecture records with "Request correction" */
P.attRecords=function(){var rows=D.attRecords.filter(function(a){return a.teacher===ME.teacher});
 U.table({el:'#T1',scope:'#F1',rows:rows,pageSize:12,sort:function(a,b){return a.date<b.date?1:a.date>b.date?-1:0},skeys:['code','title','date'],cols:[{t:'Date',k:'date'},{t:'Course',f:function(r){return esc(r.code+' — '+r.title)}},{t:'Lecture',k:'lecture'},{t:'Semester',k:'sem'},{t:'Total Students',k:'total'},{t:'Present',k:'present'},{t:'Absent',k:'absent'},{t:'Leave',k:'leave'},{t:'Status',k:'status',badge:1},
  {t:'Action',acts:[{a:'corr',i:'pencil-square',t:'Request correction',c:'warning'}]}],
  on:{corr:function(r){var opts=r.entries.map(function(e){return e.roll+' — '+e.name+' ('+e.st+')'});
   U.formModal({title:'Request attendance correction — '+esc(r.code)+' '+esc(r.date),fields:[{k:'who',l:'Student',type:'select',o:opts,w:12},{k:'status',l:'Correct status',type:'select',o:['Present','Absent','Leave'],w:4},{k:'reason',l:'Reason',req:1,w:8}],save:'Send for approval',
    onSave:function(v){return U.act('attendance_correct_request',{session:r.id,roll:v.who.split(' — ')[0],status:v.status,reason:v.reason})}})}}})};

P.teacherTools=function(){var box=document.createElement('div');box.className='mb-2';box.innerHTML='<a class="btn btn-sm btn-outline-success" href="/api/export/teachers.csv"><i class="bi bi-filetype-csv me-1"></i>Export CSV</a>';
 var anchor=U.$('#T1').closest('.card')||U.$('#T1');anchor.parentNode.insertBefore(box,anchor)};
})();
