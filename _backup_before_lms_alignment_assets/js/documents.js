/* Printable A4 document builders (DMC, transcript, degree, roll slip, award list, cut list, notification). Neutral placeholder formats. */
(function(){
var U=window.UPR,D=window.DATA,esc=U.esc,DOC=U.docs={};
function wrap(inner,o){o=o||{};var st='';if(o.scale&&+o.scale!==1)st+='zoom:'+o.scale+';';if(o.ls)st+='line-height:'+o.ls+';';return '<div class="doc"><div class="doc-inner" style="'+st+'">'+inner+'</div></div>'}
function head(title,label){return '<div class="doc-head"><div class="doc-logo"><img src="/assets/images/university_logo.png" alt="University of Poonch Rawalakot logo"></div><div class="doc-uni"><div class="doc-uni-name">University of Poonch Rawalakot</div><div class="doc-sub">Office of the Controller of Examinations</div></div><div class="doc-logo-sp"></div></div><div class="doc-title">'+title+(label&&label!=='Original'?'<span class="doc-label">'+label.toUpperCase()+'</span>':'')+'</div>'}
function kv(p){var h='<table class="doc-kv"><tbody>';for(var i=0;i<p.length;i+=2)h+='<tr><th>'+p[i][0]+'</th><td>'+esc(p[i][1])+'</td>'+(p[i+1]?'<th>'+p[i+1][0]+'</th><td>'+esc(p[i+1][1])+'</td>':'<td colspan="2"></td>')+'</tr>';return h+'</tbody></table>'}
function sign(a){return '<div class="doc-sign">'+a.map(function(x){return '<div>'+x+'</div>'}).join('')+'</div>'}
var NOTE='<div class="doc-note">Sample document generated from fictional frontend demo data. Not an official university document.</div>';
var ISSUE='<div class="doc-issue">Issue Date: <span class="ph">DD / MM / YYYY (placeholder)</span></div>';
function sumRows(r){var cr=0,tt=0,ob=0;r.courses.forEach(function(c){cr+=c.cr;if(c.total!=null){tt+=c.total;ob+=c.obt}});return {cr:cr,tt:tt,ob:ob}}

DOC.dmc=function(s,o){o=o||{};var r=D.record(s),res=D.resultOf(s),t=sumRows(r);
 var ordered=r.courses.slice().sort(function(a,b){return a.code.localeCompare(b.code)||a.title.localeCompare(b.title)});var rows=ordered.map(function(c,i){return '<tr><td>'+(i+1)+'</td><td>'+c.code+'</td><td class="l">'+esc(c.title)+'</td><td>'+c.cr+'</td><td>'+(c.total==null?'—':c.total)+'</td><td>'+(c.obt==null?'—':c.obt)+'</td><td>'+c.grade+'</td></tr>'}).join('');
 return wrap(head('Detailed Marks Certificate',o.label)+kv([['Student Name',s.name],['Father Name',s.father],['Roll Number',s.roll],['Registration No.',s.reg],['Program / Degree',s.program],['Discipline',s.disc],['College',s.college],['Academic Session',s.session],['Semester','Semester '+s.sem],['Result Status',res.dmc]])+
 '<table class="doc-t"><thead><tr><th>Sr.</th><th>Course Code</th><th>Course Title</th><th>Credit Hours</th><th>Total Marks</th><th>Obtained Marks</th><th>Grade</th></tr></thead><tbody>'+rows+
 '<tr class="fw-bold"><td colspan="3" class="l">Total</td><td>'+t.cr+'</td><td>'+(t.tt||'—')+'</td><td>'+(t.tt?t.ob:'—')+'</td><td></td></tr></tbody></table>'+
 '<table class="doc-kv mt-3"><tbody><tr><th>GPA</th><td>'+(r.gpa==null?'Satisfactory':r.gpa)+'</td><th>CGPA</th><td>'+(r.cgpa==null?'Satisfactory':r.cgpa)+'</td><th>Result</th><td>'+res.dmc+'</td></tr></tbody></table>'+ISSUE+
 sign(['Prepared By','Verified By','Controller of Examinations'])+NOTE,o)};

DOC.transcript=function(s,o){o=o||{};var r=D.record(s),res=D.resultOf(s),m3=r.thesis;
 var ordered=r.courses.slice().sort(function(a,b){return a.code.localeCompare(b.code)||a.title.localeCompare(b.title)});var rows=ordered.map(function(c,i){return '<tr><td>'+(i+1)+'</td><td>'+c.code+'</td><td class="l">'+esc(c.title)+'</td><td>'+c.cr+'</td><td>'+c.grade+'</td></tr>'}).join('');
 return wrap(head('Academic Transcript',o.label)+'<div class="doc-info">'+kv([['Student Name',s.name],['Father Name',s.father],['Roll Number',s.roll],['Registration No.',s.reg],['Program',s.program],['Discipline',s.disc],['College',s.college],['Semester','Semester '+s.sem]])+
 '<div class="doc-photo">'+((o.photo||s.photo)?'<img src="'+esc(o.photo||s.photo)+'" alt="Student photograph">':'<span>Photograph<br>1 × 1 in</span>')+'</div></div>'+
 '<table class="doc-t"><thead><tr><th>Sr.</th><th>Course Code</th><th>Course Title</th><th>Credit Hours</th><th>Grade</th></tr></thead><tbody>'+rows+'</tbody></table>'+
 '<table class="doc-kv mt-3"><tbody>'+(m3?'<tr><th>Academic Standing</th><td>Satisfactory</td><th>Result</th><td>Promoted</td></tr>':'<tr><th>GPA</th><td>'+r.gpa+'</td><th>CGPA</th><td>'+r.cgpa+'</td></tr>')+'</tbody></table>'+ISSUE+
 sign(['Prepared By','Verified By','Controller of Examinations'])+NOTE,o)};

DOC.degree=function(s,o){o=o||{};var r=D.record(s);
 return wrap('<div class="doc-degree"><div class="doc-head"><div class="doc-logo"><img src="/assets/images/university_logo.png" alt="University of Poonch Rawalakot logo"></div><div class="doc-uni"><div class="doc-uni-name">University of Poonch Rawalakot</div></div><div class="doc-logo-sp"></div></div>'+
 '<div class="doc-title" style="margin-top:30px">Degree Certificate'+(o.label&&o.label!=='Original'?'<span class="doc-label">'+o.label.toUpperCase()+'</span>':'')+'</div>'+
 '<p class="text-center mt-4">This is to certify that</p><div class="doc-deg-name">'+esc(s.name)+'</div><p class="text-center">son/daughter of '+esc(s.father)+'</p>'+
 '<p class="text-center">has been awarded the degree of</p><div class="doc-deg-title">'+esc(s.program)+'</div><p class="text-center">Discipline: '+esc(s.disc)+'</p>'+
 '<div class="mt-4">'+kv([['Roll Number',s.roll],['Registration No.',s.reg],['College',s.college],['Academic Session',s.session],['CGPA',r.cgpa==null?'Satisfactory':r.cgpa],['Semester','Semester '+s.sem]])+'</div>'+ISSUE+
 sign(['Signature Placeholder<br>Controller of Examinations','Signature Placeholder<br>Registrar'])+'<div class="doc-note">Neutral placeholder layout. The official format approved by the Degree Section is to be applied at integration.</div></div>',o)};

U.slipDate=function(v){if(!v)return '—';var p=String(v).slice(0,10).split('-');if(p.length!==3)return String(v);var m=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];return p[2]+' '+(m[Number(p[1])-1]||p[1])+' '+p[0]};
U.slipTime=function(v){var m=/^(\d{2}):(\d{2})/.exec(String(v||''));if(!m)return v||'—';var h=Number(m[1]);return (h%12||12)+':'+m[2]+' '+(h>=12?'PM':'AM')};
DOC.slip=function(s,o){o=o||{};var slip=s.slip||{},exam=o.exam||slip.exam||'Final Term Examination',cs=D.enrolledOf(s).slice().sort(function(a,b){return a.code.localeCompare(b.code)}),slots=slip.timetable||[];
 function slot(c){return slots.filter(function(x){return String(x.courseId)===String(c.id)||x.code===c.code})[0]||{}}
 var timetable=cs.length?cs.map(function(c,i){var x=slot(c);return '<tr><td>'+(i+1)+'</td><td><b>'+esc(c.code)+'</b></td><td class="l">'+esc(c.title)+'</td><td>'+esc(U.slipDate(x.date))+'</td><td>'+esc(U.slipTime(x.time))+'</td></tr>'}).join(''):'<tr><td colspan="5">No active registered subjects found.</td></tr>';
 return wrap('<div class="doc-roll-slip">'+head('Roll Number Slip')+'<div class="roll-slip-banner"><span>EXAMINATION ENTRY PASS</span><span>Serial: '+esc(slip.serial||'Pending')+'</span></div>'+ 
  '<div class="doc-info">'+kv([['Student Name',s.name],['Father Name',s.father],['Roll Number',s.roll],['Registration No.',s.reg],['Program',s.program],['Semester','Semester '+s.sem],['College',s.college],['Academic Session',slip.session||s.session],['Examination',exam],['Issue Date',U.slipDate(slip.issued_on)],['Venue',slip.venue||'To be announced']])+'<div class="doc-photo">'+(s.photo?'<img src="'+esc(s.photo)+'" alt="Student photograph">':'<span>Student<br>Photograph</span>')+'</div></div>'+ 
  '<div class="roll-slip-section">Registered Subjects &amp; Examination Schedule</div><table class="doc-t roll-slip-table"><thead><tr><th>Sr.</th><th>Course Code</th><th>Registered Subject</th><th>Exam Date</th><th>Start Time</th></tr></thead><tbody>'+timetable+'</tbody></table>'+ 
  '<div class="doc-note roll-slip-instruction">Bring this issued slip to every paper. Arrive at the examination venue at least 30 minutes before the listed start time.</div>'+sign(['Student Signature','Controller of Examinations'])+'</div>',o)};
DOC.award=function(c,o){var st=D.studentsOf(c).sort(function(a,b){return a.roll<b.roll?-1:1});
 return wrap(head('Award List')+kv([['College',c.collegeName||D.college(c.college).name],['Discipline',c.disc],['Course',c.code+' — '+c.title],['Semester','Semester '+c.sem],['Session',c.session],['Program',c.program]])+
 '<table class="doc-t"><thead><tr><th>Sr.</th><th>Roll Number</th><th>Student Name</th><th>Total</th><th>Obtained</th><th>Grade</th></tr></thead><tbody>'+st.map(function(s,i){var m=D.courseMarks(s,c);return '<tr><td>'+(i+1)+'</td><td>'+s.roll+'</td><td class="l">'+esc(s.name)+'</td><td>100</td><td>'+m+'</td><td>'+D.grade(m).g+'</td></tr>'}).join('')+'</tbody></table>'+
 sign(['Course Teacher','Head of Department','Controller of Examinations'])+NOTE,o)};

DOC.notification=function(r){return '<div class="doc-notif"><div class="doc-uni-name">University of Poonch Rawalakot</div><div class="doc-sub mb-2">Result Notification (Preview)</div>'+kv([['Roll Number',r.roll],['Student Name',r.name],['Program',r.program],['College',r.college],['Semester','Semester '+r.sem+' – '+r.session],['Result Status',r.notif],['Notification','Final Notified'===r.nstate?'Final':r.nstate]])+'<div class="doc-note">Preview only. Sample data.</div></div>'};

DOC.cutlist=function(rows,o){o=o||{};var key={sem:function(r){return 'Semester '+r.sem},disc:function(r){return r.disc},course:function(r){return r.code+' — '+r.title}}[o.group||'sem'],g={};
 rows.forEach(function(r){var k=key(r);(g[k]=g[k]||[]).push(r)});
 var h='';Object.keys(g).sort().forEach(function(k){var list=g[k].sort(function(a,b){return a.code<b.code?-1:a.code>b.code?1:(a.roll<b.roll?-1:1)});
  h+='<div class="cl-sec">'+head('Cut List — '+esc(o.title||''))+'<div class="cl-grp">'+esc(k)+'</div><table class="doc-t cl"><thead><tr><th>Sr.</th><th>Roll Number</th><th>Student Name</th><th>College</th><th>Discipline</th><th>Sem</th><th>Course Code</th><th>Course Title</th><th>Type</th><th>Reg. Status</th></tr></thead><tbody>'+
  list.map(function(r,i){return '<tr><td>'+(i+1)+'</td><td>'+r.roll+'</td><td class="l">'+esc(r.name)+'</td><td class="l">'+esc(r.college)+'</td><td>'+esc(r.disc)+'</td><td>'+r.sem+'</td><td>'+r.code+'</td><td class="l">'+esc(r.title)+'</td><td>'+r.type+'</td><td>'+r.regStatus+'</td></tr>'}).join('')+'</tbody></table></div>'});
 return '<div class="doc-wide">'+(h||'<p>No records.</p>')+'</div>'};

DOC.report=function(title,cols,rows,sub){return '<div class="doc-wide">'+head(esc(title))+(sub?'<p class="text-center small">'+esc(sub)+'</p>':'')+'<table class="doc-t"><thead><tr>'+cols.map(function(c){return '<th>'+c+'</th>'}).join('')+'</tr></thead><tbody>'+rows.map(function(r){return '<tr>'+r.map(function(x){return '<td>'+esc(x)+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table>'+NOTE+'</div>'};

/* standalone document pages (templates/documents/*.html) */
U.docPage=function(type){var q=new URLSearchParams(location.search),roll=q.get('roll'),s=D.students.filter(function(x){return x.roll===roll})[0]||D.students[0],
 o={scale:q.get('scale')||1,ls:q.get('ls')||'',label:q.get('label')||'Original',exam:q.get('exam')||''},h;
 if(type==='dmc')h=DOC.dmc(s,o);else if(type==='transcript')h=DOC.transcript(s,o);else if(type==='degree')h=DOC.degree(s,o);else h=DOC.slip(s,o);
 document.getElementById('docHost').innerHTML=h;document.title=s.roll+' | '+type.toUpperCase();
 if(q.get('auto')==='1')setTimeout(function(){window.print()},500)};
})();
