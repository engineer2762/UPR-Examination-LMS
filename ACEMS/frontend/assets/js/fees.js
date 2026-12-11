/* Fee records (Super Admin + College Admin), financial year reports, college-wise fee schedule, B.Ed schedule */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME,DEMO='.';
var TODAY=D.today;
function pkr(n){return 'PKR '+Number(n).toLocaleString('en-US')}
function audit(a,ref,mod,college,role){D.audit.unshift({when:'2026-11-26 17:20',user:role==='College Admin'?'Tariq Mehmood':'Controller Office',role:role||'Super Admin',college:college||'All',activity:a,module:mod||'Fee Records',ref:ref,status:'Success'})}

function reviewPayment(r){var choices=r.status==='Submitted'?['Paid','Unpaid','Waived']:['Waived'];U.formModal({title:'Review Student Fee Payment',fields:[{k:'status',l:'Verification Decision',type:'select',o:choices,w:12}],vals:{status:choices[0]},save:'Save decision',onSave:function(v){return U.act('challan_verify_payment',{id:r.id,status:v.status})}})}
P.fees=function(role){
 var sa=role==='super_admin',rows=D.fees.filter(function(f){return sa||f.collegeId===ME.college}),T;
 var cnames=sa?D.colleges.map(function(c){return c.name}):[D.college(ME.college).name];
 var sems=[];for(var i=1;i<=10;i++)sems.push('Semester '+i);
 var F=[{k:'college',l:'College',type:'select',o:cnames,w:12,req:1},{k:'cat',l:'Fee Category',type:'select',o:D.feeCats},{k:'sem',l:'Semester',type:'select',o:sems},{k:'session',l:'Session',type:'select',o:D.sessions},{k:'fy',l:'Financial Year',type:'select',o:D.years},
  {k:'amount',l:'Amount (PKR)',type:'number',req:1},{k:'date',l:'Submission Date',type:'date'},{k:'status',l:'Status',type:'select',o:['Submitted','Pending','Overdue']}];
 function apply(r,v){var c=D.colleges.filter(function(x){return x.name===v.college})[0];Object.assign(r,{college:v.college,collegeId:c.id,cat:v.cat,sem:v.sem,session:v.session,fy:v.fy,amount:+v.amount||0,status:v.status,date:v.date&&v.status==='Submitted'?v.date:'—'})}
 function valid(v){if(!(+v.amount>0)){U.toast('Enter a valid amount greater than zero.','danger');return false}if(v.status==='Submitted'&&!v.date){U.toast('Submitted records need a submission date.','danger');return false}return true}
 T=U.table({el:'#T1',scope:'#F1',rows:rows,pageSize:10,skeys:['college','cat','sem','session','fy','status'],
  cols:[{sr:1,t:'Sr. No.'},{t:'College Name',k:'college'},{t:'Fee Category',k:'cat'},{t:'Semester',k:'sem'},{t:'Session',k:'session'},{t:'Financial Year',k:'fy'},{t:'Amount',k:'amount',f:function(r){return pkr(r.amount)}},{t:'Submission Date',k:'date'},{t:'Status',k:'status',badge:1},
   {t:'Action',acts:[{a:'view',i:'eye',t:'View record'},{a:'edit',i:'pencil',t:'Edit record',c:'secondary'}]}],
  on:{view:function(r){U.detail('Fee Record',[['College',esc(r.college)],['Fee Category',esc(r.cat)],['Semester',esc(r.sem)],['Session',esc(r.session)],['Financial Year',esc(r.fy)],['Amount',pkr(r.amount)],['Submission Date',esc(r.date)],['Status',B(r.status)]])},
   edit:function(r){var m=U.formModal({title:'Edit Fee Record',fields:F,vals:Object.assign({},r,{date:r.date==='—'?'':r.date}),onSave:function(v){if(!valid(v))return false;return U.act('fee_save',Object.assign({id:r.id},v))}})}}});
 U.$('#addBtn').onclick=function(){U.formModal({title:'Add Fee Record',fields:F,vals:{college:cnames[0],status:'Pending'},onSave:function(v){if(!valid(v))return false;return U.act('fee_save',v)}})};
 /* financial year report */
 var fy=U.$('#repFY');fy.innerHTML='<option value="">All financial years</option>'+D.years.map(function(y){return '<option>'+y+'</option>'}).join('');fy.value=D.years[1];
 var rc=U.$('#repCollege');if(rc)rc.innerHTML='<option value="">All colleges</option>'+D.colleges.map(function(c){return '<option value="'+c.id+'">'+esc(c.name)+'</option>'}).join('');
 function rep(){var y=fy.value,cid=sa?(rc.value):ME.college,list=D.fees.filter(function(f){return (!y||f.fy===y)&&(!cid||f.collegeId===cid)});
  var cols=['Fee Category','Records','Total Amount (PKR)','Submitted (PKR)','Pending (PKR)','Overdue (PKR)'],tot=[0,0,0,0,0],out=[];
  D.feeCats.forEach(function(cat){var l=list.filter(function(f){return f.cat===cat});if(!l.length)return;var s=function(st){return l.filter(function(f){return f.status===st}).reduce(function(a,f){return a+f.amount},0)},
   a=[l.length,l.reduce(function(a,f){return a+f.amount},0),s('Submitted'),s('Pending'),s('Overdue')];a.forEach(function(v,i){tot[i]+=v});out.push([cat].concat(a.map(function(v,i){return i?v.toLocaleString('en-US'):v})))});
  out.push(['Total'].concat(tot.map(function(v,i){return i?v.toLocaleString('en-US'):v})));
  var cn=cid?D.college(cid).name:'All affiliated colleges',title='Financial Year Fee Report',sub=cn+' | Financial Year: '+(y||'All');
  rep.cur={title:title,cols:cols,rows:out,sub:sub};
  U.$('#repOut').innerHTML='<h6 class="mb-1">'+title+'</h6><p class="small text-muted">'+esc(sub)+'</p><div class="table-responsive"><table class="table table-bordered table-sm"><thead><tr>'+cols.map(function(c){return '<th>'+c+'</th>'}).join('')+'</tr></thead><tbody>'+
   (list.length?out.map(function(r,i){return '<tr'+(i===out.length-1?' class="fw-bold table-light"':'')+'>'+r.map(function(x){return '<td>'+esc(x)+'</td>'}).join('')+'</tr>'}).join(''):'<tr><td colspan="6" class="text-center text-muted">No records for the selected filters.</td></tr>')+'</tbody></table></div>';
  var st=U.$('#statCards');if(st){var n=function(s){return list.filter(function(f){return f.status===s}).length};st.innerHTML=U.cards([{t:'Submitted',v:n('Submitted'),i:'check-circle',c:'success'},{t:'Pending',v:n('Pending'),i:'hourglass-split',c:'warning'},{t:'Overdue',v:n('Overdue'),i:'exclamation-octagon',c:'danger'},{t:'Total Records',v:list.length,i:'cash-coin',c:'primary'}])}}
 fy.onchange=rep;if(rc)rc.onchange=rep;U.$('#repGen').onclick=rep;
 U.$('#repPrint').onclick=function(){rep();U.print(U.docs.report(rep.cur.title,rep.cur.cols,rep.cur.rows,rep.cur.sub))};
 U.$('#repPreview').onclick=function(){rep();U.modal({title:'Report Preview',size:'modal-xl',body:'<div class="doc-wrap">'+U.docs.report(rep.cur.title,rep.cur.cols,rep.cur.rows,rep.cur.sub)+'</div>',buttons:[{t:'Print report',i:'printer',fn:function(){U.print(U.docs.report(rep.cur.title,rep.cur.cols,rep.cur.rows,rep.cur.sub));return false}}]})};
 rep();
 if(U.$('#TStudents')){
  var challans=D.studentChallans||[],pending=sa?challans.filter(function(c){return c.status==='Submitted'}):[],pendingHost=U.$('#pendingStudentPayments');
  if(pendingHost){pendingHost.innerHTML=pending.length?'<div class="card border-warning mb-3"><div class="card-header d-flex justify-content-between align-items-center bg-warning-subtle"><span><i class="bi bi-bell-fill text-warning-emphasis me-2"></i>Student Payment References Awaiting Verification</span><span class="badge text-bg-warning">'+pending.length+' pending</span></div><div class="table-responsive"><table class="table table-bordered table-hover align-middle mb-0"><thead><tr><th>Roll Number</th><th>Student</th><th>College</th><th>Challan No.</th><th>Semester / Session</th><th>Amount</th><th>Bank Reference</th><th>Submitted</th><th>Action</th></tr></thead><tbody>'+pending.map(function(c){return '<tr><td>'+esc(c.roll)+'</td><td>'+esc(c.name)+'</td><td>'+esc(c.college)+'</td><td>'+esc(c.challan)+'</td><td>'+esc(c.sem+' / '+c.session)+'</td><td>'+pkr(c.amount)+'</td><td><b>'+esc(c.paymentReference)+'</b></td><td>'+esc(c.paymentSubmittedAt||'—')+'</td><td><button type="button" class="btn btn-sm btn-success" data-review-payment="'+c.id+'"><i class="bi bi-patch-check me-1"></i>Review</button></td></tr>'}).join('')+'</tbody></table></div></div>':'';
   pendingHost.addEventListener('click',function(e){var b=e.target.closest('[data-review-payment]');if(!b)return;var c=pending.filter(function(x){return String(x.id)===b.dataset.reviewPayment})[0];if(c)reviewPayment(c)})}
  var students=D.students.map(function(s){var session=D.college(s.collegeId).session||s.session,sem='Semester '+s.sem,existing=challans.filter(function(c){return c.student===s.pk&&c.sem===sem&&c.session===session})[0];return Object.assign({},s,{session:session,semLabel:sem,feeStatus:existing?existing.status:'No Challan',feeChallan:existing?existing.challan:'',choice:s.roll+' - '+s.name+' ('+s.college+')'})});
  function openStudentChallan(){if(!students.length)return U.toast('No students are available for your college.','warning');U.formModal({title:'Issue Semester Fee Challan',fields:[{k:'student',l:'Student',type:'select',o:students.map(function(s){return s.choice}),req:1},{k:'amount',l:'Overall Semester Fee (PKR)',type:'number',req:1},{k:'due_date',l:'Due Date',type:'date',req:1},{k:'bank',l:'Designated Bank',v:'University Designated Bank',req:1}],onSave:function(v){var st=students.filter(function(s){return s.choice===v.student})[0];if(!st)return U.toast('Select a valid student.','danger');if(!(Number(v.amount)>0))return U.toast('Enter a valid fee amount.','danger');if(v.due_date<TODAY)return U.toast('Due date cannot be in the past.','danger');if(st.feeChallan)return U.toast('A semester challan already exists for this student and session.','warning');return U.act('student_challan_create',{student:st.pk,amount:v.amount,due_date:v.due_date,bank:v.bank})}})}
  U.$('#addStudentChallan').onclick=openStudentChallan;
  var quickChallan=U.$('#issueStudentChallanQuick');if(quickChallan)quickChallan.onclick=function(){location.hash='#student_challans';openStudentChallan()};  U.table({el:'#TStudents',rows:students,pageSize:10,skeys:['roll','name','college','program'],cols:[{t:'Roll Number',k:'roll'},{t:'Student',k:'name'},{t:'College',k:'college'},{t:'Program',k:'program'},{t:'Semester',k:'semLabel'},{t:'Session',k:'session'},{t:'Semester Fee Challan',f:function(s){return s.feeChallan?esc(s.feeChallan):'<span class="text-muted">Not issued</span>'}},{t:'Status',k:'feeStatus',badge:1}]});
  var feeRows=challans.map(function(c){return c});
  var feeActs=[{a:'view',i:'eye',t:'View challan'}];
  if(sa)feeActs.push({a:'review',i:'patch-check',t:'Review payment',l:'Review',c:'success',dis:function(r){return ['Submitted','Unpaid','Overdue'].indexOf(r.status)<0?'Already resolved':false}});
  U.table({el:'#TStudentChallans',rows:feeRows,pageSize:12,skeys:['roll','name','college','challan','paymentReference'],cols:[{t:'Challan No.',k:'challan'},{t:'Roll Number',k:'roll'},{t:'Student',k:'name'},{t:'College',k:'college'},{t:'Semester / Session',f:function(r){return esc(r.sem+' / '+r.session)}},{t:'Amount',f:function(r){return pkr(r.amount)}},{t:'Due Date',k:'due'},{t:'Payment Reference',k:'paymentReference'},{t:'Status',k:'status',badge:1},{t:'Action',acts:feeActs}],on:{view:function(r){U.detail('Student Semester Fee Challan',[['Student',esc(r.name)],['Roll Number',esc(r.roll)],['College',esc(r.college)],['Challan',esc(r.challan)],['Fee Head',esc(r.head)],['Semester / Session',esc(r.sem+' / '+r.session)],['Amount',pkr(r.amount)],['Due Date',esc(r.due)],['Payment Reference',esc(r.paymentReference||'�')],['Status',B(r.status)],['Verification',r.verified?'Verified':'Pending']])},review:reviewPayment}});
 }
 U.tabs('records')};

