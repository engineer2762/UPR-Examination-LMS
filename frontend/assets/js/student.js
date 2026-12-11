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
  '<p class="mb-0"><b>Result:</b> '+B(RES.notif)+' &nbsp; <b>GPA:</b> '+(m3?'Satisfactory':REC.gpa)+' &nbsp; <b>CGPA:</b> '+(m3?'Satisfactory':REC.cgpa)+(REC.standing?' &nbsp; <b>Academic Standing:</b> '+esc(REC.standing)+(REC.standing==='Good Standing'?'':' <span class="text-muted small">(required CGPA '+REC.requiredCgpa+')</span>'):'')+'</p></div></div><p class="perm-note">Result released by the University (Controller of Examinations). Sample data only.</p>'};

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
/* CHALLAN-V2 START (university style 4-copy fee challan) */
var CHALLAN_CFG={bankShort:'HBL',bank:'Habib Bank Limited',accountTitle:'Student Fee',accountNo:'00427992080603',lateFeePercent:5,
 note:'You can utilize 1 Bill challan number to make the fee payment through any other net banking app, such as UBL, Meezan, ABL, and so on.'};
var C128='11011001100,11001101100,11001100110,10010011000,10010001100,10001001100,10011001000,10011000100,10001100100,11001001000,11001000100,11000100100,10110011100,10011011100,10011001110,10111001100,10011101100,10011100110,11001110010,11001011100,11001001110,11011100100,11001110100,11101101110,11101001100,11100101100,11100100110,11101100100,11100110100,11100110010,11011011000,11011000110,11000110110,10100011000,10001011000,10001000110,10110001000,10001101000,10001100010,11010001000,11000101000,11000100010,10110111000,10110001110,10001101110,10111011000,10111000110,10001110110,11101110110,11010001110,11000101110,11011101000,11011100010,11011101110,11101011000,11101000110,11100010110,11101101000,11101100010,11100011010,11101111010,11001000010,11110001010,10100110000,10100001100,10010110000,10010000110,10000101100,10000100110,10110010000,10110000100,10011010000,10011000010,10000110100,10000110010,11000010010,11001010000,11110111010,11000010100,10001111010,10100111100,10010111100,10010011110,10111100100,10011110100,10011110010,11110100100,11110010100,11110010010,11011011110,11011110110,11110110110,10101111000,10100011110,10001011110,10111101000,10111100010,11110101000,11110100010,10111011110,10111101110,11101011110,11110101110,11010000100,11010010000,11010011100'.split(',');
function code128Svg(text,h){var s=String(text||'0').replace(/[^\x20-\x7e]/g,'?'),vals=[104],sum=104,i,bits='';
 for(i=0;i<s.length;i++){var v=s.charCodeAt(i)-32;vals.push(v);sum+=v*(i+1)}
 vals.push(sum%103);vals.forEach(function(v){bits+=C128[v]});bits+='1100011101011';
 var rects='',x=10,run=0;for(i=0;i<=bits.length;i++){if(bits.charAt(i)==='1'){run++}else{if(run){rects+='<rect x="'+(x+i-run)+'" y="0" width="'+run+'" height="'+(h||40)+'"/>';run=0}}}
 return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+(bits.length+20)+' '+(h||40)+'" preserveAspectRatio="none" class="chl-bar" fill="#000">'+rects+'</svg>'}
var W1=['','One','Two','Three','Four','Five','Six','Seven','Eight','Nine','Ten','Eleven','Twelve','Thirteen','Fourteen','Fifteen','Sixteen','Seventeen','Eighteen','Nineteen'],
    W10=['','','Twenty','Thirty','Forty','Fifty','Sixty','Seventy','Eighty','Ninety'],
    ORD=['','First','Second','Third','Fourth','Fifth','Sixth','Seventh','Eighth','Ninth','Tenth','Eleventh','Twelfth'];
function words99(n){return n<20?W1[n]:W10[Math.floor(n/10)]+(n%10?'-'+W1[n%10]:'')}
function words999(n){var h=Math.floor(n/100),r=n%100,o=[];if(h)o.push(W1[h]+' Hundred');if(r)o.push(words99(r));return o.join(' ')}
function amountWords(n){n=Math.round(Number(n)||0);if(!n)return 'Zero';var parts=[],m=Math.floor(n/1000000),t=Math.floor(n/1000)%1000,r=n%1000;
 if(m)parts.push(words999(m)+' Million');if(t)parts.push(words999(t)+' Thousand');if(r)parts.push(words999(r));return parts.join(', ')}
function longDate(iso){var m=/^(\d{4})-(\d{2})-(\d{2})/.exec(iso||'');if(!m)return iso||'\u2014';
 return ['January','February','March','April','May','June','July','August','September','October','November','December'][+m[2]-1]+' '+(+m[3])+', '+m[1]}
