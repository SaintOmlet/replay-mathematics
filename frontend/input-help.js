(() => {
  'use strict';
  function prepare(paragraph, shortText, options={}) {
    const wrapper=document.createElement('div');wrapper.className='input-help';
    if(shortText!==null&&shortText!==undefined&&String(shortText).trim()) {
      const short=document.createElement('p');short.className='input-help__short muted compact-copy';
      short.textContent=String(shortText);wrapper.append(short);
    }
    const details=document.createElement('details');details.className='input-help__details mathlab__alternative';
    const summary=document.createElement('summary');summary.textContent=typeof options==='string'?options:typeof options?.title==='string'?options.title:'Как выполнить';
    details.append(summary,paragraph);wrapper.append(details);
    return wrapper;
  }
  function mount(container, shortText, longTextOrParagraph, options={}) {
    const paragraph=typeof longTextOrParagraph==='string'?document.createElement('p'):longTextOrParagraph;
    if(typeof longTextOrParagraph==='string')paragraph.textContent=longTextOrParagraph;
    const wrapper=prepare(paragraph,shortText,options);container.append(wrapper);return wrapper;
  }
  window.ReplayInputHelp=Object.freeze({prepare,mount});
})();
