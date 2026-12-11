/* Result verification, notifications, award lists, PhD notifications */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME;
var RS=['Passed','Promoted','Failed','Failed-Passed','Incomplete'];

P.saResults=function(){
 U.table({el:'#T1',scope:'#F1',rows:D.results,pageSize:10,skeys:['roll','name','college','program','disc','session'],rowCls:function(r){return r.mism?'table-danger':''},cols:[
  {sr:1,t:'Sr. No.'},
  {t:'Roll Number',k:'roll'},
  {t:'Student Name',k:'name'},
  {t:'College',k:'college'},
  {t:'Semester',k:'sem'},
  {t:'DMC Status',k:'dmc',badge:1},
  {t:'Notification Status',k:'notif',f:function(r){return B(r.notif)+(r.mism?' <i class="bi bi-exclamation-triangle-fill text-danger" title="Does not match DMC status"></i>':'')}},
  {t:'Verification Status',k:'ver',badge:1},
  {t:'Action',acts:[
   {a:'view',i:'eye',t:'View details'},
   {a:'ver',i:'patch-check',l:'Verify / Release',c:'success',dis:function(r){return r.mism?'Resolve the mismatch first':(r.verified&&r.nstate==='Final Notified'?'Already verified and released':false)}},
   {a:'fix',i:'tools',l:'Resolve mismatch',c:'danger',dis:function(r){return r.mism?false:'No mismatch to resolve'}}]}],
 on:{
  view:function(r){U.detail('Result Status Comparison',[['Student',esc(r.name)+' ('+esc(r.roll)+')'],['College / Program',esc(r.college)+' — '+esc(r.program)],['Semester','Semester '+r.sem+(r.final?' (final)':'')],['DMC Status (verified record)',B(r.dmc)],['Notification Status',B(r.notif)],['CGPA / Academic Standing',(r.cgpa||'\u2014')+' / '+(r.standing?U.esc(r.standing)+(r.reqCgpa?' (required CGPA '+r.reqCgpa+')':''):'\u2014')],['Match',r.mism?'<span class="text-danger fw-bold">Mismatch</span>':'<span class="text-success">Matches</span>'],['Verification',B(r.ver)]])},
  ver:function(r){U.confirm({title:'Verify result',message:'Mark the result of <b>'+esc(r.name)+'</b> as verified?',yes:'Verify',type:'success'},function(){U.act('result_verify',{pk:r.pk})})},
  fix:function(r){U.confirm({title:'Resolve mismatch',message:'Set notification status to <b>'+r.dmc+'</b> (matching the DMC record)?',yes:'Resolve',type:'danger'},function(){U.act('result_resolve',{pk:r.pk})})}
 }});
 U.$$('[data-qv]').forEach(function(b){b.onclick=function(){var s=U.$('select[data-filter="ver"]');if(s){s.value=b.dataset.qv;s.dispatchEvent(new Event('change',{bubbles:true}));U.$$('[data-qv]').forEach(function(x){x.classList.toggle('active',x===b)})}}});
};

