/* Colleges, College Admins, Students, Teachers, Courses, Semesters, Administration, Audit, Penalties, Slips, Reports, Profile */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME;
var DEMO='.';
function toggle(row,T,what){var on=row.status==='Active';U.confirm({title:(on?'Deactivate ':'Activate ')+what,message:'Change status of <b>'+esc(row.name)+'</b> to <b>'+(on?'Inactive':'Active')+'</b>?',yes:'Yes, change',type:on?'danger':'success'},function(){U.act(what==='college'?'college_toggle':what==='admin'?'admin_toggle':'teacher_toggle',{pk:row.pk})})}
function cfCols(ent){return D.customFields.filter(function(f){return f.entity===ent&&f.status==='Active'}).map(function(f){return {t:f.label,f:function(r){return esc((r.custom||{})[f.id]||'—')}}})}
function cfPairs(ent,r){return D.customFields.filter(function(f){return f.entity===ent&&f.status==='Active'}).map(function(f){return [esc(f.label),esc((r.custom||{})[f.id]||'—')]})}
function collegeScope(){return D.students.filter(function(s){return s.collegeId===ME.college})}

P.campuses=function(){
 var cur=U.getCampus();
 function choose(code,name){var r=U.post('/api/action/',{action:'campus_select',code:code});
  if(r.status!==200||!r.data.ok){U.toast((r.data&&r.data.error)||'Could not change the working college.','danger');return}
  var n=U.$('#campusName');if(n)n.textContent=name||'All Affiliated Colleges';U.toast(r.data.message);setTimeout(function(){location.href='dashboard.html'},500)}
 var clr=U.$('#allBtn');if(clr)clr.onclick=function(){choose('','')};
 var note=U.$('#campusNote');if(note)note.innerHTML=cur?'Working college: <b>'+esc(cur.name)+'</b>':'Showing <b>all affiliated colleges</b>';
 U.table({el:'#T1',scope:'#F1',rows:D.colleges,pageSize:15,skeys:['name','code','loc','contact','address'],cols:[{sr:1,t:'#'},{t:'Affiliated College',f:function(r){return esc(r.name)+(cur&&cur.id===r.id?'<span class="campus-badge">Selected</span>':'')}},{t:'Code',k:'code'},{t:'Id',k:'pk'},{t:'Type',k:'gender'},{t:'Address',f:function(r){return esc(r.address||r.loc)}},{t:'Phone',k:'contact'},{t:'Affiliation No.',f:function(r){return esc(r.affNo||'—')}},{t:'Status',k:'status',badge:1},
  {t:'Action',nosort:1,f:function(r,i){return '<button type="button" class="btn-select-campus'+(cur&&cur.id===r.id?' is-selected':'')+'" data-act="pick" data-ri="'+D.colleges.indexOf(r)+'">Select College</button>'}}],
  on:{pick:function(r){choose(r.code,r.name)}}})};

P.colleges=function(){
 var fields=[{k:'name',l:'College Name',req:1},{k:'code',l:'College Code',req:1},{k:'loc',l:'Location',req:1},{k:'contact',l:'Contact'},{k:'gender',l:'College Type',type:'select',o:['Co-Education','Boys','Girls']},{k:'fee',l:'Admission Application Fee (PKR, 0 = none)',type:'number',v:0},{k:'affNo',l:'Affiliation Letter No.'},{k:'affDate',l:'Affiliation Date',type:'date'},{k:'address',l:'Address',w:12},{k:'programs',l:'Programs',w:12},{k:'session',l:'Academic Session',type:'select',o:D.sessions}];
 var T=U.table({el:'#T1',scope:'#F1',rows:D.colleges,skeys:['name','code','loc','contact','adminName'],cols:[{sr:1,t:'Sr. No.'},{t:'College Name',k:'name'},{t:'College Code',k:'code'},{t:'Location',k:'loc'},{t:'Type',k:'gender'},{t:'App. Fee',f:function(r){return r.fee?'PKR '+r.fee:'—'}},{t:'Contact',k:'contact'},{t:'Assigned College Admin',k:'adminName'},{t:'Status',k:'status',badge:1},
 {t:'Action',acts:[{a:'view',i:'eye',t:'View details'},{a:'edit',i:'pencil',t:'Edit college',c:'secondary'},{a:'tog',i:'power',t:'Activate / Deactivate',c:'warning'}]}],
 on:{view:function(r){U.detail('College Details',[['College Name',esc(r.name)],['College Code',esc(r.code)],['College Type',esc(r.gender)],['Application Fee',r.fee?'PKR '+r.fee:'None'],['Affiliation Letter No.',esc(r.affNo||'—')],['Affiliation Date',esc(r.affDate||'—')],['Address',esc(r.address)],['Contact Details',esc(r.contact)],['Programs',esc(r.programs)],['Assigned Admin',esc(r.adminName)],['Academic Session',esc(r.session)],['Status',B(r.status)]])},
  edit:function(r){U.formModal({title:'Edit College',fields:fields,vals:r,onSave:function(v){return U.act('college_save',Object.assign({pk:r.pk},v))}})},tog:function(r){toggle(r,T,'college')}}});
 U.$('#addBtn').onclick=function(){U.formModal({title:'Add College',fields:fields,onSave:function(v){return U.act('college_save',v)}})}};

