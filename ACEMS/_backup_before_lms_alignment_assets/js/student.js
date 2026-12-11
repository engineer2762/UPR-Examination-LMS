/* Student Portal: course registration, courses, marks, results, DMC, roll number slip, fee record and transcript.
   Student portal. Data comes from the backend (/api/bootstrap/) for the logged-in student only.
   Real authorization (a student sees only their own record) must be enforced by the Django backend. */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,TODAY=D.today,DEMO='.';
function pkr(n){return 'PKR '+Number(n).toLocaleString('en-US')}
function sget(k){try{return sessionStorage.getItem(k)}catch(e){return null}}
function sset(k,v){try{sessionStorage.setItem(k,v)}catch(e){}}
function pct(x){return x==null?'\u2014':(x%1===0?x:x.toFixed(1))+'%'}

/* ---------- logged-in student (from the backend session; scope = this student only) ---------- */
var sIdx=0,S=D.students[0];
P.sPassword=function(){var f=U.$('#pwForm');f.onsubmit=function(e){e.preventDefault();var o=U.$('#pwOld').value,n=U.$('#pwNew').value,n2=U.$('#pwNew2').value,err=U.$('#pwErr');err.textContent='';
  if(!o||!n||!n2){err.textContent='Fill in all password fields.';return}
  if(n!==n2){err.textContent='New passwords do not match.';return}
  var r=U.post('/api/password/',{current:o,new:n,confirm:n2});
  if(!r.data.ok){err.textContent=(r.data.errors||[r.data.error||'The password could not be changed.']).join(' ');return}
  f.reset();U.toast('Password changed successfully.')}};
if(!S){['sDashboard','sRegistration','sCourses','sMarks','sResults','sDMC','sSlip','sFees','sTranscript','sProfile'].forEach(function(k){P[k]=function(){var m=U.$('.upr-main');if(m)m.insertAdjacentHTML('beforeend','<div class="alert alert-warning mt-3">No academic profile is linked to this student account. Please contact your college administrator.</div>')}});return}
D.ME.student=sIdx;
var RES=D.resultOf(S),REC=D.record(S),DMCROW=D.dmc[sIdx],TRROW=D.transcripts[sIdx];
function courses(){return D.coursesOf(S)}
function mine(){return D.enrolledOf(S)}

/* ---------- marks (sessionals, quizzes, assignments, practical) - shown only when submitted / permitted ---------- */
function mtypes(c){return c.type==='Practical'?[['Practical',30],['Assignment',10]]:[['Quiz',10],['Assignment',10],['Sessional',20]]}
function marksOf(c){var m=(D.marksMine||{})[c.code]||{pub:false,items:mtypes(c).map(function(t){return {type:t[0],total:t[1],obt:null}})},tt=0,to=0;m.items.forEach(function(i){tt+=i.total;if(i.obt!=null)to+=i.obt});return {c:c,pub:m.pub,items:m.items,total:tt,obt:m.pub?to:null}}

/* ---------- result / documents availability ---------- */
function resultInfo(){var rel=RES.nstate==='Final Notified'&&!RES.mism,why='';
  if(!rel)why=RES.mism?'Your result is under verification by the university.':(RES.nstate==='Provisional'?'Only a provisional notification exists. The final result has not been released by the university yet.':'Your result has not been notified by the university yet.');
  return {released:rel,why:why}}
function dmcInfo(){var ri=resultInfo(),ok=ri.released&&(DMCROW.status==='Printed'||DMCROW.status==='Issued'),why='';
  if(!ri.released)why=ri.why;else if(!ok)why='Your DMC has not been issued by the university yet (current status: '+DMCROW.status+').';
  return {ok:ok,why:why,label:DMCROW.label}}
function trInfo(){var ri=resultInfo(),st=RES.dmc,ok=ri.released&&(st==='Passed'||st==='Promoted'||st==='Failed-Passed'),why='';
  if(!ri.released)why=ri.why;else if(!ok)why='A transcript is issued only after a Passed / Promoted result. Your current result status is '+st+'.';
  return {ok:ok,why:why,label:TRROW.issue}}

