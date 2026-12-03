/* Result verification, notifications, award lists, PhD notifications */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME,DEMO='.';
var RS=['Passed','Promoted','Failed','Failed-Passed','Incomplete'];
function audit(a,ref,mod,role,st){D.audit.unshift({when:'2026-11-26 17:05',user:role==='College Admin'?'Tariq Mehmood':'Controller Office',role:role||'Super Admin',college:'—',activity:a,module:mod,ref:ref,status:st||'Success'})}

P.saResults=function(){var T=U.table({el:'#T1',scope:'#F1',rows:D.results,pageSize:10,skeys:['roll','name','college'],rowCls:function(r){return r.mism?'table-danger':''},
 cols:[{sr:1,t:'Sr. No.'},{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},{t:'College',k:'college'},{t:'Semester',k:'sem'},{t:'DMC Status',k:'dmc',badge:1},
 {t:'Notification Status',k:'notif',f:function(r){return B(r.notif)+(r.mism?' <i class="bi bi-exclamation-triangle-fill text-danger" title="Does not match DMC status"></i>':'')}},{t:'Verification Status',k:'ver',badge:1},
 {t:'Action',acts:[{a:'view',i:'eye',t:'View details'},{a:'ver',i:'patch-check',t:'Verify / release result',l:'Verify / Release',c:'success',dis:function(r){return r.mism?'Resolve the mismatch first':(r.verified&&r.nstate==='Final Notified'?'Already verified and released':false)}},{a:'fix',i:'tools',t:'Resolve mismatch',c:'danger',dis:function(r){return r.mism?false:'No mismatch to resolve'}}]}],
 on:{view:function(r){var rule=r.final?'<div class="alert '+(r.dmc==='Failed-Passed'&&r.notif==='Promoted'?'alert-danger':'alert-info')+' mt-3 mb-0 small">Final semester rule (8th semester of 4-year or 10th semester of 5-year programs): students who cleared earlier failures must show <b>Failed-Passed</b>, not Promoted.</div>':'';
   U.detail('Result Status Comparison',[['Student',esc(r.name)+' ('+esc(r.roll)+')'],['College / Program',esc(r.college)+' — '+esc(r.program)],['Semester','Semester '+r.sem+(r.final?' (final)':'')],['DMC Status (verified record)',B(r.dmc)],['Notification Status',B(r.notif)],['Match',r.mism?'<span class="text-danger fw-bold">Mismatch</span>':'<span class="text-success">Matches</span>'],['Verification',B(r.ver)]],rule)},
  ver:function(r){U.confirm({title:'Verify result',message:'Mark the result of <b>'+esc(r.name)+'</b> as verified?',yes:'Verify',type:'success'},function(){U.act('result_verify',{pk:r.pk})})},
  fix:function(r){U.confirm({title:'Resolve mismatch',message:'Set notification status from <b>'+r.notif+'</b> to <b>'+r.dmc+'</b> (matching the DMC record)?'+(r.final&&r.dmc==='Failed-Passed'?'<br><small>Final-semester students must show Failed-Passed, not Promoted.</small>':''),yes:'Resolve',type:'danger'},function(){U.act('result_resolve',{pk:r.pk})})}}});
 U.$$('[data-qv]').forEach(function(b){b.onclick=function(){var s=U.$('select[data-filter="ver"]');s.value=b.dataset.qv;s.dispatchEvent(new Event('change',{bubbles:true}));U.$$('[data-qv]').forEach(function(x){x.classList.toggle('active',x===b)})}})};

