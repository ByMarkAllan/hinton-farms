'use client';
import {useState} from 'react';import Script from 'next/script';import {useRouter} from 'next/navigation';
export default function InquiryForm({category='general'}:{category?:string}){
 const [error,setError]=useState(''),[busy,setBusy]=useState(false);const router=useRouter();const siteKey=process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY;
 if(!siteKey)return <p className="mt-6">Online inquiries are temporarily unavailable. Please email <a className="underline" href="mailto:hello@hintfarms.com">hello@hintfarms.com</a>.</p>;
 return <form className="grid gap-4 max-w-xl mt-8" onSubmit={async e=>{e.preventDefault();setBusy(true);setError('');const f=new FormData(e.currentTarget);try{const r=await fetch('/api/inquiries',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...Object.fromEntries(f),category,token:f.get('cf-turnstile-response')})});if(r.ok){router.push('/thank-you');return}const j=await r.json();setError(j.error||'Please try again.')}catch{setError('Please try again.')}finally{setBusy(false);(window as unknown as {turnstile?:{reset:()=>void}}).turnstile?.reset()}}}>
 <Script src="https://challenges.cloudflare.com/turnstile/v0/api.js" strategy="afterInteractive"/>
 <label>Name<input className="block w-full border rounded p-3" name="name" required maxLength={120}/></label>
 <label>Email<input className="block w-full border rounded p-3" name="email" type="email" required maxLength={254}/></label>
 <label>Message<textarea className="block w-full border rounded p-3" name="message" required maxLength={4000}/></label>
 <div hidden><label>Website<input name="website" tabIndex={-1} autoComplete="off"/></label></div>
 <div className="cf-turnstile" data-sitekey={siteKey}/><p>Submitting an inquiry does not create a reservation.</p>
 {error&&<p role="alert">{error}</p>}<button disabled={busy} className="bg-[#344936] text-white rounded p-4" type="submit">{busy?'Sending…':'Send inquiry'}</button></form>
}