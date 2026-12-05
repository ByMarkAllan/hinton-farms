'use client';
import {useState} from 'react';
import Image from 'next/image';
import {MasonryPhotoAlbum} from 'react-photo-album';
import Lightbox from 'yet-another-react-lightbox';
import Zoom from 'yet-another-react-lightbox/plugins/zoom';
import Captions from 'yet-another-react-lightbox/plugins/captions';
import Thumbnails from 'yet-another-react-lightbox/plugins/thumbnails';
import Counter from 'yet-another-react-lightbox/plugins/counter';
import 'react-photo-album/masonry.css';
import 'yet-another-react-lightbox/styles.css';
import 'yet-another-react-lightbox/plugins/captions.css';
import 'yet-another-react-lightbox/plugins/thumbnails.css';
import 'yet-another-react-lightbox/plugins/counter.css';
import {gallery} from '../lib/gallery';
export default function InteractiveGallery(){
 const [category,setCategory]=useState('All photos');
 const [index,setIndex]=useState(-1);
 const photos=gallery.filter(p=>category==='All photos'||p.category===category);
 return <section className="ranch-gallery" aria-label="Ranch photo collection">
 <h2>Life on the ranch</h2><div className="gallery-filters" role="group" aria-label="Filter photographs">{['All photos','New photos','Cattle','Landscapes','Heritage','Ranch life'].map(c=><button key={c} type="button" aria-pressed={category===c} onClick={()=>{setIndex(-1);setCategory(c)}}>{c}</button>)}</div>
 <p aria-live="polite">{photos.length} photographs</p>
 <MasonryPhotoAlbum photos={photos} columns={w=>w<480?2:w<900?3:4} spacing={8} defaultContainerWidth={1000} onClick={({index:i})=>setIndex(i)} render={{image:({alt,title,sizes,className,style}, {photo})=><Image src={photo.src} alt={alt||photo.alt||''} title={title} width={photo.width} height={photo.height} sizes={sizes||'(max-width: 480px) 50vw, (max-width: 900px) 33vw, 25vw'} className={className} style={style}/>}}/>
 <Lightbox open={index>=0} index={Math.max(0,index)} close={()=>setIndex(-1)} slides={photos.map(p=>({...p,title:p.caption}))} plugins={[Zoom,Captions,Thumbnails,Counter]} animation={{fade:0,swipe:0}}/>
 </section>
}