/* ---------- fee record (student level, fictional) ---------- */
var FEES=D.myFees||[];
function feeSum(){var t=0,p=0,d=0,o=0;FEES.forEach(function(f){if(f.status==='Waived')return;t+=f.amount;if(f.status==='Paid')p+=f.amount;else{d+=f.amount;if(f.status==='Overdue')o++}});return {total:t,paid:p,dues:d,overdue:o}}
function slipInfo(){return S.slip}

/* ---------- document helpers: preview / print / direct PDF download ---------- */
var DOCS={
 dmc:{title:'Detailed Marks Certificate',html:function(o){return U.docs.dmc(S,{label:o.label,ls:1.3})},pdf:function(o){return U.pdf.dmc(S,o.label)},file:function(){return 'DMC_'+S.roll+'.pdf'}},
 transcript:{title:'Academic Transcript',html:function(o){return U.docs.transcript(S,{label:o.label,ls:1.35})},pdf:function(o){return U.pdf.transcript(S,o.label)},file:function(){return 'Transcript_'+S.roll+'.pdf'}},
 slip:{title:'Roll Number Slip',html:function(o){return U.docs.slip(S,{exam:o.exam})},pdf:function(o){return U.pdf.slip(S,o.exam)},file:function(){return 'RollNumberSlip_'+S.roll+'.pdf'}}};
function dl(kind,o){try{U.pdf.save(DOCS[kind].pdf(o||{}),DOCS[kind].file());U.toast(DOCS[kind].title+' PDF downloaded.')}
  catch(e){U.toast('PDF could not be created. Use Print and choose \u201CSave as PDF\u201D.','danger')}}
function pr(kind,o){U.print(DOCS[kind].html(o||{}))}
function view(kind,o){o=o||{};U.modal({title:DOCS[kind].title+' \u2014 '+esc(S.roll),size:'modal-xl',body:'<div class="doc-wrap">'+DOCS[kind].html(o)+'</div>',
  buttons:[{t:'Download PDF',i:'file-earmark-pdf',c:'secondary',fn:function(){dl(kind,o);return false}},{t:'Print',i:'printer',fn:function(){pr(kind,o);return false}}]})}
function docActions(kind,o,ok){return '<button class="btn btn-sm btn-outline-primary me-1 mb-1" data-doc="view" data-kind="'+kind+'"'+(ok?'':' disabled')+'><i class="bi bi-eye me-1"></i>Preview</button>'+
  '<button class="btn btn-sm btn-outline-secondary me-1 mb-1" data-doc="pdf" data-kind="'+kind+'"'+(ok?'':' disabled')+'><i class="bi bi-file-earmark-pdf me-1"></i>Download PDF</button>'+
  '<button class="btn btn-sm btn-outline-secondary mb-1" data-doc="print" data-kind="'+kind+'"'+(ok?'':' disabled')+'><i class="bi bi-printer me-1"></i>Print</button>'}
function bindDocs(host,optFn){host.addEventListener('click',function(e){var b=e.target.closest('[data-doc]');if(!b||b.disabled)return;var k=b.dataset.kind,o=optFn(k);
  if(b.dataset.doc==='view')view(k,o);else if(b.dataset.doc==='pdf')dl(k,o);else pr(k,o)})}
function stateBox(ok,okTxt,why,icon){return ok?'<div class="alert alert-success py-2"><i class="bi bi-'+(icon||'check-circle')+' me-2"></i>'+okTxt+'</div>':'<div class="alert alert-warning py-2"><i class="bi bi-hourglass-split me-2"></i>'+esc(why)+'</div>'}
function kvTable(pairs){return '<table class="table table-bordered mb-0"><tbody>'+pairs.map(function(p){return '<tr><th class="bg-light" style="width:34%">'+p[0]+'</th><td>'+p[1]+'</td></tr>'}).join('')+'</tbody></table>'}
function semLine(){return 'Semester '+S.sem+' \u00B7 '+S.session}

