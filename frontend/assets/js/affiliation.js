/* Affiliated-college modules: Faculties, Departments, Admissions, Notice Board. */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME,ROLE=document.body.getAttribute('data-role');

/* ---------- Faculties (university admin) ---------- */
P.faculties=function(){
 var fields=[{k:'name',l:'Faculty Name',req:1,w:8},{k:'code',l:'Faculty Code',req:1,w:4}];
 U.table({el:'#T1',scope:'#F1',rows:D.faculties,skeys:['name','code'],cols:[{sr:1,t:'#'},{t:'Faculty',k:'name'},{t:'Code',k:'code'},{t:'Departments',k:'departments'},{t:'Status',k:'status',badge:1}].concat(ROLE==='super_admin'?[
  {t:'Action',acts:[{a:'edit',i:'pencil',t:'Edit faculty',c:'secondary'},{a:'tog',i:'power',t:'Activate / Deactivate',c:'warning'}]}]:[]),
  on:{edit:function(r){U.formModal({title:'Edit Faculty',fields:fields,vals:r,onSave:function(v){return U.act('faculty_save',Object.assign({pk:r.pk},v))}})},
      tog:function(r){U.confirm({title:'Change status',message:(r.status==='Active'?'Deactivate ':'Activate ')+'<b>'+esc(r.name)+'</b>?',type:'warning'},function(){U.act('faculty_toggle',{pk:r.pk})})}}});
 if(ROLE!=='super_admin')U.$('#addBtn').remove();else U.$('#addBtn').onclick=function(){U.formModal({title:'Add Faculty',fields:fields,onSave:function(v){return U.act('faculty_save',v)}})}};

/* ---------- Departments (university admin) ---------- */
P.departments=function(){
 var fl=D.faculties.map(function(f){return f.code}),
 fields=[{k:'name',l:'Department Name',req:1,w:8},{k:'code',l:'Department Code',req:1,w:4},{k:'faculty',l:'Faculty',type:'select',o:fl.length?fl:[''],req:1,w:12},{k:'head',l:'Head of Department',w:8},{k:'headDesig',l:'Head Designation',w:4}];
 U.table({el:'#T1',scope:'#F1',rows:D.departments,skeys:['name','code','facultyName'],cols:[{sr:1,t:'#'},{t:'Department',k:'name'},{t:'Code',k:'code'},{t:'Faculty',k:'facultyName'},{t:'Head of Dept.',f:function(r){return esc(r.head||'—')}},{t:'Programs',k:'programs'},{t:'Status',k:'status',badge:1}].concat(ROLE==='super_admin'?[
  {t:'Action',acts:[{a:'edit',i:'pencil',t:'Edit department',c:'secondary'},{a:'tog',i:'power',t:'Activate / Deactivate',c:'warning'}]}]:[]),
  on:{edit:function(r){U.formModal({title:'Edit Department',fields:fields,vals:r,onSave:function(v){return U.act('department_save',Object.assign({pk:r.pk},v))}})},
      tog:function(r){U.confirm({title:'Change status',message:(r.status==='Active'?'Deactivate ':'Activate ')+'<b>'+esc(r.name)+'</b>?',type:'warning'},function(){U.act('department_toggle',{pk:r.pk})})}}});
 if(ROLE!=='super_admin')U.$('#addBtn').remove();else U.$('#addBtn').onclick=function(){if(!fl.length){U.toast('Create a faculty first.','danger');return}
  U.formModal({title:'Add Department',fields:fields,onSave:function(v){return U.act('department_save',v)}})}};

