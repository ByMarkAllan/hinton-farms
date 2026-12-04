import {NextResponse} from 'next/server';
export const runtime='nodejs';
const reply=(error:string,status:number)=>NextResponse.json({error},{status});
export async function POST(req:Request){
 const url=process.env.SUPABASE_URL,key=process.env.SUPABASE_SECRET_KEY;
 if(!url||!key)return reply('Inquiry form temporarily unavailable. Please email hello@hintfarms.com.',503);
 if(new URL(url).hostname!=='crrazcbqnphjiwlmbllf.supabase.co')return reply('Configuration unavailable',503);
 try{
 if(!req.headers.get('content-type')?.startsWith('application/json'))return reply('Invalid content type',415);
 const reader=req.body?.getReader();if(!reader)return reply('Invalid request',400);let size=0;const decoder=new TextDecoder();let raw='';while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>16000){await reader.cancel();return reply('Request too large',413)}raw+=decoder.decode(value,{stream:true})}raw+=decoder.decode();
 const b=JSON.parse(raw);if(!b||typeof b!=='object')return reply('Invalid request',400);
 const field=(k:string)=>typeof b[k]==='string'?b[k].trim():'';
 const name=field('name'),email=field('email'),message=field('message'),category=field('category');
 if(!name||name.length>120||email.length>254||!/^\S+@[^\s@]+\.[^\s@]+$/.test(email)||!message||message.length>4000||!['general','stay','tour','education','partnership'].includes(category)||field('website'))return reply('Please check your submission',400);
 const environment=process.env.VERCEL_ENV==='production'?'production':process.env.VERCEL_ENV==='preview'?'preview':'development';
 const id=crypto.randomUUID();
 const headers:Record<string,string>={apikey:key,'Content-Type':'application/json'};if(!key.startsWith('sb_secret_'))headers.Authorization='Bearer '+key;
 const db=url+'/rest/v1/inquiries';
 const saved=await fetch(url+'/rest/v1/rpc/accept_inquiry',{method:'POST',headers,body:JSON.stringify({p_id:id,p_name:name,p_email:email,p_message:message,p_category:category,p_environment:environment}),signal:AbortSignal.timeout(10000)});
 if(!saved.ok)return reply('Unable to save inquiry. Please try again.',503);
 const outcome=await saved.json();if(outcome==='duplicate')return NextResponse.json({ok:true},{status:200});if(outcome==='limited')return reply('Too many inquiries. Please try again later.',429);if(outcome!=='accepted')return reply('Unable to save inquiry',503);
 const resend=process.env.RESEND_API_KEY,from=process.env.EMAIL_FROM,inbox=process.env.INQUIRY_NOTIFICATION_EMAIL;
 if(resend&&from&&inbox){
 const send=async(to:string,subject:string,text:string)=>{try{const r=await fetch('https://api.resend.com/emails',{method:'POST',headers:{Authorization:'Bearer '+resend,'Content-Type':'application/json'},body:JSON.stringify({from,to:[to],subject,text,reply_to:'hello@hintfarms.com'}),signal:AbortSignal.timeout(10000)});if(!r.ok){const e=await r.json().catch(()=>({}));console.error('inquiry_email_failed',{status:r.status,code:typeof e.name==='string'&&/^[a-z_]+$/.test(e.name)?e.name:'unknown'});return 'failed'}return 'sent'}catch{console.error('inquiry_email_transport_failed');return 'failed'}};
 const notification_status=await send(inbox,'Hinton Farms inquiry ('+environment+')',category+'\n'+name+'\n'+email+'\n'+message);
 const confirmation_status=environment==='production'?await send(email,'Thank you for contacting Hinton Farms','We received your inquiry. This is not a reservation.'): 'pending';
 await fetch(db+'?id=eq.'+id,{method:'PATCH',headers,body:JSON.stringify({notification_status,confirmation_status}),signal:AbortSignal.timeout(10000)}).catch(()=>null);
 }
 return NextResponse.json({ok:true},{status:201});
 }catch{return reply('Unable to process inquiry. Please try again.',400)}
}