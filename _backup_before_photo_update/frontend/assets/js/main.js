/* UPR Examination & LMS - shared layout, Django session handling and helpers. */
(function(){
  var ROLES={
    super_admin:{label:'Super Admin',folder:'super_admin'},
    college_admin:{label:'College Admin',folder:'college_admin'},
    teacher:{label:'Teacher',folder:'teacher'},
    student:{label:'Student',folder:'student'}
  };
  var MENUS={
    super_admin:[
      {t:'Dashboard',i:'speedometer2',h:'dashboard.html'},
      {t:'Colleges',i:'building',sub:[['Manage Colleges','colleges.html'],['College Admins','college_admins.html']]},
      {t:'Cut Lists',i:'list-check',sub:[['Semester-wise','cutlists.html#semester'],['Theory','cutlists.html#theory'],['Practical','cutlists.html#practical']]},
      {t:'Sessional Marks',i:'pencil-square',sub:[['Marks Entry Status','marks_control.html#status'],['Semester Lock/Unlock','marks_control.html#lock'],['Lock Schedule','marks_control.html#schedule']]},
      {t:'Results',i:'award',sub:[['Result Status Verification','results.html'],['Result Notifications','notifications.html'],['Award Lists','award_lists.html']]},
      {t:'Degree Printing',i:'mortarboard',h:'degrees.html'},
      {t:'Transcripts & DMC',i:'file-earmark-text',sub:[['MPhil Transcripts','transcripts.html#mphil'],['Duplicate Transcript','transcripts.html#duplicate'],['Revised Transcript','transcripts.html#revised'],['Detailed Marks Certificate','dmc.html']]},
      {t:'Fee Records',i:'cash-coin',sub:[['Fee Submission Records','fees.html'],['Issue / Verify Student Challans','fees.html#student_challans'],['College-wise Fee Schedule','fee_schedule.html'],['Financial Year Reports','fees.html#reports']]},
      {t:'Penalty Verification',i:'exclamation-triangle',h:'penalties.html'},
      {t:'Roll Number Slips',i:'card-text',h:'roll_number_slips.html'},
      {t:'PhD Notifications',i:'bell',h:'phd_notifications.html'},
      {t:'Administration',i:'gear',sub:[['Programs','administration.html#programs'],['Semesters','administration.html#semesters'],['Academic Sessions','administration.html#sessions']]},
      {t:'Audit Logs',i:'journal-text',h:'audit_logs.html'}
    ],
    college_admin:[
      {t:'Dashboard',i:'speedometer2',h:'dashboard.html'},
      {t:'Students',i:'people',h:'students.html'},
      {t:'Teachers',i:'person-badge',sub:[['Manage Teachers','teachers.html'],['Assign Teachers','teachers.html#assign']]},
      {t:'Courses',i:'book',sub:[['Manage Courses','courses.html'],['Course Assignments','courses.html#assignments']]},
      {t:'Semesters',i:'calendar3',h:'semesters.html'},
      {t:'Sessional Marks',i:'pencil-square',sub:[['Marks Entry Status','marks_monitoring.html#status'],['Marks Monitoring','marks_monitoring.html'],['Semester Lock/Unlock','lock_unlock.html']]},
      {t:'Cut Lists',i:'list-check',sub:[['Semester-wise','cutlists.html#semester'],['Theory','cutlists.html#theory'],['Practical','cutlists.html#practical']]},
      {t:'Roll Number Slips',i:'card-text',h:'roll_number_slips.html'},
      {t:'Results',i:'award',sub:[['Result Status','results.html'],['Award Lists','results.html#awardlists']]},
      {t:'Fee Records',i:'cash-coin',sub:[['College Fee Records','fee_records.html'],['Student Semester Challans','fee_records.html#student_challans'],['Submission Status','fee_records.html#status']]},
      {t:'Reports',i:'bar-chart',h:'reports.html'},
    ],
    teacher:[
      {t:'Dashboard',i:'speedometer2',h:'dashboard.html'},
      {t:'My Courses',i:'book',h:'courses.html'},
      {t:'Marks',i:'pencil-square',sub:[['Sessional Marks Entry','marks_entry.html'],['Marks Submission','marks_entry.html#submission'],['Marks Status','marks_status.html']]},
    ],
    student:[
      {t:'Dashboard',i:'speedometer2',h:'dashboard.html'},
      {t:'My Courses',i:'book',h:'courses.html'},
      {t:'Course Registration',i:'journal-plus',h:'registration.html'},
      {t:'Marks',i:'pencil-square',h:'marks.html'},
      {t:'Results',i:'award',h:'results.html'},
      {t:'DMC',i:'file-earmark-text',h:'dmc.html'},
      {t:'Roll Number Slip',i:'card-text',h:'roll_number_slip.html'},
      {t:'Fee Record',i:'cash-coin',h:'fee_record.html'},
      {t:'Transcript',i:'file-earmark-ruled',h:'transcript.html'},
    ]
  };
  var BADGES={Active:'success',Inactive:'secondary',Closed:'secondary',Upcoming:'info',Pending:'warning',Draft:'secondary',Submitted:'success',Locked:'danger',Unlocked:'success',
    Passed:'success',Promoted:'info',Failed:'danger','Failed-Passed':'warning',Incomplete:'warning',Generated:'info','Ready for Printing':'warning',Ready:'warning',
    Printed:'primary',Issued:'success',Verified:'success',Unverified:'warning',Mismatch:'danger',
    Overdue:'danger',Compiled:'success','In Progress':'warning',Available:'success','Not Available':'secondary',Imposed:'danger',Paid:'success',Waived:'info',
    Compliant:'success','Non-compliant':'danger',Provisional:'warning','Not Notified':'secondary','Final Notified':'success',Eligible:'success','Not Eligible':'danger',
    Registered:'success',Original:'secondary',Duplicate:'warning',Revised:'info',Updated:'info',Success:'success',Warning:'warning',Scheduled:'info',Unpaid:'warning','Not Issued':'secondary','Not Released':'secondary','Not Published':'secondary',Published:'success',Released:'success',Requested:'info',Short:'danger',Satisfactory:'success'};

  var root=document.body.dataset.root||'./';
  var page=['login','doc'].indexOf(document.body.dataset.page)>-1;
  /* ---- real session lookup (synchronous so page scripts can rely on it) ---- */
  var SESSION=null,LIVE=false;
  (function(){if(page&&document.body.dataset.page==='login')return;
    try{var x=new XMLHttpRequest();x.open('GET','/api/me/',false);x.send();
      if(x.status===200){SESSION=JSON.parse(x.responseText);LIVE=true}
      else if(x.status===401){LIVE=true;SESSION=null}}catch(e){}})();
  function cookie(n){var m=document.cookie.match(new RegExp('(?:^|; )'+n+'=([^;]*)'));return m?decodeURIComponent(m[1]):''}
  var UPR=window.UPR={
    roles:ROLES,live:LIVE,
    getUser:function(){
      if(LIVE)return SESSION?{role:SESSION.folder,name:SESSION.name,username:SESSION.username,college:SESSION.college,photo:SESSION.photo}:null;
      return null},
    login:function(){location.href='/login/'},
    logout:function(){
      if(LIVE){var x=new XMLHttpRequest();x.open('POST','/logout/',false);x.setRequestHeader('X-CSRFToken',(cookie('upr_csrftoken')||cookie('csrftoken')));x.setRequestHeader('X-Requested-With','XMLHttpRequest');try{x.send()}catch(e){}location.href='/login/';return}
      location.href='/login/'},
    csrf:function(){return (cookie('upr_csrftoken')||cookie('csrftoken'))},
    post:function(url,payload){var x=new XMLHttpRequest();x.open('POST',url,false);x.setRequestHeader('Content-Type','application/json');x.setRequestHeader('X-CSRFToken',(cookie('upr_csrftoken')||cookie('csrftoken')));x.setRequestHeader('X-Requested-With','XMLHttpRequest');
      try{x.send(JSON.stringify(payload||{}))}catch(e){return {status:0,data:{ok:false,error:'Network error.'}}}var r={};try{r=JSON.parse(x.responseText)}catch(e){}return {status:x.status,data:r}},
    /* Send a write action to the backend. On success the page reloads so every table shows the saved data. */
    act:function(name,payload,okMsg,noReload){
      var x=new XMLHttpRequest();x.open('POST','/api/action/',false);
      x.setRequestHeader('Content-Type','application/json');x.setRequestHeader('X-CSRFToken',(cookie('upr_csrftoken')||cookie('csrftoken')));x.setRequestHeader('X-Requested-With','XMLHttpRequest');
      try{x.send(JSON.stringify(Object.assign({action:name},payload||{})))}catch(e){UPR.toast('Network error: could not reach the server.','danger');return false}
      var r={};try{r=JSON.parse(x.responseText)}catch(e){}
      if(x.status===401){location.href='/login/';return false}
      if(!r.ok){UPR.toast(r.error||'The request could not be completed.','danger');return false}
      if(noReload){UPR.toast(r.message||okMsg||'Saved.');return true}
      try{sessionStorage.setItem('upr_flash',JSON.stringify({m:r.message||okMsg||'Saved.'}))}catch(e){}
      location.reload();return true},
    badge:function(s){return '<span class="badge text-bg-'+(BADGES[s]||'secondary')+'">'+s+'</span>'},
    root:root,
    alert:function(msg,type,target){var el=document.createElement('div');el.className='alert alert-'+(type||'info')+' alert-dismissible fade show';
      el.innerHTML=msg+'<button type="button" class="btn-close" data-bs-dismiss="alert"></button>';(target||document.querySelector('.upr-main')).prepend(el)},
    confirm:function(opt,onYes){var id='uprConfirm',m=document.getElementById(id);if(m)m.remove();
      document.body.insertAdjacentHTML('beforeend','<div class="modal fade" id="'+id+'" tabindex="-1"><div class="modal-dialog"><div class="modal-content"><div class="modal-header"><h5 class="modal-title">'+(opt.title||'Confirm action')+'</h5><button class="btn-close" data-bs-dismiss="modal"></button></div><div class="modal-body">'+(opt.message||'Are you sure?')+'</div><div class="modal-footer"><button class="btn btn-light border" data-bs-dismiss="modal">Cancel</button><button class="btn btn-'+(opt.type||'primary')+'" id="uprConfirmYes">'+(opt.yes||'Confirm')+'</button></div></div></div></div>');
      var inst=new bootstrap.Modal(document.getElementById(id));document.getElementById('uprConfirmYes').onclick=function(){inst.hide();onYes&&onYes()};inst.show()}
  };

  UPR.simpleModal=function(title,body){var id='uprSimple',m=document.getElementById(id);if(m)m.remove();
    document.body.insertAdjacentHTML('beforeend','<div class="modal fade" id="'+id+'" tabindex="-1"><div class="modal-dialog"><div class="modal-content"><div class="modal-header"><h5 class="modal-title">'+title+'</h5><button class="btn-close" data-bs-dismiss="modal"></button></div><div class="modal-body">'+body+'</div><div class="modal-footer"><button class="btn btn-light border" data-bs-dismiss="modal">Close</button></div></div></div></div>');
    new bootstrap.Modal(document.getElementById(id)).show()};
  function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}

  function buildNavbar(u){
    document.getElementById('app-navbar').innerHTML=
    '<nav class="upr-navbar"><button class="toggle-btn" id="sidebarToggle" aria-label="Toggle menu"><i class="bi bi-list"></i></button>'+
    '<div class="logo-ph" title="University logo placeholder"><img src="'+root+'assets/images/university_logo.png" alt="Logo"></div>'+
    '<div><div class="brand-title">University of Poonch Rawalakot</div><div class="brand-sub">Examination &amp; LMS Management</div></div>'+
    '<div class="dropdown ms-auto"><a href="#" class="user-box dropdown-toggle" data-bs-toggle="dropdown">'+
    '<span class="avatar"><i class="bi bi-person-fill"></i></span><span class="user-name-box"><div class="user-name">'+esc(u.name)+'</div><span class="role-badge">'+ROLES[u.role].label+(ROLES[u.role].sub?' · '+ROLES[u.role].sub:'')+'</span></span></a>'+
    '<ul class="dropdown-menu dropdown-menu-end"><li><span class="dropdown-item-text small text-muted">'+ROLES[u.role].label+'</span></li>'+
    '<li><hr class="dropdown-divider"></li><li><a class="dropdown-item" href="#" id="logoutBtn"><i class="bi bi-box-arrow-right me-2"></i>Logout</a></li></ul></div></nav>';
    if(u.photo){var avatar=document.querySelector('.upr-navbar .avatar');avatar.innerHTML='<img src="'+esc(u.photo)+'" alt="">'}
    var profileItem=document.createElement('li');profileItem.innerHTML='<a class="dropdown-item" href="/profile/"><i class="bi bi-person-gear me-2"></i>Profile &amp; account</a>';
    var menu=document.querySelector('.upr-navbar .dropdown-menu');menu.insertBefore(profileItem,menu.lastElementChild);
    document.getElementById('logoutBtn').onclick=function(e){e.preventDefault();UPR.logout()};
    document.getElementById('sidebarToggle').onclick=function(){
      if(window.innerWidth<992)document.body.classList.toggle('sidebar-open');
      else document.body.classList.toggle('sidebar-collapsed')};
  }

  function buildSidebar(u){
    var base=root+'templates/'+ROLES[u.role].folder+'/',cur=location.pathname.split('/').pop()||'',html='<ul>';
    MENUS[u.role].forEach(function(m){
      if(m.sub){
        html+='<li data-file="'+m.sub.map(function(s){return s[1].split('#')[0]}).join(' ')+'"><a href="#" class="has-sub"><i class="bi bi-'+m.i+'"></i><span>'+m.t+'</span><i class="bi bi-chevron-right caret"></i></a><ul class="submenu">';
        m.sub.forEach(function(s){html+='<li><a href="'+base+s[1]+'" data-href="'+s[1]+'">'+s[0]+'</a></li>'});
        html+='</ul></li>';
      }else html+='<li class="'+(m.h===cur?'active':'')+'"><a href="'+base+m.h+'">'+'<i class="bi bi-'+m.i+'"></i><span>'+m.t+'</span></a></li>';
    });
    var sb=document.getElementById('app-sidebar');sb.className='upr-sidebar';sb.innerHTML=html+'</ul>';
    sb.querySelectorAll('a.has-sub').forEach(function(a){a.onclick=function(e){e.preventDefault();a.parentElement.classList.toggle('open')}});
    sb.querySelectorAll('.submenu a').forEach(function(a){a.addEventListener('click',function(){if(window.innerWidth<992&&a.dataset.href.split('#')[0]!==cur)return;if(window.innerWidth<992)document.body.classList.remove('sidebar-open')})});
    function mark(){var h=location.hash,anyOpen=false;
      sb.querySelectorAll('li[data-file]').forEach(function(li){var links=[].slice.call(li.querySelectorAll('.submenu a')),same=links.filter(function(a){return a.dataset.href.split('#')[0]===cur}),hit=null;
        links.forEach(function(a){a.classList.remove('active')});
        if(same.length){hit=same.filter(function(a){return (a.dataset.href.split('#')[1]?'#'+a.dataset.href.split('#')[1]:'')===h})[0]||(!h?same[0]:null);
          if(!hit)hit=same.filter(function(a){return a.dataset.href.indexOf('#')<0})[0]||same[0];
          hit.classList.add('active');li.classList.add('open')}});}
    mark();window.addEventListener('hashchange',mark);
    document.body.insertAdjacentHTML('beforeend','<div class="sidebar-backdrop" onclick="document.body.classList.remove(\'sidebar-open\')"></div>');
  }

  document.addEventListener('DOMContentLoaded',function(){
    if(page)return;
    var u=UPR.getUser();
    if(!u){location.href='/login/?next='+encodeURIComponent(location.pathname);return}
    buildNavbar(u);buildSidebar(u);
    var f=document.getElementById('app-footer');f.className='upr-footer';
    f.textContent='University of Poonch Rawalakot | Examination & LMS Management System';
    try{var fl=sessionStorage.getItem('upr_flash');if(fl){sessionStorage.removeItem('upr_flash');setTimeout(function(){UPR.toast&&UPR.toast(JSON.parse(fl).m,'success')},150)}}catch(e){}
    var need=document.body.dataset.role;
    if(need&&need!==u.role){
      var main=document.querySelector('.upr-main');
      main.innerHTML='<div class="alert alert-danger"><i class="bi bi-shield-exclamation me-2"></i><b>Permission denied.</b> This page is for '+ROLES[need].label+' only. </div>';
    }
  });
})();