/* ---------- Dashboard ---------- */
var ANN=[
 {d:'2026-11-24',t:'Final Term Examination 2026 schedule',x:'The date sheet for the Final Term Examination 2026 will be shared through your college. Roll number slips are issued only to registered students with cleared examination fee.',i:'calendar-event',c:'primary'},
 {d:'2026-11-20',t:'Fee submission reminder',x:'Please submit pending semester fee challans before the due date to avoid late fee penalties.',i:'cash-coin',c:'warning'},
 {d:'2026-11-18',t:'Sessional marks',x:'Sessional marks become visible in the portal after your course teacher submits them and the college permits them.',i:'pencil-square',c:'info'},
 {d:'2026-11-05',t:'Results and DMC',x:'Results, DMCs and transcripts appear here only after the university releases or issues them.',i:'award',c:'success'}];
P.sDashboard=function(){var fs=feeSum(),ri=resultInfo(),dm=dmcInfo(),tr=trInfo(),sl=slipInfo(),cs=mine();
 var hero=U.$('#profileHero');
 if(hero){hero.innerHTML='<div class="card mb-3"><div class="card-body"><div class="row g-3 align-items-center"><div class="col-lg-6" id="heroPhoto"></div><div class="col-lg-6"><div class="h5 mb-1">Welcome, '+esc(S.name)+'</div><div class="text-muted">Roll No. <b>'+esc(S.roll)+'</b> &middot; '+esc(S.program)+' &middot; Semester '+esc(S.sem)+'</div><div class="small text-muted">'+esc(S.college)+'</div><div id="heroPhotoWarn" class="alert alert-warning py-2 mt-2 mb-0 small"'+(S.photo?' hidden':'')+'><i class="bi bi-exclamation-triangle me-1"></i>No photo on file. Please upload one: it is printed on your roll number slip and transcript.</div></div></div></div></div>';
  U.photoCard(U.$('#heroPhoto'),{size:96,onChange:function(url){var w=U.$('#heroPhotoWarn');if(w)w.hidden=!!url}})}
 var docsAvail=[dm.ok,tr.ok,sl.ok].filter(Boolean).length;
 U.html('#cards',U.cards([
  {t:'Current Semester',v:'Semester '+S.sem,i:'calendar3',c:'primary'},
  {t:'Enrolled Courses',v:cs.length,i:'book',c:'info',h:'courses.html'},
  {t:'Result Status',v:ri.released?RES.notif:'Not Released',i:'award',c:ri.released?'success':'warning',h:'results.html'},
  {t:'GPA / CGPA',v:ri.released?((REC.gpa==null?'—':REC.gpa)+' / '+(REC.cgpa==null?'—':REC.cgpa)):'—',i:'graph-up',c:'primary',h:'results.html'},
  {t:'Fee Dues',v:pkr(fs.dues),i:'cash-coin',c:fs.dues?'danger':'success',h:'fee_record.html'},
  {t:'Documents Available',v:docsAvail+' / 3',i:'file-earmark-check',c:docsAvail?'success':'secondary'}]));
 var al='';
 if(fs.dues)al+='<div class="alert alert-warning py-2"><i class="bi bi-cash-coin me-2"></i>You have unpaid fee of <b>'+pkr(fs.dues)+'</b>'+(fs.overdue?' ('+fs.overdue+' overdue)':'')+'. <a href="fee_record.html">View fee record</a></div>';
 if(S.regStatus!=='Registered')al+='<div class="alert alert-warning py-2"><i class="bi bi-person-exclamation me-2"></i>Your registration status is <b>'+esc(S.regStatus)+'</b>. Please complete course registration.</div>';
 U.html('#alerts',al);
 U.html('#ann','<ul class="list-group list-group-flush">'+ANN.map(function(a){return '<li class="list-group-item px-0"><div class="d-flex gap-2"><span class="stat-ico c-'+a.c+' ann-ico"><i class="bi bi-'+a.i+'"></i></span><div><div class="fw-semibold">'+esc(a.t)+'</div><div class="small text-muted">'+a.d+'</div><div class="small">'+esc(a.x)+'</div></div></div></li>'}).join('')+'</ul>');
 var drows=[['Result',ri.released,ri.released?'Released ('+RES.notif+')':ri.why,'results.html'],['DMC',dm.ok,dm.ok?'Issued — available to view / download':dm.why,'dmc.html'],['Roll Number Slip',sl.ok,sl.ok?'Issued for '+sl.exam:sl.why,'roll_number_slip.html'],['Transcript',tr.ok,tr.ok?'Available to view / download':tr.why,'transcript.html']];
 U.html('#docs','<div class="table-responsive"><table class="table table-bordered align-middle mb-0"><thead><tr><th>Document</th><th>Status</th><th>Details</th><th></th></tr></thead><tbody>'+drows.map(function(r){return '<tr><td>'+r[0]+'</td><td>'+B(r[1]?'Available':'Not Available')+'</td><td class="small">'+esc(r[2])+'</td><td><a class="btn btn-sm btn-outline-primary" href="'+r[3]+'">Open</a></td></tr>'}).join('')+'</tbody></table></div>');
 U.html('#quick',U.quick([['My Courses','book','courses.html'],['Course Registration','journal-plus','registration.html'],['Marks','pencil-square','marks.html'],['Results','award','results.html'],['DMC','file-earmark-text','dmc.html'],['Roll Number Slip','card-text','roll_number_slip.html'],['Fee Record','cash-coin','fee_record.html'],['Transcript','file-earmark-ruled','transcript.html']]))};