function notifTable(role,el,scope){var sa=role==='super_admin',rows=D.results.filter(function(r){return sa||r.collegeId===ME.college});var T;
 var acts=[{a:'prev',i:'eye',t:'Preview notification'}];
 if(sa){acts.push({a:'mod',i:'pencil',t:'Modify result status (Controller)',c:'secondary'});acts.push({a:'state',i:'bell',t:'Set notification state',c:'primary'})};
 else{acts.push({a:'mod',i:'pencil',t:'Modify',c:'secondary',dis:function(r){return r.nstate==='Final Notified'?'Final result notified: modification requires prior approval from the Controller of Examinations':false}});
  acts.push({a:'req',i:'envelope-paper',t:'Request modification',c:'warning',dis:function(r){return r.nstate==='Final Notified'?false:'Request needed only for finally notified results'}})}
 T=U.table({el:el,scope:scope,rows:rows,pageSize:10,skeys:['roll','name','college','program'],cols:[{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},{t:'Program',k:'program'},{t:'College',k:'college'},{t:'Semester',k:'sem'},{t:'Result Status',k:'notif',badge:1},{t:'Notification Status',k:'nstate',badge:1},{t:'Action',acts:acts}],
 on:{prev:function(r){U.modal({title:'Result Notification Preview',body:U.docs.notification(r)})},
  mod:function(r){return U.formModal({title:'Modify Result Status',fields:[{k:'notif',l:'Result Status',type:'select',o:RS,w:12}],vals:r,onSave:function(v){return U.act('result_modify',{pk:r.pk,notif:v.notif});}});},
  state:function(r){return U.formModal({title:'Set Result Notification',fields:[{k:'state',l:'Notification State',type:'select',o:['Not Notified','Provisional','Final Notified'],w:12}],vals:{state:r.nstate},save:'Update notification',onSave:function(v){return U.act('notif_state',{pk:r.pk,state:v.state});}});},
  req:function(r){return U.formModal({title:'Request Modification',fields:[{k:'to',l:'Requested Result Status',type:'select',o:RS},{k:'reason',l:'Reason for modification',type:'textarea',w:12,req:1}],save:'Send request',onSave:function(v){return U.act('result_request',{pk:r.pk,reason:v.reason,to:v.to});}});}
 }});return T}
P.notifications=function(){notifTable('super_admin','#T1','#F1')};

function awardTable(role,el,scope){var sa=role==='super_admin';D.syncTeachers();
 var rows=D.courses.filter(function(c){return sa||c.college===ME.college}).map(function(c){var i=D.courses.indexOf(c),comp=D.marksStatus(c)!=='Draft'?'Compiled':(i%2?'In Progress':'Pending');return {c:c,college:c.collegeName,disc:c.disc,course:c.code+' — '+c.title,sem:c.sem,session:c.session,program:c.program,comp:comp,award:comp==='Compiled'?'Available':'Not Available'}});
 var d=function(r){return r.award==='Available'?false:'Award list available after department result compilation'};
 U.table({el:el,scope:scope,rows:rows,skeys:['college','course','program'],cols:[{t:'College',k:'college'},{t:'Discipline',k:'disc'},{t:'Course',k:'course'},{t:'Semester',k:'sem'},{t:'Compilation Status',k:'comp',badge:1},{t:'Award List Status',k:'award',badge:1},
 {t:'Action',acts:[{a:'view',i:'eye',t:'View award list',dis:d},{a:'prev',i:'file-earmark-richtext',t:'Preview',c:'secondary',dis:d},{a:'pr',i:'printer',t:'Print',c:'secondary',dis:d}]}],
 on:{view:function(r){var st=D.studentsOf(r.c);U.modal({title:'Award List — '+esc(r.course),size:'modal-lg',body:'<p class="small text-muted">'+esc(r.college)+' | Semester '+r.sem+' | '+r.session+'</p><table class="table table-sm table-bordered"><thead><tr><th>#</th><th>Roll</th><th>Name</th><th>Obtained</th><th>Grade</th></tr></thead><tbody>'+st.map(function(s,i){var m=D.courseMarks(s,r.c);return '<tr><td>'+(i+1)+'</td><td>'+s.roll+'</td><td>'+esc(s.name)+'</td><td>'+m+' / 100</td><td>'+D.grade(m).g+'</td></tr>'}).join('')+'</tbody></table>'})},
  prev:function(r){U.modal({title:'Award List Preview',size:'modal-xl',body:'<div class="doc-wrap">'+U.docs.award(r.c)+'</div>',buttons:[{t:'Print',i:'printer',fn:function(){U.print(U.docs.award(r.c));return false}}]})},
  pr:function(r){U.print(U.docs.award(r.c))}}})}
P.award=function(){awardTable('super_admin','#T1','#F1')};
P.caResults=function(){notifTable('college_admin','#T1','#F1');awardTable('college_admin','#T2','#F2');U.tabs('status')};

P.phd=function(){var rows=D.students.filter(function(s){return s.ptype==='PhD'}).map(function(s){var r=D.resultOf(s);return Object.assign({},r,{semName:'Semester '+s.sem+' – '+s.session,program:s.program})});
 U.table({el:'#T1',scope:'#F1',rows:rows,skeys:['name','roll'],cols:[{t:'Student Name',k:'name'},{t:'Roll Number',k:'roll'},{t:'Program',k:'program'},{t:'Semester Number',k:'sem'},{t:'Semester Name',k:'semName'},{t:'Result Status',k:'notif',badge:1},{t:'Notification',acts:[{a:'prev',i:'eye',t:'Notification preview',l:'Preview'}]}],
 on:{prev:function(r){U.modal({title:'PhD Result Notification Preview',body:U.docs.notification(r)})}}})};
})();
