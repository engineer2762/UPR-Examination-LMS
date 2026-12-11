/* Dashboards: Super Admin, College Admin, Teacher */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME;
function cnt(a,f){return a.filter(f).length}
function chip(n,t){return '<span class="badge text-bg-'+(n===t?'success':'warning')+'">'+n+' / '+t+'</span>'}
P.saDashboard=function(){var cs=D.courses,sem=D.semRows();
 U.html('#cards',U.cards([
  {t:'Total Affiliated Colleges',v:D.colleges.length,i:'building',c:'primary',h:'colleges.html'},
  {t:'Active College Admins',v:cnt(D.admins,function(a){return a.status==='Active'}),i:'person-check',c:'success',h:'college_admins.html'},
  {t:'Total Teachers',v:D.teachers.length,i:'person-badge',c:'info'},
  {t:'Active Semesters',v:sem.length,i:'calendar3',c:'primary',h:'administration.html#semesters'},
  {t:'Pending Marks Submission',v:cnt(cs,function(c){return D.marksStatus(c)==='Draft'}),i:'pencil-square',c:'warning',h:'marks_control.html#status'},
  {t:'Locked Semesters',v:cnt(cs,function(c){return c.lock==='Locked'}),i:'lock',c:'danger',h:'marks_control.html#lock'},
  {t:'Pending Result Verification',v:cnt(D.results,function(r){return r.ver!=='Verified'}),i:'patch-question',c:'warning',h:'results.html'},
  {t:'Degrees Pending Printing',v:cnt(D.degrees,function(d){return d.elig==='Eligible'&&d.print!=='Printed'}),i:'mortarboard',c:'danger',h:'degrees.html'}]));
 U.table({el:'#T1',rows:D.colleges,pageSize:6,cols:[{t:'College',k:'name'},{t:'College Admin',k:'adminName'},{t:'Active Semesters',f:function(c){return D.semRows(c.id).length}},
  {t:'Marks Submission Status',f:function(c){var l=cs.filter(function(x){return x.college===c.id});return l.length?chip(cnt(l,function(x){return D.marksStatus(x)!=='Draft'}),l.length):'—'}},
{t:'Status',k:'status',badge:1}]});
 U.table({el:'#T2',rows:D.audit.slice(0,8),pageSize:8,cols:[{t:'Date',f:function(r){return r.when.slice(0,10)}},{t:'User',k:'user'},{t:'College',k:'college'},{t:'Activity',k:'activity'},{t:'Module',k:'module'},{t:'Status',k:'status',badge:1}]});
 U.html('#quick',U.quick([['Colleges','building','colleges.html'],['Cut Lists','list-check','cutlists.html'],['Semester Lock/Unlock','lock','marks_control.html#lock'],['Result Verification','patch-check','results.html'],['Degree Printing','mortarboard','degrees.html'],['DMC Management','file-earmark-text','dmc.html'],['Fee Records','cash-coin','fees.html']]))};

P.caDashboard=function(){var cs=D.courses.filter(function(c){return c.college===ME.college}),st=D.students.filter(function(s){return s.collegeId===ME.college}),fe=D.fees.filter(function(f){return f.collegeId===ME.college});
 U.html('#cards',U.cards([
  {t:'Total Students',v:st.length,i:'people',c:'primary',h:'students.html'},
  {t:'Total Teachers',v:cnt(D.teachers,function(t){return t.college===ME.college}),i:'person-badge',c:'info',h:'teachers.html'},
  {t:'Active Courses',v:cnt(cs,function(c){return c.status==='Active'}),i:'book',c:'success',h:'courses.html'},
  {t:'Active Semesters',v:D.semRows(ME.college).length,i:'calendar3',c:'primary',h:'semesters.html'},
  {t:'Pending Marks Entry',v:cnt(cs,function(c){return D.marksStatus(c)==='Draft'}),i:'pencil-square',c:'warning',h:'marks_monitoring.html'},
  {t:'Locked Courses / Semesters',v:cnt(cs,function(c){return c.lock==='Locked'}),i:'lock',c:'danger',h:'lock_unlock.html'},
  {t:'Fee Submission Status',v:cnt(fe,function(f){return f.status==='Submitted'})+' / '+fe.length,i:'cash-coin',c:'info',h:'fee_records.html'}]));
 U.table({el:'#T1',rows:cs,pageSize:8,cols:[{t:'Teacher',k:'teacherName'},{t:'Course',f:function(c){return esc(c.code+' — '+c.title)}},{t:'Semester',k:'sem'},{t:'Marks Status',f:function(c){return B(D.marksStatus(c))}},{t:'Last Submission',k:'last'}]});
 var code=D.college(ME.college).code;
 U.table({el:'#T3',rows:D.audit.filter(function(a){return a.college===code}),pageSize:6,cols:[{t:'Date',f:function(r){return r.when.slice(0,10)}},{t:'User',k:'user'},{t:'Activity',k:'activity'},{t:'Status',k:'status',badge:1}]});
 U.html('#quick',U.quick([['Students','people','students.html'],['Teachers','person-badge','teachers.html'],['Courses','book','courses.html'],['Semesters','calendar3','semesters.html'],['Marks Monitoring','pencil-square','marks_monitoring.html'],['Cut Lists','list-check','cutlists.html'],['Fee Records','cash-coin','fee_records.html']]))};

P.tDashboard=function(){var cs=D.courses.filter(function(c){return c.teacher===ME.teacher}).map(function(c){return Object.assign({},c,{n:D.studentsOf(c).length,ms:D.marksStatus(c)})});
 U.html('#cards',U.cards([
  {t:'Assigned Courses',v:cs.length,i:'book',c:'primary',h:'courses.html'},
  {t:'Total Students',v:cs.reduce(function(a,c){return a+c.n},0),i:'people',c:'info',h:'students.html'},
  {t:'Pending Marks Submission',v:cnt(cs,function(c){return c.ms==='Draft'}),i:'pencil-square',c:'danger',h:'marks_status.html'}]));
 U.table({el:'#T1',rows:cs,cols:[{t:'Course Code',k:'code'},{t:'Course Title',k:'title'},{t:'Semester',k:'sem'},{t:'Students',k:'n'},{t:'Marks Status',f:function(c){return B(c.ms)}},
  {t:'Action',f:function(c){return '<a class="btn btn-sm btn-outline-success me-1" href="marks_entry.html?course='+c.code+'"><i class="bi bi-pencil-square"></i> Marks</a><a class="btn btn-sm btn-outline-secondary" href="students.html?course='+c.code+'"><i class="bi bi-people"></i> Students</a>'}}]});
 U.html('#quick',U.quick([['Enter Marks','pencil-square','marks_entry.html'],['View Students','people','students.html']]))};
})();
