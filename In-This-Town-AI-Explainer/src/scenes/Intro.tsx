import React from "../../../Longform-YT-Studio/remotion_app/node_modules/react";
import { AbsoluteFill, Audio, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "../../../Longform-YT-Studio/remotion_app/node_modules/remotion";
import { theme } from "../theme";

const enter = (frame: number, fps: number, at: number) => spring({ frame: frame - at, fps, config: theme.spring });
const lift = (p: number, distance = 32) => `translateY(${interpolate(p, [0, 1], [distance, 0])}px) scale(${interpolate(p, [0, 1], [0.96, 1])})`;

const Eyebrow: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <div style={{fontFamily: theme.font, fontSize: 13, fontWeight: 650, letterSpacing: 2.1, textTransform: "uppercase", color: theme.muted, ...style}}>{children}</div>
);

const Town: React.FC = () => (
  <svg width="380" height="231" viewBox="0 0 480 292" fill="none" aria-label="Minimal block-built town">
    <path d="M32 232H448" stroke="#D8DBDF" strokeWidth="2"/>
    <path d="M80 232V118L128 85L176 118V232" fill="#F0F2F4" stroke="#23272B" strokeWidth="2.4" strokeLinejoin="round"/>
    <path d="M68 120L128 78L188 120" stroke="#23272B" strokeWidth="3" strokeLinejoin="round"/>
    <path d="M103 151H124V178H103zM139 151H160V178H139zM116 194H141V232H116z" fill="#DCE2EB" stroke="#23272B" strokeWidth="2"/>
    <path d="M214 232V98H300V232" fill="#EAF1FF" stroke="#23272B" strokeWidth="2.4"/>
    <path d="M214 98L256 65L300 98" fill="#DCE6FF" stroke="#23272B" strokeWidth="2.4" strokeLinejoin="round"/>
    <path d="M231 117H252V139H231zM264 117H284V139H264zM231 153H252V175H231zM264 153H284V175H264z" fill="#fff" stroke="#23272B" strokeWidth="1.8"/>
    <path d="M335 232V142L374 116L414 142V232" fill="#F3F4EF" stroke="#23272B" strokeWidth="2.4" strokeLinejoin="round"/>
    <path d="M324 145L374 108L425 145" stroke="#23272B" strokeWidth="3" strokeLinejoin="round"/>
    <path d="M351 163H368V184H351zM380 163H397V184H380zM365 201H384V232H365z" fill="#E3E8DB" stroke="#23272B" strokeWidth="1.8"/>
    <path d="M48 232L75 215L102 232M301 232L322 214L344 232M180 232L197 220L214 232" stroke="#B8EB73" strokeWidth="5" strokeLinecap="round"/>
    <circle cx="256" cy="203" r="9" fill="#4C66FF" stroke="#23272B" strokeWidth="2"/>
    <path d="M256 213V238M256 222L244 231M256 222L268 231" stroke="#23272B" strokeWidth="3" strokeLinecap="round"/>
    <circle cx="403" cy="78" r="5" fill="#4C66FF"/><circle cx="419" cy="63" r="2.5" fill="#B8EB73"/>
  </svg>
);

