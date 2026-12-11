/* Degree printing (neutral placeholder format) */
(function(){
var U=window.UPR,D=window.DATA,P=U.pages,esc=U.esc,B=U.badge;
P.degrees=function(){var T;
 function doc(r,label){return U.docs.degree(D.students[r.idx],{label:label||'Original'})}
 function printIt(r){U.confirm({title:'Print confirmation',message:'Print the degree of <b>'+esc(r.name)+'</b> ('+esc(r.roll)+')? Printing status will be set to <b>Printed</b>.',yes:'Print degree'},function(){if(U.act('degree_print',{pk:r.pk},'',true)){r.print='Printed';T.draw();U.print(doc(r))}})}
 T=U.table({el:'#T1',scope:'#F1',rows:D.degrees,skeys:['roll','name','program','college'],cols:[{sr:1,t:'Sr. No.'},{t:'Roll Number',k:'roll'},{t:'Student Name',k:'name'},{t:'Program',k:'program'},{t:'Discipline',k:'disc'},{t:'College',k:'college'},{t:'Degree Eligibility',k:'elig',badge:1},{t:'Printing Status',k:'print',f:function(r){return r.print==='Printed'?B('Printed')+'':(r.print==='Ready'?B('Ready for Printing'):B('Pending'))}},
 {t:'Action',acts:[{a:'view',i:'person-lines-fill',t:'View student details'},{a:'prev',i:'file-earmark-richtext',t:'Degree preview',c:'secondary'},{a:'pr',i:'printer',t:'Print degree',c:'success',dis:function(r){return r.elig!=='Eligible'?'Student is not eligible for a degree':false}}]}],
 on:{view:function(r){var s=D.students[r.idx],res=D.resultOf(s),rec=D.record(s);U.detail('Student Details',[['Student Name',esc(r.name)],['Father Name',esc(s.father)],['Roll Number',esc(r.roll)],['Registration No.',esc(s.reg)],['Program',esc(r.program)],['Discipline',esc(r.disc)],['College',esc(r.college)],['Final Result',B(res.dmc)],['CGPA',rec.cgpa==null?'Satisfactory':rec.cgpa],['Degree Eligibility',B(r.elig)]])},
  prev:function(r){U.modal({title:'Degree Preview',size:'modal-xl',body:'<div class="doc-wrap">'+doc(r)+'</div>',buttons:[{t:'Print degree',i:'printer',fn:function(){if(r.elig!=='Eligible'){U.toast('Student is not eligible for a degree.','danger');return false}printIt(r)}}]})},
  pr:function(r){printIt(r)}}})};
})();
