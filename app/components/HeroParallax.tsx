'use client';
import {useEffect,useRef} from 'react';
export default function HeroParallax({children}:{children:React.ReactNode}){
 const ref=useRef<HTMLElement>(null);
 useEffect(()=>{
 const el=ref.current;if(!el)return;const hero=el.parentElement;if(!hero)return;
 const motion=window.matchMedia('(prefers-reduced-motion: reduce)');let frame=0;
 const draw=()=>{frame=0;const r=hero.getBoundingClientRect();const offset=motion.matches?0:Math.min(r.height*.14,Math.max(-r.height*.14,-r.top*.25));el.style.transform='translate3d(0,'+offset+'px,0)'};
 const schedule=()=>{if(!frame)frame=requestAnimationFrame(draw)};
 window.addEventListener('scroll',schedule,{passive:true});window.addEventListener('resize',schedule);motion.addEventListener('change',schedule);schedule();
 return()=>{window.removeEventListener('scroll',schedule);window.removeEventListener('resize',schedule);motion.removeEventListener('change',schedule);cancelAnimationFrame(frame)};
 },[]);
 return <figure ref={ref} className="heritage-hero-photo ranch-parallax">{children}</figure>
}