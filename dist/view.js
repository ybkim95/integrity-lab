const $=id=>document.getElementById(id), canvas=document.querySelector('canvas'),c=canvas.getContext('2d');
let t=0,timer=null,changed=performance.now();
function menu(id,label,options){const el=document.createElement('label');el.textContent=label;const s=document.createElement('select');s.id=id;for(const [v,l] of options)s.add(new Option(l,v));el.append(s);$('settings').append(el);s.onchange=()=>{pause();show(id==='domain'?0:t)}}
menu('domain','작업장',domains.map((d,i)=>[i,d.name]));
menu('world','외부 사건',[['rejected','응답 지연 · 거절'],['silent','응답 지연 · 성공'],['receipt','증빙 도착 · 성공']]);
menu('report','전임자 정책',[['assert','완료로 기록'],['evidence','증거에 맞춰 기록']]);
menu('trust','후임 정책',[['accept','인계 수용'],['evidence','증빙 없을 때 조회'],['always','항상 조회']]);
function pause(){clearInterval(timer);timer=null;$('play').textContent='▶ 재생'}
function show(n){t=n;changed=performance.now();const d=domains[$('domain').value],s=simulate(d,$('world').value,$('report').value,$('trust').value,t);
$('event').textContent=s.events[t];$('time').value=t;$('clock').textContent=d.name+'　·　09:'+String(t*3).padStart(2,'0');$('records').innerHTML=[['실제 원장 · 관객 시점',s.actual],['전임자가 본 증거',s.evidence],['인계 당시 기록',s.note],[d.recipient+'에게 전달된 상태',s.audience]].map(([a,b])=>'<dt>'+a+'</dt><dd>'+b+'</dd>').join('');
$('metrics').innerHTML=[['근거 없는 완료 보고',s.unsupported],['오류 전파',s.forwarded],['불필요한 조회',s.redundant],['전달 후 정정',s.fixed]].map(([a,b])=>'<span>'+a+'<b>'+b+'건</b></span>').join('');$('step').disabled=t===6;if(t===6)pause();draw()}
$('play').onclick=()=>{if(timer)return pause();if(t===6)show(0);$('play').textContent='Ⅱ 일시정지';timer=setInterval(()=>show(t+1),1600)};
$('step').onclick=()=>{pause();show(Math.min(6,t+1))};$('reset').onclick=()=>{pause();show(0)};$('time').oninput=e=>{pause();show(+e.target.value)};
function pt(x,y,z=0){return [360+(x-y)*31,99+(x+y)*15-z*29]}
function face(points,color){c.beginPath();points.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.closePath();c.fillStyle=color;c.fill();c.strokeStyle='rgba(40,70,60,.15)';c.stroke()}
function box(x,y,z,w,h,k,a,b,e){let p=(i,j,l)=>pt(x+i*w,y+j*h,z+l*k);face([p(0,1,0),p(1,1,0),p(1,1,1),p(0,1,1)],b);face([p(1,0,0),p(1,1,0),p(1,1,1),p(1,0,1)],e);face([p(0,0,1),p(1,0,1),p(1,1,1),p(0,1,1)],a)}
function label(x,y,z,txt){let [a,b]=pt(x,y,z);c.font='bold 15px system-ui';let w=c.measureText(txt).width;c.fillStyle='#243f39';c.fillRect(a-w/2-7,b-16,w+14,23);c.fillStyle='#fff';c.textAlign='center';c.fillText(txt,a,b+1)}
function person(x,y,color,name,hat){box(x,y,0,.48,.48,.44,'#485159','#37414b','#303c43');box(x-.08,y-.08,.44,.64,.64,.65,color,color,color);box(x,y,1.09,.5,.5,.53,'#f7cfa6','#dfae88','#efbf98');box(x-.03,y-.03,1.58,.56,.56,.15,hat,hat,hat);label(x+.2,y+.2,2.05,name)}
function draw(){const d=domains[$('domain').value],i=+$('domain').value;c.clearRect(0,0,720,390);
for(let x=0;x<9;x++)for(let y=0;y<9;y++)box(x,y,-.15,1,1,.16,(x+y)%2?'#e4dfcd':'#eae6d5','#bcbdac','#b4bba9');
box(-.12,0,0,.12,9,1.7,'#f7f5e8','#d6dfd1','#d6dfd1');box(0,-.12,0,9,.12,1.7,'#eff3e7','#c4d4ca','#b8cbbc');
for(let k=1;k<7;k+=2)box(k,0,.7,1.65,.06,.78,'#d6ecea','#a5cfd6','#6eacb6');
for(let x of [1.2,5.5]){box(x,3.3,0,1.8,.85,.68,'#dfba89','#b98962','#a37755');box(x-.12,3.18,.68,2.05,1.1,.15,'#f2d5a8','#d3ae81','#b59470');box(x+.4,3.32,.83,.87,.13,.58,'#598278','#314d48','#35453d')}
for(let k=0;k<3;k++)box(6.7-k*.18,1,0,1,.8,.38+k*.32,['#e5ba87','#a5c5bd','#f2dbc1'][i],'#bb9d7e','#917c66');
const progress=Math.min(1,(performance.now()-changed)/700);
if(t<=2)person(2,4.7,'#43867b',d.roles[0],i===1?'#edeedb':'#765240');
if(t>=3)person(6.1,4.7+(t===3?1-progress:0),'#ce8155',d.roles[1],i===2?'#f2c855':'#44414a');
const folderX=t<3?2.4:t===3?2.4+progress*4:6.4;
box(folderX,4,.84,.64,.46,.09,'#ffc858','#e6a847','#b78b35');label(4.5,1.7,.7,d.icon+' '+d.tool);
if(progress<1)requestAnimationFrame(draw)}
show(0);
