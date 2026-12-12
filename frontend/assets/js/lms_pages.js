/* LMS-aligned pages (menu of the main UPR LMS): students, admissions, academics, accounts, examination, reports.
   Works for the University Admin (inside a chosen college) and the College Admin; data is already scoped by the server. */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME,ROLE=document.body.getAttribute('data-role');
var SA=ROLE==='super_admin',CA=ROLE==='college_admin',TE=ROLE==='teacher';
var CAN=CA||(SA&&!!D.campus);                 /* may write (University Admin must first choose a college) */
var L=U.lms={},uid=0;

/* ---------- helpers ---------- */
function body(){return U.$('#pageBody')}
function strip(h){return String(h==null?'':h).replace(/<[^>]*>/g,' ').replace(/&amp;/g,'&').replace(/&nbsp;/g,' ').replace(/&middot;/g,'·').replace(/&rarr;/g,'->').replace(/\s+/g,' ').trim()}
function csvDownload(name,rows){var t=rows.map(function(r){return r.map(function(c){c=String(c==null?'':c);if(/^[=+\-@\t\r]/.test(c))c="'"+c;return '"'+c.replace(/"/g,'""')+'"'}).join(',')}).join('\r\n');
 var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t],{type:'text/csv'}));a.download=name;document.body.appendChild(a);a.click();a.remove()}
L.csv=csvDownload;L.strip=strip;L.CAN=CAN;
L.collegeName=function(){return D.campus?D.campus.name:(ME.college?D.college(ME.college).name:'All Affiliated Colleges')};
L.semLbl=function(c){return c.sem+' ('+c.session+')'};
L.crFmt=function(c){return c.ctype==='PRACTICAL'?c.cr+'(0,'+c.cr+')':c.cr+'('+c.cr+',0)'};
L.count=function(rows,fn){var m={};rows.forEach(function(r){var k=fn(r);m[k]=(m[k]||0)+1});return m};
L.sum=function(a,f){return a.reduce(function(x,r){return x+(+(f?f(r):r)||0)},0)};
L.money=function(n){return 'PKR '+Number(n||0).toLocaleString('en-US')};
L.note=function(html,type){body().insertAdjacentHTML('beforeend','<div class="alert alert-'+(type||'info')+' py-2 small">'+html+'</div>')};
L.needCollege=function(){if(SA&&!D.campus)L.note('You are viewing <b>all affiliated colleges</b>. To make changes, first choose a college under <a href="campuses.html">Campuses</a>.','warning')};
L.card=function(title,inner,tools){var id='C'+(++uid);body().insertAdjacentHTML('beforeend','<div class="card mb-3" id="'+id+'"><div class="card-header d-flex flex-wrap justify-content-between align-items-center gap-2"><span>'+title+'</span><span class="d-flex gap-1 flex-wrap" data-tools>'+(tools||'')+'</span></div><div class="card-body">'+inner+'</div></div>');return U.$('#'+id)};
L.stats=function(list){return '<div class="mb-2">'+list.map(function(s){return '<span class="stat-pill">'+s[0]+': <b>'+s[1]+'</b></span>'}).join('')+'</div>'};

/* table card: filter bar + CSV/print toolbar + table. o:{title,rows,cols,filters:[{k,l}],skeys,pageSize,tools,on,fv,fx,select,csv,rowCls,sort} */
L.view=function(o){
 var n=++uid,fid='F'+n,tid='T'+n;
 var filt='<form id="'+fid+'" class="filter-card mb-2" onsubmit="return false"><div class="row g-2 align-items-end"><div class="col-12 col-md-4"><label class="form-label">Search</label><input type="search" class="form-control form-control-sm" data-search placeholder="Search..."></div>'+
  (o.filters||[]).map(function(f){return '<div class="col-6 col-md-2"><label class="form-label">'+f.l+'</label><select class="form-select form-select-sm" data-filter="'+f.k+'"><option value="">All</option></select></div>'}).join('')+
  '<div class="col-auto"><button type="button" class="btn btn-sm btn-light border" data-reset title="Reset filters"><i class="bi bi-arrow-counterclockwise"></i></button></div></div></form>';
 var tools=(o.tools||'')+(o.csv===false?'':'<button type="button" class="btn btn-sm btn-outline-success" data-csv><i class="bi bi-filetype-csv me-1"></i>CSV</button><button type="button" class="btn btn-sm btn-outline-secondary" data-print><i class="bi bi-printer me-1"></i>Print</button>');
 var card=L.card(o.title||'',(o.top||'')+filt+'<div id="'+tid+'" class="lms-table"></div>',tools);
 var T=U.table({el:'#'+tid,scope:'#'+fid,rows:o.rows||[],cols:o.cols,pageSize:o.pageSize||15,skeys:o.skeys,on:o.on||{},fv:o.fv,fx:o.fx,select:o.select,onSelect:o.onSelect,rowCls:o.rowCls,sort:o.sort,onDraw:o.onDraw});
 function data(){var cols=o.cols.filter(function(c){return !c.acts});
  var rows=T.filtered().map(function(r,i){return cols.map(function(c){return c.sr?i+1:(c.x?c.x(r):(c.k?r[c.k]:strip(c.f?c.f(r,i):'')))})});
  return {head:cols.map(function(c){return strip(c.t)}),rows:rows}}
 var b=U.$('[data-csv]',card);if(b)b.onclick=function(){var d=data();csvDownload((o.name||'report')+'.csv',[d.head].concat(d.rows))};
 b=U.$('[data-print]',card);if(b)b.onclick=function(){var d=data();U.print(U.docs.report(strip(o.title||'Report'),d.head,d.rows,L.collegeName()))};
 T.card=card;return T};

/* page shell for pages that only need a heading */
function fieldsRow(list){return '<div class="row g-2 align-items-end">'+list.join('')+'</div>'}
function sel(id,label,opts,w){return '<div class="col-12 col-md-'+(w||3)+'"><label class="form-label small mb-0">'+label+'</label><select class="form-select form-select-sm" id="'+id+'">'+opts.map(function(o){return typeof o==='object'?'<option value="'+esc(o.v)+'">'+esc(o.t)+'</option>':'<option>'+esc(o)+'</option>'}).join('')+'</select></div>'}
function maxSem(rows){return Math.max.apply(null,[4].concat(rows.map(function(r){return r.sem||0})))}
function showCollege(){return SA&&!D.campus}
function adminCols(){return showCollege()?[{t:'College',k:'college'}]:[]}
function myProgs(){return D.programs.filter(function(p){var c=D.college(ME.college||(D.campus&&D.campus.id));return !c||!c.programs||c.programs.split(',').map(function(x){return x.trim()}).indexOf(p.name)>-1})}
function stuName(s){return esc(s.roll+' — '+s.name)}

/* ================= STUDENTS ================= */
P.lmsStudents=function(){
 L.view({title:'Students',name:'students',rows:D.students,skeys:['roll','reg','name','father','program','category'],filters:[{k:'program',l:'Program'},{k:'sem',l:'Semester'},{k:'status',l:'Status'}],
  cols:[{sr:1,t:'#'},{t:'Photo',f:function(r){return U.avatar(r.photo,r.name,30)}},{t:'Roll No.',k:'roll'},{t:'Registration No.',k:'reg'},{t:'Student',k:'name'},{t:'Father',k:'father'}].concat(adminCols().length?[{t:'College',k:'college'}]:[],
   [{t:'Program',k:'program'},{t:'Sem',k:'sem'},{t:'Session',k:'admSession'},{t:'Category',f:function(r){return esc(r.category||'—')}},{t:'Status',k:'status',badge:1},{t:'Action',acts:[{a:'v',i:'person-lines-fill',t:'View'}]}]),
  on:{v:function(r){U.detail('Student Profile',[['Photo',U.avatar(r.photo,r.name,96)],['Name',esc(r.name)],['Father',esc(r.father)],['Roll No.',esc(r.roll)],['Registration No.',esc(r.reg)],['College',esc(r.college)],['Program',esc(r.program)],['Semester','Semester '+r.sem],['Admission session',esc(r.admSession)],['Category',esc(r.category||'—')],['Registration',r.regStatus],['Status',B(r.status)]])}}});
 var t=U.$('[data-tools]',body().lastElementChild);if(t)t.insertAdjacentHTML('afterbegin','<a class="btn btn-sm btn-primary" href="/students/create/"><i class="bi bi-person-plus me-1"></i>Add new student</a>')};

P.universityRegistration=function(){L.needCollege();
 var T=L.view({title:'University Registration',name:'university_registration',rows:D.students,skeys:['roll','reg','name','program'],select:CAN,filters:[{k:'program',l:'Program'},{k:'sem',l:'Semester'},{k:'admSession',l:'Session'}],
  tools:CAN?'<button class="btn btn-sm btn-primary" id="regSel"><i class="bi bi-hash me-1"></i>Assign numbers (selected)</button><button class="btn btn-sm btn-success" id="regAll"><i class="bi bi-hash me-1"></i>Assign all missing</button>':'',
  cols:[{t:'Roll No.',k:'roll'},{t:'Student',k:'name'},{t:'Program',k:'program'},{t:'Session',k:'admSession'},{t:'University Registration No.',f:function(r){return r.reg&&r.reg!=='—'?'<b>'+esc(r.reg)+'</b>':'<span class="badge text-bg-warning">Not registered</span>'},x:function(r){return r.reg}}].concat(CAN?[{t:'Action',acts:[{a:'e',i:'pencil',t:'Set registration number',c:'secondary'}]}]:[]),
  on:{e:function(r){U.formModal({title:'Registration number — '+esc(r.roll),fields:[{k:'reg',l:'University Registration Number',req:1,w:12,v:r.reg==='—'?'':r.reg}],onSave:function(v){return U.act('registration_set',{pk:r.pk,reg:v.reg})}})}}});
 if(CAN){U.$('#regAll').onclick=function(){U.confirm({title:'Assign registration numbers',message:'Give every student of this college who has no registration number a new one?'},function(){U.act('registration_assign',{})})};
  U.$('#regSel').onclick=function(){var s=T.selected();if(!s.length)return U.toast('Tick the students first.','warning');U.act('registration_assign',{ids:s.map(function(x){return x.pk})})}}};

P.courseRegistration=function(){
 var rows=D.students.map(function(s){var cs=D.enrolledOf(s);return Object.assign({},s,{nCourses:cs.length,credits:L.sum(cs,function(c){return c.cr}),offered:D.coursesOf(s).length})});
 L.view({title:'Course Registration (UGS)',name:'course_registration',rows:rows,skeys:['roll','name','program'],filters:[{k:'program',l:'Program'},{k:'sem',l:'Semester'},{k:'regStatus',l:'Registration'}],
  cols:[{sr:1,t:'#'},{t:'Roll No.',k:'roll'},{t:'Student',k:'name'},{t:'Program',k:'program'},{t:'Sem',k:'sem'},{t:'Registered Courses',k:'nCourses'},{t:'Offered',k:'offered'},{t:'Credit Hrs',k:'credits'},{t:'Registration',k:'regStatus',badge:1},{t:'Action',acts:[{a:'v',i:'eye',t:'View registered courses'},{a:'p',i:'printer',t:'Print registration card',c:'secondary'}]}],
  on:{v:function(s){var cs=D.enrolledOf(s);U.modal({title:'Registered courses — '+esc(s.roll),body:cs.length?'<table class="table table-sm table-bordered"><thead><tr><th>Code</th><th>Title</th><th>Cr.</th></tr></thead><tbody>'+cs.map(function(c){return '<tr><td>'+esc(c.code)+'</td><td>'+esc(c.title)+'</td><td>'+L.crFmt(c)+'</td></tr>'}).join('')+'</tbody></table>':'<div class="text-muted">No courses registered yet.</div>'})},
   p:function(s){if(!D.enrolledOf(s).length)return U.toast('No registered courses to print.','warning');location.href='registration_print.html?roll='+encodeURIComponent(s.roll)}}})};

function matrix(o){ /* group rows -> columns */
 var m={},rows=o.rows;rows.forEach(function(r){var k=o.key(r);m[k]=m[k]||{label:o.label(r),college:r.college,cells:{},total:0};var c=o.col(r);m[k].cells[c]=(m[k].cells[c]||0)+1;m[k].total++});
 var ks=Object.keys(m).sort(),colsN=o.cols,tot={label:'Total',cells:{},total:0,__total:1};
 var out=ks.map(function(k){var x=m[k];colsN.forEach(function(c){tot.cells[c]=(tot.cells[c]||0)+(x.cells[c]||0)});tot.total+=x.total;return x});if(out.length)out.push(tot);
 var cols=[{t:o.head,f:function(r){return r.__total?'<b>Total</b>':esc(r.label)},x:function(r){return r.label}}].concat(o.cols.map(function(c){return {t:o.colTitle(c),f:function(r){return r.cells[c]||0},x:function(r){return r.cells[c]||0}}}),[{t:'Total',f:function(r){return '<b>'+r.total+'</b>'},x:function(r){return r.total}}]);
 return {rows:out,cols:cols}}
P.strengthProgram=function(){var n=maxSem(D.students),sems=[];for(var i=1;i<=n;i++)sems.push(i);
 var g=matrix({rows:D.students,key:function(r){return r.college+'|'+r.program},label:function(r){return (showCollege()?r.college+' — ':'')+r.program},head:'Program',cols:sems,col:function(r){return r.sem},colTitle:function(c){return 'Sem '+c}});
 L.view({title:'Student Strength Report (Program Wise)',name:'strength_program',rows:g.rows,cols:g.cols,rowCls:function(r){return r.__total?'rpt-total':''},pageSize:50})};
P.strengthSession=function(){var sess=U.uniq(D.students,'admSession');
 var g=matrix({rows:D.students,key:function(r){return r.admSession+'|'+r.college+'|'+r.program},label:function(r){return r.admSession+' — '+(showCollege()?r.college+' — ':'')+r.program},head:'Admission Session / Program',cols:['Active','Inactive','Suspended','Completed'],col:function(r){return r.status},colTitle:function(c){return c}});
 L.view({title:'Student Strength Report (Session Wise)',name:'strength_session',rows:g.rows,cols:g.cols,rowCls:function(r){return r.__total?'rpt-total':''},pageSize:50})};
P.afcStrength=function(){var n=maxSem(D.students),sems=[];for(var i=1;i<=n;i++)sems.push(i);
 var g=matrix({rows:D.students,key:function(r){return r.college+'|'+r.program},label:function(r){return r.college+' — '+r.program+' ('+r.ptype+')'},head:'Affiliated College / Program',cols:sems,col:function(r){return r.sem},colTitle:function(c){return 'Sem '+c}});
 L.view({title:'AFC (Affiliated Colleges) Student Strength Report',name:'afc_strength',rows:g.rows,cols:g.cols,rowCls:function(r){return r.__total?'rpt-total':''},pageSize:50})};

P.registerCourses=function(){L.needCollege();
 var c=L.card('Register courses for a student','<div id="rcBox"></div>');
 var box=U.$('#rcBox',c);box.innerHTML=fieldsRow([sel('rcStu','Student',D.students.map(function(s){return {v:s.pk,t:s.roll+' — '+s.name+' ('+s.program+', Sem '+s.sem+')'}}),8)])+'<div id="rcList" class="mt-3"></div>';
 function draw(){var s=D.students.filter(function(x){return String(x.pk)===U.$('#rcStu').value})[0],host=U.$('#rcList');
  if(!s){host.innerHTML='<div class="text-muted">No students.</div>';return}
  var cs=D.coursesOf(s);if(!cs.length){host.innerHTML='<div class="alert alert-warning py-2 mb-0">No courses are offered for '+esc(s.program)+' Semester '+s.sem+' yet (Academics &gt; Offer Courses).</div>';return}
  host.innerHTML='<table class="table table-sm table-bordered lms-table"><thead><tr><th style="width:36px"></th><th>Code</th><th>Title</th><th>Cr.</th><th>Teacher</th></tr></thead><tbody>'+cs.map(function(k){var on=(s.enrolled||[]).indexOf(k.id)>-1;return '<tr><td><input type="checkbox" class="form-check-input" data-o="'+k.id+'"'+(on?' checked':'')+'></td><td>'+esc(k.code)+'</td><td>'+esc(k.title)+'</td><td>'+L.crFmt(k)+'</td><td>'+esc(k.teacherName)+'</td></tr>'}).join('')+'</tbody></table>'+(CAN?'<button class="btn btn-primary btn-sm" id="rcGo"><i class="bi bi-check2-square me-1"></i>Register selected courses</button>':'');
  var go=U.$('#rcGo');if(go)go.onclick=function(){var ids=U.$$('[data-o]',host).filter(function(i){return i.checked}).map(function(i){return +i.dataset.o});U.act('admin_register_courses',{student:s.pk,offerings:ids})}}
 U.$('#rcStu').onchange=draw;draw()};

P.studentsBulk=function(){L.needCollege();
 var cats=D.categories.filter(function(x){return x.status==='Active'});
 var T=L.view({title:'Bulk Update — Students',name:'students_bulk',rows:D.students,skeys:['roll','name','program'],select:CAN,filters:[{k:'program',l:'Program'},{k:'sem',l:'Semester'},{k:'status',l:'Status'}],csv:false,
  top:CAN?'<div class="lms-panel"><div class="row g-2 align-items-end">'+sel('bkStatus','Set status',['(no change)','Active','Inactive','Suspended','Completed'],3)+sel('bkSem','Move to semester',['(no change)'].concat([1,2,3,4,5,6,7,8,9,10]),3)+sel('bkCat','Set category',[{v:'__keep__',t:'(no change)'},{v:'',t:'(clear category)'}].concat(cats.map(function(c){return {v:c.id,t:c.name}})),3)+'<div class="col-auto"><button class="btn btn-primary btn-sm" id="bkGo"><i class="bi bi-lightning-charge me-1"></i>Apply to selected</button></div></div><div class="small text-muted mt-1">Tick students in the table, choose the change(s), then press Apply.</div></div>':'',
  cols:[{t:'Roll No.',k:'roll'},{t:'Student',k:'name'},{t:'Program',k:'program'},{t:'Sem',k:'sem'},{t:'Category',f:function(r){return esc(r.category||'—')}},{t:'Status',k:'status',badge:1}]});
 if(CAN)U.$('#bkGo').onclick=function(){var s=T.selected();if(!s.length)return U.toast('Tick at least one student.','warning');
  var p={ids:s.map(function(x){return x.pk})},st=U.$('#bkStatus').value,sm=U.$('#bkSem').value,ct=U.$('#bkCat').value;
  if(st!=='(no change)')p.status=st;if(sm!=='(no change)')p.semester=+sm;p.category=ct;
  U.confirm({title:'Apply bulk update',message:'Update <b>'+s.length+'</b> student(s)?'},function(){U.act('student_bulk_update',p)})}};

/* ================= ADMISSIONS ================= */
function admFilters(){return [{k:'program',l:'Program'},{k:'session',l:'Session'},{k:'status',l:'Status'}]}
P.admissionReport=function(){
 var m={};D.admissions.forEach(function(a){var k=a.session+'|'+a.college+'|'+a.program;m[k]=m[k]||{session:a.session,college:a.college,program:a.program,n:0,Applied:0,Selected:0,Rejected:0,Admitted:0,paid:0,elig:0};var x=m[k];x.n++;x[a.status]++;if(a.feeStatus==='Paid')x.paid++;if(a.eligible)x.elig++});
 var rows=Object.keys(m).sort().map(function(k){return m[k]});
 L.view({title:'Admission Report',name:'admission_report',rows:rows,skeys:['session','program','college'],filters:[{k:'session',l:'Session'},{k:'program',l:'Program'}],
  cols:[{t:'Session',k:'session'}].concat(adminCols(),[{t:'Program',k:'program'},{t:'Applications',k:'n'},{t:'Fee paid',k:'paid'},{t:'Eligible',k:'elig'},{t:'Applied',k:'Applied'},{t:'Selected',k:'Selected'},{t:'Rejected',k:'Rejected'},{t:'Admitted',k:'Admitted'}])})};

P.entryTest=function(){L.needCollege();
 L.view({title:'Entry Test',name:'entry_test',rows:D.admissions,skeys:['name','father','cnic','program'],filters:admFilters(),
  cols:[{sr:1,t:'#'},{t:'Applicant',k:'name'},{t:'CNIC',k:'cnic'},{t:'Program',k:'program'},{t:'Session',k:'session'},{t:'Merit %',k:'merit'},{t:'Test marks',f:function(r){return r.test==null?'<span class="text-muted">Not recorded</span>':r.test+' / '+r.testTotal},x:function(r){return r.test==null?'':r.test+'/'+r.testTotal}},
   {t:'Test %',f:function(r){return r.test==null?'—':(100*r.test/r.testTotal).toFixed(2)}},{t:'Status',k:'status',badge:1}].concat(CAN?[{t:'Action',acts:[{a:'e',i:'pencil-square',t:'Record entry test marks',dis:function(r){return r.status==='Admitted'?'Already admitted':false}}]}]:[]),
  on:{e:function(r){U.formModal({title:'Entry test — '+esc(r.name),fields:[{k:'marks',l:'Marks obtained',type:'number',w:6,v:r.test==null?'':r.test},{k:'total',l:'Total marks',type:'number',w:6,v:r.testTotal,req:1}],onSave:function(v){return U.act('admission_entry_test',{id:r.id,marks:v.marks,total:v.total})}})}}})};

P.admissionFeeEligibility=function(){L.needCollege();
 L.view({title:'Update Fee / Eligibility',name:'admission_fee_eligibility',rows:D.admissions,skeys:['name','father','cnic','program'],filters:admFilters().concat([{k:'feeStatus',l:'Fee'}]),
  cols:[{sr:1,t:'#'},{t:'Applicant',k:'name'},{t:'Program',k:'program'},{t:'Session',k:'session'},{t:'Fee',f:function(r){return r.fee?B(r.feeStatus)+' <span class="small-sub">'+L.money(r.fee)+'</span>':'—'},x:function(r){return r.feeStatus}},
   {t:'Eligible',f:function(r){return r.eligible?'<span class="badge text-bg-success">Eligible</span>':'<span class="badge text-bg-danger">Not eligible</span>'},x:function(r){return r.eligible?'Eligible':'Not eligible'}},{t:'Remarks',f:function(r){return esc(r.remarks||'—')}},{t:'Status',k:'status',badge:1}]
   .concat(CAN?[{t:'Action',acts:[{a:'f',i:'cash-coin',t:'Mark fee paid / unpaid',c:'warning',dis:function(r){return r.status==='Admitted'?'Already admitted':false}},{a:'e',i:'patch-check',t:'Set eligibility',c:'primary',dis:function(r){return r.status==='Admitted'?'Already admitted':false}}]}]:[]),
  on:{f:function(r){U.act('admission_fee_set',{id:r.id,paid:r.feeStatus!=='Paid'})},e:function(r){U.formModal({title:'Eligibility — '+esc(r.name),fields:[{k:'eligible',l:'Eligibility',type:'select',o:['Eligible','Not eligible'],v:r.eligible?'Eligible':'Not eligible',w:5},{k:'remarks',l:'Remarks',w:7,v:r.remarks}],onSave:function(v){return U.act('admission_eligibility',{id:r.id,eligible:v.eligible==='Eligible',remarks:v.remarks})}})}}})};

P.meritList=function(){
 var progs=U.uniq(D.admissions,'program'),sess=U.uniq(D.admissions,'session');
 var c=L.card('Merit List','<div id="mlBox"></div>');var box=U.$('#mlBox',c);
 box.innerHTML=fieldsRow([sel('mlProg','Program',progs.length?progs:['—'],4),sel('mlSess','Session',sess.length?sess:['—'],3),SA||!CA?'':'<div class="col-auto"><button class="btn btn-sm btn-success" id="mlGen"><i class="bi bi-trophy me-1"></i>Select top merit (fills seats)</button></div>'])+'<div id="mlOut" class="mt-3"></div>';
 function draw(){var p=U.$('#mlProg').value,s=U.$('#mlSess').value,rows=D.admissions.filter(function(a){return a.program===p&&a.session===s}).sort(function(a,b){return b.merit-a.merit}).map(function(a,i){return Object.assign({},a,{rank:i+1})});
  var seats=(D.seats||{})[(ME.college||(D.campus&&D.campus.id))+'|'+((D.progBy(p)||{}).id)]||0;
  U.$('#mlOut').innerHTML='<div class="mb-2 small">Approved seats: <b>'+(seats||'not set')+'</b> · Applicants: <b>'+rows.length+'</b> · Selected/Admitted: <b>'+rows.filter(function(r){return r.status==='Selected'||r.status==='Admitted'}).length+'</b></div><div id="mlT" class="lms-table"></div>';
  U.table({el:'#mlT',rows:rows,pageSize:25,cols:[{t:'Rank',k:'rank'},{t:'Applicant',k:'name'},{t:'Father',k:'father'},{t:'Marks',f:function(r){return r.obt+' / '+r.total}},{t:'Merit %',k:'merit'},{t:'Entry test',f:function(r){return r.test==null?'—':r.test+'/'+r.testTotal}},{t:'Fee',k:'feeStatus',badge:1},{t:'Eligible',f:function(r){return r.eligible?'Yes':'<span class="text-danger">No</span>'}},{t:'Status',k:'status',badge:1}]})}
 U.$('#mlProg').onchange=draw;U.$('#mlSess').onchange=draw;draw();
 var g=U.$('#mlGen');if(g)g.onclick=function(){var p=D.progBy(U.$('#mlProg').value);U.formModal({title:'Generate merit list',fields:[{k:'seats',l:'Seats (blank = approved seats)',type:'number',w:12}],save:'Select top merit',onSave:function(v){return U.act('admission_merit',{progId:p.id,session:U.$('#mlSess').value,seats:v.seats})}})};
 var t=U.$('[data-tools]',c);t.innerHTML='<button class="btn btn-sm btn-outline-secondary" id="mlPrint"><i class="bi bi-printer me-1"></i>Print</button>';
 U.$('#mlPrint').onclick=function(){var p=U.$('#mlProg').value,s=U.$('#mlSess').value,rows=D.admissions.filter(function(a){return a.program===p&&a.session===s}).sort(function(a,b){return b.merit-a.merit});
  U.print(U.docs.report('Merit List — '+p+' ('+s+')',['Rank','Applicant','Father','Marks','Merit %','Status'],rows.map(function(a,i){return [i+1,a.name,a.father,a.obt+'/'+a.total,a.merit,a.status]}),L.collegeName()))}};

P.admissionChallan=function(){L.needCollege();
 L.view({title:'New Admission Challan',name:'admission_challans',rows:D.admissions,skeys:['name','cnic','challan','tracking'],filters:admFilters().concat([{k:'feeStatus',l:'Fee'}]),
  cols:[{sr:1,t:'#'},{t:'Applicant',k:'name'},{t:'Program',k:'program'},{t:'Session',k:'session'},{t:'Challan No.',f:function(r){return esc(r.challan||'—')},x:function(r){return r.challan}},{t:'Amount',f:function(r){return r.fee?L.money(r.fee):'—'},x:function(r){return r.fee}},{t:'Fee',k:'feeStatus',badge:1},
   {t:'Action',acts:(CAN?[{a:'n',i:'receipt',t:'Issue new challan',c:'primary',dis:function(r){return r.feeStatus==='Paid'?'Fee already paid':false}}]:[]).concat([{a:'p',i:'printer',t:'Print challan',c:'secondary',dis:function(r){return r.challan?false:'No challan issued yet'}}])}],
  on:{n:function(r){U.formModal({title:'Issue admission challan — '+esc(r.name),fields:[{k:'option',l:'Program option',type:'select',o:['First option','Second option','Third option'],w:12}],save:'Issue challan',
    onSave:function(v){var x=U.post('/api/action/',{action:'admission_challan_create',id:r.id,option:v.option});if(x.status===200&&x.data.ok){try{sessionStorage.setItem('upr_flash',JSON.stringify({m:x.data.message}))}catch(e){}location.reload();return true}U.toast((x.data&&x.data.error)||'Could not issue challan.','danger');return false}})},
   p:function(r){U.printChallan(r)}}})};

P.studentCategories=function(){L.needCollege();
 var fields=[{k:'name',l:'Category name',req:1,w:6},{k:'description',l:'Description',w:6}];
 L.view({title:'Student Categories',name:'student_categories',rows:D.categories,skeys:['name','description'],tools:CAN?'<button class="btn btn-sm btn-success" id="catAdd"><i class="bi bi-plus-lg me-1"></i>Add category</button>':'',
  cols:[{sr:1,t:'#'},{t:'Category',k:'name'},{t:'Description',f:function(r){return esc(r.description||'—')}},{t:'Applies to',k:'collegeName'},{t:'Students',k:'students'},{t:'Applicants',k:'applicants'},{t:'Status',k:'status',badge:1}].concat(CAN?[{t:'Action',acts:[{a:'e',i:'pencil',t:'Edit',c:'secondary'},{a:'t',i:'power',t:'Activate / Deactivate',c:'warning'}]}]:[]),
  on:{e:function(r){U.formModal({title:'Edit category',fields:fields,vals:r,onSave:function(v){return U.act('category_save',Object.assign({id:r.id},v))}})},t:function(r){U.act('category_toggle',{id:r.id})}}});
 var a=U.$('#catAdd');if(a)a.onclick=function(){U.formModal({title:'Add category',fields:fields,onSave:function(v){return U.act('category_save',v)}})}};

P.admissionsBulk=function(){L.needCollege();var cats=D.categories.filter(function(x){return x.status==='Active'});
 var T=L.view({title:'Bulk Update — Admissions',name:'admissions_bulk',rows:D.admissions,skeys:['name','cnic','program'],select:CAN,filters:admFilters(),csv:false,
  top:CAN?'<div class="lms-panel"><div class="row g-2 align-items-end">'+sel('abFee','Application fee',['(no change)','Paid','Unpaid'],3)+sel('abEl','Eligibility',['(no change)','Yes','No'],3)+sel('abCat','Category',[{v:'__keep__',t:'(no change)'},{v:'',t:'(clear category)'}].concat(cats.map(function(c){return {v:c.id,t:c.name}})),3)+'<div class="col-auto"><button class="btn btn-primary btn-sm" id="abGo"><i class="bi bi-lightning-charge me-1"></i>Apply to selected</button></div></div><div class="small text-muted mt-1">Admitted applicants are skipped.</div></div>':'',
  cols:[{t:'Applicant',k:'name'},{t:'Program',k:'program'},{t:'Session',k:'session'},{t:'Fee',k:'feeStatus',badge:1},{t:'Eligible',f:function(r){return r.eligible?'Yes':'No'}},{t:'Category',f:function(r){return esc(r.category||'—')}},{t:'Status',k:'status',badge:1}]});
 if(CAN)U.$('#abGo').onclick=function(){var s=T.selected();if(!s.length)return U.toast('Tick at least one applicant.','warning');var p={ids:s.map(function(x){return x.id})},f=U.$('#abFee').value,e=U.$('#abEl').value;
  if(f!=='(no change)')p.fee=f;if(e!=='(no change)')p.eligible=e;p.category=U.$('#abCat').value;U.confirm({title:'Apply bulk update',message:'Update <b>'+s.length+'</b> application(s)?'},function(){U.act('admission_bulk',p)})}};

P.admissionDetailed=function(){
 L.view({title:'Admission Detailed Report',name:'admission_detailed_report',rows:D.admissions,skeys:['name','father','cnic','program','tracking','roll'],filters:admFilters().concat([{k:'category',l:'Category'}]),
  cols:[{sr:1,t:'#'},{t:'Tracking',k:'tracking'},{t:'Applicant',k:'name'},{t:'Father',k:'father'},{t:'CNIC',k:'cnic'},{t:'Phone',k:'phone'}].concat(adminCols(),[{t:'Program',k:'program'},{t:'Session',k:'session'},{t:'Marks',f:function(r){return r.obt+'/'+r.total},x:function(r){return r.obt+'/'+r.total}},{t:'Merit %',k:'merit'},{t:'Entry test',f:function(r){return r.test==null?'—':r.test+'/'+r.testTotal},x:function(r){return r.test==null?'':r.test+'/'+r.testTotal}},{t:'Category',f:function(r){return esc(r.category||'—')},x:function(r){return r.category}},{t:'Fee',k:'feeStatus'},{t:'Eligible',f:function(r){return r.eligible?'Yes':'No'}},{t:'Status',k:'status',badge:1},{t:'Roll No.',f:function(r){return esc(r.roll||'—')},x:function(r){return r.roll}}])})};

P.passedOut=function(){
 var rows=D.results.filter(function(r){return r.final&&r.dmc==='Passed'||(r.status==='Completed')}).map(function(r){var s=D.students[r.idx]||r;return {roll:r.roll,name:r.name,program:r.program,college:r.college,session:(D.students[r.idx]||{}).admSession||'',cgpa:r.cgpa==null?'—':r.cgpa,result:r.dmc,reg:(D.students[r.idx]||{}).reg||''}});
 L.view({title:'Admission Passed Out Report',name:'admission_passed_out',rows:rows,skeys:['roll','name','program','reg'],filters:[{k:'program',l:'Program'},{k:'session',l:'Admission session'}],
  cols:[{sr:1,t:'#'},{t:'Roll No.',k:'roll'},{t:'Registration No.',k:'reg'},{t:'Student',k:'name'}].concat(adminCols(),[{t:'Program',k:'program'},{t:'Admission session',k:'session'},{t:'CGPA',k:'cgpa'},{t:'Result',k:'result',badge:1}])})};

/* ================= ACADEMICS ================= */
P.programmes=function(){
 var cnt=L.count(D.students,function(s){return s.progId});
 var rows=(CA||D.campus?myProgs():D.programs).map(function(p){return Object.assign({},p,{students:cnt[p.id]||0,seat:(D.seats||{})[(ME.college||(D.campus&&D.campus.id))+'|'+p.id]||'—'})});
 L.view({title:'Programmes',name:'programmes',rows:rows,skeys:['id','name','disc','deptName'],filters:[{k:'type',l:'Type'}],
  cols:[{sr:1,t:'#'},{t:'Code',k:'id'},{t:'Programme',k:'name'},{t:'Type',k:'type'},{t:'Duration (yrs)',k:'years'},{t:'Semesters',k:'semesters'},{t:'Discipline',k:'disc'},{t:'Department',f:function(r){return esc(r.deptName||'—')},x:function(r){return r.deptName}},{t:'Approved seats',k:'seat'},{t:'Students',k:'students'}]})};
P.sessions=function(){
 var SF=[{k:'name',l:'Session Name',req:1},{k:'start',l:'Start Date',type:'date',req:1},{k:'end',l:'End Date',type:'date',req:1},{k:'status',l:'Status',type:'select',o:['Active','Closed','Upcoming']}];
 L.view({title:'Academic Sessions',name:'sessions',rows:D.sessionRows,skeys:['name'],filters:[{k:'status',l:'Status'}],tools:SA?'<button class="btn btn-sm btn-success" id="sAdd"><i class="bi bi-plus-lg me-1"></i>Add session</button>':'',
  cols:[{sr:1,t:'#'},{t:'Session',k:'name'},{t:'Start',k:'start'},{t:'End',k:'end'},{t:'Status',k:'status',badge:1}].concat(SA?[{t:'Action',acts:[{a:'e',i:'pencil',t:'Edit',c:'secondary'}]}]:[]),
  on:{e:function(r){U.formModal({title:'Edit Academic Session',fields:SF,vals:r,onSave:function(v){return U.act('session_save',Object.assign({id:r.id},v))}})}}});
 var a=U.$('#sAdd');if(a)a.onclick=function(){U.formModal({title:'Add Academic Session',fields:SF,onSave:function(v){return U.act('session_save',v)}})};
 var cl=D.campus?D.college(D.campus.id):(ME.college?D.college(ME.college):null);if(cl)L.note('Current academic session of <b>'+esc(cl.name)+'</b>: <b>'+esc(cl.session||'not assigned')+'</b>')};

P.offeredCourses=function(){
 L.view({title:'Offered Courses',name:'offered_courses',rows:D.courses,skeys:['code','title','program','teacherName'],filters:[{k:'program',l:'Programme'},{k:'sem',l:'Semester'},{k:'teacherName',l:'Teacher'}],
  cols:[{sr:1,t:'#'},{t:'Course Code',k:'code'},{t:'Course Title',k:'title'}].concat(adminCols(),[{t:'Programme',k:'program'},{t:'Semester',f:function(c){return L.semLbl(c)},x:L.semLbl},{t:'Cr. Hrs',f:L.crFmt,x:L.crFmt},{t:'Teacher',k:'teacherName'},{t:'Students',f:function(c){return (c.rolls||[]).length},x:function(c){return (c.rolls||[]).length}},{t:'Status',k:'status',badge:1},{t:'Class',acts:[{a:'c',i:'door-open',t:'Access classroom'}]}]),
  on:{c:function(c){location.href='classroom.html?id='+c.id}}});
 if(SA)L.note('Courses are offered and teachers assigned by the <b>College Admin</b> of each college. Open <i>Access classroom</i> to see the class.')};
P.offeredReport=function(){
 L.view({title:'Offered Courses Report',name:'offered_courses_report',rows:D.courses,skeys:['code','title','program','teacherName'],filters:[{k:'program',l:'Programme'},{k:'sem',l:'Semester'},{k:'type',l:'Type'}],
  cols:[{sr:1,t:'#'}].concat(adminCols(),[{t:'Programme',k:'program'},{t:'Sem',k:'sem'},{t:'Code',k:'code'},{t:'Title',k:'title'},{t:'Type',k:'type'},{t:'Cr. Hrs',f:L.crFmt,x:L.crFmt},{t:'Teacher',k:'teacherName'},{t:'Section',k:'section'},{t:'Enrolled',f:function(c){return (c.rolls||[]).length},x:function(c){return (c.rolls||[]).length}},{t:'Status',k:'status',badge:1}])})};
P.enrollmentReport=function(){
 var rows=D.courses.map(function(c){var exp=D.students.filter(function(s){return s.collegeId===c.college&&s.progId===c.progId&&s.sem===c.sem&&s.status==='Active'}).length,en=(c.rolls||[]).length;return Object.assign({},c,{enrolled:en,expected:exp,pending:Math.max(0,exp-en)})});
 L.view({title:'Enrollment Report',name:'enrollment_report',rows:rows,skeys:['code','title','program'],filters:[{k:'program',l:'Programme'},{k:'sem',l:'Semester'}],
  cols:[{sr:1,t:'#'}].concat(adminCols(),[{t:'Programme',k:'program'},{t:'Sem',k:'sem'},{t:'Code',k:'code'},{t:'Course',k:'title'},{t:'Active students',k:'expected'},{t:'Enrolled',k:'enrolled'},{t:'Not yet enrolled',k:'pending'}]),
  rowCls:function(r){return r.pending?'table-warning':''}})};
P.enrollmentApps=function(){L.needCollege();
 L.view({title:'Enrollment Applications',name:'enrollment_applications',rows:D.enrollApps,skeys:['roll','name','courses','program'],filters:[{k:'status',l:'Status'},{k:'source',l:'Submitted by'},{k:'program',l:'Programme'}],
  cols:[{t:'Date',k:'date'},{t:'Roll No.',k:'roll'},{t:'Student',k:'name'},{t:'Programme',k:'program'},{t:'Sem',k:'sem'},{t:'Courses',f:function(r){return esc(r.courses||'—')},x:function(r){return r.courses}},{t:'By',k:'source'},{t:'Status',k:'status',badge:1}].concat(CAN?[{t:'Action',acts:[{a:'ok',i:'check2-circle',t:'Approve',c:'success',dis:function(r){return r.status==='Approved'?'Already approved':false}},{a:'no',i:'x-circle',t:'Reject (withdraw registration)',c:'danger',dis:function(r){return r.status==='Rejected'?'Already rejected':false}}]}]:[]),
  on:{ok:function(r){U.act('enrollment_decide',{id:r.id,decision:'Approved'})},no:function(r){U.formModal({title:'Reject / withdraw registration',fields:[{k:'remarks',l:'Reason',w:12}],save:'Reject',onSave:function(v){return U.act('enrollment_decide',{id:r.id,decision:'Rejected',remarks:v.remarks})}})}}});
 L.note('A registration submitted by a student (or by the college under <i>Register Courses for students</i>) appears here. Rejecting it withdraws the student from those courses (not possible once marks are entered).')};
P.enrollmentAppsReport=function(){
 var m={};D.enrollApps.forEach(function(a){var k=a.program+'|'+a.sem;m[k]=m[k]||{program:a.program,sem:a.sem,n:0,Approved:0,Rejected:0,Student:0,College:0};var x=m[k];x.n++;x[a.status]++;x[a.source]++});
 L.view({title:'Enrollment Applications Report',name:'enrollment_applications_report',rows:Object.keys(m).sort().map(function(k){return m[k]}),skeys:['program'],filters:[{k:'program',l:'Programme'}],
  cols:[{t:'Programme',k:'program'},{t:'Sem',k:'sem'},{t:'Applications',k:'n'},{t:'Approved',k:'Approved'},{t:'Rejected',k:'Rejected'},{t:'By students',k:'Student'},{t:'By college',k:'College'}]})};
P.workload=function(){
 var m={};D.courses.forEach(function(c){var k=c.teacher||'—';m[k]=m[k]||{name:c.teacherName,college:c.college,courses:[],cr:0,students:0};var x=m[k];x.courses.push(c.code);x.cr+=(+c.cr||0);x.students+=(c.rolls||[]).length});
 var rows=Object.keys(m).map(function(k){var x=m[k];return {teacher:x.name,college:x.college,n:x.courses.length,cr:x.cr,students:x.students,list:x.courses.join(', ')}});
 L.view({title:'Workload Report',name:'workload_report',rows:rows,skeys:['teacher','list'],cols:[{sr:1,t:'#'},{t:'Teacher',k:'teacher'}].concat(adminCols(),[{t:'Courses',k:'n'},{t:'Credit hours',k:'cr'},{t:'Students taught',k:'students'},{t:'Course codes',k:'list'}])})};

/* ================= ACCOUNTS ================= */
function progOptions(){return myProgs().map(function(p){return {v:p.id,t:p.name}})}
P.feeManagement=function(){L.needCollege();
 var po=progOptions(),sems=[1,2,3,4,5,6,7,8];
 if(CAN){var c=L.card('Issue semester fee challans','<div class="row g-2 align-items-end">'+sel('fmProg','Programme',po.length?po:[{v:'',t:'—'}],4)+sel('fmSem','Semester',sems,2)+'<div class="col-12 col-md-2"><label class="form-label small mb-0">Due date</label><input type="date" class="form-control form-control-sm" id="fmDue"></div><div class="col-auto"><button class="btn btn-primary btn-sm" id="fmGo"><i class="bi bi-receipt me-1"></i>Issue to all students</button></div></div><div class="small text-muted mt-2" id="fmInfo"></div>');
  function info(){var p=U.$('#fmProg').value,s=+U.$('#fmSem').value,lines=D.feeStructure.filter(function(f){return f.progId===p&&(f.sem===0||f.sem===s)}),tot=L.sum(lines,function(f){return f.amount});
   U.$('#fmInfo').innerHTML=tot?'Fee structure total: <b>'+L.money(tot)+'</b> ('+lines.map(function(f){return esc(f.head)+' '+f.amount}).join(', ')+'). Students: <b>'+D.students.filter(function(x){return x.progId===p&&x.sem===s}).length+'</b>.':'<span class="text-danger">No fee structure defined for this programme/semester. Set it under Accounts &gt; Fee Structure.</span>'}
  U.$('#fmProg').onchange=info;U.$('#fmSem').onchange=info;info();
  U.$('#fmGo').onclick=function(){var d=U.$('#fmDue').value;if(!d)return U.toast('Choose the due date.','warning');U.act('challan_bulk_create',{program:U.$('#fmProg').value,semester:U.$('#fmSem').value,due_date:d})}}
 var m={};D.studentChallans.forEach(function(c){var k=c.program+'|'+c.sem;m[k]=m[k]||{program:c.program,sem:c.sem,n:0,billed:0,paid:0,Paid:0,Unpaid:0,Overdue:0,Waived:0};var x=m[k];x.n++;x.billed+=c.amount;if(c.status==='Paid')x.paid+=c.amount;x[c.status]=(x[c.status]||0)+1});
 L.view({title:'Challan summary',name:'fee_management',rows:Object.keys(m).sort().map(function(k){return m[k]}),skeys:['program'],filters:[{k:'program',l:'Programme'}],
  cols:[{t:'Programme',k:'program'},{t:'Semester',k:'sem'},{t:'Challans',k:'n'},{t:'Billed',f:function(r){return L.money(r.billed)},x:function(r){return r.billed}},{t:'Collected',f:function(r){return L.money(r.paid)},x:function(r){return r.paid}},{t:'Paid',k:'Paid'},{t:'Unpaid',k:'Unpaid'},{t:'Overdue',k:'Overdue'}]})};
P.feeReports=function(){
 var tot=L.sum(D.studentChallans,function(c){return c.amount}),paid=L.sum(D.studentChallans.filter(function(c){return c.status==='Paid'}),function(c){return c.amount});
 L.view({title:'Fee Reports',name:'fee_reports',rows:D.studentChallans,skeys:['roll','name','challan','program'],top:L.stats([['Challans',D.studentChallans.length],['Billed',L.money(tot)],['Collected',L.money(paid)],['Outstanding',L.money(tot-paid)]]),
  filters:[{k:'program',l:'Programme'},{k:'sem',l:'Semester'},{k:'status',l:'Status'},{k:'head',l:'Fee head'}],
  cols:[{sr:1,t:'#'},{t:'Challan No.',k:'challan'},{t:'Roll No.',k:'roll'},{t:'Student',k:'name'},{t:'Programme',k:'program'},{t:'Head',k:'head'},{t:'Semester',k:'sem'},{t:'Amount',f:function(r){return L.money(r.amount)},x:function(r){return r.amount}},{t:'Due',k:'due'},{t:'Paid on',k:'paid'},{t:'Status',k:'status',badge:1}]})};
P.incomeReports=function(){
 var rows=[];D.studentChallans.forEach(function(c){if(c.status==='Paid')rows.push({date:c.paid,source:'Student fee',ref:c.challan,who:c.roll+' — '+c.name,head:c.head,amount:c.amount,month:(c.paid||'').slice(0,7)})});
 D.admissions.forEach(function(a){if(a.feeStatus==='Paid'&&a.fee)rows.push({date:a.date,source:'Admission fee',ref:a.challan||a.tracking,who:a.name,head:'Application fee',amount:a.fee,month:(a.date||'').slice(0,7)})});
 rows.sort(function(a,b){return a.date<b.date?1:-1});
 var bm=L.count(rows,function(r){return r.month}),mo={};rows.forEach(function(r){mo[r.month]=(mo[r.month]||0)+r.amount});
 L.view({title:'Income Reports',name:'income_reports',rows:rows,skeys:['ref','who','head','source'],top:L.stats([['Total income',L.money(L.sum(rows,function(r){return r.amount}))],['Receipts',rows.length]].concat(Object.keys(mo).sort().reverse().slice(0,4).map(function(k){return [k,L.money(mo[k])]}))),
  filters:[{k:'source',l:'Source'},{k:'head',l:'Head'},{k:'month',l:'Month'}],cols:[{t:'Date',k:'date'},{t:'Source',k:'source'},{t:'Reference',k:'ref'},{t:'Received from',k:'who'},{t:'Head',k:'head'},{t:'Amount',f:function(r){return L.money(r.amount)},x:function(r){return r.amount}}]})};
P.feeStructure=function(){L.needCollege();
 var po=progOptions(),heads=D.feeHeads.filter(function(h){return h.status==='Active'});
 if(CAN){if(!heads.length)L.note('No fee heads exist yet. <a href="feeheads.html">Add fee heads</a> first.','warning');
  L.card('Add / update a fee line','<div class="row g-2 align-items-end">'+sel('fsProg','Programme',po.length?po:[{v:'',t:'—'}],3)+sel('fsHead','Fee head',heads.length?heads.map(function(h){return {v:h.id,t:h.name}}):[{v:'',t:'—'}],3)+sel('fsSem','Semester',[{v:0,t:'All semesters'}].concat([1,2,3,4,5,6,7,8]),2)+'<div class="col-12 col-md-2"><label class="form-label small mb-0">Amount (PKR)</label><input type="number" min="0" class="form-control form-control-sm" id="fsAmt"></div><div class="col-auto"><button class="btn btn-primary btn-sm" id="fsGo"><i class="bi bi-check-lg me-1"></i>Save</button></div></div>');
  U.$('#fsHead').onchange=function(){var h=heads.filter(function(x){return String(x.id)===U.$('#fsHead').value})[0];if(h&&!U.$('#fsAmt').value)U.$('#fsAmt').value=h.amount};
  U.$('#fsGo').onclick=function(){U.act('feestructure_save',{program:U.$('#fsProg').value,head:U.$('#fsHead').value,semester:U.$('#fsSem').value,amount:U.$('#fsAmt').value})}}
 L.view({title:'Fee Structure',name:'fee_structure',rows:D.feeStructure,skeys:['program','head'],filters:[{k:'program',l:'Programme'},{k:'head',l:'Fee head'}],
  cols:[{t:'Programme',k:'program'},{t:'Fee head',k:'head'},{t:'Semester',f:function(r){return r.sem?r.sem:'All'},x:function(r){return r.sem||'All'}},{t:'Amount',f:function(r){return L.money(r.amount)},x:function(r){return r.amount}}].concat(CAN?[{t:'Action',acts:[{a:'d',i:'trash',t:'Remove',c:'danger'}]}]:[]),
  on:{d:function(r){U.confirm({title:'Remove fee line',message:'Remove <b>'+esc(r.head)+'</b> of '+esc(r.program)+'?',type:'danger',yes:'Remove'},function(){U.act('feestructure_delete',{id:r.id})})}}})};
P.feeHeads=function(){L.needCollege();var f=[{k:'name',l:'Fee head',req:1,w:7},{k:'amount',l:'Default amount (PKR)',type:'number',w:5,v:0}];
 L.view({title:'Fee Heads',name:'feeheads',rows:D.feeHeads,skeys:['name'],tools:CAN||SA?'<button class="btn btn-sm btn-success" id="fhAdd"><i class="bi bi-plus-lg me-1"></i>Add fee head</button><button class="btn btn-sm btn-outline-primary" id="fhSeed">Add standard heads</button>':'',
  cols:[{sr:1,t:'#'},{t:'Fee head',k:'name'},{t:'Default amount',f:function(r){return L.money(r.amount)},x:function(r){return r.amount}},{t:'Applies to',k:'collegeName'},{t:'Status',k:'status',badge:1},{t:'Action',acts:[{a:'e',i:'pencil',t:'Edit',c:'secondary'},{a:'t',i:'power',t:'Activate / Deactivate',c:'warning'}]}],
  on:{e:function(r){U.formModal({title:'Edit fee head',fields:f,vals:r,onSave:function(v){return U.act('feehead_save',Object.assign({id:r.id},v))}})},t:function(r){U.act('feehead_toggle',{id:r.id})}}});
 var a=U.$('#fhAdd');if(a){a.onclick=function(){U.formModal({title:'Add fee head',fields:f,onSave:function(v){return U.act('feehead_save',v)}})};U.$('#fhSeed').onclick=function(){U.act('feehead_seed',{})}}};

/* ================= ATTENDANCE ================= */
P.attendanceReport=function(){
 var m={};D.attRecords.forEach(function(r){(r.entries||[]).forEach(function(e){var k=r.college+'|'+r.code+'|'+e.roll;m[k]=m[k]||{college:r.college,code:r.code,title:r.title,roll:e.roll,name:e.name,held:0,P:0,A:0,L:0};var x=m[k];x.held++;x[e.st==='Present'?'P':e.st==='Absent'?'A':'L']++})});
 var rows=Object.keys(m).map(function(k){var x=m[k];x.pct=x.held?Math.round(1000*x.P/x.held)/10:0;x.course=x.code+' — '+x.title;return x});
 L.view({title:'Attendance Report',name:'attendance_report',rows:rows,skeys:['roll','name','course'],filters:[{k:'course',l:'Course'}],top:L.stats([['Minimum required',D.attMin+'%'],['Student-course records',rows.length],['Below minimum',rows.filter(function(r){return r.pct<D.attMin}).length]]),
  cols:[{sr:1,t:'#'}].concat(adminCols(),[{t:'Course',k:'course'},{t:'Roll No.',k:'roll'},{t:'Student',k:'name'},{t:'Lectures',k:'held'},{t:'Present',k:'P'},{t:'Absent',k:'A'},{t:'Leave',k:'L'},{t:'Attendance %',f:function(r){return '<span class="badge text-bg-'+(r.pct<D.attMin?'danger':'success')+'">'+r.pct+'%</span>'},x:function(r){return r.pct}}])})};

/* ================= EXAMINATION ================= */
P.degreeAssessment=function(){
 var m={};D.results.forEach(function(r){var k=r.collegeId+'|'+r.program;m[k]=m[k]||{college:r.collegeId,program:r.program,n:0,Passed:0,Promoted:0,Failed:0,Incomplete:0,sum:0,c:0};var x=m[k];x.n++;x[r.dmc]=(x[r.dmc]||0)+1;if(typeof r.cgpa==='number'){x.sum+=r.cgpa;x.c++}});
 var rows=Object.keys(m).sort().map(function(k){var x=m[k];x.avg=x.c?(x.sum/x.c).toFixed(2):'—';x.pass=x.n?Math.round(100*((x.Passed||0)+(x.Promoted||0))/x.n)+'%':'—';return x});
 L.view({title:'Degree Programme Assessment',name:'degree_assessment',rows:rows,skeys:['program'],filters:[{k:'program',l:'Programme'}],
  cols:[{t:'Programme',k:'program'}].concat(adminCols(),[{t:'Students',k:'n'},{t:'Passed',k:'Passed'},{t:'Promoted',k:'Promoted'},{t:'Failed',k:'Failed'},{t:'Incomplete',k:'Incomplete'},{t:'Pass rate',k:'pass'},{t:'Average CGPA',k:'avg'}])});
 L.card('Grading scale (UPR policy)','<table class="table table-sm table-bordered lms-table mb-0"><thead><tr><th>Marks %</th><th>Grade point</th><th>Grade</th></tr></thead><tbody><tr><td>Below 50</td><td>0.0</td><td>F</td></tr><tr><td>50.0 – 64.9</td><td>2.0, +0.1 for every further 1.5%</td><td>C</td></tr><tr><td>65.0 – 79.9</td><td>continues the same rule (3.0 … 3.9)</td><td>B</td></tr><tr><td>80.0 and above</td><td>4.0</td><td>A</td></tr></tbody></table>')};
P.assessment=function(){
 var rows=D.courses.map(function(c){var v=Object.keys(c.mk||{}).map(function(k){return c.mk[k]}),pass=v.filter(function(x){return x>=50}).length;return Object.assign({},c,{ms:D.marksStatus(c),students:(c.rolls||[]).length,graded:v.length,passPct:v.length?Math.round(100*pass/v.length)+'%':'—',avg:v.length?Math.round(L.sum(v)/v.length):'—'})});
 L.view({title:'Assessment (course-wise)',name:'assessment',rows:rows,skeys:['code','title','program','teacherName'],filters:[{k:'program',l:'Programme'},{k:'sem',l:'Semester'},{k:'ms',l:'Marks status'}],
  cols:[{sr:1,t:'#'}].concat(adminCols(),[{t:'Programme',k:'program'},{t:'Sem',k:'sem'},{t:'Course',f:function(c){return esc(c.code+' — '+c.title)},x:function(c){return c.code+' '+c.title}},{t:'Teacher',k:'teacherName'},{t:'Students',k:'students'},{t:'Marks',k:'ms',badge:1},{t:'Attendance',k:'att',badge:1},{t:'Average %',k:'avg'},{t:'Pass %',k:'passPct'}])})};
P.rooms=function(){L.needCollege();var f=[{k:'name',l:'Room',req:1,w:5},{k:'building',l:'Building / block',w:4},{k:'capacity',l:'Capacity',type:'number',w:3,v:30,req:1}];
 L.view({title:'Examination Rooms',name:'rooms',rows:D.rooms,skeys:['name','building'],tools:CAN?'<button class="btn btn-sm btn-success" id="rmAdd"><i class="bi bi-plus-lg me-1"></i>Add room</button>':'',
  cols:[{sr:1,t:'#'},{t:'Room',k:'name'},{t:'Building',f:function(r){return esc(r.building||'—')},x:function(r){return r.building}},{t:'Capacity',k:'capacity'}].concat(adminCols(),[{t:'Status',k:'status',badge:1}],CAN?[{t:'Action',acts:[{a:'e',i:'pencil',t:'Edit',c:'secondary'},{a:'t',i:'power',t:'Activate / Deactivate',c:'warning'}]}]:[]),
  on:{e:function(r){U.formModal({title:'Edit room',fields:f,vals:r,onSave:function(v){return U.act('room_save',Object.assign({id:r.id},v))}})},t:function(r){U.act('room_toggle',{id:r.id})}}});
 var a=U.$('#rmAdd');if(a)a.onclick=function(){U.formModal({title:'Add room',fields:f,onSave:function(v){return U.act('room_save',v)}})}};
P.datesheet=function(){L.needCollege();
 var rooms=D.rooms.filter(function(r){return r.status==='Active'});
 function fields(v){return [{k:'offering',l:'Course',type:'select',o:D.courses.map(function(c){return c.id+' | '+c.code+' — '+c.title+' (Sem '+c.sem+')'}),w:12,v:v&&v.offering?(D.courses.filter(function(c){return c.id===v.offering}).map(function(c){return c.id+' | '+c.code+' — '+c.title+' (Sem '+c.sem+')'})[0]):undefined},{k:'date',l:'Exam date',type:'date',req:1,w:4},{k:'start',l:'Start time',type:'time',req:1,w:4},{k:'end',l:'End time',type:'time',w:4},{k:'room',l:'Room',type:'select',o:['(none)'].concat(rooms.map(function(r){return r.id+' | '+r.name})),w:6,v:v&&v.roomId?rooms.filter(function(r){return r.id===v.roomId}).map(function(r){return r.id+' | '+r.name})[0]:'(none)'},{k:'notes',l:'Notes',w:6}]}
 function pay(v){return {offering:v.offering.split(' | ')[0],date:v.date,start:v.start,end:v.end,room:v.room==='(none)'?'':v.room.split(' | ')[0],notes:v.notes}}
 var T=L.view({title:'Date Sheet',name:'datesheet',rows:D.dateSheet,skeys:['code','title','room','date'],filters:[{k:'date',l:'Date'},{k:'room',l:'Room'}],tools:CAN?'<button class="btn btn-sm btn-success" id="dsAdd"><i class="bi bi-plus-lg me-1"></i>Add paper</button>':'',sort:function(a,b){return (a.date+a.start)<(b.date+b.start)?-1:1},
  cols:[{t:'Date',k:'date'},{t:'Time',f:function(r){return r.start+(r.end?' – '+r.end:'')},x:function(r){return r.start+(r.end?'-'+r.end:'')}},{t:'Course',f:function(r){return esc(r.code+' — '+r.title)},x:function(r){return r.code+' '+r.title}}].concat(adminCols().length?[{t:'College',k:'college'}]:[],[{t:'Room',f:function(r){return esc(r.room||'—')},x:function(r){return r.room}},{t:'Notes',f:function(r){return esc(r.notes||'')},x:function(r){return r.notes}}],CAN?[{t:'Action',acts:[{a:'e',i:'pencil',t:'Edit',c:'secondary'},{a:'d',i:'trash',t:'Remove',c:'danger'}]}]:[]),
  on:{e:function(r){U.formModal({title:'Edit paper — '+esc(r.code),fields:fields(r),vals:r,onSave:function(v){return U.act('datesheet_save',pay(v))}})},d:function(r){U.act('datesheet_delete',{id:r.id})}}});
 var a=U.$('#dsAdd');if(a)a.onclick=function(){if(!D.courses.length)return U.toast('No courses are offered yet.','warning');U.formModal({title:'Add paper to date sheet',fields:fields(),onSave:function(v){return U.act('datesheet_save',pay(v))}})}};
P.promotionRules=function(){var p=D.policy,rows=[];
 [1,2,3].forEach(function(n){rows.push(['Semester '+n,p.ugRequired[n].toFixed(2)])});rows.push(['Semester 4 onwards',p.ugLater.toFixed(2)]);
 L.card('Required CGPA to remain in good standing (undergraduate)','<table class="table table-sm table-bordered lms-table"><thead><tr><th>Semester</th><th>Required CGPA</th></tr></thead><tbody>'+rows.map(function(r){return '<tr><td>'+r[0]+'</td><td>'+r[1]+'</td></tr>'}).join('')+'</tbody></table>');
 L.card('Graduation and probation (UPR policy 12.1)','<ul class="mb-2"><li>Minimum CGPA to graduate: <b>'+p.gradBachelors.toFixed(2)+'</b> (Bachelors / AD / Pharm-D) and <b>'+p.gradMasters.toFixed(2)+'</b> (MPhil / PhD).</li><li>Below the required CGPA: Good Standing &rarr; <b>1st Probation</b> &rarr; <b>Last Probation</b> &rarr; <b>Relegated</b> (repeat the semester with the junior session, once only) &rarr; <b>Dropped</b>.</li><li>Reaching the required CGPA at any step returns the student to Good Standing.</li><li>A relegated student must reach CGPA <b>'+p.relegationExit.toFixed(2)+'</b> to come out of relegation.</li><li>Graduate programmes have no relegation: Last Probation is followed by Dropped.</li><li>Probation students are promoted; relegated and dropped students get result status <i>Failed</i>.</li></ul><div class="small text-muted">These rules are fixed by the university policy and applied automatically when results are compiled; they cannot be edited here.</div>');
 var sc=L.count(D.results,function(r){return r.standing||'Good Standing'});
 L.card('Current standing of students','<div>'+Object.keys(sc).map(function(k){return '<span class="stat-pill">'+esc(k)+': <b>'+sc[k]+'</b></span>'}).join('')+'</div>')};
P.degreeApplications=function(){L.needCollege();var st=D.settings||{};
 var elig=D.students.filter(function(s){return D.isGrad(s)||s.status==='Completed'});
 var kinds={'Convocation':'CONVOCATION','Degree':'DEGREE','Degree (urgent)':'DEGREE_URGENT'},fee={'Convocation':st.convocation_fee,'Degree':st.degree_fee,'Degree (urgent)':st.degree_fee_urgent};
 L.view({title:'Convocation / Degree Applications',name:'degree_applications',rows:D.degreeApps,skeys:['roll','name','program','kind'],filters:[{k:'kind',l:'Type'},{k:'status',l:'Status'},{k:'program',l:'Programme'}],
  tools:CAN?'<button class="btn btn-sm btn-success" id="daAdd"><i class="bi bi-plus-lg me-1"></i>New application</button>':'',
  top:L.stats([['Convocation fee',L.money(st.convocation_fee)],['Degree fee',L.money(st.degree_fee)],['Urgent degree fee',L.money(st.degree_fee_urgent)],['Convocation fee due',st.convocation_due_date||'not set']]),
  cols:[{t:'Date',k:'date'},{t:'Roll No.',k:'roll'},{t:'Student',k:'name'},{t:'Programme',k:'program'},{t:'Type',k:'kind'},{t:'Fee',f:function(r){return L.money(r.fee)},x:function(r){return r.fee}},{t:'Status',k:'status',badge:1},{t:'Remarks',f:function(r){return esc(r.remarks||'')},x:function(r){return r.remarks}}].concat(CAN?[{t:'Action',acts:[{a:'ok',i:'check2-circle',t:'Approve',c:'success'},{a:'is',i:'award',t:'Mark issued',c:'primary'},{a:'no',i:'x-circle',t:'Reject',c:'danger'}]}]:[]),
  on:{ok:function(r){U.act('degree_decide',{id:r.id,decision:'Approved'})},is:function(r){U.act('degree_decide',{id:r.id,decision:'Issued'})},no:function(r){U.formModal({title:'Reject application',fields:[{k:'remarks',l:'Reason',w:12}],save:'Reject',onSave:function(v){return U.act('degree_decide',{id:r.id,decision:'Rejected',remarks:v.remarks})}})}}});
 var a=U.$('#daAdd');if(a)a.onclick=function(){if(!elig.length)return U.toast('No final-semester students or graduates found.','warning');
  U.formModal({title:'Record application',fields:[{k:'s',l:'Student',type:'select',o:elig.map(function(s){return s.pk+' | '+s.roll+' — '+s.name}),w:12},{k:'kind',l:'Type',type:'select',o:Object.keys(kinds).map(function(k){return k+' (PKR '+fee[k]+')'}),w:12}],
   onSave:function(v){return U.act('degree_apply',{student:v.s.split(' | ')[0],kind:kinds[v.kind.replace(/ \(PKR.*$/,'')]})}})}};

/* ================= EVALUATION / SURVEY REPORTS ================= */
function avg(v){return v==null?'—':v.toFixed(2)}
P.evaluationReport=function(){
 L.view({title:'Teacher / Course Evaluation Report',name:'evaluation_report',rows:D.evaluations,skeys:['code','title','teacher','program'],filters:[{k:'program',l:'Programme'},{k:'teacher',l:'Teacher'}],top:'<div class="small text-muted mb-2">Student evaluations are anonymous. Scale: 1 (poor) to 5 (excellent).</div>',
  cols:[{sr:1,t:'#'}].concat(adminCols(),[{t:'Course',f:function(r){return esc(r.code+' — '+r.title)},x:function(r){return r.code+' '+r.title}},{t:'Teacher',k:'teacher'},{t:'Responses',k:'n'},{t:'Content',f:function(r){return avg(r.content)},x:function(r){return r.content}},{t:'Delivery',f:function(r){return avg(r.delivery)},x:function(r){return r.delivery}},{t:'Assessment',f:function(r){return avg(r.assessment)},x:function(r){return r.assessment}},{t:'Overall',f:function(r){return r.overall==null?'—':'<b>'+r.overall.toFixed(2)+'</b>'},x:function(r){return r.overall}},{t:'Comments',acts:[{a:'c',i:'chat-left-text',t:'View comments',dis:function(r){return r.comments.length?false:'No comments'}}]}]),
  on:{c:function(r){U.modal({title:'Comments — '+esc(r.code),body:'<ul>'+r.comments.map(function(c){return '<li>'+esc(c)+'</li>'}).join('')+'</ul>'})}}})};
P.surveyReport=function(){var s=D.surveys;if(!s){L.note('No survey data.');return}
 var plans={JOB:'Job',STUDY:'Higher studies',BUSINESS:'Own business',OTHER:'Other'};
 L.card('Graduating student survey','<div class="mb-2">'+L.stats([['Graduating students',s.graduating],['Submitted',s.n],['Pending',s.pending]])+'</div><table class="table table-sm table-bordered lms-table"><thead><tr><th>Question</th><th>Average (1–5)</th></tr></thead><tbody>'+[['Curriculum',s.avg.curriculum],['Faculty / teaching',s.avg.faculty],['Facilities',s.avg.facilities],['Overall satisfaction',s.avg.overall]].map(function(r){return '<tr><td>'+r[0]+'</td><td>'+avg(r[1])+'</td></tr>'}).join('')+'</tbody></table><div class="mb-2"><b>After graduation:</b> '+(Object.keys(s.plans).length?Object.keys(s.plans).map(function(k){return '<span class="stat-pill">'+plans[k]+': <b>'+s.plans[k]+'</b></span>'}).join(''):'<span class="text-muted">no responses yet</span>')+'</div>'+(s.comments.length?'<b>Comments</b><ul>'+s.comments.map(function(c){return '<li>'+esc(c)+'</li>'}).join('')+'</ul>':''),
  '<button class="btn btn-sm btn-outline-secondary" onclick="window.print()"><i class="bi bi-printer me-1"></i>Print</button>')};

/* ================= CLASSROOM ================= */
P.classroom=function(){var id=+new URLSearchParams(location.search).get('id'),c=D.courses.filter(function(x){return x.id===id})[0];
 if(!c){L.note('Course not found, or not available to you.','danger');return}
 var studs=D.studentsOf(c),att=D.attRecords.filter(function(a){return a.code===c.code&&a.college===c.college}),m={};
 att.forEach(function(r){(r.entries||[]).forEach(function(e){m[e.roll]=m[e.roll]||{h:0,p:0};m[e.roll].h++;if(e.st==='Present')m[e.roll].p++})});
 U.$('.page-title').textContent=c.code+' — '+c.title;
 L.card('Class information','<table class="table table-sm table-bordered lms-table mb-0"><tbody><tr><th class="bg-light" style="width:30%">Programme</th><td>'+esc(c.program)+'</td></tr><tr><th class="bg-light">Semester</th><td>'+esc(L.semLbl(c))+'</td></tr><tr><th class="bg-light">Credit hours</th><td>'+L.crFmt(c)+' ('+esc(c.type)+')</td></tr><tr><th class="bg-light">Teacher</th><td>'+esc(c.teacherName)+'</td></tr><tr><th class="bg-light">College</th><td>'+esc(c.collegeName||c.college)+'</td></tr><tr><th class="bg-light">Students</th><td>'+studs.length+'</td></tr><tr><th class="bg-light">Marks / Attendance</th><td>'+B(D.marksStatus(c))+' '+B(c.att||'Not Started')+'</td></tr></tbody></table>');
 L.view({title:'Students of this class',name:'classroom_'+c.code,rows:studs.map(function(s){var a=m[s.roll]||{h:0,p:0};return {roll:s.roll,name:s.name,father:s.father,held:a.h,pct:a.h?Math.round(1000*a.p/a.h)/10:'—',mk:(c.mk||{})[s.roll]==null?'—':c.mk[s.roll]}}),skeys:['roll','name'],
  cols:[{sr:1,t:'#'},{t:'Roll No.',k:'roll'},{t:'Student',k:'name'},{t:'Father',k:'father'},{t:'Lectures',k:'held'},{t:'Attendance %',k:'pct'},{t:'Marks %',k:'mk'}]});
 L.view({title:'Lectures held',name:'lectures_'+c.code,rows:att,csv:false,cols:[{t:'Date',k:'date'},{t:'Lecture',k:'lecture'},{t:'Present',k:'present'},{t:'Absent',k:'absent'},{t:'Leave',k:'leave'}],sort:function(a,b){return a.date<b.date?1:-1}})};

/* ================= STUDENT PORTAL: evaluation + survey ================= */
function stars(name){return '<select class="form-select form-select-sm" name="'+name+'">'+[5,4,3,2,1].map(function(n){return '<option value="'+n+'">'+n+' — '+['','Poor','Fair','Good','Very good','Excellent'][n]+'</option>'}).join('')+'</select>'}
P.sEvaluation=function(){var s=D.students[0],cs=s?D.enrolledOf(s):[];
 L.card('Course evaluation','<p class="small text-muted">Evaluate each of your registered courses. Your answers are anonymous to the teacher and the college.</p><div id="evT" class="lms-table"></div>');
 U.table({el:'#evT',rows:cs,cols:[{t:'Course',f:function(c){return esc(c.code+' — '+c.title)}},{t:'Teacher',k:'teacherName'},{t:'Status',f:function(c){return D.myEvals.indexOf(c.id)>-1?'<span class="badge text-bg-success">Submitted</span>':'<span class="badge text-bg-warning">Pending</span>'}},{t:'Action',acts:[{a:'e',i:'star',t:'Evaluate',dis:function(c){return D.myEvals.indexOf(c.id)>-1?'Already submitted':false}}]}],
  on:{e:function(c){U.modal({title:'Evaluate '+esc(c.code),body:'<form class="row g-2"><div class="col-12"><label class="form-label">Course content</label>'+stars('r_content')+'</div><div class="col-12"><label class="form-label">Teaching / delivery</label>'+stars('r_delivery')+'</div><div class="col-12"><label class="form-label">Assessment and feedback</label>'+stars('r_assessment')+'</div><div class="col-12"><label class="form-label">Overall</label>'+stars('r_overall')+'</div><div class="col-12"><label class="form-label">Comment (optional)</label><textarea class="form-control" name="comment" rows="2" maxlength="300"></textarea></div></form>',
   buttons:[{t:'Submit',i:'check-lg',fn:function(m){var f=m.body.querySelector('form'),p={offering:c.id};['r_content','r_delivery','r_assessment','r_overall','comment'].forEach(function(k){p[k]=f.elements[k].value});return U.act('evaluation_submit',p)}}]})}}});
 if(!cs.length)U.$('#evT').insertAdjacentHTML('beforebegin','<div class="alert alert-info py-2">Register your courses first.</div>')};
P.sSurvey=function(){
 if(!D.canSurvey){L.note('This survey is for students of the final semester.','info');return}
 if(D.mySurvey){L.note('You have already submitted this survey. Thank you.','success');return}
 L.card('Graduating student survey','<form id="svF" class="row g-2"><div class="col-md-6"><label class="form-label">Curriculum of the programme</label>'+stars('r_curriculum')+'</div><div class="col-md-6"><label class="form-label">Faculty / teaching</label>'+stars('r_faculty')+'</div><div class="col-md-6"><label class="form-label">College facilities</label>'+stars('r_facilities')+'</div><div class="col-md-6"><label class="form-label">Overall satisfaction</label>'+stars('r_overall')+'</div><div class="col-md-6"><label class="form-label">After graduation I plan to</label><select class="form-select form-select-sm" name="plan"><option value="JOB">Take a job</option><option value="STUDY">Continue higher studies</option><option value="BUSINESS">Start my own business</option><option value="OTHER">Other</option></select></div><div class="col-12"><label class="form-label">Comments (optional)</label><textarea class="form-control" name="comment" rows="2" maxlength="300"></textarea></div><div class="col-12"><button type="button" class="btn btn-primary" id="svGo">Submit survey</button></div></form>');
 U.$('#svGo').onclick=function(){var f=U.$('#svF'),p={};['r_curriculum','r_faculty','r_facilities','r_overall','plan','comment'].forEach(function(k){p[k]=f.elements[k].value});U.act('survey_submit',p)}};

/* ================= Campus table (dashboard + campuses page for college admin) ================= */
L.campusTable=function(host){var cur=D.campus||(ME.college?{id:ME.college}:null),rows=D.colleges;
 host.innerHTML='<div id="cmT" class="lms-table"></div>';
 U.table({el:'#cmT',rows:rows,pageSize:40,cols:[{sr:1,t:'#'},{t:'Campus',f:function(r){return esc(r.name)+' <span class="small-sub">'+esc(r.code)+'</span>'+(cur&&cur.id===r.id?'<span class="campus-badge">Selected</span>':'')}},{t:'Id',k:'pk'},{t:'Address',f:function(r){return esc(r.address||r.loc||'')}},{t:'Phone',f:function(r){return esc(r.contact||'')}},
  {t:'Action',f:function(r){return SA?'<button type="button" class="btn-select-campus'+(cur&&cur.id===r.id?' is-selected':'')+'" data-act="pick" data-ri="'+rows.indexOf(r)+'">Select Campus/College</button>':'<span class="badge text-bg-success">Your college</span>'}}],
  on:{pick:function(r){var x=U.post('/api/action/',{action:'campus_select',code:r.code});if(x.status!==200||!x.data.ok){U.toast((x.data&&x.data.error)||'Could not change the working college.','danger');return}try{sessionStorage.setItem('upr_flash',JSON.stringify({m:x.data.message}))}catch(e){}location.href='dashboard.html'}}})};
P.campusPage=function(){L.card('Campus / College','<div id="cmHost"></div>');L.campusTable(U.$('#cmHost'))};

/* ================= DASHBOARD (college admin and university admin) ================= */
P.lmsDashboard=function(){
 var cs=D.courses,tile=function(t,i,c,h){return '<div class="col-6"><a class="lms-tile t-'+c+'" href="'+h+'"><i class="bi bi-'+i+' t-ico"></i><div class="t-title">'+t+'</div></a></div>'};
 var emp=SA?'employees.html':'teachers.html',offer=SA?'offered_courses.html':'courses.html',ch=SA?'fees.html#student_challans':'fee_records.html#student_challans',fe=SA?'fees.html':'fee_records.html';
 var box=U.$('#cards');
 box.innerHTML='<div class="row g-3">'+[tile('Students','people','blue','students.html'),tile('Employees','person-badge','cyan',emp),tile('Offer Courses','journal-plus','blue',offer),tile('Print Course Registration','printer','cyan','registration_print.html'),
  tile('Fee Challans','receipt','purple',ch),tile('Fee Entries','cash-coin','purple',fe),tile('Campuses','building','red','campuses.html'),tile('Faculties','diagram-3','purple','faculties.html'),tile('Departments','bank','blue','departments.html'),tile('Programs','mortarboard','red','programmes.html')].join('')+'</div>'+
  '<div class="section-heading"><i class="bi bi-search"></i> ASSIGNED COURSES</div><div class="lms-panel"><label class="form-label">Semester <span>*</span></label><select class="form-select form-select-sm" id="asSem"><option value=""></option></select></div><div id="asTable" class="lms-table mb-3"></div>'+
  '<div id="campusBox"></div>';
 var sems=U.uniq(cs,function(c){return L.semLbl(c)});sems.forEach(function(v){U.$('#asSem').add(new Option(v,v))});
 var T=U.table({el:'#asTable',rows:cs,pageSize:10,cols:[{sr:1,t:'#'},{t:'Course Code',k:'code'},{t:'Course Title',f:function(c){return esc(c.title)+' <span class="small-sub">- '+esc(c.program)+' '+L.crFmt(c)+(showCollege()?' · '+esc(c.college):'')+'</span>'}},{t:'Total Students',f:function(c){return (c.rolls||[]).length}},{t:'Semester',f:function(c){return esc(L.semLbl(c))}},{t:'View ClassRoom',f:function(c){return '<a href="classroom.html?id='+c.id+'">Access Classroom</a>'}}]});
 U.$('#asSem').onchange=function(){var v=this.value;T.setRows(v?cs.filter(function(c){return L.semLbl(c)===v}):cs)};
 L.campusTable(U.$('#campusBox'))};
P.caDashboard=P.lmsDashboard;P.saDashboard=P.lmsDashboard;

/* ================= CUSTOM FIELDS form (Update Custom Fields) ================= */
P.settingsForm=function(){var host=U.$('#settingsBox');if(!host)return;var s=D.settings||{};
 var F=[['prospectus_fee','Prospectus Fee','number'],['admission_option_fee','Admission Second/Third Option Fee','number'],['admission_session','Current Admission Session','text'],['card_issue_date','Student Card Issue Date','date'],['card_valid_upto','Valid Upto','date'],
  ['convocation_fee','Convocation Fee','number'],['convocation_due_date','Convocation Fee Due Date','date'],['degree_fee','Degree Fee','number'],['degree_fee_urgent','Degree Fee Urgent','number'],['practical_fee_ad','Affiliated Colleges Practical Fee Ad Programs','number'],['practical_fee_bs','Affiliated Colleges Practical Fee BS Programs','number']];
 host.innerHTML='<div class="card mb-3"><div class="card-header"><i class="bi bi-layers"></i> <span class="text-danger">UPDATE CUSTOM FIELDS</span></div><div class="card-body"><div class="small text-muted mb-3">Settings of: <b>'+esc(s.scope||'')+'</b>'+(s.own?'':' <span class="badge text-bg-secondary">using university defaults until saved</span>')+'</div><form id="csF" novalidate>'+
  F.map(function(f){return '<div class="mb-3"><label class="form-label small">'+f[1]+': <span class="text-danger">*</span></label><input class="form-control form-control-sm" name="'+f[0]+'" type="'+f[2]+'"'+(f[2]==='number'?' min="0"':'')+' value="'+esc(s[f[0]]==null?'':s[f[0]])+'"></div>'}).join('')+
  '<button type="button" class="btn btn-primary btn-sm" id="csSubmit">SUBMIT</button> <button type="button" class="btn btn-light border btn-sm" id="csCancel">CANCEL</button></form></div></div>';
 U.$('#csSubmit').onclick=function(){var f=U.$('#csF'),p={};F.forEach(function(x){p[x[0]]=f.elements[x[0]].value.trim()});
  var bad=F.filter(function(x){return !p[x[0]]})[0];if(bad)return U.toast(bad[1]+' is required.','warning');U.act('settings_save',p)};
 U.$('#csCancel').onclick=function(){var f=U.$('#csF');F.forEach(function(x){f.elements[x[0]].value=s[x[0]]==null?'':s[x[0]]});U.toast('Changes discarded.','info')}};
var oldCF=P.customFields;P.customFields=function(){P.settingsForm();if(oldCF)oldCF()};
})();
