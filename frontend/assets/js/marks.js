/* Teacher marks entry/status + College Admin marks monitoring */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME;
function mine(){return D.courses.filter(function(c){return c.teacher===ME.teacher})}
function types(c){return c.type==='Practical'?[['Practical',30],['Assignment',10]]:[['Quiz',10],['Assignment',10],['Sessional',20]]}
function seed(){return D.marksSheets||{}}
function statusOf(c,rec){return c.lock==='Locked'?'Locked':rec.status}
function qcourse(){return new URLSearchParams(location.search).get('course')}

P.marksEntry=function(){var cs=mine(),S=seed(),host=U.$('#tbl'),course,rows=[],T,type,total;
 U.$('#course').innerHTML=cs.map(function(c){return '<option value="'+c.code+'">'+esc(c.code+' — '+c.title)+'</option>'}).join('');var q=qcourse();if(q&&cs.some(function(c){return c.code===q}))U.$('#course').value=q;
 U.fill('#session',D.sessions);
 function rec(){return S[course.code+'|'+U.$('#atype').value]}
 function locked(){return course.lock==='Locked'||rec().status==='Submitted'}
 function invalid(v){if(v==='')return false;var n=Number(v);return isNaN(n)||n<0||n>total}
 function stats(){var n=rows.length,en=0,bad=0;rows.forEach(function(r){if(r.v!=='')en++;if(invalid(r.v))bad++});return {n:n,en:en,bad:bad,pend:n-en}}
 function badge(){var r=rec(),s=statusOf(course,r);U.$('#mkStatus').innerHTML=B(s);
  U.$('#lockMsg').innerHTML=course.lock==='Locked'?'<div class="alert alert-danger py-2"><i class="bi bi-lock-fill me-1"></i>This course is <b>locked</b> ('+(course.central?'by the University (central lock)':'by the College Admin')+'). Marks cannot be edited.</div>':(r.status==='Submitted'?'<div class="alert alert-success py-2"><i class="bi bi-check-circle me-1"></i>Marks submitted. Editing is no longer available.</div>':'');
  var s2=stats();U.$('#sumBox').innerHTML='<div class="row text-center g-2"><div class="col"><div class="fs-4">'+s2.n+'</div><small class="text-muted">Students</small></div><div class="col"><div class="fs-4 text-success">'+s2.en+'</div><small class="text-muted">Entered</small></div><div class="col"><div class="fs-4 text-warning">'+s2.pend+'</div><small class="text-muted">Pending</small></div><div class="col"><div class="fs-4 text-danger">'+s2.bad+'</div><small class="text-muted">Invalid</small></div></div>';
  var dis=locked();['saveDraft','submit'].forEach(function(id){U.$('#'+id).disabled=dis})}
 function load(){course=cs.filter(function(c){return c.code===U.$('#course').value})[0];if(!course)return;
  U.$('#sem').value='Semester '+course.sem;U.$('#session').value=course.session;
  U.$('#atype').innerHTML=types(course).map(function(t){return '<option>'+t[0]+'</option>'}).join('');if(U.$('#atype').options.length){U.$('#atype').selectedIndex=0;try{var sa=sessionStorage.getItem('upr_atype');if(sa){sessionStorage.removeItem('upr_atype');for(var oi=0;oi<U.$('#atype').options.length;oi++)if(U.$('#atype').options[oi].value===sa)U.$('#atype').selectedIndex=oi}}catch(e){}}loadType()}
 function loadType(){var r=rec();total=r.total;U.$('#tot').value=total;
  rows=D.studentsOf(course).map(function(s){return {idx:s.idx,roll:s.roll,name:s.name,total:total,v:r.vals[s.roll]!=null?String(r.vals[s.roll]):'',rem:''}});
  T=U.table({el:host,rows:rows,pageSize:50,cols:[{sr:1,t:'Sr. No.'},{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},{t:'Total Marks',k:'total'},
   {t:'Obtained Marks',nosort:1,f:function(x){return '<input type="number" step="0.5" min="0" max="'+total+'" class="form-control form-control-sm mk-v'+(invalid(x.v)?' is-invalid':'')+'" data-k="'+x.idx+'" value="'+esc(x.v)+'"'+(locked()?' disabled':'')+'><div class="invalid-feedback">Enter a number between 0 and '+total+'.</div>'}},
   {t:'Remarks',nosort:1,f:function(x){return '<input class="form-control form-control-sm mk-r" data-k="'+x.idx+'" value="'+esc(x.rem)+'"'+(locked()?' disabled':'')+'>'}}]});badge()}
 host.addEventListener('input',function(e){var t=e.target,r=rows.filter(function(x){return x.idx===+t.dataset.k})[0];if(!r)return;
  if(t.classList.contains('mk-v')){r.v=t.value;t.classList.toggle('is-invalid',invalid(r.v));badge()}else if(t.classList.contains('mk-r'))r.rem=t.value});
 U.$('#course').onchange=load;U.$('#atype').onchange=loadType;
 function send(submit){var m={};rows.forEach(function(x){if(x.v!=='')m[x.roll]=Number(x.v)});try{sessionStorage.setItem('upr_atype',U.$('#atype').value);history.replaceState(null,'','?course='+encodeURIComponent(course.code))}catch(e){}return U.act('marks_save',{code:course.code,component:U.$('#atype').value,vals:m,submit:submit})}
 U.$('#saveDraft').onclick=function(){if(stats().bad)return U.toast('Fix the invalid marks first (values must be between 0 and '+total+').','danger');send(false)};
 function prev(){var assessments=types(course),current=U.$('#atype').value,byRoll={},maxTotal=0;
  rows.forEach(function(r){byRoll[r.roll]=r});assessments.forEach(function(t){maxTotal+=t[1]});
  var head='<tr><th>#</th><th>Roll</th><th>Name</th>'+assessments.map(function(t){return '<th>'+esc(t[0])+' / '+t[1]+'</th>'}).join('')+'<th>Total</th></tr>';
  var summary=assessments.map(function(t){var sheet=S[course.code+'|'+t[0]]||{vals:{}};var count=Object.keys(sheet.vals||{}).filter(function(roll){var v=t[0]===current&&byRoll[roll]?byRoll[roll].v:sheet.vals[roll];return v!==''&&v!=null&&!isNaN(Number(v))}).length;return esc(t[0])+': '+count+'/'+rows.length}).join(' � ');
  var body=D.studentsOf(course).map(function(st,i){var earned=0,cells=assessments.map(function(t){var sheet=S[course.code+'|'+t[0]]||{vals:{}};var value=t[0]===current&&byRoll[st.roll]?byRoll[st.roll].v:sheet.vals[st.roll];if(value==null||value===''||isNaN(Number(value)))return '<td><span class="text-muted">�</span></td>';earned+=Number(value);return '<td>'+esc(value)+' / '+t[1]+'</td>'});return '<tr><td>'+(i+1)+'</td><td>'+esc(st.roll)+'</td><td>'+esc(st.name)+'</td>'+cells.join('')+'<td>'+earned+' / '+maxTotal+'</td></tr>'}).join('');
  return '<p><b>'+esc(course.code+' � '+course.title)+'</b><br>'+U.$('#sem').value+' | '+U.$('#session').value+'</p><p>Marks entered: '+summary+'</p><div class="table-responsive"><table class="table table-sm table-bordered"><thead>'+head+'</thead><tbody>'+body+'</tbody></table></div>'}
 U.$$('.prevBtn').forEach(function(b){b.onclick=function(){U.modal({title:'Marks Preview',size:'modal-lg',body:prev()})}});
 U.$('#submit').onclick=function(){var s=stats();if(s.bad)return U.toast('Fix the invalid marks before submitting.','danger');if(s.pend)return U.toast(s.pend+' student(s) have no marks yet. Enter all marks before submitting.','warning');
  U.confirm({title:'Submit marks',message:'Submit <b>'+esc(U.$('#atype').value)+'</b> marks for <b>'+esc(course.code)+'</b>? You will not be able to edit them afterwards.',yes:'Submit marks'},function(){send(true)})};
 U.tabs('entry');load()};

