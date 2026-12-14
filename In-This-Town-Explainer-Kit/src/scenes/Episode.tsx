import React from "../../../Longform-YT-Studio/remotion_app/node_modules/react";
import { AbsoluteFill, Audio, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "../../../Longform-YT-Studio/remotion_app/node_modules/remotion";
import { theme as c } from "../theme";

const chapters = [
  {start:0,end:30,title:"THE RULE",tag:"A world in one sentence",caption:"Every promise becomes a glowing thread.",color:c.blue},
  {start:30,end:95,title:"WHY IT HOOKS",tag:"Curiosity → consequence",caption:"Your brain starts testing the rule before the video explains it.",color:c.lime},
  {start:95,end:155,title:"THE STORY ENGINE",tag:"Rule → person → payoff",caption:"One rule. One person with something to lose.",color:c.coral},
  {start:155,end:225,title:"AI: THE STORY ROOM",tag:"Options are cheap. Taste is the filter.",caption:"Generate alternatives; keep the one that can be seen and felt.",color:c.blue},
  {start:225,end:295,title:"BUILD A LIVING TOWN",tag:"Blockout → performance",caption:"The frame keeps living around the hero.",color:c.lime},
  {start:295,end:355,title:"VOICE, CUT, SOUND",tag:"Speech is the timing spine",caption:"The thread lands on the promise—not before it.",color:c.coral},
  {start:355,end:395,title:"HUMAN QC",tag:"Catch it. Fix it. Make it mean something.",caption:"A missing handoff is a continuity error, not a twist.",color:c.blue},
  {start:395,end:447,title:"THE PAYOFF",tag:"The rule never changed. The town did.",caption:"Direction turns a premise into a story.",color:c.lime},
];
const sec=(x:number)=>x*30;
const eased=(frame:number, at:number, fps:number)=>spring({frame:frame-at,fps,config:c.spring});
const tick=(t:number, speed:number, phase:number)=>Math.sin(t*speed+phase);

const TownWorld:React.FC<{t:number; dramatic:boolean}> = ({t,dramatic}) => {
  const people=Array.from({length:9},(_,i)=>{
    const x=((i*143+t*(16+i%3*4))%1140)-60;
    const y=444+(i%3)*35;
    const bob=Math.sin(t*7+i*2)*3;
    return <g key={i} transform={`translate(${x} ${y+bob})`}>
      <circle cx="0" cy="-28" r="11" fill={["#F4C9A8","#C38F70","#EBC5AC","#9F6E56"][i%4]} stroke="#222831" strokeWidth="2"/>
      <rect x="-10" y="-17" width="20" height="25" rx="4" fill={["#FF786E","#526DFF","#D7E98C","#B7A1E8"][i%4]} stroke="#222831" strokeWidth="2"/>
      <path d={`M-6 7 l${Math.sin(t*7+i)*8} 18 M6 7 l${-Math.sin(t*7+i)*8} 18 M-9 -8 l${tick(t,4,i)*7} 14 M9 -8 l${-tick(t,4,i)*7} 14`} stroke="#222831" strokeWidth="4" strokeLinecap="round"/>
    </g>;
  });
  const carX=((t*95)%1500)-170;
  return <svg width="100%" height="100%" viewBox="0 0 1280 590" preserveAspectRatio="xMidYMid slice">
    <defs><linearGradient id="sky" x2="0" y2="1"><stop stopColor={dramatic?"#C7D3FF":"#EAF0FF"}/><stop offset="1" stopColor={dramatic?"#FFE2BF":"#F8F9FC"}/></linearGradient><filter id="shadow"><feGaussianBlur stdDeviation="9"/></filter></defs>
    <rect width="1280" height="590" fill="url(#sky)"/>
    {[0,1,2,3].map((i)=><g key={i} opacity=".65" transform={`translate(${((t*12+i*350)%1500)-100} ${68+i%2*44})`}><ellipse rx="64" ry="17" fill="white"/><ellipse cx="35" cy="-9" rx="35" ry="20" fill="white"/></g>)}
    <circle cx={970-t*1.2%450} cy={145+t*.18%28} r="48" fill="#FFE39A" opacity=".8"/>
    <path d="M0 390H1280V590H0z" fill="#BCC6AA"/>
    <path d="M0 448H1280V590H0z" fill="#69727D"/>
    <path d="M0 489H1280" stroke="#FFF8D7" strokeWidth="5" strokeDasharray="42 40"/>
    {[0,1,2,3,4].map(i=>{const x=i*290-((t*20)%290);const col=["#FFDED0","#D8E1FF","#F3E8C8","#D9EBC8","#EADDF3"][i%5];return <g key={i} transform={`translate(${x} 0)`}>
      <ellipse cx="145" cy="406" rx="125" ry="16" fill="#333" opacity=".15" filter="url(#shadow)"/>
      <rect x="34" y="245" width="218" height="164" rx="5" fill={col} stroke="#242A33" strokeWidth="4"/>
      <path d="M20 250L143 151L266 250" fill={i%2?"#929BB0":"#59647A"} stroke="#242A33" strokeWidth="5"/>
      {[0,1,2].map(w=><g key={w}><rect x={57+w*62} y="279" width="36" height="43" fill="#BCE8F2" stroke="#242A33" strokeWidth="3"/><path d={`M${75+w*62} 279v43`} stroke="#fff" strokeWidth="2"/></g>)}
      <rect x="122" y="342" width="44" height="67" fill="#B88868" stroke="#242A33" strokeWidth="3"/>
      <rect x="33" y="231" width="220" height="20" fill="#FFF" stroke="#242A33" strokeWidth="3"/>
    </g>;})}
    <g transform={`translate(${carX} 472)`}><rect x="0" y="-28" width="110" height="36" rx="13" fill="#F5C94F" stroke="#222831" strokeWidth="3"/><path d="M20 -28l15-24h44l18 24" fill="#F5C94F" stroke="#222831" strokeWidth="3"/><circle cx="25" cy="12" r="12" fill="#252932"/><circle cx="85" cy="12" r="12" fill="#252932"/></g>
    {people}
    <path d={`M0 ${dramatic?315:298} Q320 ${280+Math.sin(t)*26} 645 ${335+Math.cos(t*.8)*16} T1280 314`} fill="none" stroke={c.blue} strokeWidth={dramatic?12:7} strokeLinecap="round" strokeDasharray={dramatic?"0":"14 10"} opacity=".9"/>
    {[0,1,2,3,4].map(i=><circle key={i} cx={(t*105+i*250)%1280} cy={310+Math.sin(t*1.5+i)*32} r="7" fill={c.lime} stroke="#222831" strokeWidth="2"/>)}
    {[0,1,2,3].map(i=><g key={i} transform={`translate(${70+i*360} ${218+Math.sin(t*1.2+i*2)*4})`}><path d="M0 78V20M-30 42H30" stroke="#454D5A" strokeWidth="5"/><circle cx="0" cy="14" r="19" fill="#FFF0C5" opacity={.8+Math.sin(t*3+i)*.15}/></g>)}
  </svg>;
};

const BlockPerson:React.FC<{x:number;y:number;scale?:number;t:number;action:number}> = ({x,y,scale=1,t,action})=>{
 const a=Math.sin(t*6+action)*17, bob=Math.sin(t*12+action)*3;
 return <g transform={`translate(${x} ${y+bob}) scale(${scale})`}><ellipse cx="0" cy="5" rx="37" ry="8" fill="#161B25" opacity=".14"/>
  <rect x="-19" y="-92" width="38" height="45" rx="5" fill="#EDB996" stroke="#161B25" strokeWidth="3"/><path d="M-20 -93Q-25 -129 0 -126Q26 -126 20 -93" fill="#4C332C"/>
  <circle cx="-7" cy="-75" r="2.7" fill="#161B25"/><circle cx="7" cy="-75" r="2.7" fill="#161B25"/><path d="M-6 -64q6 5 12 0" fill="none" stroke="#161B25" strokeWidth="2"/>
  <rect x="-25" y="-46" width="50" height="53" rx="8" fill="#526DFF" stroke="#161B25" strokeWidth="3"/>
  <path d={`M-24 -34L-43 ${-14+a*.2} M24 -34L44 ${-14-a*.2}`} stroke="#EDB996" strokeWidth="12" strokeLinecap="round"/>
  <path d={`M-12 7l${a*.45} 38 M12 7l${-a*.45} 38`} stroke="#323B4E" strokeWidth="14" strokeLinecap="round"/>
  {action>0?<path d="M35 -70Q70 -105 90 -70T145 -70" fill="none" stroke={c.blue} strokeWidth="5" strokeDasharray="8 6"/>:null}
 </g>;
};

const Diagram:React.FC<{mode:number;t:number}> = ({mode,t})=>{
 const labels=mode%4===0?["RULE","NORMAL LIFE","BUT ME?","CONSEQUENCE","TURN"]:mode%4===1?["PROMISE","THREAD","MAYA","TOWN","PAYOFF"]:mode%4===2?["IDEA","BEATS","SHOTS","WORLD","CUT"]:["VOICE","ACTION","CAMERA","SOUND","QC"];
 return <div style={{display:"flex",alignItems:"center",justifyContent:"center",gap:12,transform:`translateY(${Math.sin(t*1.5)*5}px)`}}>{labels.map((label,i)=>{const p=spring({frame:(t*30)-i*5,fps:30,config:c.spring});return <React.Fragment key={label}><div style={{opacity:p,transform:`translateY(${(1-p)*24}px) scale(${.94+p*.06})`,background:i===Math.floor(t%labels.length)?c.lime:c.white,border:`1px solid ${c.line}`,borderRadius:16,padding:"19px 17px",fontSize:13,letterSpacing:1,fontWeight:800,boxShadow:"0 14px 35px #24314b12",whiteSpace:"nowrap"}}>{label}</div>{i<labels.length-1?<span style={{color:c.blue,fontWeight:800,opacity:p}}>→</span>:null}</React.Fragment>;})}</div>
};

export const Episode:React.FC=()=>{
 const f=useCurrentFrame(); const {fps}=useVideoConfig(); const t=f/fps;
 const chapter=chapters.find(x=>t>=x.start&&t<x.end)??chapters[chapters.length-1];
 const ci=chapters.indexOf(chapter); const local=t-chapter.start; const beat=Math.floor(local/6.2); const phase=local%6.2;
 const reveal=eased(f,fps*chapter.start,fps); const pulse=1+Math.sin(f/22)*.008;
 const heroX=ci===0?640:ci<5?880:ci===5?920:870;
 const cameraX=Math.sin(t*.18)*20; const isTown=ci===0||ci===2||ci===4||ci===6||ci===7;
 const meter=interpolate(f,[sec(chapter.start),sec(chapter.end)],[0,100],{extrapolateLeft:"clamp",extrapolateRight:"clamp"});
 const beatText=["A rule you can repeat","Watch it change one life","Now the stakes rise","One fair turn changes everything","The world reacts with her"][beat%5];
 const exact=ci===0||ci===7;
 return <AbsoluteFill style={{background:c.paper,color:c.ink,fontFamily:c.font,overflow:"hidden"}}>
  <AbsoluteFill style={{backgroundImage:`radial-gradient(circle at ${25+Math.sin(t*.13)*4}% ${23+Math.cos(t*.17)*3}%,${chapter.color}13,transparent 32%),linear-gradient(${(f%48)}px ${(f%48)}px,transparent 1px),linear-gradient(90deg,${(f%48)}px ${(f%48)}px,transparent 1px)`,backgroundSize:"auto,48px 48px,48px 48px",opacity:.8}}/>
  {isTown?<div style={{position:"absolute",inset:0,clipPath:ci===0?"inset(0 0 0 0)":"inset(8% 4% 18% 29% round 24px)",borderRadius:ci===0?0:24,overflow:"hidden",boxShadow:ci===0?"none":"0 40px 90px #1c263b20",transform:`translateX(${cameraX}px) scale(${1.015+Math.sin(t*.12)*.012})`}}><TownWorld t={t} dramatic={ci===0||ci===7}/></div>:null}
  {isTown&&ci!==0?<AbsoluteFill style={{background:"linear-gradient(90deg,#F8F9FC 0%,#F8F9FC 32%,rgba(248,249,252,.0) 64%)"}}/>:null}
  <div style={{position:"absolute",top:37,left:54,right:54,display:"flex",alignItems:"center",justifyContent:"space-between",zIndex:2}}><div style={{display:"flex",gap:11,alignItems:"center"}}><div style={{background:c.ink,color:"white",borderRadius:7,width:28,height:28,display:"grid",placeItems:"center",fontWeight:900}}>T</div><span style={{fontSize:11,fontWeight:800,letterSpacing:2}}>A STORY, BUILT</span></div><span style={{fontSize:11,letterSpacing:1.5,color:c.inkSoft}}>FIELD NOTES　/　IN THIS TOWN</span></div>
  {ci===0?<>
    <div style={{position:"absolute",left:54,top:103,width:440,zIndex:3,padding:"23px 25px 25px",boxSizing:"border-box",borderRadius:20,background:"#F8F9F2F2",border:"1px solid #FFFFFFE8",boxShadow:"0 22px 54px #1d26391c",transform:`translateY(${interpolate(reveal,[0,1],[8,0])}px) scale(${interpolate(reveal,[0,1],[.985,1])})`,opacity:1}}><div style={{fontSize:12,fontWeight:800,color:c.blue,letterSpacing:1.25,marginBottom:17}}>WHY “IN THIS TOWN” HOOKS YOU</div><div style={{fontSize:52,lineHeight:1.02,fontWeight:800,letterSpacing:-2.3}}>Every promise<br/>becomes a<br/><span style={{color:c.blue,fontSize:61}}>thread.</span></div><div style={{marginTop:16,fontSize:16,color:c.inkSoft}}>Then we trace the AI pipeline behind the story.</div></div>
    <div style={{position:"absolute",inset:"0 0 0 42%",transform:`scale(${pulse})`}}><BlockPerson x={780} y={432} scale={1.2} t={t} action={1}/><BlockPerson x={1060} y={475} scale={.82} t={t+1.6} action={0}/><div style={{position:"absolute",right:95,bottom:118,padding:"12px 18px",borderRadius:12,background:"#fff",boxShadow:"0 16px 42px #1d26391f",fontWeight:700,fontSize:13,transform:`translateY(${Math.sin(t*2)*4}px)`}}>“I’ll be home by sunset.”</div></div>
  </>:null}
  {ci!==0&&ci!==7?<div style={{position:"absolute",left:66,top:142,width:ci===4?395:475,zIndex:3,opacity:reveal}}><div style={{fontSize:12,color:chapter.color===c.lime?"#708C25":chapter.color,fontWeight:850,letterSpacing:2}}>{`CHAPTER 0${ci}  /  ${chapter.title}`}</div><div style={{fontSize:48,fontWeight:800,letterSpacing:-2.2,lineHeight:1.04,marginTop:17}}>{chapter.tag}</div><div style={{fontSize:18,lineHeight:1.5,color:c.inkSoft,marginTop:18,maxWidth:440}}>{chapter.caption}</div>
    {ci===1?<div style={{marginTop:32,display:"grid",gap:12}}>{["Curiosity gap","Prove the rule","Make it personal","Pay off fairly"].map((x,i)=><div key={x} style={{opacity:eased(f,fps*chapter.start+i*5,fps),padding:"12px 15px",borderRadius:12,background:c.white,border:`1px solid ${c.line}`,transform:`translateX(${Math.sin(t*1.5+i)*3}px)`,fontWeight:700}}><span style={{color:c.blue,marginRight:12}}>0{i+1}</span>{x}</div>)}</div>:null}
    {ci===2?<div style={{marginTop:38}}><Diagram mode={ci} t={local}/></div>:null}
    {ci===3?<div style={{marginTop:28,background:"#fff",border:`1px solid ${c.line}`,borderRadius:16,padding:17,boxShadow:"0 16px 45px #25304c12",fontFamily:"Consolas,monospace",fontSize:13,lineHeight:1.9}}><span style={{color:c.blue}}>rule</span>: “promises make threads”<br/><span style={{color:c.blue}}>deadline</span>: sunset<br/><span style={{color:c.blue}}>payoff</span>: community helps Maya</div>:null}
    {ci===5?<div style={{marginTop:38,height:58,display:"flex",alignItems:"center",gap:4}}>{Array.from({length:36},(_,i)=><div key={i} style={{width:5,height:12+Math.abs(Math.sin(i*2+t*4))*44,background:i%6===0?chapter.color:"#AEB9D0",borderRadius:4}}/>)}</div>:null}
    {ci===6?<div style={{marginTop:30,background:"#fff",borderRadius:14,padding:16,border:`1px solid ${c.line}`,fontWeight:700,lineHeight:2}}><div style={{color:c.coral}}>× Thread suddenly changes owner</div><div style={{color:"#668A27"}}>✓ Show the handoff and the choice</div></div>:null}
  </div>:null}
  {ci===4?<div style={{position:"absolute",right:88,top:140,width:440,height:420,border:"1px solid #dfe3ec",borderRadius:22,background:"#ffffff9c",boxShadow:"0 30px 80px #11182717",zIndex:3,overflow:"hidden"}}><div style={{position:"absolute",left:18,top:16,fontSize:10,letterSpacing:1.5,fontWeight:800,color:c.inkSoft}}>STREET BLOCKOUT · PASS {String(beat+1).padStart(2,"0")}</div><div style={{position:"absolute",inset:"44px 0 0"}}><TownWorld t={t*1.4} dramatic={false}/><BlockPerson x={250+Math.sin(t)*20} y={300} t={t} action={1}/></div></div>:null}
  {!isTown&&ci!==0?<div style={{position:"absolute",right:48,top:196,width:640,height:270,display:"grid",placeItems:"center",zIndex:3}}><Diagram mode={beat+ci} t={local}/><div style={{position:"absolute",bottom:20,right:5,fontSize:11,color:c.inkSoft,letterSpacing:1.2}}>OPTIONS → DIRECTOR → REVIEW</div></div>:null}
  {ci===7?<><div style={{position:"absolute",left:240,right:240,top:190,zIndex:4,textAlign:"center",opacity:reveal,transform:`translateY(${Math.sin(t)*4}px)`,padding:"24px 20px",borderRadius:22,background:"#F8F9F2E8",border:"1px solid #FFFFFFD9",boxShadow:"0 18px 55px #1b243322"}}><div style={{fontSize:16,letterSpacing:2,fontWeight:800,color:c.blue}}>THE RULE NEVER CHANGED</div><div style={{fontSize:45,fontWeight:800,letterSpacing:-1.5,marginTop:14}}>The town chose to help.</div><div style={{fontSize:17,color:c.inkSoft,marginTop:12}}>AI speeds the options. Direction makes the story.</div></div><div style={{position:"absolute",right:128,bottom:123,zIndex:3}}><BlockPerson x={0} y={0} scale={.95} t={t} action={1}/></div></>:null}
  <div style={{position:"absolute",left:0,right:0,bottom:0,height:98,background:"linear-gradient(0deg,#F8F9FC 65%,#F8F9FC00)",zIndex:5}}/>
  <div style={{position:"absolute",left:54,right:54,bottom:35,zIndex:6,display:"flex",alignItems:"center",gap:18}}><div style={{fontSize:10,fontWeight:800,letterSpacing:1.5,color:c.inkSoft,width:168}}>{chapter.title}</div><div style={{height:4,flex:1,borderRadius:4,background:c.line,overflow:"hidden"}}><div style={{height:"100%",width:`${meter}%`,borderRadius:4,background:chapter.color}}/></div><div style={{fontSize:11,fontWeight:750,fontVariantNumeric:"tabular-nums",color:c.inkSoft}}>{String(Math.floor(t/60)).padStart(2,"0")}:{String(Math.floor(t%60)).padStart(2,"0")}</div></div>
  <div style={{position:"absolute",right:68,top:99,padding:"9px 13px",background:"#ffffffcf",border:`1px solid ${c.line}`,borderRadius:99,fontSize:10,letterSpacing:1.2,fontWeight:800,color:c.inkSoft,zIndex:5,opacity:.9}}>{beatText}</div>
  <AbsoluteFill style={{pointerEvents:"none",mixBlendMode:"soft-light",background:"linear-gradient(110deg,#526dff04,transparent 50%,#c1f07a06)"}}/>
  <AbsoluteFill style={{pointerEvents:"none",opacity:.065,mixBlendMode:"multiply",backgroundImage:`url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.3'/%3E%3C/svg%3E")`,backgroundSize:`180px 180px`,backgroundPosition:`${(f*3)%180}px ${(f*7)%180}px`}}/>
  <AbsoluteFill style={{pointerEvents:"none",background:"radial-gradient(ellipse,transparent 60%,#121a2b0a 100%)"}}/>
  <Audio src={staticFile("guide-voice.wav")} volume={1}/><Audio src={staticFile("music.wav")} volume={.36}/>
 </AbsoluteFill>;
};
