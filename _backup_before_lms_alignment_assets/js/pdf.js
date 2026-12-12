/* Direct PDF download (A4, vector text) for DMC, Transcript and Roll Number Slip - Student Portal.
   Self-contained (no external library, works offline). Layout mirrors the printable documents in documents.js.
   Depends on main.js (UPR), data.js (DATA). Fictional sample data only. */
(function(){
var U=window.UPR,D=window.DATA;
var W=595.28,H=841.89,M=39.68,CW=W-2*M,PT=0.75; /* page, margin (14 mm), content width, px -> pt */
var FONTS={r:'',b:'bold ',i:'italic '};
var ctx=null;try{ctx=document.createElement('canvas').getContext('2d')}catch(e){}
function mw(s,f,sz,cs){var w;
  if(ctx){ctx.font=FONTS[f||'r']+'100px "Times New Roman",Times,"Liberation Serif",serif';w=ctx.measureText(s).width*sz/100}
  else w=s.length*sz*0.5;
  return w+(cs||0)*s.length}
var WIN={0x2014:0x97,0x2013:0x96,0x2019:0x92,0x2018:0x91,0x201C:0x93,0x201D:0x94,0x2022:0x95};
function enc(s){var o='',i,c,ch;s=String(s==null?'':s);
  for(i=0;i<s.length;i++){c=s.charCodeAt(i);if(WIN[c])c=WIN[c];else if(c>255||c<32)c=c===10?32:63;
    ch=String.fromCharCode(c);o+=(ch==='('||ch===')'||ch==='\\')?'\\'+ch:ch}
  return o}
function rgb(h){h=(h||'#000000').replace('#','');return [0,2,4].map(function(i){return (parseInt(h.substr(i,2),16)/255).toFixed(3)}).join(' ')}
function n2(v){return (Math.round(v*100)/100).toString()}

function Doc(title){this.title=title||'Document';this.pages=[];this.imgs=[];this.addPage()}
Doc.prototype.addPage=function(){this.s=[];this.pages.push(this.s);this.y=M;return this};
Doc.prototype.ensure=function(h){if(this.y+h>H-M){this.addPage();return true}return false};
Doc.prototype.wrap=function(str,w,f,sz){str=String(str==null?'':str);var words=str.split(/\s+/),lines=[],cur='';
  words.forEach(function(wd){var t=cur?cur+' '+wd:wd;if(cur&&mw(t,f,sz)>w){lines.push(cur);cur=wd}else cur=t});
  lines.push(cur);return lines};
/* text: x,y = left / top of the line; o: f (r|b|i), sz, al (l|c|r) inside width w, col, cs (char spacing) */
Doc.prototype.text=function(x,y,str,o){o=o||{};var f=o.f||'r',sz=o.sz||10.5,cs=o.cs||0,w=o.w,tw=mw(String(str),f,sz,cs),px=x;
  if(w!=null){if(o.al==='c')px=x+(w-tw)/2;else if(o.al==='r')px=x+w-tw}
  var base=H-(y+sz*0.8);
  this.s.push('q BT /F'+({r:1,b:2,i:3}[f])+' '+n2(sz)+' Tf '+rgb(o.col)+' rg '+(cs?n2(cs)+' Tc ':'')+n2(px)+' '+n2(base)+' Td ('+enc(str)+') Tj ET Q');return tw};
Doc.prototype.rect=function(x,y,w,h,o){o=o||{};var op=[];
  if(o.fill)op.push(rgb(o.fill)+' rg');if(o.stroke)op.push(rgb(o.stroke)+' RG '+n2(o.lw||0.5)+' w');if(o.dash)op.push('['+o.dash+'] 0 d');
  op.push(n2(x)+' '+n2(H-y-h)+' '+n2(w)+' '+n2(h)+' re '+(o.fill&&o.stroke?'B':o.fill?'f':'S'));
  this.s.push('q '+op.join(' ')+' Q')};
Doc.prototype.line=function(x1,y1,x2,y2,lw,col){this.s.push('q '+rgb(col)+' RG '+n2(lw||0.5)+' w '+n2(x1)+' '+n2(H-y1)+' m '+n2(x2)+' '+n2(H-y2)+' l S Q')};

/* grid table: rows=[{cells:[{t,al,b,fill,span,f,col}],hdr:bool}], cw=column widths (pt) */
Doc.prototype.grid=function(rows,cw,x,o){o=o||{};var self=this,sz=o.sz||10,px=o.px||4.5,py=o.py||2.5,lh=sz*1.22,bc=o.bc||'#333333',hdrRows=[];
  function layout(r){var xx=x,ci=0,hh=0,out=[];
    r.cells.forEach(function(c){var span=c.span||1,w=0,k;for(k=0;k<span;k++)w+=cw[ci+k];
      var f=c.f||((c.b||c.th||r.hdr)?'b':'r'),lines=self.wrap(c.t,w-2*px,f,sz);hh=Math.max(hh,lines.length);
      out.push({x:xx,w:w,lines:lines,f:f,c:c});xx+=w;ci+=span});
    return {h:hh*lh+2*py,cells:out}}
  function draw(r,L){var y=self.y;
    L.cells.forEach(function(cl){var c=cl.c,fill=c.fill||(c.th?'#f0f0f0':(r.hdr?'#e6e6e6':null));
      self.rect(cl.x,y,cl.w,L.h,{fill:fill,stroke:bc,lw:0.5});
      cl.lines.forEach(function(ln,li){self.text(cl.x+px,y+py+li*lh+(lh-sz)/2,ln,{f:cl.f,sz:sz,al:c.al||(c.th?'l':(o.al||'l')),w:cl.w-2*px,col:c.col})})});
    self.y+=L.h}
  rows.forEach(function(r){if(r.hdr)hdrRows.push(r)});
  rows.forEach(function(r){var L=layout(r);
    if(self.ensure(L.h)&&!r.hdr&&o.repeat){hdrRows.forEach(function(h){draw(h,layout(h))})}
    draw(r,L)})};

/* key / value table. pairs: [[label,value],...]; n pairs per row; w total width */
Doc.prototype.kv=function(pairs,x,w,n){n=n||2;var th=0.17*w,td=(w-n*th)/n,cw=[],rows=[],i,k;
  for(k=0;k<n;k++){cw.push(th);cw.push(td)}
  for(i=0;i<pairs.length;i+=n){var cells=[];
    for(k=0;k<n;k++){var p=pairs[i+k];if(p){cells.push({t:p[0],th:1});cells.push({t:String(p[1]==null?'':p[1])})}else cells.push({t:'',span:2})}
    rows.push({cells:cells})}
  this.grid(rows,cw,x,{sz:10.5,bc:'#777777'})};

Doc.prototype.header=function(title,label,o){o=o||{};var y=this.y,ls=54,pad=8*PT;
  this.rect(M,y,ls,ls,{stroke:'#666666',lw:0.75,dash:'3 2'});
  this.text(M,y+ls/2-9,'University',{sz:8,al:'c',w:ls,col:'#666666'});this.text(M,y+ls/2+1,'Logo',{sz:8,al:'c',w:ls,col:'#666666'});
  var cx=M+ls,cwid=CW-2*ls;
  this.text(cx,y+8,'University of Poonch Rawalakot',{f:'b',sz:17,al:'c',w:cwid});
  if(!o.noSub)this.text(cx,y+8+17*1.3,'Office of the Controller of Examinations',{sz:10,al:'c',w:cwid,col:'#333333'});
  y+=ls+pad;this.line(M,y,W-M,y,1.5,'#000000');
  y+=14*PT+4;var tsz=14,tt=String(title).toUpperCase(),tw=mw(tt,'b',tsz,1);
  this.text(M,y,tt,{f:'b',sz:tsz,al:'c',w:CW,cs:1});
  if(label&&label!=='Original'){var lt=label.toUpperCase(),lw2=mw(lt,'r',10,2)+12,lx=M+(CW+tw)/2+12;
    this.rect(lx,y-1,lw2,tsz+2,{stroke:'#b00020',lw:1.5});this.text(lx,y+1.5,lt,{sz:10,col:'#b00020',cs:2,al:'c',w:lw2})}
  y+=tsz*1.25+3;this.line(M,y,W-M,y,0.75,'#000000');this.y=y+10*PT};
/* student photograph: the server stores every photo as a JPEG, which a PDF can embed as-is (DCTDecode) */
var PHOTOS={};
function jpegInfo(b){if(b.length<4||b.charCodeAt(0)!==255||b.charCodeAt(1)!==216)return null;var i=2,n=b.length,m;
  while(i+9<n){if(b.charCodeAt(i)!==255){i++;continue}m=b.charCodeAt(i+1);
    if(m===255){i++;continue}
    if(m>=192&&m<=207&&m!==196&&m!==200&&m!==204)return {h:(b.charCodeAt(i+5)<<8)|b.charCodeAt(i+6),w:(b.charCodeAt(i+7)<<8)|b.charCodeAt(i+8),c:b.charCodeAt(i+9)};
    if(m===216||m===1||(m>=208&&m<=215)){i+=2;continue}
    i+=2+((b.charCodeAt(i+2)<<8)|b.charCodeAt(i+3))}
  return null}
U.photoBytes=function(url){if(!url)return null;if(Object.prototype.hasOwnProperty.call(PHOTOS,url))return PHOTOS[url];var res=null;
  try{var x=new XMLHttpRequest();x.open('GET',url,false);x.overrideMimeType('text/plain; charset=x-user-defined');x.send();
    if(x.status===200){var t=x.responseText,parts=[],i,j,k=8192,chunk,a;
      for(i=0;i<t.length;i+=k){chunk=t.substr(i,k);a=new Array(chunk.length);for(j=0;j<chunk.length;j++)a[j]=chunk.charCodeAt(j)&255;parts.push(String.fromCharCode.apply(null,a))}
      var b=parts.join(''),inf=jpegInfo(b);if(inf&&inf.w&&inf.h&&(inf.c===1||inf.c===3)){inf.d=b;res=inf}}}catch(e){}
  PHOTOS[url]=res;return res};
Doc.prototype.photo=function(x,y,url){var im=url?U.photoBytes(url):null;
  if(im){var k=this.imgs.indexOf(im);if(k<0){k=this.imgs.length;this.imgs.push(im)}
    var sc=Math.max(72/im.w,72/im.h),dw=im.w*sc,dh=im.h*sc,dx=x+(72-dw)/2,dy=y+(72-dh)/2;
    this.s.push('q '+n2(x)+' '+n2(H-y-72)+' 72 72 re W n '+n2(dw)+' 0 0 '+n2(dh)+' '+n2(dx)+' '+n2(H-dy-dh)+' cm /Im'+(k+1)+' Do Q');
    this.rect(x,y,72,72,{stroke:'#1f4f86',lw:0.75});return}
  this.rect(x,y,72,72,{fill:'#2f6db5',stroke:'#1f4f86',lw:0.75});
  this.text(x,y+26,'Photograph',{sz:7.5,al:'c',w:72,col:'#ffffff'});this.text(x,y+36,'1 \u00D7 1 in',{sz:7.5,al:'c',w:72,col:'#ffffff'})};
Doc.prototype.infoBlock=function(pairs,photoUrl){var y0=this.y;this.kv(pairs,M,CW-72-14*PT,2);var y1=this.y;this.photo(W-M-72,y0,photoUrl);
  if(this.y<y0+72)this.y=y0+72;this.y+=4};
Doc.prototype.issue=function(){this.y+=12*PT;this.ensure(16);var w=this.text(M,this.y,'Issue Date: ',{sz:10.5});
  this.text(M+w,this.y,'DD / MM / YYYY (placeholder)',{f:'i',sz:10.5,col:'#777777'});this.y+=16};
Doc.prototype.sign=function(labels){this.y+=56*PT;this.ensure(30);var gap=20*PT,w=(CW-gap*(labels.length-1))/labels.length,y=this.y,self=this;
  labels.forEach(function(l,i){var x=M+i*(w+gap);self.line(x,y,x+w,y,0.75,'#000000');
    var lines=l.split('|');lines.forEach(function(t,k){self.text(x,y+3+k*12,t,{sz:10,al:'c',w:w})})});
  this.y=y+3+12*labels[0].split('|').length};
Doc.prototype.note=function(t,al){this.y+=14*PT;this.ensure(14);
  this.text(M,this.y,t,{f:'i',sz:8.5,al:al||'c',w:CW,col:'#555555'});this.y+=12};
Doc.prototype.gap=function(h){this.y+=h};

Doc.prototype.build=function(){var pages=this.pages,n=pages.length,objs=[],i;
  objs[1]='<< /Type /Catalog /Pages 2 0 R >>';
  var kids=[];for(i=0;i<n;i++)kids.push((6+2*i)+' 0 R');
  var xo=this.imgs.length?' /XObject << '+this.imgs.map(function(m,k){return '/Im'+(k+1)+' '+(7+2*n+k)+' 0 R'}).join(' ')+' >>':'';
  objs[2]='<< /Type /Pages /Kids ['+kids.join(' ')+'] /Count '+n+' >>';
  ['Times-Roman','Times-Bold','Times-Italic'].forEach(function(f,k){objs[3+k]='<< /Type /Font /Subtype /Type1 /BaseFont /'+f+' /Encoding /WinAnsiEncoding >>'});
  for(i=0;i<n;i++){var data=pages[i].join('\n');
    objs[6+2*i]='<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+W+' '+H+'] /Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >>'+xo+' >> /Contents '+(7+2*i)+' 0 R >>';
    objs[7+2*i]='<< /Length '+data.length+' >>\nstream\n'+data+'\nendstream'}
  var info=6+2*n;objs[info]='<< /Title ('+enc(this.title)+') /Producer (UPR Student Portal) >>';
  var last=info;this.imgs.forEach(function(m,k){objs[info+1+k]='<< /Type /XObject /Subtype /Image /Width '+m.w+' /Height '+m.h+' /ColorSpace /'+(m.c===1?'DeviceGray':'DeviceRGB')+' /BitsPerComponent 8 /Filter /DCTDecode /Length '+m.d.length+' >>\nstream\n'+m.d+'\nendstream';last=info+1+k});
  var out='%PDF-1.4\n%\u00E2\u00E3\u00CF\u00D3\n',off=[];
  for(i=1;i<=last;i++){off[i]=out.length;out+=i+' 0 obj\n'+objs[i]+'\nendobj\n'}
  var xr=out.length;out+='xref\n0 '+(last+1)+'\n0000000000 65535 f \n';
  for(i=1;i<=last;i++)out+=('0000000000'+off[i]).slice(-10)+' 00000 n \n';
  out+='trailer\n<< /Size '+(last+1)+' /Root 1 0 R /Info '+info+' 0 R >>\nstartxref\n'+xr+'\n%%EOF';
  var bytes=new Uint8Array(out.length);for(i=0;i<out.length;i++)bytes[i]=out.charCodeAt(i)&255;return bytes};

U.pdf={Doc:Doc,
  save:function(doc,filename){var bytes=doc.build(),blob=new Blob([bytes],{type:'application/pdf'});
    if(window.navigator&&navigator.msSaveOrOpenBlob){navigator.msSaveOrOpenBlob(blob,filename);return}
    var url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=filename;a.style.display='none';document.body.appendChild(a);a.click();
    setTimeout(function(){URL.revokeObjectURL(url);a.remove()},1500)}};

var NOTE='Sample document generated from fictional frontend demo data. Not an official university document.';
function colw(f){return f.map(function(v){return v*CW})}
function tcell(t,o){o=o||{};o.t=t;return o}

/* Detailed Marks Certificate - same content as DOC.dmc */
U.pdf.dmc=function(s,label){var r=D.record(s),res=D.resultOf(s),d=new Doc('DMC - '+s.roll),cr=0,tt=0,ob=0;
  r.courses.forEach(function(c){cr+=c.cr;if(c.total!=null){tt+=c.total;ob+=c.obt}});
  d.header('Detailed Marks Certificate',label);
  d.kv([['Student Name',s.name],['Father Name',s.father],['Roll Number',s.roll],['Registration No.',s.reg],['Program / Degree',s.program],['Discipline',s.disc],['College',s.college],['Academic Session',s.session],['Semester','Semester '+s.sem],['Result Status',res.dmc]],M,CW,2);
  d.gap(6);
  var rows=[{hdr:1,cells:['Sr.','Course Code','Course Title','Credit Hours','Total Marks','Obtained Marks','Grade'].map(function(t){return {t:t,al:'c'}})}];
  r.courses.forEach(function(c,i){rows.push({cells:[tcell(i+1,{al:'c'}),tcell(c.code,{al:'c'}),tcell(c.title,{al:'l'}),tcell(c.cr,{al:'c'}),tcell(c.total==null?'\u2014':c.total,{al:'c'}),tcell(c.obt==null?'\u2014':c.obt,{al:'c'}),tcell(c.grade,{al:'c'})]})});
  rows.push({cells:[tcell('Total',{span:3,b:1,al:'l'}),tcell(cr,{b:1,al:'c'}),tcell(tt||'\u2014',{b:1,al:'c'}),tcell(tt?ob:'\u2014',{b:1,al:'c'}),tcell('',{})]});
  d.grid(rows,colw([0.07,0.14,0.33,0.12,0.12,0.12,0.10]),M,{sz:10,al:'c',repeat:1});
  d.gap(8);
  var g=(r.gpa==null?'Satisfactory':r.gpa),c2=(r.cgpa==null?'Satisfactory':r.cgpa);
  d.kv([['GPA',g],['CGPA',c2],['Result',res.dmc]],M,CW,3);
  d.issue();d.sign(['Prepared By','Verified By','Controller of Examinations']);d.note(NOTE);return d};

/* Academic Transcript - same content as DOC.transcript */
U.pdf.transcript=function(s,label){var r=D.record(s),res=D.resultOf(s),m3=r.thesis,d=new Doc('Transcript - '+s.roll);
  d.header('Academic Transcript',label);
  d.infoBlock([['Student Name',s.name],['Father Name',s.father],['Roll Number',s.roll],['Registration No.',s.reg],['Program',s.program],['Discipline',s.disc],['College',s.college],['Semester','Semester '+s.sem]],s.photo);
  d.gap(4);
  var rows=[{hdr:1,cells:['Sr.','Course Code','Course Title','Credit Hours','Grade'].map(function(t){return {t:t,al:'c'}})}];
  r.courses.forEach(function(c,i){rows.push({cells:[tcell(i+1,{al:'c'}),tcell(c.code,{al:'c'}),tcell(c.title,{al:'l'}),tcell(c.cr,{al:'c'}),tcell(c.grade,{al:'c'})]})});
  d.grid(rows,colw([0.08,0.2,0.44,0.14,0.14]),M,{sz:10,al:'c',repeat:1});
  d.gap(8);
  if(m3)d.grid([{cells:[tcell('Academic Standing',{th:1}),tcell('Satisfactory'),tcell('Result',{th:1}),tcell('Promoted')]}],
    colw([0.25,0.25,0.17,0.33]),M,{sz:10.5,bc:'#777777'});
  else d.grid([{cells:[tcell('GPA',{th:1}),tcell(r.gpa),tcell('CGPA',{th:1}),tcell(r.cgpa)]}],
    colw([0.17,0.33,0.17,0.33]),M,{sz:10.5,bc:'#777777'});
  d.issue();d.sign(['Prepared By','Verified By','Controller of Examinations']);d.note(NOTE);return d};

/* Roll Number Slip - same content as DOC.slip */
U.pdf.slip=function(s,exam){var slip=s.slip||{};exam=exam||slip.exam||'Final Term Examination';var cs=D.enrolledOf(s).slice().sort(function(a,b){return a.code.localeCompare(b.code)}),slots=slip.timetable||[],d=new Doc('Roll Number Slip - '+s.roll);
  function slot(c){return slots.filter(function(x){return String(x.courseId)===String(c.id)||x.code===c.code})[0]||{}}
  d.header('Roll Number Slip','');
  d.infoBlock([['Student Name',s.name],['Father Name',s.father],['Roll Number',s.roll],['Registration No.',s.reg],['Program',s.program],['Semester','Semester '+s.sem],['College',s.college],['Academic Session',slip.session||s.session],['Examination',exam],['Slip Serial',slip.serial||'Pending'],['Issue Date',U.slipDate(slip.issued_on)],['Venue',slip.venue||'To be announced']],s.photo);
  d.gap(5);
  var rows=[{hdr:1,cells:['Sr.','Course Code','Registered Subject','Exam Date','Start Time'].map(function(t){return {t:t,al:'c'}})}];
  if(cs.length)cs.forEach(function(c,i){var x=slot(c);rows.push({cells:[tcell(i+1,{al:'c'}),tcell(c.code,{al:'c'}),tcell(c.title,{al:'l'}),tcell(U.slipDate(x.date),{al:'c'}),tcell(U.slipTime(x.time),{al:'c'})]})});
  else rows.push({cells:[tcell('No active registered subjects found.',{span:5,al:'c'})]});
  d.grid(rows,colw([0.07,0.16,0.37,0.20,0.20]),M,{sz:9.5,al:'c',repeat:1,bc:'#315b7d'});
  d.note('Bring this issued slip to every paper. Arrive at the venue at least 30 minutes before the listed start time.','l');
  d.sign(['Student Signature','Controller of Examinations']);return d};})();