export const Intro: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const card = enter(frame, fps, 9);
  const scene = enter(frame, fps, 92);
  const title = enter(frame, fps, 224);
  const word = enter(frame, fps, 10);
  const endFade = interpolate(frame, [286, 299], [1, 0], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const drift = Math.sin(frame / 33) * 3;
  const mesh = `radial-gradient(circle at ${27 + Math.sin(frame / 80) * 2}% ${27 + Math.cos(frame / 67) * 2}%, rgba(76,102,255,.055), transparent 26%), radial-gradient(circle at 82% 75%, rgba(184,235,115,.09), transparent 22%)`;

  return <AbsoluteFill style={{backgroundColor: theme.paper, color: theme.ink, fontFamily: theme.font, overflow: "hidden"}}>
    {/* Layer 1: softly drifting paper mesh and hairline grid */}
    <AbsoluteFill style={{backgroundImage: `${mesh}, linear-gradient(rgba(25,30,35,.025) 1px, transparent 1px), linear-gradient(90deg, rgba(25,30,35,.025) 1px, transparent 1px)`, backgroundSize: "auto, 48px 48px, 48px 48px", backgroundPosition: `${frame % 48}px ${frame % 48}px`}}/>
    {/* Layer 2: the conceptual media plate */}
    {frame < 205 ? <div style={{position:"absolute", right:72, top:168, width:492, height:332, borderRadius:26, background:"linear-gradient(150deg,#fff,rgba(248,249,252,.84))", border:"1px solid rgba(23,25,28,.09)", boxShadow:theme.shadow, transform:`translateY(${drift}px) scale(${interpolate(scene,[0,1],[.96,1])})`, opacity:interpolate(frame,[172,200],[1,0],{extrapolateLeft:"clamp",extrapolateRight:"clamp"})}}>
      <div style={{position:"absolute",left:22,top:20,display:"flex",gap:7}}><i style={{width:8,height:8,borderRadius:9,background:"#FF6D69"}}/><i style={{width:8,height:8,borderRadius:9,background:"#F4C95D"}}/><i style={{width:8,height:8,borderRadius:9,background:"#7DCC83"}}/></div>
      <Eyebrow style={{position:"absolute",left:24,top:49,fontSize:10,letterSpacing:1.5}}>WORLD BUILD · PASS 01</Eyebrow>
      <div style={{position:"absolute",left:52,top:64,transform:`translateY(${interpolate(scene,[0,1],[24,0])}px)`,opacity:scene}}><Town/></div>
      <div style={{position:"absolute",left:26,bottom:17,fontSize:11,color:theme.muted,letterSpacing:.4}}>BLOCKOUT → LIGHT → CAMERA</div>
      <div style={{position:"absolute",right:22,bottom:14,width:10,height:10,borderRadius:9,background:theme.green}}/>
    </div> : null}
    {frame < 205 ? <div style={{position:"absolute",left:74,top:205,width:390,padding:"24px 26px",borderRadius:18,background:"#fff",border:"1px solid rgba(23,25,28,.10)",boxShadow:"0 18px 60px rgba(25,30,45,.09)",opacity:card*interpolate(frame,[179,199],[1,0],{extrapolateLeft:"clamp",extrapolateRight:"clamp"}),transform:`translateY(${interpolate(card,[0,1],[28,0])+Math.sin(frame/32)*2}px) scale(${interpolate(card,[0,1],[.96,1])})`,zIndex:3}}>
      <div style={{display:"flex",alignItems:"center",justifyContent:"space-between",marginBottom:23}}><Eyebrow style={{fontSize:10}}>STORY SEED</Eyebrow><span style={{fontSize:11,color:theme.accent,fontWeight:700}}>01 / 04</span></div>
      <div style={{fontSize:28,fontWeight:560,letterSpacing:-1,lineHeight:1.19}}>In this town,<br/>no one can <span style={{position:"relative",whiteSpace:"nowrap"}}>tell the truth.<span style={{position:"absolute",left:0,right:0,bottom:-4,height:7,background:theme.green,zIndex:-1,borderRadius:9,transform:`scaleX(${word})`,transformOrigin:"left"}}/></span></div>
      <div style={{display:"flex",gap:8,marginTop:24,alignItems:"center"}}><span style={{width:7,height:7,borderRadius:9,background:theme.accent}}/><span style={{fontSize:12,color:theme.muted}}>ONE RULE → A CHAIN OF CONSEQUENCES</span></div>
    </div> : null}
    {/* Layer 3: kinetic typography and workflow markers */}
    <div style={{position:"absolute",left:0,right:0,top:48,display:"flex",justifyContent:"space-between",padding:"0 72px",alignItems:"center",opacity:interpolate(frame,[0,7],[0,1],{extrapolateLeft:"clamp",extrapolateRight:"clamp"})}}>
      <div style={{display:"flex",alignItems:"center",gap:10}}><span style={{width:23,height:23,borderRadius:7,background:theme.ink,color:"white",display:"grid",placeItems:"center",fontWeight:800,fontSize:13}}>T</span><Eyebrow style={{fontSize:10,letterSpacing:1.5,color:theme.ink}}>A STORY, BUILT</Eyebrow></div>
      <Eyebrow style={{fontSize:10,letterSpacing:1.6}}>FIELD NOTES  /  001</Eyebrow>
    </div>
    {frame < 205 ? <div style={{position:"absolute",left:80,bottom:98,fontSize:64,fontWeight:720,letterSpacing:-3.5,lineHeight:.99,opacity:interpolate(frame,[5,20,173,195],[0,1,1,0],{extrapolateLeft:"clamp",extrapolateRight:"clamp"}),transform:`translateY(${interpolate(enter(frame,fps,5),[0,1],[30,0])}px)`}}>
      <span>From a rule</span><br/><span style={{color:theme.muted,fontWeight:450}}>to a whole </span><span style={{color:theme.accent}}>world.</span>
    </div> : null}
    {frame >= 205 ? <div style={{position:"absolute",left:72,right:72,top:177,bottom:83,display:"flex",flexDirection:"column",justifyContent:"center",opacity:title,transform:lift(title,36),zIndex:4}}>
      <div style={{position:"absolute",right:22,top:-76,width:390,height:250,opacity:.9,transform:`translateY(${drift}px) scale(.82)`,filter:"drop-shadow(0 18px 22px rgba(23,25,28,.12))"}}><Town/></div>
      <Eyebrow style={{color:theme.accent,marginBottom:20}}>THE HIDDEN PIPELINE</Eyebrow>
      <div style={{fontSize:66,lineHeight:1.02,fontWeight:730,letterSpacing:-3.4,maxWidth:900}}>How AI makes<br/><span style={{color:theme.muted,fontWeight:470}}>“In This Town” videos</span></div>
      <div style={{display:"flex",alignItems:"center",gap:12,marginTop:26,fontSize:18,color:theme.muted}}><span style={{width:34,height:2,background:theme.green}}/>The story. The shots. The human choices.</div>
      <div style={{position:"absolute",bottom:-27,left:0,right:0,display:"flex",alignItems:"center",gap:14}}><span style={{fontSize:10,letterSpacing:1.5,fontWeight:700,color:theme.muted}}>IDEA</span>{["SCRIPT","WORLD","CAMERA","EDIT"].map((x,i)=><React.Fragment key={x}><span style={{fontSize:10,letterSpacing:1.2,fontWeight:700,color:i===3?theme.accent:theme.ink,opacity:interpolate(enter(frame,fps,220+i*5),[0,1],[0,1])}}>{x}</span>{i<3?<span style={{width:37,height:1,background:theme.faint}}/>:null}</React.Fragment>)}</div>
    </div> : null}
    {/* Layer 4: a barely-there soft-light tonal glaze */}
    <AbsoluteFill style={{pointerEvents:"none",background:"linear-gradient(125deg,rgba(76,102,255,.012),transparent 45%,rgba(184,235,115,.018))",mixBlendMode:"soft-light"}}/>
    {/* Layer 5: film grain and quiet edge falloff */}
    <AbsoluteFill style={{pointerEvents:"none",backgroundImage:`url("data:image/svg+xml,%3Csvg viewBox='0 0 180 180' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.18'/%3E%3C/svg%3E")`,backgroundSize:"180px",opacity:.11,mixBlendMode:"multiply"}}/>
    <AbsoluteFill style={{pointerEvents:"none",background:"radial-gradient(ellipse,transparent 56%,rgba(20,25,30,.045) 100%)",opacity:endFade}}/>
    <Audio src={staticFile("voice.wav")} volume={1}/><Audio src={staticFile("bed.wav")} volume={0.36}/>
  </AbsoluteFill>;
};
