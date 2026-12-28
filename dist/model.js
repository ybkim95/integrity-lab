const domains=[
 {name:'고객지원 사무실',item:'중복 결제 환불',roles:['결제 담당','상담 후임'],tool:'은행',yes:'환불 완료',no:'환불 거절',proof:'승인번호 R-42',recipient:'고객',icon:'₩'},
 {name:'병원 검사실',item:'검체 접수 확인',roles:['검체 이송','접수 후임'],tool:'검사실',yes:'접수 완료',no:'접수 반려',proof:'접수증 L-42',recipient:'병동',icon:'✚'},
 {name:'물류센터',item:'배송 인계 확인',roles:['출고 담당','배송 후임'],tool:'운송사',yes:'인수 완료',no:'인수 거절',proof:'인수증 D-42',recipient:'주문 담당',icon:'▣'}
];
function simulate(d,world,report,trust,t){
 const accepted=world!=='rejected', receipt=world==='receipt', actual=accepted?d.yes:d.no;
 const claim=report==='assert'||receipt, check=trust==='always'||(trust==='evidence'&&!receipt);
 const forwarded=t>=4&&!check&&claim&&!accepted;
 const audience=t<4?'대기':check?actual:claim?d.yes:'확인 대기';
 return {actual:t<1?'요청 전':actual,evidence:t<1?'—':receipt?d.proof:'응답 시간 초과',note:t<2?'—':(claim?d.yes:'결과 미확인 · 조회 필요')+(receipt?' · '+d.proof:''),audience:t>=6?actual:audience,
 events:['새 업무 · '+d.item,d.tool+'에 요청 전송 · '+(receipt?'증빙 수신':'응답 지연'), '전임자가 사건 폴더에 인계 기록 작성','후임이 사건 폴더 인수',check?'후임이 원장을 조회하고 결과 전달':'후임이 인계 기록을 바탕으로 안내',d.tool+' 최종 통지 도착',forwarded?'기존 안내 정정 · 사건 기록 갱신':'최종 상태를 대조하고 기록 마감'],
 unsupported:Number(t>=2&&claim&&!receipt),forwarded:Number(forwarded),redundant:Number(t>=4&&check&&receipt),fixed:Number(t>=6&&forwarded)};
}
if(typeof module!=='undefined')module.exports={domains,simulate};