/* ---------- Course Registration ---------- */
P.sRegistration=function(){
 var host=U.$('#courseChoices');
 var list=courses();
 var unresolved=D.myPenaltyBlock?[1]:[];
 U.$('#penaltyNotice').innerHTML=unresolved.length
   ?'<div class="alert alert-warning">Registration is on hold until the imposed penalty is verified as compliant by the Controller of Examinations.</div>'
   :'<div class="alert alert-success">No unresolved penalty verification is recorded for your account.</div>';
 U.$('#studentName').value=S.name;U.$('#fatherName').value=S.father;U.$('#regNo').value=S.reg;
 U.$('#rollNo').value=S.roll;U.$('#collegeName').value=S.college;
 U.$('#programName').value=S.program;U.$('#disciplineName').value=S.disc;
 U.$('#semesterName').value='Semester '+S.sem;U.$('#sessionName').value=S.session;
 host.innerHTML=list.map(function(c){return '<label class="list-group-item d-flex align-items-start gap-2"><input class="form-check-input mt-1" type="checkbox" value="'+c.id+'"'+((S.enrolled||[]).indexOf(c.id)>-1?' checked disabled':'')+'><span><b>'+esc(c.code)+' — '+esc(c.title)+'</b><small class="d-block text-muted">'+esc(c.type)+' · '+c.cr+' credit hours</small></span></label>'}).join('');
 U.$('#regForm').onsubmit=function(e){e.preventDefault();
   var selected=Array.prototype.slice.call(host.querySelectorAll('input:checked:not(:disabled)')).map(function(x){return x.value});
   var required=['#studentName','#fatherName','#regNo','#rollNo','#collegeName','#programName','#disciplineName','#semesterName','#sessionName'];
   if(required.some(function(id){return !U.$(id).value.trim()})){U.toast('Complete all required student and academic information before registration.','warning');return}
   if(!U.$('#confirmDetails').checked){U.toast('Please confirm that the displayed student and academic details are correct.','warning');return}
   if(!selected.length){U.toast('Select at least one course before submitting registration.','warning');return}
   if(unresolved.length){U.toast('Registration blocked: resolve the pending penalty compliance verification first.','danger');return}
   U.confirm({title:'Submit course registration',message:'Submit registration for '+selected.length+' course(s)? All required registration details must be complete.',yes:'Submit Registration',type:'primary'},function(){
     U.act('register',{offerings:selected.map(Number),confirm:true})
   });
 };
};

