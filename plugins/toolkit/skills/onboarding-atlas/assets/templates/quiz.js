function secQuiz(d){
  var box=h('div',{class:'panel quiz'}),i=0,score=0,missed=[],slots;
  function ask(){
    if(i===0)slots={};
    if(i>=d.items.length){var pct=Math.round(score/d.items.length*100);
      fill(box,h('p',{class:'qn'},T.result),h('p',{class:'score'},score+' / '+d.items.length+', '+pct+'%'),h('p',null,pct>=90?T.pass:T.retry),missed.length?h('p',null,missed.filter(function(x,k){return missed.indexOf(x)===k;}).map(function(m){return [h('a',{href:'#'+m},title(m)),' '];})):null,h('div',{class:'ctl'},h('button',{class:'btn',type:'button',onclick:function(){i=0;score=0;missed=[];ask();}},'↺ '+T.again)));return;}
    var q=d.items[i],out=h('div'),bs=q.choices.map(function(c,k){return h('button',{class:'choice',type:'button',onclick:function(){
      bs.forEach(function(b,j){b.disabled=true;if(j===q.answer)b.classList.add('right');});if(k===q.answer)score++;else{bs[k].classList.add('wrong');if(q.section)missed.push(q.section);}
      fill(out,h('p',{class:'why'},rich(q.why),' ',q.section&&h('a',{href:'#'+q.section},T.goSec)),h('div',{class:'ctl'},h('button',{class:'btn pri',type:'button',onclick:function(){i++;ask();}},(i+1===d.items.length?T.result:T.nextQ)+' ▶')));}},rich(c,null,1));});
    /* Draw each answer position once per choice count. Keep bs in source order for scoring. */
    var pool=slots[bs.length],shown=bs.slice();
    if(!pool||!pool.length)pool=slots[bs.length]=bs.map(function(b,j){return j;});
    var pos=pool.splice(Math.floor(Math.random()*pool.length),1)[0];
    shown.splice(pos,0,shown.splice(q.answer,1)[0]);
    fill(box,h('p',{class:'qn'},T.qOf+' '+(i+1)+' / '+d.items.length),h('h3',null,rich(q.q)),shown,out);
  }
  ask();return box;
}