P.collegeAdmins=function(){
 var cn=D.colleges.map(function(c){return c.name});
 var fields=[{k:'name',l:'Admin Name',req:1},{k:'user',l:'Username',req:1},{k:'email',l:'Email',type:'email',req:1},{k:'collegeName',l:'Assigned College',type:'select',o:cn,req:1},{k:'status',l:'Status',type:'select',o:['Active','Inactive']}];
 function save(row,v){var c=D.colleges.filter(function(x){return x.name===v.collegeName})[0];Object.assign(row,v,{college:c.id});D.syncAdmins()}
 var T=U.table({el:'#T1',scope:'#F1',rows:D.admins,skeys:['name','user','collegeName','email'],cols:[{sr:1,t:'Sr. No.'},{t:'Admin Name',k:'name'},{t:'Username',k:'user'},{t:'Assigned College',k:'collegeName'},{t:'Email',k:'email'},{t:'Status',k:'status',badge:1},
 {t:'Action',acts:[{a:'view',i:'eye',t:'View admin'},{a:'edit',i:'pencil',t:'Edit admin',c:'secondary'},{a:'assign',i:'building-add',t:'Assign college',c:'info'},{a:'tog',i:'power',t:'Activate / Deactivate',c:'warning'}]}],
 on:{view:function(r){U.detail('College Admin',[['Name',esc(r.name)],['Username',esc(r.user)],['Email',esc(r.email)],['Assigned College',esc(r.collegeName)],['Status',B(r.status)]])},
  edit:function(r){U.formModal({title:'Edit College Admin',fields:fields,vals:r,onSave:function(v){return U.act('admin_save',Object.assign({pk:r.pk},v))}})},
  assign:function(r){U.formModal({title:'Assign College to '+esc(r.name),fields:[fields[3]],vals:r,save:'Assign',onSave:function(v){return U.act('admin_save',Object.assign({},r,v,{pk:r.pk}))}})},tog:function(r){toggle(r,T,'admin')}}});
 U.$('#addBtn').onclick=function(){U.formModal({title:'Create College Admin',fields:fields,onSave:function(v){return U.act('admin_save',v)}})}};

P.students=function(){
 U.table({el:'#T1',scope:'#F1',rows:collegeScope(),skeys:['roll','reg','name','father','program'],cols:[{sr:1,t:'Sr. No.'},{t:'Photo',f:function(r){return U.avatar(r.photo,r.name,34)}},{t:'Roll Number',k:'roll'},{t:'Registration Number',k:'reg'},{t:'Student Name',k:'name'},{t:'Father Name',k:'father'},{t:'Program',k:'program'},{t:'Discipline',k:'disc'},{t:'Semester',k:'sem'},{t:'Status',k:'status',badge:1}].concat(cfCols('STUDENT'),[
 {t:'Action',acts:[{a:'view',i:'person-lines-fill',t:'View student profile'}]}]),
 on:{view:function(r){U.detail('Student Profile',[['Photo',U.avatar(r.photo,r.name,96)],['Student Name',esc(r.name)],['Father Name',esc(r.father)],['Roll Number',esc(r.roll)],['Registration Number',esc(r.reg)],['College',esc(r.college)],['Program',esc(r.program)],['Discipline',esc(r.disc)],['Semester','Semester '+r.sem],['Session',esc(r.session)],['Registration Status',r.regStatus==='Registered'?'<span class="badge text-bg-success">Registered</span>':'<span class="badge text-bg-warning">Pending</span>'],['Status',B(r.status)]].concat(cfPairs('STUDENT',r)))}}})};

/* The college these pages work on: a college admin's own college, or the college a controller selected. */
function wc(){return ME.college||(D.campus&&D.campus.id)||''}
function teacherRows(){D.syncTeachers();return D.teachers.filter(function(t){return t.college===wc()})}
function courseRows(){D.syncTeachers();return D.courses.filter(function(c){return c.college===wc()})}
function needCollege(){var add=U.$('#addBtn');if(wc())return;
 var host=document.querySelector('.upr-main .page-desc')||document.querySelector('.upr-main');
 if(host)host.insertAdjacentHTML('afterend','<div class="alert alert-warning py-2 small"><i class="bi bi-exclamation-triangle me-1"></i>Select an affiliated college first — courses are always offered for one college only. <a href="campuses.html">Select Affiliated College</a></div>');
 if(add)add.disabled=true}
function assignTeacher(c,after){var ts=teacherRows().filter(function(t){return t.status==='Active'});
 U.formModal({title:'Assign Teacher — '+esc(c.code),fields:[{k:'t',l:'Teacher',type:'select',o:['Unassigned'].concat(ts.map(function(t){return t.name})),v:c.teacherName,w:12}],save:'Assign',onSave:function(v){var t=ts.filter(function(x){return x.name===v.t})[0];return U.act('assign_teacher',{offering:c.id,teacher:t?t.id:''})}})}
function assignTable(el,rows){var T=U.table({el:el,rows:rows,pageSize:8,cols:[{t:'Course Code',k:'code'},{t:'Course Title',k:'title'},{t:'Semester',k:'sem'},{t:'Type',k:'type'},{t:'Assigned Teacher',k:'teacherName'},{t:'Action',acts:[{a:'as',i:'person-plus',t:'Assign teacher',l:'Assign'}]}],on:{as:function(c){assignTeacher(c,function(){T.draw();if(P._refresh)P._refresh()})}}});return T}