function notifTable(role,el,scope){
 var sa=role==='super_admin',rows=D.results.filter(function(r){return sa||r.collegeId===ME.college});
 var acts=[{a:'prev',i:'eye',t:'Preview notification'}];
 if(sa){acts.push({a:'mod',i:'pencil',t:'Modify result status (Controller)',c:'secondary'});acts.push({a:'state',i:'bell',t:'Set notification state',c:'primary'})}
 else{acts.push({a:'mod',i:'pencil',t:'Modify',c:'secondary',dis:function(r){return r.nstate==='Final Notified'?'Final result notified: modification requires prior approval from the Controller':false}});acts.push({a:'req',i:'envelope-paper',t:'Request modification',c:'warning',dis:function(r){return r.nstate==='Final Notified'?false:'Request needed only for finally notified results'}})}
 U.table({el:el,scope:scope,rows:rows,pageSize:10,skeys:['roll','name','college','program'],cols:[{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},{t:'Program',k:'program'},{t:'College',k:'college'},{t:'Semester',k:'sem'},{t:'Result Status',k:'notif',badge:1},{t:'Notification Status',k:'nstate',badge:1},{t:'Action',acts:acts}],on:{
  prev:function(r){U.modal({title:'Result Notification Preview',body:U.docs.notification(r)})},
  mod:function(r){return U.formModal({title:'Modify Result Status',fields:[{k:'notif',l:'Result Status',type:'select',o:RS,w:12}],vals:r,onSave:function(v){return U.act('result_modify',{pk:r.pk,notif:v.notif})}})},
  state:function(r){return U.formModal({title:'Set Result Notification',fields:[{k:'state',l:'Notification State',type:'select',o:['Not Notified','Provisional','Final Notified'],w:12}],vals:{state:r.nstate},save:'Update notification',onSave:function(v){return U.act('notif_state',{pk:r.pk,state:v.state})}})},
  req:function(r){return U.formModal({title:'Request Modification',fields:[{k:'to',l:'Requested Result Status',type:'select',o:RS},{k:'reason',l:'Reason for modification',type:'textarea',w:12,req:1}],save:'Send request',onSave:function(v){return U.act('result_request',{pk:r.pk,reason:v.reason,to:v.to})}})}
 }});
}
P.notifications=function(){
 notifTable('super_admin','#T1','#F1');
 var requests=D.resultModificationRequests||[];
 var count=requests.filter(function(r){return r.status==='Pending'}).length;
 var badge=document.getElementById('resultRequestCount');
 if(badge)badge.textContent=count+' pending';
 U.table({el:'#requestTable',scope:null,rows:requests,pageSize:10,skeys:['roll','name','collegeName','requested','status'],cols:[
  {t:'Roll Number',k:'roll'},{t:'Student',k:'name'},{t:'College',k:'collegeName'},
  {t:'Current Status',k:'current',badge:1},{t:'Requested Status',k:'requested',badge:1},
  {t:'Reason',k:'reason'},{t:'Requested By',k:'requestedBy'},{t:'Status',k:'status',badge:1},
  {t:'Action',acts:[
   {a:'approve',i:'check-circle',l:'Approve',c:'success',dis:function(r){return r.status==='Pending'?false:'Already reviewed'}},
   {a:'reject',i:'x-circle',l:'Reject',c:'danger',dis:function(r){return r.status==='Pending'?false:'Already reviewed'}}]}],
 on:{approve:function(r){U.confirm({title:'Approve modification',message:'Change '+esc(r.name)+'\'s result to <b>'+esc(r.requested)+'</b>?',yes:'Approve',type:'success'},function(){U.act('result_request_review',{request_id:r.id,decision:'Approved'})})},
 reject:function(r){U.confirm({title:'Reject modification',message:'Reject the result modification request for <b>'+esc(r.name)+'</b>?',yes:'Reject',type:'danger'},function(){U.act('result_request_review',{request_id:r.id,decision:'Rejected'})})}}
 });
};
P.award=function(){U.table({el:'#T1',scope:'#F1',rows:D.courses,pageSize:10,skeys:['code','title','college','program'],cols:[{t:'Course Code',k:'code'},{t:'Course Title',k:'title'},{t:'College',k:'collegeName'},{t:'Program',k:'program'},{t:'Semester',k:'sem'}],on:{}})};
P.caResults=function(){notifTable('college_admin','#T1','#F1')};
P.phd=function(){var rows=D.students.filter(function(s){return s.ptype==='PhD'}).map(function(s){var r=D.resultOf(s);return Object.assign({},r,{semName:'Semester '+s.sem+' – '+s.session,program:s.program})});U.table({el:'#T1',scope:'#F1',rows:rows,skeys:['name','roll'],cols:[{t:'Student Name',k:'name'},{t:'Roll Number',k:'roll'},{t:'Program',k:'program'},{t:'Semester Number',k:'sem'},{t:'Semester Name',k:'semName'},{t:'Result Status',k:'notif',badge:1}],on:{}})};
})();
