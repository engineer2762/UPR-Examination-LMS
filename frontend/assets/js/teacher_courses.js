/* Teacher assigned courses and student rosters (attendance features excluded). */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME;
function mine(){return D.courses.filter(function(c){return c.teacher===ME.teacher})}
function opt(c){return '<option value="'+c.code+'">'+esc(c.code+' — '+c.title)+'</option>'}
function qcourse(){return new URLSearchParams(location.search).get('course')}
P.tCourses=function(){U.table({el:'#T1',scope:'#F1',rows:mine().map(function(c){return Object.assign({},c,{n:D.studentsOf(c).length,ms:D.marksStatus(c)})}),skeys:['code','title','program'],
 cols:[{t:'Course Code',k:'code'},{t:'Course Title',k:'title'},{t:'Program',k:'program'},{t:'Semester',k:'sem'},{t:'Type',k:'type'},{t:'Credit Hours',k:'cr'},{t:'Students',k:'n'},{t:'Marks',f:function(c){return B(c.ms)}},
 {t:'Action',f:function(c){return '<a class="btn btn-sm btn-outline-secondary me-1" href="students.html?course='+c.code+'" title="Students"><i class="bi bi-people"></i></a><a class="btn btn-sm btn-outline-success" href="marks_entry.html?course='+c.code+'" title="Enter marks"><i class="bi bi-pencil-square"></i></a>'}}]})};

P.tStudents=function(){var rows=[];mine().forEach(function(c){D.studentsOf(c).forEach(function(s){rows.push({code:c.code,course:c.code+' — '+c.title,roll:s.roll,photo:s.photo,name:s.name,father:s.father,program:s.program,sem:s.sem,status:s.status})})});
 var sel=U.$('select[data-filter="code"]');sel.innerHTML='<option value="">All my courses</option>'+mine().map(opt).join('');var q=qcourse();if(q&&mine().some(function(c){return c.code===q}))sel.value=q;
 U.table({el:'#T1',scope:'#F1',rows:rows,skeys:['roll','name','father'],pageSize:15,cols:[{sr:1,t:'Sr. No.'},{t:'Photo',f:function(r){return U.avatar(r.photo,r.name,34)}},{t:'Course',k:'course'},{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},{t:'Father Name',k:'father'},{t:'Program',k:'program'},{t:'Semester',k:'sem'},{t:'Status',k:'status',badge:1}]})};

})();