/* ---------- Admissions (college admin; university admin read-only) ---------- */
P.admissions=function(){
 var ca=ROLE==='college_admin',col=ca?D.college(ME.college):null,
 progs=ca?(col.programs||'').split(',').map(function(x){return x.trim()}).filter(Boolean).map(function(n){return D.progBy(n)}).filter(Boolean):D.programs,
 sess=D.sessions;
 function pid(name){var p=D.progBy(name);return p?p.id:''}
 /* default Program/Session = those that actually have pending applications (not the alphabetical/newest first option) */
 var first=D.admissions.filter(function(a){return a.status==='Applied'})[0]||D.admissions[0]||null,
  defProg=first?first.program:(progs[0]&&progs[0].name)||'',defSess=first?first.session:(col&&col.session)||sess[0]||'';
 var fields=[{k:'name',l:'Applicant Name',req:1},{k:'father',l:'Father Name'},{k:'cnic',l:'CNIC / B-Form'},{k:'phone',l:'Phone'},{k:'email',l:'Email',type:'email'},
  {k:'program',l:'Program (affiliated)',type:'select',o:progs.map(function(p){return p.name}),v:defProg,req:1},{k:'session',l:'Admission Session',type:'select',o:sess,v:defSess,req:1},
  {k:'obt',l:'Marks Obtained',type:'number',req:1},{k:'total',l:'Total Marks',type:'number',v:1100,req:1}];
 function save(extra){return function(v){return U.act('admission_save',Object.assign({},extra,v,{progId:pid(v.program)}))}}
 var T=U.table({el:'#T1',scope:'#F1',rows:D.admissions,skeys:['name','father','cnic','program','roll'],
  cols:[{sr:1,t:'#'},{t:'Applicant',f:function(r){return esc(r.name)+'<div class="small text-muted">'+esc(r.tracking)+(r.source==='Applied online'?' · online':'')+'</div>'}},{t:'Father',k:'father'},{t:'CNIC',k:'cnic'},{t:'Program',k:'program'},{t:'Session',k:'session'},{t:'Merit %',k:'merit'},{t:'Fee',f:function(r){return r.fee?B(r.feeStatus)+' <small class="text-muted">'+r.fee+'</small>':'<span class="text-muted">—</span>'}},{t:'Docs',f:function(r){return r.docs.length}},{t:'Status',k:'status',badge:1},{t:'Roll No.',f:function(r){return esc(r.roll||'—')}}]
   .concat(ca?[{t:'Action',acts:[{a:'edit',i:'pencil',t:'Edit',c:'secondary'},{a:'docs',i:'paperclip',t:'Documents',c:'info'},{a:'fee',i:'cash-coin',t:'Mark fee paid / unpaid',c:'warning'},{a:'chal',i:'receipt',t:'Print fee challan',c:'secondary'},{a:'sel',i:'check2-circle',t:'Select',c:'success'},{a:'rej',i:'x-circle',t:'Reject',c:'danger'},{a:'adm',i:'person-plus',t:'Admit as student',c:'primary'}]}]:[{t:'College',k:'college'},{t:'Action',acts:[{a:'docs',i:'paperclip',t:'View documents',c:'info'}]}]),
  on:ca?{docs:function(r){U.admDocs(r,true)},fee:function(r){U.act('admission_fee_mark',{id:r.id,paid:r.feeStatus!=='Paid'})},chal:function(r){U.printChallan(r)},edit:function(r){U.formModal({title:'Edit Application',fields:fields,vals:Object.assign({},r,{program:r.program}),onSave:save({id:r.id})})},
   sel:function(r){U.act('admission_decide',{id:r.id,decision:'Selected'})},
   rej:function(r){U.confirm({title:'Reject applicant',message:'Reject <b>'+esc(r.name)+'</b>?',type:'danger',yes:'Reject'},function(){U.act('admission_decide',{id:r.id,decision:'Rejected'})})},
   adm:function(r){U.confirm({title:'Admit as student',message:'Create a student account and roll number for <b>'+esc(r.name)+'</b> in '+esc(r.program)+'?'},function(){var x=U.post('/api/action/',{action:'admission_admit',id:r.id});if(x.status===200&&x.data.ok)U.showCreds(x.data);else U.toast((x.data&&x.data.error)||'Could not admit this applicant.','danger')})}}:{docs:function(r){U.admDocs(r,false)}}});
 var add=U.$('#addBtn');if(add){if(!ca)add.remove();else add.onclick=function(){U.formModal({title:'New Admission Application',fields:fields,onSave:save({})})}}
 var sb=U.$('#seatsBtn');if(sb){if(!ca)sb.remove();else sb.onclick=function(){var cur=function(n){return (D.seats||{})[ME.college+'|'+pid(n)]||0};
  U.formModal({title:'Approved Seats (per session)',fields:[{k:'program',l:'Program',type:'select',o:progs.map(function(p){return p.name+' (current: '+cur(p.name)+')'}),v:defProg+' (current: '+cur(defProg)+')'},{k:'seats',l:'Approved seats (0 = no limit)',type:'number',req:1}],
   onSave:function(v){var n=v.program.replace(/ \(current: \d+\)$/,'');return U.act('seats_save',{progId:pid(n),seats:v.seats})}})}}
 var mb=U.$('#meritBtn');if(mb){if(!ca)mb.remove();else mb.onclick=function(){
  U.formModal({title:'Generate Merit List',fields:[{k:'program',l:'Program',type:'select',o:progs.map(function(p){return p.name}),v:defProg},{k:'session',l:'Session',type:'select',o:sess,v:defSess},{k:'seats',l:'Seats (blank = approved seats)',type:'number'}],save:'Select top merit',
   onSave:function(v){return U.act('admission_merit',{progId:pid(v.program),session:v.session,seats:v.seats})}})}}};