P.feeSchedule=function(){
 var colName=function(id){return D.college(id).name};
 function section(x,filter,progs,scope){
  var rows=D.sched.filter(filter),T,$=function(s){return U.$('#'+x+s)};
  function eff(r){return r.updated!=='—'?r.updated:r.current}
  function find(){var c=$('College').value,p=$('Program').value,k=$('Cat').value;return rows.filter(function(r){return r.college===c&&r.ptype===p&&r.cat===k})[0]}
  function opts(sel,list,keep){var v=sel.value;sel.innerHTML=list.map(function(o){return '<option>'+esc(o)+'</option>'}).join('');if(keep&&list.indexOf(v)>-1)sel.value=v}
  function uniq(a){return a.filter(function(v,i){return a.indexOf(v)===i})}
  function syncCollege(){opts($('College'),uniq(rows.map(function(r){return r.college})),true);syncProg()}
  function syncProg(){var c=$('College').value;opts($('Program'),uniq(rows.filter(function(r){return r.college===c}).map(function(r){return r.ptype})),true);syncCat()}
  function syncCat(){var c=$('College').value,p=$('Program').value;opts($('Cat'),uniq(rows.filter(function(r){return r.college===c&&r.ptype===p}).map(function(r){return r.cat})),true);showCur()}
  function showCur(){var r=find();$('Cur').value=r?eff(r):'—';$('New').value='';$('New').min=TODAY}
  $('College').onchange=syncProg;$('Program').onchange=syncCat;$('Cat').onchange=showCur;
  function doUpdate(){var r=find(),nd=$('New').value;if(!r)return U.toast('Select a valid college, program and fee category.','warning');
   if(!nd)return U.toast('Choose the new deadline date.','warning');if(nd<TODAY)return U.toast('The new deadline cannot be in the past.','danger');if(nd===eff(r))return U.toast('The new deadline is the same as the current deadline.','warning');
   U.confirm({title:'Update fee submission deadline',type:'primary',yes:'Update deadline',message:'Change the <b>'+esc(r.cat)+'</b> deadline for <b>'+esc(r.college)+'</b> ('+esc(r.ptype)+') from <b>'+eff(r)+'</b> to <b>'+nd+'</b>?<div class="alert alert-info py-2 mt-2 mb-0 small">Only this college and program are changed. Other colleges'+(x==='b'?' and the BS / AD programs':' and the B.Ed program')+' are not affected.</div>'},function(){
    U.act('fee_deadline',{college:r.college,ptype:r.ptype,cat:r.cat,date:nd})})}
  $('Btn').onclick=doUpdate;
  T=U.table({el:'#'+x+'T',scope:scope,rows:rows,pageSize:8,skeys:['college','ptype','cat'],cols:[{t:'College',k:'college'},{t:'Program',k:'ptype'},{t:'Fee Category',k:'cat'},{t:'Current Deadline',k:'current'},{t:'Updated Deadline',k:'updated'},{t:'Status',k:'status',badge:1},{t:'Action',acts:[{a:'edit',i:'pencil-square',t:'Select for update',c:'primary'}]}],
   on:{edit:function(r){$('College').value=r.college;syncProg();$('Program').value=r.ptype;syncCat();$('Cat').value=r.cat;showCur();$('New').focus();$('New').scrollIntoView({block:'center'})}}});
  syncCollege()}
 section('s',function(r){return r.ptype!=='B.Ed'},['BS','AD'],'#sF');
 section('b',function(r){return r.ptype==='B.Ed'},['B.Ed'],'#bF')};
})();
