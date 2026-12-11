/* Cut lists: Super Admin (all colleges) and College Admin (own college) */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,ME=D.ME;
P.cutlists=function(role){var rows=[];
 D.students.filter(function(s){return role==='super_admin'||s.collegeId===ME.college}).forEach(function(s){D.coursesOf(s).forEach(function(c){rows.push({roll:s.roll,name:s.name,college:s.college,disc:s.disc,program:s.program,sem:s.sem,session:s.session,code:c.code,title:c.title,type:c.type,regStatus:s.regStatus,course:c.code+' — '+c.title})})});
 var tab='semester',grp=U.$('#grp'),T;
 function cmp(a,b){var g=grp.value,c=a.code<b.code?-1:a.code>b.code?1:(a.roll<b.roll?-1:a.roll>b.roll?1:0);
  if(g==='disc')return (a.disc<b.disc?-1:a.disc>b.disc?1:0)||(a.sem-b.sem)||c;if(g==='course')return c;return (a.sem-b.sem)||c}
 T=U.table({el:'#T1',scope:'#F1',rows:rows,pageSize:12,sort:cmp,skeys:['roll','name','code','title','college'],base:function(r){return tab==='semester'||(tab==='theory'&&r.type==='Theory')||(tab==='practical'&&r.type==='Practical')},
  cols:[{sr:1,t:'Sr. No.'},{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},{t:'College Name',k:'college'},{t:'Discipline',k:'disc'},{t:'Semester',k:'sem'},{t:'Course Code',k:'code'},{t:'Course Title',k:'title'},{t:'Course Type',k:'type'},{t:'Registration Status',k:'regStatus',badge:1}]});
 if(role!=='super_admin'){var cs=U.$('select[data-filter="college"]');cs.value=D.college(ME.college).name;cs.disabled=true;cs.setAttribute('data-keep','1');T.draw()}
 var label=function(){return ({semester:'Semester-wise',theory:'Theory',practical:'Practical'})[tab]+' ('+({sem:'by semester',disc:'by discipline',course:'by course'})[grp.value]+')'};
 U.tabs('semester',function(h){tab=h;T.draw();U.html('#listTitle',label())});
 grp.addEventListener('change',function(){U.html('#listTitle',label())});
 function html(){return U.docs.cutlist(T.filtered(),{group:grp.value,title:label()})}
 U.$('#prevBtn').onclick=function(){U.modal({title:'Print Preview — Cut List',size:'modal-xl',body:'<div class="doc-wrap">'+html()+'</div>',buttons:[{t:'Print',i:'printer',fn:function(){U.print(html());return false}}]})};
 U.$('#printBtn').onclick=function(){if(!T.filtered().length)return U.toast('No records to print.','warning');U.print(html())};
 U.$('#dlBtn').onclick=function(){U.toast('Download is a placeholder. Use Print and choose "Save as PDF".','info')}};
})();
