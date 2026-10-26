(() => {
  const dialog=document.querySelector('[data-brand-intro]');if(!dialog)return;
  const soundButton=dialog.querySelector('[data-brand-sound]');
  let sound=true,audio=null,closing=false;
  try{sound=localStorage.getItem('melodex-brand-sound')!=='false';dialog.dataset.motion=localStorage.getItem('melodex-motion')==='false'?'false':'true';}catch(_){}
  function refresh(){soundButton.setAttribute('aria-pressed',String(sound));soundButton.setAttribute('aria-label',sound?'Açılış sesini kapat':'Açılış sesini aç');soundButton.title=sound?'Açılış sesini kapat':'Açılış sesini aç';soundButton.innerHTML='<i data-lucide="'+(sound?'volume-2':'volume-x')+'" aria-hidden="true"></i>';window.lucide?.createIcons();}
  soundButton.addEventListener('click',()=>{sound=!sound;try{localStorage.setItem('melodex-brand-sound',String(sound));}catch(_){}if(!sound&&audio)audio.pause();refresh();});
  function enter(withSound){if(closing)return;closing=true;try{sessionStorage.setItem('melodex-intro-seen-v3','1');}catch(_){}if(withSound&&sound){audio=new Audio('/assets/melodex-logo.wav');audio.volume=.55;audio.play().catch(()=>{});}dialog.classList.add('mx-intro-exit');setTimeout(()=>{dialog.close();document.documentElement.classList.remove('mx-intro-open');document.querySelector('[data-variant]:not([hidden]) [data-brief]')?.focus({preventScroll:true});},matchMedia('(prefers-reduced-motion: reduce)').matches?0:650);}
  dialog.querySelector('[data-brand-enter]').addEventListener('click',()=>enter(true));
  dialog.querySelector('[data-brand-skip]').addEventListener('click',event=>{event.preventDefault();enter(false);});
  dialog.addEventListener('cancel',event=>{event.preventDefault();enter(false);});
  refresh();let seen=false;try{seen=sessionStorage.getItem('melodex-intro-seen-v3')==='1';}catch(_){}
  if(!seen||new URLSearchParams(location.search).get('intro')==='1'){document.documentElement.classList.add('mx-intro-open');dialog.showModal();}
})();
