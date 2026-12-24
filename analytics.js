/* Beat-SP analytics. Nothing loads from Google until the visitor taps Accept.
   Set GA_ID to the site's Google Analytics measurement ID. While empty, everything here is off. */
(function(){
'use strict';
const GA_ID='G-4LCKW15CQC';
if(!GA_ID)return;
const KEY='bsp-analytics',live=location.hostname==='beat-sp.github.io';
const get=()=>{try{return localStorage.getItem(KEY)}catch(e){return null}};
const set=v=>{try{localStorage.setItem(KEY,v)}catch(e){}};
let on=false;
window.dataLayer=window.dataLayer||[];
function gtag(){dataLayer.push(arguments)}
const track=(name,data)=>{if(on)gtag('event',name,data||{})};

function start(){
  if(on)return;on=true;
  gtag('consent','default',{ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied',analytics_storage:'granted'});
  gtag('js',new Date());
  gtag('config',GA_ID,{allow_google_signals:false,allow_ad_personalization_signals:false});
  if(live){const s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id='+GA_ID;document.head.appendChild(s)}
  watchSections();
}
function forget(){
  window['ga-disable-'+GA_ID]=true;on=false;
  document.cookie.split(';').forEach(c=>{const n=c.split('=')[0].trim();if(/^_ga/.test(n))['',';domain='+location.hostname].forEach(d=>document.cookie=n+'=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/'+d)});
}

// Consent bar. The page shrinks to make room, so nothing is covered.
let bar;
const room=()=>document.documentElement.style.setProperty('--bsp-c',(bar?bar.offsetHeight:0)+'px');
function choose(v){set(v);bar.remove();bar=null;room();v==='yes'?start():forget()}
function ask(){
  if(bar)return;
  bar=document.createElement('div');bar.id='bsp-consent';bar.setAttribute('role','region');bar.setAttribute('aria-label','Analytics choice');
  bar.innerHTML='<div><p>Allow Google Analytics cookies? <em>They show us how people use Beat-SP.</em> <a href="privacy.html">Privacy</a></p><span><button type="button" data-v="no">Decline</button><button type="button" data-v="yes">Accept</button></span></div>';
  bar.onclick=e=>{const b=e.target.closest('button');if(b)choose(b.dataset.v)};
  document.body.appendChild(bar);room();addEventListener('resize',room);
}

// Homepage: which sections people reach, once each per visit to the page
function watchSections(){
  if(!('IntersectionObserver' in window))return;
  const o=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){o.unobserve(e.target);track('section_view',{section:e.target.dataset.track})}}),{rootMargin:'-35% 0px -35% 0px'});
  document.querySelectorAll('[data-track]').forEach(e=>o.observe(e));
}
const page=(location.pathname.split('/').pop()||'index.html').replace('.html','');
document.addEventListener('click',e=>{
  if(!(e.target instanceof Element))return;
  if(e.target.closest('[data-privacy]')){e.preventDefault();ask();return}
  const a=e.target.closest('a[href^="stock-"]');
  if(a)return track('stock_page_click',{target_page:a.getAttribute('href').replace('.html',''),link_area:a.closest('#bsp-nav')?'menu':a.closest('#goal')?'goal_calculator':'stock_list'});
  const b=e.target.closest('button');if(!b)return;
  const anim={hPlay:'monthly_saving',cPlay:'compare_returns',rPlay:'early_start'}[b.id];
  if(anim)return track('animation_replay',{animation:anim});
  if(page==='stock-validation-rules'&&b.dataset.t)return track('ticker_select',{ticker:b.dataset.t,source_page:'rules'});
  if(page==='stock-trend-graph'){
    if(b.classList.contains('wg-chip'))return track('ticker_select',{ticker:b.textContent.trim(),source_page:'chart'});
    if(b.dataset.r)return track('chart_range',{range:b.dataset.r});
  }
});
// The year slider, and the calculator. Dollar amounts are never sent, only a broad return range.
let wait;
document.addEventListener('change',e=>{
  const id=e.target.id;
  if(id==='hR'||id==='cR')return track('year_slider',{});
  if(!['iG','iS','iM','iY'].includes(id))return;
  clearTimeout(wait);wait=setTimeout(()=>{
    const t=document.getElementById('need').textContent,n=parseFloat(t);
    const r=t==='N/A'?'none':t.includes('+')||n>20?'over_20':n>15?'15_to_20':n>10?'10_to_15':n>5?'5_to_10':n>0?'0_to_5':'savings_only';
    track('goal_calculated',{needed_return:r});
  },1500);
});

const saved=get();
if(saved==='yes')start();
else if(saved!=='no'&&!navigator.globalPrivacyControl)ask();
if(/^stock-/.test(page)){const p=document.createElement('p');p.className='bsp-priv';p.innerHTML='<a href="privacy.html">Privacy and analytics choice</a>';document.body.appendChild(p)}
})();