P.teachers=function(){
 var fields=[{k:'name',l:'Teacher Name',req:1},{k:'id',l:'Teacher ID',req:1},{k:'email',l:'Email',type:'email',req:1},{k:'dept',l:'Department',req:1},{k:'desig',l:'Designation',type:'select',o:['','Lecturer','Assistant Professor','Associate Professor','Professor','Visiting Faculty','Lab Instructor']},{k:'joined',l:'Joining Date',type:'date'},{k:'status',l:'Status',type:'select',o:['Active','Inactive']}];
 var rows=teacherRows(),T;
 function refreshAll(){D.syncTeachers();T.draw()}
 T=U.table({el:'#T1',scope:'#F1',rows:rows,skeys:['name','id','email','dept','courses'],cols:[{sr:1,t:'Sr. No.'},{t:'Photo',f:function(r){return U.avatar(r.photo,r.name,34)}},{t:'Teacher Name',k:'name'},{t:'Teacher ID',k:'id'},{t:'Email',k:'email'},{t:'Department',k:'dept'},{t:'Assigned Courses',k:'courses'},{t:'Designation',f:function(r){return esc(r.desig||'—')}},{t:'Status',k:'status',badge:1}].concat(cfCols('TEACHER'),[
 {t:'Action',acts:[{a:'view',i:'eye',t:'View teacher'},{a:'edit',i:'pencil',t:'Edit teacher',c:'secondary'},{a:'courses',i:'journal-plus',t:'Assign courses',c:'info'},{a:'tog',i:'power',t:'Activate / Deactivate',c:'warning'}]}]),
 on:{view:function(r){var cs=D.courses.filter(function(c){return c.teacher===r.id});U.detail('Teacher Details',[['Teacher Name',esc(r.name)],['Teacher ID',esc(r.id)],['Designation',esc(r.desig||'—')],['Joining Date',esc(r.joined||'—')],['Department',esc(r.dept)],['Assigned Courses',cs.length?cs.map(function(c){return esc(c.code+' — '+c.title)}).join('<br>'):'None'],['Assigned Semesters',esc(r.sems)],['Status',B(r.status)]].concat(cfPairs('TEACHER',r)))},
  edit:function(r){U.formModal({title:'Edit Teacher',fields:fields,vals:r,onSave:function(v){return U.act('teacher_save',Object.assign({pk:r.pk},v))}})},
  courses:function(r){var cs=courseRows();U.modal({title:'Assign Courses — '+esc(r.name),body:'<p class="small text-muted">Tick the courses this teacher should teach.</p>'+cs.map(function(c,i){return '<div class="form-check"><input class="form-check-input" type="checkbox" id="ac'+i+'" data-code="'+c.code+'"'+(c.teacher===r.id?' checked':'')+'><label class="form-check-label" for="ac'+i+'">'+esc(c.code+' — '+c.title)+' <span class="text-muted">(Sem '+c.sem+(c.teacher&&c.teacher!==r.id?'; currently '+esc(c.teacherName):'')+')</span></label></div>'}).join(''),
   buttons:[{t:'Save assignment',i:'check-lg',fn:function(m){var ids=[];U.$$('input[data-code]',m.body).forEach(function(x){if(x.checked){var c=cs.filter(function(k){return k.code===x.dataset.code})[0];if(c)ids.push(c.id)}});U.act('assign_courses',{teacher_pk:r.pk,offerings:ids})}}]})},
  tog:function(r){toggle(r,T,'teacher')}}});
 U.$('#addBtn').onclick=function(){U.formModal({title:'Add Teacher',fields:fields,vals:{id:'T'+D.pad(D.teachers.length+1)},onSave:function(v){return U.act('teacher_save',v)}})};
 var AT=assignTable('#T2',courseRows());P._refresh=function(){T.draw();AT.draw()};
 U.tabs('manage')};