/* ---------- Employees (university admin: college admins + teachers) ---------- */
P.employees=function(){
 var rows=D.admins.map(function(a){return {name:a.name,role:'College Admin',college:a.college,desig:a.desig||'College Admin',dept:a.dept||'—',email:a.email,joined:a.joined||'—',status:a.status}})
  .concat(D.teachers.map(function(t){return {name:t.name,role:'Teacher',college:t.college,desig:t.desig||'—',dept:t.dept||'—',email:t.email,joined:t.joined||'—',status:t.status}}));
 U.table({el:'#T1',scope:'#F1',rows:rows,pageSize:15,skeys:['name','role','college','desig','dept','email'],cols:[{sr:1,t:'#'},{t:'Name',k:'name'},{t:'Role',k:'role'},{t:'College',k:'college'},{t:'Designation',k:'desig'},{t:'Department',k:'dept'},{t:'Email',k:'email'},{t:'Joined',k:'joined'},{t:'Status',k:'status',badge:1}]});
 var add=U.$('#addBtn');if(add)add.remove()};

/* ---------- Custom fields: definitions + per-record values ---------- */
P.customFields=function(){
 var sa=ROLE==='super_admin',KINDS=['Text','Number','Date','Choice'],ENT=['Student','Teacher'];
 function toCode(m,v){return {Text:'TEXT',Number:'NUMBER',Date:'DATE',Choice:'CHOICE',Student:'STUDENT',Teacher:'TEACHER'}[v]}
 var fields=[{k:'label',l:'Field Label',req:1,w:6},{k:'entity',l:'Applies To',type:'select',o:ENT,w:3},{k:'kind',l:'Type',type:'select',o:KINDS,w:3},{k:'choices',l:'Options (Choice only, comma-separated)',w:12},{k:'req',l:'Required',type:'select',o:['No','Yes'],w:3}]
  .concat(sa?[{k:'college',l:'College (blank = all)',type:'select',o:[''].concat(D.colleges.map(function(c){return c.code})),w:9}]:[]);
 function payload(v,id){var o={label:v.label,entity:toCode(0,v.entity),kind:toCode(0,v.kind),choices:v.choices,required:v.req==='Yes',college:v.college};if(id)o.id=id;return o}
 var mine=function(f){return sa||f.collegeId===ME.college||!f.collegeId};
 U.table({el:'#T1',scope:'#F1',rows:D.customFields.map(function(f){return Object.assign({},f,{kindL:f.kind.charAt(0)+f.kind.slice(1).toLowerCase(),entL:f.entity.charAt(0)+f.entity.slice(1).toLowerCase(),req:f.required?'Yes':'No',opts:f.choices.join(', ')||'—'})}),skeys:['label','entL','college'],
  cols:[{sr:1,t:'#'},{t:'Field',k:'label'},{t:'Applies To',k:'entL'},{t:'Type',k:'kindL'},{t:'Options',k:'opts'},{t:'Required',k:'req'},{t:'College',k:'college'},{t:'Status',k:'status',badge:1},
   {t:'Action',acts:[{a:'edit',i:'pencil',t:'Edit',c:'secondary'},{a:'tog',i:'power',t:'Activate / Deactivate',c:'warning'}]}],
  on:{edit:function(f){if(!sa&&!f.collegeId)return U.toast('University-wide fields can only be edited by the university admin.','warning');
    U.formModal({title:'Edit Custom Field',fields:fields,vals:{label:f.label,entity:f.entL,kind:f.kindL,choices:f.opts==='—'?'':f.opts,req:f.req,college:f.collegeId},onSave:function(v){return U.act('customfield_save',payload(v,f.id))}})},
   tog:function(f){if(!sa&&!f.collegeId)return U.toast('University-wide fields can only be changed by the university admin.','warning');U.act('customfield_toggle',{id:f.id})}}});
 U.$('#addBtn').onclick=function(){U.formModal({title:'Add Custom Field',fields:fields,onSave:function(v){return U.act('customfield_save',payload(v))}})};
 /* fill values */
 var host=document.createElement('div');host.className='card mb-3';
 host.innerHTML='<div class="card-header"><i class="bi bi-pencil-square"></i> Fill Field Values</div><div class="card-body"><div class="row g-2 mb-2"><div class="col-12 col-md-3"><label class="form-label">Record Type</label><select class="form-select form-select-sm" id="cvEnt">'+ENT.map(function(e){return '<option>'+e+'</option>'}).join('')+'</select></div><div class="col-12 col-md-5"><label class="form-label">Record</label><select class="form-select form-select-sm" id="cvRec"></select></div></div><div id="cvForm"></div></div>';
 U.$('#T1').closest('.card').after(host);
 function recs(){return U.$('#cvEnt').value==='Student'?D.students.map(function(s){return {pk:s.pk,label:s.roll+' — '+s.name,college:s.collegeId,custom:s.custom||{},ref:s}}):D.teachers.map(function(t){return {pk:t.pk,label:t.id+' — '+t.name,college:t.college,custom:t.custom||{},ref:t}})}
 function draw(){var list=recs(),sel=U.$('#cvRec'),cur=sel.value;sel.innerHTML=list.map(function(r,i){return '<option value="'+i+'">'+esc(r.label)+'</option>'}).join('');if(cur&&list[cur])sel.value=cur;
  var r=list[+sel.value],ent=U.$('#cvEnt').value.toUpperCase(),box=U.$('#cvForm');
  if(!r){box.innerHTML='<div class="text-muted">No records.</div>';return}
  var defs=D.customFields.filter(function(f){return f.entity===ent&&f.status==='Active'&&(!f.collegeId||f.collegeId===r.college)});
  if(!defs.length){box.innerHTML='<div class="text-muted">No active '+ent.toLowerCase()+' fields apply to this record.</div>';return}
  box.innerHTML='<div class="row g-2">'+defs.map(function(f){var v=r.custom[f.id]||'',inp=f.kind==='CHOICE'?'<select class="form-select form-select-sm" data-f="'+f.id+'"><option value=""></option>'+f.choices.map(function(c){return '<option'+(c===v?' selected':'')+'>'+esc(c)+'</option>'}).join('')+'</select>':'<input class="form-control form-control-sm" data-f="'+f.id+'" type="'+(f.kind==='NUMBER'?'number':f.kind==='DATE'?'date':'text')+'" value="'+esc(v)+'">';
   return '<div class="col-12 col-md-4"><label class="form-label">'+esc(f.label)+(f.required?' *':'')+'</label>'+inp+'</div>'}).join('')+'</div><div class="mt-2"><button class="btn btn-sm btn-success" id="cvSave"><i class="bi bi-check-lg me-1"></i>Save Values</button></div>';
  U.$('#cvSave').onclick=function(){var vals={};U.$$('[data-f]',box).forEach(function(x){vals[x.dataset.f]=x.value});
   if(U.act('customvalues_save',{entity:ent,pk:r.pk,values:vals},null,true))r.ref.custom=vals}}
 U.$('#cvEnt').onchange=function(){U.$('#cvRec').value='';draw()};U.$('#cvRec').onchange=draw;draw()};