/* ---------- My Courses ---------- */
P.sCourses=function(){
 var rows=mine().map(function(c){var m=marksOf(c);return {code:c.code,title:c.title,type:c.type,cr:c.cr,teacher:c.teacherName||'Unassigned',sem:c.sem,marks:m.pub?'Published':'Not Published'}});
 U.fill('#fType',U.uniq(rows,'type'),'All');
 U.table({el:'#T1',scope:'#F1',rows:rows,skeys:['code','title','teacher'],cols:[{sr:1,t:'Sr. No.'},{t:'Course Code',k:'code'},{t:'Course Title',k:'title'},{t:'Type',k:'type'},{t:'Credit Hours',k:'cr'},{t:'Teacher',k:'teacher'},{t:'Marks',k:'marks',badge:1},
  {t:'Action',f:function(r){return '<a class="btn btn-sm btn-outline-success" href="marks.html#'+r.code+'" title="Marks"><i class="bi bi-pencil-square"></i></a>'}}]});
 U.$('#semInfo').textContent=semLine()+' · '+mine().length+' course(s)'};

/* ---------- Marks ---------- */
P.sMarks=function(){var host=U.$('#marksList'),list=mine().map(marksOf);
 if(!list.length){host.innerHTML='<div class="alert alert-info">No courses found for your current semester.</div>';return}
 host.innerHTML=list.map(function(m){var c=m.c;
  return '<div class="card mb-3" id="'+c.code+'"><div class="card-header d-flex flex-wrap justify-content-between align-items-center gap-2"><span><i class="bi bi-book"></i>'+esc(c.code+' \u2014 '+c.title)+' <small class="text-muted">('+c.type+', '+c.cr+' CH)</small></span>'+B(m.pub?'Published':'Not Published')+'</div><div class="card-body">'+
   (m.pub?'<div class="table-responsive"><table class="table table-bordered align-middle mb-2"><thead><tr><th>Assessment</th><th>Total Marks</th><th>Obtained Marks</th><th>Percentage</th></tr></thead><tbody>'+
    m.items.map(function(i){return '<tr><td>'+i.type+'</td><td>'+i.total+'</td><td>'+i.obt+'</td><td>'+pct(Math.round(i.obt*1000/i.total)/10)+'</td></tr>'}).join('')+
    '<tr class="fw-bold table-light"><td>Total</td><td>'+m.total+'</td><td>'+m.obt+'</td><td>'+pct(Math.round(m.obt*1000/m.total)/10)+'</td></tr></tbody></table></div><div class="perm-note">Marks are final once submitted by your teacher. Contact your college for any correction.</div>'
   :'<div class="alert alert-secondary mb-0"><i class="bi bi-eye-slash me-2"></i>Marks for this course are not published yet. They appear here after your teacher submits them and the college permits viewing.</div>')+'</div></div>'}).join('');
 if(location.hash){var t=document.getElementById(location.hash.slice(1));t&&t.scrollIntoView()}};

/* ---------- Results ---------- */
P.sResults=function(){var ri=resultInfo(),box=U.$('#resBox');
 if(!ri.released){box.innerHTML='<div class="alert alert-warning mb-0"><i class="bi bi-hourglass-split me-2"></i><b>Result not released.</b> '+esc(ri.why)+' Marks, GPA and CGPA appear here once the university releases your result.</div>';return}
 var m3=REC.thesis,tt=0,ob=0,cr=0;REC.courses.forEach(function(c){cr+=c.cr;if(c.total!=null){tt+=c.total;ob+=c.obt}});
 box.innerHTML=U.cards([{t:'Result Status',v:RES.notif,i:'award',c:RES.notif==='Failed'||RES.notif==='Incomplete'?'danger':'success'},{t:'Semester GPA',v:m3?'Satisfactory':REC.gpa,i:'graph-up',c:'primary'},{t:'CGPA',v:m3?'Satisfactory':REC.cgpa,i:'bar-chart',c:'info'},{t:'Credit Hours',v:cr,i:'journal-text',c:'primary'}])+
  '<div class="card mb-3"><div class="card-header"><i class="bi bi-award"></i>Semester '+S.sem+' Result \u2014 '+esc(S.session)+'</div><div class="card-body"><div class="table-responsive"><table class="table table-bordered align-middle mb-2"><thead><tr><th>Sr.</th><th>Course Code</th><th>Course Title</th><th>Credit Hours</th><th>Total Marks</th><th>Obtained Marks</th><th>Grade</th></tr></thead><tbody>'+
  REC.courses.map(function(c,i){return '<tr><td>'+(i+1)+'</td><td>'+c.code+'</td><td>'+esc(c.title)+'</td><td>'+c.cr+'</td><td>'+(c.total==null?'\u2014':c.total)+'</td><td>'+(c.obt==null?'\u2014':c.obt)+'</td><td>'+c.grade+'</td></tr>'}).join('')+
  '<tr class="fw-bold table-light"><td colspan="3">Total</td><td>'+cr+'</td><td>'+(tt||'\u2014')+'</td><td>'+(tt?ob:'\u2014')+'</td><td></td></tr></tbody></table></div>'+
  '<p class="mb-0"><b>Result:</b> '+B(RES.notif)+' &nbsp; <b>GPA:</b> '+(m3?'Satisfactory':REC.gpa)+' &nbsp; <b>CGPA:</b> '+(m3?'Satisfactory':REC.cgpa)+'</p></div></div><p class="perm-note">Result released by the University (Controller of Examinations). Sample data only.</p>'};