P.courses=function(){
 var offered=(wc()&&D.college(wc()).programs||'').split(',').map(function(x){return x.trim()}).filter(Boolean),
 progs=D.programs.map(function(p){return p.name}).filter(function(n){return !offered.length||offered.indexOf(n)>=0}),tn=function(){return ['Unassigned'].concat(teacherRows().map(function(t){return t.name}))};
 function fields(){return [{k:'code',l:'Course Code',req:1},{k:'title',l:'Course Title',req:1},{k:'program',l:'Program',type:'select',o:progs},{k:'sem',l:'Semester',type:'select',o:[1,2,3,4,5,6,7,8,9,10]},{k:'cr',l:'Credit Hours',type:'select',o:[1,2,3,4]},{k:'type',l:'Course Type',type:'select',o:['Theory','Practical']},{k:'teacherName',l:'Assigned Teacher',type:'select',o:tn()},{k:'status',l:'Status',type:'select',o:['Active','Inactive']}]}
 function apply(c,v){var p=D.progBy(v.program),t=D.teachers.filter(function(x){return x.name===v.teacherName})[0];Object.assign(c,{code:v.code,title:v.title,program:p.name,progId:p.id,disc:p.disc,sem:+v.sem,cr:+v.cr,type:v.type,status:v.status,teacher:t?t.id:''});D.syncTeachers()}
 var T=U.table({el:'#T1',scope:'#F1',rows:courseRows(),skeys:['code','title','program','teacherName'],cols:[{t:'Course Code',k:'code'},{t:'Course Title',k:'title'},{t:'Program',k:'program'},{t:'Discipline',k:'disc'},{t:'Semester',k:'sem'},{t:'Credit Hours',k:'cr'},{t:'Course Type',k:'type'},{t:'Assigned Teacher',k:'teacherName'},{t:'Status',k:'status',badge:1},
 {t:'Action',acts:[{a:'edit',i:'pencil',t:'Edit course',c:'secondary'},{a:'as',i:'person-plus',t:'Assign teacher',c:'info'}]}],
 on:{edit:function(c){U.formModal({title:'Edit Course',fields:fields(),vals:c,onSave:function(v){return U.act('course_save',Object.assign({id:c.id},v))}})},as:function(c){assignTeacher(c,function(){T.draw();AT.draw()})}}});
 U.$('#addBtn').onclick=function(){U.formModal({title:'Add Course',fields:fields(),onSave:function(v){return U.act('course_save',v)}})};
 var AT=assignTable('#T2',courseRows());P._refresh=function(){T.draw();AT.draw()};U.tabs('manage');needCollege()};

P.semesters=function(){var rows=D.semRows(ME.college).map(function(r){var cs=D.courses.filter(function(c){return c.college===ME.college&&c.progId===r.progId&&c.sem===r.sem}),lk=cs.filter(function(c){return c.lock==='Locked'}).length;r.lockTxt=cs.length===0?'—':(lk===0?'Unlocked':(lk===cs.length?'Locked':'Partially Locked'));return r});
 U.table({el:'#T1',rows:rows,cols:[{t:'Program',k:'program'},{t:'Semester',k:'sem'},{t:'Academic Session',k:'session'},{t:'Students',k:'students'},{t:'Courses',k:'courses'},{t:'Lock Status',f:function(r){return r.lockTxt==='Locked'?B('Locked'):(r.lockTxt==='Unlocked'?B('Unlocked'):'<span class="badge text-bg-warning">'+r.lockTxt+'</span>')}},{t:'Status',k:'status',badge:1},{t:'Action',acts:[{a:'view',i:'eye',t:'View courses'}]}],
 on:{view:function(r){var cs=D.courses.filter(function(c){return c.college===ME.college&&c.progId===r.progId&&c.sem===r.sem});U.modal({title:esc(r.program)+' — Semester '+r.sem,size:'modal-lg',body:cs.length?'<table class="table table-sm table-bordered"><thead><tr><th>Code</th><th>Title</th><th>Teacher</th><th>Marks</th></tr></thead><tbody>'+cs.map(function(c){return '<tr><td>'+c.code+'</td><td>'+esc(c.title)+'</td><td>'+esc(c.teacherName)+'</td><td>'+B(D.marksStatus(c))+'</td></tr>'}).join('')+'</tbody></table>':'No courses defined for this semester.'})}}})};

P.administration=function(){
 var tp=U.table({el:'#T1',rows:D.programs,cols:[{t:'Code',k:'id'},{t:'Program',k:'name'},{t:'Type',k:'type'},{t:'Duration (years)',k:'years'},{t:'Discipline',k:'disc'},{t:'Department',f:function(r){return esc(r.deptName||'—')}},{t:'Action',acts:[{a:'edit',i:'pencil',t:'Edit',c:'secondary'}]}],
  on:{edit:function(r){U.formModal({title:'Edit Program',fields:PF,vals:Object.assign({},r,{dept:r.dept||'(none)'}),onSave:function(v){return U.act('program_save',Object.assign({orig:r.id},v,{dept:v.dept==='(none)'?'':v.dept}))}})}}});
 var PF=[{k:'id',l:'Program Code',req:1},{k:'name',l:'Program Name',req:1},{k:'type',l:'Type',type:'select',o:['BS','AD','B.Ed','MPhil','PhD','Pharm-D']},{k:'years',l:'Duration (years)',type:'select',o:[1,2,3,4,5]},{k:'disc',l:'Discipline',req:1},{k:'dept',l:'Department',type:'select',o:['(none)'].concat(D.departments.map(function(d){return d.code}))}];
 U.$('#addProg').onclick=function(){U.formModal({title:'Add Program',fields:PF,onSave:function(v){return U.act('program_save',Object.assign({},v,{dept:v.dept==='(none)'?'':v.dept}))}})};
 U.table({el:'#T2',rows:D.semRows(),cols:[{t:'Program',k:'program'},{t:'Semester',k:'sem'},{t:'Academic Session',k:'session'},{t:'Colleges',k:'nColleges'},{t:'Students',k:'students'},{t:'Courses',k:'courses'},{t:'Status',k:'status',badge:1}]});
 var SF=[{k:'name',l:'Session Name',req:1},{k:'start',l:'Start Date',type:'date',req:1},{k:'end',l:'End Date',type:'date',req:1},{k:'status',l:'Status',type:'select',o:['Active','Closed','Upcoming']}];
 var ts=U.table({el:'#T3',rows:D.sessionRows,cols:[{t:'Session',k:'name'},{t:'Start Date',k:'start'},{t:'End Date',k:'end'},{t:'Status',k:'status',badge:1},{t:'Action',acts:[{a:'edit',i:'pencil',t:'Edit',c:'secondary'}]}],
  on:{edit:function(r){U.formModal({title:'Edit Academic Session',fields:SF,vals:r,onSave:function(v){return U.act('session_save',Object.assign({id:r.id},v))}})}}});
 U.$('#addSess').onclick=function(){U.formModal({title:'Add Academic Session',fields:SF,onSave:function(v){return U.act('session_save',v)}})};
 var tc=U.table({el:'#T4',rows:D.colleges,cols:[{t:'College',k:'name'},{t:'Code',k:'code'},{t:'Assigned Programs',k:'programs'},{t:'Academic Session',k:'session'},{t:'Status',k:'status',badge:1},{t:'Action',acts:[{a:'edit',i:'pencil',t:'Edit assignment',c:'secondary'}]}],
  on:{edit:function(r){U.formModal({title:'College Program Assignment — '+esc(r.code),fields:[{k:'programs',l:'Programs (comma separated)',type:'textarea',w:12},{k:'session',l:'Academic Session',type:'select',o:D.sessions}],vals:r,onSave:function(v){return U.act('college_programs',{code:r.code,programs:v.programs,session:v.session})}})}}});
 U.tabs('programs')};

