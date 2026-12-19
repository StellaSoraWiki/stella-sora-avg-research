// Diagnostic stage renderer for settled transforms and active portrait crossfades.
const path = require('node:path');
const fs = require('node:fs');
const crypto = require('node:crypto');
const {chromium} = require('playwright');
const [traceFile, layerDir, discoveryFile, out, ...samples] = process.argv.slice(2);
const read = p=>JSON.parse(fs.readFileSync(p,'utf8'));
const trace=read(traceFile);
const portraits=read(path.join(layerDir,'manifest.json'));
const backgrounds=read(discoveryFile).assets;
const width=trace.profile.canvasWidth;
const height=1080;
const digest=buf=>crypto.createHash('sha256').update(buf).digest('hex');
const files={};
function use(key,file,sha) {
  if(digest(fs.readFileSync(file))!==sha) throw Error('Changed asset '+file);
  files[key]=file;
}
function sample(spec) {
  const [row,ms=0,offset=2]=spec.split(',').map(Number);
  const point=trace.checkpoints[row];
  if(!point || ms<0 || ms*1000>trace.events[row-1].wait || ![1,2].includes(offset))
    throw Error('Invalid checkpoint, time or offset '+spec);
  const time=point.at+ms*1000;
  function value(obj,k,def) {
    const f=obj[k];
    if(!f) return def;
    if(time>=f.finish) return f.value;
    if(f.overlap || f.previousTarget===undefined) throw Error('Unresolved tween at '+f.row);
    let t=(time-f.at)/(f.finish-f.at);
    if(f.ease==='OutQuad') t=1-(1-t)**2;
    else if(f.ease!=='Linear') throw Error('Unsupported easing '+f.ease);
    const mix=(a,b)=>a+(b-a)*t;
    if(typeof f.value==='number') return mix(f.previousTarget,f.value);
    return {x:mix(f.previousTarget.x,f.value.x),y:mix(f.previousTarget.y,f.value.y)};
  }
  const stage=point.stages['0'];
  if(Object.entries(point.stages).some(([k,v])=>k!=='0' && (v.visible?.value || v.visible?.finish>time)))
    throw Error('Split stage requires masks');
  const bg=stage.background;
  if(bg.outgoing || stage.foreground) throw Error('Surface transition or foreground');
  const options=Object.entries(backgrounds).filter(([name])=>name.split('/').pop()===bg.name)
    .flatMap(([,arr])=>arr).filter(x=>x.extracted);
  if(new Set(options.map(o=>o.image_sha256)).size!==1) throw Error('Ambiguous or missing '+bg.name);
  use(bg.name,options[0].extracted,options[0].image_sha256);
  const transform=f=>({x:value(f,'x',0),y:value(f,'y',0),scale:value(f,'scale',1),rotation:value(f,'rotation',0)});
  const scene={row,ms,offset,width,height,stage:transform(stage),background:{key:bg.name,...transform(bg.fields)},actors:[]};
  if(value(bg.fields,'blur',0)||value(bg.fields,'gray',0)||value(bg.fields,'brightness',1)!==1 ||
    value(bg.fields,'alpha',1)!==1 || value(stage,'brightness',1)!==1) throw Error('Unimplemented surface effect');
  for(const a of Object.values(point.actors)) {
    if(a.head || a.stage!==0 || scene.actors.length) throw Error('Requires portrait frame, secondary stage or sort order');
    const pose=a.resource+'_'+a.sBody;
    const position=value(a.fields,'position');
    const actor={...position,raw:portraits.offsets[pose][offset-1],
      scale:value(a.fields,'scale'),alpha:value(a.fields,'alpha'),layers:[]};
    if(value(a.fields,'blackAlpha',0)||value(a.fields,'gray',0)||value(a.fields,'blur',0)) throw Error('Unimplemented actor effect');
    for(const type of ['body','face']) {
      const tracks=a.fade?.layers.filter(l=>l.layer.startsWith(type)) || [];
      const still=pose+'_'+(type==='body'?'001':a.sFace);
      for(const track of tracks.length?tracks:[{sprite:still}]) {
        let alpha=1;
        if(track.finish) {
          const t=Math.min(1,(time-a.fade.start)/(track.finish-a.fade.start));
          if(track.ease==='InSine') alpha=Math.cos(t*Math.PI/2);
          else if(track.ease==='OutSine') alpha=Math.sin(t*Math.PI/2);
          else throw Error('Unsupported portrait fade');
        }
        const key=track.sprite;
        const s=portraits.sprites[key];
        use(key,path.join(layerDir,key+'.png'),s.sha256);
        actor.layers.push({key,alpha,x:s.offset.x-s.rect.width*s.pivot.x,
          y:s.rect.height*s.pivot.y-s.offset.y-s.size[1],scale:100/s.ppu});
      }
    }
    scene.actors.push(actor);
  }
  return scene;
}
async function render() {
  const scenes=samples.map(sample);
  if(!scenes.length) throw Error('Supply row,elapsedMilliseconds,offsetIndex');
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM});
  try {
    const page=await browser.newPage();
    await page.route('**/*',route=>{
      const url=new URL(route.request().url());
      if(url.pathname==='/') return route.fulfill({contentType:'text/html',body:'<!doctype html><body></body>'});
      const key=decodeURIComponent(url.pathname.slice(1));
      if(!Object.hasOwn(files,key)) return route.abort();
      return route.fulfill({path:files[key]});
    });
    await page.goto('https://stage.invalid/');
    fs.mkdirSync(out,{recursive:true});
    for(const scene of scenes) {
      const data=await page.evaluate(async scene=>{
        const create=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c.getContext('2d')};
        const image=async key=>{const im=new Image();im.src='/'+encodeURIComponent(key);await im.decode();return im};
        const screen=create(scene.width,scene.height);
        const stage=create(2500,1800);
        stage.translate(1250,900);
        const bg=scene.background;
        const art=await image(bg.key);
        stage.save();
        stage.translate(bg.x,-bg.y);
        stage.rotate(-bg.rotation*Math.PI/180);
        stage.scale(bg.scale,bg.scale);
        stage.drawImage(art,-art.width/2,-art.height/2);
        stage.restore();
        for(const a of scene.actors) {
          const actor=create(2048,2048);
          actor.translate(1024,1024);
          for(const l of a.layers) {
            const sprite=await image(l.key);
            actor.globalAlpha=l.alpha;
            actor.drawImage(sprite,l.x*l.scale,l.y*l.scale,sprite.width*l.scale,sprite.height*l.scale);
          }
          stage.save();
          stage.translate(a.x,-a.y);
          stage.scale(a.scale,Math.abs(a.scale));
          stage.translate(a.raw.X,-a.raw.Y);
          stage.scale(a.raw.S,a.raw.S);
          stage.globalAlpha=a.alpha;
          stage.drawImage(actor.canvas,-1024,-1024);
          stage.restore();
        }
        screen.translate(scene.width/2+scene.stage.x,scene.height/2-scene.stage.y);
        screen.scale(scene.stage.scale,scene.stage.scale);
        screen.drawImage(stage.canvas,-1250,-900);
        return screen.canvas.toDataURL().split(',')[1];
      },scene);
      const file='row-'+scene.row+'-'+scene.ms+'ms-offset'+scene.offset+'-'+width+'.png';
      const png=Buffer.from(data,'base64');
      fs.writeFileSync(path.join(out,file),png);
      scene.file=file;
      scene.sha256=digest(png);
    }
    const report={trace:digest(fs.readFileSync(traceFile)),browser:browser.version(),scenes,
      limits:['Diagnostic layers only. Centered fixed canvas height assumption. Offset selection unverified.',
        'Dialogue UI, transitions, masks, shake, emoji, particle effects, post-processing and audio excluded.']};
    fs.writeFileSync(path.join(out,'stage-'+width+'.json'),JSON.stringify(report,null,2)+'\n');
  } finally {await browser.close()}
}
render().catch(e=>{console.error(e);process.exitCode=1});
