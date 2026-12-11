/* Dashboards: Super Admin, College Admin, Teacher */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME;

function tiles(list){return '<div class="row g-3">'+list.map(function(t){return '<div class="col-12 col-sm-6 col-xl-3"><a class="lms-tile t-'+t.c+'" href="'+t.h+'"><i class="bi bi-'+t.i+' t-ico"></i><div class="t-title">'+t.t+'</div>'+(t.v!=null?'<div class="t-count">'+t.v+'</div>':'')+'</a></div>'}).join('')+'</div>'}
function assigned(rows,withTeacher){return '<div class="section-heading"><i class="bi bi-search"></i> Assigned Courses</div><div class="card mb-3"><div class="card-body"><div class="row g-2 mb-2"><div class="col-md-4"><label class="form-label small text-danger mb-0">Semester *</label><select class="form-select form-select-sm" id="asSem"><option value="">Select semester</option></select></div></div><div id="asTable"></div></div></div>'}
function wireAssigned(cs){var sems=U.uniq(cs,function(c){return c.sem}),sel=U.$('#asSem');sems.forEach(function(v){sel.add(new Option('Semester '+v,v))});
 var T=U.table({el:'#asTable',rows:[],pageSize:8,cols:[{t:'Course Code',k:'code'},{t:'Course Title',k:'title'},{t:'Semester',k:'sem'},{t:'Teacher',k:'teacherName'},{t:'Marks Status',f:function(c){return B(D.marksStatus(c))}}]});
 sel.onchange=function(){T.setRows(sel.value?cs.filter(function(c){return String(c.sem)===sel.value}):[])}}
function cnt(a,f){return a.filter(f).length}
function chip(n,t){return '<span class="badge text-bg-'+(n===t?'success':'warning')+'">'+n+' / '+t+'</span>'}
P.saDashboard=function(){var cs=D.courses,sem=D.semRows(),camp=U.getCampus();
 var h=tiles([
  {t:'Students',v:D.students.length,i:'people',c:'blue',h:'roll_number_slips.html'},
  {t:'Employees',v:D.admins.length+D.teachers.length,i:'person-badge',c:'cyan',h:'employees.html'},
  {t:'Offer Courses',v:cs.length,i:'journal-plus',c:'blue',h:'administration.html#semesters'},
  {t:'Print Course Registration',i:'printer',c:'cyan',h:'registration_print.html'},
  {t:'Fee Challans',i:'receipt',c:'purple',h:'fees.html#student_challans'},
  {t:'Fee Entries',i:'cash-coin',c:'purple',h:'fees.html'},
  {t:'Affiliated Colleges',v:D.colleges.length,i:'building',c:'pink',h:'campuses.html'},
  {t:'Faculties',v:D.faculties.length,i:'diagram-3',c:'purple',h:'faculties.html'},
  {t:'Departments',v:D.departments.length,i:'bank',c:'sky',h:'departments.html'},
  {t:'Admissions',v:D.admissions.length,i:'person-plus',c:'cyan',h:'admissions.html'},
  {t:'Programs',v:D.programs.length,i:'mortarboard',c:'pink',h:'administration.html#programs'}]);
 U.html('#cards',(camp?'<div class="alert alert-info py-2 small">Working college: <b>'+esc(camp.name)+'</b> <a href="campuses.html" class="ms-2">Change</a></div>':'<div class="alert alert-warning py-2 small">Showing all affiliated colleges. <a href="campuses.html">Select an Affiliated College</a> to work inside one college.</div>')+h+assigned());
 var list=camp?cs.filter(function(c){return c.college===camp.id}):cs;wireAssigned(list);
 U.table({el:'#T1',rows:D.colleges,pageSize:6,cols:[{t:'College',k:'name'},{t:'College Admin',k:'adminName'},{t:'Active Semesters',f:function(c){return D.semRows(c.id).length}},
  {t:'Marks Submission Status',f:function(c){var l=cs.filter(function(x){return x.college===c.id});return l.length?chip(cnt(l,function(x){return D.marksStatus(x)!=='Draft'}),l.length):'—'}},{t:'Status',k:'status',badge:1}]});
 U.table({el:'#T2',rows:D.audit.slice(0,8),pageSize:8,cols:[{t:'Date',f:function(r){return r.when.slice(0,10)}},{t:'User',k:'user'},{t:'College',k:'college'},{t:'Activity',k:'activity'},{t:'Module',k:'module'},{t:'Status',k:'status',badge:1}]});
 U.html('#quick',U.quick([['Cut Lists','list-check','cutlists.html'],['Semester Lock/Unlock','lock','marks_control.html#lock'],['Result Verification','patch-check','results.html'],['Degree Printing','mortarboard','degrees.html'],['DMC Management','file-earmark-text','dmc.html']]))};