function challanCopy(f,idx,label){var cfg=CHALLAN_CFG,generic=/^(sample|university designated)/i.test(f.bank||''),bank=(!f.bank||generic)?cfg.bank:f.bank,
 semNo=(/\d+/.exec(f.sem||'')||[S.sem])[0],semTxt=(ORD[+semNo]||('Semester '+semNo))+(f.session?' <span class="chl-sm">('+esc(f.session)+')</span>':''),
 total=Number(f.amount)||0,after=total+Math.round(total*cfg.lateFeePercent/100),serial=f.id||f.challan,
 rows=[['Name:',S.name],['Father\u2019s Name:',S.father],['Program:',S.program],['Session:',S.session],['Semester:',semTxt,1],['Roll No:','<b>'+esc(S.roll)+'</b>',1],['Bank:',bank],['Account Title:',cfg.accountTitle],['Account No:',cfg.accountNo]];
 return '<div class="chl-copy"><div class="chl-head"><img class="chl-logo" src="'+U.root+'assets/images/university_logo.png" alt=""><div class="chl-uni">UNIVERSITY OF<br>POONCH<br>RAWALAKOT.</div></div>'+
 code128Svg(f.challan,40)+
 '<div class="chl-ids"><div>Challan. # '+esc(serial)+'</div><div>Student Id: '+esc(S.roll)+'</div><div>1 Bill Challan #</div><div>'+esc(f.challan)+'</div></div>'+
 '<div class="chl-note">'+esc(cfg.note)+'</div><div class="chl-label">'+idx+'. '+esc(label)+'</div>'+
 '<table class="chl-t"><tbody>'+rows.map(function(r){return '<tr><td class="chl-k">'+esc(r[0])+'</td><td>'+(r[2]?r[1]:esc(r[1]))+'</td></tr>'}).join('')+'</tbody></table>'+
 '<table class="chl-amt"><tr><td class="chl-k">Total Amount:</td><td class="chl-n">'+total+'</td></tr><tr><td colspan="2" class="chl-w">('+esc(amountWords(total))+')</td></tr></table>'+
 '<table class="chl-amt chl-after"><tr><td class="chl-k">Total amount after due date:</td><td class="chl-n">'+after+'</td></tr></table>'+
 '<div class="chl-due"><span>Due Date:</span><span>'+esc(longDate(f.due))+'</span></div>'+
 (f.status==='Paid'?'<div class="chl-paid">PAID '+esc(longDate(f.paid))+'</div>':'')+'</div>'}
function challanHtml(f){var cfg=CHALLAN_CFG,labels=['For Branch of '+cfg.bankShort,'For Account Office UPR','For Department','For Student'];
 return '<style>@page chl{size:A4 landscape;margin:7mm}.chl-sheet{page:chl;display:flex;gap:0;font-family:Arial,Helvetica,sans-serif;color:#000;width:100%}'+
 '.chl-copy{flex:1 1 0;min-width:0;padding:0 2.6mm;border-right:1px dashed #555;font-size:8.4pt;line-height:1.35;position:relative}.chl-copy:last-child{border-right:0}'+
 '.chl-head{display:flex;align-items:center;gap:2mm;margin-bottom:1.5mm}.chl-logo{width:14mm;height:14mm;object-fit:contain}.chl-uni{font-size:10.5pt;line-height:1.15;text-align:center;flex:1}'+
 '.chl-bar{display:block;width:100%;height:12mm;margin:0 0 2mm}.chl-ids{text-align:center;font-weight:700;font-size:8.6pt;margin-bottom:2mm;word-break:break-all}'+
 '.chl-note{font-size:7pt;text-align:center;margin-bottom:3mm}.chl-label{font-weight:700;margin-bottom:1mm}'+
 '.chl-t{width:100%;border-collapse:collapse;margin-bottom:3mm}.chl-t td{padding:.9mm .6mm;vertical-align:top}.chl-k{font-weight:400;width:34%;white-space:nowrap}.chl-t .chl-k{white-space:normal}'+
 '.chl-sm{font-size:6.8pt}.chl-amt{width:100%;border-collapse:collapse;border:1px solid #444;margin-bottom:4mm}.chl-amt td{padding:1.4mm 1.2mm;border:1px solid #444}'+
 '.chl-amt .chl-k{font-weight:700;width:auto}.chl-n{text-align:right;font-weight:700;width:30%}.chl-w{text-align:center;font-size:8pt}.chl-after td{padding:4mm 1.2mm}'+
 '.chl-due{display:flex;justify-content:space-between;margin-top:6mm}.chl-paid{margin-top:2mm;text-align:center;font-weight:700;border:1px solid #070;color:#070;padding:.6mm}'+
 '@media print{.chl-sheet{-webkit-print-color-adjust:exact;print-color-adjust:exact}}</style>'+
 '<div class="chl-sheet">'+labels.map(function(l,i){return challanCopy(f,i+1,l)}).join('')+'</div>'}
/* CHALLAN-V2 END */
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
