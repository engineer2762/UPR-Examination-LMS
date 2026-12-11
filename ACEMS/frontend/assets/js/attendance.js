/* Teacher courses/students/attendance + College Admin attendance monitoring */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME;
function mine(){return D.courses.filter(function(c){return c.teacher===ME.teacher})}
function opt(c){return '<option value="'+c.code+'">'+esc(c.code+' — '+c.title)+'</option>'}
function qcourse(){return new URLSearchParams(location.search).get('course')}

P.tCourses=function(){U.table({el:'#T1',scope:'#F1',rows:mine().map(function(c){return Object.assign({},c,{n:D.studentsOf(c).length,ms:D.marksStatus(c)})}),skeys:['code','title','program'],
 cols:[{t:'Course Code',k:'code'},{t:'Course Title',k:'title'},{t:'Program',k:'program'},{t:'Semester',k:'sem'},{t:'Type',k:'type'},{t:'Credit Hours',k:'cr'},{t:'Students',k:'n'},{t:'Attendance',f:function(c){return B(c.att)}},{t:'Marks',f:function(c){return B(c.ms)}},
 {t:'Action',f:function(c){return '<a class="btn btn-sm btn-outline-secondary me-1" href="students.html?course='+c.code+'" title="Students"><i class="bi bi-people"></i></a><a class="btn btn-sm btn-outline-primary me-1" href="attendance.html?course='+c.code+'" title="Take attendance"><i class="bi bi-clipboard-check"></i></a><a class="btn btn-sm btn-outline-success" href="marks_entry.html?course='+c.code+'" title="Enter marks"><i class="bi bi-pencil-square"></i></a>'}}]})};

P.tStudents=function(){var rows=[];mine().forEach(function(c){D.studentsOf(c).forEach(function(s){rows.push({code:c.code,course:c.code+' — '+c.title,roll:s.roll,name:s.name,father:s.father,program:s.program,sem:s.sem,status:s.status})})});
 var sel=U.$('select[data-filter="code"]');sel.innerHTML='<option value="">All my courses</option>'+mine().map(opt).join('');var q=qcourse();if(q&&mine().some(function(c){return c.code===q}))sel.value=q;
 U.table({el:'#T1',scope:'#F1',rows:rows,skeys:['roll','name','father'],pageSize:15,cols:[{sr:1,t:'Sr. No.'},{t:'Course',k:'course'},{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},{t:'Father Name',k:'father'},{t:'Program',k:'program'},{t:'Semester',k:'sem'},{t:'Status',k:'status',badge:1}]})};