P.marksStatus=function(){var S=seed(),rows=[];mine().forEach(function(c){var n=D.studentsOf(c).length;types(c).forEach(function(t){var r=S[c.code+'|'+t[0]];rows.push({code:c.code,course:c.code+' — '+c.title,sem:c.sem,atype:t[0],total:t[1],n:n,entered:Object.keys(r.vals).length,status:statusOf(c,r),last:r.status==='Submitted'?c.last:'—'})})});
 U.table({el:'#T1',scope:'#F1',rows:rows,pageSize:12,skeys:['course','atype'],cols:[{t:'Course',k:'course'},{t:'Semester',k:'sem'},{t:'Assessment',k:'atype'},{t:'Total Marks',k:'total'},{t:'Students',k:'n'},{t:'Marks Entered',k:'entered'},{t:'Completion',f:function(r){var pct=r.n?Math.round(r.entered/r.n*100):0;return '<div class="progress" role="progressbar" aria-valuenow="'+pct+'" aria-valuemin="0" aria-valuemax="100"><div class="progress-bar" style="width:'+pct+'%"></div></div><small>'+r.entered+' / '+r.n+' ('+pct+'%)</small>'}},{t:'Status',k:'status',badge:1},{t:'Last Submission',k:'last'},
 {t:'Action',f:function(r){return '<a class="btn btn-sm btn-outline-'+(r.status==='Locked'?'secondary':'success')+'" href="marks_entry.html?course='+r.code+'"><i class="bi bi-'+(r.status==='Locked'?'eye':'pencil-square')+'"></i> '+(r.status==='Draft'?'Enter':'View')+'</a>'}}]})};