/* Assistant Controllers (Examinations): created and managed by the Super Admin (Controller) only */
P.controllers=function(){
 var fields=[{k:'name',l:'Full Name',req:1},{k:'user',l:'Username',req:1},{k:'email',l:'Email',type:'email',req:1},{k:'desig',l:'Designation'},{k:'dept',l:'Department'},{k:'joined',l:'Joining Date',type:'date'},{k:'status',l:'Status',type:'select',o:['Active','Inactive']}];
 var camp=U.getCampus();
 if(camp){var host=document.querySelector('.upr-main .page-desc')||document.querySelector('.upr-main');
  if(host)host.insertAdjacentHTML('afterend','<div class="alert alert-warning py-2 small">You are working inside <b>'+esc(camp.name)+'</b>. Assistant Controller accounts are university-wide: choose <b>All Affiliated Colleges</b> on the Campuses page to add or change them.</div>')}
 var T=U.table({el:'#T1',scope:'#F1',rows:D.controllers,skeys:['name','user','email','desig'],cols:[{sr:1,t:'Sr. No.'},{t:'Name',k:'name'},{t:'Username',k:'user'},{t:'Email',k:'email'},{t:'Designation',f:function(r){return esc(r.desig||'—')}},{t:'Joined',f:function(r){return esc(r.joined||'—')}},{t:'Status',k:'status',badge:1},
  {t:'Action',acts:[{a:'view',i:'eye',t:'View'},{a:'edit',i:'pencil',t:'Edit',c:'secondary'},{a:'tog',i:'power',t:'Activate / Deactivate',c:'warning'}]}],
  on:{view:function(r){U.detail('Assistant Controller',[['Name',esc(r.name)],['Username',esc(r.user)],['Email',esc(r.email)],['Designation',esc(r.desig||'—')],['Department',esc(r.dept||'—')],['Joined',esc(r.joined||'—')],['Status',B(r.status)]])},
   edit:function(r){U.formModal({title:'Edit Assistant Controller',fields:fields,vals:r,onSave:function(v){return U.act('controller_save',Object.assign({pk:r.pk},v))}})},
   tog:function(r){var on=r.status==='Active';U.confirm({title:(on?'Deactivate':'Activate')+' Assistant Controller',message:'Change status of <b>'+esc(r.name)+'</b> to <b>'+(on?'Inactive':'Active')+'</b>?',yes:'Yes, change',type:on?'danger':'success'},function(){U.act('controller_toggle',{pk:r.pk})})}}});
 U.$('#addBtn').onclick=function(){U.formModal({title:'Create Assistant Controller',fields:fields,vals:{status:'Active',dept:'Examinations',desig:'Assistant Controller of Examinations'},onSave:function(v){return U.act('controller_save',v)}})}};

P.audit=function(){U.table({el:'#T1',scope:'#F1',rows:D.audit,pageSize:12,skeys:['user','activity','module','ref','college'],cols:[{t:'Date/Time',k:'when'},{t:'User',k:'user'},{t:'Role',k:'role'},{t:'College',k:'college'},{t:'Activity',k:'activity'},{t:'Module',k:'module'},{t:'Record Reference',k:'ref'},{t:'Status',f:function(r){var c={Success:'success',Warning:'warning',Draft:'secondary',Pending:'warning'}[r.status]||'secondary';return '<span class="badge text-bg-'+c+'">'+r.status+'</span>'}}]})};