P.attendance=function(){var cs=mine(),host=U.$('#tbl'),rows=[],course,submitted=false,T;
 U.$('#course').innerHTML=cs.map(opt).join('');var q=qcourse();if(q&&cs.some(function(c){return c.code===q}))U.$('#course').value=q;
 U.fill('#session',D.sessions);U.$('#date').value=new Date().toISOString().slice(0,10);U.$('#date').max=U.$('#date').value;
 function counts(){var c={Present:0,Absent:0,Leave:0};rows.forEach(function(r){c[r.st]++});U.$('#cP').textContent=c.Present;U.$('#cA').textContent=c.Absent;U.$('#cL').textContent=c.Leave;U.$('#cT').textContent=rows.length;return c}
 function status(t){U.$('#attStatus').innerHTML=B(t)}
 function load(){course=cs.filter(function(c){return c.code===U.$('#course').value})[0];if(!course){host.innerHTML='<div class="alert alert-warning">No courses assigned.</div>';return}
  U.$('#sem').value='Semester '+course.sem;U.$('#session').value=course.session;
  rows=D.studentsOf(course).map(function(s){return {idx:s.idx,roll:s.roll,name:s.name,st:'Present',rem:''}});submitted=false;status('Draft');
  T=U.table({el:host,rows:rows,pageSize:50,cols:[{sr:1,t:'Sr. No.'},{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},
   {t:'Attendance Status',nosort:1,f:function(r){return ['Present','Absent','Leave'].map(function(s){return '<label class="me-3"><input type="radio" class="form-check-input att-r me-1" name="st'+r.idx+'" value="'+s+'" data-k="'+r.idx+'"'+(r.st===s?' checked':'')+(submitted?' disabled':'')+'>'+s+'</label>'}).join('')}},
   {t:'Remarks',nosort:1,f:function(r){return '<input class="form-control form-control-sm att-rem" data-k="'+r.idx+'" value="'+esc(r.rem)+'"'+(submitted?' disabled':'')+'>'}}]});counts()}
 function find(k){return rows.filter(function(r){return r.idx===+k})[0]}
 host.addEventListener('change',function(e){if(e.target.classList.contains('att-r')){find(e.target.dataset.k).st=e.target.value;counts();status('Draft')}});
 host.addEventListener('input',function(e){if(e.target.classList.contains('att-rem'))find(e.target.dataset.k).rem=e.target.value});
 function setAll(v){if(submitted)return U.toast('Attendance already submitted for this lecture.','warning');rows.forEach(function(r){r.st=v});T.draw();counts()}
 U.$('#allP').onclick=function(){setAll('Present')};U.$('#allA').onclick=function(){setAll('Absent')};
 U.$('#course').onchange=load;
 U.$('#save').onclick=function(){if(submitted)return;status('Draft');U.toast('Draft kept on this page only. Press Submit to save attendance permanently.','info')};
 function prev(){var c=counts();return '<p class="mb-2"><b>'+esc(course.code+' — '+course.title)+'</b><br>'+U.$('#sem').value+' | '+U.$('#session').value+' | '+U.$('#date').value+' | '+U.$('#lecture').value+'</p><p><span class="badge text-bg-success me-1">Present '+c.Present+'</span><span class="badge text-bg-danger me-1">Absent '+c.Absent+'</span><span class="badge text-bg-warning">Leave '+c.Leave+'</span></p><table class="table table-sm table-bordered"><thead><tr><th>#</th><th>Roll</th><th>Name</th><th>Status</th><th>Remarks</th></tr></thead><tbody>'+rows.map(function(r,i){return '<tr><td>'+(i+1)+'</td><td>'+r.roll+'</td><td>'+esc(r.name)+'</td><td>'+B(r.st)+'</td><td>'+esc(r.rem)+'</td></tr>'}).join('')+'</tbody></table>'}
 U.$('#preview').onclick=function(){U.modal({title:'Attendance Preview',size:'modal-lg',body:prev()})};
 U.$('#submit').onclick=function(){if(submitted)return U.toast('Already submitted.','warning');if(!U.$('#date').value)return U.toast('Select an attendance date.','warning');if(!rows.length)return U.toast('No students in this course.','warning');
  U.confirm({title:'Submit attendance',message:'Submit attendance for <b>'+esc(course.code)+'</b> on '+U.$('#date').value+'? Submitted attendance cannot be edited.',yes:'Submit'},function(){var c=counts();var ents={};rows.forEach(function(r){ents[r.roll]={st:r.st,rem:r.rem}});if(!U.act('attendance_submit',{code:course.code,date:U.$('#date').value,lecture:U.$('#lecture').value,entries:ents},null,true))return;submitted=true;T.draw();status('Submitted');
   D.attRecords.unshift({code:course.code,title:course.title,college:course.college,teacher:course.teacher,sem:course.sem,date:U.$('#date').value,lecture:U.$('#lecture').value,total:rows.length,present:c.Present,absent:c.Absent,leave:c.Leave,status:'Submitted'});
   U.toast('Attendance submitted and saved.')})};
 load()};

