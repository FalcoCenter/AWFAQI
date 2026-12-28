const $=id=>document.getElementById(id);
let activeDownloadUrl=null;
let ranks=[],latestMatrix=null,libraryMatrix=null,libraryRankMap=null,libraryOrder=null,libraryType="A";
const initialGrid=document.getElementById("rankGrid");if(initialGrid){initialGrid.innerHTML="";initialGrid.hidden=true;initialGrid.removeAttribute("data-search-results")}
const fallbackOrders=[4,5,6,7,8,9,10,18,20,30,40,50,60,70,80,90,100,200,300,400,500,600,700,800,900,1000];
function palette(n){return Array.from({length:n},(_,i)=>"hsl("+Math.round(i*360/n)+" 66% 72%)")}
function rankColor(rank,n){return palette(n)[Math.max(0,Math.min(n-1,Number(rank)-1))]||"#cbd5e1"}
function rankModeColor(rank,n,mode){if(mode==="bw")return "#FFFFFF";if(mode==="two")return Number(rank)%2===0?"#F5D58A":"#9CCBFF";return rankColor(rank,n)}
function hslHex(hsl){const m=hsl.match(/[\d.]+/g).map(Number);const h=m[0]/360,s=m[1]/100,l=m[2]/100;const a=s*Math.min(l,1-l);const f=n=>{const k=(n+h*12)%12;const color=l-a*Math.max(-1,Math.min(k-3,9-k,1));return Math.round(255*color).toString(16).padStart(2,"0")};return (f(0)+f(8)+f(4)).toUpperCase()}
function lines(m){const n=m.length;return [...m,...Array.from({length:n},(_,j)=>m.map(r=>r[j])),m.map((r,i)=>r[i]),m.map((r,i)=>r[n-1-i])]}
function matrixTable(m,mode="color",rankMap=null){const n=m.length;const cells=m.flatMap((row,i)=>row.map((v,j)=>{const rank=rankMap?.[i]?.[j]??Math.ceil(v/n);const color=rankModeColor(rank,n,mode);const style="background:"+color+";color:#111;border:1px solid #222;";return '<div class="matrix-cell" role="gridcell" style="'+style+'">'+String(v)+'</div>'}));const cellMin=Math.max(32,String(n*n).length*8+12);return '<div class="matrix-grid" role="grid" aria-label="المصفوفة '+n+' في '+n+'" style="--matrix-order:'+n+';--matrix-cell-min:'+cellMin+'px">'+cells.join("")+'</div>'}
function renderMatrix(m,target,mode="color",rankMap=null){if(!Array.isArray(m)||!m.length)throw Error("صيغة المصفوفة غير صحيحة.");target.innerHTML=matrixTable(m,mode,rankMap)}
function parseMatrix(id){const value=JSON.parse($(id).value);if(!Array.isArray(value)||!value.length||value.some(row=>!Array.isArray(row)||row.length!==value.length))throw Error("يجب إدخال مصفوفة مربعة بصيغة JSON.");return value}
function extractUploadedMatrix(data,kind){
 const matrix=Array.isArray(data)?data:(data?.matrix||data?.[kind]||data?.data);
 if(!Array.isArray(matrix)||!matrix.length||matrix.some(row=>!Array.isArray(row)||row.length!==matrix.length))throw Error("ملف JSON يجب أن يحتوي مصفوفة مربعة في الحقل matrix أو "+kind+".");
 const n=matrix.length;
 if(matrix.some(row=>row.some(v=>!Number.isInteger(v))))throw Error("يجب أن تحتوي المصفوفة على أعداد صحيحة فقط.");
 if(data&&!Array.isArray(data)&&data.rank!==undefined&&Number(data.rank)!==n)throw Error("بُعد المصفوفة لا يطابق قيمة rank داخل الملف.");
 if(data&&!Array.isArray(data)&&data.section&&String(data.section).toUpperCase()!==kind)throw Error("هذا الملف مخصص للقسم "+data.section+" وليس "+kind+".");
 if(data&&!Array.isArray(data)&&Array.isArray(data.size)&&(Number(data.size[0])!==n||Number(data.size[1])!==n))throw Error("بيانات size داخل الملف لا تطابق أبعاد المصفوفة.");
 return matrix;
}
function bindMatrixUpload(kind){
 const btn=$("upload"+kind+"Btn"),file=$("upload"+kind+"File"),status=$(kind.toLowerCase()+"UploadStatus"),target=$(kind.toLowerCase()+"Input");
 if(!btn||!file||!status||!target)return;
 btn.addEventListener("click",()=>file.click());
 file.addEventListener("change",async()=>{
  const selected=file.files?.[0];if(!selected)return;
  try{
   if(!/\.json$/i.test(selected.name)&&selected.type!=="application/json")throw Error("اختر ملفًا بصيغة JSON.");
   const parsed=JSON.parse(await selected.text());
   const matrix=extractUploadedMatrix(parsed,kind);
   target.value=JSON.stringify(matrix);target.dataset.userEdited="true";delete target.dataset.repositoryLoadedRank;$("orderInput").value=matrix.length;
   status.textContent=selected.name+" · "+matrix.length+"×"+matrix.length;status.classList.add("loaded");
   const other=kind==="R"?$("qInput"):$("rInput");
   try{const otherMatrix=JSON.parse(other.value);if(otherMatrix.length!==matrix.length)status.textContent+=" · تنبيه: بُعد "+(kind==="R"?"Q":"R")+" مختلف";}catch{}
   $("resultStatus").textContent="تم تحميل "+kind+"؛ جاهز للتدقيق";$("resultStatus").className="status-chip";
  }catch(err){status.textContent="تعذر التحميل: "+err.message;status.classList.remove("loaded");}
  finally{file.value="";}
 });
}
bindMatrixUpload("R");bindMatrixUpload("Q");
const loadRepoBtn=$("loadRepositoryMatricesBtn");
loadRepoBtn?.addEventListener("click",async()=>{
 const n=Number($("orderInput").value);
 if(!Number.isInteger(n)||n<2||n>1000){$("resultStatus").textContent="أدخل بُعدًا صحيحًا أولًا";$("resultStatus").className="status-chip fail";return;}
 loadRepoBtn.disabled=true;loadRepoBtn.textContent="جارٍ تحميل R وQ…";
 try{
  await ensureRepositoryMatrices(n,true);
  $("resultStatus").textContent="تم تحميل R وQ للرتبة "+n+" من المكتبة";
  $("resultStatus").className="status-chip pass";
 }catch(e){
  $("resultStatus").textContent="تعذر تحميل المصفوفتين";
  $("resultStatus").className="status-chip fail";
  $("auditOutput").innerHTML='<div class="audit-line bad">'+e.message+'</div>';
 }finally{loadRepoBtn.disabled=false;loadRepoBtn.textContent="تحميل R وQ من المكتبة ↓";}
});
["rInput","qInput"].forEach(id=>$(id)?.addEventListener("input",()=>{const field=$(id);field.dataset.userEdited="true";delete field.dataset.repositoryLoadedRank;}));
function isPermutation(a,n){return a.length===n&&new Set(a).size===n&&a.every(v=>Number.isInteger(v)&&v>=1&&v<=n)}
function setExportEnabled(on){["downloadJson","downloadCsv","downloadXlsx","downloadPng","downloadSvg","downloadPdf"].forEach(id=>{const el=$(id);if(el)el.disabled=!on})}
function updateExportSelection(){
 const key=$("exportMatrixType").value;
 const ready=Boolean(latestMatrix&&Array.isArray(latestMatrix[key]));
 const allowed=ready&&(key!=="A"||Boolean(latestMatrix.passed_full_audit));
 setExportEnabled(allowed);
 if(ready){
  const title=key==="A"?"الوفق النهائي A":key==="R"?"مصفوفة الرتب R":"مصفوفة المواضع Q";
  const heading=$("matrixOutput").closest(".result-panel")?.querySelector(".result-head b");
  if(heading)heading.textContent="معاينة "+title;
  renderMatrix(latestMatrix[key],$("matrixOutput"),$("exportColorMode").value,latestMatrix.R);
  $("resultStatus").textContent=key==="A"?(latestMatrix.passed_full_audit?"A اجتازت التدقيق الكامل":"A غير متاحة للتصدير قبل اجتياز التدقيق"):"تم عرض "+title+"؛ التصدير متاح";
  $("resultStatus").className="status-chip "+(allowed?"pass":"fail");
 }else{
  const heading=$("matrixOutput").closest(".result-panel")?.querySelector(".result-head b");
  if(heading)heading.textContent="معاينة المصفوفة";
  $("matrixOutput").innerHTML='<div class="empty-state"><span>✧</span><p>المصفوفة المحددة غير متاحة</p></div>';
 }
}
async function ensureRepositoryMatrices(n,forceReload=false){
 async function ensure(kind){
  const id=kind.toLowerCase()+"Input",status=$(kind.toLowerCase()+"UploadStatus"),field=$(id);
  let current=null;
  try{current=parseMatrix(id);if(!forceReload&&current.length===n&&(field.dataset.userEdited==="true"||field.dataset.repositoryLoadedRank===String(n)))return current;}catch{}
  if(!forceReload&&field.dataset.userEdited==="true")throw Error("مصفوفة "+kind+" التي أدخلتها يدويًا لا تطابق البُعد "+n+"؛ راجعها أو ارفع ملفًا صحيحًا.");
  const url="data/matrices/"+kind+"/"+kind+"_"+n+".json?v=20261228-auto-rq1";
  const response=await fetch(url,{cache:"no-store"});
  if(!response.ok)throw Error("لم يتم العثور على ملف "+kind+" للرتبة "+n+" في مكتبة المستودع (HTTP "+response.status+"). يمكنك استخدام رفع JSON يدويًا.");
  const data=await response.json();
  const matrix=extractUploadedMatrix(data,kind);
  if(matrix.length!==n)throw Error("بُعد ملف "+kind+" في المستودع لا يطابق الرتبة المطلوبة.");
  field.value=JSON.stringify(matrix);field.dataset.userEdited="false";field.dataset.repositoryLoadedRank=String(n);
  if(status){status.textContent=kind+"_"+n+".json · تم التحميل من المكتبة";status.classList.add("loaded");}
  return matrix;
 }
 const [R,Q]=await Promise.all([ensure("R"),ensure("Q")]);
 $("resultStatus").textContent="تم تحميل R وQ من مكتبة المستودع";
 $("resultStatus").className="status-chip pass";
 return {R,Q};
}
async function auditAndBuild(){$("saveExperiment").disabled=true;$("approveCandidateBtn").disabled=true;lastSavedExperimentId=null;const n=Number($("orderInput").value);try{if(!Number.isInteger(n)||n<2||n>1000)throw Error("اختر بُعدًا صحيحًا من 2 إلى 1000.");const loaded=await ensureRepositoryMatrices(n);const R=loaded.R,Q=loaded.Q;if(R.length!==n||Q.length!==n)throw Error("بُعد R وQ يجب أن يطابق n.");if([...R,...Q].some(row=>row.some(v=>!Number.isInteger(v))))throw Error("يجب أن تحتوي R وQ على أعداد صحيحة فقط.");const Rvalid=lines(R).every(line=>isPermutation(line,n));const qTarget=n*(n+1)/2;const Qvalid=lines(Q).every(line=>line.reduce((a,b)=>a+b,0)===qTarget)&&Q.every(row=>row.every(v=>Number.isInteger(v)&&v>=1&&v<=n));const perRank=Array.from({length:n},(_,k)=>Q.flatMap((row,i)=>row.filter((v,j)=>R[i][j]===k+1))).every(values=>values.length===n&&isPermutation(values,n));const A=R.map((row,i)=>row.map((v,j)=>n*(v-1)+Q[i][j]));const all=A.flat();const unique=new Set(all).size===n*n&&all.every(v=>Number.isInteger(v)&&v>=1&&v<=n*n);const magic=n*(n*n+1)/2;const Amagic=lines(A).every(line=>line.reduce((a,b)=>a+b,0)===magic);const noRankRepeats=lines(R).every(line=>new Set(line).size===n);const checks=[["صفوف وأعمدة وقطرا R تبديلات للأعداد 1..n",Rvalid],["مجاميع صفوف وأعمدة وقطري Q تساوي n(n+1)/2",Qvalid],["قيم Q من 1 إلى n وتستخدم كل موضع مرة داخل كل رتبة في R",perRank],["A تحتوي الأعداد 1..n² مرة واحدة",unique],["مجاميع صفوف وأعمدة وقطري A تساوي الثابت السحري",Amagic],["لا تتكرر أي رتبة في صف أو عمود أو قطر في A",noRankRepeats]];latestMatrix={order:n,R,Q,A,checks:checks.map(([label,ok])=>({label,ok})),magic_constant:magic,passed_full_audit:checks.every(x=>x[1])};$("exportMatrixType").value="A";updateExportSelection();$("auditOutput").innerHTML=checks.map(([label,ok])=>'<div class="audit-line '+(ok?"ok":"bad")+'">'+(ok?"✓":"✕")+' '+label+'</div>').join("");const passed=checks.every(x=>x[1]);$("resultStatus").textContent=passed?"اجتاز الفحوص الأولية":"يحتاج مراجعة";$("resultStatus").className="status-chip "+(passed?"pass":"fail");updateExportSelection();if(!passed){$("saveExperiment").disabled=true;$("approveCandidateBtn").disabled=true;lastSavedExperimentId=null}}catch(e){$("resultStatus").textContent="خطأ في المدخلات";$("resultStatus").className="status-chip fail";$("auditOutput").innerHTML='<div class="audit-line bad">'+e.message+'</div>';latestMatrix=null;setExportEnabled(false);$("saveExperiment").disabled=true;$("approveCandidateBtn").disabled=true;lastSavedExperimentId=null}}
async function downloadBlob(blob,name,areaId="exportDownloadArea"){
 if(!(blob instanceof Blob))blob=new Blob([blob],{type:"application/octet-stream"});
 if(navigator.msSaveOrOpenBlob){navigator.msSaveOrOpenBlob(blob,name);return "download-started";}
 if(typeof URL==="undefined"||typeof URL.createObjectURL!=="function")throw Error("هذا المتصفح لا يدعم تنزيل الملفات الآمن؛ افتح أوفاقي في Chrome أو Firefox.");
 const area=$(areaId)||$("exportDownloadArea")||$("auditOutput");
 if(activeDownloadUrl){try{URL.revokeObjectURL(activeDownloadUrl)}catch{}}
 activeDownloadUrl=URL.createObjectURL(blob);
 const a=document.createElement("a");
 a.href=activeDownloadUrl;a.download=name;a.textContent="اضغط هنا لتنزيل الملف: "+name;
 a.className="btn btn-primary";a.style.display="inline-flex";a.style.margin="8px 0";
 const note=document.createElement("div");note.className="audit-line";
 note.textContent="اضغط رابط التنزيل أعلاه مباشرة. لا تفتح الرابط في نافذة جديدة.";
 area.replaceChildren(a,note);
 return "link-ready";
}
async function download(name,content,mime,areaId="exportDownloadArea"){return downloadBlob(new Blob([content],{type:mime}),name,areaId)}
async function exportXlsx(matrix,name,rankMap,mode,areaId="exportDownloadArea"){
 if(!window.XLSX){throw Error("مكتبة XLSX غير متاحة حاليًا؛ تحقق من اتصال الإنترنت ثم أعد المحاولة.")}
 const n=matrix.length,ws=XLSX.utils.aoa_to_sheet(matrix);
 ws["!cols"]=Array.from({length:n},()=>({wch:Math.max(6,String(n*n).length+2)}));
 ws["!rows"]=Array.from({length:n},()=>({hpt:24}));
 for(let r=0;r<n;r++)for(let c=0;c<n;c++){
  const cell=ws[XLSX.utils.encode_cell({r,c})];if(!cell)continue;
  const rank=rankMap?rankMap[r][c]:Math.ceil(matrix[r][c]/n);
  const color=rankModeColor(rank,n,mode).replace("#","").toUpperCase();
  cell.s={fill:{patternType:"solid",fgColor:{rgb:color}},font:{color:{rgb:"111111"},bold:true},alignment:{horizontal:"center",vertical:"center"},border:{top:{style:"thin",color:{rgb:"333333"}},bottom:{style:"thin",color:{rgb:"333333"}},left:{style:"thin",color:{rgb:"333333"}},right:{style:"thin",color:{rgb:"333333"}}}};
 }
 const wb=XLSX.utils.book_new();XLSX.utils.book_append_sheet(wb,ws,"Matrix");
 const bytes=XLSX.write(wb,{bookType:"xlsx",type:"array"});
 await downloadBlob(new Blob([bytes],{type:"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}),name,areaId);
}
async function exportPng(matrix,name,rankMap,mode,areaId="exportDownloadArea"){
 const n=matrix.length,cell=Math.max(32,Math.min(72,900/n)),pad=24,canvas=document.createElement("canvas");
 canvas.width=n*cell+pad*2;canvas.height=n*cell+pad*2;
 const ctx=canvas.getContext("2d");if(!ctx)throw Error("تعذر إنشاء صورة PNG على هذا المتصفح.");
 ctx.fillStyle="#fff";ctx.fillRect(0,0,canvas.width,canvas.height);
 ctx.textAlign="center";ctx.textBaseline="middle";ctx.font="600 "+Math.max(10,Math.min(24,cell*.34))+"px Arial";
 matrix.forEach((row,r)=>row.forEach((v,c)=>{
  const x=pad+c*cell,y=pad+r*cell,rank=rankMap?rankMap[r][c]:Math.ceil(v/n);
  ctx.fillStyle=rankModeColor(rank,n,mode);ctx.fillRect(x,y,cell,cell);
  ctx.strokeStyle="#111";ctx.lineWidth=mode==="bw"?1.5:1;ctx.strokeRect(x,y,cell,cell);
  ctx.fillStyle="#111";ctx.fillText(String(v),x+cell/2,y+cell/2);
 }));
 const blob=await new Promise((resolve,reject)=>{if(canvas.toBlob){canvas.toBlob(value=>value?resolve(value):reject(Error("تعذر تجهيز صورة PNG.")),"image/png");}else{try{const raw=atob(canvas.toDataURL("image/png").split(",")[1]),bytes=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);resolve(new Blob([bytes],{type:"image/png"}));}catch(e){reject(e);}}});await downloadBlob(blob,name);
}
async function exportSvg(matrix,name,rankMap,mode,areaId="exportDownloadArea"){
 const n=matrix.length,cell=64,pad=18,w=n*cell+pad*2,h=n*cell+pad*2;
 const parts=['<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'">','<rect width="100%" height="100%" fill="#fff"/>'];
 matrix.forEach((row,r)=>row.forEach((v,c)=>{
  const x=pad+c*cell,y=pad+r*cell,rank=rankMap?rankMap[r][c]:Math.ceil(v/n);
  const fill=rankModeColor(rank,n,mode);
  parts.push('<rect x="'+x+'" y="'+y+'" width="'+cell+'" height="'+cell+'" fill="'+fill+'" stroke="#111" stroke-width="1.5"/>');
  parts.push('<text x="'+(x+cell/2)+'" y="'+(y+cell/2)+'" dominant-baseline="middle" text-anchor="middle" font-family="Arial,sans-serif" font-size="22" font-weight="600" fill="#111">'+v+'</text>');
 }));
 parts.push("</svg>");await downloadBlob(new Blob([parts.join("")],{type:"image/svg+xml;charset=utf-8"}),name,areaId);
}
async function exportPdf(matrix,name,rankMap,mode,areaId="exportDownloadArea"){
 const PDF=window.jspdf&&window.jspdf.jsPDF;if(!PDF)throw Error("مكتبة PDF لم تُحمّل. تحقق من الاتصال بالإنترنت ثم أعد المحاولة.");
 const n=matrix.length,cell=Math.max(4,Math.min(42,720/n)),pad=24,size=n*cell+pad*2;
 const doc=new PDF({orientation:"portrait",unit:"pt",format:[size,size],compress:true});
 doc.setLineWidth(mode==="bw"?0.8:0.35);doc.setFont("helvetica","normal");
 matrix.forEach((row,r)=>row.forEach((v,c)=>{
  const x=pad+c*cell,y=pad+r*cell,rank=rankMap?rankMap[r][c]:Math.ceil(v/n);
  const hex=rankModeColor(rank,n,mode).replace("#","");doc.setFillColor(parseInt(hex.slice(0,2),16),parseInt(hex.slice(2,4),16),parseInt(hex.slice(4,6),16));
  doc.setDrawColor(25,25,25);doc.rect(x,y,cell,cell,"FD");
  doc.setTextColor(17,17,17);doc.setFontSize(Math.max(3,Math.min(18,cell*.36)));doc.text(String(v),x+cell/2,y+cell/2,{align:"center",baseline:"middle"});
 }));
 await downloadBlob(doc.output("blob"),name,areaId);
}
function searchLibrary(){const raw=$("rankSearch").value.trim(),n=Number(raw);if(!raw||!Number.isInteger(n)||n<2){$("rankGrid").hidden=true;$("rankGrid").removeAttribute("data-search-results");$("libraryView").hidden=true;$("libraryNote").textContent="أدخل بُعدًا صحيحًا مثل 18 أو 100 ثم اضغط بحث.";return}const found=ranks.some(x=>Number(x.order??x.rank)===n)||fallbackOrders.includes(n);$("libraryEmpty").hidden=true;$("rankGrid").hidden=false;$("rankGrid").setAttribute("data-search-results","true");$("rankGrid").innerHTML="";$("libraryView").hidden=true;if(!found){$("rankGrid").innerHTML='<div class="empty">لا يوجد سجل لهذا البُعد في فهرس المشروع.</div>';return}const type=$("matrixType").value;libraryOrder=n;libraryType=type;$("rankGrid").innerHTML='<button class="rank-card" id="openSearchedMatrix"><b>'+n+' × '+n+'</b><small>'+(type==="R"?"مصفوفة الرتب R":type==="Q"?"مصفوفة المواضع Q":"الوفق النهائي A")+'</small><span class="card-tag">اضغط لتحميل المصفوفة</span></button>';$("openSearchedMatrix").addEventListener("click",()=>loadMatrix(n,type));$("libraryNote").textContent="عُثر على سجل البُعد "+n+". لن تُحمّل المصفوفة إلا عند فتح نتيجة البحث."}
async function loadMatrix(n,type){
 $("libraryView").hidden=false;$("libraryTitle").textContent=type+" — "+n+" × "+n;$("libraryFileStatus").textContent="جارٍ التحميل";["libraryJson","libraryCsv","libraryPng","libraryXlsx","librarySvg","libraryPdf"].forEach(id=>$(id).disabled=true);
 try{
  if(!apiBase())throw Error("خادم Python غير مربوط بعد. لا تُعرض ملفات R/Q/A من مستودع عام حتى لا تتجاوز الصلاحيات.");
  const scopedToken=sessionStorage.getItem("awfaqiScopedToken")||"";
  let scopedScope=null;try{scopedScope=JSON.parse(sessionStorage.getItem("awfaqiScopedScope")||"null")}catch{}
  let res;
  if(scopedToken){
   if(!scopedScope||Number(scopedScope.order)!==n||scopedScope.file_kind!==type)throw Error("رمز الوصول الحالي مخصص لملف آخر؛ اطلب إذنًا مطابقًا لهذا البُعد ونوع المصفوفة.");
   res=await fetch(apiBase()+"/access/files/"+n+"/"+type,{headers:{Authorization:"Bearer "+scopedToken}});
  }else if(apiToken()){
   res=await fetch(apiBase()+"/files/"+n+"/"+type,{headers:{Authorization:"Bearer "+apiToken()}});
  }else throw Error("يلزم إذن صالح لهذا الملف؛ سجّل الدخول أو اطلب الوصول ثم أدخل رمز الموافقة.");
  if(!res.ok)throw Error("الخادم رفض الوصول إلى الملف (HTTP "+res.status+")");
  if(scopedToken&&scopedScope.action==="download"){
   const blob=await res.blob();await downloadBlob(blob,type+"-n"+n+".json","libraryDownloadArea");
   $("libraryFileStatus").textContent="الملف جاهز للتنزيل";$("libraryNote").textContent="تم تجهيز تنزيل "+type+" للبعد "+n+". اضغط رابط التنزيل الظاهر أسفل المصفوفة.";
   return;
  }
  const data=await res.json();libraryMatrix=data.matrix||data[type]||data;libraryOrder=n;libraryType=type;
  libraryRankMap=type==="R"?libraryMatrix:(type==="A"?(data.R||libraryMatrix.map(row=>row.map(v=>Math.floor((v-1)/n)+1))):null);
  if(type==="Q"&&apiToken()){try{const rd=await apiCall("/files/"+n+"/R");libraryRankMap=rd.matrix||rd.R||rd}catch{libraryRankMap=null}}
  if(type==="Q"&&!libraryRankMap){$("libraryColorMode").value="bw";$("libraryNote").textContent="تم تحميل Q. لعرض ألوان الرتب يلزم توفر R للبعد نفسه؛ عُرضت المصفوفة بالأبيض والأسود.";}renderMatrix(libraryMatrix,$("libraryMatrix"),$("libraryColorMode").value,libraryRankMap);["libraryJson","libraryCsv","libraryPng","libraryXlsx","librarySvg","libraryPdf"].forEach(id=>$(id).disabled=false);
  $("libraryFileStatus").textContent="تم التحميل";if(!(type==="Q"&&!libraryRankMap))$("libraryNote").textContent="تم تحميل "+type+" للبعد "+n+" من الخادم المحمي.";
 }catch(e){libraryMatrix=null;libraryRankMap=null;$("libraryFileStatus").textContent="البيانات غير متاحة";$("libraryMatrix").innerHTML='<div class="empty">'+e.message+'</div>';$("libraryNote").textContent="يتطلب تحميل الملف خادمًا متصلًا وإذنًا صالحًا."}
}
$("buildBtn").addEventListener("click",()=>{auditAndBuild()});
$("exportColorMode").addEventListener("change",()=>{if(latestMatrix)updateExportSelection()});
$("exportMatrixType").addEventListener("change",updateExportSelection);
function selectedExport(){if(!latestMatrix)throw Error("لا توجد مصفوفة جاهزة للتصدير.");const key=$("exportMatrixType").value;if(!latestMatrix[key])throw Error("المصفوفة المحددة غير متاحة.");if(key==="A"&&!latestMatrix.passed_full_audit)throw Error("لا يمكن تصدير A قبل اجتياز التدقيق الكامل؛ يمكنك تصدير R أو Q بشكل مستقل.");return {key,matrix:latestMatrix[key],rankMap:latestMatrix.R,name:"AWFAQI-"+key+"-n"+latestMatrix.order,mode:$("exportColorMode").value}}
async function runExport(action){try{const result=await action();$("resultStatus").textContent=result==="shared"?"تمت مشاركة الملف":"تم تجهيز الملف؛ استخدم رابط التنزيل الظاهر أسفل أدوات التصدير";$("resultStatus").className="status-chip pass"}catch(e){$("resultStatus").textContent="تعذر التصدير";$("resultStatus").className="status-chip fail";$("auditOutput").insertAdjacentHTML("beforeend",'<div class="audit-line bad">'+String(e.message).replace(/[<>&"]/g,ch=>({"<":"&lt;",">":"&gt;","&":"&amp;",'"':"&quot;"}[ch]))+'</div>')}}
$("downloadJson").addEventListener("click",()=>runExport(async()=>{const x=selectedExport();return downloadBlob(new Blob([JSON.stringify({order:latestMatrix.order,section:x.key,matrix:x.matrix},null,2)],{type:"application/json;charset=utf-8"}),x.name+".json")}));
$("downloadCsv").addEventListener("click",()=>runExport(async()=>{const x=selectedExport();return download(x.name+".csv",x.matrix.map(r=>r.join(",")).join("\r\n"),"text/csv;charset=utf-8")}));
$("downloadXlsx").addEventListener("click",()=>runExport(async()=>{const x=selectedExport();return exportXlsx(x.matrix,x.name+".xlsx",x.rankMap,x.mode)}));
$("downloadPng").addEventListener("click",()=>runExport(async()=>{const x=selectedExport();return exportPng(x.matrix,x.name+".png",x.rankMap,x.mode)}));
$("downloadSvg").addEventListener("click",()=>runExport(async()=>{const x=selectedExport();return exportSvg(x.matrix,x.name+".svg",x.rankMap,x.mode)}));
$("downloadPdf").addEventListener("click",()=>runExport(async()=>{const x=selectedExport();return exportPdf(x.matrix,x.name+".pdf",x.rankMap,x.mode)}));
$("searchRankBtn").addEventListener("click",searchLibrary);$("rankSearch").addEventListener("keydown",e=>{if(e.key==="Enter")searchLibrary()});
$("libraryColorMode").addEventListener("change",()=>{if(libraryMatrix){if(libraryType==="Q"&&!libraryRankMap&&$("libraryColorMode").value!=="bw"){$("libraryColorMode").value="bw";$("libraryNote").textContent="لا يمكن تلوين Q حسب الرتبة دون مصفوفة R؛ استخدم الأبيض والأسود أو اطلب إذن R.";}renderMatrix(libraryMatrix,$("libraryMatrix"),$("libraryColorMode").value,libraryRankMap)}});
$("libraryJson").addEventListener("click",()=>libraryMatrix&&downloadBlob(new Blob([JSON.stringify({order:libraryOrder,section:libraryType,matrix:libraryMatrix},null,2)],{type:"application/json;charset=utf-8"}),"AWFAQI-"+libraryType+"-n"+libraryOrder+".json","libraryDownloadArea"));
$("libraryCsv").addEventListener("click",()=>libraryMatrix&&download("AWFAQI-"+libraryType+"-n"+libraryOrder+".csv",libraryMatrix.map(r=>r.join(",")).join("\r\n"),"text/csv;charset=utf-8","libraryDownloadArea"));
$("libraryPng").addEventListener("click",()=>libraryMatrix&&exportPng(libraryMatrix,"AWFAQI-"+libraryType+"-n"+libraryOrder+".png",libraryRankMap,$("libraryColorMode").value,"libraryDownloadArea"));
$("libraryXlsx").addEventListener("click",()=>libraryMatrix&&exportXlsx(libraryMatrix,"AWFAQI-"+libraryType+"-n"+libraryOrder+".xlsx",libraryRankMap,$("libraryColorMode").value,"libraryDownloadArea"));
$("menuToggle").addEventListener("click",()=>$("mainNav").classList.toggle("open"));document.querySelectorAll("#mainNav a").forEach(a=>a.addEventListener("click",()=>$("mainNav").classList.remove("open")));
fetch("data/ranks.json").then(r=>{if(!r.ok)throw Error();return r.json()}).then(d=>{ranks=d.orders||d.ranks||[];$("rankCount").textContent=ranks.length||26}).catch(()=>{$("rankCount").textContent="26";ranks=fallbackOrders.map(order=>({order}))});

/* Secure backend integration and persistent research workflows */
const apiBaseInput=$("apiBase");
if(apiBaseInput){apiBaseInput.value=localStorage.getItem("awfaqiApiBase")||"";apiBaseInput.addEventListener("change",()=>localStorage.setItem("awfaqiApiBase",apiBaseInput.value.trim().replace(/\/$/,"")))}
const apiBase=()=>($("apiBase")?.value||localStorage.getItem("awfaqiApiBase")||"").trim().replace(/\/$/,"");
const apiToken=()=>sessionStorage.getItem("awfaqiToken")||"";
function safeText(value){const node=document.createElement("span");node.textContent=String(value??"");return node.innerHTML;}
async function apiCall(path,options={}){if(!apiBase())throw Error("أدخل رابط خادم Python أولًا.");const headers={"Content-Type":"application/json",...(options.headers||{})};if(apiToken())headers.Authorization="Bearer "+apiToken();const response=await fetch(apiBase()+path,{...options,headers});const data=await response.json().catch(()=>({detail:"استجابة غير مفهومة من الخادم"}));if(!response.ok)throw Error(data.detail||("HTTP "+response.status));return data}
function backendMessage(message,ok=false){const el=$("backendStatus");if(el){el.textContent=message;el.className="status-chip "+(ok?"pass":"fail")}}
$("healthBtn")?.addEventListener("click",async()=>{try{const d=await apiCall("/health");backendMessage(d.status==="ok"?"الخادم يعمل":"استجابة غير متوقعة",d.status==="ok")}catch(e){backendMessage(e.message)}});
$("loginBtn")?.addEventListener("click",async()=>{try{const d=await apiCall("/auth/login",{method:"POST",body:JSON.stringify({username:$("loginUsername").value.trim(),password:$("loginPassword").value})});sessionStorage.setItem("awfaqiToken",d.access_token);$("loginPassword").value="";backendMessage("تم تسجيل الدخول · "+d.role,true)}catch(e){backendMessage(e.message)}});
$("logoutBtn")?.addEventListener("click",()=>{sessionStorage.removeItem("awfaqiToken");sessionStorage.removeItem("awfaqiScopedToken");sessionStorage.removeItem("awfaqiScopedScope");backendMessage("تم تسجيل الخروج",true)});
$("buildBtn")?.addEventListener("click",async()=>{if(!apiToken()||!apiBase())return;try{const order=Number($("orderInput").value);const matrices=await ensureRepositoryMatrices(order);const d=await apiCall("/api/build",{method:"POST",body:JSON.stringify({order,R:matrices.R,Q:matrices.Q})});latestMatrix={...d,checks:Object.entries(d.checks).map(([label,ok])=>({label,ok}))};renderMatrix(d.A,$("matrixOutput"),$("exportColorMode").value,d.R);$("auditOutput").innerHTML=Object.entries(d.checks).map(([label,ok])=>'<div class="audit-line '+(ok?"ok":"bad")+'">'+(ok?"✓":"✕")+' '+label+'</div>').join("");$("resultStatus").textContent=d.passed_full_audit?"اجتاز التدقيق الكامل":"لم يجتز التدقيق";$("resultStatus").className="status-chip "+(d.passed_full_audit?"pass":"fail");updateExportSelection();$("saveExperiment").disabled=!d.passed_full_audit;$("approveCandidateBtn").disabled=true;lastSavedExperimentId=null;backendMessage(d.passed_full_audit?"اكتمل التدقيق عبر الخادم":"فشل التدقيق الكامل عبر الخادم",Boolean(d.passed_full_audit))}catch(e){$("resultStatus").textContent="فشل تدقيق الخادم";$("auditOutput").innerHTML='<div class="audit-line bad">'+e.message+'</div>';backendMessage(e.message)}});
let lastSavedExperimentId=null;
$("saveExperiment")?.addEventListener("click",async()=>{if(!latestMatrix)return;try{const d=await apiCall("/api/experiments",{method:"POST",body:JSON.stringify({kind:"build",title:"تجربة بناء رتبة "+latestMatrix.order,payload:latestMatrix,audit_passed:Boolean(latestMatrix.passed_full_audit)})});if(!d.audit_passed){lastSavedExperimentId=null;$("approveCandidateBtn").disabled=true;backendMessage("حُفظت التجربة لكن تدقيق الخادم لم يجتزها؛ لا يمكن اعتمادها",false);return}lastSavedExperimentId=d.id;$("approveCandidateBtn").disabled=false;backendMessage("حُفظت التجربة واجتازت تدقيق الخادم: "+d.id,true)}catch(e){backendMessage(e.message)}});
let latestComposition=null;
$("composeBtn")?.addEventListener("click",async()=>{try{const outer={order:Number($("outerOrder").value),R:JSON.parse($("outerR").value),Q:JSON.parse($("outerQ").value)};const inner={order:Number($("innerOrder").value),R:JSON.parse($("innerR").value),Q:JSON.parse($("innerQ").value)};const d=await apiCall("/api/compose",{method:"POST",body:JSON.stringify({outer,inner})});latestComposition=d;$("saveComposition").disabled=!d.passed_full_audit;$("compositionOutput").innerHTML='<div class="audit-line '+(d.passed_full_audit?"ok":"bad")+'">'+(d.passed_full_audit?"✓ نجح التركيب والتدقيق":"✕ فشل التدقيق بعد التركيب")+' — البُعد الناتج '+d.order+' × '+d.order+'</div>'+Object.entries(d.checks).map(([k,v])=>'<div class="audit-line '+(v?"ok":"bad")+'">'+(v?"✓":"✕")+' '+k+'</div>').join("");$("saveComposition").disabled=false}catch(e){latestComposition=null;$("saveComposition").disabled=true;$("compositionOutput").innerHTML='<div class="audit-line bad">'+e.message+'</div>'}});
$("saveComposition")?.addEventListener("click",async()=>{if(!latestComposition)return;try{const d=await apiCall("/api/experiments",{method:"POST",body:JSON.stringify({kind:"composition",title:"تركيب "+latestComposition.composition.outer_order+" × "+latestComposition.composition.inner_order,payload:latestComposition,audit_passed:latestComposition.passed_full_audit})});lastSavedExperimentId=d.id;$("approveCandidateBtn").disabled=false;$("compositionOutput").insertAdjacentHTML("beforeend",'<div class="audit-line ok">تم حفظ التجربة '+d.id+'</div>')}catch(e){$("compositionOutput").insertAdjacentHTML("beforeend",'<div class="audit-line bad">'+e.message+'</div>')}});
$("requestAccessBtn")?.addEventListener("click",async()=>{try{const d=await apiCall("/access/requests",{method:"POST",body:JSON.stringify({order:Number($("accessOrder").value),file_kind:$("accessKind").value,action:$("accessAction").value})});$("accessFeedback").textContent="تم إرسال الطلب. رقم الطلب: "+d.request_id}catch(e){$("accessFeedback").textContent=e.message}});
$("librarySvg")?.addEventListener("click",()=>libraryMatrix&&exportSvg(libraryMatrix,"AWFAQI-"+libraryType+"-n"+libraryOrder+".svg",libraryRankMap,$("libraryColorMode").value,"libraryDownloadArea"));
$("libraryPdf")?.addEventListener("click",()=>libraryMatrix&&exportPdf(libraryMatrix,"AWFAQI-"+libraryType+"-n"+libraryOrder+".pdf",libraryRankMap,$("libraryColorMode").value,"libraryDownloadArea"));
$("adminAccessBtn")?.addEventListener("click",async()=>{try{const d=await apiCall("/admin/access/requests");$("adminAccessList").innerHTML=d.items.map(x=>'<div class="audit-line"><b>'+x.username+'</b> · '+x.order_n+'×'+x.order_n+' · '+x.file_kind+' · '+x.action+' · '+x.status+' <button class="btn btn-small btn-ghost" data-request="'+x.id+'" data-decision="approve">موافقة</button> <button class="btn btn-small btn-ghost" data-request="'+x.id+'" data-decision="deny">رفض</button></div>').join("")||"لا توجد طلبات";$("adminAccessList").querySelectorAll("button[data-request]").forEach(b=>b.addEventListener("click",async()=>{try{const validity=Number(prompt("مدة صلاحية الرمز بالساعات", "24")||24);const result=await apiCall("/admin/access/requests/"+b.dataset.request+"/decision",{method:"POST",body:JSON.stringify({decision:b.dataset.decision,validity_hours:validity})});if(result.one_time_code)alert("رمز الاستخدام الواحد (يظهر مرة واحدة):\n"+result.one_time_code);await $("adminAccessBtn").click()}catch(e){alert(e.message)}}))}catch(e){$("adminAccessList").textContent=e.message}});
$("createUserBtn")?.addEventListener("click",async()=>{try{const d=await apiCall("/admin/users",{method:"POST",body:JSON.stringify({username:$("newUsername").value.trim(),password:$("newUserPassword").value,role:$("newUserRole").value})});$("userFeedback").textContent="تم إنشاء المستخدم "+d.username;$("newUserPassword").value=""}catch(e){$("userFeedback").textContent=e.message}});

$("bootstrapOwnerBtn")?.addEventListener("click",async()=>{
  try{
    const d=await apiCall("/auth/bootstrap",{method:"POST",body:JSON.stringify({username:$("loginUsername").value.trim(),password:$("loginPassword").value})});
    sessionStorage.setItem("awfaqiToken",d.access_token);
    $("loginPassword").value="";
    backendMessage("تم إنشاء حساب المالك وتسجيل الدخول",true);
  }catch(e){backendMessage(e.message)}
});
$("loadUsersBtn")?.addEventListener("click",async()=>{
  try{
    const d=await apiCall("/admin/users");
    $("usersOutput").innerHTML=d.items.map(u=>'<div class="audit-line"><b>'+u.username+'</b> · #'+u.id+' · '+u.role+' · '+(u.active?"نشط":"موقوف")+(u.role==="admin"?' <button class="btn btn-small btn-ghost" data-admin-id="'+u.id+'">تعديل الصلاحيات</button>':"")+'</div>').join("");
    $("usersOutput").querySelectorAll("[data-admin-id]").forEach(b=>b.addEventListener("click",async()=>{
      const raw=prompt("الصلاحيات: view_users, view_access_requests, decide_access, view_audit_log. افصل بفواصل.","view_access_requests,decide_access");
      if(raw===null)return;
      try{
        const permissions=raw.split(",").map(x=>x.trim()).filter(Boolean);
        await apiCall("/admin/users/"+b.dataset.adminId+"/permissions",{method:"PUT",body:JSON.stringify({permissions})});
        alert("تم تحديث الصلاحيات");
      }catch(e){alert(e.message)}
    }));
  }catch(e){$("usersOutput").textContent=e.message}
});

$("approveCandidateBtn")?.addEventListener("click",async()=>{
  if(!lastSavedExperimentId)return;
  if(!confirm("هل راجعت تقرير التدقيق وتريد اعتماد هذه التجربة نهائيًا؟"))return;
  try{
    const note=prompt("ملاحظة الاعتماد (اختياري)","تمت مراجعة تقرير التدقيق");
    const d=await apiCall("/admin/experiments/"+lastSavedExperimentId+"/decision",{method:"POST",body:JSON.stringify({decision:"approve",note:note||""})});
    backendMessage("تم الاعتماد النهائي للتجربة "+d.id,true);
  }catch(e){backendMessage(e.message)}
});

$("redeemCodeBtn")?.addEventListener("click",async()=>{
  try{
    const d=await apiCall("/access/redeem",{method:"POST",body:JSON.stringify({code:$("redeemCode").value.trim()})});
    sessionStorage.setItem("awfaqiScopedToken",d.access_token);
    sessionStorage.setItem("awfaqiScopedScope",JSON.stringify(d.scope));
    $("redeemCode").value="";
    $("redeemFeedback").textContent="تم تفعيل إذن "+(d.scope.action==="download"?"تحميل":"عرض")+" الملف "+d.scope.file_kind+" للبعد "+d.scope.order+". ابحث عنه في المكتبة لتنفيذ الإذن.";
  }catch(e){$("redeemFeedback").textContent=e.message}
});

$("revokeAccessBtn")?.addEventListener("click",async()=>{
  try{
    const d=await apiCall("/admin/access/requests");
    const active=d.items.filter(x=>["approve","redeemed"].includes(x.status));
    $("adminAccessList").innerHTML=active.map(x=>'<div class="audit-line">'+x.username+' · '+x.order_n+'×'+x.order_n+' · '+x.file_kind+' · '+x.status+' <button class="btn btn-small btn-ghost" data-revoke="'+x.id+'">إلغاء الإذن</button></div>').join("")||"لا توجد أذونات نشطة";
    $("adminAccessList").querySelectorAll("[data-revoke]").forEach(b=>b.addEventListener("click",async()=>{
      try{await apiCall("/admin/access/requests/"+b.dataset.revoke+"/revoke",{method:"POST"});b.parentElement.textContent="تم إلغاء الإذن";}catch(e){alert(e.message)}
    }));
  }catch(e){$("adminAccessList").textContent=e.message}
});
$("reviewCandidatesBtn")?.addEventListener("click",async()=>{
  try{
    const d=await apiCall("/admin/experiments");
    $("candidateList").innerHTML=d.items.map(x=>'<div class="audit-line">'+safeText(x.title)+' · '+x.kind+' · '+(x.audit_passed?"اجتاز التدقيق":"فشل التدقيق")+' · '+x.approval_status+(x.audit_passed&&x.approval_status!=="approved"?' <button class="btn btn-small btn-ghost" data-approve="'+x.id+'">اعتماد</button>':"")+(x.approval_status==="candidate"?' <button class="btn btn-small btn-ghost" data-reject="'+x.id+'">رفض</button>':"")+'</div>').join("")||"لا توجد تجارب محفوظة";
    $("candidateList").querySelectorAll("[data-approve],[data-reject]").forEach(b=>b.addEventListener("click",async()=>{
      const decision=b.dataset.approve?"approve":"reject";
      try{await apiCall("/admin/experiments/"+(b.dataset.approve||b.dataset.reject)+"/decision",{method:"POST",body:JSON.stringify({decision,note:"قرار المالك من لوحة مراجعة المرشحين"})});await $("reviewCandidatesBtn").click()}catch(e){alert(e.message)}
    }));
  }catch(e){$("candidateList").textContent=e.message}
});


$("loadAuditLogBtn")?.addEventListener("click",async()=>{
 try{
  const d=await apiCall("/admin/audit-log");
  $("auditLogOutput").innerHTML=d.items.map(x=>'<div class="audit-line"><b>'+safeText(x.action)+'</b> · '+safeText(x.target||"—")+' · '+safeText(new Date(x.created_at*1000).toLocaleString("ar-EG"))+' · '+safeText(x.details)+'</div>').join("")||"لا توجد عمليات مسجلة";
 }catch(e){$("auditLogOutput").textContent=e.message}
});
$("loadExperimentsBtn")?.addEventListener("click",async()=>{
  try{
    const d=await apiCall("/api/experiments");
    $("experimentsOutput").innerHTML=d.items.map(x=>'<div class="audit-line"><b>'+safeText(x.title)+'</b> · '+x.kind+' · '+(x.audit_passed?"اجتاز التدقيق":"لم يجتز التدقيق")+' · '+x.approval_status+' <button class="btn btn-small btn-ghost" data-exp="'+x.id+'">تفاصيل</button></div>').join("")||"لا توجد تجارب محفوظة لهذا الحساب";
    $("experimentsOutput").querySelectorAll("[data-exp]").forEach(b=>b.addEventListener("click",async()=>{
      try{const item=await apiCall("/api/experiments/"+b.dataset.exp);$("experimentsOutput").insertAdjacentHTML("beforeend",'<pre class="form-hint">'+JSON.stringify(item.payload,null,2).replace(/</g,"&lt;")+'</pre>')}catch(e){alert(e.message)}
    }));
  }catch(e){$("experimentsOutput").textContent=e.message}
});