P.penalties=function(){var T=U.table({el:'#T1',scope:'#F1',rows:D.penalties,skeys:['roll','name','college','details'],cols:[{sr:1,t:'Sr. No.'},{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},{t:'College',k:'college'},{t:'Program',k:'program'},{t:'Semester',k:'sem'},{t:'Penalty Details',k:'details'},{t:'Penalty Status',k:'pstatus',badge:1},{t:'Compliance Status',k:'comp',badge:1},
 {t:'Action',acts:[{a:'view',i:'eye',t:'View details'},{a:'ver',i:'patch-check',t:'Verify compliance',c:'success',dis:function(r){return r.comp==='Compliant'?'Compliance already verified':false}}]}],
 on:{view:function(r){U.detail('Penalty Details',[['Roll Number',esc(r.roll)],['Student',esc(r.name)],['College',esc(r.college)],['Program / Semester',esc(r.program)+' / Semester '+r.sem],['Penalty',esc(r.details)],['Penalty Status',B(r.pstatus)],['Compliance',B(r.comp)]])},
  ver:function(r){U.confirm({title:'Verify penalty compliance',message:'Mark <b>'+esc(r.name)+'</b> ('+esc(r.roll)+') as compliant? This is checked before registration operations.',yes:'Verify',type:'success'},function(){U.act('penalty_verify',{id:r.id})})}}})};