/* ---------- Print course registration card ---------- */
P.printReg=function(){
 var T=U.table({el:'#T1',scope:'#F1',rows:D.students,pageSize:15,skeys:['roll','name','program','college'],cols:[{sr:1,t:'#'},{t:'Roll No.',k:'roll'},{t:'Student',k:'name'},{t:'College',k:'college'},{t:'Program',k:'program'},{t:'Semester',k:'sem'},{t:'Registration',k:'regStatus',badge:1},
  {t:'Action',acts:[{a:'print',i:'printer',t:'Print registration card',c:'primary'}]}],
  on:{print:function(s){var cs=D.enrolledOf(s);if(!cs.length)return U.toast('This student has no registered courses to print.','warning');
   var tc=cs.reduce(function(a,c){return a+(+c.cr||0)},0);
   U.print('<div style="font-family:Arial,sans-serif;padding:24px;max-width:780px;margin:auto"><div style="text-align:center"><h2 style="margin:0">University of Poonch Rawalakot</h2><div>'+esc(s.college)+' (Affiliated College)</div><h3 style="margin:12px 0">Course Registration Card</h3></div>'+
   '<table style="width:100%;margin-bottom:12px;font-size:14px"><tr><td><b>Name:</b> '+esc(s.name)+'</td><td><b>Roll No.:</b> '+esc(s.roll)+'</td></tr><tr><td><b>Father:</b> '+esc(s.father||'—')+'</td><td><b>Registration No.:</b> '+esc(s.reg)+'</td></tr><tr><td><b>Program:</b> '+esc(s.program)+'</td><td><b>Semester:</b> '+esc(s.sem)+' &nbsp; <b>Session:</b> '+esc(s.session||'')+'</td></tr></table>'+
   '<table style="width:100%;border-collapse:collapse;font-size:14px"><thead><tr>'+['#','Course Code','Course Title','Type','Cr. Hrs'].map(function(h){return '<th style="border:1px solid #333;padding:5px;background:#eee;text-align:left">'+h+'</th>'}).join('')+'</tr></thead><tbody>'+
   cs.map(function(c,i){return '<tr>'+[i+1,esc(c.code),esc(c.title),esc(c.type),esc(c.cr)].map(function(x){return '<td style="border:1px solid #333;padding:5px">'+x+'</td>'}).join('')+'</tr>'}).join('')+
   '<tr><td colspan="4" style="border:1px solid #333;padding:5px;text-align:right"><b>Total Credit Hours</b></td><td style="border:1px solid #333;padding:5px"><b>'+tc+'</b></td></tr></tbody></table>'+
   '<div style="display:flex;justify-content:space-between;margin-top:56px;font-size:13px"><span>Student Signature</span><span>College Admin / Principal</span><span>University Controller</span></div></div>')}}});
 var add=U.$('#addBtn');if(add)add.remove();
 var q=new URLSearchParams(location.search).get('roll');if(q){var st=D.students.filter(function(x){return x.roll===q})[0];if(st&&T.o.on.print)T.o.on.print(st)}};
})();