P.caMarks=function(){D.syncTeachers();var rows=D.courses.filter(function(c){return c.college===ME.college}).map(function(c){var n=D.studentsOf(c).length,st=D.marksStatus(c),sub=st==='Draft'?Math.floor(n/2):n;return Object.assign({},c,{n:n,sub:sub,pend:n-sub,ms:st,cc:c.code})});
 function list(c,pend){var st=D.studentsOf(c).sort(function(a,b){return a.roll<b.roll?-1:1}),sub=c.sub;var part=pend?st.slice(sub):st;
  return part.length?'<table class="table table-sm table-bordered"><thead><tr><th>#</th><th>Roll</th><th>Student</th><th>'+(pend?'Status':'Marks (sessional total)')+'</th></tr></thead><tbody>'+part.map(function(s,i){var done=st.indexOf(s)<sub;return '<tr><td>'+(i+1)+'</td><td>'+s.roll+'</td><td>'+esc(s.name)+'</td><td>'+(pend?'<span class="badge text-bg-warning">Pending</span>':(done?D.courseMarks(s,c)+' / 100':'<span class="badge text-bg-warning">Pending</span>'))+'</td></tr>'}).join('')+'</tbody></table>':'<p class="text-success mb-0">No pending records.</p>'}
 U.table({el:'#T1',scope:'#F1',rows:rows,skeys:['code','title','teacherName'],cols:[{t:'Teacher',k:'teacherName'},{t:'Course',f:function(c){return esc(c.code+' — '+c.title)}},{t:'Semester',k:'sem'},{t:'Total Students',k:'n'},{t:'Marks Submitted',k:'sub'},{t:'Pending',k:'pend'},{t:'Status',k:'ms',badge:1},
  {t:'Action',acts:[{a:'view',i:'eye',t:'View submission details'},{a:'pend',i:'hourglass-split',t:'View pending records',c:'warning'}]}],
  on:{view:function(c){U.modal({title:'Submission Details — '+esc(c.code),size:'modal-lg',body:'<p class="small text-muted">Teacher: '+esc(c.teacherName)+' | Status: '+c.ms+'</p>'+list(c,false)})},pend:function(c){U.modal({title:'Pending Records — '+esc(c.code),size:'modal-lg',body:list(c,true)})}}});
 var m={};rows.forEach(function(c){var k=c.program+' / Semester '+c.sem;m[k]=m[k]||{Draft:0,Submitted:0,Locked:0,n:0};m[k][c.ms]++;m[k].n++});
 U.table({el:'#T2',rows:Object.keys(m).map(function(k){return {k:k,n:m[k].n,d:m[k].Draft,s:m[k].Submitted,l:m[k].Locked}}),cols:[{t:'Program / Semester',k:'k'},{t:'Courses',k:'n'},{t:'Draft',k:'d'},{t:'Submitted',k:'s'},{t:'Locked',k:'l'}]});
 U.tabs('monitoring')};
})();
