/* Fictional sample data. Nothing here is real; nothing is saved permanently. */
(function(){
var D=window.DATA={};
var pad=D.pad=function(n,l){n=String(n);while(n.length<(l||2))n='0'+n;return n};
D.ME={college:'C01',teacher:'T01',admin:'A01'};
D.sessions=['Fall 2026','Spring 2026','Fall 2025'];
D.years=['2025-26','2026-27'];
D.programs=[
{id:'BSCS',name:'BS Computer Science',type:'BS',years:4,disc:'Computer Science'},
{id:'BSMT',name:'BS Mathematics',type:'BS',years:4,disc:'Mathematics'},
{id:'BSEN',name:'BS English',type:'BS',years:4,disc:'English'},
{id:'ADCM',name:'AD Commerce',type:'AD',years:2,disc:'Commerce'},
{id:'BED',name:'B.Ed (Hons) Elementary',type:'B.Ed',years:4,disc:'Education'},
{id:'PHRM',name:'Pharm-D',type:'Pharm-D',years:5,disc:'Pharmacy'},
{id:'MPHY',name:'MPhil Physics',type:'MPhil',years:2,disc:'Physics'},
{id:'PHCH',name:'PhD Chemistry',type:'PhD',years:3,disc:'Chemistry'}];
D.progBy=function(x){return D.programs.filter(function(p){return p.id===x||p.name===x})[0]};
function C(id,code,name,loc,contact,addr,progs,status){return {id:id,code:code,name:name,loc:loc,contact:contact,address:addr,programs:progs,session:'Fall 2026',status:status||'Active'}}
D.colleges=[
C('C01','PVDC','Poonch Valley Degree College','Rawalakot','05824-000101','Main Road, Rawalakot, Azad Kashmir','BS Computer Science, BS Mathematics, AD Commerce'),
C('C02','HMDC','Hajira Model Degree College','Hajira','05824-000102','College Road, Hajira, Azad Kashmir','BS English, BS Computer Science, AD Commerce'),
C('C03','AGDC','Abbaspur Girls Degree College','Abbaspur','05824-000103','Bazaar Road, Abbaspur, Azad Kashmir','BS English, BS Mathematics, B.Ed (Hons) Elementary'),
C('C04','TCOE','Trarkhel College of Education','Trarkhel','05824-000104','University Link Road, Trarkhel, Azad Kashmir','B.Ed (Hons) Elementary'),
C('C05','BHSC','Bagh Heights Science College','Bagh','05823-000105','Science Avenue, Bagh, Azad Kashmir','BS Computer Science, BS Mathematics, Pharm-D','Inactive'),
C('C06','SMPC','Sudhnoti Model Postgraduate College','Pallandri','05824-000106','Postgraduate Block, Pallandri, Azad Kashmir','MPhil Physics, PhD Chemistry')];
D.college=function(id){return D.colleges.filter(function(c){return c.id===id})[0]};
D.admins=[
{id:'A01',name:'Tariq Mehmood',user:'pvdc.admin',college:'C01',email:'tariq.mehmood@example.edu.pk',status:'Active'},
{id:'A02',name:'Saima Khalid',user:'hmdc.admin',college:'C02',email:'saima.khalid@example.edu.pk',status:'Active'},
{id:'A03',name:'Nadia Farooq',user:'agdc.admin',college:'C03',email:'nadia.farooq@example.edu.pk',status:'Active'},
{id:'A04',name:'Imran Aslam',user:'tcoe.admin',college:'C04',email:'imran.aslam@example.edu.pk',status:'Active'},
{id:'A05',name:'Kamran Yousaf',user:'bhsc.admin',college:'C05',email:'kamran.yousaf@example.edu.pk',status:'Inactive'},
{id:'A06',name:'Rubina Akhtar',user:'smpc.admin',college:'C06',email:'rubina.akhtar@example.edu.pk',status:'Active'}];
D.syncAdmins=function(){D.admins.forEach(function(a){var c=D.college(a.college);a.collegeName=c?c.name:''});
 D.colleges.forEach(function(c){var a=D.admins.filter(function(x){return x.college===c.id})[0];c.adminName=a?a.name:'Unassigned'})};
D.teachers=[
['T01','Ayesha Raza','C01','Computer Science'],['T02','Bilal Hussain','C01','Computer Science'],['T03','Farah Naz','C01','Mathematics'],['T04','Zeeshan Ali','C01','Commerce'],
['T05','Hamid Khan','C02','English'],['T06','Sana Iqbal','C02','Computer Science'],['T07','Mehwish Tariq','C03','English'],['T08','Rabia Sultan','C03','Mathematics'],
['T09','Asad Mirza','C04','Education'],['T10','Usman Ghani','C05','Computer Science'],['T11','Dr. Khurram Shahzad','C06','Physics']].map(function(a){
 return {id:a[0],name:a[1],college:a[2],dept:a[3],email:a[1].toLowerCase().replace(/[^a-z ]/g,'').replace(/ /g,'.')+'@example.edu.pk',status:a[0]==='T08'?'Inactive':'Active'}});
D.teacher=function(id){return D.teachers.filter(function(t){return t.id===id})[0]};
var CL=[
['CS-301','Data Structures','BSCS',3,3,'Theory','C01','T01','','D'],
['CS-301L','Data Structures Lab','BSCS',3,1,'Practical','C01','T01','','S'],
['CS-502','Operating Systems','BSCS',5,3,'Theory','C01','T01','L','D'],
['CS-501','Database Systems','BSCS',5,3,'Theory','C01','T02','S','D'],
['CS-801','Software Project Management','BSCS',8,3,'Theory','C01','T02','','S'],
['MT-201','Calculus II','BSMT',2,3,'Theory','C01','T03','','D'],
['MT-202','Linear Algebra','BSMT',2,3,'Theory','C01','T03','L','S'],
['CM-201','Business Finance','ADCM',2,3,'Theory','C01','T04','','D'],
['EN-401','Literary Criticism','BSEN',4,3,'Theory','C02','T05','','S'],
['CS-101','Programming Fundamentals','BSCS',1,3,'Theory','C02','T06','L','D'],
['CM-401','Auditing','ADCM',4,3,'Theory','C02','T05','','D'],
['EN-601','Modern Poetry','BSEN',6,3,'Theory','C03','T07','','S'],
['MT-801','Functional Analysis','BSMT',8,3,'Theory','C03','T08','S','D'],
['ED-801','Educational Leadership','BED',8,3,'Theory','C03','T07','','S'],
['ED-401','Curriculum Studies','BED',4,3,'Theory','C04','T09','L','D'],
['ED-802','Teaching Practicum','BED',8,2,'Practical','C04','T09','','S'],
['CS-701','Machine Learning','BSCS',7,3,'Theory','C05','T10','','D'],
['MT-301','Differential Equations','BSMT',3,3,'Theory','C05','T10','S','S'],
['PH-1001','Clinical Pharmacy','PHRM',10,3,'Theory','C05','T10','','D'],
['PHY-693','Research Seminar','MPHY',3,1,'Theory','C06','T11','','S'],
['CHE-802','Advanced Spectroscopy','PHCH',2,3,'Theory','C06','T11','','D']];
D.courses=CL.map(function(a,i){var p=D.progBy(a[2]);return {code:a[0],title:a[1],progId:a[2],program:p.name,disc:p.disc,sem:a[3],cr:a[4],type:a[5],college:a[6],teacher:a[7],status:'Active',
 lock:a[8]==='L'?'Locked':'Unlocked',central:a[8]==='L',sched:a[8]==='S'?'2026-12-15':'',schedType:a[8]==='S'?'Lock':'',base:a[9]==='S'?'Submitted':'Draft',session:a[3]%2?'Fall 2026':'Spring 2026',last:a[9]==='S'?'2026-11-'+pad(10+i):'—'}});
D.marksStatus=function(c){return c.lock==='Locked'?'Locked':c.base};
D.syncTeachers=function(){D.teachers.forEach(function(t){var cs=D.courses.filter(function(c){return c.teacher===t.id});
  t.courses=cs.map(function(c){return c.code}).join(', ')||'—';t.sems=U_uniq(cs.map(function(c){return 'Semester '+c.sem})).join(', ')||'—'});
 D.courses.forEach(function(c){var t=D.teacher(c.teacher);c.teacherName=t?t.name:'Unassigned';c.collegeName=D.college(c.college).name})};
function U_uniq(a){return a.filter(function(v,i){return a.indexOf(v)===i})}
var G=[['C01','BSCS',3,5],['C01','BSCS',5,4],['C01','BSCS',8,2],['C01','BSMT',2,4],['C01','ADCM',2,3],['C02','BSEN',4,4],['C02','BSCS',1,3],['C02','ADCM',4,2],
['C03','BSEN',6,3],['C03','BSMT',8,3],['C03','BED',8,2],['C04','BED',4,3],['C04','BED',8,3],['C05','BSCS',7,3],['C05','BSMT',3,3],['C05','PHRM',10,2],['C06','MPHY',3,3],['C06','PHCH',2,3],['C06','PHCH',4,2]];
var FN=['Ali','Hina','Usman','Maryam','Bilal','Sana','Hamza','Iqra','Fahad','Noor','Zain','Areeba','Talha','Laiba','Saad','Mehak','Daniyal','Aiman','Rizwan','Komal','Adeel','Rida','Shahid','Samina','Waqas','Anum','Kashif','Zoya','Naveed','Amna'];
var FA=['Mushtaq','Rashid','Javed','Akram','Nazir','Saleem','Farooq','Zafar','Anwar','Latif','Hameed','Ibrahim','Naseer','Shabbir','Sadiq','Munir','Riaz','Basharat','Habib','Iqbal','Yaqoob','Aslam','Tahir','Majeed'];
var SN=['Khan','Mirza','Abbasi','Raja','Butt','Malik','Awan','Qureshi','Sheikh','Chaudhry'];
D.students=[];var cnt={},k=0;
G.forEach(function(g){var col=D.college(g[0]),p=D.progBy(g[1]);for(var j=0;j<g[3];j++){var key=g[0]+g[1];cnt[key]=(cnt[key]||0)+1;var yr=27-Math.ceil(g[2]/2),sur=SN[(k*3+j)%10];
 D.students.push({idx:k,roll:col.code+'-'+p.id+'-'+yr+'-'+pad(cnt[key],3),reg:'UPR-20'+yr+'-'+p.id+'-'+pad(k+101,4),name:FN[k%FN.length]+' '+sur,father:FA[(k*7)%FA.length]+' '+sur,
 collegeId:col.id,college:col.name,progId:p.id,program:p.name,ptype:p.type,disc:p.disc,sem:g[2],session:g[2]%2?'Fall 2026':'Spring 2026',status:k%13===12?'Inactive':'Active',regStatus:k%9===8?'Pending':'Registered'});k++}});
D.isFinal=function(s){return ((s.ptype==='BS'||s.ptype==='B.Ed')&&s.sem===8)||(s.ptype==='Pharm-D'&&s.sem===10)};
D.isGrad=function(s){return D.isFinal(s)||(s.ptype==='AD'&&s.sem===4)||(s.ptype==='PhD'&&s.sem===4)};
D.coursesOf=function(s){return D.courses.filter(function(c){return c.college===s.collegeId&&c.progId===s.progId&&c.sem===s.sem})};
D.studentsOf=function(c){return D.students.filter(function(s){return s.collegeId===c.college&&s.progId===c.progId&&s.sem===c.sem})};
D.courseMarks=function(s,c){return 40+((s.idx*11+c.code.length*7+c.sem*5)%56)};
D.grade=function(m){var t=[[85,'A',4],[80,'A-',3.67],[75,'B+',3.33],[70,'B',3],[65,'B-',2.67],[60,'C+',2.33],[55,'C',2],[50,'D',1]];for(var i=0;i<t.length;i++)if(m>=t[i][0])return {g:t[i][1],p:t[i][2]};return {g:'F',p:0}};
var TT={'Computer Science':['Programming Fundamentals','Discrete Structures','Computer Networks','Software Engineering','Web Technologies','Artificial Intelligence','Information Security','Theory of Automata'],
'Mathematics':['Real Analysis','Abstract Algebra','Numerical Analysis','Complex Analysis','Topology','Probability Theory','Mechanics','Number Theory'],
'English':['Introduction to Linguistics','Short Fiction','Drama','Sociolinguistics','Literary Theory','Academic Writing','Stylistics','Translation Studies'],
'Commerce':['Financial Accounting','Business Law','Cost Accounting','Marketing Principles','Taxation','Banking Practice','Economics','Business Statistics'],
'Education':['Foundations of Education','Child Development','Assessment Methods','Classroom Management','Educational Psychology','Inclusive Education','Teaching of Science','Teaching of Urdu'],
'Pharmacy':['Pharmaceutics','Pharmacology','Medicinal Chemistry','Pharmacognosy','Biopharmaceutics','Pharmacy Practice','Toxicology','Pharmacoeconomics'],
'Physics':['Classical Mechanics','Electrodynamics','Statistical Physics','Solid State Physics','Nuclear Physics','Mathematical Methods','Laser Physics','Quantum Optics'],
'Chemistry':['Advanced Organic Chemistry','Physical Chemistry','Inorganic Spectroscopy','Analytical Techniques','Polymer Chemistry','Electrochemistry','Green Chemistry','Chemical Kinetics']};
D.record=function(s){if(s._rec)return s._rec;var r;
 if(s.ptype==='MPhil'&&s.sem===3){r={thesis:true,courses:[{code:'PHY-690',title:'MPhil Thesis / Research Work',cr:6,total:null,obt:null,grade:'Satisfactory'}],gpa:null,cgpa:null}}
 else{var T=TT[s.disc]||TT['Computer Science'],cs=[],tp=0,tc=0;
  for(var q=0;q<5;q++){var lab=q===4,obt=52+((s.idx*13+q*17)%44),g=D.grade(obt),cr=lab?1:3;
   cs.push({code:s.progId+'-'+s.sem+'0'+(q+1)+(lab?'L':''),title:T[(s.sem+q)%T.length]+(lab?' (Lab)':''),cr:cr,total:100,obt:obt,grade:g.g});tp+=g.p*cr;tc+=cr}
  var gpa=Math.round(tp/tc*100)/100;r={courses:cs,gpa:gpa.toFixed(2),cgpa:Math.min(4,Math.max(1,gpa+((s.idx%5)-2)*0.05)).toFixed(2)}}
 s._rec=r;return r};
D.refreshVer=function(r){r.mism=r.dmc!==r.notif;r.ver=r.mism?'Mismatch':(r.verified?'Verified':'Unverified')};
D.results=[];var fc=0,nf=0;
D.students.forEach(function(s,i){var fin=D.isFinal(s),dmc,mism=false;
 if(s.ptype==='MPhil'&&s.sem===3)dmc='Promoted';
 else if(fin){dmc=['Passed','Failed-Passed','Passed'][fc%3];if(fc===1)mism=true;fc++}
 else{dmc=['Passed','Promoted','Promoted','Failed','Incomplete','Promoted','Passed'][nf%7];nf++;if(i%8===5)mism=true}
 var notif=dmc;if(mism)notif=(fin&&dmc==='Failed-Passed')?'Promoted':(dmc==='Passed'?'Promoted':'Passed');
 var r={idx:i,roll:s.roll,name:s.name,collegeId:s.collegeId,college:s.college,progId:s.progId,program:s.program,ptype:s.ptype,disc:s.disc,sem:s.sem,session:s.session,dmc:dmc,notif:notif,final:fin,
  verified:notif===dmc&&i%3!==0,nstate:i%4===3?'Provisional':(i%10===9?'Not Notified':'Final Notified')};
 D.refreshVer(r);D.results.push(r)});
D.resultOf=function(s){return D.results[s.idx]};
D.degrees=[];var dk=0;
D.students.forEach(function(s,i){if(!D.isGrad(s))return;var res=D.results[i],el=(res.dmc==='Passed'||res.dmc==='Failed-Passed')&&!res.mism;
 D.degrees.push({idx:i,roll:s.roll,name:s.name,college:s.college,collegeId:s.collegeId,program:s.program,disc:s.disc,session:s.session,sem:s.sem,elig:el?'Eligible':'Not Eligible',print:el?['Pending','Ready','Printed'][dk%3]:'Pending'});dk++});
D.dmc=D.students.map(function(s,i){return {idx:i,roll:s.roll,reg:s.reg,name:s.name,college:s.college,collegeId:s.collegeId,program:s.program,disc:s.disc,sem:s.sem,status:['Generated','Ready for Printing','Printed','Issued'][i%4],label:'Original'}});
D.transcripts=D.students.map(function(s,i){var r=D.record(s),res=D.results[i],m3=s.ptype==='MPhil'&&s.sem===3;
 return {idx:i,roll:s.roll,reg:s.reg,name:s.name,college:s.college,collegeId:s.collegeId,program:s.program,ptype:s.ptype,disc:s.disc,sem:s.sem,gpa:m3?'Satisfactory':r.gpa,cgpa:m3?'Satisfactory':r.cgpa,status:m3?'Promoted':res.dmc,issue:i%11===4?'Duplicate':(i%17===3?'Revised':'Original')}});
D.feeCats=['Semester-wise Fees','Session-wise Fees','Subject-wise Fees','Degree Fees','DMC Verification Fees','English Proficiency Fees'];
D.fees=[];for(var i=0;i<30;i++){var col=D.colleges[i%6],st=['Submitted','Pending','Overdue','Submitted'][i%4];
 D.fees.push({id:i+1,collegeId:col.id,college:col.name,cat:D.feeCats[(i*5+Math.floor(i/6))%6],sem:'Semester '+(1+i%8),session:D.sessions[i%2],fy:D.years[i%2],amount:5000+((i*1750)%24000),date:st==='Submitted'?'2026-'+pad(1+i%11)+'-'+pad(5+i%20):'—',status:st})}
D.sched=[];(function(){var map={C01:['BS','AD'],C02:['BS','AD'],C03:['BS','B.Ed'],C04:['B.Ed'],C05:['BS']},n=0;
 Object.keys(map).forEach(function(cid){map[cid].forEach(function(pt){(pt==='B.Ed'?['Session-wise Fees','Degree Fees','DMC Verification Fees']:['Semester-wise Fees','Degree Fees','DMC Verification Fees']).forEach(function(cat){
  D.sched.push({id:++n,collegeId:cid,college:D.college(cid).name,ptype:pt,cat:cat,current:'2026-12-'+pad(10+n%15),updated:'—',status:'Original'})})})})})();
D.penalties=[];D.students.forEach(function(s,i){if(i%4!==1)return;var ps=['Imposed','Paid','Waived'][D.penalties.length%3];
 D.penalties.push({idx:i,roll:s.roll,name:s.name,college:s.college,program:s.program,sem:s.sem,details:['Late fee submission penalty','Unfair means case','Late registration penalty','Other examination penalty'][D.penalties.length%4],pstatus:ps,comp:ps==='Imposed'?(D.penalties.length%2?'Non-compliant':'Pending'):'Compliant'})});
var AL=[['Tariq Mehmood','College Admin','PVDC','Reviewed marks submission','Marks','CS-501','Success'],
['Controller Office','Super Admin','All','Locked semester courses (bulk)','Locking','PVDC / 5 courses','Success'],['Hamid Khan','Teacher','HMDC','Entered marks (draft)','Marks','EN-401 / Quiz','Draft'],
['Controller Office','Super Admin','AGDC','Verified result status','Result Verification','AGDC-BSMT-23-001','Success'],['Controller Office','Super Admin','TCOE','Printed degree (simulated)','Degree Printing','TCOE-BED-23-002','Success'],
['Controller Office','Super Admin','PVDC','Generated DMC','DMC','PVDC-BSCS-25-001','Success'],['Nadia Farooq','College Admin','AGDC','Locked course','Locking','EN-601','Success'],
['Controller Office','Super Admin','HMDC','Updated fee deadline','Fee Schedule','HMDC / BS / Degree Fees','Success'],['Controller Office','Super Admin','SMPC','Issued duplicate transcript','Transcripts','SMPC-MPHY-24-001','Success'],
['Controller Office','Super Admin','BHSC','Verified penalty compliance','Penalty Verification','BHSC-BSCS-23-001','Warning'],['Farah Naz','Teacher','PVDC','Submitted marks','Marks','MT-201 / Sessional','Success'],
['Controller Office','Super Admin','PVDC','Unlocked course','Unlocking','MT-202','Success'],['Imran Aslam','College Admin','TCOE','Requested result modification','Result Notification','TCOE-BED-23-001','Pending'],
['Controller Office','Super Admin','HMDC','Issued revised DMC','DMC','HMDC-BSEN-24-002','Success']];
D.audit=AL.map(function(a,i){var d=new Date(2026,10,26,16,20-i*53);return {when:d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate())+' '+pad(d.getHours())+':'+pad(d.getMinutes()),user:a[0],role:a[1],college:a[2],activity:a[3],module:a[4],ref:a[5],status:a[6]}});
D.sessionRows=[{name:'Fall 2026',start:'2026-09-01',end:'2027-01-31',status:'Active'},{name:'Spring 2026',start:'2026-02-01',end:'2026-07-15',status:'Active'},{name:'Fall 2025',start:'2025-09-01',end:'2026-01-31',status:'Closed'},{name:'Spring 2027',start:'2027-02-01',end:'2027-07-15',status:'Upcoming'}];
D.semRows=function(collegeId){var m={};D.students.forEach(function(s){if(collegeId&&s.collegeId!==collegeId)return;var k=s.progId+'|'+s.sem;m[k]=m[k]||{program:s.program,progId:s.progId,sem:s.sem,session:s.session,students:0,colleges:{},courses:0,status:'Active'};m[k].students++;m[k].colleges[s.collegeId]=1});
 D.courses.forEach(function(c){if(collegeId&&c.college!==collegeId)return;var x=m[c.progId+'|'+c.sem];if(x)x.courses++});
 return Object.keys(m).map(function(k){var x=m[k];x.nColleges=Object.keys(x.colleges).length;return x}).sort(function(a,b){return a.program<b.program?-1:a.program>b.program?1:a.sem-b.sem})};
D.syncAdmins();D.syncTeachers();
D.admins.forEach(function(a){a.collegeName=D.college(a.college).name});
})();
