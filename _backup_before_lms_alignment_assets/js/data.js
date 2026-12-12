/* Application data layer. Data must come from the authenticated Django backend. */
(function(){
var D=window.DATA={};
function fetchText(url){var x=new XMLHttpRequest();x.open('GET',url,false);try{x.send()}catch(e){return {status:0,text:''}}return {status:x.status,text:x.responseText}}
var live=window.UPR&&window.UPR.live;
if(!live){location.href='/login/?next='+encodeURIComponent(location.pathname);return}
var r=fetchText('/api/bootstrap/');
if(r.status===401){location.href='/login/?next='+encodeURIComponent(location.pathname);return}
if(r.status!==200){document.body.innerHTML='<main class="container py-5"><h1>Service unavailable</h1><p>The application could not load data from the server. Please try again later.</p></main>';return}
try{Object.assign(D,JSON.parse(r.text))}catch(e){document.body.innerHTML='<main class="container py-5"><h1>Service unavailable</h1><p>The server returned invalid application data. Please contact support.</p></main>';return}
var pad=D.pad=function(n,l){n=String(n);while(n.length<(l||2))n='0'+n;return n};
function find(a,f){return a.filter(f)[0]}
D.progBy=function(x){return find(D.programs,function(p){return p.id===x||p.name===x})};
D.college=function(id){return find(D.colleges,function(c){return c.id===id})||{id:id,code:id,name:id,programs:'',session:'',address:'',contact:''}};
D.teacher=function(id){return find(D.teachers,function(t){return t.id===id})};
D.syncAdmins=function(){D.admins.forEach(function(a){var c=D.college(a.college);a.collegeName=c?c.name:''});
 D.colleges.forEach(function(c){var a=find(D.admins,function(x){return x.college===c.id&&x.status==='Active'})||find(D.admins,function(x){return x.college===c.id});c.adminName=a?a.name:'Unassigned'})};
function uniq(a){return a.filter(function(v,i){return a.indexOf(v)===i})}
D.syncTeachers=function(){D.teachers.forEach(function(t){var cs=D.courses.filter(function(c){return c.teacher===t.id});
  t.courses=cs.map(function(c){return c.code}).join(', ')||'—';t.sems=uniq(cs.map(function(c){return 'Semester '+c.sem})).join(', ')||'—'});
 D.courses.forEach(function(c){var t=D.teacher(c.teacher);c.teacherName=t?t.name:'Unassigned';c.collegeName=D.college(c.college).name})};
D.isFinal=function(s){return ((s.ptype==='BS'||s.ptype==='B.Ed')&&s.sem===8)||(s.ptype==='Pharm-D'&&s.sem===10)};
D.isGrad=function(s){return D.isFinal(s)||(s.ptype==='AD'&&s.sem===4)||(s.ptype==='PhD'&&s.sem===4)};
/* courses offered for the student's college / program / semester (registration choices) */
D.coursesOf=function(s){return D.courses.filter(function(c){return c.college===s.collegeId&&c.progId===s.progId&&c.sem===s.sem&&c.status==='Active'})};
/* courses the student is actually registered in */
D.enrolledOf=function(s){var ids=s.enrolled||[];return D.courses.filter(function(c){return ids.indexOf(c.id)>-1})};
D.studentsOf=function(c){var r=c.rolls||[];return D.students.filter(function(s){return r.indexOf(s.roll)>-1})};
D.courseMarks=function(s,c){var v=(c.mk||{})[s.roll];return v==null?0:v};
D.grade=function(m){var t=[[85,'A',4],[80,'A-',3.67],[75,'B+',3.33],[70,'B',3],[65,'B-',2.67],[60,'C+',2.33],[55,'C',2],[50,'D',1]];for(var i=0;i<t.length;i++)if(m>=t[i][0])return {g:t[i][1],p:t[i][2]};return {g:'F',p:0}};
D.record=function(s){return s.rec||{courses:[],gpa:null,cgpa:null}};
D.refreshVer=function(r){r.mism=r.dmc!==r.notif;r.ver=r.mism?'Mismatch':(r.verified?'Verified':'Unverified')};
D.marksStatus=function(c){return c.lock==='Locked'?'Locked':c.base};
D.results.forEach(function(r){D.refreshVer(r)});
D.resultOf=function(s){return D.results[s.idx]};
D.semRows=function(collegeId){var m={};D.students.forEach(function(s){if(collegeId&&s.collegeId!==collegeId)return;var k=s.progId+'|'+s.sem;m[k]=m[k]||{program:s.program,progId:s.progId,sem:s.sem,session:s.session,students:0,colleges:{},courses:0,status:'Active'};m[k].students++;m[k].colleges[s.collegeId]=1});
 D.courses.forEach(function(c){if(collegeId&&c.college!==collegeId)return;var x=m[c.progId+'|'+c.sem];if(x)x.courses++});
 return Object.keys(m).map(function(k){var x=m[k];x.nColleges=Object.keys(x.colleges).length;return x}).sort(function(a,b){return a.program<b.program?-1:a.program>b.program?1:a.sem-b.sem})};
D.syncAdmins();D.syncTeachers();
})();