P.caAttendance=function(){D.syncTeachers();var rows=D.courses.filter(function(c){return !ME.college||c.college===ME.college}).map(function(c){var rs=D.attRecords.filter(function(a){return a.code===c.code&&a.college===c.college}),tp=0,tt=0;rs.forEach(function(a){tp+=a.present;tt+=a.total});
  return Object.assign({},c,{lectures:rs.length,avg:tt?Math.round(tp*100/tt)+'%':'—'})});
 U.table({el:'#T1',scope:'#F1',rows:rows,skeys:['code','title','teacherName'],cols:[{t:'Course',f:function(c){return esc(c.code+' — '+c.title)}},{t:'Teacher',k:'teacherName'},{t:'Semester',k:'sem'},{t:'Lectures Recorded',k:'lectures'},{t:'Average Attendance',k:'avg'},{t:'Attendance Status',k:'att',badge:1},{t:'Action',acts:[{a:'view',i:'eye',t:'View attendance records'}]}],
 on:{view:function(c){var rs=D.attRecords.filter(function(a){return a.code===c.code&&a.college===c.college});U.modal({title:'Attendance — '+esc(c.code),size:'modal-lg',body:'<table class="table table-sm table-bordered"><thead><tr><th>Date</th><th>Lecture</th><th>Total</th><th>Present</th><th>Absent</th><th>Leave</th><th>Status</th></tr></thead><tbody>'+rs.map(function(a){return '<tr><td>'+a.date+'</td><td>'+a.lecture+'</td><td>'+a.total+'</td><td>'+a.present+'</td><td>'+a.absent+'</td><td>'+a.leave+'</td><td>'+B(a.status)+'</td></tr>'}).join('')+'</tbody></table><p class="small text-muted mb-0">College Admin view is read-only; attendance is entered by the assigned teacher.</p>'})}}})};

/* ---------- Student: own attendance history and per-course summary ---------- */
function pctOf(rows){var t=rows.length,p=rows.filter(function(r){return r.status==='Present'}).length;return t?Math.round(p*100/t):null}
P.sAttendance=function(){var rows=D.attMine,codes=[];rows.forEach(function(r){if(codes.indexOf(r.code)<0)codes.push(r.code)});
 var sel=U.$('select[data-filter="code"]');if(sel)sel.innerHTML='<option value="">All courses</option>'+codes.map(function(c){return '<option>'+esc(c)+'</option>'}).join('');
 var st=U.$('select[data-filter="status"]');if(st)st.innerHTML='<option value="">All</option><option>Present</option><option>Absent</option><option>Leave</option>';
 var p=pctOf(rows);U.$('#sumBox').innerHTML=rows.length?'<b>'+rows.length+'</b> lectures recorded &middot; overall attendance <b>'+p+'%</b>':'No attendance has been submitted for your courses yet.';
 U.table({el:'#T1',scope:'#F1',rows:rows,pageSize:15,sort:function(a,b){return a.date<b.date?1:a.date>b.date?-1:0},skeys:['code','title','date','lecture'],
  cols:[{t:'Date',k:'date'},{t:'Course',f:function(r){return esc(r.code+' — '+r.title)}},{t:'Lecture',k:'lecture'},{t:'Status',k:'status',badge:1},{t:'Remarks',f:function(r){return esc(r.remark||'—')}}]})};
P.sAttSummary=function(){var by={};D.attMine.forEach(function(r){(by[r.code]=by[r.code]||{code:r.code,title:r.title,rows:[]}).rows.push(r)});
 var list=Object.keys(by).map(function(k){var b=by[k],pr=b.rows.filter(function(r){return r.status==='Present'}).length,ab=b.rows.filter(function(r){return r.status==='Absent'}).length,lv=b.rows.filter(function(r){return r.status==='Leave'}).length,pc=pctOf(b.rows);
  return {course:b.code+' — '+b.title,total:b.rows.length,present:pr,absent:ab,leave:lv,pct:pc,state:pc>=75?'Satisfactory':'Short'}});
 var low=list.filter(function(r){return r.pct<75});
 U.$('#cards').innerHTML=list.length?(low.length?'<div class="alert alert-warning">Attendance is below 75% in '+low.length+' course(s).</div>':'<div class="alert alert-success">Attendance is satisfactory in all courses.</div>'):'<div class="alert alert-info">No attendance has been submitted yet.</div>';
 U.table({el:'#T1',rows:list,cols:[{t:'Course',k:'course'},{t:'Lectures Held',k:'total'},{t:'Present',k:'present'},{t:'Absent',k:'absent'},{t:'Leave',k:'leave'},{t:'Attendance %',f:function(r){return r.pct+'%'}},{t:'Status',k:'state',badge:1}]})};
})();