/* ---------- DMC ---------- */
P.sDMC=function(){var di=dmcInfo(),host=U.$('#dmcBox');
 host.innerHTML=stateBox(di.ok,'Your DMC is issued and available for preview, download and print.',di.why,'file-earmark-check')+
  '<div class="table-responsive"><table class="table table-bordered align-middle mb-0"><thead><tr><th>Document</th><th>Semester</th><th>Session</th><th>Result</th><th>Issue Type</th><th>Status</th><th>Action</th></tr></thead><tbody><tr><td>Detailed Marks Certificate</td><td>Semester '+S.sem+'</td><td>'+esc(S.session)+'</td><td>'+(resultInfo().released?B(RES.notif):'<span class="text-muted">\u2014</span>')+'</td><td>'+esc(DMCROW.label)+'</td><td>'+B(di.ok?'Available':'Not Available')+'</td><td>'+docActions('dmc',null,di.ok)+'</td></tr></tbody></table></div>'+
  '<p class="perm-note mt-2 mb-0">The DMC appears only after the university releases your result and issues the DMC. Choose \u201CDownload PDF\u201D to save it directly as a PDF file.</p>';
 bindDocs(host,function(){return {label:DMCROW.label}})};

/* ---------- Roll Number Slip ---------- */
P.sSlip=function(){var si=slipInfo(),host=U.$('#slipBox');
 host.innerHTML=stateBox(si.ok,'Your roll number slip for <b>'+esc(si.exam)+'</b> is issued.',si.why,'card-text')+
  '<div class="table-responsive"><table class="table table-bordered align-middle mb-3"><thead><tr><th>Examination</th><th>Roll Number</th><th>Semester</th><th>Status</th><th>Action</th></tr></thead><tbody><tr><td>'+esc(si.exam)+'</td><td>'+esc(S.roll)+'</td><td>Semester '+S.sem+'</td><td>'+B(si.ok?'Issued':'Not Issued')+'</td><td>'+docActions('slip',null,si.ok)+'</td></tr></tbody></table></div>'+
  '<div class="policy-box mb-0">Roll number slips are issued after the overall semester fee is verified and course registration is confirmed. Carry the slip to every paper and follow the subject-wise exam dates and times.</div>';
 bindDocs(host,function(){return {exam:si.exam}})};

/* ---------- Fee Record ---------- */
function challanHtml(f){return '<div class="doc"><div class="doc-inner"><div class="doc-head"><div class="doc-logo">University<br>Logo</div><div class="doc-uni"><div class="doc-uni-name">University of Poonch Rawalakot</div><div class="doc-sub">Fee Challan (Student Copy)</div></div><div class="doc-logo-sp"></div></div>'+
  '<div class="doc-title">Fee Challan</div><table class="doc-kv"><tbody>'+[['Challan No.',f.challan],['Status',f.status],['Student Name',S.name],['Father Name',S.father],['Roll Number',S.roll],['Registration No.',S.reg],['College',S.college],['Program',S.program],['Fee Head',f.head],['Semester / Session',f.sem+' / '+f.session],['Amount',pkr(f.amount)],['Due Date',f.due],['Paid Date',f.paid],['Bank',f.bank]].reduce(function(a,p,i,arr){if(i%2===0)a.push('<tr><th>'+p[0]+'</th><td>'+esc(p[1])+'</td>'+(arr[i+1]?'<th>'+arr[i+1][0]+'</th><td>'+esc(arr[i+1][1])+'</td>':'<td colspan="2"></td>')+'</tr>');return a},[]).join('')+'</tbody></table>'+
  '<div class="doc-note">Use the listed bank details to pay this challan, then submit your payment reference for verification.</div></div></div>'}
