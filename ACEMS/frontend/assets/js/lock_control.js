/* Super Admin central marks lock/unlock + College Admin semester lock/unlock (central policy always wins) */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge,ME=D.ME,DEMO='.';
function sync(r){var c=r.c;r.ms=D.marksStatus(c);r.lk=c.lock;r.sch=c.sched?c.sched+' ('+c.schedType+')':'—';
 r.policy=c.central?'Centrally Locked':(c.sched?'Scheduled '+c.schedType+': '+c.sched:'No restriction')}
function mk(list){D.syncTeachers();return list.map(function(c){var r={c:c,college:c.collegeName,course:c.code+' — '+c.title,code:c.code,program:c.program,session:c.session,sem:c.sem,teacher:c.teacherName};sync(r);return r})}
function log(a,ref,college){var d=new Date(2026,10,26,17,0);D.audit.unshift({when:'2026-11-26 17:00',user:college?'College Admin':'Controller Office',role:college?'College Admin':'Super Admin',college:college||'All',activity:a,module:/lock/i.test(a)?'Locking':'Locking',ref:ref,status:'Success'})}
function today(){return D.today}

P.saMarks=function(){var rows=mk(D.courses),T;
 function info(sel){var sc={},lk=0,ul=0;sel.forEach(function(r){sc[r.college]=1;r.c.lock==='Locked'?lk++:ul++});
  U.$('#selInfo').innerHTML='<div class="row text-center g-2"><div class="col-4"><div class="fs-4">'+Object.keys(sc).length+'</div><small class="text-muted">Selected colleges</small></div><div class="col-4"><div class="fs-4">'+sel.length+'</div><small class="text-muted">Selected courses</small></div><div class="col-4"><div class="fs-6">'+lk+' Locked / '+ul+' Unlocked</div><small class="text-muted">Current status</small></div></div>'}
 T=U.table({el:'#T1',scope:'#F1',rows:rows,select:true,pageSize:10,skeys:['college','course','program'],onSelect:info,
  cols:[{t:'College',k:'college'},{t:'Course',k:'course'},{t:'Semester',k:'sem'},{t:'Marks Status',k:'ms',badge:1},{t:'Lock Status',k:'lk',badge:1},{t:'Scheduled Date',k:'sch'},
  {t:'Action',acts:[{a:'lock',i:'lock',t:'Lock',c:'danger',dis:function(r){return r.c.lock==='Locked'?'Already locked':false}},{a:'unlock',i:'unlock',t:'Unlock',c:'success',dis:function(r){return r.c.lock==='Unlocked'?'Already unlocked':false}}]}],
  on:{lock:function(r){run([r],'Locked')},unlock:function(r){run([r],'Unlocked')}}});
 function sel(){var s=T.selected();if(!s.length)U.toast('Select at least one course in the table first.','warning');return s}
 function run(list,to){var lk=to==='Locked';U.confirm({title:(lk?'Lock':'Unlock')+' '+list.length+' course(s)',type:lk?'danger':'success',yes:lk?'Lock':'Unlock',
  message:(lk?'Locking is a <b>central</b> action. College Admins and Teachers will not be able to edit marks or unlock these courses.':'Unlocking re-opens marks entry and removes any central restriction.')+'<br>Courses: <b>'+list.length+'</b> across <b>'+Object.keys(list.reduce(function(a,r){a[r.college]=1;return a},{})).length+'</b> college(s).'},function(){
  U.act('lock_set',{to:to,offerings:list.map(function(r){return r.c.id})})})}
 U.$('#bulkLock').onclick=function(){var s=sel();if(s.length)run(s,'Locked')};U.$('#bulkUnlock').onclick=function(){var s=sel();if(s.length)run(s,'Unlocked')};
 function sched(type){var s=sel();if(!s.length)return;U.modal({title:'Schedule '+type,body:'<p>Schedule a central <b>'+type.toLowerCase()+'</b> for <b>'+s.length+'</b> selected course(s).</p><label class="form-label">Date</label><input type="date" class="form-control" id="sdate" min="'+today()+'"><div class="text-danger small mt-2" id="serr"></div>',
  buttons:[{t:'Schedule '+type,i:'calendar-check',fn:function(m){var d=U.$('#sdate',m.body).value;if(!d||d<today()){U.$('#serr',m.body).textContent='Choose today or a future date.';return false}
   U.act('lock_schedule',{type:type,date:d,offerings:s.map(function(r){return r.c.id})})}}]})}
 U.$('#schedLock').onclick=function(){sched('Lock')};U.$('#schedUnlock').onclick=function(){sched('Unlock')};
 U.tabs('status',function(h){U.html('#tabHint',{status:'Monitor marks entry status for all affiliated colleges.',lock:'Select courses in the table, then lock or unlock them in bulk. Central actions take precedence over college-level controls.',schedule:'Select courses, then schedule a future lock or unlock.'}[h])});info([])};

P.caLock=function(){var rows=mk(D.courses.filter(function(c){return c.college===ME.college})),T;
 var pol=function(r){return r.c.central?B('Locked').replace('Locked','Centrally Locked'):(r.c.sched?'<span class="badge text-bg-warning">'+esc(r.policy)+'</span>':'<span class="badge text-bg-success">No restriction</span>')};
 function run(r,to){var lk=to==='Locked';U.confirm({title:(lk?'Lock':'Unlock')+' course',type:lk?'danger':'success',yes:lk?'Lock':'Unlock',message:(lk?'Lock':'Unlock')+' <b>'+esc(r.course)+'</b> (Teacher: '+esc(r.teacher)+')? Central university policy still applies.'},function(){
  U.act('ca_lock',{offering:r.c.id,to:to})})}
 T=U.table({el:'#T1',scope:'#F1',rows:rows,skeys:['course','teacher'],cols:[{t:'Semester',k:'sem'},{t:'Academic Session',k:'session'},{t:'Course',k:'course'},{t:'Teacher',k:'teacher'},{t:'Lock Status',k:'lk',badge:1},{t:'Central Policy Status',f:pol},
  {t:'Action',acts:[{a:'lock',i:'lock',t:'Lock',c:'danger',dis:function(r){return r.c.lock==='Locked'?'Already locked':false}},{a:'unlock',i:'unlock',t:'Unlock',c:'success',dis:function(r){return r.c.lock==='Unlocked'?'Already unlocked':(r.c.central?'Central policy: only the University can unlock this course':false)}}]}],
  on:{lock:function(r){run(r,'Locked')},unlock:function(r){run(r,'Unlocked')}}})};
})();
