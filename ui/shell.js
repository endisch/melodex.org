(() => {
  'use strict';
  /* Açılış: siyah ekran → düşen su damlası → logo → site logonun altından açılır. Tamamı CSS ile yürür; bu betik yalnızca atlama, ses ve kapatmayı yönetir. */
  const dialog=document.querySelector('[data-brand-intro]');
  const html=document.documentElement;
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let sound=true,audio=null,closing=false,timers=[];
  try{sound=localStorage.getItem('melodex-brand-sound')!=='false';}catch(_){}
  function icons(){window.lucide?.createIcons({attrs:{width:16,height:16}});}
  if(dialog){
    const soundButton=dialog.querySelector('[data-brand-sound]');
    const refresh=()=>{soundButton.setAttribute('aria-pressed',String(sound));const label=sound?'Açılış sesini kapat':'Açılış sesini aç';soundButton.setAttribute('aria-label',label);soundButton.title=label;soundButton.innerHTML='<i data-lucide="'+(sound?'volume-2':'volume-x')+'" aria-hidden="true"></i>';icons();};
    soundButton.addEventListener('click',()=>{sound=!sound;try{localStorage.setItem('melodex-brand-sound',String(sound));}catch(_){}if(!sound&&audio)audio.pause();refresh();});
    const finish=()=>{timers.forEach(clearTimeout);if(dialog.open)dialog.close();html.classList.remove('mx-intro-open');document.querySelector('[data-brief]')?.focus({preventScroll:true});};
    const leave=()=>{if(closing)return;closing=true;try{sessionStorage.setItem('melodex-intro-seen-v4','1');}catch(_){}if(audio)audio.pause();dialog.classList.add('mx-intro-exit');timers.push(setTimeout(finish,reduced?30:760));};
    dialog.addEventListener('animationend',event=>{if(event.target===dialog&&event.animationName.startsWith('mx-reveal')){closing=true;try{sessionStorage.setItem('melodex-intro-seen-v4','1');}catch(_){}finish();}});
    dialog.querySelector('[data-brand-skip]').addEventListener('click',event=>{event.preventDefault();leave();});
    dialog.addEventListener('click',event=>{if(!event.target.closest('button'))leave();});
    dialog.addEventListener('cancel',event=>{event.preventDefault();leave();});
    refresh();
    let seen=false;try{seen=sessionStorage.getItem('melodex-intro-seen-v4')==='1';}catch(_){}
    if(!seen||new URLSearchParams(location.search).get('intro')==='1'){
      html.classList.add('mx-intro-open');dialog.showModal();
      // Damla yüzeye değdiği anda (≈1,45 sn) yumuşak ses; tarayıcı izin vermezse sessizce geçilir.
      if(sound&&!reduced)timers.push(setTimeout(()=>{if(closing)return;audio=new Audio('/assets/melodex-logo.wav');audio.volume=.5;audio.play().catch(()=>{});},1400));
      timers.push(setTimeout(()=>{if(dialog.open&&!closing)leave();},7000));
    }else{dialog.remove();}
  }
  /* Kaydırıcıların dolu kısmını gösterir; değer kodla değiştirildiğinde de çalışsın diye hafif bir yoklama kullanır. */
  function ranges(){document.querySelectorAll('input[type="range"]').forEach(input=>{const min=Number(input.min||0),max=Number(input.max||100),value=Number(input.value||0);const p=max>min?((value-min)/(max-min))*100:0;const text=p.toFixed(1)+'%';if(input.style.getPropertyValue('--p')!==text)input.style.setProperty('--p',text);});}
  document.addEventListener('input',event=>{if(event.target.matches?.('input[type="range"]'))ranges();});
  setInterval(()=>{if(!document.hidden)ranges();},220);ranges();
})();