P.slips=function(role){
 var rows=D.students.filter(function(s){return role!=='super_admin'?s.collegeId===ME.college:true}).map(function(s){var si=s.slip||{};return Object.assign({},s,{exam:si.exam||'Final Term Examination 2026',slipStatus:si.issued?'Issued':'Not Issued',eligible:!!si.eligible,slipWhy:si.why||''})});
 var ex=function(r){return r.exam},acts=[];
 function openSlipForm(r){
  var courses=D.enrolledOf(r).slice().sort(function(a,b){return a.code.localeCompare(b.code)});
  if(!courses.length)return U.toast('This student has no actively registered courses.','warning');
  var saved=r.slip&&Array.isArray(r.slip.timetable)?r.slip.timetable:[];
  var body='<div class="alert alert-info py-2">Enter the examination date and start time for every course in the student’s active registration.</div>'+
   '<div class="row g-2 mb-3"><div class="col-md-6"><label class="form-label">Examination title</label><input id="slipExam" class="form-control" maxlength="160" value="'+esc(r.exam)+'" required></div><div class="col-md-6"><label class="form-label">Examination venue</label><input id="slipVenue" class="form-control" maxlength="200" value="'+esc(r.slip&&r.slip.venue||'')+'" placeholder="Enter examination center"></div></div>'+ 
   '<div class="table-responsive"><table class="table table-bordered align-middle"><thead><tr><th>Registered Subject</th><th style="min-width:170px">Exam Date</th><th style="min-width:150px">Start Time</th></tr></thead><tbody>'+
   courses.map(function(c){var slot=saved.filter(function(x){return String(x.courseId)===String(c.id)||x.code===c.code})[0]||{};return '<tr class="slip-schedule-row" data-course-id="'+c.id+'"><td><b>'+esc(c.code)+'</b><br>'+esc(c.title)+'</td><td><input type="date" class="form-control form-control-sm" data-exam-date value="'+esc(slot.date||'')+'" required></td><td><input type="time" class="form-control form-control-sm" data-exam-time value="'+esc(slot.time||'')+'" required></td></tr>'}).join('')+
   '</tbody></table></div><p class="small text-muted mb-0">The issued slip will list only these registered subjects and their scheduled dates and times.</p>';
  U.modal({title:r.slipStatus==='Issued'?'Update Roll Number Slip':'Issue Roll Number Slip',size:'modal-xl',body:body,buttons:[{t:r.slipStatus==='Issued'?'Save Timetable':'Issue Slip',i:'check-lg',fn:function(m){
   var exam=m.body.querySelector('#slipExam').value.trim(),venue=m.body.querySelector('#slipVenue').value.trim(),timetable=[];
   if(!exam){U.toast('Enter the examination title.','warning');return false}
   var invalid=false;U.$$('.slip-schedule-row',m.body).forEach(function(row){var d=row.querySelector('[data-exam-date]').value,t=row.querySelector('[data-exam-time]').value;if(!d||!t)invalid=true;timetable.push({courseId:Number(row.dataset.courseId),date:d,time:t})});
   if(invalid){U.toast('Enter the exam date and start time for every registered subject.','warning');return false}
   return U.act('roll_slip_issue',{pk:r.pk,exam:exam,venue:venue,timetable:timetable});
  }}]});
 }
 function openBulkSlipForm(){
  var groups={};
  rows.forEach(function(r){var college=D.college(r.collegeId),session=r.slipSession||college.session||'',key=[r.collegeId,r.progId,r.sem,session].join('|');
   if(!groups[key])groups[key]={key:key,students:[],all:0,college:college.name,program:r.program,sem:r.sem,session:session,sessionId:r.slipSessionId};
   groups[key].all++;if(r.eligible&&D.enrolledOf(r).length)groups[key].students.push(r);
  });
  var choices=Object.keys(groups).map(function(k){return groups[k]}).filter(function(g){return g.students.length}).sort(function(a,b){return (a.college+a.program+a.sem).localeCompare(b.college+b.program+b.sem)});
  if(!choices.length)return U.toast('No cohort has students currently eligible for a roll number slip. Verify semester fee and active registration first.','warning');
  function buildSchedule(g){var courses={};g.students.forEach(function(st){var saved=st.slip&&st.slip.timetable||[];D.enrolledOf(st).forEach(function(c){if(!courses[c.id])courses[c.id]={course:c,slot:saved.filter(function(x){return String(x.courseId)===String(c.id)||x.code===c.code})[0]||{}}})});
   return Object.keys(courses).map(function(id){return courses[id]}).sort(function(a,b){return a.course.code.localeCompare(b.course.code)})}
  function render(m){var key=m.body.querySelector('#bulkCohort').value,g=groups[key],courses=buildSchedule(g);
   m.body.querySelector('#bulkCohortSummary').innerHTML='<b>'+g.students.length+' eligible</b> of '+g.all+' students will receive a slip. '+(g.all-g.students.length)+' excluded (fee, registration, or other eligibility requirements).';
   m.body.querySelector('#bulkSchedule').innerHTML=courses.map(function(x){return '<tr class="bulk-schedule-row" data-course-id="'+x.course.id+'"><td><b>'+esc(x.course.code)+'</b><br>'+esc(x.course.title)+'</td><td><input type="date" class="form-control form-control-sm" data-exam-date value="'+esc(x.slot.date||'')+'" required></td><td><input type="time" class="form-control form-control-sm" data-exam-time value="'+esc(x.slot.time||'')+'" required></td></tr>'}).join('');
   m.body.querySelector('#bulkExam').value=(g.students[0].slip&&g.students[0].slip.exam)||((g.session||'Final Term')+' Examination');
   m.body.querySelector('#bulkVenue').value=(g.students[0].slip&&g.students[0].slip.venue)||'';
  }
  var body='<div class="alert alert-info py-2">One batch covers one college, program, semester, and academic session. Each student receives only their own registered subjects.</div><div class="mb-3"><label class="form-label">Student cohort</label><select id="bulkCohort" class="form-select">'+choices.map(function(g){return '<option value="'+esc(g.key)+'">'+esc(g.college+' — '+g.program+' — Semester '+g.sem+' — '+(g.session||'No session')+' ('+g.students.length+' eligible / '+g.all+' total)')+'</option>'}).join('')+'</select><div id="bulkCohortSummary" class="form-text"></div></div><div class="row g-2 mb-3"><div class="col-md-6"><label class="form-label">Examination title</label><input id="bulkExam" class="form-control" maxlength="160" required></div><div class="col-md-6"><label class="form-label">Examination venue</label><input id="bulkVenue" class="form-control" maxlength="200" placeholder="Examination center"></div></div><div class="table-responsive"><table class="table table-bordered align-middle"><thead><tr><th>Subject in cohort</th><th style="min-width:170px">Exam date</th><th style="min-width:150px">Start time</th></tr></thead><tbody id="bulkSchedule"></tbody></table></div><p class="small text-muted mb-0">The timetable lists the union of registered subjects for this cohort. Each individual slip includes only that student’s active registrations.</p>';
  U.modal({title:'Issue Roll Number Slips by Cohort',size:'modal-xl',body:body,onShown:function(m){var select=m.body.querySelector('#bulkCohort');select.onchange=function(){render(m)};render(m)},buttons:[{t:'Issue slips to eligible students',i:'people-fill',fn:function(m){var key=m.body.querySelector('#bulkCohort').value,g=groups[key],exam=m.body.querySelector('#bulkExam').value.trim(),venue=m.body.querySelector('#bulkVenue').value.trim(),timetable=[],invalid=false;
    if(!exam){U.toast('Enter an examination title.','warning');return false}
    U.$$('.bulk-schedule-row',m.body).forEach(function(row){var d=row.querySelector('[data-exam-date]').value,t=row.querySelector('[data-exam-time]').value;if(!d||!t)invalid=true;timetable.push({courseId:Number(row.dataset.courseId),date:d,time:t})});
    if(invalid){U.toast('Enter a date and start time for every subject shown.','warning');return false}
    return U.act('roll_slip_issue_bulk',{students:g.students.map(function(s){return s.pk}),session:g.sessionId,exam:exam,venue:venue,timetable:timetable});
   }}]});
 }
 if(role==='super_admin')acts.push({a:'issue',i:'calendar2-plus',t:'Issue or update slip timetable',l:'Issue / Update',c:'primary',dis:function(r){return !r.eligible?(r.slipWhy||'Student is not currently eligible'):false}});
 var bulkButton=U.$('#bulkIssueBtn');if(role==='super_admin'&&bulkButton)bulkButton.onclick=openBulkSlipForm;
 acts.push({a:'view',i:'eye',t:'Preview roll number slip',dis:function(r){return r.slipStatus!=='Issued'}});
 acts.push({a:'dl',i:'file-earmark-pdf',t:'Download slip PDF',c:'secondary',dis:function(r){return r.slipStatus!=='Issued'}});
 acts.push({a:'pr',i:'printer',t:'Print roll number slip',c:'secondary',dis:function(r){return r.slipStatus!=='Issued'}});
 U.table({el:'#T1',scope:'#F1',rows:rows,skeys:['roll','name','college','program'],cols:[{t:'Photo',f:function(r){return r.photo?U.avatar(r.photo,r.name,34):'<span class="badge text-bg-warning" title="This student has not uploaded a photo">No photo</span>'}},{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},{t:'College',k:'college'},{t:'Program',k:'program'},{t:'Semester',k:'sem'},{t:'Examination',k:'exam'},{t:'Slip Status',k:'slipStatus',badge:1},{t:'Eligibility',f:function(r){return r.eligible?B('Eligible'):'<span class="text-danger small">'+esc(r.slipWhy.replace(/^Roll number slip is not available because /,'').replace(/\.$/,''))+'</span>'}},{t:'Action',acts:acts}],
  on:{issue:openSlipForm,
   view:function(r){U.modal({title:'Roll Number Slip — '+esc(r.roll),size:'modal-xl',body:'<div class="doc-wrap">'+U.docs.slip(r,{exam:ex(r)})+'</div>',buttons:[{t:'Download PDF',i:'file-earmark-pdf',c:'secondary',fn:function(){try{U.pdf.save(U.pdf.slip(r,ex(r)),'RollNumberSlip_'+r.roll+'.pdf');U.toast('Roll number slip PDF downloaded.')}catch(e){U.toast('PDF could not be created.','danger')}return false}},{t:'Print',i:'printer',fn:function(){U.print(U.docs.slip(r,{exam:ex(r)}));return false}}]})},
   dl:function(r){try{U.pdf.save(U.pdf.slip(r,ex(r)),'RollNumberSlip_'+r.roll+'.pdf');U.toast('Roll number slip PDF downloaded.')}catch(e){U.toast('PDF could not be created.','danger')}},
   pr:function(r){U.print(U.docs.slip(r,{exam:ex(r)}))}}});
};P.reports=function(){
 var C=function(){return D.courses.filter(function(c){return c.college===ME.college})},S=collegeScope();
 var R={marks:{t:'Marks Submission Report',cols:['Teacher','Course','Semester','Students','Status'],rows:function(){return C().map(function(c){return [c.teacherName,c.code+' — '+c.title,'Semester '+c.sem,D.studentsOf(c).length,D.marksStatus(c)]})}},
 res:{t:'Result Summary Report',cols:['Semester','Passed','Promoted','Failed','Failed-Passed','Incomplete'],rows:function(){var m={};D.results.filter(function(r){return r.collegeId===ME.college}).forEach(function(r){var k=r.program+' / Sem '+r.sem;m[k]=m[k]||{Passed:0,Promoted:0,Failed:0,'Failed-Passed':0,Incomplete:0};m[k][r.dmc]++});return Object.keys(m).map(function(k){var x=m[k];return [k,x.Passed,x.Promoted,x.Failed,x['Failed-Passed'],x.Incomplete]})}},
 fee:{t:'Fee Submission Report',cols:['Fee Category','Financial Year','Amount (PKR)','Submission Date','Status'],rows:function(){return D.fees.filter(function(f){return f.collegeId===ME.college}).map(function(f){return [f.cat,f.fy,f.amount.toLocaleString('en-US'),f.date,f.status]})}},
 stu:{t:'Student Enrolment Report',cols:['Program','Semester','Students','Registered','Pending Registration'],rows:function(){return D.semRows(ME.college).map(function(r){var st=S.filter(function(s){return s.progId===r.progId&&s.sem===r.sem});return [r.program,'Semester '+r.sem,st.length,st.filter(function(s){return s.regStatus==='Registered'}).length,st.filter(function(s){return s.regStatus!=='Registered'}).length]})}}};
 var sel=U.$('#repType');sel.innerHTML=Object.keys(R).map(function(k){return '<option value="'+k+'">'+R[k].t+'</option>'}).join('');
 function show(){var r=R[sel.value],rows=r.rows();U.$('#repOut').innerHTML='<h6 class="mb-2">'+r.t+'</h6><div class="table-responsive"><table class="table table-bordered table-sm"><thead><tr>'+r.cols.map(function(c){return '<th>'+c+'</th>'}).join('')+'</tr></thead><tbody>'+(rows.length?rows.map(function(x){return '<tr>'+x.map(function(y){return '<td>'+esc(y)+'</td>'}).join('')+'</tr>'}).join(''):'<tr><td colspan="'+r.cols.length+'" class="text-center text-muted">No data</td></tr>')+'</tbody></table></div>'}
 sel.onchange=show;U.$('#repGen').onclick=show;
 U.$('#repPrint').onclick=function(){var r=R[sel.value];U.print(U.docs.report(r.t,r.cols,r.rows(),D.college(ME.college).name))};show()};


/* Own profile (College Admin / Teacher): details are read from the account; e-mail can be updated. */
P.profile=function(role){var u=D.user||{},c=D.college(ME.college),t=D.teacher(u.username),rows=[['Name',esc(u.name)],['Username',esc(u.username)],['Role',role==='teacher'?'Teacher':'College Admin'],['College',esc(c.name)+' ('+esc(c.code)+')']];
 if(role==='teacher'&&t){rows.push(['Department',esc(t.dept||'—')],['Email',esc(t.email||'—')],['Assigned courses',String(D.courses.length)])}
 else rows.push(['Email',esc((D.me_email)||'—')]);
 U.html('#profileBox','<table class="table table-bordered mb-0"><tbody>'+rows.map(function(r){return '<tr><th class="bg-light" style="width:34%">'+r[0]+'</th><td>'+r[1]+'</td></tr>'}).join('')+'</tbody></table>');
 U.$('#editProfile').onclick=function(){U.formModal({title:'Update Email',fields:[{k:'email',l:'Email',type:'email',w:12,req:1}],vals:{email:(t&&t.email)||D.me_email||''},onSave:function(v){return U.act('profile_email',{email:v.email})}})}};
})();
