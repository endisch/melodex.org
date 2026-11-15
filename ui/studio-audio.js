(() => {
  const root=document.getElementById('melodex-designs');
  const studio=root.querySelector('.mx-studio-v2');
  if(!studio)return;
  const canvas=studio.querySelector('[data-audio-canvas]'),ctx=canvas.getContext('2d');
  const play=studio.querySelector('[data-audio-play]'),timeLabel=studio.querySelector('[data-audio-time]');
  const progress=studio.querySelector('[data-audio-progress]'),status=studio.querySelector('[data-audio-status]');
  const motionButtons=[...root.querySelectorAll('[data-motion-toggle]')];
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
  let motion=!reduced.matches,audioContext=null,analyser=null,source=null,audioBuffer=null,playing=false;
  let width=260,height=180,startedAt=0,offset=0,duration=12,visible=true,raf=0,animationTime=0,lastTimestamp=0;
  let bins=null,wave=null,loadedFile=false,decodeSequence=0,lastTimeText='',frozenFrame=false;
  let palette=null;
  const rgbVar=name=>{const v=getComputedStyle(studio).getPropertyValue(name).trim().split(/\s+/).join(',');return v||'255,84,59';};
  const colors=()=>palette||(palette={a:rgbVar('--wave-a'),b:rgbVar('--wave-b'),c:rgbVar('--wave-c'),hi:rgbVar('--wave-hi')});
  const rgba=(key,alpha)=>'rgba('+colors()[key]+','+alpha+')';
  new MutationObserver(()=>{palette=null;frozenFrame=false;}).observe(document.documentElement,{attributes:true,attributeFilter:['data-melodex-theme']});
  let saved={};try{saved={melodexMotion:JSON.parse(localStorage.getItem('melodex-motion')||'null')}}catch(_){}
  if(typeof saved?.melodexMotion==='boolean')motion=saved.melodexMotion&&!reduced.matches;
  function icon(name){return '<i data-lucide="'+name+'" aria-hidden="true"></i>';}
  function refreshIcons(){if(window.lucide)window.lucide.createIcons({attrs:{width:14,height:14}});}
  function clock(t){const s=Math.floor(Math.max(0,t));return Math.floor(s/60)+':'+String(s%60).padStart(2,'0');}
  function updatePlay(){play.innerHTML=icon(playing?'pause':'play')+'<span>'+(playing?'Duraklat':loadedFile?'Kaydı dinle':offset>0?'Dinlemeye devam et':'Örnek sesi dinle')+'</span>';play.setAttribute('aria-pressed',String(playing));refreshIcons();}
  function elapsed(){return Math.min(duration,offset+(playing&&audioContext?audioContext.currentTime-startedAt:0));}
  function stop(reset=false){
    const current=elapsed();playing=false;
    if(source){source.onended=null;try{source.stop();}catch(_){}source.disconnect();source=null;}
    offset=reset?0:current;updatePlay();updateProgress();
  }
  function updateProgress(){const current=elapsed();progress.style.width=(current/duration*100)+'%';const text=clock(current)+' / '+clock(duration);if(text!==lastTimeText){timeLabel.textContent=text;lastTimeText=text;}}
  function ensureAudio(){
    if(!audioContext){const AudioClass=window.AudioContext||window.webkitAudioContext;if(!AudioClass)throw new Error('Bu tarayıcı ses önizlemesini desteklemiyor.');audioContext=new AudioClass();analyser=audioContext.createAnalyser();analyser.fftSize=2048;analyser.smoothingTimeConstant=.8;const gain=audioContext.createGain();gain.gain.value=.7;analyser.connect(gain);gain.connect(audioContext.destination);bins=new Uint8Array(analyser.frequencyBinCount);wave=new Uint8Array(analyser.fftSize);}
    return audioContext;
  }
  function makeDemo(){
    const ac=ensureAudio(),rate=ac.sampleRate,buffer=ac.createBuffer(1,rate*12,rate),data=buffer.getChannelData(0);
    const chords=[[220,261.63,329.63],[174.61,220,261.63],[196,261.63,329.63],[196,246.94,293.66]];
    let seed=201;
    for(let i=0;i<data.length;i++){
      const t=i/rate,section=Math.min(3,Math.floor(t/3)),notes=chords[section],within=t%3;
      const fade=Math.min(1,t/.12,(12-t)/.4),padEnvelope=Math.min(1,within/.2,(3-within)/.25);
      let sample=0;
      for(let n=0;n<3;n++)sample+=(Math.sin(2*Math.PI*notes[n]*t)+.18*Math.sin(2*Math.PI*notes[n]*2*t))*.025*padEnvelope;
      const beat=t%(60/96),hat=t%(60/96/2);
      sample+=Math.sin(2*Math.PI*(48*beat+50*.018*(1-Math.exp(-beat/.018))))*.27*Math.exp(-beat*18);
      seed=(seed*16807)%2147483647;
      const noise=seed/1073741823.5-1;
      sample+=noise*.045*Math.exp(-hat*100);
      const snare=(t+60/96)%(120/96);
      sample+=noise*.07*Math.exp(-snare*30);
      data[i]=sample*fade;
    }
    return buffer;
  }
  async function start(){
    const ac=ensureAudio();await ac.resume();
    if(!audioBuffer)audioBuffer=makeDemo();
    duration=audioBuffer.duration;if(offset>=duration-.02)offset=0;
    source=ac.createBufferSource();source.buffer=audioBuffer;source.connect(analyser);startedAt=ac.currentTime;playing=true;
    source.onended=()=>{playing=false;source?.disconnect();source=null;offset=0;updatePlay();updateProgress();status.textContent=loadedFile?'Kayıt bitti. İstersen yeniden dinleyebilirsin.':'Örnek bitti. Bu, kısa bir sentezlenmiş ritim; oluşturulmuş bir şarkı değil.';};
    source.start(0,offset);updatePlay();status.textContent=loadedFile?'Kaydın çalıyor. Ses dosyası bu tarayıcıda kalır.':'Kısa bir ritim örneği çalıyor. Dalga, duyduğun sese tepki veriyor.';
  }
  play.addEventListener('click',async()=>{try{if(playing){stop();status.textContent='Duraklatıldı. İstersen kaldığın yerden devam edebilirsin.';}else await start();}catch(error){status.textContent=error.message||'Ses açılamadı. Yeniden deneyebilirsin.';stop();}});
  function motionUI(){frozenFrame=false;studio.classList.toggle('mx-motion-paused',!motion);root.classList.toggle('mx-motion-paused',!motion);motionButtons.forEach(button=>{const label=motion?'Animasyonları durdur':'Animasyonları başlat';button.setAttribute('aria-pressed',String(motion));button.setAttribute('aria-label',label);button.title=label;button.innerHTML=icon(motion?'pause':'play');});refreshIcons();}
  motionButtons.forEach(button=>button.addEventListener('click',()=>{motion=!motion;motionUI();try{localStorage.setItem('melodex-motion',JSON.stringify(motion))}catch(_){}}));
  reduced.addEventListener('change',()=>{motion=!reduced.matches;motionUI();});
  function resize(){const rect=canvas.getBoundingClientRect();if(!rect.width)return;frozenFrame=false;width=rect.width;height=rect.height;const dpr=Math.min(window.devicePixelRatio||1,2);canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);}
  const observer=new ResizeObserver(resize);observer.observe(canvas);
  const visibility=new IntersectionObserver(entries=>{visible=entries[0].isIntersecting;});visibility.observe(canvas);
  function draw(timestamp){
    raf=requestAnimationFrame(draw);
    if(!visible||document.hidden){lastTimestamp=timestamp;return;}
    const delta=lastTimestamp?Math.min(.04,(timestamp-lastTimestamp)/1000):0;lastTimestamp=timestamp;
    if(motion)animationTime+=delta;
    if(!motion&&frozenFrame){updateProgress();return;}frozenFrame=!motion;
    const t=animationTime;ctx.clearRect(0,0,width,height);
    if(playing&&analyser){analyser.getByteFrequencyData(bins);analyser.getByteTimeDomainData(wave);}
    const cx=width/2,cy=height*.47;
    const glow=ctx.createRadialGradient(cx,cy,0,cx,cy,width*.57);glow.addColorStop(0,rgba('a',.20));glow.addColorStop(.48,rgba('b',.08));glow.addColorStop(1,rgba('b',0));ctx.fillStyle=glow;ctx.fillRect(0,0,width,height);
    ctx.strokeStyle=rgba('hi',.08);ctx.lineWidth=.7;
    for(let line=0;line<4;line++){ctx.beginPath();const yy=33+line*34;ctx.moveTo(15,yy);ctx.lineTo(width-15,yy);ctx.stroke();}
    const count=Math.max(35,Math.floor(width/5.2)),gap=2.4,barWidth=(width-32-(count-1)*gap)/count;
    const gradient=ctx.createLinearGradient(0,0,width,0);gradient.addColorStop(0,rgba('c',1));gradient.addColorStop(.32,rgba('a',1));gradient.addColorStop(.58,rgba('hi',1));gradient.addColorStop(.8,rgba('b',1));gradient.addColorStop(1,rgba('c',1));ctx.fillStyle=gradient;
    for(let j=0;j<count;j++){
      const x=16+j*(barWidth+gap),norm=j/(count-1),envelope=Math.sin(Math.PI*norm)**.75;
      const ambient=(.26+.35*Math.abs(Math.sin(j*.47+t*.9))+.18*Math.sin(j*1.7-t*.6))*envelope;
      const index=bins?Math.min(bins.length-1,Math.round(2+Math.pow(norm,1.55)*260)):0;
      const energy=playing&&bins?(bins[index]/255)*.87+.04:ambient*.8;
      const value=Math.max(3,Math.min(52,(playing?8:9)+energy*63));
      ctx.globalAlpha=.42+envelope*.55;ctx.beginPath();ctx.roundRect(x,cy-value/2,Math.max(1,barWidth),value,2);ctx.fill();
      ctx.globalAlpha=.045+envelope*.08;ctx.beginPath();ctx.roundRect(x,cy+value/2+8,Math.max(1,barWidth),value*.38,2);ctx.fill();
    }
    ctx.globalAlpha=1;
    for(let layer=0;layer<3;layer++){
      ctx.lineWidth=.7;ctx.strokeStyle=[rgba('a',.30),rgba('b',.40),rgba('a',.22)][layer];ctx.beginPath();
      for(let x=0;x<=width;x+=2){const norm=x/width,env=Math.sin(Math.PI*norm)**1.8;const activity=playing&&bins?((bins[12]||0)/255)*13:0;const y=cy+Math.sin(x*.042-t*(.8+layer*.14)+layer*.9)*env*(18+layer*5+activity);if(x===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);}ctx.stroke();
    }
    ctx.lineWidth=1.15;ctx.strokeStyle=rgba('hi',.85);ctx.shadowColor=rgba('a',.9);ctx.shadowBlur=motion?6:0;ctx.beginPath();
    for(let x=0;x<=width;x+=2){const pos=x/width;let value;if(playing&&wave){const index=Math.floor(pos*(wave.length-1));value=(wave[index]-128)/128*29;}else value=Math.sin(x*.075-t*1.5)*Math.sin(Math.PI*pos)**2*(7+Math.sin(x*.024+t)*3);const y=cy+value;if(x===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);}
    ctx.stroke();ctx.shadowBlur=0;updateProgress();
  }
  window.melodexAudio={
    stop:()=>stop(true),
    play:()=>start(),
    load:async(file,name)=>{const sequence=++decodeSequence;stop(true);const ac=ensureAudio();const decoded=await ac.decodeAudioData(await file.arrayBuffer());if(sequence!==decodeSequence)return;if(decoded.duration>480)throw new Error('En fazla 8 dakikalık bir kayıt seç.');audioBuffer=decoded;duration=decoded.duration;loadedFile=true;studio.querySelector('[data-track-title]').textContent=name||file.name||'Ses önizlemesi';studio.querySelector('[data-track-description]').textContent='Ses önizlemesi · '+clock(duration);status.textContent='Dinlemek için başlat.';updatePlay();updateProgress();}
  };
  const mutation=new MutationObserver(()=>{if(studio.closest('[data-variant]')?.hidden&&playing){stop();status.textContent='Tasarım değiştirildiği için ses duraklatıldı.';}});if(studio.closest('[data-variant]'))mutation.observe(studio.closest('[data-variant]'),{attributes:true,attributeFilter:['hidden']});
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&playing)stop();});
  window.addEventListener('pagehide',()=>{stop(true);cancelAnimationFrame(raf);observer.disconnect();visibility.disconnect();mutation.disconnect();audioContext?.close();});
  motionUI();resize();raf=requestAnimationFrame(draw);
})();