P.caDashboard=function(){var cs=D.courses.filter(function(c){return c.college===ME.college}),st=D.students.filter(function(s){return s.collegeId===ME.college}),fe=D.fees.filter(function(f){return f.collegeId===ME.college});
 U.html('#cards',tiles([
  {t:'Students',v:st.length,i:'people',c:'blue',h:'students.html'},
  {t:'Employees',v:cnt(D.teachers,function(t){return t.college===ME.college}),i:'person-badge',c:'cyan',h:'teachers.html'},
  {t:'Offer Courses',v:cnt(cs,function(c){return c.status==='Active'}),i:'journal-plus',c:'blue',h:'courses.html'},
  {t:'Print Course Registration',i:'printer',c:'cyan',h:'registration_print.html'},
  {t:'Fee Challans',i:'receipt',c:'purple',h:'fee_records.html#student_challans'},
  {t:'Fee Entries',v:cnt(fe,function(f){return f.status==='Submitted'})+' / '+fe.length,i:'cash-coin',c:'purple',h:'fee_records.html'},
  {t:'Admissions',v:D.admissions.length,i:'person-plus',c:'cyan',h:'admissions.html'},
  {t:'Semesters',v:D.semRows(ME.college).length,i:'calendar3',c:'pink',h:'semesters.html'},
  {t:'Examination',v:cnt(cs,function(c){return D.marksStatus(c)==='Draft'})+' pending',i:'pencil-square',c:'sky',h:'marks_monitoring.html'},
  {t:'Locked Courses',v:cnt(cs,function(c){return c.lock==='Locked'}),i:'lock',c:'pink',h:'lock_unlock.html'}])+assigned());
 wireAssigned(cs);
 U.table({el:'#T1',rows:cs,pageSize:8,cols:[{t:'Teacher',k:'teacherName'},{t:'Course',f:function(c){return esc(c.code+' — '+c.title)}},{t:'Semester',k:'sem'},{t:'Marks Status',f:function(c){return B(D.marksStatus(c))}},{t:'Last Submission',k:'last'}]});
 var code=D.college(ME.college).code;
 U.table({el:'#T3',rows:D.audit.filter(function(a){return a.college===code}),pageSize:6,cols:[{t:'Date',f:function(r){return r.when.slice(0,10)}},{t:'User',k:'user'},{t:'Activity',k:'activity'},{t:'Status',k:'status',badge:1}]});
 U.html('#quick',U.quick([['Students','people','students.html'],['Teachers','person-badge','teachers.html'],['Courses','book','courses.html'],['Marks Monitoring','pencil-square','marks_monitoring.html'],['Cut Lists','list-check','cutlists.html'],['Fee Records','cash-coin','fee_records.html']]))};

P.tDashboard=function(){var cs=D.courses.filter(function(c){return c.teacher===ME.teacher}).map(function(c){return Object.assign({},c,{n:D.studentsOf(c).length,ms:D.marksStatus(c)})});
 U.html('#cards',U.cards([
  {t:'Assigned Courses',v:cs.length,i:'book',c:'primary',h:'courses.html'},
  {t:'Total Students',v:cs.reduce(function(a,c){return a+c.n},0),i:'people',c:'info',h:'students.html'},
  {t:'Pending Marks Submission',v:cnt(cs,function(c){return c.ms==='Draft'}),i:'pencil-square',c:'danger',h:'marks_status.html'}]));
 U.table({el:'#T1',rows:cs,cols:[{t:'Course Code',k:'code'},{t:'Course Title',k:'title'},{t:'Semester',k:'sem'},{t:'Students',k:'n'},{t:'Marks Status',f:function(c){return B(c.ms)}},
  {t:'Action',f:function(c){return '<a class="btn btn-sm btn-outline-success me-1" href="marks_entry.html?course='+c.code+'"><i class="bi bi-pencil-square"></i> Marks</a><a class="btn btn-sm btn-outline-secondary" href="students.html?course='+c.code+'"><i class="bi bi-people"></i> Students</a>'}}]});
 U.html('#quick',U.quick([['Enter Marks','pencil-square','marks_entry.html'],['View Students','people','students.html']]))};
})();
