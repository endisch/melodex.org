  // Added only to the packaged desktop UI; no native filesystem bridge is exposed.
  window.melodexDesktop = Object.freeze({
    chrome: () => ({theme:state.theme,motion:!root.classList.contains('mx-motion-paused')}),
    ready: () => state.ready && !state.busy && !state.recording,
    snapshot: () => {
      if (!state.ready || state.busy || state.recording) return null;
      const w=current();
      return JSON.stringify({theme:state.theme, mode:mode(w), form:form(w),family:w.querySelector('[data-genre-family]')?.value||'',
        genre:choice(w), fusion:w.querySelector('[data-fusion]')?.value||'',
        plan:state.plan, selected:state.selected, additions:[...state.additions],
        result:state.result, tab:state.tab,audio_version:state.audio?(state.desktopAudioRevision||0):null});
    },
    restore: async (saved, audio) => {
      if (!state.ready || state.busy || state.recording) return false;
      stopRhythm();window.melodexAudio?.stop();
      if(state.sourceUrl)URL.revokeObjectURL(state.sourceUrl);
      state.plan=null;state.selected=null;state.result=null;state.additions.clear();
      state.audio=audio||null;state.sourceUrl=null;
      state.desktopAudioRevision=saved.audio_version||0;
      changeTheme(saved.theme||'Stüdyo');const w=current(),f=saved.form||{};
      w.querySelector('[data-brief]').value=String(f.brief||'');
      w.querySelector('[id$="-lyrics"]').value=String(f.lyrics||'');
      w.dataset.tempoEdited=f.auto_tempo===true?'false':'true';w.dataset.rhythmEdited=f.auto_rhythm===true?'false':'true';
      w.querySelector('[data-tempo]').value=Math.max(40,Math.min(240,Number(f.target_bpm)||96));
      w.querySelector('[data-vocal]').value=f.vocal_choice||'';
      w.querySelector('[data-rhythm]').value=f.rhythm||'Pop / 4-4';
      const label=String(saved.genre||'Fikre göre');
      w.querySelectorAll('[data-genres] button').forEach(n=>n.setAttribute('aria-pressed',String(n.textContent.trim()===label)));
      w.querySelector('[data-other-genre]').value=w.querySelector('[data-genres] [aria-pressed=true]')?'':label;
      if(w.querySelector('[data-genre-search]'))w.querySelector('[data-genre-search]').value='';
      if(w.querySelector('[data-genre-family]')){w.querySelector('[data-genre-family]').value=saved.family||'';fillGenreOptions(w,saved.family||'',w.querySelector('[data-other-genre]').value);}
      w.querySelector('[data-fusion]').value=saved.fusion||'';
      const m=['idea','lyrics','audio','recording'].includes(saved.mode)?saved.mode:'idea';
      w.querySelectorAll('[data-mode]').forEach(n=>n.setAttribute('aria-pressed',String(n.dataset.mode===m)));
      w.querySelectorAll('[data-mode-panel]').forEach(n=>n.hidden=n.dataset.modePanel!==m);
      w.querySelector('[data-results]').hidden=true;step(w,1);update(w);showSource();
      if(saved.plan&&Array.isArray(saved.plan.arrangements)&&Array.isArray(saved.plan.compatible)&&Array.isArray(saved.plan.surprise)){
        state.plan=saved.plan;renderPlans(w);
        state.selected=state.plan.arrangements.find(a=>a.id===saved.selected?.id)||null;
        state.additions=new Set((saved.additions||[]).filter(a=>typeof a==='string'));
        if(state.selected){renderChosen(w);step(w,2);w.querySelectorAll('[data-pick]').forEach(n=>n.setAttribute('aria-pressed',String(state.plan.arrangements[Number(n.dataset.pick)].id===state.selected.id)));
          if(saved.result&&typeof saved.result==='object'){state.result=saved.result;state.tab=['style','lyrics','sliders','guide'].includes(saved.tab)?saved.tab:'style';renderOutput(w);step(w,3);}}
      }
      if(audio){try{const r=await fetch('/api/desktop-source');const blob=await r.blob();state.sourceUrl=URL.createObjectURL(blob);await window.melodexAudio?.load(blob,audio.name);}catch(_){}}
      feedback(w,'Projen açıldı. Kaldığın yerden devam edebilirsin.');icons();return true;
    }
  });