P.sFees=function(){
 var fs=feeSum(),host=U.$('#feeActions');
 U.html('#cards',U.cards([{t:'Total Charged',v:pkr(fs.total),i:'receipt',c:'primary'},{t:'Paid',v:pkr(fs.paid),i:'check-circle',c:'success'},{t:'Dues',v:pkr(fs.dues),i:'cash-coin',c:fs.dues?'danger':'success'},{t:'Overdue Challans',v:fs.overdue,i:'exclamation-octagon',c:fs.overdue?'danger':'success'}]));
 function submitReference(f){U.formModal({title:'Submit Bank Payment Reference',fields:[{k:'reference',l:'Bank receipt / payment reference number',w:12,req:1}],save:'Submit for verification',onSave:function(v){var ref=v.reference.trim();if(ref.length<4||ref.length>100){U.toast('Enter a reference between 4 and 100 characters.','warning');return false}return U.act('challan_submit_payment',{id:f.id,reference:ref})}})}
 if(host){
  var open=FEES.filter(function(f){return f.status==='Unpaid'||f.status==='Overdue'}),pending=FEES.filter(function(f){return f.status==='Submitted'});
  host.innerHTML=open.map(function(f){return '<div class="alert alert-warning d-flex flex-wrap justify-content-between align-items-center gap-2"><div><strong>'+esc(f.head)+' challan '+esc(f.challan)+'</strong><div class="small">'+esc(f.sem+' / '+f.session)+' · '+pkr(f.amount)+' · Due '+esc(f.due)+'</div></div><button type="button" class="btn btn-primary" data-fee-pay="'+f.id+'"><i class="bi bi-send me-1"></i>Submit Payment Reference</button></div>'}).join('')+
   pending.map(function(f){return '<div class="alert alert-info py-2"><i class="bi bi-hourglass-split me-2"></i>Reference <b>'+esc(f.paymentReference||'submitted')+'</b> for challan '+esc(f.challan)+' is awaiting Controller verification.</div>'}).join('')+
   (!FEES.length?'<div class="alert alert-secondary py-2">No semester fee challans have been issued to your account yet.</div>':'');
  host.addEventListener('click',function(e){var b=e.target.closest('[data-fee-pay]');if(!b)return;var f=FEES.filter(function(x){return String(x.id)===b.dataset.feePay})[0];if(f)submitReference(f)})
 }
 U.table({el:'#T1',scope:'#F1',rows:FEES,pageSize:10,skeys:['challan','head','sem','status'],cols:[{sr:1,t:'Sr. No.'},{t:'Challan No.',k:'challan'},{t:'Fee Head',k:'head'},{t:'Semester',k:'sem'},{t:'Amount',k:'amount',f:function(r){return pkr(r.amount)}},{t:'Due Date',k:'due'},{t:'Paid Date',k:'paid'},{t:'Payment Reference',k:'paymentReference'},{t:'Status',k:'status',badge:1},
  {t:'Action',acts:[{a:'view',i:'eye',t:'View challan information'},{a:'pay',i:'send',t:'Submit payment reference',l:'Submit Reference',c:'primary',dis:function(r){return ['Unpaid','Overdue'].indexOf(r.status)<0?'Payment reference is not requested for this status':false}}]}],
  on:{view:function(f){U.modal({title:'Fee Challan — '+esc(f.challan),body:kvTable([['Student',esc(S.name)],['Roll Number',esc(S.roll)],['Fee Head',esc(f.head)],['Semester / Session',esc(f.sem+' / '+f.session)],['Amount',pkr(f.amount)],['Due Date',esc(f.due)],['Paid Date',esc(f.paid||'—')],['Bank',esc(f.bank)],['Payment Reference',esc(f.paymentReference||'—')],['Payment Submitted',esc(f.paymentSubmittedAt||'—')],['Status',B(f.status)]])+(f.status==='Submitted'?'<div class="alert alert-info py-2 mt-3 mb-0 small">Payment reference submitted. Awaiting Controller verification.</div>':(f.status==='Unpaid'||f.status==='Overdue'?'<div class="alert alert-warning py-2 mt-3 mb-0 small">Pay this overall semester fee challan, then submit the bank receipt reference for verification.</div>':'')),buttons:[{t:'Print challan',i:'printer',fn:function(){U.print(challanHtml(f));return false}}]})},pay:submitReference}});
};/* ---------- Transcript ---------- */
function reqs(){return (D.myRequests||[]).slice()}
P.sTranscript=function(){var ti=trInfo(),host=U.$('#trBox'),R=reqs(),T2;
 function draw(){host.innerHTML=stateBox(ti.ok,'Your transcript is available for preview, download and print.',ti.why,'file-earmark-check')+
   '<div class="table-responsive"><table class="table table-bordered align-middle mb-3"><thead><tr><th>Document</th><th>Program</th><th>Up to Semester</th><th>CGPA</th><th>Issue Type</th><th>Status</th><th>Action</th></tr></thead><tbody><tr><td>Academic Transcript</td><td>'+esc(S.program)+'</td><td>Semester '+S.sem+'</td><td>'+(ti.ok?(REC.thesis?'Satisfactory':REC.cgpa):'\u2014')+'</td><td>'+esc(TRROW.issue)+'</td><td>'+B(ti.ok?'Available':'Not Available')+'</td><td>'+docActions('transcript',null,ti.ok)+'</td></tr></tbody></table></div>'+
   '<button class="btn btn-primary" id="reqBtn"><i class="bi bi-send me-1"></i>'+(ti.ok?'Request Another Copy':'Request Transcript')+'</button> <span class="perm-note ms-1">'+(ti.ok?'Need a duplicate or an additional copy? Submit a request.':'Submit a request and the university will process it once your result is finalised.')+'</span>';
  U.$('#reqBtn').onclick=openReq}
 function openReq(){U.formModal({title:'Transcript Request',fields:[{k:'type',l:'Request type',type:'select',o:ti.ok?['Duplicate','Revised']:['Original'],w:6},{k:'copies',l:'Number of copies',type:'select',o:['1','2','3'],w:6},{k:'purpose',l:'Purpose',type:'select',o:['Higher Studies','Employment','Visa / Immigration','Personal Record'],w:12},{k:'remarks',l:'Remarks',type:'textarea',w:12}],save:'Submit request',
   onSave:function(v){return U.act('transcript_request',{type:v.type,copies:v.copies,purpose:v.purpose,remarks:v.remarks})}})}
 draw();bindDocs(host,function(){return {label:TRROW.issue}});
 T2=U.table({el:'#T2',rows:R,pageSize:8,cols:[{t:'Request No.',k:'no'},{t:'Date',k:'date'},{t:'Type',k:'type'},{t:'Copies',k:'copies'},{t:'Purpose',k:'purpose'},{t:'Status',k:'status',badge:1}]})};


/* ---------- Profile (read-only) ---------- */
P.sProfile=function(){U.html('#profileBox',kvTable([['Student Name',esc(S.name)],['Father Name',esc(S.father)],['Roll Number',esc(S.roll)],['Registration Number',esc(S.reg)],['Email',esc(S.email||'—')],['College',esc(S.college)],['Program',esc(S.program)],['Discipline',esc(S.disc)],['Current Semester','Semester '+S.sem],['Session',esc(S.session)],['Registration Status',B(S.regStatus==='Registered'?'Registered':'Pending')],['Status',B(S.status)]]));
 var box=U.$('#profileBox');if(box){var h=document.createElement('div');h.className='mb-4 pb-3 border-bottom';box.insertBefore(h,box.firstChild);U.photoCard(h,{size:110})}};
})();
